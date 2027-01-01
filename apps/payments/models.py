from django.db import models

from apps.locations.models import City
from apps.logistics.models import Rider
from apps.orders.models import Order
from apps.partners.models import Partner
from common.models import BaseModel
from common.validators import PERCENTAGE


class PaymentStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    PAID = "paid", "Paid"
    FAILED = "failed", "Failed"
    PARTLY_REFUNDED = "partly_refunded", "Partly refunded"
    REFUNDED = "refunded", "Refunded"


RECEIVED = (PaymentStatus.PAID, PaymentStatus.PARTLY_REFUNDED, PaymentStatus.REFUNDED)


class Payment(BaseModel):
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="payments")
    reference = models.CharField(max_length=40, unique=True)
    provider = models.CharField(max_length=40)
    status = models.CharField(
        max_length=16, choices=PaymentStatus.choices, default=PaymentStatus.PENDING
    )
    amount = models.PositiveIntegerField()
    currency = models.CharField(max_length=3)
    fee = models.PositiveIntegerField(default=0)
    # Sent straight to the laundry by the payment company.
    laundry_amount = models.PositiveIntegerField(default=0)
    checkout_url = models.URLField(max_length=500, blank=True)
    paid_at = models.DateTimeField(null=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return self.reference


class WebhookEvent(BaseModel):
    """Every notification from the payment company, kept once."""

    provider = models.CharField(max_length=40)
    fingerprint = models.CharField(max_length=64, unique=True)
    payload = models.JSONField()
    processed_at = models.DateTimeField(null=True)

    def __str__(self):
        return f"{self.provider} {self.created_at}"


class RefundKind(models.TextChoices):
    BALANCE = "balance", "Difference or cancellation"
    COMPENSATION = "compensation", "Compensation"


class RefundStatus(models.TextChoices):
    PENDING = "pending", "To be sent"
    PROCESSING = "processing", "With the payment company"
    DONE = "done", "Refunded"
    FAILED = "failed", "Needs attention"


class Refund(BaseModel):
    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name="refunds")
    kind = models.CharField(max_length=16, choices=RefundKind.choices)
    status = models.CharField(
        max_length=12, choices=RefundStatus.choices, default=RefundStatus.PENDING
    )
    amount = models.PositiveIntegerField()
    reference = models.CharField(max_length=40, unique=True)
    reason = models.CharField(max_length=200)
    failure = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.reference


class PayoutStatus(models.TextChoices):
    PENDING = "pending", "To be paid"
    PAID = "paid", "Paid"
    CANCELLED = "cancelled", "Cancelled"


class Payout(BaseModel):
    """Earnings set aside for one laundry or rider, then sent to them."""

    partner = models.ForeignKey(
        Partner, null=True, on_delete=models.PROTECT, related_name="payouts"
    )
    rider = models.ForeignKey(Rider, null=True, on_delete=models.PROTECT, related_name="payouts")
    status = models.CharField(
        max_length=12, choices=PayoutStatus.choices, default=PayoutStatus.PENDING
    )
    amount = models.PositiveIntegerField()
    currency = models.CharField(max_length=3)
    transfer_reference = models.CharField(max_length=80, blank=True)
    paid_at = models.DateTimeField(null=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(partner__isnull=True) ^ models.Q(rider__isnull=True),
                name="payout_has_one_payee",
            )
        ]

    def __str__(self):
        return f"{self.payee}: {self.amount} {self.currency}"

    @property
    def payee(self):
        return self.partner or self.rider


class CommissionRule(BaseModel):
    """
    The laundry commission. The most specific rule wins: laundry, then city, then the default
    (neither set). Rider commission is set with each city's delivery fees.
    """

    city = models.ForeignKey(City, null=True, blank=True, on_delete=models.CASCADE)
    partner = models.ForeignKey(Partner, null=True, blank=True, on_delete=models.CASCADE)
    rate = models.DecimalField(max_digits=5, decimal_places=2, validators=PERCENTAGE)

    class Meta:
        default_related_name = "commission_rules"
        constraints = [
            models.UniqueConstraint(
                fields=["city", "partner"], nulls_distinct=False, name="one_rule_per_scope"
            ),
            models.CheckConstraint(
                condition=models.Q(city__isnull=True) | models.Q(partner__isnull=True),
                name="rule_for_city_or_partner",
            ),
        ]

    def __str__(self):
        return f"{self.partner or self.city or 'Default'}: {self.rate}%"


class Account(models.TextChoices):
    """Debits are positive and credits negative, so every transaction adds up to zero."""

    CASH = "cash", "Money with the payment company"
    CUSTOMER_FUNDS = "customer_funds", "Customer payments not yet earned"
    LAUNDRY_EARNINGS = "laundry_earnings", "Laundry earnings"
    RIDER_EARNINGS = "rider_earnings", "Rider earnings"
    COMMISSION = "commission", "Simame commission"
    PAYMENT_FEES = "payment_fees", "Payment fees"
    PAYOUTS_DUE = "payouts_due", "Payouts being sent"


class AppendOnly(BaseModel):
    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise TypeError("Ledger records never change. Add a correcting entry instead.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise TypeError("Ledger records are never deleted.")


class LedgerTransaction(AppendOnly):
    """A balanced set of entries. The key makes writing it twice impossible."""

    key = models.CharField(max_length=80, unique=True)
    order = models.ForeignKey(
        Order, null=True, on_delete=models.PROTECT, related_name="ledger_transactions"
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.key


class LedgerEntry(AppendOnly):
    transaction = models.ForeignKey(
        LedgerTransaction, on_delete=models.PROTECT, related_name="entries"
    )
    account = models.CharField(max_length=20, choices=Account.choices)
    amount = models.BigIntegerField()
    currency = models.CharField(max_length=3)
    partner = models.ForeignKey(Partner, null=True, on_delete=models.PROTECT)
    rider = models.ForeignKey(Rider, null=True, on_delete=models.PROTECT)

    class Meta:
        default_related_name = "ledger_entries"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["account", "currency"])]

    def __str__(self):
        return f"{self.account}: {self.amount} {self.currency}"
