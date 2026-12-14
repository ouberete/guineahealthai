from django.test import SimpleTestCase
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
