from django.conf import settings
from django.db import models

from apps.catalogue.models import GarmentType, Service
from apps.partners.models import Branch
from common.models import BaseModel
from common.uploads import random_name
from common.validators import PERCENTAGE


class HandoverMethod(models.TextChoices):
    SELF_SERVICE = "self_service", "Self-service"
    PARTNER_RIDER = "partner_rider", "Laundry's rider"
    SIMAME_RIDER = "simame_rider", "Simame rider"


class OrderStatus(models.TextChoices):
    AWAITING_PAYMENT = "awaiting_payment", "Awaiting payment"
    CONFIRMED = "confirmed", "Confirmed"
    CHOOSING_LAUNDRY = "choosing_laundry", "Customer is choosing another laundry"
    AT_LAUNDRY = "at_laundry", "Paid, waiting to be washed"
    AWAITING_APPROVAL = "awaiting_approval", "Customer checks the count and pays"
    RECOUNT = "recount", "Laundry counts again"
    DISPUTED = "disputed", "Simame decides the count"
    PROCESSING = "processing", "Processing"
    READY = "ready", "Ready"
    COMPLETED = "completed", "Completed"
    CANCELLED = "cancelled", "Cancelled"


# Orders that take a place in the laundry's daily capacity.
NOT_BOOKED = (OrderStatus.CHOOSING_LAUNDRY, OrderStatus.CANCELLED)
# The laundry holds the clothes.
WITH_LAUNDRY = (
    OrderStatus.AT_LAUNDRY,
    OrderStatus.AWAITING_APPROVAL,
    OrderStatus.RECOUNT,
    OrderStatus.DISPUTED,
    OrderStatus.PROCESSING,
    OrderStatus.READY,
)


class Booking(BaseModel):
    """What a quote and an order have in common. Money is in the smallest currency unit."""

    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT)
    scheduled_date = models.DateField()
    is_express = models.BooleanField(default=False)
    currency = models.CharField(max_length=3)
    items_total = models.PositiveIntegerField()
    express_charge = models.PositiveIntegerField(default=0)
    delivery_total = models.PositiveIntegerField(default=0)
    total = models.PositiveIntegerField()

    class Meta:
        abstract = True


class Quote(Booking):
    """A priced basket that holds a place at the laundry until it expires."""

    lines = models.JSONField()
    handovers = models.JSONField()
    expires_at = models.DateTimeField()

    class Meta:
        default_related_name = "quotes"
        indexes = [models.Index(fields=["branch", "scheduled_date"])]

    def __str__(self):
        return f"Quote for {self.total} {self.currency}"


class Order(Booking):
    code = models.CharField(max_length=12, unique=True)
    quote = models.OneToOneField(Quote, on_delete=models.PROTECT, related_name="order")
    status = models.CharField(
        max_length=24, choices=OrderStatus.choices, default=OrderStatus.AWAITING_PAYMENT
    )
    status_reason = models.TextField(blank=True)
    original_total = models.PositiveIntegerField()
    # The rates agreed at the time of ordering. Later changes never touch them.
    laundry_commission_rate = models.DecimalField(
        max_digits=5, decimal_places=2, validators=PERCENTAGE
    )
    rider_commission_rate = models.DecimalField(
        max_digits=5, decimal_places=2, validators=PERCENTAGE
    )
    answer_by = models.DateTimeField(null=True)  # Payment, or a choice, is due by then.
    confirmed_at = models.DateTimeField(null=True)
    received_at = models.DateTimeField(null=True)
    agreed_at = models.DateTimeField(null=True)  # The count was accepted and paid for.
    processing_at = models.DateTimeField(null=True)
    expected_ready_at = models.DateTimeField(null=True)
    promised_ready_at = models.DateTimeField(null=True)  # The first date the customer was given.
    ready_at = models.DateTimeField(null=True)
    finished_at = models.DateTimeField(null=True)  # Delivered or collected.
    completed_at = models.DateTimeField(null=True)
    recounts = models.PositiveSmallIntegerField(default=0)
    is_count_final = models.BooleanField(default=False)  # Decided by Simame.
    is_unwashed = models.BooleanField(default=False)  # The customer takes everything back.
    reminders_sent = models.PositiveSmallIntegerField(default=0)

    class Meta:
        default_related_name = "orders"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["branch", "scheduled_date"]),
        ]

    def __str__(self):
        return self.code

    @property
    def partner(self):
        return self.branch.partner

    @property
    def city(self):
        return self.branch.city

    def handover(self, direction):
        return next((h for h in self.handovers.all() if h.direction == direction), None)


class OrderItem(BaseModel):
    """
    One garment and service. `quantity` is the customer's own estimate and never changes.
    `counted_quantity` is the laundry's count, `billed_quantity` is what will be washed and
    charged, and `agreed_quantity` is what has been paid for.
    """

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    service = models.ForeignKey(Service, on_delete=models.PROTECT)
    garment_type = models.ForeignKey(GarmentType, on_delete=models.PROTECT)
    service_name = models.CharField(max_length=80)
    garment_name = models.CharField(max_length=80)
    unit_amount = models.PositiveIntegerField()
    quantity = models.PositiveSmallIntegerField()
    counted_quantity = models.PositiveSmallIntegerField(null=True)
    billed_quantity = models.PositiveSmallIntegerField()
    agreed_quantity = models.PositiveSmallIntegerField(null=True)

    class Meta:
        default_related_name = "order_items"
        ordering = ["service_name", "garment_name"]
        constraints = [
            models.UniqueConstraint(
                fields=["order", "service", "garment_type"], name="one_line_per_order_item"
            )
        ]

    def __str__(self):
        return f"{self.quantity} x {self.garment_name}"


class OrderEvent(BaseModel):
    """Append-only history of every change, and who or what made it."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="events")
    record = models.CharField(max_length=24)  # order, payment, inbound, return, claim
    old_status = models.CharField(max_length=24, blank=True)
    new_status = models.CharField(max_length=24)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+"
    )
    actor_label = models.CharField(max_length=120)
    note = models.TextField(blank=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.record}: {self.old_status} to {self.new_status}"


class OrderCount(BaseModel):
    """Every count is kept, so a disagreement can be checked later."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="counts")
    items = models.JSONField()  # [{"name": str, "quantity": int}]
    item_count = models.PositiveSmallIntegerField()
    total = models.PositiveIntegerField()
    note = models.TextField(blank=True)
    counted_by = models.CharField(max_length=120)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.order}: {self.item_count} items"


class PhotoStage(models.TextChoices):
    COLLECTED_FROM_CUSTOMER = "collected_from_customer", "Collected from customer"
    RECEIVED = "received", "Received at laundry"
    COLLECTED_FROM_LAUNDRY = "collected_from_laundry", "Collected from laundry"
    HANDED_TO_LAUNDRY = "handed_to_laundry", "Handed to laundry"
    DELIVERED = "delivered", "Delivered"
    CLAIM = "claim", "Problem report"


def order_photo_path(photo, filename):
    return f"orders/{photo.order_id}/{random_name(filename)}"


class OrderPhoto(BaseModel):
    """Private evidence. Uploaded first, so a slow connection never loses a whole form."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="photos")
    stage = models.CharField(max_length=32, choices=PhotoStage.choices)
    file = models.FileField(upload_to=order_photo_path)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.order}: {self.stage}"
