from rest_framework import serializers

from apps.logistics.serializers import TripSerializer
from apps.payments.serializers import PaymentSerializer
from apps.payments.services import amount_due, earning_shares

from .serializers import OrderEventSerializer, OrderSerializer, OrderSummarySerializer


class AdminOrderSummarySerializer(OrderSummarySerializer):
    customer_phone = serializers.CharField(source="customer.phone", read_only=True)

    class Meta(OrderSummarySerializer.Meta):
        fields = [*OrderSummarySerializer.Meta.fields, "customer_phone"]


class AdminOrderSerializer(OrderSerializer):
    customer_phone = serializers.CharField(source="customer.phone", read_only=True)
    events = OrderEventSerializer(many=True, read_only=True)
    payments = PaymentSerializer(many=True, read_only=True)
    trips = serializers.SerializerMethodField()
    amount_due = serializers.SerializerMethodField()
    shares = serializers.SerializerMethodField()

    class Meta(OrderSerializer.Meta):
        fields = [
            *OrderSerializer.Meta.fields,
            "customer_phone",
            "laundry_commission_rate",
            "rider_commission_rate",
            "events",
            "payments",
            "trips",
            "amount_due",
            "shares",
        ]

    def get_trips(self, order) -> list[dict]:
        trips = [trip for handover in order.handovers.all() for trip in handover.trips.all()]
        return TripSerializer(trips, many=True).data

    def get_amount_due(self, order) -> int:
        return amount_due(order)

    def get_shares(self, order) -> dict:
        laundry, riders = earning_shares(order)
        rider_total = sum(pay for _, pay in riders)
        return {
            "laundry": laundry,
            "riders": rider_total,
            "simame": order.total - laundry - rider_total,
        }
