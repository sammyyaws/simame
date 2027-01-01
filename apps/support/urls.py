from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import AdminClaimViewSet, ClaimViewSet, WorkloadView

router = SimpleRouter()
router.register("claims", ClaimViewSet, basename="claim")
router.register("admin/claims", AdminClaimViewSet, basename="admin-claim")

urlpatterns = [
    path("admin/workload/", WorkloadView.as_view(), name="admin-workload"),
    path("", include(router.urls)),
]
