from rest_framework import serializers
from .models import SourceDocument

class ApprovedSourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = SourceDocument
        fields = ("id", "title", "organization", "url", "document_type", "language", "topic", "summary", "version", "published_at", "reviewed_at")
