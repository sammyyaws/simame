from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import AdminOrderViewSet, CustomerOrderViewSet, PartnerOrderViewSet, QuoteView

router = SimpleRouter()
router.register("orders", CustomerOrderViewSet, basename="order")
router.register("partner/orders", PartnerOrderViewSet, basename="partner-order")
router.register("admin/orders", AdminOrderViewSet, basename="admin-order")

urlpatterns = [path("quotes/", QuoteView.as_view(), name="quotes"), path("", include(router.urls))]
