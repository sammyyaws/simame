from abc import ABC, abstractmethod


class SmsDeliveryError(Exception):
    """The provider did not accept the message."""


class SmsProvider(ABC):
    """To add an SMS company, subclass this and point SMS_PROVIDER at the new class."""

    delivers = True
    required_settings: tuple[str, ...] = ()

    @abstractmethod
    def send(self, phone: str, message: str) -> None:
        """Send one message to an E.164 number, or raise SmsDeliveryError."""
