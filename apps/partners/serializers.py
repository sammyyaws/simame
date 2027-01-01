from rest_framework import serializers

from apps.accounts.fields import PhoneField
from apps.catalogue.models import GarmentType, Service
from apps.catalogue.serializers import BranchPriceSerializer
from apps.orders.models import Order
from common.private_files import private_file_url
from common.uploads import DOCUMENT_SIGNATURES, upload_rules, validate_document, validate_photo
from common.validators import first_duplicate

from .models import Branch, BranchCapacity, BranchHours, DocumentType, Partner
from .services import TRANSITIONS, Decision, available_decisions, missing_steps


class DocumentUploadSerializer(serializers.Serializer):
    type = serializers.PrimaryKeyRelatedField(queryset=DocumentType.objects.all())
    file = serializers.FileField(validators=[validate_document])

    def validate_type(self, document_type):
        if document_type.country_id != self.context["partner"].country_id:
            raise serializers.ValidationError("This document is for another country.")
        return document_type


class BranchHoursSerializer(serializers.ModelSerializer):
    class Meta:
        model = BranchHours
        fields = ["weekday", "opens_at", "closes_at"]

    def validate(self, attrs):
        if attrs["closes_at"] <= attrs["opens_at"]:
            raise serializers.ValidationError(
                {"closes_at": ["Closing time must be after opening time."]}
            )
        return attrs


class SpecialDaySerializer(serializers.ModelSerializer):
    class Meta:
        model = BranchCapacity
        fields = ["date", "max_orders"]


class ScheduleSerializer(serializers.Serializer):
    daily_capacity = serializers.IntegerField(min_value=1, max_value=10_000)
    hours = BranchHoursSerializer(many=True, allow_empty=False)
    special_days = SpecialDaySerializer(many=True, source="upcoming_special_days")

    def validate_hours(self, hours):
        if first_duplicate(day["weekday"] for day in hours) is not None:
            raise serializers.ValidationError("Each weekday can only appear once.")
        return hours

    def validate_special_days(self, days):
        if first_duplicate(day["date"] for day in days):
            raise serializers.ValidationError("Each date can only appear once.")
        if any(day["date"] < self.instance.today for day in days):
            raise serializers.ValidationError("Special days must be today or later.")
        return days


class BranchSerializer(serializers.ModelSerializer):
    phone = PhoneField()
    city_name = serializers.CharField(source="city.name", read_only=True)
    currency = serializers.CharField(read_only=True)
    schedule = ScheduleSerializer(source="*", read_only=True)
    price_count = serializers.IntegerField(source="prices.count", read_only=True)

    class Meta:
        model = Branch
        fields = [
            "id",
            "name",
            "phone",
            "city",
            "city_name",
            "currency",
            "address",
            "landmark",
            "latitude",
            "longitude",
            "is_active",
            "turnaround_hours",
            "express_hours",
            "offers_self_service",
            "offers_partner_rider",
            "offers_simame_rider",
            "partner_delivery_fee",
            "has_photo",
            "schedule",
            "price_count",
        ]
        extra_kwargs = {
            "turnaround_hours": {"min_value": 1},
            "express_hours": {"min_value": 1},
        }

    def validate(self, attrs):
        def value(name):
            return attrs.get(name, getattr(self.instance, name, None))

        options = ("offers_self_service", "offers_partner_rider", "offers_simame_rider")
        if self.instance and not any(value(option) for option in options):
            raise serializers.ValidationError(
                {"offers_self_service": ["Offer at least one way to hand over clothes."]}
            )
        express, usual = value("express_hours"), value("turnaround_hours")
        if express and usual and express >= usual:
            raise serializers.ValidationError(
                {"express_hours": ["Express must be faster than the usual time."]}
            )
        city = value("city")
        if "city" in attrs:
            if city.region.country_id != self.context["partner"].country_id:
                raise serializers.ValidationError({"city": ["Choose a city in your country."]})
            is_new_city = self.instance is None or self.instance.city_id != city.pk
            if is_new_city and not city.accepts_partners:
                raise serializers.ValidationError({"city": ["This city is not open yet."]})
        if not city.contains(value("latitude"), value("longitude")):
            raise serializers.ValidationError(
                {"latitude": [f"This location is outside {city.name}. Check the pin."]}
            )
        return attrs


class BranchPhotoSerializer(serializers.Serializer):
    file = serializers.FileField(validators=[validate_photo])


