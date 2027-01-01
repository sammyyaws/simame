from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.generics import CreateAPIView, get_object_or_404
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from apps.accounts.permissions import IsAdministrator
from apps.logistics.services import (
    collect_with_code,
    confirm_rider_count,
    new_collection_code,
    partner_action,
    release_without_code,
    retry_handover,
)
from apps.payments.serializers import PaymentSerializer
from apps.payments.services import start_payment
from apps.support.claims import can_report, open_claim
from apps.support.serializers import ClaimRequestSerializer, ReviewSerializer
from common.api import InputMixin
from common.audit import record_audit
from common.exceptions import BusinessRuleError

from . import services
from .admin_serializers import AdminOrderSerializer, AdminOrderSummarySerializer
from .booking import create_quote
from .models import Order, OrderPhoto, OrderStatus, PhotoStage, Quote
from .serializers import (
    AdminRetrySerializer,
    ChooseItemsSerializer,
    CollectionCodeSerializer,
    CountOrderSerializer,
    CustomerOrderSerializer,
    OptionalReasonSerializer,
    OrderPhotoSerializer,
    OrderSummarySerializer,
    PartnerOrderSerializer,
    PartnerTripSerializer,
    PhotoUploadSerializer,
    QuoteIdSerializer,
    QuoteRequestSerializer,
    QuoteSerializer,
    ReadyDateSerializer,
    ReasonSerializer,
    RetrySerializer,
    StagePhotoUploadSerializer,
    TakeBackSerializer,
)
from .tasks import uncollected
from .tracking import timeline

WITH_DETAILS = ["items", "handovers", "counts", "photos", "claims__messages"]


class QuoteView(InputMixin, CreateAPIView):
    serializer_class = QuoteSerializer
    queryset = Quote.objects.all()

    @extend_schema(request=QuoteRequestSerializer, responses={201: QuoteSerializer})
    def create(self, request, *args, **kwargs):
        quote = create_quote(request.user, **self.read(QuoteRequestSerializer))
        return Response(QuoteSerializer(quote).data, status=status.HTTP_201_CREATED)


class OrderViewSet(InputMixin, viewsets.ReadOnlyModelViewSet):
    """Shared by the three views below: who can see an order, and how it is shown."""

    detail_serializer = None
    list_serializer = OrderSummarySerializer
    queryset = Order.objects.select_related(
        "customer", "branch__partner", "branch__city__region__country", "branch__city__pricing"
    )

    def get_queryset(self):
        related = ["items"] if self.action == "list" else WITH_DETAILS
        return super().get_queryset().prefetch_related(*related)

    def get_serializer_class(self):
        return self.list_serializer if self.action == "list" else self.detail_serializer

    def updated(self, **extra):
        """Show the order as it is now, after an action."""
        return Response({**self.detail_serializer(self.get_object()).data, **extra})

    def add_photo(self, stage, file):
        photo = OrderPhoto.objects.create(order=self.get_object(), stage=stage, file=file)
        return Response(OrderPhotoSerializer(photo).data, status=status.HTTP_201_CREATED)


