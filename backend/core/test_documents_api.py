import uuid
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from core.models import DocumentProcessingJob, SourceDocument
from core.document_processing import recover_stale_document_jobs


class FakePage:
    def extract_text(self):
        return "Texte documentaire de test sur la prévention et les informations de santé. " * 8


class FakeReader:
    is_encrypted = False

    def __init__(self, stream, strict=False):
        self.pages = [FakePage(), FakePage()]


@override_settings(MEDIA_ROOT="/tmp/guineahealthai-document-api-tests")
class ManagedDocumentApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = get_user_model().objects.create_user(
            username="document-admin",
            password="StrongTestPassword!2026",
            is_staff=True,
        )
        self.user = get_user_model().objects.create_user(
            username="regular-user",
            password="StrongTestPassword!2026",
            is_staff=False,
        )

    def upload(self, filename="guide.pdf", content=b"%PDF-1.7\ntest fixture"):
        return self.client.post(
            "/api/manage/documents/upload/",
            {
                "file": SimpleUploadedFile(filename, content, content_type="application/pdf"),
                "title": "Guide de prévention",
                "organization": "Organisation de test",
                "language": "fr",
                "document_type": "guideline",
            },
            format="multipart",
        )

    def test_document_endpoints_require_staff_account(self):
        self.client.force_authenticate(user=self.user)
        self.assertEqual(self.client.get("/api/manage/documents/").status_code, 403)
        self.assertEqual(self.upload().status_code, 403)

    def test_anonymous_user_cannot_list_or_upload_documents(self):
        self.assertIn(self.client.get("/api/manage/documents/").status_code, (401, 403))
        self.assertIn(self.upload().status_code, (401, 403))

    @patch("core.documents.PdfReader", FakeReader)
    def test_staff_upload_is_queued_and_document_stays_draft(self):
        self.client.force_authenticate(user=self.admin)
        response = self.upload()
        self.assertEqual(response.status_code, 202)
        source = SourceDocument.objects.get()
        self.assertEqual(source.status, SourceDocument.Status.DRAFT)
        self.assertEqual(source.created_by, self.admin)
        self.assertIsNone(source.page_count)
        stored_filename = source.source_file.name.rsplit("/", 1)[-1]
        self.assertTrue(stored_filename.startswith("guide"))
        self.assertTrue(stored_filename.endswith(".pdf"))
        self.assertEqual(source.content_text, "")
        self.assertEqual(response.data["source"]["chunk_count"], 0)
        self.assertEqual(response.data["source"]["processing"]["status"], DocumentProcessingJob.Status.QUEUED)
        self.assertFalse(response.data["source"]["has_extracted_text"])

    @patch("core.documents.PdfReader", FakeReader)
    def test_duplicate_upload_is_rejected(self):
        self.client.force_authenticate(user=self.admin)
        self.assertEqual(self.upload().status_code, 202)
        duplicate = self.upload()
        self.assertEqual(duplicate.status_code, 400)
        self.assertIn("déjà été importé", duplicate.data["detail"])
        self.assertEqual(SourceDocument.objects.count(), 1)

    def test_stale_document_job_is_requeued_with_a_new_attempt_available(self):
        self.client.force_authenticate(user=self.admin)
        self.assertEqual(self.upload().status_code, 202)
        job = DocumentProcessingJob.objects.get()
        job.status = DocumentProcessingJob.Status.RUNNING
        job.lease_id = uuid.uuid4()
        job.attempts = 1
        job.updated_at = timezone.now() - timedelta(hours=1)
        job.save(update_fields=["status", "lease_id", "attempts"])
        DocumentProcessingJob.objects.filter(pk=job.pk).update(updated_at=timezone.now() - timedelta(hours=1))

        self.assertEqual(recover_stale_document_jobs(), 1)

        job.refresh_from_db()
        self.assertEqual(job.status, DocumentProcessingJob.Status.QUEUED)
        self.assertEqual(job.step, DocumentProcessingJob.Step.QUEUED)
        self.assertIsNone(job.lease_id)
        self.assertIn("remise en file", job.error_message)

    def test_stale_document_job_at_retry_limit_is_failed(self):
        self.client.force_authenticate(user=self.admin)
        self.assertEqual(self.upload().status_code, 202)
        job = DocumentProcessingJob.objects.get()
        job.status = DocumentProcessingJob.Status.RUNNING
        job.lease_id = uuid.uuid4()
        job.attempts = job.max_attempts
        job.updated_at = timezone.now() - timedelta(hours=1)
        job.save(update_fields=["status", "lease_id", "attempts"])
        DocumentProcessingJob.objects.filter(pk=job.pk).update(updated_at=timezone.now() - timedelta(hours=1))

        self.assertEqual(recover_stale_document_jobs(), 1)

        job.refresh_from_db()
        self.assertEqual(job.status, DocumentProcessingJob.Status.FAILED)
        self.assertIsNone(job.lease_id)
        self.assertIn("Nombre maximal", job.error_message)

    def test_invalid_pdf_signature_is_rejected(self):
        self.client.force_authenticate(user=self.admin)
        response = self.upload(content=b"not a PDF file")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(SourceDocument.objects.count(), 0)

    def test_database_prevents_duplicate_non_empty_file_hashes(self):
        SourceDocument.objects.create(
            title="Premier document",
            file_sha256="a" * 64,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                SourceDocument.objects.create(
                    title="Document dupliqué",
                    file_sha256="a" * 64,
                )

    def test_database_allows_multiple_documents_without_file_hash(self):
        SourceDocument.objects.create(title="Document manuel 1")
        SourceDocument.objects.create(title="Document manuel 2")
        self.assertEqual(SourceDocument.objects.filter(file_sha256="").count(), 2)


    def test_failed_processing_job_can_be_retried_without_overwriting_history(self):
        self.client.force_authenticate(user=self.admin)
        self.assertEqual(self.upload().status_code, 202)
        source = SourceDocument.objects.get()
        first_job = DocumentProcessingJob.objects.get(source=source)
        first_job.status = DocumentProcessingJob.Status.FAILED
        first_job.error_message = "Erreur de test"
        first_job.save(update_fields=["status", "error_message"])

        response = self.client.post(f"/api/manage/documents/{source.pk}/retry/")

        self.assertEqual(response.status_code, 202)
        self.assertEqual(DocumentProcessingJob.objects.filter(source=source).count(), 2)
        self.assertEqual(first_job.status, DocumentProcessingJob.Status.FAILED)
        self.assertEqual(response.data["processing"]["status"], DocumentProcessingJob.Status.QUEUED)

    @patch("core.documents.PdfReader", FakeReader)
    def test_list_shows_processing_and_review_status_without_document_content(self):
        self.client.force_authenticate(user=self.admin)
        self.upload()
        response = self.client.get("/api/manage/documents/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["status"], SourceDocument.Status.DRAFT)
        self.assertNotIn("content_text", response.data[0])
        self.assertNotIn("source_file", response.data[0])
