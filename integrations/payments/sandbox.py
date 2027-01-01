from django.conf import settings
from django.core.cache import cache

from common.links import sandbox_payment_link

from .base import Charge, Network, PaymentProvider, PaymentProviderError, WebhookNotice

KEEP_SECONDS = 60 * 60 * 24


class SandboxPaymentProvider(PaymentProvider):
    """Development only: a pretend checkout page where you choose whether the payment works."""

    name = "sandbox"
    takes_real_money = False

    @staticmethod
    def _key(reference):
        return f"sandbox-payment:{reference}"

    def start(self, *, reference, amount, currency, email, return_url, split=None):
        charge = {"state": "pending", "amount": amount, "currency": currency}
        cache.set(self._key(reference), charge, KEEP_SECONDS)
        return sandbox_payment_link(reference)

    def networks(self, currency):
        return [Network("TEST1", "Test mobile money"), Network("TEST2", "Test bank")]

    def save_split_account(self, *, existing, name, network_code, number, platform_percent):
        return existing or f"sandbox-{network_code}-{number}"

    def check(self, reference):
        charge = cache.get(self._key(reference))
        if charge is None:
            raise PaymentProviderError("Unknown sandbox payment")
        fee = round(charge["amount"] * settings.PAYMENT_FEE_PERCENT / 100)
        return Charge(**charge, fee=fee if charge["state"] == "paid" else 0)

    def finish(self, reference, is_paid):
        """What the customer chose on the pretend checkout page."""
        charge = cache.get(self._key(reference))
        if charge is None:
            raise PaymentProviderError("Unknown sandbox payment")
        cache.set(
            self._key(reference), {**charge, "state": "paid" if is_paid else "failed"}, KEEP_SECONDS
        )

    def refund(self, *, payment_reference, reference, amount):
        return True

    def read_webhook(self, headers, body):
        return WebhookNotice(payment_reference=body.decode())
