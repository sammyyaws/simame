import logging

from .base import SmsProvider

logger = logging.getLogger(__name__)


class ConsoleSmsProvider(SmsProvider):
    """Development only: prints the message in the server log instead of sending it."""

    delivers = False

    def send(self, phone, message):
        logger.info("SMS to %s: %s", phone, message)
