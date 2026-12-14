from django.db import DatabaseError
from rest_framework import serializers, status
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from core.models import SourceDocument
from core.rag.answer import answer_from_approved_sources
from core.rag.ollama import OllamaError
from core.serializers import ApprovedSourceSerializer


class AskQuestionSerializer(serializers.Serializer):
    question = serializers.CharField(
        max_length=2000,
        allow_blank=False,
        trim_whitespace=True,
    )

    def validate_question(self, value):
        if not value.strip():
            raise serializers.ValidationError("La question ne peut pas être vide.")
        return value.strip()


class AskQuestionThrottle(AnonRateThrottle):
    scope = "health_ask"


class AskQuestionView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AskQuestionThrottle]

    def post(self, request):
        serializer = AskQuestionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = answer_from_approved_sources(serializer.validated_data["question"])
        except OllamaError:
            return Response(
                {
                    "error": "Le service de réponse est momentanément indisponible. Réessayez plus tard.",
                    "grounded": False,
                    "sources": [],
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except DatabaseError:
            return Response(
                {
                    "error": "Le service documentaire est momentanément indisponible.",
                    "grounded": False,
                    "sources": [],
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response(result, status=status.HTTP_200_OK)


class ApprovedSourceListView(ListAPIView):
    serializer_class = ApprovedSourceSerializer
    permission_classes = [AllowAny]
    pagination_class = None

    def get_queryset(self):
        return SourceDocument.objects.filter(
            status=SourceDocument.Status.APPROVED
        ).order_by("-reviewed_at")
