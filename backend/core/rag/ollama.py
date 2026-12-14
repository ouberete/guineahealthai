import os
import httpx

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://host.docker.internal:11434").rstrip("/")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "bge-m3:latest")

class OllamaError(RuntimeError):
    pass

def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    try:
        response = httpx.post(
            f"{OLLAMA_BASE_URL}/api/embed",
            json={"model": OLLAMA_EMBED_MODEL, "input": texts},
            timeout=180.0,
        )
        response.raise_for_status()
        payload = response.json()
        embeddings = payload.get("embeddings")
        if not isinstance(embeddings, list) or len(embeddings) != len(texts):
            raise OllamaError("Unexpected embedding response from Ollama")
        if not embeddings or not isinstance(embeddings[0], list):
            raise OllamaError("Ollama returned an invalid embedding vector")
        return embeddings
    except (httpx.HTTPError, ValueError) as exc:
        raise OllamaError(f"Unable to request embeddings from Ollama: {exc}") from exc
