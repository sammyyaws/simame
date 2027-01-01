"""What can happen to an order. Each function checks the rules, then changes one order."""

from datetime import timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.logistics.models import Direction, Handover, HandoverStatus
from apps.logistics.services import (
    close_trips,
    require_photo,
    send_collection_code,
    start_paid_retries,
)
from apps.payments.commission import laundry_rate
from apps.payments.services import amount_due, paid_net, release_earnings, settle_balance
from apps.support.models import OPEN_CLAIM
from apps.support.notifications import notify_customer, notify_laundry
from common.codes import random_readable
from common.exceptions import BusinessRuleError
from common.models import PlatformSettings
from common.money import format_money
from common.time import hours_from_now, minutes_from_now

from .booking import expected_ready, turnaround
from .history import lock_order, recalculate, set_handover_status, set_status
from .models import (
    Adjustment,
    AdjustmentStatus,
    Order,
    OrderItem,
    OrderStatus,
    PhotoStage,
    Quote,
)

COPIED = [
    "branch",
    "scheduled_date",
    "is_express",
    "currency",
    "items_total",
    "express_charge",
    "delivery_total",
    "total",
]


def require_status(order, *allowed):
    if order.status not in allowed:
        raise BusinessRuleError(
            "This order has moved on. Reload the page to see where it is.", "wrong_status"
        )


# --- Placing and paying


def _new_code():
    while True:
        code = random_readable(settings.ORDER_CODE_LENGTH)
        if not Order.objects.filter(code=code).exists():
            return code


def _lock_quote(quote, customer):
    return (
        Quote.objects.select_for_update(of=("self",))
        .select_related("branch__partner", "branch__city__region__country", "branch__city__pricing")
        .get(pk=quote, customer=customer)
    )


def _require_fresh(quote):
    if quote.expires_at <= timezone.now():
        raise BusinessRuleError("This price has expired. Check it again.", "quote_expired")


def _agreed_terms(quote):
    """Prices, rates and dates copied into the order, so later changes never reach it."""
    branch = quote.branch
    ready = expected_ready(branch, quote.scheduled_date, quote.is_express)
    return {
        **{name: getattr(quote, name) for name in COPIED},
        "quote": quote,
        "original_total": quote.total,
        "laundry_commission_rate": laundry_rate(branch),
        "rider_commission_rate": branch.city.pricing.rider_commission_rate,
        "expected_ready_at": ready,
        "promised_ready_at": ready,
    }


def _add_contents(order, quote):
    OrderItem.objects.bulk_create(
        OrderItem(
            order=order,
            service_id=line["service"],
            garment_type_id=line["garment_type"],
            billed_quantity=line["quantity"],
            **{k: line[k] for k in ("service_name", "garment_name", "unit_amount", "quantity")},
        )
        for line in quote.lines
    )
    Handover.objects.bulk_create(
        Handover(order=order, direction=direction, charged=details["fee"], **details)
        for direction, details in quote.handovers.items()
    )


@transaction.atomic
def create_order(quote, customer):
    """Sending the same quote again returns the same order."""
    quote = _lock_quote(quote, customer)
    if existing := Order.objects.filter(quote=quote).first():
        return existing
    _require_fresh(quote)
    order = Order.objects.create(
        customer=customer,
        code=_new_code(),
        answer_by=minutes_from_now(PlatformSettings.load().quote_hold_minutes),
        **_agreed_terms(quote),
    )
    _add_contents(order, quote)
    set_status(order, OrderStatus.AWAITING_PAYMENT, actor=customer)
    return order


def _confirm(order):
    limits = PlatformSettings.load()
    set_status(order, OrderStatus.CONFIRMED, confirmed_at=timezone.now(), answer_by=None)
    notify_laundry(
        "new_order",
        order,
        date=f"{order.scheduled_date:%d %b}",
        minutes=limits.laundry_reject_minutes,
    )


def on_payment_received(sender, order, **kwargs):
    """Runs inside the payment's transaction, with the order locked."""
    if not amount_due(order):
        if order.status == OrderStatus.AWAITING_PAYMENT:
            _confirm(order)
        elif order.status == OrderStatus.AWAITING_APPROVAL:
            set_status(order, OrderStatus.AT_LAUNDRY, answer_by=None, note="Extra items paid")
        start_paid_retries(order)
    settle_balance(order, "Paid more than the order total")


