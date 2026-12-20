import io
import uuid
from datetime import timedelta

from django.db import transaction
from django.db.models import F
from django.utils import timezone
from pypdf import PdfReader

from core.models import DocumentProcessingJob, SourceChunk, SourceDocument
from core.rag.chunking import split_text_with_pages

MAX_FILE_BYTES = 25 * 1024 * 1024
MAX_PAGES = 500
MIN_TEXT_CHARS = 200
STALE_JOB_AFTER = timedelta(minutes=30)


class JobLeaseLost(Exception):
    """Raised when a worker no longer owns the job lease."""


def _heartbeat(job_id, lease_id, **fields):
    values = {"updated_at": timezone.now(), **fields}
    if not DocumentProcessingJob.objects.filter(
        pk=job_id,
        status=DocumentProcessingJob.Status.RUNNING,
        lease_id=lease_id,
    ).update(**values):
        raise JobLeaseLost("Le bail de traitement a expiré ; le worker a perdu la tâche.")


def process_document_job(job_id, lease_id):
    """Extract and chunk a stored PDF while continuously renewing its worker lease."""
    job = DocumentProcessingJob.objects.select_related("source").get(pk=job_id)
    if job.lease_id != lease_id or job.status != DocumentProcessingJob.Status.RUNNING:
        raise JobLeaseLost("Le worker ne possède plus cette tâche.")
    source = job.source
    _heartbeat(job_id, lease_id, step=DocumentProcessingJob.Step.EXTRACTING)
    with source.source_file.open("rb") as original_file:
        file_bytes = original_file.read()

    if not file_bytes.startswith(b"%PDF-") or len(file_bytes) > MAX_FILE_BYTES:
        raise ValueError("Le fichier stocké n'est pas un PDF valide ou dépasse 25 Mio.")

    reader = PdfReader(io.BytesIO(file_bytes), strict=True)
    if reader.is_encrypted:
        raise ValueError("Les PDF chiffrés ou protégés par mot de passe sont refusés.")
    page_count = len(reader.pages)
    if page_count < 1 or page_count > MAX_PAGES:
        raise ValueError("Le PDF doit contenir entre 1 et 500 pages.")

    page_texts = []
    for page_number, page in enumerate(reader.pages, start=1):
        try:
            page_texts.append(page.extract_text() or "")
        except Exception as exc:
            raise ValueError(f"Impossible d'extraire le texte de la page {page_number}.") from exc
        # Page-level heartbeat prevents long PDFs from looking abandoned.
        _heartbeat(job_id, lease_id)

    non_empty_pages = [index for index, text in enumerate(page_texts, start=1) if text.strip()]
    empty_pages = [index for index, text in enumerate(page_texts, start=1) if not text.strip()]
    warnings = []
    if empty_pages:
        warnings.append(
            "Aucun texte extractible sur les pages : "
            + ", ".join(map(str, empty_pages))
            + ". Vérifiez si elles contiennent des images ou des pages numérisées."
        )
    if page_count and len(non_empty_pages) / page_count < 0.7:
        warnings.append(
            f"Couverture textuelle faible : {len(non_empty_pages)} page(s) sur {page_count} contiennent du texte."
        )
    DocumentProcessingJob.objects.filter(pk=job_id, lease_id=lease_id).update(warnings=warnings)

    extracted_text = "\n\n".join(
        f"[Page {index}]\n{text.strip()}"
        for index, text in enumerate(page_texts, start=1)
        if text.strip()
    ).strip()
    if len(extracted_text) < MIN_TEXT_CHARS:
        raise ValueError(
            "Texte extrait insuffisant (moins de 200 caractères). "
            "Le PDF est peut-être numérisé : l'OCR n'est pas encore disponible."
        )

    pieces = split_text_with_pages(extracted_text)
    if not pieces:
        raise ValueError("Aucun segment exploitable n'a été produit.")

    with transaction.atomic():
        job = DocumentProcessingJob.objects.select_for_update().get(pk=job_id)
        if job.status != DocumentProcessingJob.Status.RUNNING or job.lease_id != lease_id:
            raise JobLeaseLost("Le bail de traitement a expiré avant l'enregistrement.")
        source = SourceDocument.objects.select_for_update().get(pk=job.source_id)
        if source.status != SourceDocument.Status.DRAFT:
            raise ValueError("Le document a changé d'état pendant son traitement.")
        job.step = DocumentProcessingJob.Step.CHUNKING
        job.updated_at = timezone.now()
        job.save(update_fields=["step", "updated_at"])
        SourceChunk.objects.filter(source=source).delete()
        SourceChunk.objects.bulk_create([
            SourceChunk(
                source=source,
                chunk_index=index,
                content=piece,
                page_start=page_start,
                page_end=page_end,
            )
            for index, (piece, page_start, page_end) in enumerate(pieces)
        ])
        source.content_text = extracted_text
        source.page_count = page_count
        source.save(update_fields=["content_text", "page_count", "updated_at"])
        job.status = DocumentProcessingJob.Status.SUCCEEDED
        job.step = DocumentProcessingJob.Step.COMPLETED
        job.error_message = ""
        job.warnings = warnings
        job.finished_at = timezone.now()
        job.lease_id = None
        job.save(update_fields=[
            "status", "step", "error_message", "warnings", "finished_at", "lease_id", "updated_at",
        ])


