from datetime import timedelta

from rest_framework import serializers

from apps.accounts.fields import PhoneField
from apps.logistics.models import Direction, Handover
from apps.logistics.services import NEXT_ACTION, can_move
from apps.partners.places import place_details
from apps.payments.services import amount_due, earning_shares
from apps.support.claims import can_report, compensation_limit
from apps.support.serializers import ClaimSerializer, ReviewSerializer
from common.models import PlatformSettings
from common.private_files import private_file_url
from common.uploads import validate_photo
from common.validators import LATITUDE, LONGITUDE

from .models import (
    HandoverMethod,
    Order,
    OrderCount,
    OrderEvent,
    OrderItem,
    OrderPhoto,
    PhotoStage,
    Quote,
)
from .tracking import timeline

# --- What people send


class PlaceSerializer(serializers.Serializer):
    phone = PhoneField()
    address = serializers.CharField(max_length=200)
    landmark = serializers.CharField(max_length=200)
    latitude = serializers.DecimalField(max_digits=9, decimal_places=6, validators=LATITUDE)
    longitude = serializers.DecimalField(max_digits=9, decimal_places=6, validators=LONGITUDE)


class HandoverChoiceSerializer(serializers.Serializer):
    method = serializers.ChoiceField(choices=HandoverMethod.choices)
    place = PlaceSerializer(required=False, allow_null=True)

    def validate(self, attrs):
        if attrs["method"] != HandoverMethod.SELF_SERVICE and not attrs.get("place"):
            raise serializers.ValidationError({"place": ["Add the address for the rider."]})
        return attrs


class LineSerializer(serializers.Serializer):
    service = serializers.UUIDField()
    garment_type = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=1, max_value=200)


class QuoteRequestSerializer(serializers.Serializer):
    branch = serializers.UUIDField()
    lines = LineSerializer(many=True, allow_empty=False)
    scheduled_date = serializers.DateField()
    is_express = serializers.BooleanField(default=False)
    inbound = HandoverChoiceSerializer()
    return_trip = HandoverChoiceSerializer()

    def validate_lines(self, lines):
        if len({(line["service"], line["garment_type"]) for line in lines}) < len(lines):
            raise serializers.ValidationError("Each garment and service can only appear once.")
        return lines


class QuoteIdSerializer(serializers.Serializer):
    quote = serializers.UUIDField()


class ReasonSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500)


class OptionalReasonSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=500, allow_blank=True, default="")


class TakeBackSerializer(serializers.Serializer):
    by_self = serializers.BooleanField(default=False)


class RetrySerializer(serializers.Serializer):
    direction = serializers.ChoiceField(choices=Direction.choices)
    by_self = serializers.BooleanField(default=False)


class AdminRetrySerializer(RetrySerializer):
    is_charged = serializers.BooleanField(default=False)


class CountSerializer(serializers.Serializer):
    item = serializers.UUIDField()
    quantity = serializers.IntegerField(min_value=0, max_value=500)


class ChooseItemsSerializer(serializers.Serializer):
    items = CountSerializer(many=True, allow_empty=False)


class CountOrderSerializer(serializers.Serializer):
    counts = CountSerializer(many=True)
    extras = LineSerializer(many=True, default=list)
    note = serializers.CharField(max_length=500, allow_blank=True, default="")

    def validate(self, attrs):
        """Every ordered line must be counted, so nothing is missed by accident."""
        counts = {count["item"]: count["quantity"] for count in attrs["counts"]}
        if set(counts) != set(self.context["order"].items.values_list("pk", flat=True)):
            raise serializers.ValidationError({"counts": ["Count every item on the order."]})
        return {**attrs, "counts": counts}


class ReadyDateSerializer(ReasonSerializer):
    expected_ready_at = serializers.DateTimeField()


class CollectionCodeSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=12)
    item_count = serializers.IntegerField(min_value=1, max_value=500)


class PartnerTripSerializer(serializers.Serializer):
    direction = serializers.ChoiceField(choices=Direction.choices)
    action = serializers.ChoiceField(choices=["start", "collect", "hand_over", "fail"])
    item_count = serializers.IntegerField(min_value=1, max_value=500, required=False)
    seal_tag = serializers.CharField(max_length=40, allow_blank=True, default="")
    reason = serializers.CharField(max_length=500, allow_blank=True, default="")

    def validate(self, attrs):
        if attrs["action"] == "fail" and not attrs["reason"]:
            raise serializers.ValidationError({"reason": ["Say what happened."]})
        if attrs["action"] == "collect" and not attrs.get("item_count"):
            raise serializers.ValidationError({"item_count": ["Count the clothes."]})
        return attrs


class PhotoUploadSerializer(serializers.Serializer):
    file = serializers.FileField(validators=[validate_photo])


class StagePhotoUploadSerializer(PhotoUploadSerializer):
    stage = serializers.ChoiceField(
        choices=[
            PhotoStage.COLLECTED_FROM_CUSTOMER,
            PhotoStage.RECEIVED,
            PhotoStage.COLLECTED_FROM_LAUNDRY,
            PhotoStage.DELIVERED,
        ]
    )


# --- What people see


