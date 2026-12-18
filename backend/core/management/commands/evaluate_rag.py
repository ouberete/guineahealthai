import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from pgvector.django import CosineDistance

from core.models import SourceChunk, SourceDocument
from core.rag.ollama import EMBEDDING_DIMENSIONS, OllamaError, embed_texts
from core.rag.retrieval import _max_cosine_distance, expand_context


DEFAULT_DATASET = Path(__file__).resolve().parents[2] / "rag" / "evaluation_dataset.jsonl"
APPROVED_FOR_EVALUATION = "approved_for_evaluation"


class Command(BaseCommand):
    help = "Evaluate approved RAG retrieval cases; read-only and does not generate answers."

    def add_arguments(self, parser):
        parser.add_argument("--dataset", default=str(DEFAULT_DATASET))
        parser.add_argument("--k", type=int, default=5)

    def _load_cases(self, dataset_path):
        cases = []
        seen_ids = set()
        try:
            lines = dataset_path.read_text(encoding="utf-8").splitlines()
            for line_number, line in enumerate(lines, start=1):
                if not line.strip():
                    continue
                item = json.loads(line)
                required = {
                    "id", "question", "language", "source_title", "expected_pages",
                    "answerable", "expected_evidence", "review_status",
                }
                if not isinstance(item, dict) or not required.issubset(item):
                    raise ValueError(f"Line {line_number}: missing required fields")
                if not isinstance(item["id"], str) or not item["id"].strip() or item["id"] in seen_ids:
                    raise ValueError(f"Line {line_number}: case id must be non-empty and unique")
                seen_ids.add(item["id"])
                if not isinstance(item["question"], str) or not item["question"].strip():
                    raise ValueError(f"Line {line_number}: question must be non-empty")
                if not isinstance(item["answerable"], bool):
                    raise ValueError(f"Line {line_number}: answerable must be boolean")
                if not isinstance(item["expected_pages"], list):
                    raise ValueError(f"Line {line_number}: expected_pages must be a list")
                if item["answerable"]:
                    if not isinstance(item["source_title"], str) or not item["source_title"].strip():
                        raise ValueError(f"Line {line_number}: answerable cases need a source_title")
                    if not item["expected_pages"] or any(
                        not isinstance(page, int) or page < 1 for page in item["expected_pages"]
                    ):
                        raise ValueError(f"Line {line_number}: answerable cases need positive expected page numbers")
                    required_pages = item.get("required_pages", [])
                    if not isinstance(required_pages, list) or any(
                        not isinstance(page, int) or page < 1 for page in required_pages
                    ) or not set(required_pages).issubset(set(item["expected_pages"])):
                        raise ValueError(
                            f"Line {line_number}: required_pages must be positive expected page numbers"
                        )
                elif item["source_title"] is not None or item["expected_pages"]:
                    raise ValueError(
                        f"Line {line_number}: unanswerable cases must use source_title=null and expected_pages=[]"
                    )
                if item["review_status"] != APPROVED_FOR_EVALUATION:
                    raise ValueError(
                        f"Line {line_number}: case {item['id']} is not approved for evaluation; "
                        f"expected review_status={APPROVED_FOR_EVALUATION!r}"
                    )
                cases.append(item)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            raise CommandError(f"Invalid evaluation dataset: {exc}") from exc
        if not cases:
            raise CommandError("Evaluation dataset is empty")
        if not any(item["answerable"] for item in cases):
            raise CommandError("Evaluation dataset must contain at least one answerable case")
        return cases

    def handle(self, *args, **options):
        k = options["k"]
        if k < 1 or k > 20:
            raise CommandError("--k must be between 1 and 20")
        dataset_path = Path(options["dataset"])
        if not dataset_path.is_file():
            raise CommandError(f"Evaluation dataset not found: {dataset_path}")
        cases = self._load_cases(dataset_path)

        try:
            vectors = embed_texts([item["question"] for item in cases])
            if len(vectors) != len(cases) or any(len(vector) != EMBEDDING_DIMENSIONS for vector in vectors):
                raise OllamaError("Embedding count or dimension mismatch in evaluation queries")
            max_distance = _max_cosine_distance()
        except OllamaError as exc:
            raise CommandError(str(exc)) from exc

        answerable_cases = [item for item in cases if item["answerable"]]
        unanswerable_cases = [item for item in cases if not item["answerable"]]
        reciprocal_ranks = []
        hit_at_1 = 0
        hit_at_k = 0
        abstentions = 0
        false_retrievals = 0
        complete_evidence_at_k = 0
        expanded_complete_evidence = 0
        details = []
        for item, vector in zip(cases, vectors):
            matches = list(
                SourceChunk.objects
                .filter(source__status=SourceDocument.Status.APPROVED, embedding__isnull=False)
                .annotate(distance=CosineDistance("embedding", vector))
                .filter(distance__lte=max_distance)
                .select_related("source")
                .order_by("distance")[:k]
            )
            expanded_matches = expand_context(matches) if matches else []
            if item["answerable"]:
                rank = None
                page_first_ranks = {}
                for index, chunk in enumerate(matches, start=1):
                    same_source = chunk.source.title == item["source_title"]
                    page = chunk.page_start
                    page_hit = page in item["expected_pages"] if page is not None else False
                    if same_source and page_hit:
                        if rank is None:
                            rank = index
                        page_first_ranks.setdefault(page, index)
                required_pages = item.get("required_pages") or [item["expected_pages"][0]]
                complete_rank = (
                    max(page_first_ranks[page] for page in required_pages)
                    if all(page in page_first_ranks for page in required_pages)
                    else None
                )
                if rank == 1:
                    hit_at_1 += 1
                if rank is not None:
                    hit_at_k += 1
                if complete_rank is not None:
                    complete_evidence_at_k += 1
                expanded_pages = {
                    page
                    for chunk in expanded_matches
                    if chunk.source.title == item["source_title"]
                    for page in (
                        range(chunk.page_start, chunk.page_end + 1)
                        if chunk.page_start is not None and chunk.page_end is not None
                        else []
                    )
                }
                expanded_complete = set(required_pages).issubset(expanded_pages)
                if expanded_complete:
                    expanded_complete_evidence += 1
                reciprocal_ranks.append(1.0 / rank if rank is not None else 0.0)
                details.append((
                    item["id"],
                    f"rank={rank or '-'} complete_evidence_rank={complete_rank or '-'} "
                    f"expanded_complete={expanded_complete} expanded_chunks={len(expanded_matches)}",
                    len(matches),
                ))
            else:
                abstained = not matches
                if abstained:
                    abstentions += 1
                else:
                    false_retrievals += 1
                details.append((item["id"], "abstained" if abstained else "false_retrieval", len(matches)))

        answerable_count = len(answerable_cases)
        unanswerable_count = len(unanswerable_cases)
        self.stdout.write("RAG retrieval evaluation (no answer generation; read-only)")
        self.stdout.write(f"Dataset: {dataset_path}")
        self.stdout.write(
            f"Cases: {len(cases)} ({answerable_count} answerable, {unanswerable_count} unanswerable) "
            f"| cosine distance cutoff: {max_distance:.3f} | k: {k}"
        )
        self.stdout.write(f"Recall@1: {hit_at_1 / answerable_count:.3f} ({hit_at_1}/{answerable_count})")
        self.stdout.write(f"Recall@{k}: {hit_at_k / answerable_count:.3f} ({hit_at_k}/{answerable_count})")
        self.stdout.write(f"MRR@{k}: {sum(reciprocal_ranks) / answerable_count:.3f}")
        self.stdout.write(
            f"CompleteEvidence@{k}: {complete_evidence_at_k / answerable_count:.3f} "
            f"({complete_evidence_at_k}/{answerable_count})"
        )
        self.stdout.write(
            f"ExpandedCompleteEvidence@{k}: {expanded_complete_evidence / answerable_count:.3f} "
            f"({expanded_complete_evidence}/{answerable_count})"
        )
        if unanswerable_count:
            self.stdout.write(
                f"Retrieval abstention rate: {abstentions / unanswerable_count:.3f} "
                f"({abstentions}/{unanswerable_count})"
            )
            self.stdout.write(
                f"False retrieval rate: {false_retrievals / unanswerable_count:.3f} "
                f"({false_retrievals}/{unanswerable_count})"
            )
        self.stdout.write("Per-case results (case, result, retrieved count):")
        for case_id, result, retrieved_count in details:
            self.stdout.write(f"{case_id}: {result} retrieved={retrieved_count}")
        self.stdout.write(self.style.WARNING(
            "ExpandedCompleteEvidence measures page coverage after the same adjacent-chunk "
            "expansion used by production retrieval; it does not establish that the text entails the answer. "
            "Results depend on the approved dataset, corpus and distance threshold. "
            "Retrieval abstention is only a proxy; it does not test answer-generation abstention, "
            "clinical correctness, citation support or medical safety."
        ))
