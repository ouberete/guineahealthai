from pgvector.django import CosineDistance
from core.models import SourceChunk
from core.rag.ollama import embed_texts, OllamaError

def retrieve_context(question: str, limit: int = 5):
    if not question or not question.strip():
        return []
    query_vector = embed_texts([question.strip()])[0]
    if len(query_vector) != 1024:
        raise OllamaError("Embedding dimension mismatch: expected 1024 for bge-m3")
    return list(
        SourceChunk.objects
        .filter(embedding__isnull=False, source__status="approved")
        .annotate(distance=CosineDistance("embedding", query_vector))
        .select_related("source")
        .order_by("distance")[:limit]
    )
