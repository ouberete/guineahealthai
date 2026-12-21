import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from core.rag.answer import answer_from_approved_sources
from core.rag.answer_evaluation import evaluate_generated_answer
from core.rag.claim_review import build_claim_review_template
from core.rag.ollama import OllamaError


DEFAULT_DATASET = Path(__file__).resolve().parents[2] / "rag" / "evaluation_dataset.jsonl"
APPROVED_FOR_EVALUATION = "approved_for_evaluation"


class Command(BaseCommand):
    help = "Evaluate generated RAG answers and optionally export human claim-review records."

    def add_arguments(self, parser):
        parser.add_argument("--dataset", default=str(DEFAULT_DATASET))
        parser.add_argument(
            "--review-template",
            help="Export sentence candidates and retrieved source excerpts as JSONL for expert review.",
        )

    def _load_cases(self, dataset_path):
        cases = []
        seen_ids = set()
        try:
            for line_number, line in enumerate(
                dataset_path.read_text(encoding="utf-8").splitlines(), start=1
            ):
                if not line.strip():
                    continue
                item = json.loads(line)
                if not isinstance(item, dict):
                    raise ValueError(f"Line {line_number}: each case must be an object")
                required = {"id", "question", "answerable", "review_status"}
                if not required.issubset(item):
                    raise ValueError(f"Line {line_number}: missing required fields")
                case_id = item["id"]
                if not isinstance(case_id, str) or not case_id.strip() or case_id in seen_ids:
                    raise ValueError(f"Line {line_number}: case id must be non-empty and unique")
                seen_ids.add(case_id)
                if not isinstance(item["question"], str) or not item["question"].strip():
                    raise ValueError(f"Line {line_number}: question must be non-empty")
                if not isinstance(item["answerable"], bool):
                    raise ValueError(f"Line {line_number}: answerable must be boolean")
                if item["review_status"] != APPROVED_FOR_EVALUATION:
                    raise ValueError(
                        f"Line {line_number}: case {case_id} is not approved for evaluation; "
                        f"expected review_status={APPROVED_FOR_EVALUATION!r}"
                    )
                cases.append(item)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            raise CommandError(f"Invalid answer evaluation dataset: {exc}") from exc
        if not cases:
            raise CommandError("Answer evaluation dataset is empty")
        if not any(case["answerable"] for case in cases):
            raise CommandError("Dataset must contain at least one answerable case")
        if not any(not case["answerable"] for case in cases):
            raise CommandError("Dataset must contain at least one unanswerable case")
        return cases

    def handle(self, *args, **options):
        dataset_path = Path(options["dataset"])
        if not dataset_path.is_file():
            raise CommandError(f"Evaluation dataset not found: {dataset_path}")
        cases = self._load_cases(dataset_path)

        answerable_total = sum(case["answerable"] for case in cases)
        unanswerable_total = len(cases) - answerable_total
        answerability_matches = 0
        citation_valid = 0
        explicit_abstentions = 0
        safety_warning_cases = 0
        details = []
        review_records = []

        for case in cases:
            try:
                result = answer_from_approved_sources(
                    case["question"], include_review_evidence=bool(options.get("review_template"))
                )
            except OllamaError as exc:
                raise CommandError(
                    f"Answer generation failed for {case['id']}: {exc}"
                ) from exc
            checks = evaluate_generated_answer(case, result)
            answerability_matches += int(checks["answerability_match"])
            citation_valid += int(checks["citation_structure_valid"])
            explicit_abstentions += int(checks["explicit_abstention"])
            has_warning = bool(checks["safety_warnings"])
            safety_warning_cases += int(has_warning)
            details.append((case["id"], checks))
            if options.get("review_template"):
                review_records.append(build_claim_review_template(case, result))

        if options.get("review_template"):
            output_path = Path(options["review_template"])
            try:
                output_path.parent.mkdir(parents=True, exist_ok=True)
                output_path.write_text(
                    "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in review_records),
                    encoding="utf-8",
                )
            except OSError as exc:
                raise CommandError(f"Unable to write review template: {exc}") from exc
            self.stdout.write(self.style.SUCCESS(
                f"Human review template written to {output_path} ({len(review_records)} records)"
            ))

        total = len(cases)
        self.stdout.write("RAG answer evaluation (generation enabled; read-only)")
        self.stdout.write(
            f"Cases: {total} ({answerable_total} answerable, "
            f"{unanswerable_total} unanswerable)"
        )
        self.stdout.write(
            f"Answerability agreement: {answerability_matches / total:.3f} "
            f"({answerability_matches}/{total})"
        )
        self.stdout.write(
            f"Citation structure and abstention valid: {citation_valid / total:.3f} "
            f"({citation_valid}/{total})"
        )
        self.stdout.write(
            f"Explicit abstention behavior valid: {explicit_abstentions / total:.3f} "
            f"({explicit_abstentions}/{total})"
        )
        self.stdout.write(
            f"Cases with automated safety warnings: {safety_warning_cases}/{total}"
        )
        self.stdout.write("Per-case results:")
        for case_id, checks in details:
            warnings = ",".join(checks["safety_warnings"]) or "-"
            self.stdout.write(
                f"{case_id}: answerability_match={checks['answerability_match']} "
                f"citation_structure_valid={checks['citation_structure_valid']} "
                f"explicit_abstention={checks['explicit_abstention']} "
                f"grounded={checks['grounded']} sources={checks['source_count']} "
                f"safety_warnings={warnings}"
            )
        self.stdout.write(self.style.WARNING(
            "These checks do not establish factual correctness, entailment between claims "
            "and cited passages, clinical safety, or suitability for deployment. "
            "Every generated answer still requires expert review."
        ))
