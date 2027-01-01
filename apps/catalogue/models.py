from django.conf import settings
from django.db import models

from common.models import BaseModel


class CatalogueItem(BaseModel):
    """Shared shape of the platform-wide lists that laundries set prices against."""

    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=80)
    position = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        abstract = True
        ordering = ["position", "name"]

    def __str__(self):
        return self.name


class Service(CatalogueItem):
    description = models.CharField(max_length=200, blank=True)


class GarmentType(CatalogueItem):
    pass


class PricedItem(BaseModel):
    branch = models.ForeignKey("partners.Branch", on_delete=models.CASCADE)
    service = models.ForeignKey(Service, on_delete=models.PROTECT)
    garment_type = models.ForeignKey(GarmentType, on_delete=models.PROTECT)
    currency = models.CharField(max_length=3)

    class Meta:
        abstract = True
        default_related_name = "%(class)s_set"


class BranchPrice(PricedItem):
    """What one branch charges for one garment and service, in the smallest currency unit."""

    amount = models.PositiveIntegerField()

    class Meta:
        default_related_name = "prices"
        constraints = [
            models.UniqueConstraint(
                fields=["branch", "service", "garment_type"], name="one_price_per_branch_item"
            ),
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="price_above_zero"),
        ]

    def __str__(self):
        return f"{self.garment_type}, {self.service}: {self.amount} {self.currency}"


class PriceHistory(PricedItem):
    """Append-only. An empty amount means there was no price before, or it was removed."""

    old_amount = models.PositiveIntegerField(null=True)
    new_amount = models.PositiveIntegerField(null=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )

    class Meta:
        default_related_name = "price_history"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.old_amount} to {self.new_amount} {self.currency}"
