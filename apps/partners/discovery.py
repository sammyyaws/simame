"""What customers see before they order."""

from django.db.models import Avg, Count, Min
from django.http import FileResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.exceptions import NotFound
from rest_framework.generics import GenericAPIView, get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalogue.serializers import BranchPriceSerializer
from apps.logistics.pricing import offered_methods, price_trip
from apps.orders.booking import available_dates, opening_on
from apps.orders.models import HandoverMethod
from apps.support.models import Review
from common.geo import straight_line_km
from common.time import local_now
from common.validators import LATITUDE, LONGITUDE

from .models import Branch
from .places import place_details

PHOTO_CACHE_SECONDS = 60 * 60
RECENT_REVIEWS = 10


class PlaceFilterSerializer(serializers.Serializer):
    city = serializers.UUIDField(required=False)
    latitude = serializers.DecimalField(
        max_digits=9, decimal_places=6, validators=LATITUDE, required=False
    )
    longitude = serializers.DecimalField(
        max_digits=9, decimal_places=6, validators=LONGITUDE, required=False
    )


def bookable_branches():
    return (
        Branch.objects.bookable()
        .select_related("partner", "city__region__country", "city__pricing")
        .prefetch_related("hours", "city__pricing__distance_bands")
        .annotate(
            from_price=Min("prices__amount"),
            rating=Avg("orders__review__rating"),
            review_count=Count("orders__review", distinct=True),
        )
    )


def _delivery(branch, latitude, longitude):
    """The fee for one trip with each kind of rider, or None when the place is too far."""
    options = []
    for method in offered_methods(branch):
        if method == HandoverMethod.SELF_SERVICE:
            options.append({"method": method, "fee": 0})
        elif latitude is None:
            options.append({"method": method, "fee": None})
        elif price := price_trip(branch, method, latitude, longitude):
            options.append({"method": method, "fee": price.fee})
    return options


def _is_open_now(branch):
    now = local_now(branch.city.timezone)
    day = opening_on(branch, now.date())
    return bool(day and day.opens_at <= now.time() < day.closes_at)


def summary(branch, latitude=None, longitude=None):
    distance = None
    if latitude is not None:
        distance = round(
            straight_line_km(branch.latitude, branch.longitude, latitude, longitude), 1
        )
    return {
        **place_details(branch),
        "currency": branch.currency,
        "from_price": branch.from_price,
        "rating": round(branch.rating, 1) if branch.rating else None,
        "review_count": branch.review_count,
        "is_open_now": _is_open_now(branch),
        "distance_km": distance,
        "delivery": _delivery(branch, latitude, longitude),
        "turnaround_hours": branch.turnaround_hours,
        "express_hours": branch.express_hours,
    }


class BranchSearchView(GenericAPIView):
    """Open, approved laundries, nearest first. Simame never ranks or picks for the customer."""

    permission_classes = [AllowAny]
    serializer_class = PlaceFilterSerializer

    @extend_schema(
        operation_id="branches_search",
        parameters=[PlaceFilterSerializer],
        responses=OpenApiTypes.OBJECT,
    )
    def get(self, request):
        serializer = PlaceFilterSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        where = serializer.validated_data
        latitude, longitude = where.get("latitude"), where.get("longitude")
        if longitude is None:
            latitude = None
        branches = bookable_branches()
        if "city" in where:
            branches = branches.filter(city=where["city"])
        results = [
            summary(branch, latitude, longitude)
            for branch in branches
            if latitude is None or branch.city.contains(latitude, longitude)
        ]
        results.sort(key=lambda item: (item["distance_km"] or 0, item["name"]))
        return Response(results)


class BranchDetailView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request, pk):
        branch = get_object_or_404(bookable_branches(), pk=pk)
        customer = request.user if request.user.is_authenticated else None
        pricing = branch.city.pricing
        prices = branch.prices.filter(service__is_active=True, garment_type__is_active=True)
        reviews = Review.objects.filter(order__branch=branch).exclude(comment="")
        return Response(
            {
                **summary(branch),
                "prices": BranchPriceSerializer(prices, many=True).data,
                "dates": available_dates(branch, customer),
                "express_charge": pricing.express_charge,
                "minimum_order": pricing.minimum_order,
                "max_distance_km": pricing.max_distance_km,
                "distance_bands": [
                    {"up_to_km": band.up_to_km, "fee": band.fee}
                    for band in pricing.distance_bands.all()
                ],
                "reviews": [
                    {"rating": r.rating, "comment": r.comment, "created_at": r.created_at}
                    for r in reviews[:RECENT_REVIEWS]
                ],
            }
        )


class BranchDirectionsView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request, pk):
        return Response(place_details(get_object_or_404(bookable_branches(), pk=pk)))


class BranchPhotoView(APIView):
    """Shopfront photos are public, unlike every other file."""

    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(responses=OpenApiTypes.BINARY)
    def get(self, request, pk):
        branch = get_object_or_404(Branch, pk=pk)
        if not branch.photo or not branch.photo.storage.exists(branch.photo.name):
            raise NotFound
        response = FileResponse(branch.photo.open("rb"))
        response["Cache-Control"] = f"public, max-age={PHOTO_CACHE_SECONDS}"
        return response
