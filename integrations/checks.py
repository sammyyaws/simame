from django.conf import settings
from django.core.checks import Error, Tags, register

from .sms import get_sms_provider


@register(Tags.security, deploy=True)
def sms_provider_delivers(app_configs, **kwargs):
    if get_sms_provider().delivers:
        return []
    return [
        Error(
            f"{settings.SMS_PROVIDER} does not send real messages, so nobody could sign in.",
            hint="Set SMS_PROVIDER to an adapter for your SMS company.",
            id="integrations.E001",
        )
    ]
