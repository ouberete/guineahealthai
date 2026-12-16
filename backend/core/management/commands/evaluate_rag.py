import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from pgvector.django import CosineDistance

from core.models import SourceChunk, SourceDocument
from core.rag.ollama import EMBEDDING_DIMENSIONS, OllamaError, embed_texts
from core.rag.retrieval import _max_cosine_distance


DEFAULT_DATASET = Path(__file__).resolve().parents[2] / "rag" / "evaluation_dataset.jsonl"


class Command(BaseCommand):
    help = "Evaluate retrieval against a reviewed JSONL set; does not generate answers or modify sources."

    def add_arguments(self, parser):
        parser.add_argument("--dataset", default=str(DEFAULT_DATASET))
        parser.add_argument("--k", type=int, default=5)

    def handle(self, *args, **options):
        k = options["k"]
        if k < 1 or k > 20:
            raise CommandError("--k must be between 1 and 20")
        dataset_path = Path(options["dataset"])
        if not dataset_path.is_file():
            raise CommandError(f"Evaluation dataset not found: {dataset_path}")

        cases = []
        try:
            for line_number, line in enumerate(dataset_path.read_text(encoding="utf-8").splitlines(), start=1):
                if not line.strip():
                    continue
                item = json.loads(line)
                required = {"id", "question", "source_title", "expected_pages", "answerable"}
                if not required.issubset(item):
                    raise ValueError(f"Line {line_number}: missing required fields")
                if not isinstance(item["expected_pages"], list) or not item["expected_pages"]:
                    raise ValueError(f"Line {line_number}: expected_pages must be a non-empty list")
                cases.append(item)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            raise CommandError(f"Invalid evaluation dataset: {exc}") from exc

        if not cases:
            raise CommandError("Evaluation dataset is empty")
        if any(not item["answerable"] for item in cases):
            raise CommandError("This first evaluator version accepts answerable retrieval cases only")

        try:
            vectors = embed_texts([item["question"] for item in cases])
            if len(vectors) != len(cases) or any(len(vector) != EMBEDDING_DIMENSIONS for vector in vectors):
                raise OllamaError("Embedding count or dimension mismatch in evaluation queries")
            max_distance = _max_cosine_distance()
        except OllamaError as exc:
            raise CommandError(str(exc)) from exc

        reciprocal_ranks = []
        hit_at_1 = 0
        hit_at_k = 0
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
            rank = None
            for index, chunk in enumerate(matches, start=1):
                same_source = chunk.source.title == item["source_title"]
                page_hit = chunk.page_start in item["expected_pages"] if chunk.page_start is not None else False
                if same_source and page_hit:
                    rank = index
                    break
            if rank == 1:
                hit_at_1 += 1
            if rank is not None:
                hit_at_k += 1
                reciprocal_ranks.append(1.0 / rank)
            else:
                reciprocal_ranks.append(0.0)
            details.append((item["id"], rank, len(matches)))

        count = len(cases)
        self.stdout.write("RAG retrieval evaluation (no generation; read-only)")
        self.stdout.write(f"Dataset: {dataset_path}")
        self.stdout.write(f"Cases: {count} | cosine distance cutoff: {max_distance:.3f} | k: {k}")
        self.stdout.write(f"Recall@1: {hit_at_1 / count:.3f} ({hit_at_1}/{count})")
        self.stdout.write(f"Recall@{k}: {hit_at_k / count:.3f} ({hit_at_k}/{count})")
        self.stdout.write(f"MRR@{k}: {sum(reciprocal_ranks) / count:.3f}")
        self.stdout.write("Per-case results (case, first relevant rank, retrieved count):")
        for case_id, rank, retrieved_count in details:
            self.stdout.write(f"{case_id}: rank={rank or '-'} retrieved={retrieved_count}")
        self.stdout.write(self.style.WARNING(
            "Dataset cases are provisional and require review by a qualified malaria/clinical reviewer. "
            "Metrics are retrieval diagnostics, not evidence of clinical safety."
        ))
