from .base import SmsProvider


class MemorySmsProvider(SmsProvider):
    """Tests only: keeps messages in a list so a test can read them."""

    delivers = False
    outbox: list[tuple[str, str]] = []

    def send(self, phone, message):
        self.outbox.append((phone, message))
