"""Everything before payment: open days, prices and holding a place."""

from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.logistics.pricing import offered_methods, price_trip
from apps.partners.models import Branch
from common.exceptions import BusinessRuleError
from common.models import PlatformSettings
from common.time import local_datetime, local_now, minutes_from_now

from .models import NOT_BOOKED, HandoverMethod, Order, Quote


def places_left(branch, date, *, ignore_customer=None):
    """Orders the branch can still take on a date, counting quotes that hold a place."""
    special = branch.special_days.filter(date=date).first()
    limit = special.max_orders if special else (branch.daily_capacity or 0)
    orders = Order.objects.filter(branch=branch, scheduled_date=date).exclude(status__in=NOT_BOOKED)
    held = Quote.objects.filter(
        branch=branch, scheduled_date=date, order=None, expires_at__gt=timezone.now()
    )
    if ignore_customer:
        held = held.exclude(customer=ignore_customer)
    return max(limit - orders.count() - held.count(), 0)


def opening_on(branch, date):
    return next((day for day in branch.hours.all() if day.weekday == date.weekday()), None)


def is_bookable_on(branch, date):
    """Open that day, not already closed, and not too far ahead."""
    now = local_now(branch.city.timezone)
    last = now.date() + timedelta(days=PlatformSettings.load().booking_days_ahead)
    day = opening_on(branch, date)
    if day is None or not now.date() <= date <= last:
        return False
    return date > now.date() or now.time() < day.closes_at


def available_dates(branch, customer=None):
    today = branch.today
    ahead = PlatformSettings.load().booking_days_ahead
    dates = (today + timedelta(days=offset) for offset in range(ahead + 1))
    return [
        date
        for date in dates
        if is_bookable_on(branch, date) and places_left(branch, date, ignore_customer=customer)
    ]


def turnaround(branch, is_express):
    return timedelta(hours=branch.express_hours if is_express else branch.turnaround_hours)


def expected_ready(branch, date, is_express):
    """A first estimate, from when the laundry closes on the day it gets the clothes."""
    closes_at = opening_on(branch, date).closes_at
    return local_datetime(date, closes_at, branch.city.timezone) + turnaround(branch, is_express)


def _price_lines(branch, lines):
    prices = {
        (price.service_id, price.garment_type_id): price
        for price in branch.prices.filter(
            service__is_active=True, garment_type__is_active=True
        ).select_related("service", "garment_type")
    }
    priced = []
    for line in lines:
        price = prices.get((line["service"], line["garment_type"]))
        if price is None:
            raise BusinessRuleError(
                "This laundry no longer offers one of these items.", "price_missing"
            )
        priced.append(
            {
                "service": str(price.service_id),
                "garment_type": str(price.garment_type_id),
                "service_name": price.service.name,
                "garment_name": price.garment_type.name,
                "unit_amount": price.amount,
                "quantity": line["quantity"],
            }
        )
    return priced


def _price_handover(branch, choice):
    method = choice["method"]
    if method not in offered_methods(branch):
        raise BusinessRuleError("This laundry does not offer that option.", "method_not_offered")
    if method == HandoverMethod.SELF_SERVICE:
        return {"method": method, "fee": 0}
    place = choice["place"]
    price = price_trip(branch, method, place["latitude"], place["longitude"])
    if price is None:
        raise BusinessRuleError(
            "This address is too far for a rider. Choose self-service or a nearer laundry.",
            "too_far",
        )
    return {
        "method": method,
        "fee": price.fee,
        "distance_km": str(price.distance_km),
        **{name: str(value) for name, value in place.items()},
    }


@transaction.atomic
def create_quote(customer, *, branch, lines, scheduled_date, is_express, inbound, return_trip):
    """Price a basket and hold a place. A customer holds one place at a time."""
    branch = Branch.objects.bookable().select_for_update(of=("self",)).filter(pk=branch).first()
    if branch is None:
        raise BusinessRuleError("This laundry is not taking orders.", "branch_closed")
    if is_express and not branch.express_hours:
        raise BusinessRuleError("This laundry has no express service.", "no_express")
    if not is_bookable_on(branch, scheduled_date):
        raise BusinessRuleError("The laundry is closed then. Choose another day.", "closed_day")
    customer.quotes.filter(order=None).delete()
    if not places_left(branch, scheduled_date):
        raise BusinessRuleError("The laundry is full then. Choose another day.", "day_full")

    lines = _price_lines(branch, lines)
    handovers = {
        "inbound": _price_handover(branch, inbound),
        "return": _price_handover(branch, return_trip),
    }
    riders = {h["method"] for h in handovers.values()} - {HandoverMethod.SELF_SERVICE}
    if len(riders) > 1:
        raise BusinessRuleError("Use the same rider service both ways.", "mixed_riders")

    pricing = branch.city.pricing
    items_total = sum(line["unit_amount"] * line["quantity"] for line in lines)
    if riders and items_total < pricing.minimum_order:
        raise BusinessRuleError(
            "This order is below the minimum for a rider. Add items or choose self-service.",
            "below_minimum",
        )
    express_charge = pricing.express_charge if is_express else 0
    delivery_total = sum(h["fee"] for h in handovers.values())
    return Quote.objects.create(
        customer=customer,
        branch=branch,
        scheduled_date=scheduled_date,
        is_express=is_express,
        currency=branch.currency,
        lines=lines,
        handovers=handovers,
        items_total=items_total,
        express_charge=express_charge,
        delivery_total=delivery_total,
        total=items_total + express_charge + delivery_total,
        expires_at=minutes_from_now(PlatformSettings.load().quote_hold_minutes),
    )
