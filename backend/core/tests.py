from unittest.mock import patch

from django.test import TestCase
from rest_framework.test import APIClient

from core.models import SourceDocument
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

    def test_only_approved_sources_are_listed(self):
        response = self.client.get("/api/sources/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["title"], "Source approuvée")
        self.assertNotIn("content_text", response.data[0])


class AskQuestionApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_question_is_required(self):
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
        response = self.client.post(
            "/api/ask/",
            {"question": "Question de test"},
            format="json",
        )
        self.assertEqual(response.status_code, 503)
        self.assertFalse(response.data["grounded"])
        self.assertNotIn("private upstream detail", str(response.data))
