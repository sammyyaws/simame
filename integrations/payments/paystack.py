import hashlib
import hmac
import json
import time

import requests
from django.conf import settings

from .base import Charge, Network, PaymentProvider, PaymentProviderError, WebhookNotice

# "abandoned" means the customer left the page; they may still come back and pay.
STATES = {"success": "paid", "failed": "failed", "reversed": "failed"}
REFUND_STATES = {
    "refund.processed": "done",
    "refund.failed": "failed",
    "refund.needs-attention": "failed",
}
SIGNATURE_MAX_AGE_SECONDS = 300


class PaystackPaymentProvider(PaymentProvider):
    """Paystack sends and expects amounts in the smallest currency unit, as Simame does."""

    name = "paystack"

    def _request(self, method, path, **kwargs):
        try:
            return requests.request(
                method,
                f"{settings.PAYSTACK_URL}{path}",
                headers={"Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}"},
                timeout=settings.PAYMENT_TIMEOUT_SECONDS,
                **kwargs,
            )
        except requests.RequestException as exc:
            raise PaymentProviderError("Paystack could not be reached") from exc

    @staticmethod
    def _data(response):
        try:
            body = response.json()
        except ValueError as exc:
            raise PaymentProviderError("Paystack sent an unreadable answer") from exc
        if not response.ok or not body.get("status"):
            raise PaymentProviderError(body.get("message", "Paystack refused the request"))
        return body["data"]

    def start(self, *, reference, amount, currency, email, return_url, split=None):
        share = {}
        if split:
            # Simame's amount is exact for every payment; Simame also pays the fee.
            share = {
                "subaccount": split.account,
                "transaction_charge": split.platform_amount,
                "bearer": "account",
            }
        response = self._request(
            "POST",
            "/transaction/initialize",
            json={
                **share,
                "reference": reference,
                "amount": amount,
                "currency": currency,
                "email": email,
                "callback_url": return_url,
            },
        )
        return self._data(response)["authorization_url"]

    def networks(self, currency):
        params = {"currency": currency, "perPage": 100}
        rows = self._data(self._request("GET", "/bank", params=params))
        active = {row["code"]: row["name"] for row in rows if row.get("active", True)}
        return [Network(code, name) for code, name in active.items()]

    def save_split_account(self, *, existing, name, network_code, number, platform_percent):
        details = {
            "business_name": name,
            # Paystack's pages use both names for the same value.
            "settlement_bank": network_code,
            "bank_code": network_code,
            "account_number": number,
            "percentage_charge": float(platform_percent),
        }
        method, path = ("PUT", f"/subaccount/{existing}") if existing else ("POST", "/subaccount")
        return self._data(self._request(method, path, json=details))["subaccount_code"]

    def check(self, reference):
        data = self._data(self._request("GET", f"/transaction/verify/{reference}"))
        return Charge(
            state=STATES.get(data["status"], "pending"),
            amount=int(data["amount"]),
            currency=data["currency"],
            fee=int(data.get("fees") or 0),
        )

    def refund(self, *, payment_reference, reference, amount):
        response = self._request(
            "POST",
            "/refund",
            json={"transaction": payment_reference, "amount": amount, "reference": reference},
        )
        if response.status_code == requests.codes.conflict:
            return False  # Already asked for with this reference.
        return self._data(response).get("status") == "processed"

    def read_webhook(self, headers, body):
        if not (self._is_signed(headers, body) or self._is_signed_with_key(headers, body)):
            return None
        event = json.loads(body)
        kind, data = event.get("event", ""), event.get("data", {})
        if kind in REFUND_STATES:
            return WebhookNotice(
                refund_reference=data.get("refund_reference") or "",
                refund_state=REFUND_STATES[kind],
            )
        if kind.startswith("charge."):
            return WebhookNotice(payment_reference=data.get("reference") or "")
        return WebhookNotice()

    @staticmethod
    def _sign(secret, message):
        return hmac.new(secret.encode(), message, hashlib.sha512).hexdigest()

    def _is_signed(self, headers, body):
        """Paystack-Signature: t=<seconds>,v1=<key id>:<signature>, with one or more v1."""
        header = headers.get("Paystack-Signature", "")
        if not header or not settings.PAYSTACK_WEBHOOK_SECRET:
            return False
        parts = [part.strip().partition("=") for part in header.split(",")]
        sent_at = next((value for name, _, value in parts if name == "t"), "")
        if not sent_at.isdigit() or abs(time.time() - int(sent_at)) > SIGNATURE_MAX_AGE_SECONDS:
            return False
        expected = self._sign(settings.PAYSTACK_WEBHOOK_SECRET, sent_at.encode() + b"." + body)
        signatures = [value.rpartition(":")[2] for name, _, value in parts if name == "v1"]
        return any(hmac.compare_digest(expected.encode(), s.encode()) for s in signatures)

    def _is_signed_with_key(self, headers, body):
        """The older X-Paystack-Signature header, used until a webhook secret is set."""
        header = headers.get("X-Paystack-Signature", "")
        if not header or settings.PAYSTACK_WEBHOOK_SECRET or not settings.PAYSTACK_SECRET_KEY:
            return False
        expected = self._sign(settings.PAYSTACK_SECRET_KEY, body)
        return hmac.compare_digest(expected.encode(), header.encode())
