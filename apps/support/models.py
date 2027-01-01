from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.logistics.models import Rider
from apps.orders.models import Order
from common.models import BaseModel


class ClaimKind(models.TextChoices):
    MISSING = "missing", "Something is missing"
    DAMAGED = "damaged", "Something is damaged"
    OTHER = "other", "Another problem"


class ClaimStatus(models.TextChoices):
    OPEN = "open", "Open"
    UNDER_REVIEW = "under_review", "Under review"
    WAITING_CUSTOMER = "waiting_customer", "Waiting for customer"
    WAITING_LAUNDRY = "waiting_laundry", "Waiting for laundry"
    UPHELD = "upheld", "Upheld"
    REJECTED = "rejected", "Rejected"
    CLOSED = "closed", "Closed"


OPEN_CLAIM = (
    ClaimStatus.OPEN,
    ClaimStatus.UNDER_REVIEW,
    ClaimStatus.WAITING_CUSTOMER,
    ClaimStatus.WAITING_LAUNDRY,
)


class Responsible(models.TextChoices):
    LAUNDRY = "laundry", "Laundry"
    RIDER = "rider", "Rider"
    SIMAME = "simame", "Simame"


class Claim(BaseModel):
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="claims")
    kind = models.CharField(max_length=12, choices=ClaimKind.choices)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=ClaimStatus.choices)
    answer_by = models.DateTimeField(null=True)
    responsible = models.CharField(max_length=12, choices=Responsible.choices, blank=True)
    rider = models.ForeignKey(Rider, null=True, on_delete=models.PROTECT, related_name="claims")
    compensation = models.PositiveIntegerField(default=0)
    decision_reason = models.TextField(blank=True)
    decided_at = models.DateTimeField(null=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["order"],
                condition=models.Q(status__in=OPEN_CLAIM),
                name="one_open_claim_per_order",
            )
        ]

    def __str__(self):
        return f"{self.order}: {self.kind}"


class ClaimMessage(BaseModel):
    claim = models.ForeignKey(Claim, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    author_role = models.CharField(max_length=12)  # customer, laundry, simame
    body = models.TextField()

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return self.body[:40]


class Review(BaseModel):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="review")
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.order}: {self.rating}"


class NotificationStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    SENT = "sent", "Sent"
    FAILED = "failed", "Failed"


class Notification(BaseModel):
    """
    One text message. `body` is kept without secrets: a code or a rider link goes to the
    phone only, so those messages are sent once and never retried from here.
    """

    order = models.ForeignKey(
        Order, null=True, on_delete=models.CASCADE, related_name="notifications"
    )
    kind = models.CharField(max_length=40)
    phone = models.CharField(max_length=16)
    body = models.TextField()
    status = models.CharField(
        max_length=8, choices=NotificationStatus.choices, default=NotificationStatus.PENDING
    )
    attempts = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.kind} to {self.phone}"
