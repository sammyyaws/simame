import uuid
from pathlib import Path

from django.conf import settings
from rest_framework import serializers

# The first bytes of each accepted format, so a renamed file is refused.
PHOTO_SIGNATURES = {
    ".jpg": b"\xff\xd8\xff",
    ".jpeg": b"\xff\xd8\xff",
    ".png": b"\x89PNG\r\n\x1a\n",
}
DOCUMENT_SIGNATURES = {".pdf": b"%PDF-", **PHOTO_SIGNATURES}


def random_name(filename):
    """Never keep the uploaded name: it can carry personal details."""
    return f"{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


def upload_rules(signatures):
    """What an upload form needs to know, so the limits live in one place."""
    return {"max_bytes": settings.UPLOAD_MAX_BYTES, "extensions": sorted(signatures)}


def _validate(file, signatures):
    suffix = Path(file.name).suffix.lower()
    if suffix not in signatures:
        raise serializers.ValidationError(f"Use one of these: {', '.join(sorted(signatures))}.")
    if file.size > settings.UPLOAD_MAX_BYTES:
        megabytes = settings.UPLOAD_MAX_BYTES / 1024 / 1024
        raise serializers.ValidationError(f"The file must be {megabytes:g} MB or smaller.")
    start = file.read(16)
    file.seek(0)
    if not start.startswith(signatures[suffix]):
        raise serializers.ValidationError("This file is damaged or is not the type it says.")


def validate_document(file):
    _validate(file, DOCUMENT_SIGNATURES)


def validate_photo(file):
    _validate(file, PHOTO_SIGNATURES)
