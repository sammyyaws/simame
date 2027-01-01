from pathlib import Path

from django.conf import settings
from rest_framework import serializers

# The first bytes of each accepted format, so a renamed file is refused.
SIGNATURES = {
    ".pdf": (b"%PDF-",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
    ".png": (b"\x89PNG\r\n\x1a\n",),
}


def document_rules():
    """What the upload form needs to know, so the limits live in one place."""
    return {"max_bytes": settings.DOCUMENT_MAX_BYTES, "extensions": sorted(SIGNATURES)}


def validate_document(file):
    suffix = Path(file.name).suffix.lower()
    if suffix not in SIGNATURES:
        raise serializers.ValidationError(f"Use one of these: {', '.join(sorted(SIGNATURES))}.")
    if file.size > settings.DOCUMENT_MAX_BYTES:
        megabytes = settings.DOCUMENT_MAX_BYTES / 1024 / 1024
        raise serializers.ValidationError(f"The file must be {megabytes:g} MB or smaller.")
    start = file.read(16)
    file.seek(0)
    if not start.startswith(SIGNATURES[suffix]):
        raise serializers.ValidationError("This file is damaged or is not the type it says.")