class CustomerOrderViewSet(OrderViewSet):
    detail_serializer = CustomerOrderSerializer

    def get_queryset(self):
        return super().get_queryset().filter(customer=self.request.user)

    @extend_schema(request=QuoteIdSerializer, responses={201: CustomerOrderSerializer})
    def create(self, request):
        quote = self.read(QuoteIdSerializer)["quote"]
        get_object_or_404(Quote, pk=quote, customer=request.user)
        order = services.create_order(quote, request.user)
        data = CustomerOrderSerializer(self.get_queryset().get(pk=order.pk)).data
        return Response(data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def tracking(self, request, pk=None):
        order = self.get_object()
        return Response(
            {
                "status": order.status,
                "expected_ready_at": order.expected_ready_at,
                "timeline": timeline(order),
            }
        )

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def pay(self, request, pk=None):
        return Response(PaymentSerializer(start_payment(self.get_object())).data)

    @extend_schema(request=OptionalReasonSerializer)
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        reason = self.read(OptionalReasonSerializer)["reason"]
        services.cancel_order(self.get_object(), actor=request.user, reason=reason)
        return self.updated()

    @extend_schema(request=QuoteIdSerializer)
    @action(detail=True, methods=["post"])
    def move(self, request, pk=None):
        quote = self.read(QuoteIdSerializer)["quote"]
        get_object_or_404(Quote, pk=quote, customer=request.user)
        services.move_order(self.get_object(), quote, actor=request.user)
        return self.updated()

    @extend_schema(request=None)
    @action(detail=True, methods=["post"], url_path="confirm-pickup")
    def confirm_pickup(self, request, pk=None):
        """Agree with the number of items the rider counted at the door."""
        confirm_rider_count(self.get_object(), actor=request.user)
        return self.updated()

    @extend_schema(request=ReasonSerializer)
    @action(detail=True, methods=["post"])
    def recount(self, request, pk=None):
        """Disagree with the laundry's count."""
        reason = self.read(ReasonSerializer)["reason"]
        services.dispute_count(self.get_object(), reason=reason, actor=request.user)
        return self.updated()

    @extend_schema(request=ChooseItemsSerializer)
    @action(detail=True, methods=["post"])
    def choose(self, request, pk=None):
        """Wash only some of the counted items."""
        items = self.read(ChooseItemsSerializer)["items"]
        quantities = {line["item"]: line["quantity"] for line in items}
        services.choose_items(self.get_object(), quantities, actor=request.user)
        return self.updated()

    @extend_schema(request=TakeBackSerializer)
    @action(detail=True, methods=["post"], url_path="take-back")
    def take_back(self, request, pk=None):
        """Get everything back unwashed."""
        services.take_back(self.get_object(), actor=request.user, **self.read(TakeBackSerializer))
        return self.updated()

    @extend_schema(request=RetrySerializer)
    @action(detail=True, methods=["post"])
    def retry(self, request, pk=None):
        retry_handover(self.get_object(), actor=request.user, **self.read(RetrySerializer))
        return self.updated()

    @extend_schema(request=None)
    @action(detail=True, methods=["post"], url_path="collection-code")
    def collection_code(self, request, pk=None):
        return Response({"code": new_collection_code(self.get_object())})

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        services.complete_order(self.get_object(), actor=request.user)
        return self.updated()

    @extend_schema(request=PhotoUploadSerializer)
    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser])
    def photos(self, request, pk=None):
        if not can_report(self.get_object()):
            raise BusinessRuleError("A problem cannot be reported now.", "claim_closed")
        return self.add_photo(PhotoStage.CLAIM, self.read(PhotoUploadSerializer)["file"])

    @extend_schema(request=ClaimRequestSerializer)
    @action(detail=True, methods=["post"])
    def claims(self, request, pk=None):
        values = self.read(ClaimRequestSerializer)
        open_claim(self.get_object(), actor=request.user, **values)
        return self.updated()

    @extend_schema(request=ReviewSerializer)
    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        order = self.get_object()
        if order.status != OrderStatus.COMPLETED:
            raise BusinessRuleError("Confirm you have your clothes first.", "not_completed")
        if hasattr(order, "review"):
            raise BusinessRuleError("You already reviewed this order.", "already_reviewed")
        serializer = ReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(order=order)
        return self.updated()


