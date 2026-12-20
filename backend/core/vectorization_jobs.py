import uuid

from django.conf import settings
from django.db import models
from pgvector.django import VectorField


class VectorizationJob(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued", "En attente"
        RUNNING = "running", "En cours"
        SUCCEEDED = "succeeded", "Terminé"
        FAILED = "failed", "Échec"

    source = models.ForeignKey(
        "core.SourceDocument",
        on_delete=models.CASCADE,
        related_name="vectorization_jobs",
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.QUEUED, db_index=True)
    model_name = models.CharField(max_length=120)
    embedding_dimensions = models.PositiveSmallIntegerField(default=1024)
    batch_size = models.PositiveSmallIntegerField(default=8)
    total_chunks = models.PositiveIntegerField(default=0)
    processed_chunks = models.PositiveIntegerField(default=0)
    attempts = models.PositiveSmallIntegerField(default=0)
    max_attempts = models.PositiveSmallIntegerField(default=3)
    lease_id = models.UUIDField(null=True, blank=True, editable=False, db_index=True)
    error_message = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="source_vectorization_jobs",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"], name="vecjob_status_created_idx"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["source"],
                condition=models.Q(status__in=["queued", "running"]),
                name="one_active_vectorization_per_source",
            ),
        ]

    def __str__(self):
        return f"{self.source.title} — {self.get_status_display()}"


class VectorizationChunk(models.Model):
    """Temporary embeddings; active source vectors are swapped only on success."""

    job = models.ForeignKey(VectorizationJob, on_delete=models.CASCADE, related_name="staged_vectors")
    source_chunk = models.ForeignKey("core.SourceChunk", on_delete=models.CASCADE)
    embedding = VectorField(dimensions=1024)
    content_sha256 = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["job", "source_chunk"],
                name="unique_staged_vector_per_chunk",
            ),
        ]
