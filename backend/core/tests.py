from django.test import TestCase
from rest_framework.test import APIClient
from .models import SourceDocument

class HealthEndpointTests(TestCase):
    def test_health_endpoint(self):
        response = self.client.get("/api/health/")
        self.assertIn(response.status_code, (200, 503))

class ApprovedSourcesApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        SourceDocument.objects.create(title="Source approuvée", status=SourceDocument.Status.APPROVED, content_text="Texte interne confidentiel")
        SourceDocument.objects.create(title="Brouillon", status=SourceDocument.Status.DRAFT)

    def test_only_approved_sources_are_listed(self):
        response = self.client.get("/api/sources/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["title"], "Source approuvée")
        self.assertNotIn("content_text", response.data[0])
