from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny
from .models import SourceDocument
from .serializers import ApprovedSourceSerializer

class ApprovedSourceListView(ListAPIView):
    serializer_class = ApprovedSourceSerializer
    permission_classes = [AllowAny]
    pagination_class = None

    def get_queryset(self):
        return SourceDocument.objects.filter(status=SourceDocument.Status.APPROVED).order_by("-reviewed_at")
