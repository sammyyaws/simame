from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import (
    AddressViewSet,
    AdministratorView,
    LoginCodeView,
    MeView,
    SessionView,
)

router = SimpleRouter()
router.register("addresses", AddressViewSet, basename="address")

urlpatterns = [
    path("auth/code/", LoginCodeView.as_view(), name="login-code"),
    path("auth/session/", SessionView.as_view(), name="session"),
    path("me/", MeView.as_view(), name="me"),
    path("admin/administrators/", AdministratorView.as_view(), name="administrators"),
    path("", include(router.urls)),
]
