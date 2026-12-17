from types import SimpleNamespace

from django.test import SimpleTestCase

from core.rag.retrieval import _merge_adjacent_chunks


class AdjacentChunkExpansionTests(SimpleTestCase):
    def make_chunk(self, source_id, chunk_index):
        return SimpleNamespace(
            source_id=source_id,
            chunk_index=chunk_index,
            content=f"{source_id}:{chunk_index}",
        )

    def test_expands_anchor_to_previous_and_next_chunks_in_order(self):
        chunks = [self.make_chunk("doc-1", index) for index in range(5)]

        result = _merge_adjacent_chunks([chunks[2]], chunks)

        self.assertEqual([chunk.chunk_index for chunk in result], [1, 2, 3])
        self.assertEqual([chunk.content for chunk in result], [
            "doc-1:1", "doc-1:2", "doc-1:3"
        ])

    def test_deduplicates_overlapping_windows_for_same_document(self):
        chunks = [self.make_chunk("doc-1", index) for index in range(5)]

        result = _merge_adjacent_chunks([chunks[1], chunks[2]], chunks)

        self.assertEqual([chunk.chunk_index for chunk in result], [0, 1, 2, 3])
        self.assertEqual(len({chunk.chunk_index for chunk in result}), len(result))

    def test_does_not_mix_chunks_from_different_documents(self):
        anchor = self.make_chunk("doc-1", 2)
        candidates = [
            self.make_chunk("doc-1", 1),
            self.make_chunk("doc-1", 2),
            self.make_chunk("doc-1", 3),
            self.make_chunk("doc-2", 2),
        ]

        result = _merge_adjacent_chunks([anchor], candidates)

        self.assertEqual(
            [(chunk.source_id, chunk.chunk_index) for chunk in result],
            [("doc-1", 1), ("doc-1", 2), ("doc-1", 3)],
        )

    def test_keeps_anchor_when_neighbor_query_does_not_return_it(self):
        anchor = self.make_chunk("doc-1", 0)

        result = _merge_adjacent_chunks([anchor], [])

        self.assertEqual(result, [anchor])

    def test_keeps_other_semantic_anchors_outside_expanded_windows(self):
        first_anchor = self.make_chunk("doc-1", 1)
        second_anchor = self.make_chunk("doc-1", 8)
        nearby = [self.make_chunk("doc-1", index) for index in range(3)]

        result = _merge_adjacent_chunks([first_anchor, second_anchor], nearby)

        self.assertEqual([chunk.chunk_index for chunk in result], [0, 1, 2, 8])
