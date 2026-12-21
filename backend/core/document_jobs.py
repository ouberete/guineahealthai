from django.conf import settings
from django.db import models


class DocumentProcessingJob(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued", "En attente"
        RUNNING = "running", "En cours"
        SUCCEEDED = "succeeded", "Terminé"
        FAILED = "failed", "Échec"

    class Step(models.TextChoices):
        QUEUED = "queued", "En attente"
        EXTRACTING = "extracting", "Extraction du texte"
        CHUNKING = "chunking", "Découpage en segments"
        COMPLETED = "completed", "Traitement terminé"

    source = models.ForeignKey(
        "core.SourceDocument",
        on_delete=models.CASCADE,
        related_name="processing_jobs",
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.QUEUED, db_index=True)
    step = models.CharField(max_length=20, choices=Step.choices, default=Step.QUEUED)
    attempts = models.PositiveSmallIntegerField(default=0)
    max_attempts = models.PositiveSmallIntegerField(default=3)
    lease_id = models.UUIDField(null=True, blank=True, editable=False, db_index=True)
    error_message = models.TextField(blank=True)
    warnings = models.JSONField(default=list, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="document_processing_jobs",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [models.Index(fields=["status", "created_at"], name="docjob_status_created_idx")]

    def __str__(self):
        return f"{self.source.title} — {self.get_status_display()}"
