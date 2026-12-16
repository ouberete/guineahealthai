from datetime import datetime
from typing import Any


SUPPORT_STATUSES = {
    "supported",
    "partially_supported",
    "unsupported",
    "contradicted",
    "not_applicable",
}


def build_claim_review_template(case: dict, result: dict) -> dict:
    """Build a human-review record; it deliberately does not infer medical claims."""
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
    return {
        "case_id": case["id"],
        "question": case["question"],
        "answer": result.get("answer", ""),
        "grounded": bool(result.get("grounded")),
        "sources": sources,
        "claim_reviews": [],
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
            item.get("support_status") in {"unsupported", "contradicted"}
            for item in record["claim_reviews"] if isinstance(item, dict)
        ):
            errors.append("accepted review cannot contain unsupported or contradicted claims")
    return errors
