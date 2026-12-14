def split_text(text: str, chunk_size: int = 1200, overlap: int = 180) -> list[str]:
    """Split text into deterministic overlapping character windows."""
    normalized = " ".join((text or "").split())
    if not normalized:
        return []
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Require chunk_size > overlap >= 0")
    chunks = []
    start = 0
    while start < len(normalized):
        end = min(start + chunk_size, len(normalized))
        # Prefer a nearby sentence/space boundary without producing tiny chunks.
        if end < len(normalized):
            boundary = max(normalized.rfind(". ", start, end), normalized.rfind("? ", start, end), normalized.rfind("! ", start, end), normalized.rfind(" ", start, end))
            if boundary > start + int(chunk_size * 0.65):
                end = boundary + 1
        piece = normalized[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(normalized):
            break
        start = max(start + 1, end - overlap)
    return chunks
