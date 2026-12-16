import re
from typing import Any


SUPPORT_STATUSES = {
    "pending",
    "supported",
    "partially_supported",
    "unsupported",
    "contradicted",
    "not_applicable",
}


def _sentence_candidates(answer: str) -> list[str]:
    """Split answer text into review candidates without asserting they are medical claims."""
    candidates = []
    for line in answer.splitlines():
        line = re.sub(r"^\s*(?:[-*•]+|\d+[.)])\s*", "", line).strip()
        if not line:
            continue
        parts = re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-ÖØ-Þ0-9])", line)
        candidates.extend(part.strip() for part in parts if part.strip())
    return candidates


def build_claim_review_template(case: dict, result: dict) -> dict:
    """Build human-review candidates and exact retrieved passages; never judge entailment."""
    sources = []
    for source in result.get("sources", []):
        sources.append({
            "source_id": source.get("id"),
            "title": source.get("title"),
            "organization": source.get("organization"),
            "version": source.get("version"),
            "url": source.get("url"),
            "pages": source.get("pages", []),
        })
    evidence = result.get("review_evidence", [])
    claim_reviews = []
    for candidate in _sentence_candidates(result.get("answer", "")):
        labels = sorted(set(re.findall(r"\[S(\d+)\]", candidate)), key=int)
        claim_reviews.append({
            "claim": candidate,
            "citation_labels": ["S" + label for label in labels],
            "evidence_quote": "",
            "source_title": "",
            "pages": [],
            "support_status": "pending",
            "reviewer": "",
            "reviewed_at": "",
            "evidence_candidates": [
                {
                    "citation_label": item.get("label"),
                    "source_id": item.get("source_id"),
                    "source_title": item.get("source_title"),
                    "pages": [page for page in range(
                        item["page_start"], item["page_end"] + 1
                    )] if item.get("page_start") is not None and item.get("page_end") is not None else [],
                    "quote": item.get("quote", ""),
                }
                for item in evidence if item.get("label") in ["S" + label for label in labels]
            ],
        })
    return {
        "case_id": case["id"],
        "question": case["question"],
        "answer": result.get("answer", ""),
        "grounded": bool(result.get("grounded")),
        "sources": sources,
        "claim_reviews": claim_reviews,
        "review": {
            "reviewer": "",
            "reviewed_at": "",
            "overall_status": "pending",
            "notes": "",
        },
    }


def validate_claim_review_record(record: Any) -> list[str]:
    """Validate completeness and controlled labels, not the truth of a review."""
    errors = []
    if not isinstance(record, dict):
        return ["record must be an object"]
    required = {"case_id", "question", "answer", "grounded", "sources", "claim_reviews", "review"}
    missing = sorted(required - set(record))
    if missing:
        return [f"missing fields: {', '.join(missing)}"]
    if not isinstance(record["claim_reviews"], list):
        return ["claim_reviews must be a list"]
    if record["grounded"] and not record["claim_reviews"]:
        errors.append("grounded answers require at least one reviewed claim")
    for index, item in enumerate(record["claim_reviews"], start=1):
        prefix = f"claim_reviews[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{prefix} must be an object")
            continue
        for field in ("claim", "citation_labels", "evidence_quote", "source_title", "pages", "support_status", "reviewer", "reviewed_at"):
            if field not in item:
                errors.append(f"{prefix} missing {field}")
        if item.get("support_status") not in SUPPORT_STATUSES:
            errors.append(f"{prefix} has invalid support_status")
        if not isinstance(item.get("citation_labels"), list):
            errors.append(f"{prefix} citation_labels must be a list")
        if not isinstance(item.get("pages"), list):
            errors.append(f"{prefix} pages must be a list")
        if item.get("support_status") in {"supported", "partially_supported", "contradicted"} and not item.get("evidence_quote"):
            errors.append(f"{prefix} requires an evidence_quote for this status")
        if item.get("support_status") == "pending" and item.get("reviewer") and not item.get("reviewed_at"):
            errors.append(f"{prefix} requires reviewed_at when a reviewer is set")
    review = record["review"]
    if not isinstance(review, dict):
        errors.append("review must be an object")
    else:
        if not review.get("reviewer"):
            errors.append("review.reviewer is required")
        if not review.get("reviewed_at"):
            errors.append("review.reviewed_at is required")
        if review.get("overall_status") not in {"pending", "accepted", "needs_revision", "rejected"}:
            errors.append("review.overall_status is invalid")
        if review.get("overall_status") == "accepted" and any(
            item.get("support_status") in {"pending", "unsupported", "contradicted"}
            for item in record["claim_reviews"] if isinstance(item, dict)
        ):
            errors.append("accepted review cannot contain pending, unsupported or contradicted claims")
    return errors
