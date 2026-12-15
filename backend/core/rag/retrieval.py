import os

from pgvector.django import CosineDistance

from core.models import SourceChunk
from core.rag.ollama import embed_texts, OllamaError

# Initial technical guardrail; calibrate against a reviewed question set before
# production use. Lower cosine distance means a closer vector match.
DEFAULT_MAX_COSINE_DISTANCE = 0.55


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


def retrieve_context(question: str, limit: int = 5):
    if not question or not question.strip():
        return []
    query_vector = embed_texts([question.strip()])[0]
    if len(query_vector) != 1024:
        raise OllamaError("Embedding dimension mismatch: expected 1024 for bge-m3")
    max_distance = _max_cosine_distance()
    return list(
        SourceChunk.objects
        .filter(embedding__isnull=False, source__status="approved")
        .annotate(distance=CosineDistance("embedding", query_vector))
        .filter(distance__lte=max_distance)
        .select_related("source")
        .order_by("distance")[:limit]
    )
