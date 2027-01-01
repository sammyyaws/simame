from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import (
    AdminPayoutViewSet,
    AdminRefundViewSet,
    CommissionRuleViewSet,
    FinanceReportView,
    PartnerEarningsView,
    PaymentAccountView,
    PaymentCheckView,
    SandboxPaymentView,
    WebhookView,
)

router = SimpleRouter()
router.register("payouts", AdminPayoutViewSet, basename="admin-payout")
router.register("refunds", AdminRefundViewSet, basename="admin-refund")
router.register("commission-rules", CommissionRuleViewSet, basename="admin-commission")

urlpatterns = [
    path("payments/webhook/", WebhookView.as_view(), name="payment-webhook"),
    path("payments/sandbox/", SandboxPaymentView.as_view(), name="payment-sandbox"),
    path("payments/<str:reference>/check/", PaymentCheckView.as_view(), name="payment-check"),
    path("partner/payment-account/", PaymentAccountView.as_view(), name="payment-account"),
    path("partner/earnings/", PartnerEarningsView.as_view(), name="partner-earnings"),
    path("admin/finance/", FinanceReportView.as_view(), name="admin-finance"),
    path("admin/", include(router.urls)),
]
