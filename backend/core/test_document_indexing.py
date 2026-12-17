from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from core.models import SourceChunk, SourceDocument
from core.rag.ollama import OllamaError


class ApprovedSourceIndexingTests(TestCase):
    def setUp(self):
        self.approved = SourceDocument.objects.create(
            title="Source approuvée",
            organization="Organisme de test",
            status=SourceDocument.Status.APPROVED,
            content_text="[Page 1]\n" + ("Texte de prévention et de santé. " * 180),
        )
        self.draft = SourceDocument.objects.create(
            title="Brouillon",
            organization="Organisme de test",
            status=SourceDocument.Status.DRAFT,
            content_text="[Page 1]\n" + ("Texte non approuvé. " * 100),
        )

    @patch("core.management.commands.index_approved_sources.embed_texts")
    def test_only_approved_sources_are_embedded_and_chunks_keep_page_metadata(self, embed):
        embed.side_effect = lambda texts: [[0.1] * 1024 for _ in texts]

        call_command("index_approved_sources", batch_size=2)

        chunks = list(SourceChunk.objects.filter(source=self.approved))
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(chunk.page_start == 1 and chunk.page_end == 1 for chunk in chunks))
        self.assertTrue(all(len(chunk.embedding) == 1024 for chunk in chunks))
        self.assertTrue(all(chunk.embedding_model == 'bge-m3:latest' for chunk in chunks))
        self.assertFalse(SourceChunk.objects.filter(source=self.draft).exists())
        self.assertEqual(sum(len(args.args[0]) for args in embed.call_args_list), len(chunks))

    @patch("core.management.commands.index_approved_sources.embed_texts")
    def test_failed_embedding_does_not_delete_existing_chunks(self, embed):
        previous = SourceChunk.objects.create(
            source=self.approved,
            chunk_index=0,
            content="Index précédent à préserver.",
        )
        embed.side_effect = OllamaError("embedding service unavailable")

        with self.assertRaises(CommandError):
            call_command("index_approved_sources")

        self.assertTrue(SourceChunk.objects.filter(pk=previous.pk).exists())

    @patch("core.management.commands.index_approved_sources.embed_texts")
    def test_invalid_embedding_dimension_does_not_replace_existing_chunks(self, embed):
        previous = SourceChunk.objects.create(
            source=self.approved,
            chunk_index=0,
            content="Index précédent à préserver.",
        )
        embed.side_effect = lambda texts: [[0.1] * 768 for _ in texts]

        with self.assertRaises(CommandError):
            call_command("index_approved_sources")

        self.assertTrue(SourceChunk.objects.filter(pk=previous.pk).exists())

    def test_batch_size_is_validated(self):
        with self.assertRaises(CommandError):
            call_command("index_approved_sources", batch_size=0)
