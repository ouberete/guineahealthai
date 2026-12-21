import hashlib
import io

from django.core.files.base import ContentFile
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import IntegrityError, transaction
from pypdf import PdfReader

from core.models import SourceDocument

MAX_FILE_BYTES = 25 * 1024 * 1024
MAX_PAGES = 500
MIN_TEXT_CHARS = 200


class DocumentImportError(ValueError):
    """A safe, user-facing document import validation error."""


def import_pdf(*, uploaded_file, metadata, created_by):
    content = uploaded_file.read()
    if not content or len(content) > MAX_FILE_BYTES:
        raise DocumentImportError("Le PDF doit faire entre 1 octet et 25 Mio.")
    if not content.startswith(b"%PDF-"):
        raise DocumentImportError("Le fichier ne possède pas une signature PDF valide.")

    try:
        reader = PdfReader(io.BytesIO(content), strict=True)
        if reader.is_encrypted:
            raise DocumentImportError("Les PDF chiffrés ou protégés par mot de passe sont refusés.")
        page_count = len(reader.pages)
        if page_count < 1 or page_count > MAX_PAGES:
            raise DocumentImportError("Le PDF doit contenir entre 1 et 500 pages.")
        page_texts = []
        for page_number, page in enumerate(reader.pages, start=1):
            try:
                page_texts.append(page.extract_text() or "")
            except Exception as exc:
                raise DocumentImportError(
                    f"Impossible d'extraire le texte de la page {page_number}."
                ) from exc
    except DocumentImportError:
        raise
    except Exception as exc:
        raise DocumentImportError("PDF illisible ou structure PDF invalide.") from exc

    extracted_text = "\n\n".join(
        f"[Page {index}]\n{text.strip()}"
        for index, text in enumerate(page_texts, start=1)
        if text.strip()
    ).strip()
    if len(extracted_text) < MIN_TEXT_CHARS:
        raise DocumentImportError(
            "Texte extrait insuffisant (moins de 200 caractères). "
            "Le PDF est peut-être numérisé : l'OCR n'est pas encore disponible."
        )

    title = metadata["title"].strip()
    organization = metadata["organization"].strip()
    url = metadata.get("url", "").strip()
    topic = metadata.get("topic", "").strip()
    language = metadata.get("language", "fr").strip()
    version = metadata.get("version", "").strip()
    if not title or len(title) > 300:
        raise DocumentImportError("Le titre est obligatoire et limité à 300 caractères.")
    if not organization or len(organization) > 200:
        raise DocumentImportError("L'organisme est obligatoire et limité à 200 caractères.")
    if len(url) > 1000 or (url and not url.lower().startswith(("https://", "http://"))):
        raise DocumentImportError("L'URL de référence doit être une adresse HTTP(S) valide.")
    if len(topic) > 120 or len(language) > 20 or len(version) > 80:
        raise DocumentImportError("Longueur excessive pour la thématique, la langue ou la version.")
    if url:
        try:
            URLValidator(schemes=["http", "https"])(url)
        except ValidationError as exc:
            raise DocumentImportError("URL de référence invalide.") from exc

    digest = hashlib.sha256(content).hexdigest()
    if SourceDocument.objects.filter(file_sha256=digest).exists():
        raise DocumentImportError("Ce fichier a déjà été importé (SHA-256 identique).")

    source = SourceDocument(
        title=title,
        organization=organization,
        url=url,
        document_type=metadata.get("document_type", SourceDocument.DocumentType.GUIDELINE),
        language=language,
        topic=topic,
        version=version,
        published_at=metadata.get("published_at"),
        content_text=extracted_text,
        file_sha256=digest,
        page_count=page_count,
        status=SourceDocument.Status.DRAFT,
        created_by=created_by,
    )
    try:
        with transaction.atomic():
            source.source_file.save(
                uploaded_file.name,
                ContentFile(content),
                save=False,
            )
            source.save()
    except Exception:
        if source.source_file:
            source.source_file.storage.delete(source.source_file.name)
        raise
    return source



def queue_pdf_import(*, uploaded_file, metadata, created_by):
    """Persist the original PDF and enqueue extraction without blocking the request."""
    import hashlib

    from django.core.files.base import ContentFile

    from core.models import DocumentProcessingJob

    content = uploaded_file.read()
    if not content or len(content) > MAX_FILE_BYTES:
        raise DocumentImportError("Le PDF doit faire entre 1 octet et 25 Mio.")
    if not content.startswith(b"%PDF-"):
        raise DocumentImportError("Le fichier ne possède pas une signature PDF valide.")

    title = metadata["title"].strip()
    organization = metadata["organization"].strip()
    if not title or len(title) > 300:
        raise DocumentImportError("Le titre est obligatoire et limité à 300 caractères.")
    if not organization or len(organization) > 200:
        raise DocumentImportError("L'organisme est obligatoire et limité à 200 caractères.")

    digest = hashlib.sha256(content).hexdigest()
    if SourceDocument.objects.filter(file_sha256=digest).exists():
        raise DocumentImportError("Ce fichier a déjà été importé (SHA-256 identique).")

    source = SourceDocument(
        title=title,
        organization=organization,
        url=metadata.get("url", "").strip(),
        document_type=metadata.get("document_type", SourceDocument.DocumentType.GUIDELINE),
        language=metadata.get("language", "fr").strip(),
        topic=metadata.get("topic", "").strip(),
        version=metadata.get("version", "").strip(),
        published_at=metadata.get("published_at"),
        file_sha256=digest,
        status=SourceDocument.Status.DRAFT,
        created_by=created_by,
    )
    try:
        with transaction.atomic():
            source.source_file.save(uploaded_file.name, ContentFile(content), save=False)
            source.save()
            job = DocumentProcessingJob.objects.create(source=source, created_by=created_by)
    except IntegrityError as exc:
        if source.source_file:
            source.source_file.storage.delete(source.source_file.name)
        if SourceDocument.objects.filter(file_sha256=digest).exists():
            raise DocumentImportError("Ce fichier a déjà été importé (SHA-256 identique).") from exc
        raise
    except Exception:
        if source.source_file:
            source.source_file.storage.delete(source.source_file.name)
        raise
    return source, job
