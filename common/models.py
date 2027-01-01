import uuid

from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models


class BaseModel(models.Model):
    """Non-guessable ids and timestamps for every business record."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class AuditLog(models.Model):
    """Append-only record of sensitive actions, with the values before and after."""

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+"
    )
    action = models.CharField(max_length=80)
    target_type = models.CharField(max_length=80)
    target_id = models.CharField(max_length=64)
    before = models.JSONField(default=dict, encoder=DjangoJSONEncoder)
    after = models.JSONField(default=dict, encoder=DjangoJSONEncoder)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["target_type", "target_id"])]

    def __str__(self):
        return f"{self.action} {self.target_type}:{self.target_id}"


class PlatformSettings(models.Model):
    """One row of business rules that administrators can change without a release."""

    booking_days_ahead = models.PositiveSmallIntegerField(default=14)
    quote_hold_minutes = models.PositiveSmallIntegerField(default=15)
    laundry_reject_minutes = models.PositiveSmallIntegerField(default=30)
    max_open_bookings = models.PositiveSmallIntegerField(default=3)
    max_recounts = models.PositiveSmallIntegerField(default=1)
    customer_answer_hours = models.PositiveSmallIntegerField(default=24)
    missed_drop_off_hours = models.PositiveSmallIntegerField(default=48)
    auto_complete_hours = models.PositiveSmallIntegerField(default=48)
    claim_window_hours = models.PositiveSmallIntegerField(default=48)
    claim_response_hours = models.PositiveSmallIntegerField(default=48)
    collection_code_hours = models.PositiveSmallIntegerField(default=168)
    trip_link_hours = models.PositiveSmallIntegerField(default=24)
    rider_wait_minutes = models.PositiveSmallIntegerField(default=10)
    payout_weekday = models.PositiveSmallIntegerField(default=4)  # 0 is Monday
    minimum_payout = models.PositiveIntegerField(default=0)
    last_payout_on = models.DateField(null=True, editable=False)

    class Meta:
        verbose_name_plural = "platform settings"

    def __str__(self):
        return "Platform settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        return cls.objects.get_or_create(pk=1)[0]
