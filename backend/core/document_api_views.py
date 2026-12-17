from django.db import transaction
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from core.document_serializers import DocumentUploadSerializer, ManagedSourceSerializer
from core.documents import DocumentImportError, MAX_FILE_BYTES, queue_pdf_import
from core.models import DocumentProcessingJob, SourceDocument


class ManagedSourceListView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        sources = (
            SourceDocument.objects.prefetch_related("chunks", "processing_jobs")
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
            "error_message": "",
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
                    "error_message": "",
                },
            },
            status=status.HTTP_202_ACCEPTED,
        )
