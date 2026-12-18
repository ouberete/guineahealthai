from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.models import SourceDocument, SourceChunk
from core.rag.chunking import split_text_with_pages
from core.rag.ollama import embed_texts, OllamaError, OLLAMA_EMBED_MODEL


class Command(BaseCommand):
    help = "Create or refresh vector chunks for approved source documents."

    def add_arguments(self, parser):
        parser.add_argument("--batch-size", type=int, default=8)

    def handle(self, *args, **options):
        batch_size = options["batch_size"]
        if batch_size < 1 or batch_size > 64:
            raise CommandError("--batch-size must be between 1 and 64")

        sources = SourceDocument.objects.filter(
            status=SourceDocument.Status.APPROVED
        ).exclude(content_text="")
        total = 0
        for source in sources.iterator():
            pieces = split_text_with_pages(source.content_text)
            if not pieces:
                continue
            try:
                vectors = []
                for offset in range(0, len(pieces), batch_size):
                    batch = pieces[offset:offset + batch_size]
                    vectors.extend(embed_texts([piece[0] for piece in batch]))
            except OllamaError as exc:
                raise CommandError(str(exc)) from exc

            if len(vectors) != len(pieces) or any(len(vector) != 1024 for vector in vectors):
                raise CommandError(
                    "Embedding dimension mismatch: expected 1024 for bge-m3. "
                    "Check the installed Ollama model before indexing."
                )

            with transaction.atomic():
                SourceChunk.objects.filter(source=source).delete()
                SourceChunk.objects.bulk_create([
                    SourceChunk(
                        source=source,
                        chunk_index=index,
                        content=piece,
                        page_start=page_start,
                        page_end=page_end,
                        embedding=vector,
                        embedding_model=OLLAMA_EMBED_MODEL,
                    )
                    for index, ((piece, page_start, page_end), vector)
                    in enumerate(zip(pieces, vectors))
                ])
            total += len(pieces)
            self.stdout.write(self.style.SUCCESS(
                f"Indexed {source.title}: {len(pieces)} chunks"
            ))

        self.stdout.write(self.style.SUCCESS(
            f"Completed. Total chunks indexed: {total}"
        ))
