from abc import ABC, abstractmethod
from dataclasses import dataclass


class PaymentProviderError(Exception):
    """The payment company could not be reached or refused the request."""


@dataclass(frozen=True)
class Charge:
    """What the payment company says happened. `state` is paid, pending or failed."""

    state: str
    amount: int = 0
    currency: str = ""
    fee: int = 0


@dataclass(frozen=True)
class Network:
    """A bank or mobile money company that a laundry can be paid through."""

    code: str
    name: str


@dataclass(frozen=True)
class Split:
    """Send part of a payment straight to a laundry. Simame keeps `platform_amount`."""

    account: str
    platform_amount: int


@dataclass(frozen=True)
class WebhookNotice:
    """What a notification is about. It is only a hint: payments are always checked again."""

    payment_reference: str = ""
    refund_reference: str = ""
    refund_state: str = ""  # done or failed


class PaymentProvider(ABC):
    """To add a payment company, subclass this and point PAYMENT_PROVIDER at the new class."""

    name: str
    takes_real_money = True

    @abstractmethod
    def start(self, *, reference, amount, currency, email, return_url, split=None) -> str:
        """Return the address of the checkout page. `split` is a Split or None."""

    @abstractmethod
    def networks(self, currency) -> list[Network]:
        """Where a laundry can receive money in this currency."""

    @abstractmethod
    def save_split_account(self, *, existing, name, network_code, number, platform_percent) -> str:
        """Create or update a laundry's account with the payment company and return its code."""

    @abstractmethod
    def check(self, reference) -> Charge:
        """Ask the payment company for the truth about one payment."""

    @abstractmethod
    def refund(self, *, payment_reference, reference, amount) -> bool:
        """Ask for a refund. Return True if it is already finished. Safe to repeat."""

    @abstractmethod
    def read_webhook(self, headers, body: bytes) -> WebhookNotice | None:
        """Verify the signature and read the notice. Return None if it is not genuine."""
