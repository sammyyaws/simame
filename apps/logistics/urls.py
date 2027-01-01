from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import (
    AssignRiderView,
    DispatchView,
    RiderViewSet,
    TripPhotoView,
    TripStatusView,
    TripView,
)

router = SimpleRouter()
router.register("riders", RiderViewSet, basename="admin-rider")

urlpatterns = [
    path("trips/<str:token>/", TripView.as_view(), name="trip"),
    path("trips/<str:token>/status/", TripStatusView.as_view(), name="trip-status"),
    path("trips/<str:token>/photos/", TripPhotoView.as_view(), name="trip-photos"),
    path("admin/dispatch/", DispatchView.as_view(), name="admin-dispatch"),
    path("admin/handovers/<uuid:pk>/assign/", AssignRiderView.as_view(), name="assign-rider"),
    path("admin/", include(router.urls)),
]
