import hashlib
from datetime import date
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from pypdf import PdfReader

from core.models import SourceDocument


MAX_FILE_BYTES = 25 * 1024 * 1024
MAX_PAGES = 500
MIN_TEXT_CHARS = 200


class Command(BaseCommand):
    help = "Importe un PDF médical en brouillon après extraction et contrôles techniques."

    def add_arguments(self, parser):
        parser.add_argument("--file", required=True, help="Chemin local du PDF.")
        parser.add_argument("--title", required=True, max_length=300)
        parser.add_argument("--organization", required=True, max_length=200)
        parser.add_argument("--url", default="")
        parser.add_argument("--topic", default="", max_length=120)
        parser.add_argument("--language", default="fr", max_length=20)
        parser.add_argument("--version", default="", max_length=80)
        parser.add_argument("--published-at", default="", help="Date ISO YYYY-MM-DD.")
        parser.add_argument(
            "--document-type",
            choices=SourceDocument.DocumentType.values,
            default=SourceDocument.DocumentType.GUIDELINE,
        )

    def handle(self, *args, **options):
        path = Path(options["file"]).expanduser()
        if not path.is_file():
            raise CommandError("Fichier introuvable ou inaccessible.")
        size = path.stat().st_size
        if size <= 0 or size > MAX_FILE_BYTES:
            raise CommandError("Le PDF doit faire entre 1 octet et 25 Mio.")
        with path.open("rb") as stream:
            if stream.read(5) != b"%PDF-":
                raise CommandError("Le fichier ne possède pas une signature PDF valide.")

        try:
            reader = PdfReader(str(path), strict=True)
            if reader.is_encrypted:
                raise CommandError("Les PDF chiffrés ou protégés par mot de passe sont refusés.")
            page_count = len(reader.pages)
            if page_count < 1 or page_count > MAX_PAGES:
                raise CommandError("Le PDF doit contenir entre 1 et 500 pages.")
            pages = []
            for page_number, page in enumerate(reader.pages, start=1):
                try:
                    pages.append(page.extract_text() or "")
                except Exception as exc:
                    raise CommandError(
                        f"Impossible d'extraire le texte de la page {page_number}."
                    ) from exc
        except CommandError:
            raise
        except Exception as exc:
            raise CommandError("PDF illisible ou structure PDF invalide.") from exc

        extracted_text = "\n\n".join(
            f"[Page {index}]\n{text.strip()}"
            for index, text in enumerate(pages, start=1)
            if text.strip()
        ).strip()
        if len(extracted_text) < MIN_TEXT_CHARS:
            raise CommandError(
                "Texte extrait insuffisant (moins de 200 caractères). "
                "Le PDF est peut-être numérisé : l'OCR n'est pas activé."
            )

        published_at = None
        if options["published_at"]:
            try:
                published_at = date.fromisoformat(options["published_at"])
            except ValueError as exc:
                raise CommandError("--published-at doit respecter YYYY-MM-DD.") from exc

        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if SourceDocument.objects.filter(file_sha256=digest).exists():
            raise CommandError("Ce fichier PDF a déjà été importé (SHA-256 identique).")

        source = SourceDocument(
            title=options["title"].strip(),
            organization=options["organization"].strip(),
            url=options["url"].strip(),
            document_type=options["document_type"],
            language=options["language"].strip(),
            topic=options["topic"].strip(),
            version=options["version"].strip(),
            published_at=published_at,
            content_text=extracted_text,
            file_sha256=digest,
            page_count=page_count,
            status=SourceDocument.Status.DRAFT,
        )
        if not source.title or not source.organization:
            raise CommandError("Le titre et l'organisme émetteur sont obligatoires.")

        with path.open("rb") as stream:
            source.source_file.save(path.name, File(stream), save=False)
        source.save()

        self.stdout.write(self.style.SUCCESS(
            f"PDF importé en brouillon : {source.title} "
            f"({page_count} page(s), {len(extracted_text)} caractères)."
        ))
        self.stdout.write(f"Source ID : {source.pk}")
        self.stdout.write("Aucune approbation ni indexation automatique n'a été effectuée.")
