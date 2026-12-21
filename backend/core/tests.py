from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.contrib.messages.storage.fallback import FallbackStorage
from django.test import RequestFactory, TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from core.api_views import email_verification_token_generator
from core.admin import SourceDocumentAdmin
from core.models import EmailVerification, SourceChunk, SourceDocument, SourceReviewEvent
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings
from core.rag.ollama import OllamaError


class HealthEndpointTests(TestCase):
    def test_health_endpoint(self):
        response = self.client.get("/api/health/")
        self.assertIn(response.status_code, (200, 503))


class ApprovedSourcesApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        SourceDocument.objects.create(
            title="Source approuvée",
            status=SourceDocument.Status.APPROVED,
            content_text="Texte interne confidentiel",
        )
        SourceDocument.objects.create(
            title="Brouillon",
            status=SourceDocument.Status.DRAFT,
        )

    def test_catalogue_requires_admin_even_for_anonymous_and_regular_users(self):
        self.assertIn(self.client.get("/api/sources/").status_code, (401, 403))
        regular_user = get_user_model().objects.create_user(
            username="catalogue-user",
            password="StrongTestPassword!2026",
            is_staff=False,
        )
        self.client.force_authenticate(user=regular_user)
        self.assertEqual(self.client.get("/api/sources/").status_code, 403)

    def test_admin_sees_only_approved_sources_without_internal_content(self):
        admin_user = get_user_model().objects.create_user(
            username="catalogue-admin",
            password="StrongTestPassword!2026",
            is_staff=True,
        )
        self.client.force_authenticate(user=admin_user)
        response = self.client.get("/api/sources/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["title"], "Source approuvée")
        self.assertNotIn("content_text", response.data[0])


class AskQuestionApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_assistant_rejects_anonymous_users(self):
        response = self.client.post(
            "/api/ask/",
            {"question": "Comment prévenir le paludisme ?"},
            format="json",
        )
        self.assertIn(response.status_code, (401, 403))

    def test_assistant_rejects_authenticated_but_unverified_users(self):
        user = get_user_model().objects.create_user(
            username="unverified-assistant",
            password="StrongTestPassword!2026",
        )
        EmailVerification.objects.create(user=user)
        self.client.force_authenticate(user=user)
        response = self.client.post(
            "/api/ask/",
            {"question": "Comment prévenir le paludisme ?"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_question_is_required_for_verified_users(self):
        user = get_user_model().objects.create_user(
            username="verified-assistant",
            password="StrongTestPassword!2026",
        )
        EmailVerification.objects.create(user=user, verified_at=timezone.now())
        self.client.force_authenticate(user=user)
        response = self.client.post("/api/ask/", {}, format="json")
        self.assertEqual(response.status_code, 400)

    @patch(
        "core.api_views.answer_from_approved_sources",
        return_value={
            "answer": "La réponse est fondée sur la source [S1].",
            "sources": [{"id": "source-id", "title": "Guide approuvé"}],
            "grounded": True,
        },
    )
    def test_returns_grounded_answer_and_sources(self, answer_mock):
        user = get_user_model().objects.create_user(
            username="verified-answer",
            password="StrongTestPassword!2026",
        )
        EmailVerification.objects.create(user=user, verified_at=timezone.now())
        self.client.force_authenticate(user=user)
        response = self.client.post(
            "/api/ask/",
            {"question": "Que faire en cas de fièvre ?"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["grounded"])
        self.assertEqual(len(response.data["sources"]), 1)
        answer_mock.assert_called_once_with("Que faire en cas de fièvre ?")

    @patch(
        "core.api_views.answer_from_approved_sources",
        side_effect=OllamaError("private upstream detail"),
    )
    def test_ollama_failure_returns_safe_service_error(self, answer_mock):
        user = get_user_model().objects.create_user(
            username="verified-error",
            password="StrongTestPassword!2026",
        )
        EmailVerification.objects.create(user=user, verified_at=timezone.now())
        self.client.force_authenticate(user=user)
        response = self.client.post(
            "/api/ask/",
            {"question": "Question de test"},
            format="json",
        )
        self.assertEqual(response.status_code, 503)
        self.assertFalse(response.data["grounded"])
        self.assertNotIn("private upstream detail", str(response.data))


class SourceReviewGovernanceTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.user_model = get_user_model()
        self.user = self.user_model.objects.create_user(
            username="editor",
            password="test-password",
            is_staff=True,
        )
        self.source = SourceDocument.objects.create(
            title="Guide de prévention",
            organization="Organisation de santé de test",
            content_text="Contenu documentaire de test.",
            review_notes="Vérifier la version et la date.",
        )
        self.model_admin = SourceDocumentAdmin(SourceDocument, admin.site)

    def make_request(self, user):
        request = self.factory.post("/admin/core/sourcedocument/")
        request.user = user
        request.session = {}
        request._messages = FallbackStorage(request)
        return request

    def test_approval_action_is_hidden_without_medical_permission(self):
        actions = self.model_admin.get_actions(self.make_request(self.user))
        self.assertNotIn("approve_sources", actions)
        self.assertNotIn("reject_sources", actions)

    def test_submission_and_approval_are_audited(self):
        request = self.make_request(self.user)
        self.model_admin.submit_for_review(request, SourceDocument.objects.filter(pk=self.source.pk))
        self.source.refresh_from_db()
        self.assertEqual(self.source.status, SourceDocument.Status.IN_REVIEW)

        permission = Permission.objects.get(
            content_type__app_label="core",
            codename="can_approve_medical_sources",
        )
        self.user.user_permissions.add(permission)
        request = self.make_request(self.user)
        actions = self.model_admin.get_actions(request)
        self.assertIn("approve_sources", actions)

        self.model_admin.approve_sources(request, SourceDocument.objects.filter(pk=self.source.pk))
        self.source.refresh_from_db()
        self.assertEqual(self.source.status, SourceDocument.Status.APPROVED)
        self.assertEqual(self.source.reviewer, self.user)
        self.assertIsNotNone(self.source.reviewed_at)

        events = list(self.source.review_events.order_by("created_at"))
        self.assertEqual(
            [event.action for event in events],
            [SourceReviewEvent.Action.SUBMITTED, SourceReviewEvent.Action.APPROVED],
        )
        self.assertEqual(events[0].from_status, SourceDocument.Status.DRAFT)
        self.assertEqual(events[0].to_status, SourceDocument.Status.IN_REVIEW)
        self.assertEqual(events[1].to_status, SourceDocument.Status.APPROVED)
        self.assertEqual(events[1].notes, "Vérifier la version et la date.")


    def test_source_without_organization_or_content_cannot_be_approved(self):
        permission = Permission.objects.get(
            content_type__app_label="core",
            codename="can_approve_medical_sources",
        )
        self.user.user_permissions.add(permission)
        self.source.organization = ""
        self.source.content_text = ""
        self.source.status = SourceDocument.Status.IN_REVIEW
        self.source.save(update_fields=["organization", "content_text", "status"])
        request = self.make_request(self.user)
        self.model_admin.approve_sources(
            request,
            SourceDocument.objects.filter(pk=self.source.pk),
        )
        self.source.refresh_from_db()
        self.assertEqual(self.source.status, SourceDocument.Status.IN_REVIEW)
        self.assertFalse(self.source.review_events.filter(action=SourceReviewEvent.Action.APPROVED).exists())

    def test_approved_source_content_is_read_only_in_admin(self):
        self.source.status = SourceDocument.Status.APPROVED
        self.source.save(update_fields=["status"])
        readonly = self.model_admin.get_readonly_fields(
            self.make_request(self.user),
            self.source,
        )
        self.assertIn("content_text", readonly)


    def test_archiving_source_removes_existing_chunks(self):
        self.source.status = SourceDocument.Status.APPROVED
        self.source.save(update_fields=["status"])
        SourceChunk.objects.create(
            source=self.source,
            chunk_index=0,
            content="Passage qui ne doit plus être récupérable.",
        )
        request = self.make_request(self.user)
        self.model_admin.archive_sources(
            request,
            SourceDocument.objects.filter(pk=self.source.pk),
        )
        self.source.refresh_from_db()
        self.assertEqual(self.source.status, SourceDocument.Status.ARCHIVED)
        self.assertFalse(self.source.chunks.exists())
        self.assertTrue(
            self.source.review_events.filter(action=SourceReviewEvent.Action.ARCHIVED).exists()
        )

    def test_source_deletion_is_disabled(self):
        request = self.make_request(self.user)
        self.assertFalse(self.model_admin.has_delete_permission(request, self.source))


class PdfImportCommandTests(TestCase):
    class FakePage:
        def extract_text(self):
            return "Recommandations générales de prévention. " * 12

    class FakeReader:
        is_encrypted = False

        def __init__(self, path, strict=False):
            self.pages = [PdfImportCommandTests.FakePage(), PdfImportCommandTests.FakePage()]

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.pdf_path = Path(self.temp_dir.name) / "guide.pdf"
        self.pdf_path.write_bytes(b"%PDF-1.7\nsynthetic test fixture")
        self.media_dir = TemporaryDirectory()
        self.addCleanup(self.media_dir.cleanup)
        self.media_override = override_settings(MEDIA_ROOT=self.media_dir.name)
        self.media_override.enable()
        self.addCleanup(self.media_override.disable)

    @patch("core.management.commands.import_source_pdf.PdfReader", FakeReader)
    def test_import_creates_draft_and_preserves_original_pdf(self):
        call_command(
            "import_source_pdf",
            file=str(self.pdf_path),
            title="Guide de test",
            organization="Organisation de test",
            url="https://example.org/guide",
        )
        source = SourceDocument.objects.get(title="Guide de test")
        self.assertEqual(source.status, SourceDocument.Status.DRAFT)
        self.assertEqual(source.page_count, 2)
        self.assertEqual(len(source.file_sha256), 64)
        self.assertTrue(source.source_file.name.endswith("guide.pdf"))
        self.assertGreater(len(source.content_text), 200)
        self.assertFalse(source.chunks.exists())

    @patch("core.management.commands.import_source_pdf.PdfReader", FakeReader)
    def test_duplicate_pdf_is_rejected(self):
        kwargs = {
            "file": str(self.pdf_path),
            "title": "Guide de test",
            "organization": "Organisation de test",
        }
        call_command("import_source_pdf", **kwargs)
        with self.assertRaises(CommandError):
            call_command("import_source_pdf", **kwargs)
        self.assertEqual(SourceDocument.objects.count(), 1)

    def test_non_pdf_file_is_rejected(self):
        self.pdf_path.write_bytes(b"not a pdf")
        with self.assertRaises(CommandError):
            call_command(
                "import_source_pdf",
                file=str(self.pdf_path),
                title="Document invalide",
                organization="Organisation de test",
            )
        self.assertEqual(SourceDocument.objects.count(), 0)


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", SITE_URL="https://app.example.org")
@patch("core.api_views.RegisterThrottle.allow_request", lambda self, request, view: True)
class AccountApiTests(TestCase):
    def setUp(self):
        mail.outbox = []
        self.client = APIClient()
        self.user_model = get_user_model()

    def register(self, email="personne@example.com", password="UnMotDePasse!2026"):
        return self.client.post(
            "/api/auth/register/",
            {
                "first_name": "Aminata",
                "last_name": "Diallo",
                "email": email,
                "password": password,
            },
            format="json",
        )

    def register_verified(self, email="personne@example.com", password="UnMotDePasse!2026"):
        response = self.register(email=email, password=password)
        self.assertEqual(response.status_code, 201)
        user = self.user_model.objects.get(email=email)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = email_verification_token_generator.make_token(user)
        verified = self.client.post(
            "/api/auth/email/verify/",
            {"uid": uid, "token": token},
            format="json",
        )
        self.assertEqual(verified.status_code, 200)
        login_response = self.client.post(
            "/api/auth/login/",
            {"email": email, "password": password},
            format="json",
        )
        self.assertEqual(login_response.status_code, 200)
        return user

    def test_registration_creates_unverified_account_and_sends_verification_email(self):
        response = self.register()
        self.assertEqual(response.status_code, 201)
        self.assertIn("confirmer votre adresse", response.data["detail"])
        user = self.user_model.objects.get(email="personne@example.com")
        self.assertTrue(user.is_active)
        self.assertIsNone(user.email_verification.verified_at)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(
            "https://app.example.org/email/verification",
            mail.outbox[0].alternatives[0][0],
        )
        self.assertIn("&token=", mail.outbox[0].body)
        self.assertNotIn("&amp;token=", mail.outbox[0].body)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 403)
        login_response = self.client.post(
            "/api/auth/login/",
            {"email": "personne@example.com", "password": "UnMotDePasse!2026"},
            format="json",
        )
        self.assertEqual(login_response.status_code, 403)

    def test_email_verification_activates_account_and_token_cannot_be_reused(self):
        self.register()
        user = self.user_model.objects.get(email="personne@example.com")
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = email_verification_token_generator.make_token(user)
        response = self.client.post(
            "/api/auth/email/verify/",
            {"uid": uid, "token": token},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.is_active)
        self.assertIsNotNone(user.email_verification.verified_at)
        replay = self.client.post(
            "/api/auth/email/verify/",
            {"uid": uid, "token": token},
            format="json",
        )
        self.assertEqual(replay.status_code, 200)
        self.assertIn("déjà été confirmée", replay.data["detail"])
        reset_attempt = self.client.post(
            "/api/auth/password/reset/confirm/",
            {"uid": uid, "token": token, "new_password": "AutreMotDePasse!2026"},
            format="json",
        )
        self.assertEqual(reset_attempt.status_code, 400)

    def test_email_verification_rejects_invalid_token(self):
        self.register()
        user = self.user_model.objects.get(email="personne@example.com")
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        response = self.client.post(
            "/api/auth/email/verify/",
            {"uid": uid, "token": "invalid-token"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        user.refresh_from_db()
        self.assertTrue(user.is_active)
        self.assertIsNone(user.email_verification.verified_at)

    def test_email_verification_does_not_reactivate_a_disabled_account(self):
        user = self.user_model.objects.create_user(
            username="disabled@example.com",
            email="disabled@example.com",
            password="UnMotDePasse!2026",
            is_active=False,
        )
        EmailVerification.objects.create(user=user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = email_verification_token_generator.make_token(user)
        response = self.client.post(
            "/api/auth/email/verify/",
            {"uid": uid, "token": token},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        user.refresh_from_db()
        self.assertFalse(user.is_active)
        self.assertIsNone(user.email_verification.verified_at)

    def test_resend_verification_uses_generic_response(self):
        self.register()
        response = self.client.post(
            "/api/auth/email/resend/",
            {"email": "personne@example.com"},
            format="json",
        )
        unknown = self.client.post(
            "/api/auth/email/resend/",
            {"email": "inconnu@example.com"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, unknown.data)
        self.assertEqual(len(mail.outbox), 2)

    def test_registration_rejects_duplicate_email(self):
        self.register()
        response = self.register()
        self.assertEqual(response.status_code, 400)

    def test_login_and_logout(self):
        self.user_model.objects.create_user(
            username="personne@example.com",
            email="personne@example.com",
            password="UnMotDePasse!2026",
        )
        response = self.client.post(
            "/api/auth/login/",
            {"email": "personne@example.com", "password": "UnMotDePasse!2026"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 200)
        self.assertEqual(self.client.post("/api/auth/logout/").status_code, 204)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 403)

    def test_profile_can_be_updated(self):
        self.register_verified()
        response = self.client.patch(
            "/api/auth/me/",
            {"first_name": "Mariama", "last_name": "Bah", "email": "personne@example.com"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["user"]["first_name"], "Mariama")
        self.assertEqual(response.data["user"]["email"], "personne@example.com")

    def test_profile_rejects_email_change_without_verification_flow(self):
        self.register_verified()
        response = self.client.patch(
            "/api/auth/me/",
            {"email": "nouvelle-adresse@example.com"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("confirmation dédiée", str(response.data))

    def test_password_change_checks_current_password_and_preserves_session(self):
        self.register_verified()
        response = self.client.post(
            "/api/auth/password/",
            {"current_password": "UnMotDePasse!2026", "new_password": "NouveauMotDePasse!2026"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 200)
        user = self.user_model.objects.get(email="personne@example.com")
        self.assertTrue(user.check_password("NouveauMotDePasse!2026"))

    def test_password_reset_request_sends_email_without_disclosing_unknown_addresses(self):
        self.user_model.objects.create_user(
            username="reset@example.com",
            email="reset@example.com",
            password="UnMotDePasse!2026",
        )
        response = self.client.post(
            "/api/auth/password/reset/",
            {"email": "reset@example.com"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(
            "https://app.example.org/mot-de-passe/reinitialiser",
            mail.outbox[0].alternatives[0][0],
        )
        self.assertIn("&token=", mail.outbox[0].body)
        self.assertNotIn("&amp;token=", mail.outbox[0].body)
        unknown = self.client.post(
            "/api/auth/password/reset/",
            {"email": "inconnu@example.com"},
            format="json",
        )
        self.assertEqual(unknown.status_code, 200)
        self.assertEqual(response.data, unknown.data)
        self.assertEqual(len(mail.outbox), 1)

    def test_password_reset_confirm_changes_password_and_invalidates_token(self):
        user = self.user_model.objects.create_user(
            username="reset@example.com",
            email="reset@example.com",
            password="UnMotDePasse!2026",
        )
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        response = self.client.post(
            "/api/auth/password/reset/confirm/",
            {
                "uid": uid,
                "token": token,
                "new_password": "MotDePasseRenouvele!2026",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.check_password("MotDePasseRenouvele!2026"))
        replay = self.client.post(
            "/api/auth/password/reset/confirm/",
            {
                "uid": uid,
                "token": token,
                "new_password": "EncoreUnMotDePasse!2026",
            },
            format="json",
        )
        self.assertEqual(replay.status_code, 400)

    def test_password_reset_confirm_rejects_invalid_token(self):
        user = self.user_model.objects.create_user(
            username="reset@example.com",
            email="reset@example.com",
            password="UnMotDePasse!2026",
        )
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        response = self.client.post(
            "/api/auth/password/reset/confirm/",
            {"uid": uid, "token": "invalid-token", "new_password": "NouveauMotDePasse!2026"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_profile_and_password_require_authentication(self):
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 403)
        response = self.client.post(
            "/api/auth/password/",
            {"current_password": "anything", "new_password": "NewPassword!2026"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)


@patch("core.api_views.RegisterThrottle.allow_request", lambda self, request, view: True)
class AccountCsrfTests(TestCase):
    def test_registration_requires_csrf_token(self):
        client = APIClient(enforce_csrf_checks=True)
        response = client.post(
            "/api/auth/register/",
            {
                "first_name": "Aminata",
                "last_name": "Diallo",
                "email": "csrf@example.com",
                "password": "UnMotDePasse!2026",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_csrf_endpoint_sets_cookie_for_account_forms(self):
        client = APIClient(enforce_csrf_checks=True)
        response = client.get("/api/auth/csrf/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("csrftoken", response.cookies)
        self.assertTrue(response.json()["csrfToken"])

    def test_registration_succeeds_with_csrf_token(self):
        client = APIClient(enforce_csrf_checks=True)
        csrf_response = client.get("/api/auth/csrf/")
        token = csrf_response.json()["csrfToken"]
        response = client.post(
            "/api/auth/register/",
            {
                "first_name": "Aminata",
                "last_name": "Diallo",
                "email": "csrf-valid@example.com",
                "password": "UnMotDePasse!2026",
            },
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 201)
