from django.db import IntegrityError, transaction
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdministrator
from apps.catalogue.services import set_branch_prices
from common.exceptions import BusinessRuleError

from .models import Branch, Partner
from .serializers import (
    AdminPartnerListSerializer,
    AdminPartnerSerializer,
    BranchPhotoSerializer,
    BranchSerializer,
    DecisionSerializer,
    DocumentUploadSerializer,
    PartnerSerializer,
    PriceListSerializer,
    ScheduleSerializer,
)
from .services import (
    decide_partner,
    ensure_editable,
    save_branch_photo,
    save_document,
    set_schedule,
    submit_partner,
)


class OwnPartnerMixin:
    """Every partner endpoint starts from the signed-in owner, never from an id in the request."""

    def find_partner(self):
        return Partner.objects.filter(owner=self.request.user).select_related("country").first()

    def get_partner(self):
        partner = self.find_partner()
        if partner is None:
            raise NotFound("Register your laundry first.")
        return partner

    def partner_response(self, partner, **kwargs):
        return Response({"partner": PartnerSerializer(partner).data if partner else None}, **kwargs)


class PartnerProfileView(OwnPartnerMixin, APIView):
    @extend_schema(responses=PartnerSerializer)
    def get(self, request):
        return self.partner_response(self.find_partner())

    @extend_schema(request=PartnerSerializer, responses=PartnerSerializer)
    def post(self, request):
        serializer = PartnerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                partner = serializer.save(owner=request.user)
        except IntegrityError as exc:
            raise BusinessRuleError("You already registered a laundry.", "partner_exists") from exc
        return self.partner_response(partner, status=status.HTTP_201_CREATED)

    @extend_schema(request=PartnerSerializer, responses=PartnerSerializer)
    def patch(self, request):
        partner = self.get_partner()
        ensure_editable(partner)
        serializer = PartnerSerializer(partner, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        return self.partner_response(serializer.save())


class PartnerDocumentView(OwnPartnerMixin, APIView):
    parser_classes = [MultiPartParser]

    @extend_schema(request=DocumentUploadSerializer, responses=PartnerSerializer)
    def post(self, request):
        partner = self.get_partner()
        serializer = DocumentUploadSerializer(data=request.data, context={"partner": partner})
        serializer.is_valid(raise_exception=True)
        save_document(partner, **serializer.validated_data)
        return self.partner_response(partner)


class PartnerSubmitView(OwnPartnerMixin, APIView):
    @extend_schema(request=None, responses=PartnerSerializer)
    def post(self, request):
        return self.partner_response(submit_partner(self.get_partner(), actor=request.user))


class PartnerBranchViewSet(OwnPartnerMixin, viewsets.ModelViewSet):
    serializer_class = BranchSerializer
    pagination_class = None
    http_method_names = ["get", "post", "patch", "put", "options"]
    queryset = Branch.objects.select_related("city__region__country")

    def get_queryset(self):
        return super().get_queryset().filter(partner__owner=self.request.user.pk)

    def get_serializer_context(self):
        return {**super().get_serializer_context(), "partner": self.find_partner()}

    def perform_create(self, serializer):
        serializer.save(partner=self.get_partner())

    def create(self, request, *args, **kwargs):
        self.get_partner()
        return super().create(request, *args, **kwargs)

    @extend_schema(request=ScheduleSerializer)
    @action(detail=True, methods=["put"])
    def schedule(self, request, pk=None):
        branch = self.get_object()
        serializer = ScheduleSerializer(branch, data=request.data)
        serializer.is_valid(raise_exception=True)
        values = dict(serializer.validated_data)
        set_schedule(branch, special_days=values.pop("upcoming_special_days"), **values)
        return Response(self.get_serializer(self.get_object()).data)

    @extend_schema(request=BranchPhotoSerializer)
    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser])
    def photo(self, request, pk=None):
        branch = self.get_object()
        serializer = BranchPhotoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        save_branch_photo(branch, serializer.validated_data["file"])
        return Response(self.get_serializer(branch).data)

    @extend_schema(request=PriceListSerializer)
    @action(detail=True, methods=["get", "put"])
    def prices(self, request, pk=None):
        branch = self.get_object()
        if request.method == "PUT":
            serializer = PriceListSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            set_branch_prices(branch, serializer.validated_data["prices"], request.user)
        return Response({"currency": branch.currency, **PriceListSerializer(branch).data})


class AdminPartnerViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdministrator]
    filterset_fields = ["status"]
    queryset = Partner.objects.select_related("owner", "country")

    def get_serializer_class(self):
        return AdminPartnerListSerializer if self.action == "list" else AdminPartnerSerializer

    @extend_schema(request=DecisionSerializer)
    @action(detail=True, methods=["post"])
    def decision(self, request, pk=None):
        serializer = DecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        partner = decide_partner(self.get_object(), actor=request.user, **serializer.validated_data)
        return Response(AdminPartnerSerializer(partner).data)
