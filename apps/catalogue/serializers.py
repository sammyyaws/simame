from rest_framework import serializers

from .models import BranchPrice, GarmentType, Service


class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = ["id", "slug", "name", "description", "position", "is_active"]


class GarmentTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = GarmentType
        fields = ["id", "slug", "name", "position", "is_active"]


class BranchPriceSerializer(serializers.ModelSerializer):
    class Meta:
        model = BranchPrice
        fields = ["service", "garment_type", "amount", "currency"]
        read_only_fields = ["currency"]
        extra_kwargs = {"amount": {"min_value": 1}}
