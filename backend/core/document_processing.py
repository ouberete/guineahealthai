import io

from django.db import transaction
from django.utils import timezone
from pypdf import PdfReader

from core.models import DocumentProcessingJob, SourceChunk, SourceDocument
from core.rag.chunking import split_text_with_pages

MAX_FILE_BYTES = 25 * 1024 * 1024
MAX_PAGES = 500
MIN_TEXT_CHARS = 200


def process_document_job(job_id):
    """Extract and chunk a stored PDF; vectorization remains approval-gated."""
    with transaction.atomic():
        job = (
            DocumentProcessingJob.objects.select_for_update()
            .select_related("source")
            .get(pk=job_id)
        )
        if job.status != DocumentProcessingJob.Status.RUNNING:
            return
        source = job.source
        job.step = DocumentProcessingJob.Step.EXTRACTING
        job.save(update_fields=["step", "updated_at"])
        file_name = source.source_file.name
        file_bytes = source.source_file.storage.open(file_name, "rb").read()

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

    with transaction.atomic():
        job = DocumentProcessingJob.objects.select_for_update().select_related("source").get(pk=job_id)
        source = SourceDocument.objects.select_for_update().get(pk=job.source_id)
        if source.status != SourceDocument.Status.DRAFT:
            raise ValueError("Le document a changé d'état pendant son traitement.")
        job.step = DocumentProcessingJob.Step.CHUNKING
        job.save(update_fields=["step", "updated_at"])
        pieces = split_text_with_pages(extracted_text)
        if not pieces:
            raise ValueError("Aucun segment exploitable n'a été produit.")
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
        job.finished_at = timezone.now()
        job.save(update_fields=["status", "step", "error_message", "finished_at", "updated_at"])


def process_next_document_job():
    """Claim one queued job safely; multiple PostgreSQL workers may run together."""
    with transaction.atomic():
        job = (
            DocumentProcessingJob.objects.select_for_update(skip_locked=True)
            .filter(status=DocumentProcessingJob.Status.QUEUED)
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
        job.error_message = ""
        job.save(update_fields=[
            "status", "step", "attempts", "started_at", "finished_at",
            "error_message", "updated_at",
        ])
        job_id = job.pk

    try:
        process_document_job(job_id)
    except Exception as exc:
        with transaction.atomic():
            job = DocumentProcessingJob.objects.select_for_update().get(pk=job_id)
            job.status = DocumentProcessingJob.Status.FAILED
            job.error_message = str(exc)[:1000] or "Erreur de traitement inconnue."
            job.finished_at = timezone.now()
            job.save(update_fields=["status", "error_message", "finished_at", "updated_at"])
    return True
