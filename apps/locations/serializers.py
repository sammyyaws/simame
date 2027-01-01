from rest_framework import serializers

from common.validators import first_duplicate

from .models import City, CityPricing, Country, DistanceBand, Region
from .services import create_city, update_pricing


class DistanceBandSerializer(serializers.ModelSerializer):
    class Meta:
        model = DistanceBand
        fields = ["up_to_km", "fee"]


class CityPricingSerializer(serializers.ModelSerializer):
    distance_bands = DistanceBandSerializer(many=True)

    class Meta:
        model = CityPricing
        fields = [
            "road_factor",
            "max_distance_km",
            "minimum_order",
            "express_charge",
            "compensation_cap",
            "rider_commission_rate",
            "distance_bands",
        ]

    def validate_distance_bands(self, bands):
        if not bands:
            raise serializers.ValidationError("Add at least one distance band.")
        if first_duplicate(band["up_to_km"] for band in bands):
            raise serializers.ValidationError("Each distance can only appear once.")
        return bands

    def validate(self, attrs):
        """The last band must reach the limit, or some trips would have no fee."""
        bands = attrs.get("distance_bands")
        if bands is None and self.instance:
            furthest = max((b.up_to_km for b in self.instance.distance_bands.all()), default=None)
        else:
            furthest = max(band["up_to_km"] for band in bands)
        limit = attrs.get("max_distance_km", getattr(self.instance, "max_distance_km", None))
        if furthest != limit:
            raise serializers.ValidationError(
                {"max_distance_km": ["This must equal the last distance band."]}
            )
        return attrs

    def update(self, instance, validated_data):
        return update_pricing(instance, validated_data)


class CitySerializer(serializers.ModelSerializer):
    country = serializers.CharField(source="region.country.code", read_only=True)
    currency = serializers.CharField(source="region.country.currency", read_only=True)

    class Meta:
        model = City
        fields = [
            "id",
            "slug",
            "name",
            "country",
            "currency",
            "timezone",
            "latitude",
            "longitude",
            "radius_km",
            "accepts_partners",
            "accepts_orders",
        ]


class AdminCitySerializer(CitySerializer):
    """Pricing is set when the city is created; afterwards it has its own endpoint."""

    pricing = CityPricingSerializer()

    class Meta(CitySerializer.Meta):
        fields = [*CitySerializer.Meta.fields, "region", "pricing"]

    def get_fields(self):
        fields = super().get_fields()
        if self.instance is not None:
            fields["pricing"].read_only = True
        return fields

    def create(self, validated_data):
        return create_city(**validated_data)


class RegionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Region
        fields = ["id", "country", "name"]


class CountrySerializer(serializers.ModelSerializer):
    cities = serializers.SerializerMethodField()

    class Meta:
        model = Country
        fields = ["id", "code", "name", "currency", "cities"]

    def get_cities(self, country) -> list[dict]:
        cities = [city for region in country.regions.all() for city in region.cities.all()]
        return CitySerializer(cities, many=True).data


class AdminCountrySerializer(serializers.ModelSerializer):
    regions = RegionSerializer(many=True, read_only=True)

    class Meta:
        model = Country
        fields = ["id", "code", "name", "currency", "regions"]
