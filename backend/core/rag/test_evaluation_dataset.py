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
                self.assertTrue(case["source_title"].strip())
                self.assertTrue(case["expected_pages"])
                self.assertTrue(case["answerable"])

    def test_cases_remain_pending_human_review(self):
        self.assertTrue(all(
            case["review_status"] == "pending_clinical_review"
            for case in self.cases
        ))
