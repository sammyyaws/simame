from django.conf import settings
from django.utils.module_loading import import_string

from .base import Charge, PaymentProvider, PaymentProviderError, WebhookNotice

__all__ = [
    "Charge",
    "PaymentProvider",
    "PaymentProviderError",
    "WebhookNotice",
    "get_payment_provider",
]


def get_payment_provider() -> PaymentProvider:
    return import_string(settings.PAYMENT_PROVIDER)()
