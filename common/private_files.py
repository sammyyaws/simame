"""Short-lived links to private files. The link carries a signed reference, not a path."""

from django.apps import apps
from django.conf import settings
from django.core import signing
from django.urls import reverse

SALT = "common.private-file"


def private_file_url(instance, field="file"):
    token = signing.dumps([instance._meta.label_lower, str(instance.pk), field], salt=SALT)
    return reverse("private-file", args=[token])


def open_private_file(token):
    """Return the stored file, or None when the link is invalid, expired or orphaned."""
    try:
        label, pk, field = signing.loads(
            token, salt=SALT, max_age=settings.PRIVATE_FILE_LINK_SECONDS
        )
    except signing.BadSignature:
        return None
    instance = apps.get_model(label).objects.filter(pk=pk).first()
    stored = getattr(instance, field, None)
    return stored if stored and stored.storage.exists(stored.name) else None
