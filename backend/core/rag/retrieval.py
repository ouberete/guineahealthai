import os

from django.db.models import Q
from pgvector.django import CosineDistance

from core.models import SourceChunk
from core.rag.ollama import embed_texts, OllamaError, OLLAMA_EMBED_MODEL

# Initial technical guardrail; calibrate against a reviewed question set before
# production use. Lower cosine distance means a closer vector match.
DEFAULT_MAX_COSINE_DISTANCE = 0.55
MAX_EXPANSION_ANCHORS = 3
ADJACENT_CHUNK_WINDOW = 1


def _max_cosine_distance() -> float:
    raw_value = os.getenv(
        "RAG_MAX_COSINE_DISTANCE", str(DEFAULT_MAX_COSINE_DISTANCE)
    )
    try:
        value = float(raw_value)
    except (TypeError, ValueError) as exc:
        raise OllamaError("Invalid RAG_MAX_COSINE_DISTANCE configuration") from exc
    if not 0.0 < value <= 2.0:
        raise OllamaError("RAG_MAX_COSINE_DISTANCE must be between 0 and 2")
    return value


def _merge_adjacent_chunks(anchors, adjacent_chunks):
    """Merge neighboring chunks in document order without duplicates."""
    chunks_by_position = {
        (str(chunk.source_id), chunk.chunk_index): chunk
        for chunk in adjacent_chunks
    }
    merged = []
    seen = set()
    for anchor_index, anchor in enumerate(anchors):
        source_id = str(anchor.source_id)
        if anchor_index < MAX_EXPANSION_ANCHORS:
            indices = range(
                max(0, anchor.chunk_index - ADJACENT_CHUNK_WINDOW),
                anchor.chunk_index + ADJACENT_CHUNK_WINDOW + 1,
            )
        else:
            indices = (anchor.chunk_index,)
        for chunk_index in indices:
            key = (source_id, chunk_index)
            chunk = chunks_by_position.get(key)
            if chunk is None and chunk_index == anchor.chunk_index:
                chunk = anchor
            if chunk is not None and key not in seen:
                merged.append(chunk)
                seen.add(key)
    return merged


def expand_context(anchors):
    """Add adjacent approved chunks around the strongest semantic matches.

    All semantic anchors are preserved. Only the three strongest anchors are
    expanded, by one chunk on either side, to bound prompt growth.
    """
    anchors = list(anchors)
    if not anchors:
        return []

    expansion_anchors = anchors[:MAX_EXPANSION_ANCHORS]
    neighbor_filter = Q()
    for anchor in expansion_anchors:
        neighbor_filter |= Q(
            source_id=anchor.source_id,
            chunk_index__gte=max(0, anchor.chunk_index - ADJACENT_CHUNK_WINDOW),
            chunk_index__lte=anchor.chunk_index + ADJACENT_CHUNK_WINDOW,
        )

    adjacent_chunks = list(
        SourceChunk.objects
        .filter(
            neighbor_filter,
            embedding__isnull=False,
            embedding_model=OLLAMA_EMBED_MODEL,
            source__status="approved",
        )
        .select_related("source")
        .order_by("source_id", "chunk_index")
    )
    return _merge_adjacent_chunks(anchors, adjacent_chunks)


def retrieve_context(question: str, limit: int = 5):
    """Retrieve semantic matches and restore nearby document context."""
    if not question or not question.strip():
        return []
    query_vector = embed_texts([question.strip()])[0]
    if len(query_vector) != 1024:
        raise OllamaError("Embedding dimension mismatch: expected 1024 for bge-m3")
    max_distance = _max_cosine_distance()
    anchors = list(
        SourceChunk.objects
        .filter(embedding__isnull=False, embedding_model=OLLAMA_EMBED_MODEL, source__status="approved")
        .annotate(distance=CosineDistance("embedding", query_vector))
        .filter(distance__lte=max_distance)
        .select_related("source")
        .order_by("distance")[:limit]
    )
    return expand_context(anchors)