class PartnerOrderViewSet(OrderViewSet):
    """Only the orders of the signed-in owner's own branches, and only once they are paid."""

    detail_serializer = PartnerOrderSerializer
    filterset_fields = {"status": ["exact", "in"], "branch": ["exact"]}

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .filter(branch__partner__owner=self.request.user, confirmed_at__isnull=False)
            .exclude(status__in=(OrderStatus.CHOOSING_LAUNDRY, OrderStatus.AWAITING_PAYMENT))
        )

    def run(self, service, **values):
        service(self.get_object(), actor=self.request.user, **values)
        return self.updated()

    @extend_schema(request=ReasonSerializer)
    @action(detail=True, methods=["post"])
    def refuse(self, request, pk=None):
        reason = self.read(ReasonSerializer)["reason"]
        services.refuse_order(self.get_object(), actor=request.user, reason=reason)
        return Response(status=status.HTTP_204_NO_CONTENT)  # It is no longer theirs to see.

    @extend_schema(request=StagePhotoUploadSerializer)
    @action(detail=True, methods=["post"], parser_classes=[MultiPartParser])
    def photos(self, request, pk=None):
        return self.add_photo(**self.read(StagePhotoUploadSerializer))

    @extend_schema(request=PartnerTripSerializer)
    @action(detail=True, methods=["post"])
    def trip(self, request, pk=None):
        values = dict(self.read(PartnerTripSerializer))
        direction, name = values.pop("direction"), values.pop("action")
        partner_action(self.get_object(), direction, name, actor=request.user, **values)
        return self.updated()

    @extend_schema(request=CountOrderSerializer)
    @action(detail=True, methods=["post"])
    def count(self, request, pk=None):
        """Count on arrival, count again, or correct a mistake before washing starts."""
        values = self.read(CountOrderSerializer, order=self.get_object())
        return self.run(services.count_order, **values)

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        return self.run(services.start_processing)

    @extend_schema(request=ReadyDateSerializer)
    @action(detail=True, methods=["post"], url_path="ready-date")
    def ready_date(self, request, pk=None):
        return self.run(services.change_ready_date, **self.read(ReadyDateSerializer))

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def ready(self, request, pk=None):
        return self.run(services.mark_ready)

    @extend_schema(request=CollectionCodeSerializer)
    @action(detail=True, methods=["post"])
    def collect(self, request, pk=None):
        return self.run(collect_with_code, **self.read(CollectionCodeSerializer))


class AdminOrderViewSet(OrderViewSet):
    permission_classes = [IsAdministrator]
    detail_serializer = AdminOrderSerializer
    list_serializer = AdminOrderSummarySerializer
    filterset_fields = {"status": ["exact"]}

    def get_queryset(self):
        orders = super().get_queryset()
        if search := self.request.query_params.get("search", "").strip():
            orders = orders.filter(
                Q(code__iexact=search)
                | Q(customer__phone__endswith=search.lstrip("0+"))
                | Q(branch__name__icontains=search)
            )
        if days := self.request.query_params.get("uncollected_days", ""):
            orders = orders.filter(pk__in=uncollected(int(days) if days.isdigit() else 0))
        return orders

    def act(self, name, service, reason_given="", **values):
        order = self.get_object()
        service(order, actor=self.request.user, **values)
        record_audit(
            actor=self.request.user,
            action=f"order.{name}",
            target=order,
            after={"reason": reason_given},
        )
        return self.updated()

    @extend_schema(request=ReasonSerializer)
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        reason = self.read(ReasonSerializer)["reason"]
        return self.act("cancel", services.cancel_order, reason, reason=reason)

    @extend_schema(request=CountOrderSerializer)
    @action(detail=True, methods=["post"])
    def count(self, request, pk=None):
        """Decide the count when the customer and the laundry still disagree."""
        values = self.read(CountOrderSerializer, order=self.get_object())
        return self.act("count", services.count_order, values["note"], by_admin=True, **values)

    @extend_schema(request=ReasonSerializer)
    @action(detail=True, methods=["post"])
    def refuse(self, request, pk=None):
        """The laundry closed unexpectedly: the customer chooses what happens next."""
        reason = self.read(ReasonSerializer)["reason"]
        return self.act("refuse", services.refuse_order, reason, reason=reason, by_admin=True)

    @extend_schema(request=ReasonSerializer)
    @action(detail=True, methods=["post"])
    def release(self, request, pk=None):
        reason = self.read(ReasonSerializer)["reason"]
        return self.act("released_without_code", release_without_code, reason, reason=reason)

    @extend_schema(request=AdminRetrySerializer)
    @action(detail=True, methods=["post"])
    def retry(self, request, pk=None):
        return self.act("retry_trip", retry_handover, **self.read(AdminRetrySerializer))
