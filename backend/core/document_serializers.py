from rest_framework import serializers

from core.models import DocumentProcessingJob, SourceDocument, VectorizationJob


class DocumentUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    title = serializers.CharField(max_length=300)
    organization = serializers.CharField(max_length=200)
    url = serializers.URLField(max_length=1000, required=False, allow_blank=True)
    document_type = serializers.ChoiceField(
        choices=SourceDocument.DocumentType.choices,
        required=False,
        default=SourceDocument.DocumentType.GUIDELINE,
    )
    language = serializers.CharField(max_length=20, required=False, default="fr")
    topic = serializers.CharField(max_length=120, required=False, allow_blank=True)
    version = serializers.CharField(max_length=80, required=False, allow_blank=True)
    published_at = serializers.DateField(required=False, allow_null=True)


class ManagedSourceSerializer(serializers.ModelSerializer):
    chunk_count = serializers.SerializerMethodField()
    vectorized_chunk_count = serializers.SerializerMethodField()
    has_extracted_text = serializers.SerializerMethodField()
    has_original_file = serializers.SerializerMethodField()
    processing = serializers.SerializerMethodField()
    vectorization = serializers.SerializerMethodField()

    class Meta:
        model = SourceDocument
        fields = (
            "id", "title", "organization", "url", "document_type", "language",
            "topic", "version", "published_at", "status", "page_count",
            "chunk_count", "vectorized_chunk_count", "has_extracted_text",
            "has_original_file", "processing", "vectorization",
            "created_at", "updated_at",
        )

    def get_chunk_count(self, obj):
        return obj.chunks.count()

    def get_vectorized_chunk_count(self, obj):
        return obj.chunks.filter(embedding__isnull=False).count()

    def get_has_extracted_text(self, obj):
        return bool(obj.content_text.strip())

    def get_has_original_file(self, obj):
        return bool(obj.source_file)

    def get_processing(self, obj):
        jobs = list(obj.processing_jobs.all())
        job = jobs[-1] if jobs else None
        if not job:
            return None
        return {
            "status": job.status,
            "step": job.step,
            "attempts": job.attempts,
            "max_attempts": job.max_attempts,
            "error_message": job.error_message,
            "warnings": job.warnings,
            "started_at": job.started_at,
            "finished_at": job.finished_at,
        }

    def get_vectorization(self, obj):
        job = obj.vectorization_jobs.first()
        if not job:
            return None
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
