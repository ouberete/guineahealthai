import uuid

from django.conf import settings
from django.db import models
from pgvector.django import VectorField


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
    source_file = models.FileField(upload_to="medical_sources/%Y/%m/", blank=True)
    file_sha256 = models.CharField(max_length=64, blank=True)
    page_count = models.PositiveIntegerField(null=True, blank=True)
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
        permissions = [
            ("can_approve_medical_sources", "Peut approuver ou rejeter les sources médicales"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["file_sha256"],
                condition=~models.Q(file_sha256=""),
                name="unique_source_file_sha256",
            ),
        ]

    def __str__(self):
        return self.title


class SourceChunk(models.Model):
    source = models.ForeignKey(SourceDocument, on_delete=models.CASCADE, related_name="chunks")
    chunk_index = models.PositiveIntegerField()
    content = models.TextField()
    page_start = models.PositiveIntegerField(null=True, blank=True)
    page_end = models.PositiveIntegerField(null=True, blank=True)
    embedding = VectorField(dimensions=1024, null=True, blank=True)
    embedding_model = models.CharField(max_length=120, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["source_id", "chunk_index"]
        constraints = [
            models.UniqueConstraint(fields=["source", "chunk_index"], name="unique_source_chunk_index")
        ]

    def __str__(self):
        return f"{self.source.title} — chunk {self.chunk_index}"


class SourceReviewEvent(models.Model):
    class Action(models.TextChoices):
        SUBMITTED = "submitted", "Soumis en revue"
        APPROVED = "approved", "Approuvé"
        REJECTED = "rejected", "Rejeté"
        ARCHIVED = "archived", "Archivé"

    source = models.ForeignKey(SourceDocument, on_delete=models.PROTECT, related_name="review_events")
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="health_source_review_events",
    )
    action = models.CharField(max_length=20, choices=Action.choices)
    from_status = models.CharField(max_length=20, choices=SourceDocument.Status.choices)
    to_status = models.CharField(max_length=20, choices=SourceDocument.Status.choices)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.source.title} — {self.get_action_display()}"


class EmailVerification(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="email_verification",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    verified_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Vérification e-mail — {self.user.email}"


# Register the processing job model with Django's app registry.
from core.document_jobs import DocumentProcessingJob  # noqa: E402,F401

from core.vectorization_jobs import VectorizationChunk, VectorizationJob  # noqa: E402,F401
