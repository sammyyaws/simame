from rest_framework import mixins, viewsets
from rest_framework.generics import ListAPIView, RetrieveUpdateAPIView, get_object_or_404
from rest_framework.permissions import AllowAny

from apps.accounts.permissions import IsAdministrator
from common.audit import AuditedModelMixin

from .models import City, CityPricing, Country, Region
from .serializers import (
    AdminCitySerializer,
    AdminCountrySerializer,
    CityPricingSerializer,
    CountrySerializer,
    RegionSerializer,
)


class CountryListView(ListAPIView):
    """Countries with their cities, for menus and the public site."""

    permission_classes = [AllowAny]
    pagination_class = None
    serializer_class = CountrySerializer
    queryset = Country.objects.prefetch_related("regions__cities__region__country")


class AdminCountryListView(ListAPIView):
    permission_classes = [IsAdministrator]
    pagination_class = None
    serializer_class = AdminCountrySerializer
    queryset = Country.objects.prefetch_related("regions")


class AdminRegionViewSet(AuditedModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet):
    permission_classes = [IsAdministrator]
    serializer_class = RegionSerializer
    queryset = Region.objects.all()


class AdminCityViewSet(AuditedModelMixin, viewsets.ModelViewSet):
    permission_classes = [IsAdministrator]
    http_method_names = ["get", "post", "patch", "options"]
    serializer_class = AdminCitySerializer
    queryset = City.objects.select_related("region__country", "pricing").prefetch_related(
        "pricing__distance_bands"
    )


class AdminCityPricingView(AuditedModelMixin, RetrieveUpdateAPIView):
    permission_classes = [IsAdministrator]
    http_method_names = ["get", "patch", "options"]
    serializer_class = CityPricingSerializer

    def get_object(self):
        queryset = CityPricing.objects.prefetch_related("distance_bands")
        return get_object_or_404(queryset, city_id=self.kwargs["city_id"])
