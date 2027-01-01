import zoneinfo

from django.core.exceptions import ValidationError
from django.db import models

from common.geo import straight_line_km
from common.models import BaseModel
from common.validators import LATITUDE, LONGITUDE, PERCENTAGE, POSITIVE


def validate_timezone(value):
    if value not in zoneinfo.available_timezones():
        raise ValidationError("Use a time zone name such as Africa/Accra.")


class Country(BaseModel):
    code = models.CharField(max_length=2, unique=True)  # ISO 3166-1
    name = models.CharField(max_length=80)
    currency = models.CharField(max_length=3)  # ISO 4217

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Region(BaseModel):
    country = models.ForeignKey(Country, on_delete=models.PROTECT, related_name="regions")
    name = models.CharField(max_length=80)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["country", "name"], name="region_once_per_country")
        ]

    def __str__(self):
        return self.name


class City(BaseModel):
    region = models.ForeignKey(Region, on_delete=models.PROTECT, related_name="cities")
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=80)
    timezone = models.CharField(max_length=64, validators=[validate_timezone])
    latitude = models.DecimalField(max_digits=9, decimal_places=6, validators=LATITUDE)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, validators=LONGITUDE)
    radius_km = models.DecimalField(max_digits=5, decimal_places=1, validators=POSITIVE)
    accepts_partners = models.BooleanField(default=True)
    accepts_orders = models.BooleanField(default=False)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "cities"

    def __str__(self):
        return self.name

    def contains(self, latitude, longitude):
        distance = straight_line_km(self.latitude, self.longitude, latitude, longitude)
        return distance <= self.radius_km


class CityPricing(BaseModel):
    """Delivery rules for one city. Money is in the currency's smallest unit."""

    city = models.OneToOneField(City, on_delete=models.CASCADE, related_name="pricing")
    road_factor = models.DecimalField(max_digits=4, decimal_places=2, validators=POSITIVE)
    max_distance_km = models.DecimalField(max_digits=5, decimal_places=2, validators=POSITIVE)
    minimum_order = models.PositiveIntegerField(default=0)
    express_charge = models.PositiveIntegerField(default=0)
    compensation_cap = models.PositiveIntegerField(default=0)
    rider_commission_rate = models.DecimalField(
        max_digits=5, decimal_places=2, default=0, validators=PERCENTAGE
    )

    def __str__(self):
        return f"Pricing for {self.city}"


class DistanceBand(BaseModel):
    pricing = models.ForeignKey(
        CityPricing, on_delete=models.CASCADE, related_name="distance_bands"
    )
    up_to_km = models.DecimalField(max_digits=5, decimal_places=2, validators=POSITIVE)
    fee = models.PositiveIntegerField()

    class Meta:
        ordering = ["up_to_km"]
        constraints = [
            models.UniqueConstraint(fields=["pricing", "up_to_km"], name="one_fee_per_distance")
        ]

    def __str__(self):
        return f"Up to {self.up_to_km} km"