class PriceListSerializer(serializers.Serializer):
    prices = BranchPriceSerializer(many=True)

    def validate_prices(self, prices):
        if first_duplicate((p["service"].pk, p["garment_type"].pk) for p in prices):
            raise serializers.ValidationError("Each garment and service can only appear once.")
        return prices

    def get_fields(self):
        fields = super().get_fields()
        item = fields["prices"].child.fields
        item["service"].queryset = Service.objects.filter(is_active=True)
        item["garment_type"].queryset = GarmentType.objects.filter(is_active=True)
        return fields


class PartnerSerializer(serializers.ModelSerializer):
    phone = PhoneField()
    documents = serializers.SerializerMethodField()
    document_rules = serializers.SerializerMethodField()
    missing_steps = serializers.SerializerMethodField()

    class Meta:
        model = Partner
        fields = [
            "id",
            "name",
            "phone",
            "email",
            "country",
            "payout_network",
            "payout_number",
            "payout_name",
            "status",
            "status_reason",
            "is_editable",
            "submitted_at",
            "decided_at",
            "documents",
            "document_rules",
            "missing_steps",
        ]
        read_only_fields = [
            "payout_network",
            "payout_number",
            "payout_name",
            "status",
            "status_reason",
            "submitted_at",
            "decided_at",
        ]

    def validate_country(self, country):
        changed = self.instance is not None and self.instance.country_id != country.pk
        if changed and (self.instance.branches.exists() or self.instance.documents.exists()):
            raise serializers.ValidationError(
                "The country cannot change after you add branches or documents."
            )
        return country

    def get_documents(self, partner) -> list[dict]:
        """One entry for each document the country asks for, sent or not."""
        sent = {document.type_id: document for document in partner.documents.all()}
        return [
            {
                "type": document_type.pk,
                "name": document_type.name,
                "is_required": document_type.is_required,
                "uploaded_at": document.updated_at if document else None,
                "url": private_file_url(document) if document else None,
            }
            for document_type in partner.country.document_types.all()
            for document in [sent.get(document_type.pk)]
        ]

    def get_document_rules(self, partner) -> dict:
        return upload_rules(DOCUMENT_SIGNATURES)

    def get_missing_steps(self, partner) -> list[str]:
        return missing_steps(partner)


class AdminPartnerListSerializer(serializers.ModelSerializer):
    owner_phone = serializers.CharField(source="owner.phone", read_only=True)
    country_name = serializers.CharField(source="country.name", read_only=True)

    class Meta:
        model = Partner
        fields = ["id", "name", "phone", "owner_phone", "country_name", "status", "submitted_at"]


class AdminBranchSerializer(BranchSerializer):
    prices = BranchPriceSerializer(many=True, read_only=True)

    class Meta(BranchSerializer.Meta):
        fields = [*BranchSerializer.Meta.fields, "prices"]


class AdminPartnerSerializer(PartnerSerializer):
    owner_name = serializers.CharField(source="owner.full_name", read_only=True)
    owner_phone = serializers.CharField(source="owner.phone", read_only=True)
    branches = AdminBranchSerializer(many=True, read_only=True)
    order_count = serializers.SerializerMethodField()
    questioned_counts = serializers.SerializerMethodField()
    available_decisions = serializers.SerializerMethodField()

    class Meta(PartnerSerializer.Meta):
        fields = [
            *PartnerSerializer.Meta.fields,
            "owner_name",
            "owner_phone",
            "branches",
            "order_count",
            "questioned_counts",
            "available_decisions",
        ]

    def _counted_orders(self, partner):
        return Order.objects.filter(branch__partner=partner, received_at__isnull=False)

    def get_order_count(self, partner) -> int:
        return self._counted_orders(partner).count()

    def get_questioned_counts(self, partner) -> int:
        """Orders where the customer did not agree with this laundry's count."""
        return self._counted_orders(partner).filter(recounts__gt=0).count()

    def get_available_decisions(self, partner) -> list[dict]:
        return available_decisions(partner)


class DecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=Decision.choices)
    reason = serializers.CharField(max_length=1000, allow_blank=True, default="")

    def validate(self, attrs):
        if TRANSITIONS[attrs["decision"]].needs_reason and not attrs["reason"]:
            raise serializers.ValidationError({"reason": ["Give the laundry a reason."]})
        return attrs
