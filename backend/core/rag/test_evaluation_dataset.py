import json
from pathlib import Path

from django.test import SimpleTestCase


DATASET_PATH = Path(__file__).resolve().parent / "evaluation_dataset.jsonl"


class RetrievalEvaluationDatasetTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.cases = [
            json.loads(line)
            for line in DATASET_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

    def test_dataset_has_unique_case_ids(self):
        ids = [case["id"] for case in self.cases]
        self.assertEqual(len(ids), len(set(ids)))

    def test_all_cases_have_required_retrieval_fields(self):
        required = {
            "id", "question", "language", "source_title", "expected_pages",
            "answerable", "expected_evidence", "review_status",
        }
        for case in self.cases:
            with self.subTest(case=case.get("id")):
                self.assertTrue(required.issubset(case))
                self.assertTrue(case["question"].strip())
                self.assertTrue(case["expected_evidence"].strip())
                self.assertIn(case["language"], {"fr", "en"})
                if case["answerable"]:
                    self.assertIsInstance(case["source_title"], str)
                    self.assertTrue(case["source_title"].strip())
                    self.assertTrue(case["expected_pages"])
                    self.assertTrue(all(
                        isinstance(page, int) and page > 0
                        for page in case["expected_pages"]
                    ))
                    required_pages = case.get("required_pages", [])
                    self.assertTrue(set(required_pages).issubset(set(case["expected_pages"])))
                else:
                    self.assertIsNone(case["source_title"])
                    self.assertEqual(case["expected_pages"], [])
                    self.assertNotIn("required_pages", case)

    def test_dataset_contains_answerable_and_unanswerable_cases(self):
        self.assertTrue(any(case["answerable"] for case in self.cases))
        self.assertTrue(any(not case["answerable"] for case in self.cases))

    def test_dataset_contains_multi_page_evidence_cases(self):
        self.assertTrue(any(
            len(case.get("required_pages", [])) > 1
            for case in self.cases if case["answerable"]
        ))

    def test_cases_remain_pending_human_review(self):
        self.assertTrue(all(
            case["review_status"] == "pending_clinical_review"
            for case in self.cases
        ))
