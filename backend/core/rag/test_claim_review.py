from django.test import SimpleTestCase

from core.rag.claim_review import build_claim_review_template, validate_claim_review_record


class ClaimReviewTests(SimpleTestCase):
    def test_template_preserves_answer_and_source_pages_without_inventing_claims(self):
        record = build_claim_review_template(
            {"id": "GIN-001", "question": "Question ?"},
            {
                "answer": "Réponse [S1].",
                "grounded": True,
                "sources": [{
                    "id": "source-1", "title": "Profil OMS", "organization": "OMS",
                    "version": "2025", "url": "https://example.org", "pages": [1, 4],
                }],
            },
        )

        self.assertEqual(record["answer"], "Réponse [S1].")
        self.assertEqual(record["sources"][0]["pages"], [1, 4])
        self.assertEqual(record["claim_reviews"], [])
        self.assertEqual(record["review"]["overall_status"], "pending")

    def test_grounded_answer_requires_claim_level_review(self):
        record = build_claim_review_template(
            {"id": "GIN-001", "question": "Question ?"},
            {"answer": "Réponse [S1].", "grounded": True, "sources": []},
        )

        self.assertIn(
            "grounded answers require at least one reviewed claim",
            validate_claim_review_record(record),
        )

    def test_valid_review_record_passes(self):
        record = {
            "case_id": "GIN-001", "question": "Question ?", "answer": "Réponse [S1].",
            "grounded": True, "sources": [],
            "claim_reviews": [{
                "claim": "Affirmation médicale.",
                "citation_labels": ["S1"],
                "evidence_quote": "Extrait exact du document.",
                "source_title": "Profil OMS",
                "pages": [1],
                "support_status": "supported",
                "reviewer": "Relecteur qualifié",
                "reviewed_at": "2026-12-16",
            }],
            "review": {
                "reviewer": "Relecteur qualifié", "reviewed_at": "2026-12-16",
                "overall_status": "accepted", "notes": "",
            },
        }

        self.assertEqual(validate_claim_review_record(record), [])

    def test_accepted_review_rejects_unsupported_claim(self):
        record = {
            "case_id": "GIN-001", "question": "Question ?", "answer": "Réponse [S1].",
            "grounded": True, "sources": [],
            "claim_reviews": [{
                "claim": "Affirmation.", "citation_labels": ["S1"],
                "evidence_quote": "", "source_title": "Profil OMS", "pages": [],
                "support_status": "unsupported", "reviewer": "Expert", "reviewed_at": "2026-12-16",
            }],
            "review": {
                "reviewer": "Expert", "reviewed_at": "2026-12-16",
                "overall_status": "accepted", "notes": "",
            },
        }

        self.assertIn(
            "accepted review cannot contain unsupported or contradicted claims",
            validate_claim_review_record(record),
        )

    def test_invalid_status_and_missing_evidence_are_reported(self):
        record = {
            "case_id": "GIN-001", "question": "Question ?", "answer": "Réponse.",
            "grounded": True, "sources": [],
            "claim_reviews": [{
                "claim": "Affirmation.", "citation_labels": [], "evidence_quote": "",
                "source_title": "Profil OMS", "pages": [], "support_status": "maybe",
                "reviewer": "Expert", "reviewed_at": "2026-12-16",
            }],
            "review": {
                "reviewer": "Expert", "reviewed_at": "2026-12-16",
                "overall_status": "pending", "notes": "",
            },
        }

        errors = validate_claim_review_record(record)
        self.assertTrue(any("invalid support_status" in error for error in errors))
