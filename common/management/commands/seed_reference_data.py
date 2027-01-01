import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalogue.models import GarmentType, Service
from apps.locations.models import City, CityPricing, Country, DistanceBand, Region
from apps.partners.models import DocumentType
from apps.payments.models import CommissionRule


class Command(BaseCommand):
    help = "Load starting countries, cities, services and garments. Never overwrites changes."

    def add_arguments(self, parser):
        parser.add_argument(
            "--file", type=Path, default=settings.BASE_DIR / "seed" / "reference_data.json"
        )

    @transaction.atomic
    def handle(self, *args, file, **options):
        data = json.loads(file.read_text(encoding="utf-8"))

        CommissionRule.objects.get_or_create(
            city=None, partner=None, defaults={"rate": data["default_commission_rate"]}
        )
        for country_data in data["countries"]:
            self._country(country_data)
        for model, key in ((Service, "services"), (GarmentType, "garment_types")):
            for position, item in enumerate(data[key], start=1):
                slug = item.pop("slug")
                model.objects.get_or_create(slug=slug, defaults={"position": position, **item})

        self.stdout.write(self.style.SUCCESS("Reference data is in place."))

    def _country(self, data):
        regions, documents = data.pop("regions"), data.pop("document_types")
        country, _ = Country.objects.get_or_create(code=data.pop("code"), defaults=data)
        for item in documents:
            DocumentType.objects.get_or_create(
                country=country, code=item.pop("code"), defaults=item
            )
        for region_data in regions:
            region, _ = Region.objects.get_or_create(country=country, name=region_data["name"])
            for city_data in region_data["cities"]:
                self._city(region, city_data)

    def _city(self, region, data):
        pricing = data.pop("pricing")
        city, _ = City.objects.get_or_create(
            slug=data.pop("slug"), defaults={"region": region, **data}
        )
        bands = pricing.pop("distance_bands")
        city_pricing, created = CityPricing.objects.get_or_create(city=city, defaults=pricing)
        if created:
            DistanceBand.objects.bulk_create(
                DistanceBand(pricing=city_pricing, **band) for band in bands
            )
