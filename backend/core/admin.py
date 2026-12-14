from django.contrib import admin
from django.utils import timezone
from .models import SourceDocument

@admin.register(SourceDocument)
class SourceDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "organization", "topic", "language", "status", "reviewed_at")
    list_filter = ("status", "language", "document_type", "topic")
    search_fields = ("title", "organization", "topic", "summary")
    readonly_fields = ("created_at", "updated_at", "reviewed_at")
    actions = ("submit_for_review", "approve_sources", "archive_sources")

    @admin.action(description="Envoyer les sources sélectionnées en revue")
    def submit_for_review(self, request, queryset):
        queryset.exclude(status=SourceDocument.Status.ARCHIVED).update(status=SourceDocument.Status.IN_REVIEW)

    @admin.action(description="Approuver les sources sélectionnées")
    def approve_sources(self, request, queryset):
        # À renforcer avec un rôle dédié de validateur médical avant tout pilote.
        queryset.filter(status=SourceDocument.Status.IN_REVIEW).update(
            status=SourceDocument.Status.APPROVED,
            reviewer=request.user,
            reviewed_at=timezone.now(),
        )

    @admin.action(description="Archiver les sources sélectionnées")
    def archive_sources(self, request, queryset):
        queryset.update(status=SourceDocument.Status.ARCHIVED)
