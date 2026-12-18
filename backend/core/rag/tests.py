from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from core.rag.answer import NO_SOURCE_ANSWER, answer_from_approved_sources
from core.rag.chunking import split_text, split_text_with_pages


class AnswerPromptPolicyTests(SimpleTestCase):
    def test_prompt_requires_source_only_answers_and_local_non_fabrication(self):
        from core.rag.answer import SYSTEM_PROMPT

        self.assertIn("exclusivement les informations présentes", SYSTEM_PROMPT)
        self.assertIn("N'invente aucune recommandation, source, adresse", SYSTEM_PROMPT)
        self.assertIn("Respecte les dates, populations, définitions, unités et limites", SYSTEM_PROMPT)

    def test_prompt_requires_direct_plain_language_and_claim_level_citations(self):
        from core.rag.answer import SYSTEM_PROMPT

        self.assertIn("Réponds dans la langue de la question", SYSTEM_PROMPT)
        self.assertIn("Commence par répondre directement à la question", SYSTEM_PROMPT)
        self.assertIn("chaque affirmation médicale importante juste après", SYSTEM_PROMPT)

    def test_prompt_prioritizes_urgent_orientation_without_delaying_for_questions(self):
        from core.rag.answer import SYSTEM_PROMPT

        self.assertIn("prise en charge médicale urgente immédiatement", SYSTEM_PROMPT)
        self.assertIn("sans retarder cette orientation par des questions", SYSTEM_PROMPT)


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

    def test_pdf_page_markers_are_preserved_as_chunk_metadata(self):
        text = "[Page 1]\n" + ("A" * 1500) + "\n[Page 2]\n" + ("B" * 1500)
        chunks = split_text_with_pages(text, chunk_size=1000, overlap=100)
        self.assertTrue(chunks)
        self.assertEqual({start for _, start, _ in chunks}, {1, 2})
        self.assertTrue(all(start == end for _, start, end in chunks))
        self.assertTrue(all(len(content) <= 1000 for content, _, _ in chunks))

    def test_plain_text_chunks_have_no_page_metadata(self):
        self.assertEqual(split_text_with_pages("Plain text."), [("Plain text.", None, None)])

    def test_repeated_page_markers_are_handled_independently(self):
        text = "[Page 1]\nFirst page.\n[Page 2]\nSecond page."
        self.assertEqual(
            split_text_with_pages(text),
            [("First page.", 1, 1), ("Second page.", 2, 2)],
        )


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
            page_start=4,
            page_end=4,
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
        self.assertEqual(result["sources"][0]["pages"], [4])
        self.assertNotIn("review_evidence", result)
        self.assertEqual(len(result["sources"]), 1)
        sent_context = post.call_args.kwargs["json"]["messages"][1]["content"]
        self.assertIn("[S1] [Page 4] Un passage documentaire vérifié.", sent_context)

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


class RetrievalRelevanceTests(SimpleTestCase):
    @patch("core.rag.retrieval.embed_texts")
    def test_blank_question_does_not_call_embedding_service(self, embed):
        from core.rag.retrieval import retrieve_context

        self.assertEqual(retrieve_context("   "), [])
        embed.assert_not_called()

    @patch.dict("os.environ", {"RAG_MAX_COSINE_DISTANCE": "0.42"})
    def test_configured_distance_is_used_as_a_retrieval_cutoff(self):
        from core.rag.retrieval import _max_cosine_distance

        self.assertEqual(_max_cosine_distance(), 0.42)

    @patch.dict("os.environ", {"RAG_MAX_COSINE_DISTANCE": "invalid"})
    def test_invalid_distance_configuration_fails_closed(self):
        from core.rag.retrieval import _max_cosine_distance
        from core.rag.ollama import OllamaError

        with self.assertRaises(OllamaError):
            _max_cosine_distance()

    @patch("core.rag.retrieval.embed_texts", return_value=[[0.0] * 1024])
    @patch("core.rag.retrieval.SourceChunk.objects.filter")
    def test_retrieval_excludes_passages_beyond_distance_cutoff(self, queryset, embed):
        from core.rag.retrieval import retrieve_context

        queryset.return_value.annotate.return_value.filter.return_value.select_related.return_value.order_by.return_value.__getitem__.return_value = []
        retrieve_context("Question de test")

        self.assertEqual(queryset.call_args.kwargs['embedding_model'], 'bge-m3:latest')
        queryset.return_value.annotate.return_value.filter.assert_called_once()
        kwargs = queryset.return_value.annotate.return_value.filter.call_args.kwargs
        self.assertEqual(kwargs, {"distance__lte": 0.55})


class ReviewEvidenceTests(SimpleTestCase):
    @patch("core.rag.answer.retrieve_context")
    @patch("core.rag.answer.httpx.post")
    def test_review_evidence_is_opt_in_and_contains_exact_passage_pages(self, post, retrieve):
        source = SimpleNamespace(
            id="source-2", title="Profil OMS", organization="OMS",
            url="https://example.org/profile", version="2025", reviewed_at=None,
        )
        passage = SimpleNamespace(
            source=source, content="Extrait documentaire intégral.", page_start=2, page_end=3,
        )
        retrieve.return_value = [passage]
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = {"message": {"content": "Réponse vérifiable [S1]."}}
        post.return_value = response

        result = answer_from_approved_sources("Question ?", include_review_evidence=True)

        self.assertEqual(result["review_evidence"], [{
            "label": "S1", "source_id": "source-2", "source_title": "Profil OMS",
            "page_start": 2, "page_end": 3, "quote": "Extrait documentaire intégral.",
        }])
