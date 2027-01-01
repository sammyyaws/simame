"""Rules that depend on time passing."""

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.logistics.models import Direction, HandoverStatus
from apps.payments.services import confirm_payment
from apps.support.models import OPEN_CLAIM
from apps.support.notifications import notify_customer
from common.links import map_link
from common.models import PlatformSettings
from common.time import hours_ago, local_datetime, local_now

from .booking import opening_on
from .history import lock_order
from .models import AdjustmentStatus, HandoverMethod, Order, OrderStatus
from .services import cancel_order, complete_order, require_status, wash_paid_items_only


def _directions(order):
    return map_link(order.branch.latitude, order.branch.longitude)


def unanswered_orders():
    """No payment, or no new laundry chosen, in time: cancel and return any money."""
    late = Order.objects.filter(answer_by__lt=timezone.now())
    for order in late.filter(
        status__in=(OrderStatus.AWAITING_PAYMENT, OrderStatus.CHOOSING_LAUNDRY)
    ):
        for payment in order.payments.filter(status="pending"):
            confirm_payment(payment.reference)
        order.refresh_from_db()
        if order.answer_by:
            cancel_order(order, reason="No answer in time.")


def unanswered_adjustments():
    for order in Order.objects.filter(
        answer_by__lt=timezone.now(), status=OrderStatus.AWAITING_APPROVAL
    ):
        with transaction.atomic():
            locked = lock_order(order.pk)
            require_status(locked, OrderStatus.AWAITING_APPROVAL)
            wash_paid_items_only(locked, AdjustmentStatus.EXPIRED, note="No answer in time")


def missed_drop_offs():
    """Remind on the day; cancel and refund when the clothes never come."""
    waiting = Order.objects.filter(
        status=OrderStatus.CONFIRMED,
        handovers__direction=Direction.INBOUND,
        handovers__method=HandoverMethod.SELF_SERVICE,
        handovers__status=HandoverStatus.SCHEDULED,
    ).select_related("branch__city", "customer")
    grace = timedelta(hours=PlatformSettings.load().missed_drop_off_hours)
    for order in waiting:
        zone = order.city.timezone
        day = opening_on(order.branch, order.scheduled_date)
        now = local_now(zone)
        if day is None or now.date() < order.scheduled_date:
            continue
        if now > local_datetime(order.scheduled_date, day.closes_at, zone) + grace:
            cancel_order(order, reason="The clothes were not dropped off.")
        elif (
            not order.reminders_sent
            and now.date() == order.scheduled_date
            and now.time() >= day.opens_at
        ):
            _count_reminder(order, 1)
            notify_customer("drop_off_reminder", order, directions=_directions(order))


def _count_reminder(order, number):
    Order.objects.filter(pk=order.pk).update(reminders_sent=number)


def uncollected_orders():
    """Reminders on the days in UNCOLLECTED_REMINDER_DAYS after the clothes are ready."""
    days = sorted(settings.UNCOLLECTED_REMINDER_DAYS)
    for order in uncollected().select_related("branch", "customer"):
        waited = (timezone.now() - order.ready_at).days
        due = sum(day <= waited for day in days)
        sent = order.notifications.filter(kind="collect_reminder").count()
        if due > sent:
            notify_customer("collect_reminder", order, directions=_directions(order))


def uncollected(after_days=0):
    return Order.objects.filter(
        status=OrderStatus.READY,
        finished_at=None,
        ready_at__lte=timezone.now() - timedelta(days=after_days),
        handovers__direction=Direction.RETURN,
        handovers__method=HandoverMethod.SELF_SERVICE,
    )


def finished_orders():
    """Complete orders when the time to report a problem has passed."""
    done = Order.objects.filter(
        status=OrderStatus.READY,
        finished_at__lt=hours_ago(PlatformSettings.load().auto_complete_hours),
    ).exclude(claims__status__in=OPEN_CLAIM)
    for order in done:
        complete_order(order)
