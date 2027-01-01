from django.conf import settings
from django.core.checks import Error, Tags, register

from .payments import get_payment_provider
from .sms import get_sms_provider


@register(Tags.security, deploy=True)
def providers_are_real(app_configs, **kwargs):
    problems = [
        Error(f"{name} is empty, so no text message can be sent.", id="integrations.E003")
        for name in get_sms_provider().required_settings
        if not getattr(settings, name)
    ]
    if not get_sms_provider().delivers:
        problems.append(
            Error(
                f"{settings.SMS_PROVIDER} does not send real messages, so nobody could sign in.",
                hint="Set SMS_PROVIDER to the Sailup provider; see .env.example.",
                id="integrations.E001",
            )
        )
    if not get_payment_provider().takes_real_money:
        problems.append(
            Error(
                f"{settings.PAYMENT_PROVIDER} takes no real money, so orders would be free.",
                hint="Set PAYMENT_PROVIDER to the Paystack provider; see .env.example.",
                id="integrations.E002",
            )
        )
    return problems
