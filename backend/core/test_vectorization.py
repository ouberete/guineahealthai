import uuid
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from core.models import SourceChunk, SourceDocument, VectorizationChunk, VectorizationJob
from core.rag.ollama import OllamaError
from core.vectorization import process_next_vectorization_job, recover_stale_vectorization_jobs


class VectorizationWorkerTests(TestCase):
    def setUp(self):
        self.source = SourceDocument.objects.create(
            title="Guide approuvé",
            organization="Organisation",
            status=SourceDocument.Status.APPROVED,
            content_text="Contenu extrait.",
        )
        self.chunks = [
            SourceChunk.objects.create(
                source=self.source,
                chunk_index=index,
                content=f"Passage documentaire {index}",
                embedding=[0.05] * 1024,
            )
            for index in range(2)
        ]
        self.job = VectorizationJob.objects.create(
            source=self.source,
            model_name="bge-m3:latest",
            total_chunks=2,
            batch_size=1,
        )

    @patch("core.vectorization.embed_texts")
    def test_worker_stages_then_atomically_activates_all_vectors(self, embed):
        embed.side_effect = [[[0.1] * 1024], [[0.2] * 1024]]

        self.assertTrue(process_next_vectorization_job())

        self.job.refresh_from_db()
        for chunk in self.chunks:
            chunk.refresh_from_db()
        self.assertEqual(self.job.status, VectorizationJob.Status.SUCCEEDED)
        self.assertEqual(self.job.processed_chunks, 2)
        self.assertEqual(self.chunks[0].embedding[0], 0.1)
        self.assertEqual(self.chunks[1].embedding[0], 0.2)
        self.assertEqual(self.chunks[0].embedding_model, 'bge-m3:latest')
        self.assertEqual(self.chunks[1].embedding_model, 'bge-m3:latest')
        self.assertEqual(VectorizationChunk.objects.count(), 0)
        self.assertEqual(embed.call_count, 2)

    @patch("core.vectorization.embed_texts", side_effect=OllamaError("Ollama indisponible"))
    def test_failed_job_preserves_previous_active_vectors(self, embed):
        self.assertTrue(process_next_vectorization_job())

        self.job.refresh_from_db()
        for chunk in self.chunks:
            chunk.refresh_from_db()
        self.assertEqual(self.job.status, VectorizationJob.Status.FAILED)
        self.assertIn("Ollama indisponible", self.job.error_message)
        self.assertEqual(self.chunks[0].embedding[0], 0.05)
        self.assertEqual(self.chunks[1].embedding[0], 0.05)
        self.assertEqual(VectorizationChunk.objects.count(), 0)


    @patch("core.vectorization.embed_texts")
    def test_changed_chunk_content_prevents_activation_of_staged_vectors(self, embed):
        def change_content(texts, model=None):
            SourceChunk.objects.filter(pk=self.chunks[0].pk).update(content="Contenu modifié pendant le traitement.")
            return [[0.3] * 1024 for _ in texts]

        embed.side_effect = change_content
        self.assertTrue(process_next_vectorization_job())

        self.job.refresh_from_db()
        self.chunks[0].refresh_from_db()
        self.chunks[1].refresh_from_db()
        self.assertEqual(self.job.status, VectorizationJob.Status.FAILED)
        self.assertIn("contenu d’un chunk a changé", self.job.error_message)
        self.assertEqual(self.chunks[0].embedding[0], 0.05)
        self.assertEqual(self.chunks[1].embedding[0], 0.05)
        self.assertEqual(VectorizationChunk.objects.count(), 0)

    def test_stale_running_job_is_requeued_and_staging_is_discarded(self):
        self.job.status = VectorizationJob.Status.RUNNING
        self.job.lease_id = uuid.uuid4()
        self.job.attempts = 1
        self.job.updated_at = timezone.now() - timedelta(hours=1)
        self.job.save(update_fields=["status", "lease_id", "attempts"])
        VectorizationJob.objects.filter(pk=self.job.pk).update(updated_at=timezone.now() - timedelta(hours=1))
        VectorizationChunk.objects.create(
            job=self.job,
            source_chunk=self.chunks[0],
            embedding=[0.3] * 1024,
            content_sha256="a" * 64,
        )

        self.assertEqual(recover_stale_vectorization_jobs(), 1)

        self.job.refresh_from_db()
        self.assertEqual(self.job.status, VectorizationJob.Status.QUEUED)
        self.assertIsNone(self.job.lease_id)
        self.assertEqual(self.job.processed_chunks, 0)
        self.assertEqual(VectorizationChunk.objects.count(), 0)
        self.assertEqual(self.chunks[0].embedding[0], 0.05)

    def test_stale_job_at_retry_limit_is_closed_as_failed(self):
        self.job.status = VectorizationJob.Status.RUNNING
        self.job.lease_id = uuid.uuid4()
        self.job.attempts = self.job.max_attempts
        self.job.updated_at = timezone.now() - timedelta(hours=1)
        self.job.save(update_fields=["status", "lease_id", "attempts"])
        VectorizationJob.objects.filter(pk=self.job.pk).update(updated_at=timezone.now() - timedelta(hours=1))

        self.assertEqual(recover_stale_vectorization_jobs(), 1)

        self.job.refresh_from_db()
        self.assertEqual(self.job.status, VectorizationJob.Status.FAILED)
        self.assertIsNone(self.job.lease_id)
        self.assertIn("Nombre maximal", self.job.error_message)

    def test_worker_does_nothing_when_queue_is_empty(self):
        self.job.delete()
        self.assertFalse(process_next_vectorization_job())


class VectorizationApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = get_user_model().objects.create_user(
            username="vector-admin",
            password="StrongTestPassword!2026",
            is_staff=True,
        )
        self.source = SourceDocument.objects.create(
            title="Guide de test",
            organization="Organisation",
            status=SourceDocument.Status.APPROVED,
            content_text="Texte extrait.",
        )
        SourceChunk.objects.create(
            source=self.source,
            chunk_index=0,
            content="Contenu du chunk.",
        )

    def test_only_staff_can_start_vectorization(self):
        response = self.client.post(f"/api/manage/documents/{self.source.pk}/vectorize/")
        self.assertIn(response.status_code, (401, 403))
        self.assertEqual(VectorizationJob.objects.count(), 0)

    def test_approved_document_can_be_queued_with_model_and_batch_metadata(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            f"/api/manage/documents/{self.source.pk}/vectorize/",
            {"batch_size": 4},
            format="json",
        )

        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.data["job"]["status"], VectorizationJob.Status.QUEUED)
        self.assertEqual(response.data["job"]["total_chunks"], 1)
        self.assertEqual(response.data["job"]["batch_size"], 4)
        self.assertEqual(response.data["job"]["embedding_dimensions"], 1024)

    def test_draft_document_cannot_be_vectorized(self):
        self.client.force_authenticate(user=self.admin)
        self.source.status = SourceDocument.Status.DRAFT
        self.source.save(update_fields=["status"])

        response = self.client.post(f"/api/manage/documents/{self.source.pk}/vectorize/")

        self.assertEqual(response.status_code, 409)
        self.assertEqual(VectorizationJob.objects.count(), 0)

    def test_second_active_job_for_same_document_is_rejected(self):
        self.client.force_authenticate(user=self.admin)
        VectorizationJob.objects.create(
            source=self.source,
            model_name="bge-m3:latest",
            total_chunks=1,
        )

        response = self.client.post(f"/api/manage/documents/{self.source.pk}/vectorize/")

        self.assertEqual(response.status_code, 409)
        self.assertEqual(VectorizationJob.objects.count(), 1)
