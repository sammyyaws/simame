from django.db.models import Sum
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers as drf_serializers
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.generics import GenericAPIView, ListAPIView, get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdministrator, IsSuperAdministrator
from apps.partners.serializers import PartnerSerializer
from apps.partners.views import OwnPartnerMixin
from common.api import InputMixin
from common.audit import AuditedModelMixin
from common.exceptions import BusinessRuleError
from integrations.payments import get_payment_provider
from integrations.payments.sandbox import SandboxPaymentProvider

from .accounts import payout_networks, save_payment_account
from .ledger import earnings, owed
from .models import Account, CommissionRule, LedgerEntry, Payment, Payout, Refund
from .payouts import cancel_payout, mark_paid, payable, prepare_payouts
from .serializers import (
    CommissionRuleSerializer,
    EarningSerializer,
    MarkPaidSerializer,
    NetworkSerializer,
    PaymentAccountSerializer,
    PaymentSerializer,
    PayoutSerializer,
    RefundSerializer,
    SandboxSerializer,
)
from .services import confirm_payment, handle_webhook, laundry_debt, send_refund


class PaymentCheckView(APIView):
    """The customer came back from the payment page. Ask the payment company what happened."""

    @extend_schema(request=None, responses=PaymentSerializer)
    def post(self, request, reference):
        payment = get_object_or_404(Payment, reference=reference, order__customer=request.user)
        confirm_payment(payment.reference)
        payment.refresh_from_db()
        return Response(PaymentSerializer(payment).data)


class WebhookView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(request=OpenApiTypes.OBJECT, responses={200: None, 401: None})
    def post(self, request):
        if not handle_webhook(request.headers, request.body):
            return Response(status=status.HTTP_401_UNAUTHORIZED)
        return Response(status=status.HTTP_200_OK)


class SandboxPaymentView(InputMixin, APIView):
    """The pretend checkout page. It does not exist when a real provider is set."""

    @extend_schema(request=SandboxSerializer, responses={204: None})
    def post(self, request):
        provider = get_payment_provider()
        if not isinstance(provider, SandboxPaymentProvider):
            raise NotFound
        values = self.read(SandboxSerializer)
        get_object_or_404(Payment, reference=values["reference"], order__customer=request.user)
        provider.finish(**values)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PaymentAccountView(OwnPartnerMixin, InputMixin, APIView):
    """GET the banks and mobile money networks; POST where this laundry wants to be paid."""

    @extend_schema(responses=NetworkSerializer(many=True))
    def get(self, request):
        networks = payout_networks(self.get_partner().country.currency)
        return Response(NetworkSerializer(networks, many=True).data)

    @extend_schema(request=PaymentAccountSerializer, responses=PartnerSerializer)
    def post(self, request):
        partner = self.get_partner()
        values = self.read(PaymentAccountSerializer)
        return self.partner_response(save_payment_account(partner, actor=request.user, **values))


class PartnerEarningsView(OwnPartnerMixin, ListAPIView):
    serializer_class = EarningSerializer
    queryset = LedgerEntry.objects.select_related("transaction__order")

    def get_queryset(self):
        return super().get_queryset().filter(pk__in=earnings(self.get_partner()).values("pk"))

    def list(self, request, *args, **kwargs):
        partner = self.get_partner()
        total, ready = owed(earnings(partner)), payable(partner)
        response = super().list(request, *args, **kwargs)
        response.data["balances"] = [
            {
                "currency": currency,
                "payable": max(ready[currency], 0),
                "held": amount - ready[currency],
                "owes": laundry_debt(partner, currency=currency),
            }
            for currency, amount in total.items()
        ]
        response.data["payouts"] = PayoutSerializer(partner.payouts.all()[:20], many=True).data
        return response


class AdminPayoutViewSet(InputMixin, viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdministrator]
    serializer_class = PayoutSerializer
    filterset_fields = ["status"]
    queryset = Payout.objects.select_related("partner", "rider")

    @extend_schema(request=None)
    @action(detail=False, methods=["post"])
    def prepare(self, request):
        return Response({"created": len(prepare_payouts())})

    @extend_schema(request=MarkPaidSerializer)
    @action(detail=True, methods=["post"])
    def paid(self, request, pk=None):
        values = self.read(MarkPaidSerializer)
        payout = mark_paid(self.get_object(), actor=request.user, **values)
        return Response(PayoutSerializer(payout).data)

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return Response(PayoutSerializer(cancel_payout(self.get_object(), actor=request.user)).data)


class AdminRefundViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdministrator]
    serializer_class = RefundSerializer
    filterset_fields = {"status": ["exact", "in"]}
    queryset = Refund.objects.select_related("payment__order")

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def retry(self, request, pk=None):
        refund = send_refund(self.get_object().pk)
        if refund.failure:
            raise BusinessRuleError(f"Not sent: {refund.failure}", "refund_failed")
        return Response(RefundSerializer(refund).data)


class CommissionRuleViewSet(AuditedModelMixin, viewsets.ModelViewSet):
    """Everyone in the admin team can see the rates; only a super administrator changes them."""

    pagination_class = None
    http_method_names = ["get", "post", "patch", "delete", "options"]
    serializer_class = CommissionRuleSerializer
    queryset = CommissionRule.objects.select_related("city", "partner").order_by("created_at")

    def get_permissions(self):
        is_reading = self.request.method in ("GET", "OPTIONS")
        return [IsAdministrator() if is_reading else IsSuperAdministrator()]

    def perform_destroy(self, rule):
        if rule.city_id is None and rule.partner_id is None:
            raise PermissionDenied("The default rate can change but not be removed.")
        self._audit("deleted", rule)
        rule.delete()


class PeriodSerializer(drf_serializers.Serializer):
    start = drf_serializers.DateField(required=False)
    end = drf_serializers.DateField(required=False)


class FinanceReportView(GenericAPIView):
    """Totals for every ledger account. Each currency's total must be zero."""

    permission_classes = [IsAdministrator]
    serializer_class = PeriodSerializer

    @extend_schema(parameters=[PeriodSerializer], responses=OpenApiTypes.OBJECT)
    def get(self, request):
        serializer = PeriodSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        period = serializer.validated_data
        entries = LedgerEntry.objects.all()
        if start := period.get("start"):
            entries = entries.filter(created_at__date__gte=start)
        if end := period.get("end"):
            entries = entries.filter(created_at__date__lte=end)
        report = {}
        rows = entries.order_by().values("currency", "account").annotate(total=Sum("amount"))
        for row in rows:
            accounts = report.setdefault(row["currency"], dict.fromkeys(Account.values, 0))
            accounts[row["account"]] = row["total"]
        return Response(
            [
                {
                    "currency": currency,
                    "accounts": accounts,
                    "is_balanced": sum(accounts.values()) == 0,
                }
                for currency, accounts in sorted(report.items())
            ]
        )
