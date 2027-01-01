from django.db import transaction

from .models import City, CityPricing, DistanceBand


def _set_bands(pricing, bands):
    pricing.distance_bands.all().delete()
    DistanceBand.objects.bulk_create(DistanceBand(pricing=pricing, **band) for band in bands)


@transaction.atomic
def create_city(*, pricing, **fields):
    bands = pricing.pop("distance_bands")
    city = City.objects.create(**fields)
    _set_bands(CityPricing.objects.create(city=city, **pricing), bands)
    return city


@transaction.atomic
def update_pricing(pricing, changes):
    bands = changes.pop("distance_bands", None)
    for name, value in changes.items():
        setattr(pricing, name, value)
    pricing.save()
    if bands is not None:
        _set_bands(pricing, bands)
    # Reload so the response and the audit log show what was stored.
    return CityPricing.objects.prefetch_related("distance_bands").get(pk=pricing.pk)