@transaction.atomic
def move_order(order, quote, *, actor):
    """The customer chose another laundry after the first one could not take the order."""
    order = lock_order(order.pk)
    quote = _lock_quote(quote, order.customer)
    if order.quote_id == quote.pk:
        return order
    require_status(order, OrderStatus.CHOOSING_LAUNDRY)
    _require_fresh(quote)
    if Order.objects.filter(quote=quote).exists():
        raise BusinessRuleError("This price was already used.", "quote_used")
    previous = f"{order.branch.name}, {format_money(order.total, order.currency)}"
    order.items.all().delete()
    order.handovers.all().delete()
    for name, value in _agreed_terms(quote).items():
        setattr(order, name, value)
    order.save()
    _add_contents(order, quote)
    set_status(
        order,
        OrderStatus.AWAITING_PAYMENT,
        actor=actor,
        note=f"Moved from {previous}",
        status_reason="",
        answer_by=minutes_from_now(PlatformSettings.load().quote_hold_minutes),
    )
    if not amount_due(order):
        settle_balance(order, "The new laundry costs less")
        _confirm(order)
    return order


# --- Stopping an order


def _before_handover(order):
    """The laundry or a rider does not have the clothes yet."""
    return order.handover(Direction.INBOUND).status not in (
        HandoverStatus.IN_TRANSIT,
        HandoverStatus.DONE,
    )


@transaction.atomic
def refuse_order(order, *, actor, reason, by_admin=False):
    """The laundry cannot take the order. Only the customer decides what happens next."""
    order = lock_order(order.pk)
    require_status(order, OrderStatus.CONFIRMED)
    limits = PlatformSettings.load()
    deadline = order.confirmed_at + timedelta(minutes=limits.laundry_reject_minutes)
    if not by_admin and timezone.now() > deadline:
        raise BusinessRuleError(
            "The time to refuse this order has passed. Contact Simame support.", "too_late"
        )
    inbound = order.handover(Direction.INBOUND)
    if inbound.started_at and not inbound.is_self_service:
        raise BusinessRuleError("A rider has already started this order.", "trip_started")
    close_trips(inbound)
    set_status(
        order,
        OrderStatus.CHOOSING_LAUNDRY,
        actor=actor,
        note=reason,
        status_reason=reason,
        answer_by=hours_from_now(limits.customer_answer_hours),
    )
    notify_customer("laundry_refused", order, reason=reason)


@transaction.atomic
def cancel_order(order, *, actor=None, reason="", tell_laundry=True):
    """Cancel before the clothes leave the customer. Only a trip already started is charged."""
    order = lock_order(order.pk)
    require_status(
        order, OrderStatus.AWAITING_PAYMENT, OrderStatus.CONFIRMED, OrderStatus.CHOOSING_LAUNDRY
    )
    if not _before_handover(order):
        raise BusinessRuleError(
            "The clothes are already on their way, so the order cannot be cancelled.",
            "already_collected",
        )
    was_confirmed = order.status == OrderStatus.CONFIRMED
    for handover in order.handovers.all():
        if handover.retry_pay_by:
            handover.charged -= handover.fee
        # The next trip has not started, so it is free. Earlier trips stay charged.
        if handover.status in (HandoverStatus.SCHEDULED, HandoverStatus.RIDER_ASSIGNED):
            handover.charged = max(handover.charged - handover.fee, 0)
        handover.retry_pay_by = None
        handover.save()
        close_trips(handover)
    order.items.update(billed_quantity=0)
    order.express_charge = 0
    order.save()
    if not paid_net(order):
        order.handovers.update(charged=0)
    recalculate(order)
    set_status(
        order,
        OrderStatus.CANCELLED,
        actor=actor,
        note=reason,
        status_reason=reason,
        answer_by=None,
    )
    settle_balance(order, "Order cancelled")
    release_earnings(order)
    notify_customer("cancelled", order, reason=reason)
    if was_confirmed and tell_laundry:
        notify_laundry("order_cancelled_laundry", order)
    return order


# --- At the laundry


def _count_items(order, counts, extras):
    """Store what was counted. Returns True when there is more than the customer paid for."""
    has_more = False
    for item in order.items.all():
        item.counted_quantity = counts.get(item.pk, 0)
        item.billed_quantity = min(item.counted_quantity, item.quantity)
        has_more |= item.counted_quantity > item.quantity
        item.save()
    prices = {(p.service_id, p.garment_type_id): p for p in order.branch.prices.select_related()}
    for extra in extras:
        key = (extra["service"], extra["garment_type"])
        if order.items.filter(service=key[0], garment_type=key[1]).exists():
            raise BusinessRuleError("Count this on its own line.", "duplicate_item")
        if key not in prices:
            raise BusinessRuleError("Set a price for this item first.", "price_missing")
        price = prices[key]
        OrderItem.objects.create(
            order=order,
            service=price.service,
            garment_type=price.garment_type,
            service_name=price.service.name,
            garment_name=price.garment_type.name,
            unit_amount=price.amount,
            quantity=0,
            counted_quantity=extra["quantity"],
            billed_quantity=0,
        )
        has_more = True
    return has_more


