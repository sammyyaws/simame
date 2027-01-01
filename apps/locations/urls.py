from django.urls import include, path
from rest_framework.routers import SimpleRouter

from .views import (
    AdminCityPricingView,
    AdminCityViewSet,
    AdminCountryListView,
    AdminRegionViewSet,
    CountryListView,
)

admin_router = SimpleRouter()
admin_router.register("cities", AdminCityViewSet, basename="admin-city")
admin_router.register("regions", AdminRegionViewSet, basename="admin-region")

urlpatterns = [
    path("countries/", CountryListView.as_view(), name="countries"),
    path("admin/countries/", AdminCountryListView.as_view(), name="admin-countries"),
    path(
        "admin/cities/<uuid:city_id>/pricing/",
        AdminCityPricingView.as_view(),
        name="admin-city-pricing",
    ),
    path("admin/", include(admin_router.urls)),
]
