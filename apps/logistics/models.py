from django.db import models

from apps.locations.models import City
from apps.orders.models import HandoverMethod, Order
from apps.partners.models import PayoutDetails
from common.models import BaseModel
from common.uploads import random_name


class RiderStatus(models.TextChoices):
    PENDING = "pending", "Being checked"
    APPROVED = "approved", "Approved"
    SUSPENDED = "suspended", "Suspended"


def rider_file_path(rider, filename):
    return f"riders/{rider.pk}/{random_name(filename)}"


class Rider(PayoutDetails, BaseModel):
    city = models.ForeignKey(City, on_delete=models.PROTECT, related_name="riders")
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=16, unique=True)
    guarantor_name = models.CharField(max_length=120)
    guarantor_phone = models.CharField(max_length=16)
    id_document = models.FileField(upload_to=rider_file_path, blank=True)
    agreement = models.FileField(upload_to=rider_file_path, blank=True)
    allows_recovery = models.BooleanField(default=False)
    status = models.CharField(
        max_length=12, choices=RiderStatus.choices, default=RiderStatus.PENDING
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Direction(models.TextChoices):
    INBOUND = "inbound", "To the laundry"
    RETURN = "return", "Back to the customer"


class HandoverStatus(models.TextChoices):
    SCHEDULED = "scheduled", "Scheduled"
    RIDER_ASSIGNED = "rider_assigned", "Rider assigned"
    ON_THE_WAY = "on_the_way", "Rider on the way"
    IN_TRANSIT = "in_transit", "In transit"
    DONE = "done", "Done"
    FAILED = "failed", "Failed"


class Handover(BaseModel):
    """How the clothes move in one direction. Every order has two."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="handovers")
    direction = models.CharField(max_length=8, choices=Direction.choices)
    method = models.CharField(max_length=16, choices=HandoverMethod.choices)
    status = models.CharField(
        max_length=16, choices=HandoverStatus.choices, default=HandoverStatus.SCHEDULED
    )
    fee = models.PositiveIntegerField(default=0)  # For one trip.
    charged = models.PositiveIntegerField(default=0)  # For every trip the customer pays for.
    distance_km = models.DecimalField(max_digits=6, decimal_places=2, null=True)
    phone = models.CharField(max_length=16, blank=True)
    address = models.CharField(max_length=200, blank=True)
    landmark = models.CharField(max_length=200, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True)
    started_at = models.DateTimeField(null=True)
    in_transit_at = models.DateTimeField(null=True)
    done_at = models.DateTimeField(null=True)
    failure_reason = models.TextField(blank=True)
    item_count = models.PositiveSmallIntegerField(null=True)  # Counted when it changed hands.
    count_confirmed_at = models.DateTimeField(null=True)  # The customer agreed with it.
    retry_pay_by = models.DateTimeField(null=True)  # Set while a paid second trip is unpaid.

    class Meta:
        ordering = ["direction"]
        constraints = [
            models.UniqueConstraint(
                fields=["order", "direction"], name="one_handover_per_direction"
            )
        ]

    def __str__(self):
        return f"{self.order} {self.direction}"

    @property
    def is_self_service(self):
        return self.method == HandoverMethod.SELF_SERVICE


class TripStatus(models.TextChoices):
    OFFERED = "offered", "Offered"
    ACCEPTED = "accepted", "Accepted"
    STARTED = "started", "Started"
    COLLECTED = "collected", "Collected"
    DONE = "done", "Done"
    FAILED = "failed", "Failed"
    DECLINED = "declined", "Declined"
    CANCELLED = "cancelled", "Cancelled"


OPEN_TRIP = (TripStatus.OFFERED, TripStatus.ACCEPTED, TripStatus.STARTED, TripStatus.COLLECTED)


class Trip(BaseModel):
    """One attempt by one Simame rider, opened with a secret link."""

    handover = models.ForeignKey(Handover, on_delete=models.CASCADE, related_name="trips")
    rider = models.ForeignKey(Rider, on_delete=models.PROTECT, related_name="trips")
    status = models.CharField(max_length=12, choices=TripStatus.choices, default=TripStatus.OFFERED)
    rider_pay = models.PositiveIntegerField()
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    started_at = models.DateTimeField(null=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["handover"],
                condition=models.Q(status__in=OPEN_TRIP),
                name="one_open_trip_per_handover",
            )
        ]

    def __str__(self):
        return f"{self.rider}: {self.handover}"


class HandoverEvidence(BaseModel):
    """The count and seal recorded each time the clothes change hands."""

    handover = models.ForeignKey(Handover, on_delete=models.CASCADE, related_name="evidence")
    action = models.CharField(max_length=16)
    item_count = models.PositiveSmallIntegerField(null=True)
    seal_tag = models.CharField(max_length=40, blank=True)
    recorded_by = models.CharField(max_length=120)

    class Meta:
        ordering = ["created_at"]
        verbose_name_plural = "handover evidence"

    def __str__(self):
        return f"{self.handover}: {self.action}"


class CollectionCode(BaseModel):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="collection_codes")
    code_hash = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    used_at = models.DateTimeField(null=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Collection code for {self.order}"