class QuoteSerializer(serializers.ModelSerializer):
    due_now = serializers.SerializerMethodField()

    class Meta:
        model = Quote
        fields = [
            "id",
            "branch",
            "scheduled_date",
            "is_express",
            "currency",
            "lines",
            "handovers",
            "items_total",
            "express_charge",
            "delivery_total",
            "total",
            "due_now",
            "expires_at",
        ]

    def get_due_now(self, quote) -> int:
        """Trips by a Simame rider. The rest is paid after counting."""
        return sum(
            handover["fee"]
            for handover in quote.handovers.values()
            if handover["method"] == HandoverMethod.SIMAME_RIDER
        )


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = [
            "id",
            "service",
            "garment_type",
            "service_name",
            "garment_name",
            "unit_amount",
            "quantity",
            "counted_quantity",
            "billed_quantity",
        ]


class OrderCountSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderCount
        fields = ["id", "items", "item_count", "total", "note", "counted_by", "created_at"]


class OrderPhotoSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = OrderPhoto
        fields = ["id", "stage", "url", "created_at"]

    def get_url(self, photo) -> str:
        return private_file_url(photo)


class HandoverSerializer(serializers.ModelSerializer):
    next_action = serializers.SerializerMethodField()

    class Meta:
        model = Handover
        fields = [
            "id",
            "direction",
            "method",
            "status",
            "fee",
            "charged",
            "distance_km",
            "phone",
            "address",
            "landmark",
            "latitude",
            "longitude",
            "started_at",
            "in_transit_at",
            "done_at",
            "failure_reason",
            "item_count",
            "count_confirmed_at",
            "retry_pay_by",
            "next_action",
        ]

    def get_next_action(self, handover) -> str | None:
        """For trips made by the laundry's own rider."""
        if handover.method != HandoverMethod.PARTNER_RIDER or not can_move(handover):
            return None
        action = NEXT_ACTION.get(handover.status)
        is_count = handover.direction == Direction.INBOUND and action == "hand_over"
        return None if is_count else action


class OrderEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderEvent
        fields = ["record", "old_status", "new_status", "actor_label", "note", "created_at"]


class OrderSummarySerializer(serializers.ModelSerializer):
    branch_name = serializers.CharField(source="branch.name", read_only=True)
    customer_name = serializers.CharField(source="customer.full_name", read_only=True)
    item_count = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "id",
            "code",
            "status",
            "branch_name",
            "customer_name",
            "scheduled_date",
            "is_express",
            "item_count",
            "currency",
            "total",
            "expected_ready_at",
            "finished_at",
            "created_at",
        ]

    def get_item_count(self, order) -> int:
        return sum(item.quantity for item in order.items.all())


class OrderSerializer(OrderSummarySerializer):
    """Shared by customers, laundries and administrators; the subclasses add what each may see."""

    branch = serializers.SerializerMethodField()
    items = OrderItemSerializer(many=True, read_only=True)
    handovers = HandoverSerializer(many=True, read_only=True)
    counts = OrderCountSerializer(many=True, read_only=True)
    photos = OrderPhotoSerializer(many=True, read_only=True)
    claims = ClaimSerializer(many=True, read_only=True)
    timeline = serializers.SerializerMethodField()

    class Meta(OrderSummarySerializer.Meta):
        fields = [
            *OrderSummarySerializer.Meta.fields,
            "branch",
            "status_reason",
            "items",
            "handovers",
            "counts",
            "photos",
            "claims",
            "timeline",
            "items_total",
            "express_charge",
            "delivery_total",
            "original_total",
            "answer_by",
            "confirmed_at",
            "received_at",
            "agreed_at",
            "recounts",
            "is_count_final",
            "is_unwashed",
            "ready_at",
            "promised_ready_at",
            "completed_at",
        ]

    def get_branch(self, order) -> dict:
        return place_details(order.branch)

    def get_timeline(self, order) -> list[dict]:
        return timeline(order)


class CustomerOrderSerializer(OrderSerializer):
    amount_due = serializers.SerializerMethodField()
    can_report = serializers.SerializerMethodField()
    compensation_limit = serializers.SerializerMethodField()
    review = serializers.SerializerMethodField()

    class Meta(OrderSerializer.Meta):
        fields = [
            *OrderSerializer.Meta.fields,
            "amount_due",
            "can_report",
            "compensation_limit",
            "review",
        ]

    def get_amount_due(self, order) -> int:
        return amount_due(order)

    def get_can_report(self, order) -> bool:
        return can_report(order)

    def get_compensation_limit(self, order) -> int:
        return compensation_limit(order)

    def get_review(self, order) -> dict | None:
        review = getattr(order, "review", None)
        return ReviewSerializer(review).data if review else None


class PartnerOrderSerializer(OrderSerializer):
    customer_phone = serializers.CharField(source="customer.phone", read_only=True)
    refuse_until = serializers.SerializerMethodField()
    your_share = serializers.SerializerMethodField()

    class Meta(OrderSerializer.Meta):
        fields = [*OrderSerializer.Meta.fields, "customer_phone", "refuse_until", "your_share"]

    def get_your_share(self, order) -> int:
        """What the laundry gets after commission. An estimate until the clothes are counted."""
        return earning_shares(order)[0]

    def get_refuse_until(self, order) -> str | None:
        if order.status != "confirmed":
            return None
        return order.confirmed_at + timedelta(
            minutes=PlatformSettings.load().laundry_reject_minutes
        )
