from django.test import SimpleTestCase

from core.rag.claim_review import build_claim_review_template, validate_claim_review_record


class ClaimReviewTests(SimpleTestCase):
    def test_template_preserves_answer_and_source_pages_without_inventing_claims(self):
        record = build_claim_review_template(
            {"id": "GIN-001", "question": "Question ?"},
            {
                "answer": "Réponse [S1].",
                "grounded": True,
                "review_evidence": [{
                    "label": "S1", "source_id": "source-1", "source_title": "Profil OMS",
                    "page_start": 4, "page_end": 4, "quote": "Extrait exact.",
                }],
                "sources": [{
                    "id": "source-1", "title": "Profil OMS", "organization": "OMS",
                    "version": "2025", "url": "https://example.org", "pages": [1, 4],
                }],
            },
        )

        self.assertEqual(record["answer"], "Réponse [S1].")
        self.assertEqual(record["sources"][0]["pages"], [1, 4])
        self.assertEqual(len(record["claim_reviews"]), 1)
        self.assertEqual(record["claim_reviews"][0]["support_status"], "pending")
        self.assertEqual(record["claim_reviews"][0]["evidence_candidates"][0]["pages"], [4])
        self.assertEqual(record["review"]["overall_status"], "pending")

    def test_grounded_answer_candidates_start_pending_and_require_reviewer(self):
        record = build_claim_review_template(
            {"id": "GIN-001", "question": "Question ?"},
            {"answer": "Réponse [S1].", "grounded": True, "sources": []},
        )

        self.assertEqual(record["claim_reviews"][0]["support_status"], "pending")
        self.assertIn("review.reviewer is required", validate_claim_review_record(record))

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
            "accepted review cannot contain pending, unsupported or contradicted claims",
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

    def test_answer_sentences_become_candidates_with_matching_evidence_only(self):
        record = build_claim_review_template(
            {"id": "GIN-002", "question": "Question ?"},
            {
                "answer": "Première affirmation [S1]. Deuxième phrase sans source.",
                "grounded": True,
                "sources": [{"id": "source-1", "title": "Profil OMS", "pages": [2]}],
                "review_evidence": [{
                    "label": "S1", "source_id": "source-1", "source_title": "Profil OMS",
                    "page_start": 2, "page_end": 2, "quote": "Passage exact de la page 2.",
                }],
            },
        )
        self.assertEqual(len(record["claim_reviews"]), 2)
        self.assertEqual(record["claim_reviews"][0]["citation_labels"], ["S1"])
        self.assertEqual(record["claim_reviews"][0]["evidence_candidates"][0]["quote"], "Passage exact de la page 2.")
        self.assertEqual(record["claim_reviews"][1]["citation_labels"], [])
        self.assertEqual(record["claim_reviews"][1]["evidence_candidates"], [])
