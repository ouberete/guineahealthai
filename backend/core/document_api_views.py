from django.db import transaction
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from core.document_serializers import DocumentUploadSerializer, ManagedSourceSerializer
from core.documents import DocumentImportError, MAX_FILE_BYTES, queue_pdf_import
from core.models import (
    DocumentProcessingJob,
    SourceChunk,
    SourceDocument,
    VectorizationJob,
)
from core.rag.ollama import EMBEDDING_DIMENSIONS, OLLAMA_EMBED_MODEL


def vectorization_payload(job):
    return {
        "id": job.id,
        "status": job.status,
        "model_name": job.model_name,
        "embedding_dimensions": job.embedding_dimensions,
        "batch_size": job.batch_size,
        "total_chunks": job.total_chunks,
        "processed_chunks": job.processed_chunks,
        "attempts": job.attempts,
        "max_attempts": job.max_attempts,
        "error_message": job.error_message,
        "created_at": job.created_at,
        "started_at": job.started_at,
        "finished_at": job.finished_at,
    }


class ManagedSourceListView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        sources = (
            SourceDocument.objects.prefetch_related(
                "chunks", "processing_jobs", "vectorization_jobs",
            )
            .order_by("-updated_at")
        )
        return Response(ManagedSourceSerializer(sources, many=True).data)


class ManagedSourceUploadView(APIView):
    permission_classes = [IsAdminUser]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        serializer = DocumentUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        uploaded_file = serializer.validated_data.pop("file")
        if uploaded_file.size > MAX_FILE_BYTES:
            return Response(
                {"file": ["Le fichier ne doit pas dépasser 25 Mio."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            source, job = queue_pdf_import(
                uploaded_file=uploaded_file,
                metadata=serializer.validated_data,
                created_by=request.user,
            )
        except DocumentImportError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        payload = ManagedSourceSerializer(source).data
        payload["processing"] = {
            "status": job.status,
            "step": job.step,
            "attempts": job.attempts,
            "max_attempts": job.max_attempts,
            "error_message": "",
            "warnings": [],
            "started_at": None,
            "finished_at": None,
        }
        return Response(
            {
                "detail": "Document reçu. L'extraction et le découpage vont démarrer en arrière-plan.",
                "source": payload,
            },
            status=status.HTTP_202_ACCEPTED,
        )


class ManagedSourceRetryView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, source_id):
        with transaction.atomic():
            source = SourceDocument.objects.select_for_update().filter(pk=source_id).first()
            if source is None:
                return Response({"detail": "Document introuvable."}, status=status.HTTP_404_NOT_FOUND)
            if source.status != SourceDocument.Status.DRAFT or not source.source_file:
                return Response(
                    {"detail": "Seuls les documents en brouillon avec un fichier original peuvent être relancés."},
                    status=status.HTTP_409_CONFLICT,
                )
            active = source.processing_jobs.filter(
                status__in=[DocumentProcessingJob.Status.QUEUED, DocumentProcessingJob.Status.RUNNING]
            ).exists()
            if active:
                return Response(
                    {"detail": "Un traitement est déjà en attente ou en cours."},
                    status=status.HTTP_409_CONFLICT,
                )
            job = DocumentProcessingJob.objects.create(source=source, created_by=request.user)
        return Response(
            {
                "detail": "Une nouvelle tentative de traitement a été mise en file.",
                "processing": {
                    "status": job.status,
                    "step": job.step,
                    "attempts": job.attempts,
                    "max_attempts": job.max_attempts,
                    "error_message": "",
                    "warnings": [],
                },
            },
            status=status.HTTP_202_ACCEPTED,
        )


class ManagedSourceVectorizationView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, source_id):
        with transaction.atomic():
            source = (
                SourceDocument.objects.select_for_update()
                .filter(pk=source_id)
                .first()
            )
            if source is None:
                return Response({"detail": "Document introuvable."}, status=status.HTTP_404_NOT_FOUND)
            if source.status != SourceDocument.Status.APPROVED:
                return Response(
                    {"detail": "Seuls les documents approuvés peuvent être vectorisés."},
                    status=status.HTTP_409_CONFLICT,
                )
            chunks = SourceChunk.objects.filter(source=source).count()
            if chunks == 0:
                return Response(
                    {"detail": "Aucun chunk disponible. Vérifiez d'abord l'extraction du document."},
                    status=status.HTTP_409_CONFLICT,
                )
            if source.vectorization_jobs.filter(
                status__in=[VectorizationJob.Status.QUEUED, VectorizationJob.Status.RUNNING]
            ).exists():
                return Response(
                    {"detail": "Une vectorisation est déjà en attente ou en cours pour ce document."},
                    status=status.HTTP_409_CONFLICT,
                )
            batch_size = request.data.get("batch_size", 8)
            try:
                batch_size = int(batch_size)
            except (TypeError, ValueError):
                return Response({"detail": "La taille du lot doit être un entier."}, status=status.HTTP_400_BAD_REQUEST)
            if not 1 <= batch_size <= 64:
                return Response({"detail": "La taille du lot doit être comprise entre 1 et 64."}, status=status.HTTP_400_BAD_REQUEST)
            job = VectorizationJob.objects.create(
                source=source,
                created_by=request.user,
                model_name=OLLAMA_EMBED_MODEL,
                embedding_dimensions=EMBEDDING_DIMENSIONS,
                batch_size=batch_size,
                total_chunks=chunks,
            )
        return Response(
            {
                "detail": "La vectorisation a été mise en file. Les vecteurs actifs ne seront remplacés qu'après validation complète du lot.",
                "job": vectorization_payload(job),
            },
            status=status.HTTP_202_ACCEPTED,
        )


class VectorizationJobDetailView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request, job_id):
        job = VectorizationJob.objects.filter(pk=job_id).first()
        if job is None:
            return Response({"detail": "Tâche de vectorisation introuvable."}, status=status.HTTP_404_NOT_FOUND)
        return Response(vectorization_payload(job))