def recover_stale_document_jobs(now=None):
    """Requeue abandoned jobs, or close them once their retry budget is exhausted."""
    now = now or timezone.now()
    cutoff = now - STALE_JOB_AFTER
    recovered = 0
    with transaction.atomic():
        jobs = DocumentProcessingJob.objects.select_for_update(skip_locked=True).filter(
            status=DocumentProcessingJob.Status.RUNNING,
            updated_at__lt=cutoff,
        )
        for job in jobs:
            job.lease_id = None
            job.finished_at = None
            if job.attempts < job.max_attempts:
                job.status = DocumentProcessingJob.Status.QUEUED
                job.step = DocumentProcessingJob.Step.QUEUED
                job.error_message = "Worker interrompu. La tâche a été remise en file automatiquement."
            else:
                job.status = DocumentProcessingJob.Status.FAILED
                job.error_message = "Nombre maximal de tentatives atteint après interruption du worker."
                job.finished_at = now
            job.save(update_fields=[
                "status", "step", "lease_id", "error_message", "finished_at", "updated_at",
            ])
            recovered += 1
    return recovered


def process_next_document_job():
    """Recover abandoned work, then claim one queued job with an exclusive lease."""
    recover_stale_document_jobs()
    lease_id = uuid.uuid4()
    with transaction.atomic():
        job = (
            DocumentProcessingJob.objects.select_for_update(skip_locked=True)
            .filter(status=DocumentProcessingJob.Status.QUEUED, attempts__lt=F("max_attempts"))
            .order_by("created_at")
            .first()
        )
        if job is None:
            return False
        job.status = DocumentProcessingJob.Status.RUNNING
        job.step = DocumentProcessingJob.Step.EXTRACTING
        job.attempts += 1
        job.started_at = timezone.now()
        job.finished_at = None
        job.lease_id = lease_id
        job.error_message = ""
        job.save(update_fields=[
            "status", "step", "attempts", "started_at", "finished_at",
            "lease_id", "error_message", "updated_at",
        ])
        job_id = job.pk

    try:
        process_document_job(job_id, lease_id)
    except JobLeaseLost:
        # A recovery worker already reclaimed this task; the old worker must not overwrite it.
        pass
    except Exception as exc:
        DocumentProcessingJob.objects.filter(
            pk=job_id,
            status=DocumentProcessingJob.Status.RUNNING,
            lease_id=lease_id,
        ).update(
            status=DocumentProcessingJob.Status.FAILED,
            error_message=str(exc)[:1000] or "Erreur de traitement inconnue.",
            finished_at=timezone.now(),
            lease_id=None,
            updated_at=timezone.now(),
        )
    return True
