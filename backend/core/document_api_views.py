from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from core.document_serializers import DocumentUploadSerializer, ManagedSourceSerializer
from core.documents import DocumentImportError, MAX_FILE_BYTES, import_pdf
from core.models import SourceDocument


class ManagedSourceListView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        sources = SourceDocument.objects.prefetch_related("chunks").order_by("-updated_at")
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
            source = import_pdf(
                uploaded_file=uploaded_file,
                metadata=serializer.validated_data,
                created_by=request.user,
            )
        except DocumentImportError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            {
                "detail": "Document importé et texte extrait. Il reste en brouillon.",
                "source": ManagedSourceSerializer(source).data,
            },
            status=status.HTTP_201_CREATED,
        )
