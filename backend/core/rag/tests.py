from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from core.rag.answer import NO_SOURCE_ANSWER, answer_from_approved_sources
from core.rag.chunking import split_text


class ChunkingTests(SimpleTestCase):
    def test_empty_text_returns_no_chunks(self):
        self.assertEqual(split_text("   "), [])

    def test_short_text_returns_single_chunk(self):
        self.assertEqual(split_text("Bonjour santé."), ["Bonjour santé."])

    def test_long_text_is_split_with_overlap(self):
        text = "A" * 2500
        chunks = split_text(text, chunk_size=1000, overlap=100)
        self.assertGreaterEqual(len(chunks), 2)
        self.assertTrue(all(len(chunk) <= 1000 for chunk in chunks))


class GroundedAnswerTests(SimpleTestCase):
    def setUp(self):
        self.source = SimpleNamespace(
            id="source-1",
            title="Guide de santé",
            organization="Organisation de santé",
            url="https://example.org/guide",
            version="2026",
            reviewed_at=None,
        )
        self.passage = SimpleNamespace(
            source=self.source,
            content="Un passage documentaire vérifié.",
        )
        self.mock_response = Mock()
        self.mock_response.raise_for_status.return_value = None

    @patch("core.rag.answer.retrieve_context")
    @patch("core.rag.answer.httpx.post")
    def test_valid_citation_returns_only_the_cited_source(self, post, retrieve):
        retrieve.return_value = [self.passage]
        self.mock_response.json.return_value = {
            "message": {"content": "Voici une information issue du guide [S1]."}
        }
        post.return_value = self.mock_response

        result = answer_from_approved_sources("Question de santé")

        self.assertTrue(result["grounded"])
        self.assertEqual(result["sources"][0]["id"], "source-1")
        self.assertEqual(len(result["sources"]), 1)

    @patch("core.rag.answer.retrieve_context")
    @patch("core.rag.answer.httpx.post")
    def test_answer_without_citation_is_not_marked_grounded(self, post, retrieve):
        retrieve.return_value = [self.passage]
        self.mock_response.json.return_value = {
            "message": {"content": "Voici une réponse sans référence."}
        }
        post.return_value = self.mock_response

        result = answer_from_approved_sources("Question de santé")

        self.assertFalse(result["grounded"])
        self.assertEqual(result["sources"], [])
        self.assertEqual(result["answer"], NO_SOURCE_ANSWER)

    @patch("core.rag.answer.retrieve_context")
    @patch("core.rag.answer.httpx.post")
    def test_unknown_citation_is_rejected(self, post, retrieve):
        retrieve.return_value = [self.passage]
        self.mock_response.json.return_value = {
            "message": {"content": "Réponse avec une fausse source [S9]."}
        }
        post.return_value = self.mock_response

        result = answer_from_approved_sources("Question de santé")

        self.assertFalse(result["grounded"])
        self.assertEqual(result["sources"], [])
        self.assertEqual(result["answer"], NO_SOURCE_ANSWER)
