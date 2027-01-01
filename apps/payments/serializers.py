from rest_framework import serializers

from .models import CommissionRule, LedgerEntry, Payment, Payout, Refund


class RefundSerializer(serializers.ModelSerializer):
    order = serializers.UUIDField(source="payment.order_id", read_only=True)
    order_code = serializers.CharField(source="payment.order.code", read_only=True)
    currency = serializers.CharField(source="payment.currency", read_only=True)

    class Meta:
        model = Refund
        fields = [
            "id",
            "order",
            "order_code",
            "kind",
            "status",
            "amount",
            "currency",
            "reason",
            "failure",
            "created_at",
        ]


class PaymentSerializer(serializers.ModelSerializer):
    refunds = RefundSerializer(many=True, read_only=True)

    class Meta:
        model = Payment
        fields = [
            "id",
            "order",
            "reference",
            "status",
            "amount",
            "laundry_amount",
            "currency",
            "checkout_url",
            "paid_at",
            "refunds",
        ]


class PayoutSerializer(serializers.ModelSerializer):
    payee_name = serializers.CharField(source="payee.name", read_only=True)
    payee_kind = serializers.SerializerMethodField()
    payout_network = serializers.CharField(source="payee.payout_network", read_only=True)
    payout_number = serializers.CharField(source="payee.payout_number", read_only=True)
    payout_name = serializers.CharField(source="payee.payout_name", read_only=True)

    class Meta:
        model = Payout
        fields = [
            "id",
            "payee_name",
            "payee_kind",
            "payout_network",
            "payout_number",
            "payout_name",
            "status",
            "amount",
            "currency",
            "transfer_reference",
            "created_at",
            "paid_at",
        ]

    def get_payee_kind(self, payout) -> str:
        return "rider" if payout.rider_id else "laundry"


class MarkPaidSerializer(serializers.Serializer):
    transfer_reference = serializers.CharField(max_length=80)


class CommissionRuleSerializer(serializers.ModelSerializer):
    city_name = serializers.CharField(source="city.name", read_only=True, default=None)
    partner_name = serializers.CharField(source="partner.name", read_only=True, default=None)

    class Meta:
        model = CommissionRule
        fields = ["id", "city", "city_name", "partner", "partner_name", "rate"]
        validators = []  # The unique scope is checked below, with a clearer message.

    def validate(self, attrs):
        city = attrs.get("city", getattr(self.instance, "city", None))
        partner = attrs.get("partner", getattr(self.instance, "partner", None))
        if city and partner:
            raise serializers.ValidationError("Choose a city or a laundry, not both.")
        same = CommissionRule.objects.filter(city=city, partner=partner)
        if self.instance:
            same = same.exclude(pk=self.instance.pk)
        if same.exists():
            raise serializers.ValidationError(
                "There is already a rate for this. Change it instead."
            )
        return attrs


class EarningSerializer(serializers.ModelSerializer):
    """A line on a laundry's statement. Money in is positive, money out is negative."""

    order_code = serializers.CharField(source="transaction.order.code", default=None)
    kind = serializers.SerializerMethodField()
    amount = serializers.SerializerMethodField()

    class Meta:
        model = LedgerEntry
        fields = ["id", "kind", "order_code", "amount", "currency", "created_at"]

    def get_kind(self, entry) -> str:
        return entry.transaction.key.split(":")[0]

    def get_amount(self, entry) -> int:
        return -entry.amount


class SandboxSerializer(serializers.Serializer):
    reference = serializers.CharField(max_length=40)
    is_paid = serializers.BooleanField()


class NetworkSerializer(serializers.Serializer):
    code = serializers.CharField()
    name = serializers.CharField()


class PaymentAccountSerializer(serializers.Serializer):
    network = serializers.CharField(max_length=40)
    number = serializers.RegexField(
        r"^\d{6,20}$", error_messages={"invalid": "Enter the number using digits only."}
    )
    name = serializers.CharField(max_length=120)
