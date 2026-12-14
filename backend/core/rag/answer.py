import os
import httpx
from core.rag.retrieval import retrieve_context
from core.rag.ollama import OLLAMA_BASE_URL, OllamaError

CHAT_MODEL = os.getenv("OLLAMA_CHAT_MODEL", "medgemma2:e4b")

SYSTEM_PROMPT = """Tu es un assistant d'information générale, de prévention et d'orientation en santé pour le grand public en Guinée.
Tu n'es pas médecin et tu ne poses jamais de diagnostic. Tu ne prescris aucun médicament, dosage ou traitement personnalisé.
Utilise uniquement les informations présentes dans les extraits documentaires fournis. N'invente aucune recommandation, source, adresse ou numéro d'urgence.
Si les extraits ne permettent pas de répondre, dis clairement que les sources approuvées disponibles sont insuffisantes et recommande de consulter un professionnel de santé.
Ne présente jamais une hypothèse comme un fait. Pour une situation qui semble urgente, recommande une prise en charge médicale urgente sans retarder l'orientation par des questions.
Réponds en français clair et accessible. Cite les références par leur identifiant [S1], [S2], etc."""

def answer_from_approved_sources(question: str, limit: int = 5) -> dict:
    passages = retrieve_context(question, limit=limit)
    if not passages:
        return {
            "answer": "Je ne dispose pas de source approuvée suffisante pour répondre de manière fiable. Pour toute préoccupation de santé, adressez-vous à un professionnel de santé.",
            "sources": [],
            "grounded": False,
        }

    source_map = {}
    context_parts = []
    for passage in passages:
        source = passage.source
        key = str(source.id)
        if key not in source_map:
            source_map[key] = {
                "id": key,
                "title": source.title,
                "organization": source.organization,
                "url": source.url,
                "version": source.version,
                "reviewed_at": source.reviewed_at.isoformat() if source.reviewed_at else None,
            }
        label = f"S{len(source_map)}"
        context_parts.append(f"[{label}] {passage.content}")

    context = "\n\n".join(context_parts)
    user_prompt = (
        "Question de l'utilisateur :\n"
        f"{question.strip()}\n\n"
        "Extraits documentaires approuvés :\n"
        f"{context}\n\n"
        "Réponds uniquement à partir de ces extraits et cite les références [S1], [S2], etc."
    )
    try:
        response = httpx.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": CHAT_MODEL,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                "stream": False,
                "options": {"temperature": 0.1},
            },
            timeout=180.0,
        )
        response.raise_for_status()
        answer = response.json().get("message", {}).get("content", "").strip()
        if not answer:
            raise OllamaError("Ollama returned an empty answer")
    except (httpx.HTTPError, ValueError) as exc:
        raise OllamaError(f"Unable to generate answer with Ollama: {exc}") from exc

    return {
        "answer": answer,
        "sources": list(source_map.values()),
        "grounded": True,
    }
