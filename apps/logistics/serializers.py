from rest_framework import serializers

from apps.accounts.fields import PhoneField
from common.private_files import private_file_url
from common.uploads import validate_document

from .models import Rider, RiderStatus, Trip, TripStatus
from .services import TRIP_STEPS

RIDER_FILES = ["id_document", "agreement"]


class RiderSerializer(serializers.ModelSerializer):
    phone = PhoneField()
    guarantor_phone = PhoneField()
    city_name = serializers.CharField(source="city.name", read_only=True)
    files = serializers.SerializerMethodField()

    class Meta:
        model = Rider
        fields = [
            "id",
            "name",
            "phone",
            "city",
            "city_name",
            "guarantor_name",
            "guarantor_phone",
            "allows_recovery",
            "payout_network",
            "payout_number",
            "payout_name",
            "status",
            "files",
        ]
        read_only_fields = ["status"]

    def validate_phone(self, phone):
        same = Rider.objects.filter(phone=phone)
        if self.instance:
            same = same.exclude(pk=self.instance.pk)
        if same.exists():
            raise serializers.ValidationError("A rider with this number already exists.")
        return phone

    def get_files(self, rider) -> dict:
        return {
            name: private_file_url(rider, name) if getattr(rider, name) else None
            for name in RIDER_FILES
        }


class RiderFileSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=RIDER_FILES)
    file = serializers.FileField(validators=[validate_document])


class RiderStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=[RiderStatus.APPROVED, RiderStatus.SUSPENDED])


class AssignSerializer(serializers.Serializer):
    rider = serializers.PrimaryKeyRelatedField(
        queryset=Rider.objects.filter(status=RiderStatus.APPROVED)
    )


class TripSerializer(serializers.ModelSerializer):
    """For administrators."""

    rider_name = serializers.CharField(source="rider.name", read_only=True)
    rider_phone = serializers.CharField(source="rider.phone", read_only=True)
    direction = serializers.CharField(source="handover.direction", read_only=True)

    class Meta:
        model = Trip
        fields = [
            "id",
            "direction",
            "rider_name",
            "rider_phone",
            "status",
            "rider_pay",
            "expires_at",
            "started_at",
        ]


class TripActionSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=list(TRIP_STEPS))
    item_count = serializers.IntegerField(min_value=1, max_value=500, required=False)
    seal_tag = serializers.CharField(max_length=40, allow_blank=True, default="")
    reason = serializers.CharField(max_length=500, allow_blank=True, default="")

    def validate(self, attrs):
        if attrs["action"] == "fail" and not attrs["reason"]:
            raise serializers.ValidationError({"reason": ["Say what happened."]})
        if attrs["action"] == "collect":
            if not attrs.get("item_count"):
                raise serializers.ValidationError({"item_count": ["Count the clothes."]})
            if not attrs["seal_tag"]:
                raise serializers.ValidationError(
                    {"seal_tag": ["Write the tag on the sealed bag."]}
                )
        return attrs


def shows_customer(trip):
    return trip.status != TripStatus.OFFERED
