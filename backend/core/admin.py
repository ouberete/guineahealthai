from django.contrib import admin, messages
from django.db import transaction
from django.utils import timezone

from .models import SourceChunk, SourceDocument, SourceReviewEvent


@admin.register(SourceDocument)
class SourceDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "organization", "topic", "language", "status", "page_count", "reviewed_at")
    list_filter = ("status", "language", "document_type", "topic")
    search_fields = ("title", "organization", "topic", "summary")
    readonly_fields = ("created_at", "updated_at", "reviewed_at", "reviewer", "status", "source_file", "file_sha256", "page_count")
    actions = ("submit_for_review", "approve_sources", "reject_sources", "archive_sources")

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        # Une source approuvée est immuable dans l'admin. Publier une nouvelle
        # version exige de créer un nouveau document et de le faire revoir.
        if obj and obj.status in [SourceDocument.Status.APPROVED, SourceDocument.Status.ARCHIVED]:
            fields.append("content_text")
        return tuple(fields)

    def save_model(self, request, obj, form, change):
        if not change and not obj.created_by_id:
            obj.created_by = request.user
        if not change:
            obj.status = SourceDocument.Status.DRAFT
        super().save_model(request, obj, form, change)

    def _transition(self, source, actor, action, new_status, *, reviewed=False):
        previous_status = source.status
        source.status = new_status
        update_fields = ["status", "updated_at"]
        if reviewed:
            source.reviewer = actor
            source.reviewed_at = timezone.now()
            update_fields.extend(["reviewer", "reviewed_at"])
        elif action == SourceReviewEvent.Action.SUBMITTED:
            source.reviewer = None
            source.reviewed_at = None
            update_fields.extend(["reviewer", "reviewed_at"])
        source.save(update_fields=update_fields)
        SourceReviewEvent.objects.create(
            source=source,
            actor=actor,
            action=action,
            from_status=previous_status,
            to_status=new_status,
            notes=source.review_notes,
        )

    @admin.action(description="Envoyer les sources sélectionnées en revue")
    def submit_for_review(self, request, queryset):
        count = 0
        with transaction.atomic():
            for source in queryset.select_for_update().filter(
                status__in=[SourceDocument.Status.DRAFT, SourceDocument.Status.REJECTED]
            ):
                self._transition(
                    source, request.user, SourceReviewEvent.Action.SUBMITTED,
                    SourceDocument.Status.IN_REVIEW,
                )
                count += 1
        self.message_user(request, f"{count} source(s) envoyée(s) en revue.", messages.SUCCESS)

    def has_approve_medical_sources_permission(self, request):
        return request.user.has_perm("core.can_approve_medical_sources")

    @admin.action(
        description="Approuver les sources sélectionnées",
        permissions=["approve_medical_sources"],
    )
    def approve_sources(self, request, queryset):
        if not self.has_approve_medical_sources_permission(request):
            self.message_user(request, "Permission de validation médicale requise.", messages.ERROR)
            return
        count = 0
        skipped = 0
        with transaction.atomic():
            for source in queryset.select_for_update().filter(status=SourceDocument.Status.IN_REVIEW):
                if not source.organization.strip() or not source.content_text.strip():
                    skipped += 1
                    continue
                self._transition(
                    source, request.user, SourceReviewEvent.Action.APPROVED,
                    SourceDocument.Status.APPROVED, reviewed=True,
                )
                count += 1
        self.message_user(request, f"{count} source(s) approuvée(s).", messages.SUCCESS)
        if skipped:
            self.message_user(
                request,
                f"{skipped} source(s) ignorée(s) : organisme émetteur et contenu sont obligatoires.",
                messages.WARNING,
            )

    @admin.action(
        description="Rejeter les sources sélectionnées",
        permissions=["approve_medical_sources"],
    )
    def reject_sources(self, request, queryset):
        if not self.has_approve_medical_sources_permission(request):
            self.message_user(request, "Permission de validation médicale requise.", messages.ERROR)
            return
        count = 0
        with transaction.atomic():
            for source in queryset.select_for_update().filter(status=SourceDocument.Status.IN_REVIEW):
                self._transition(
                    source, request.user, SourceReviewEvent.Action.REJECTED,
                    SourceDocument.Status.REJECTED, reviewed=True,
                )
                count += 1
        self.message_user(request, f"{count} source(s) rejetée(s).", messages.SUCCESS)

    @admin.action(description="Archiver les sources sélectionnées")
    def archive_sources(self, request, queryset):
        count = 0
        with transaction.atomic():
            for source in queryset.select_for_update().exclude(status=SourceDocument.Status.ARCHIVED):
                self._transition(
                    source, request.user, SourceReviewEvent.Action.ARCHIVED,
                    SourceDocument.Status.ARCHIVED,
                )
                SourceChunk.objects.filter(source=source).delete()
                count += 1
        self.message_user(request, f"{count} source(s) archivée(s).", messages.SUCCESS)

    def has_delete_permission(self, request, obj=None):
        # Préserver la traçabilité : on archive au lieu de supprimer.
        return False


@admin.register(SourceReviewEvent)
class SourceReviewEventAdmin(admin.ModelAdmin):
    list_display = ("source", "action", "from_status", "to_status", "actor", "created_at")
    list_filter = ("action", "from_status", "to_status", "created_at")
    search_fields = ("source__title", "actor__username", "notes")
    readonly_fields = ("source", "actor", "action", "from_status", "to_status", "notes", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
