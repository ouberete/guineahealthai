from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from core.document_processing import process_next_document_job
from core.models import DocumentProcessingJob, SourceChunk, SourceDocument
from core.rag.chunking import split_text_with_pages


class FakePage:
    def extract_text(self):
        return "Texte extrait pour vérifier le traitement documentaire et la segmentation. " * 8


class FakeReader:
    is_encrypted = False

    def __init__(self, stream, strict=False):
        self.pages = [FakePage(), FakePage()]


class EmptyPage:
    def extract_text(self):
        return ""


@override_settings(MEDIA_ROOT="/tmp/guineahealthai-processing-tests")
class DocumentProcessingWorkerTests(TestCase):
    def setUp(self):
        self.source = SourceDocument.objects.create(
            title="Guide de test",
            organization="Organisation",
            status=SourceDocument.Status.DRAFT,
        )
        self.source.source_file.save(
            "guide.pdf",
            SimpleUploadedFile("guide.pdf", b"%PDF-1.7\nfixture", content_type="application/pdf"),
        )
        self.job = DocumentProcessingJob.objects.create(source=self.source)

    @patch("core.document_processing.PdfReader", FakeReader)
    def test_worker_extracts_and_chunks_without_approving_or_embedding(self):
        self.assertTrue(process_next_document_job())

        self.source.refresh_from_db()
        self.job.refresh_from_db()
        chunks = list(SourceChunk.objects.filter(source=self.source))

        self.assertEqual(self.job.status, DocumentProcessingJob.Status.SUCCEEDED)
        self.assertEqual(self.job.step, DocumentProcessingJob.Step.COMPLETED)
        self.assertEqual(self.job.attempts, 1)
        self.assertEqual(self.source.status, SourceDocument.Status.DRAFT)
        self.assertEqual(self.source.page_count, 2)
        self.assertTrue(self.source.content_text.startswith("[Page 1]"))
        self.assertGreater(len(chunks), 0)
        self.assertTrue(all(chunk.embedding is None for chunk in chunks))
        self.assertTrue(all(chunk.page_start == chunk.page_end for chunk in chunks))

    @patch("core.document_processing.PdfReader", FakeReader)
    def test_worker_records_failure_and_preserves_draft_status(self):
        with patch("core.document_processing.MIN_TEXT_CHARS", 100000):
            self.assertTrue(process_next_document_job())

        self.job.refresh_from_db()
        self.source.refresh_from_db()
        self.assertEqual(self.job.status, DocumentProcessingJob.Status.FAILED)
        self.assertIn("Texte extrait insuffisant", self.job.error_message)
        self.assertEqual(self.source.status, SourceDocument.Status.DRAFT)
        self.assertEqual(self.source.content_text, "")

    @patch("core.document_processing.PdfReader", FakeReader)
    def test_worker_persists_warning_for_pages_without_extractable_text(self):
        class PartialReader(FakeReader):
            def __init__(self, stream, strict=False):
                self.pages = [FakePage(), EmptyPage()]

        with patch("core.document_processing.PdfReader", PartialReader):
            self.assertTrue(process_next_document_job())

        self.job.refresh_from_db()
        self.source.refresh_from_db()
        self.assertEqual(self.job.status, DocumentProcessingJob.Status.SUCCEEDED)
        self.assertEqual(self.source.status, SourceDocument.Status.DRAFT)
        self.assertTrue(any("page" in warning.lower() and "2" in warning for warning in self.job.warnings))
        self.assertTrue(any("couverture textuelle faible" in warning.lower() for warning in self.job.warnings))

    def test_worker_rejects_encrypted_pdf_with_explicit_error(self):
        class EncryptedReader(FakeReader):
            is_encrypted = True

        with patch("core.document_processing.PdfReader", EncryptedReader):
            self.assertTrue(process_next_document_job())

        self.job.refresh_from_db()
        self.source.refresh_from_db()
        self.assertEqual(self.job.status, DocumentProcessingJob.Status.FAILED)
        self.assertIn("chiffrés ou protégés", self.job.error_message)
        self.assertEqual(self.source.status, SourceDocument.Status.DRAFT)

    def test_worker_returns_false_when_queue_is_empty(self):
        self.job.delete()
        self.assertFalse(process_next_document_job())


class PageAwareChunkingTests(TestCase):
    def test_chunks_never_cross_page_boundaries(self):
        page_one = "alpha " * 300
        page_two = "bravo " * 300

        chunks = split_text_with_pages(
            f"[Page 1]\n{page_one}\n[Page 2]\n{page_two}"
        )

        self.assertGreater(len(chunks), 2)
        self.assertTrue(all(page_start == page_end for _, page_start, page_end in chunks))
        self.assertTrue(all(
            (page == 1 and "bravo" not in content)
            or (page == 2 and "alpha" not in content)
            for content, page, _ in chunks
        ))
        self.assertEqual({page for _, page, _ in chunks}, {1, 2})

    def test_empty_pages_do_not_create_empty_chunks(self):
        chunks = split_text_with_pages(
            "[Page 1]\n\n[Page 2]\nContenu exploitable de la deuxième page."
        )

        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0][1:], (2, 2))
        self.assertIn("Contenu exploitable", chunks[0][0])