@transaction.atomic
def receive_order(order, *, counts, extras, note, actor):
    order = lock_order(order.pk)
    require_status(order, OrderStatus.CONFIRMED)
    inbound = order.handover(Direction.INBOUND)
    inbound.order = order
    expected = HandoverStatus.SCHEDULED if inbound.is_self_service else HandoverStatus.IN_TRANSIT
    if inbound.status != expected:
        raise BusinessRuleError("The rider has not collected these clothes yet.", "not_collected")
    if not sum(counts.values()) + sum(extra["quantity"] for extra in extras):
        raise BusinessRuleError("Count at least one item.", "nothing_counted")
    require_photo(order, PhotoStage.RECEIVED)

    now = timezone.now()
    old_total = order.total
    has_more = _count_items(order, counts, extras)
    set_handover_status(inbound, HandoverStatus.DONE, actor=actor, done_at=now)
    close_trips(inbound)
    order.expected_ready_at = now + turnaround(order.branch, order.is_express)
    set_status(order, OrderStatus.AT_LAUNDRY, actor=actor, note=note, received_at=now)
    counted = sum(item.counted_quantity for item in order.items.all())
    notify_customer("received", order, count=counted)

    if not has_more:
        recalculate(order)
        settle_balance(order, "Fewer items were counted")
        return order

    items = order.items.all()
    new_items = sum(item.counted_quantity * item.unit_amount for item in items)
    new_total = new_items + order.express_charge + order.delivery_total
    Adjustment.objects.create(order=order, old_total=old_total, new_total=new_total, note=note)
    answer_by = hours_from_now(PlatformSettings.load().customer_answer_hours)
    set_status(order, OrderStatus.AWAITING_APPROVAL, actor=actor, answer_by=answer_by)
    notify_customer(
        "price_change",
        order,
        amount=format_money(new_total, order.currency),
        answer_by=f"{timezone.localtime(answer_by, ZoneInfo(order.city.timezone)):%d %b %H:%M}",
    )
    return order


def _close_adjustment(order, status):
    order.adjustments.filter(
        status__in=(AdjustmentStatus.PENDING, AdjustmentStatus.APPROVED)
    ).update(status=status, answered_at=timezone.now())


def wash_paid_items_only(order, status, *, actor=None, note=""):
    _close_adjustment(order, status)
    for item in order.items.all():
        item.billed_quantity = min(item.counted_quantity, item.quantity)
        item.save()
    recalculate(order)
    set_status(order, OrderStatus.AT_LAUNDRY, actor=actor, answer_by=None, note=note)
    settle_balance(order, "Only the paid items are washed")


@transaction.atomic
def answer_adjustment(order, *, is_accepted, actor):
    order = lock_order(order.pk)
    require_status(order, OrderStatus.AWAITING_APPROVAL)
    if not is_accepted:
        wash_paid_items_only(
            order, AdjustmentStatus.REJECTED, actor=actor, note="Extra items refused"
        )
        return order
    _close_adjustment(order, AdjustmentStatus.APPROVED)
    for item in order.items.all():
        item.billed_quantity = item.counted_quantity
        item.save()
    recalculate(order)
    if not amount_due(order):
        set_status(order, OrderStatus.AT_LAUNDRY, actor=actor, answer_by=None)
        settle_balance(order, "Fewer items were counted")
    return order


@transaction.atomic
def start_processing(order, *, actor):
    order = lock_order(order.pk)
    require_status(order, OrderStatus.AT_LAUNDRY)
    set_status(order, OrderStatus.PROCESSING, actor=actor, processing_at=timezone.now())


@transaction.atomic
def change_ready_date(order, *, actor, expected_ready_at, reason):
    order = lock_order(order.pk)
    require_status(order, OrderStatus.AT_LAUNDRY, OrderStatus.PROCESSING)
    if expected_ready_at <= timezone.now():
        raise BusinessRuleError("Choose a time in the future.", "past_date")
    set_status(order, order.status, actor=actor, note=reason, expected_ready_at=expected_ready_at)
    local = timezone.localtime(expected_ready_at, ZoneInfo(order.city.timezone))
    notify_customer("new_ready_date", order, ready_at=f"{local:%d %b %H:%M}")


@transaction.atomic
def mark_ready(order, *, actor):
    order = lock_order(order.pk)
    require_status(order, OrderStatus.PROCESSING)
    set_status(order, OrderStatus.READY, actor=actor, ready_at=timezone.now())
    if order.handover(Direction.RETURN).is_self_service:
        send_collection_code(order)
    else:
        notify_customer("ready_delivery", order)


# --- Finishing


@transaction.atomic
def complete_order(order, *, actor=None):
    """The customer is happy, or the time to report a problem has passed."""
    order = lock_order(order.pk)
    require_status(order, OrderStatus.READY)
    if order.finished_at is None:
        raise BusinessRuleError("The clothes are not back with you yet.", "not_finished")
    if order.claims.filter(status__in=OPEN_CLAIM).exists():
        raise BusinessRuleError("A problem report is still open.", "claim_open")
    set_status(order, OrderStatus.COMPLETED, actor=actor, completed_at=timezone.now())
    release_earnings(order)
    return order
