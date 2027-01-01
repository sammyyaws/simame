from django.apps import apps
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from apps.locations.models import City, Country
from common.models import BaseModel
from common.time import local_now
from common.uploads import random_name
from common.validators import LATITUDE, LONGITUDE


class PayoutDetails(models.Model):
    """Where earnings are sent. Shared by laundries and riders."""

    payout_network = models.CharField(max_length=60, blank=True)
    payout_number = models.CharField(max_length=40, blank=True)
    payout_name = models.CharField(max_length=120, blank=True)

    class Meta:
        abstract = True


class DocumentType(BaseModel):
    """What a laundry in one country has to send before approval."""

    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name="document_types")
    code = models.SlugField()
    name = models.CharField(max_length=80)
    is_required = models.BooleanField(default=True)

    class Meta:
        ordering = ["-is_required", "name"]
        constraints = [
            models.UniqueConstraint(fields=["country", "code"], name="document_once_per_country")
        ]

    def __str__(self):
        return self.name


class PartnerStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    SUBMITTED = "submitted", "Waiting for review"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Changes needed"
    SUSPENDED = "suspended", "Suspended"


class Partner(PayoutDetails, BaseModel):
    # The account the payment company sends this laundry's share to.
    split_account = models.CharField(max_length=60, blank=True)
    split_provider = models.CharField(max_length=40, blank=True)

    EDITABLE_STATUSES = (PartnerStatus.DRAFT, PartnerStatus.REJECTED)

    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="partner"
    )
    country = models.ForeignKey(Country, on_delete=models.PROTECT, related_name="partners")
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=16)
    email = models.EmailField(blank=True)
    status = models.CharField(
        max_length=16, choices=PartnerStatus.choices, default=PartnerStatus.DRAFT, db_index=True
    )
    status_reason = models.TextField(blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    @property
    def is_editable(self) -> bool:
        """Details and documents are frozen once an administrator starts relying on them."""
        return self.status in self.EDITABLE_STATUSES


def document_path(document, filename):
    return f"partners/{document.partner_id}/documents/{random_name(filename)}"


def branch_photo_path(branch, filename):
    return f"partners/{branch.partner_id}/branches/{random_name(filename)}"


class Document(BaseModel):
    partner = models.ForeignKey(Partner, on_delete=models.CASCADE, related_name="documents")
    type = models.ForeignKey(DocumentType, on_delete=models.PROTECT, related_name="documents")
    file = models.FileField(upload_to=document_path)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["partner", "type"], name="one_document_per_type")
        ]

    def __str__(self):
        return f"{self.type} for {self.partner}"


class BranchQuerySet(models.QuerySet):
    def bookable(self):
        """Branches customers can order from."""
        return self.filter(
            partner__status=PartnerStatus.APPROVED,
            is_active=True,
            city__accepts_orders=True,
            daily_capacity__isnull=False,
        ).filter(
            models.Exists(BranchHours.objects.filter(branch=models.OuterRef("pk"))),
            models.Exists(
                apps.get_model("catalogue.BranchPrice").objects.filter(branch=models.OuterRef("pk"))
            ),
        )


class Branch(BaseModel):
    partner = models.ForeignKey(Partner, on_delete=models.CASCADE, related_name="branches")
    city = models.ForeignKey(City, on_delete=models.PROTECT, related_name="branches")
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=16)
    address = models.CharField(max_length=200)
    landmark = models.CharField(max_length=200)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, validators=LATITUDE)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, validators=LONGITUDE)
    daily_capacity = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1)]
    )
    is_active = models.BooleanField(default=True)
    photo = models.FileField(upload_to=branch_photo_path, blank=True)

    turnaround_hours = models.PositiveSmallIntegerField(default=48)
    express_hours = models.PositiveSmallIntegerField(null=True, blank=True)
    offers_self_service = models.BooleanField(default=True)
    offers_partner_rider = models.BooleanField(default=False)
    offers_simame_rider = models.BooleanField(default=False)
    # Empty means the city's fee applies to the laundry's own rider too.
    partner_delivery_fee = models.PositiveIntegerField(null=True, blank=True)

    objects = BranchQuerySet.as_manager()

    class Meta:
        ordering = ["created_at"]
        verbose_name_plural = "branches"

    def __str__(self):
        return self.name

    @property
    def currency(self):
        return self.city.region.country.currency

    @property
    def today(self):
        return local_now(self.city.timezone).date()

    @property
    def has_photo(self) -> bool:
        return bool(self.photo)

    @property
    def upcoming_special_days(self):
        return self.special_days.filter(date__gte=self.today)


class Weekday(models.IntegerChoices):
    MONDAY = 0, "Monday"
    TUESDAY = 1, "Tuesday"
    WEDNESDAY = 2, "Wednesday"
    THURSDAY = 3, "Thursday"
    FRIDAY = 4, "Friday"
    SATURDAY = 5, "Saturday"
    SUNDAY = 6, "Sunday"


class BranchHours(BaseModel):
    """Opening hours in the city's time zone. A weekday with no row is closed."""

    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="hours")
    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices)
    opens_at = models.TimeField()
    closes_at = models.TimeField()

    class Meta:
        ordering = ["weekday"]
        verbose_name_plural = "branch hours"
        constraints = [
            models.UniqueConstraint(fields=["branch", "weekday"], name="hours_once_per_weekday"),
            models.CheckConstraint(
                condition=models.Q(closes_at__gt=models.F("opens_at")), name="closes_after_opening"
            ),
        ]

    def __str__(self):
        return f"{self.get_weekday_display()} {self.opens_at}-{self.closes_at}"


class BranchCapacity(BaseModel):
    """A day that differs from the usual daily capacity. Zero means no orders that day."""

    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="special_days")
    date = models.DateField()
    max_orders = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["date"]
        verbose_name_plural = "branch capacities"
        constraints = [
            models.UniqueConstraint(fields=["branch", "date"], name="capacity_once_per_date")
        ]

    def __str__(self):
        return f"{self.branch} on {self.date}: {self.max_orders}"
