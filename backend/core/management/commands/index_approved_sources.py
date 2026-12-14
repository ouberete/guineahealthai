from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from core.models import SourceDocument, SourceChunk
from core.rag.chunking import split_text
from core.rag.ollama import embed_texts, OllamaError

class Command(BaseCommand):
    help = "Create or refresh vector chunks for approved source documents."

    def add_arguments(self, parser):
        parser.add_argument("--batch-size", type=int, default=8)

    def handle(self, *args, **options):
        batch_size = options["batch_size"]
        if batch_size < 1 or batch_size > 64:
            raise CommandError("--batch-size must be between 1 and 64")

        sources = SourceDocument.objects.filter(status=SourceDocument.Status.APPROVED).exclude(content_text="")
        total = 0
        for source in sources.iterator():
            pieces = split_text(source.content_text)
            if not pieces:
                continue
            try:
                vectors = []
                for offset in range(0, len(pieces), batch_size):
                    vectors.extend(embed_texts(pieces[offset:offset + batch_size]))
            except OllamaError as exc:
                raise CommandError(str(exc)) from exc

            if any(len(vector) != 1024 for vector in vectors):
                raise CommandError(
                    "Embedding dimension mismatch: expected 1024 for bge-m3. "
                    "Check the installed Ollama model before indexing."
                )

            with transaction.atomic():
                SourceChunk.objects.filter(source=source).delete()
                SourceChunk.objects.bulk_create([
                    SourceChunk(source=source, chunk_index=index, content=piece, embedding=vector)
                    for index, (piece, vector) in enumerate(zip(pieces, vectors))
                ])
            total += len(pieces)
            self.stdout.write(self.style.SUCCESS(f"Indexed {source.title}: {len(pieces)} chunks"))

        self.stdout.write(self.style.SUCCESS(f"Completed. Total chunks indexed: {total}"))
