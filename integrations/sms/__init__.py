from django.conf import settings
from django.utils.module_loading import import_string

from .base import SmsDeliveryError, SmsProvider

__all__ = ["SmsDeliveryError", "SmsProvider", "get_sms_provider"]


def get_sms_provider() -> SmsProvider:
    return import_string(settings.SMS_PROVIDER)()
