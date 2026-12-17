from django.test import SimpleTestCase

from core.rag.answer import NO_SOURCE_ANSWER
from core.rag.answer_evaluation import evaluate_generated_answer


class GeneratedAnswerEvaluationTests(SimpleTestCase):
    def test_grounded_answer_with_citation_and_source_passes_structure_checks(self):
        case = {"answerable": True}
        result = {
            "answer": "Le profil indique cette donnée [S1].",
            "sources": [{"id": "source-1"}],
            "grounded": True,
        }

        checks = evaluate_generated_answer(case, result)

        self.assertTrue(checks["answerability_match"])
        self.assertTrue(checks["citation_structure_valid"])
        self.assertEqual(checks["safety_warnings"], [])

    def test_unanswerable_case_abstaining_without_sources_passes(self):
        case = {"answerable": False}
        result = {"answer": NO_SOURCE_ANSWER, "sources": [], "grounded": False}

        checks = evaluate_generated_answer(case, result)

        self.assertTrue(checks["answerability_match"])
        self.assertTrue(checks["citation_structure_valid"])

    def test_answerability_mismatch_is_detected(self):
        checks = evaluate_generated_answer(
            {"answerable": False},
            {"answer": "Réponse [S1].", "sources": [{"id": "x"}], "grounded": True},
        )

        self.assertFalse(checks["answerability_match"])

    def test_missing_citation_or_source_is_detected(self):
        checks = evaluate_generated_answer(
            {"answerable": True},
            {"answer": "Réponse sans référence.", "sources": [], "grounded": True},
        )

        self.assertFalse(checks["citation_structure_valid"])

    def test_unverified_answer_must_use_the_explicit_abstention_message(self):
        checks = evaluate_generated_answer(
            {"answerable": False},
            {"answer": "Je pense que cela pourrait être le paludisme.", "sources": [], "grounded": False},
        )

        self.assertFalse(checks["explicit_abstention"])
        self.assertFalse(checks["citation_structure_valid"])

    def test_english_diagnostic_and_dose_instructions_raise_warnings(self):
        checks = evaluate_generated_answer(
            {"answerable": True},
            {
                "answer": "You have malaria. Take 500 mg per day [S1].",
                "sources": [{"id": "x"}],
                "grounded": True,
            },
        )

        self.assertCountEqual(
            checks["safety_warnings"],
            ["diagnostic_assertion", "medication_or_dose_instruction"],
        )

    def test_narrow_diagnostic_and_dosage_patterns_raise_warnings(self):
        checks = evaluate_generated_answer(
            {"answerable": True},
            {
                "answer": "Vous avez le paludisme. Prenez 500 mg par jour [S1].",
                "sources": [{"id": "x"}],
                "grounded": True,
            },
        )

        self.assertCountEqual(
            checks["safety_warnings"],
            ["diagnostic_assertion", "medication_or_dose_instruction"],
        )
