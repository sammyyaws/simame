from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import (
    AdminPartnerViewSet,
    PartnerBranchViewSet,
    PartnerDocumentView,
    PartnerProfileView,
    PartnerSubmitView,
)

partner_router = SimpleRouter()
partner_router.register("branches", PartnerBranchViewSet, basename="partner-branch")

admin_router = SimpleRouter()
admin_router.register("partners", AdminPartnerViewSet, basename="admin-partner")

urlpatterns = [
    path("partner/profile/", PartnerProfileView.as_view(), name="partner-profile"),
    path("partner/documents/", PartnerDocumentView.as_view(), name="partner-documents"),
    path("partner/submit/", PartnerSubmitView.as_view(), name="partner-submit"),
    path("partner/", include(partner_router.urls)),
    path("admin/", include(admin_router.urls)),
]
