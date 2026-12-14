import uuid
from django.conf import settings
from django.db import models

class SourceDocument(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Brouillon"
        IN_REVIEW = "in_review", "En revue"
        APPROVED = "approved", "Approuvé"
        REJECTED = "rejected", "Rejeté"
        ARCHIVED = "archived", "Archivé"

    class DocumentType(models.TextChoices):
        GUIDELINE = "guideline", "Recommandation"
        PUBLICATION = "publication", "Publication"
        PATIENT_INFO = "patient_info", "Information patient"
        OTHER = "other", "Autre"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=300)
    organization = models.CharField(max_length=200, blank=True)
    url = models.URLField(max_length=1000, blank=True)
    document_type = models.CharField(max_length=30, choices=DocumentType.choices, default=DocumentType.OTHER)
    language = models.CharField(max_length=20, default="fr")
    topic = models.CharField(max_length=120, blank=True)
    summary = models.TextField(blank=True)
    content_text = models.TextField(blank=True, help_text="Contenu extrait, réservé à l'équipe autorisée.")
    version = models.CharField(max_length=80, blank=True)
    published_at = models.DateField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT, db_index=True)
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="reviewed_health_sources")
    review_notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="created_health_sources")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        indexes = [models.Index(fields=["status", "topic"])]

    def __str__(self):
        return self.title

from pgvector.django import VectorField

class SourceChunk(models.Model):
    source = models.ForeignKey(SourceDocument, on_delete=models.CASCADE, related_name="chunks")
    chunk_index = models.PositiveIntegerField()
    content = models.TextField()
    embedding = VectorField(dimensions=1024, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["source_id", "chunk_index"]
        constraints = [
            models.UniqueConstraint(fields=["source", "chunk_index"], name="unique_source_chunk_index")
        ]

    def __str__(self):
        return f"{self.source.title} — chunk {self.chunk_index}"
