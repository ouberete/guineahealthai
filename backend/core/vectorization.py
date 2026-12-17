import hashlib

from django.db import transaction
from django.utils import timezone

from core.models import SourceChunk, SourceDocument, VectorizationChunk, VectorizationJob
from core.rag.ollama import EMBEDDING_DIMENSIONS, OllamaError, embed_texts


MAX_BATCH_SIZE = 64


def process_vectorization_job(job_id):
    job = VectorizationJob.objects.select_related("source").get(pk=job_id)
    if job.source.status != SourceDocument.Status.APPROVED:
        raise ValueError("Seuls les documents approuvés peuvent être vectorisés.")

    chunk_ids = list(
        SourceChunk.objects.filter(source=job.source).order_by("chunk_index").values_list("id", flat=True)
    )
    if not chunk_ids:
        raise ValueError("Aucun chunk disponible pour la vectorisation.")
    if len(chunk_ids) != job.total_chunks:
        raise ValueError("Le nombre de chunks a changé depuis la création de la tâche.")

    for offset in range(0, len(chunk_ids), job.batch_size):
        batch_ids = chunk_ids[offset:offset + job.batch_size]
        chunks = list(
            SourceChunk.objects.filter(id__in=batch_ids, source=job.source).order_by("chunk_index")
        )
        if len(chunks) != len(batch_ids):
            raise ValueError("Un ou plusieurs chunks ont disparu pendant la vectorisation.")
        vectors = embed_texts([chunk.content for chunk in chunks], model=job.model_name)
        if len(vectors) != len(chunks) or any(
            not isinstance(vector, list) or len(vector) != EMBEDDING_DIMENSIONS
            for vector in vectors
        ):
            raise OllamaError(
                f"Dimension d'embedding invalide : {EMBEDDING_DIMENSIONS} attendues."
            )

        VectorizationChunk.objects.bulk_create([
            VectorizationChunk(
                job_id=job.id,
                source_chunk_id=chunk.id,
                embedding=vector,
                content_sha256=hashlib.sha256(chunk.content.encode('utf-8')).hexdigest(),
            )
            for chunk, vector in zip(chunks, vectors)
        ])
        VectorizationJob.objects.filter(pk=job.id, status=VectorizationJob.Status.RUNNING).update(
            processed_chunks=offset + len(chunks),
            updated_at=timezone.now(),
        )

    with transaction.atomic():
        locked_job = VectorizationJob.objects.select_for_update().get(pk=job_id)
        source = SourceDocument.objects.select_for_update().get(pk=locked_job.source_id)
        if source.status != SourceDocument.Status.APPROVED:
            raise ValueError("Le document n'est plus approuvé ; les nouveaux vecteurs ne seront pas activés.")
        staged = list(
            VectorizationChunk.objects.filter(job=locked_job).select_related("source_chunk")
        )
        current_chunks = list(
            SourceChunk.objects.filter(source=source).order_by("chunk_index")
        )
        staged_by_chunk = {item.source_chunk_id: item for item in staged}
        if len(staged) != locked_job.total_chunks or set(staged_by_chunk) != {chunk.id for chunk in current_chunks}:
            raise ValueError("La vérification finale des vecteurs n'est pas cohérente.")

        for chunk in current_chunks:
            staged_vector = staged_by_chunk[chunk.id]
            current_fingerprint = hashlib.sha256(chunk.content.encode('utf-8')).hexdigest()
            if staged_vector.content_sha256 != current_fingerprint:
                raise ValueError('Le contenu d’un chunk a changé pendant la vectorisation.')
            chunk.embedding = staged_vector.embedding
            chunk.embedding_model = locked_job.model_name
        SourceChunk.objects.bulk_update(current_chunks, ["embedding", "embedding_model"])

        locked_job.status = VectorizationJob.Status.SUCCEEDED
        locked_job.processed_chunks = len(current_chunks)
        locked_job.error_message = ""
        locked_job.finished_at = timezone.now()
        locked_job.save(update_fields=[
            "status", "processed_chunks", "error_message", "finished_at", "updated_at",
        ])
        VectorizationChunk.objects.filter(job=locked_job).delete()


def process_next_vectorization_job():
    with transaction.atomic():
        job = (
            VectorizationJob.objects.select_for_update(skip_locked=True)
            .filter(status=VectorizationJob.Status.QUEUED)
            .order_by("created_at")
            .first()
        )
        if job is None:
            return False
        job.status = VectorizationJob.Status.RUNNING
        job.started_at = timezone.now()
        job.finished_at = None
        job.error_message = ""
        job.processed_chunks = 0
        job.save(update_fields=[
            "status", "started_at", "finished_at", "error_message",
            "processed_chunks", "updated_at",
        ])
        job_id = job.pk

    try:
        process_vectorization_job(job_id)
    except Exception as exc:
        with transaction.atomic():
            failed_job = VectorizationJob.objects.select_for_update().get(pk=job_id)
            VectorizationChunk.objects.filter(job=failed_job).delete()
            failed_job.status = VectorizationJob.Status.FAILED
            failed_job.error_message = str(exc)[:2000] or "Erreur de vectorisation inconnue."
            failed_job.finished_at = timezone.now()
            failed_job.save(update_fields=["status", "error_message", "finished_at", "updated_at"])
    return True
