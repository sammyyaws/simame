import logging

import requests
from django.conf import settings

from .base import SmsDeliveryError, SmsProvider

logger = logging.getLogger(__name__)


class SailupSmsProvider(SmsProvider):
    """
    Sends through sailup.io, which reaches Ghanaian networks. The sender ID must be registered
    and active on the Sailup project that the API key belongs to.
    """

    required_settings = ("SAILUP_API_KEY", "SAILUP_SENDER_ID")

    def send(self, phone, message):
        try:
            response = requests.post(
                f"{settings.SAILUP_URL}/sms/",
                headers={"Authorization": f"Bearer {settings.SAILUP_API_KEY}"},
                json={"from": settings.SAILUP_SENDER_ID, "to": [phone], "body": message},
                timeout=settings.SMS_TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            raise SmsDeliveryError("Sailup could not be reached") from exc
        if not response.ok:
            # Their answer says why, for example a low balance or an inactive sender ID.
            raise SmsDeliveryError(f"Sailup refused: {response.status_code} {response.text[:300]}")
        self._check_queued(response)

    @staticmethod
    def _check_queued(response):
        """Sailup can accept a request and still not send the message."""
        try:
            status = response.json()["messages"][0].get("status")
        except (ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
            raise SmsDeliveryError("Sailup sent an unreadable answer") from exc
        if status == "failed":
            raise SmsDeliveryError("Sailup did not send the message")
        if status == "pending_balance":
            logger.warning("Sailup is holding messages until the account is topped up")
