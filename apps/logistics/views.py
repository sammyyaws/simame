from django.db import transaction
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.generics import GenericAPIView, ListAPIView, get_object_or_404
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from apps.accounts.permissions import IsAdministrator
from apps.orders.models import OrderPhoto, OrderStatus
from apps.orders.serializers import HandoverSerializer, OrderPhotoSerializer, PhotoUploadSerializer
from apps.partners.places import place_details
from common.api import InputMixin
from common.audit import AuditedModelMixin, record_audit
from common.exceptions import BusinessRuleError
from common.links import map_link
from common.models import PlatformSettings

from .models import Direction, Handover, HandoverStatus, Rider, RiderStatus
from .serializers import (
    AssignSerializer,
    RiderFileSerializer,
    RiderSerializer,
    RiderStatusSerializer,
    TripActionSerializer,
    TripSerializer,
    shows_customer,
)
from .services import assign_rider, find_trip, photo_stage, trip_action, trip_actions


class TripLinkMixin(InputMixin):
    """The secret link is the only permission a rider needs."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "trip"

    def get_trip(self):
        trip = find_trip(self.kwargs["token"])
        if trip is None:
            raise NotFound("This trip link has ended. Ask Simame for a new one.")
        return trip


def _customer_place(handover):
    return {
        "name": handover.order.customer.full_name,
        "phone": handover.phone,
        "address": handover.address,
        "landmark": handover.landmark,
        "map_link": map_link(handover.latitude, handover.longitude),
    }


def trip_details(trip):
    """The customer's details stay hidden until the rider accepts."""
    handover = trip.handover
    order = handover.order
    actions = trip_actions(trip)
    stage = next((s for name in actions if (s := photo_stage(handover, name))), None)
    return {
        "code": order.code,
        "direction": handover.direction,
        "status": trip.status,
        "scheduled_date": order.scheduled_date,
        "currency": order.currency,
        "rider_pay": trip.rider_pay,
        "distance_km": handover.distance_km,
        "wait_minutes": PlatformSettings.load().rider_wait_minutes,
        "actions": actions,
        "needs_photo": bool(stage) and not order.photos.filter(stage=stage).exists(),
        "laundry": place_details(order.branch),
        "customer": _customer_place(handover) if shows_customer(trip) else None,
    }


class TripView(TripLinkMixin, GenericAPIView):
    serializer_class = TripActionSerializer

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request, token):
        return Response(trip_details(self.get_trip()))


class TripStatusView(TripLinkMixin, GenericAPIView):
    serializer_class = TripActionSerializer

    @extend_schema(request=TripActionSerializer, responses=OpenApiTypes.OBJECT)
    def post(self, request, token):
        values = dict(self.read(TripActionSerializer))
        trip = trip_action(self.get_trip(), values.pop("action"), **values)
        # The link stops working when the trip ends, so say so instead of showing it again.
        is_over = not trip_actions(trip)
        return Response({"is_over": is_over, "trip": None if is_over else trip_details(trip)})


class TripPhotoView(TripLinkMixin, GenericAPIView):
    parser_classes = [MultiPartParser]
    serializer_class = PhotoUploadSerializer

    @extend_schema(request=PhotoUploadSerializer, responses={201: OrderPhotoSerializer})
    def post(self, request, token):
        trip = self.get_trip()
        stage = next(
            (s for name in trip_actions(trip) if (s := photo_stage(trip.handover, name))), None
        )
        if stage is None:
            raise BusinessRuleError("No photo is needed at this step.", "no_photo_needed")
        file = self.read(PhotoUploadSerializer)["file"]
        photo = OrderPhoto.objects.create(order=trip.handover.order, stage=stage, file=file)
        return Response(OrderPhotoSerializer(photo).data, status=status.HTTP_201_CREATED)


class RiderViewSet(AuditedModelMixin, InputMixin, viewsets.ModelViewSet):
    permission_classes = [IsAdministrator]
    http_method_names = ["get", "post", "patch", "options"]
    serializer_class = RiderSerializer
    filterset_fields = ["status", "city"]
    queryset = Rider.objects.select_related("city")

    def _snapshot(self, instance):
        # File links change every time, so they would fill the audit log with noise.
        return {k: v for k, v in super()._snapshot(instance).items() if k != "files"}

    @extend_schema(request=RiderFileSerializer)
    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser])
    def files(self, request, pk=None):
        rider, values = self.get_object(), self.read(RiderFileSerializer)
        setattr(rider, values["kind"], values["file"])
        rider.save()
        return Response(self.get_serializer(rider).data)

    @extend_schema(request=RiderStatusSerializer)
    @action(detail=True, methods=["post"])
    @transaction.atomic
    def status(self, request, pk=None):
        rider, new = self.get_object(), self.read(RiderStatusSerializer)["status"]
        if new == RiderStatus.APPROVED and not (rider.id_document and rider.agreement):
            raise BusinessRuleError(
                "Add the identity document and signed agreement first.", "rider_incomplete"
            )
        before = {"status": rider.status}
        rider.status = new
        rider.save(update_fields=["status", "updated_at"])
        record_audit(
            actor=request.user,
            action=f"rider.{new}",
            target=rider,
            before=before,
            after={"status": new},
        )
        return Response(self.get_serializer(rider).data)


class DispatchSerializer(HandoverSerializer):
    """One line on the dispatch board."""

    class Meta(HandoverSerializer.Meta):
        fields = [*HandoverSerializer.Meta.fields]

    def to_representation(self, handover):
        order = handover.order
        trip = next(iter(handover.trips.all()), None)
        return {
            **super().to_representation(handover),
            "order": str(order.pk),
            "code": order.code,
            "currency": order.currency,
            "scheduled_date": order.scheduled_date,
            "customer_name": order.customer.full_name,
            "branch": place_details(order.branch),
            "branch_city": str(order.branch.city_id),
            "latest_trip": TripSerializer(trip).data if trip else None,
        }


class DispatchView(ListAPIView):
    """Simame trips that are waiting, moving or failed, oldest first."""

    permission_classes = [IsAdministrator]
    serializer_class = DispatchSerializer
    queryset = (
        Handover.objects.filter(method="simame_rider")
        .exclude(status=HandoverStatus.DONE)
        .filter(order__status__in=(OrderStatus.CONFIRMED, OrderStatus.READY))
        .exclude(direction=Direction.RETURN, order__status=OrderStatus.CONFIRMED)
        .select_related("order__customer", "order__branch__city__region__country")
        .prefetch_related("trips__rider", "order__branch__hours")
        .order_by("order__scheduled_date", "order__created_at")
    )


class AssignRiderView(InputMixin, GenericAPIView):
    permission_classes = [IsAdministrator]
    serializer_class = AssignSerializer

    @extend_schema(request=AssignSerializer, responses={201: TripSerializer})
    def post(self, request, pk):
        handover = get_object_or_404(Handover, pk=pk)
        trip = assign_rider(handover, self.read(AssignSerializer)["rider"], actor=request.user)
        return Response(TripSerializer(trip).data, status=status.HTTP_201_CREATED)
