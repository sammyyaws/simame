from rest_framework import serializers

from .models import Claim, ClaimKind, ClaimMessage, Responsible, Review


class ClaimMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClaimMessage
        fields = ["id", "author_role", "body", "created_at"]


class ClaimSerializer(serializers.ModelSerializer):
    messages = ClaimMessageSerializer(many=True, read_only=True)

    class Meta:
        model = Claim
        fields = [
            "id",
            "order",
            "kind",
            "description",
            "status",
            "answer_by",
            "responsible",
            "compensation",
            "decision_reason",
            "decided_at",
            "created_at",
            "messages",
        ]


class AdminClaimSerializer(ClaimSerializer):
    order_code = serializers.CharField(source="order.code", read_only=True)
    currency = serializers.CharField(source="order.currency", read_only=True)
    branch_name = serializers.CharField(source="order.branch.name", read_only=True)
    rider_name = serializers.CharField(source="rider.name", read_only=True, default=None)
    can_recover_from_rider = serializers.BooleanField(
        source="rider.allows_recovery", read_only=True, default=False
    )
    compensation_limit = serializers.SerializerMethodField()

    class Meta(ClaimSerializer.Meta):
        fields = [
            *ClaimSerializer.Meta.fields,
            "order_code",
            "currency",
            "branch_name",
            "rider_name",
            "can_recover_from_rider",
            "compensation_limit",
        ]

    def get_compensation_limit(self, claim) -> int:
        from .claims import compensation_limit

        return compensation_limit(claim.order)


class ClaimRequestSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=ClaimKind.choices)
    description = serializers.CharField(max_length=2000)


class MessageSerializer(serializers.Serializer):
    body = serializers.CharField(max_length=2000)


class QuestionSerializer(MessageSerializer):
    side = serializers.ChoiceField(choices=["customer", "laundry"])


class ClaimDecisionSerializer(serializers.Serializer):
    is_upheld = serializers.BooleanField()
    reason = serializers.CharField(max_length=1000)
    responsible = serializers.ChoiceField(choices=Responsible.choices, allow_blank=True, default="")
    compensation = serializers.IntegerField(min_value=0, default=0)

    def validate(self, attrs):
        if attrs["is_upheld"] and not attrs["responsible"]:
            raise serializers.ValidationError({"responsible": ["Say who is responsible."]})
        return attrs


class ReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ["rating", "comment", "created_at"]
