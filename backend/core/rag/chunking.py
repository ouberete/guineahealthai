import re

PAGE_MARKER = re.compile(r"(?m)^\s*\[Page\s+(\d+)\s*\]\s*$", re.IGNORECASE)


def _validate_sizes(chunk_size: int, overlap: int) -> None:
    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Require chunk_size > overlap >= 0")


def _split_normalized_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    normalized = " ".join((text or "").split())
    if not normalized:
        return []
    chunks = []
    start = 0
    while start < len(normalized):
        end = min(start + chunk_size, len(normalized))
        if end < len(normalized):
            boundary = max(
                normalized.rfind(". ", start, end),
                normalized.rfind("? ", start, end),
                normalized.rfind("! ", start, end),
                normalized.rfind(" ", start, end),
            )
            if boundary > start + int(chunk_size * 0.65):
                end = boundary + 1
        piece = normalized[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(normalized):
            break
        start = max(start + 1, end - overlap)
    return chunks


def split_text(text: str, chunk_size: int = 1200, overlap: int = 180) -> list[str]:
    """Split plain text into deterministic overlapping character windows."""
    _validate_sizes(chunk_size, overlap)
    return _split_normalized_text(text, chunk_size, overlap)


def split_text_with_pages(
    text: str, chunk_size: int = 1200, overlap: int = 180
) -> list[tuple[str, int | None, int | None]]:
    """Split extracted PDF text without crossing explicit page boundaries."""
    _validate_sizes(chunk_size, overlap)
    raw_text = text or ""
    markers = list(PAGE_MARKER.finditer(raw_text))
    if not markers:
        return [
            (chunk, None, None)
            for chunk in _split_normalized_text(raw_text, chunk_size, overlap)
        ]

    chunks = []
    for index, marker in enumerate(markers):
        page_number = int(marker.group(1))
        page_start = marker.end()
        page_end = markers[index + 1].start() if index + 1 < len(markers) else len(raw_text)
        page_text = raw_text[page_start:page_end]
        chunks.extend(
            (chunk, page_number, page_number)
            for chunk in _split_normalized_text(page_text, chunk_size, overlap)
        )
    return chunks
