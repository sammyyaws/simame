from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdministrator
from common.audit import AuditedModelMixin

from .models import GarmentType, Service
from .serializers import GarmentTypeSerializer, ServiceSerializer


class CatalogueView(APIView):
    """Everything a laundry can set a price for."""

    permission_classes = [AllowAny]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        return Response(
            {
                "services": ServiceSerializer(
                    Service.objects.filter(is_active=True), many=True
                ).data,
                "garment_types": GarmentTypeSerializer(
                    GarmentType.objects.filter(is_active=True), many=True
                ).data,
            }
        )


class AdminCatalogueViewSet(AuditedModelMixin, viewsets.ModelViewSet):
    """Items are switched off rather than deleted, because prices and orders refer to them."""

    permission_classes = [IsAdministrator]
    pagination_class = None
    http_method_names = ["get", "post", "patch", "options"]


class AdminServiceViewSet(AdminCatalogueViewSet):
    serializer_class = ServiceSerializer
    queryset = Service.objects.all()


class AdminGarmentTypeViewSet(AdminCatalogueViewSet):
    serializer_class = GarmentTypeSerializer
    queryset = GarmentType.objects.all()
