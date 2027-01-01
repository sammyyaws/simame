from django.conf import settings
from django.db.models import Q
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.generics import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdministrator
from apps.logistics.views import DispatchView
from apps.orders.models import Order, OrderStatus
from apps.orders.tasks import uncollected
from apps.partners.models import Partner, PartnerStatus
from apps.payments.models import Payout, PayoutStatus, Refund, RefundStatus
from common.api import InputMixin
from common.audit import record_audit

from . import claims
from .models import OPEN_CLAIM, Claim
from .serializers import (
    AdminClaimSerializer,
    ClaimDecisionSerializer,
    ClaimSerializer,
    MessageSerializer,
    QuestionSerializer,
)


class ClaimViewSet(InputMixin, viewsets.ReadOnlyModelViewSet):
    """Claims on the signed-in person's own orders, as the customer or as the laundry."""

    serializer_class = ClaimSerializer
    queryset = Claim.objects.select_related("order__branch__partner").prefetch_related("messages")

    def get_queryset(self):
        user = self.request.user
        return (
            super()
            .get_queryset()
            .filter(Q(order__customer=user) | Q(order__branch__partner__owner=user))
        )

    @extend_schema(request=MessageSerializer)
    @action(detail=True, methods=["post"])
    def messages(self, request, pk=None):
        claim = self.get_object()
        role = "customer" if claim.order.customer_id == request.user.pk else "laundry"
        claims.add_message(claim, actor=request.user, role=role, **self.read(MessageSerializer))
        return Response(ClaimSerializer(self.get_object()).data)

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def withdraw(self, request, pk=None):
        own = self.get_queryset().filter(order__customer=request.user)
        claims.withdraw(get_object_or_404(own, pk=pk), actor=request.user)
        return Response(ClaimSerializer(self.get_object()).data)


class AdminClaimViewSet(InputMixin, viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdministrator]
    serializer_class = AdminClaimSerializer
    filterset_fields = {"status": ["exact", "in"]}
    queryset = Claim.objects.select_related(
        "rider", "order__branch__partner", "order__branch__city__pricing"
    ).prefetch_related("messages")

    @extend_schema(request=QuestionSerializer)
    @action(detail=True, methods=["post"])
    def ask(self, request, pk=None):
        claims.ask(self.get_object(), actor=request.user, **self.read(QuestionSerializer))
        return Response(self.get_serializer(self.get_object()).data)

    @extend_schema(request=ClaimDecisionSerializer)
    @action(detail=True, methods=["post"])
    def decision(self, request, pk=None):
        values = self.read(ClaimDecisionSerializer)
        claim = claims.decide_claim(self.get_object(), actor=request.user, **values)
        record_audit(actor=request.user, action="claim.decided", target=claim, after=dict(values))
        return Response(self.get_serializer(self.get_object()).data)


class WorkloadView(APIView):
    """How many things are waiting for the admin team."""

    permission_classes = [IsAdministrator]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        return Response(
            {
                "partners": Partner.objects.filter(status=PartnerStatus.SUBMITTED).count(),
                "dispatch": DispatchView.queryset.filter(
                    status__in=("scheduled", "failed")
                ).count(),
                "disputes": Order.objects.filter(status=OrderStatus.DISPUTED).count(),
                "claims": Claim.objects.filter(status__in=OPEN_CLAIM).count(),
                "refunds": Refund.objects.filter(status=RefundStatus.FAILED).count(),
                "payouts": Payout.objects.filter(status=PayoutStatus.PENDING).count(),
                "uncollected": uncollected(max(settings.UNCOLLECTED_REMINDER_DAYS)).count(),
            }
        )
