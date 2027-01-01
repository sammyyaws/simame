import secrets

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.orders.history import (
    lock_order,
    recalculate,
    record_event,
    set_handover_status,
)
from apps.orders.models import HandoverMethod, OrderStatus, PhotoStage
from apps.payments.services import amount_due
from apps.support.notifications import notify, notify_customer
from common.codes import hash_secret, random_digits, secret_matches
from common.exceptions import BusinessRuleError
from common.links import map_link, trip_link
from common.models import PlatformSettings
from common.money import format_money, percentage_of
from common.time import hours_from_now

from .models import (
    OPEN_TRIP,
    CollectionCode,
    Direction,
    Handover,
    HandoverEvidence,
    HandoverStatus,
    RiderStatus,
    Trip,
    TripStatus,
)

TRIP_PURPOSE = "trip"
COLLECTION_PURPOSE = "collection"

# What a rider can do next, for both laundry riders and Simame riders.
NEXT_ACTION = {
    HandoverStatus.SCHEDULED: "start",
    HandoverStatus.RIDER_ASSIGNED: "start",
    HandoverStatus.ON_THE_WAY: "collect",
    HandoverStatus.IN_TRANSIT: "hand_over",
}
PHOTO_STAGES = {
    (Direction.INBOUND, "collect"): PhotoStage.COLLECTED_FROM_CUSTOMER,
    (Direction.INBOUND, "hand_over"): PhotoStage.HANDED_TO_LAUNDRY,
    (Direction.RETURN, "collect"): PhotoStage.COLLECTED_FROM_LAUNDRY,
    (Direction.RETURN, "hand_over"): PhotoStage.DELIVERED,
}


def photo_stage(handover, action):
    return PHOTO_STAGES.get((handover.direction, action))


def require_photo(order, stage):
    if not order.photos.filter(stage=stage).exists():
        raise BusinessRuleError("Add a photo first.", "photo_required")


def can_move(handover):
    """Clothes are collected from confirmed orders and brought back from ready ones."""
    needed = {
        Direction.INBOUND: OrderStatus.CONFIRMED,
        Direction.RETURN: OrderStatus.READY,
    }
    return handover.order.status == needed[handover.direction]


def ensure_can_move(handover):
    if not can_move(handover):
        raise BusinessRuleError("The order is not ready for this trip.", "order_not_ready")


# --- Moving the clothes


def finish_order(order, handover, **who):
    """The customer has their clothes back. The time to report a problem starts now."""
    now = timezone.now()
    set_handover_status(handover, HandoverStatus.DONE, done_at=now, **who)
    order.finished_at = now
    order.save(update_fields=["finished_at", "updated_at"])
    hours = PlatformSettings.load().claim_window_hours
    notify_customer("finished", order, hours_left=hours)


def advance(handover, action, *, item_count=None, seal_tag="", reason="", **who):
    """Apply one rider action. Call with the order locked."""
    order, now = handover.order, timezone.now()
    ensure_can_move(handover)
    if action == "fail":
        if handover.status not in (HandoverStatus.ON_THE_WAY, HandoverStatus.IN_TRANSIT):
            raise BusinessRuleError("This trip has not started.", "trip_not_started")
        if handover.direction == Direction.INBOUND and handover.status == HandoverStatus.IN_TRANSIT:
            raise BusinessRuleError(
                "The clothes are already collected. Take them to the laundry.", "already_collected"
            )
        set_handover_status(
            handover, HandoverStatus.FAILED, failure_reason=reason, note=reason, **who
        )
        notify_customer("trip_failed", order, reason=reason)
        return
    if NEXT_ACTION.get(handover.status) != action:
        raise BusinessRuleError("This step was already done. Reload the page.", "wrong_step")

    if stage := photo_stage(handover, action):
        require_photo(order, stage)
        HandoverEvidence.objects.create(
            handover=handover,
            action=action,
            item_count=item_count,
            seal_tag=seal_tag,
            recorded_by=who.get("label") or str(who.get("actor")),
        )
    is_inbound = handover.direction == Direction.INBOUND
    if action == "start":
        set_handover_status(handover, HandoverStatus.ON_THE_WAY, started_at=now, **who)
        if is_inbound:
            notify_customer("rider_to_customer", order)
    elif action == "collect":
        set_handover_status(
            handover, HandoverStatus.IN_TRANSIT, in_transit_at=now, item_count=item_count, **who
        )
        if not is_inbound:
            notify_customer("rider_returning", order)
    elif is_inbound:
        # The laundry's own count finishes this direction.
        record_event(order, handover.direction, handover.status, handover.status, **who)
    else:
        finish_order(order, handover, **who)


@transaction.atomic
def confirm_rider_count(order, *, actor):
    """The customer agrees, at the door, with the number of items the rider counted."""
    order = lock_order(order.pk)
    handover = order.handover(Direction.INBOUND)
    handover.order = order
    if handover.status != HandoverStatus.IN_TRANSIT or handover.count_confirmed_at:
        raise BusinessRuleError("There is no rider count to confirm.", "nothing_to_confirm")
    handover.count_confirmed_at = timezone.now()
    handover.save(update_fields=["count_confirmed_at", "updated_at"])
    record_event(order, handover.direction, handover.status, "count_confirmed", actor=actor)


@transaction.atomic
def partner_action(order, direction, action, *, actor, **details):
    """A laundry updates a trip made by its own rider."""
    order = lock_order(order.pk)
    handover = order.handover(direction)
    handover.order = order
    if handover.method != HandoverMethod.PARTNER_RIDER:
        raise BusinessRuleError("This trip is not made by your rider.", "not_your_trip")
    if action == "hand_over" and direction == Direction.INBOUND:
        raise BusinessRuleError("Count the clothes to finish this trip.", "count_instead")
    advance(handover, action, actor=actor, **details)


# --- Simame riders


@transaction.atomic
def assign_rider(handover, rider, *, actor):
    order = lock_order(handover.order_id)
    handover = order.handover(handover.direction)
    handover.order = order
    if handover.method != HandoverMethod.SIMAME_RIDER:
        raise BusinessRuleError("This trip does not use a Simame rider.", "wrong_method")
    if rider.status != RiderStatus.APPROVED or rider.city_id != order.branch.city_id:
        raise BusinessRuleError("Choose an approved rider in this city.", "rider_unavailable")
    ensure_can_move(handover)
    if handover.status not in (HandoverStatus.SCHEDULED, HandoverStatus.RIDER_ASSIGNED):
        raise BusinessRuleError("This trip has already started.", "trip_started")

    handover.trips.filter(status__in=OPEN_TRIP).update(status=TripStatus.CANCELLED)
    token = secrets.token_urlsafe(24)
    trip = Trip.objects.create(
        handover=handover,
        rider=rider,
        rider_pay=handover.fee - percentage_of(handover.fee, order.rider_commission_rate),
        token_hash=hash_secret(TRIP_PURPOSE, token),
        expires_at=hours_from_now(PlatformSettings.load().trip_link_hours),
    )
    set_handover_status(handover, HandoverStatus.RIDER_ASSIGNED, actor=actor, note=rider.name)
    notify(
        "trip_offer",
        rider.phone,
        order=order,
        amount=format_money(trip.rider_pay, order.currency),
        trip_link=trip_link(token),
    )
    return trip


def find_trip(token):
    """The secret link is the rider's permission. It stops working after the trip."""
    trip = (
        Trip.objects.select_related("rider", "handover__order__branch__city__region__country")
        .filter(token_hash=hash_secret(TRIP_PURPOSE, token), status__in=OPEN_TRIP)
        .first()
    )
    if trip is None:
        return None
    # A rider who already holds the clothes must be able to finish.
    is_moving = trip.status in (TripStatus.STARTED, TripStatus.COLLECTED)
    return trip if is_moving or trip.expires_at > timezone.now() else None


TRIP_STEPS = {
    # action: (allowed trip statuses, next trip status)
    "accept": ((TripStatus.OFFERED,), TripStatus.ACCEPTED),
    "decline": ((TripStatus.OFFERED, TripStatus.ACCEPTED), TripStatus.DECLINED),
    "start": ((TripStatus.ACCEPTED,), TripStatus.STARTED),
    "collect": ((TripStatus.STARTED,), TripStatus.COLLECTED),
    "hand_over": ((TripStatus.COLLECTED,), TripStatus.DONE),
    "fail": ((TripStatus.STARTED, TripStatus.COLLECTED), TripStatus.FAILED),
}


def trip_actions(trip):
    return [name for name, (allowed, _) in TRIP_STEPS.items() if trip.status in allowed]


@transaction.atomic
def trip_action(trip, action, **details):
    order = lock_order(trip.handover.order_id)
    trip = Trip.objects.select_for_update().get(pk=trip.pk)
    handover = order.handover(trip.handover.direction)
    handover.order = trip.handover.order = order
    trip.handover = handover
    allowed, next_status = TRIP_STEPS[action]
    if trip.status not in allowed:
        raise BusinessRuleError("This step was already done. Reload the page.", "wrong_step")
    who = {"label": f"Rider {trip.rider.name}"}
    if action == "accept":
        ensure_can_move(handover)
        record_event(order, handover.direction, handover.status, "accepted", **who)
    elif action == "decline":
        set_handover_status(handover, HandoverStatus.SCHEDULED, note="Declined", **who)
    else:
        advance(handover, action, **details, **who)
    trip.status = next_status
    if action == "start":
        trip.started_at = timezone.now()
    trip.save()
    return trip


def close_trips(handover):
    """Cancel offers that were not started; started trips end when the clothes arrive."""
    handover.trips.filter(status__in=(TripStatus.OFFERED, TripStatus.ACCEPTED)).update(
        status=TripStatus.CANCELLED
    )
    handover.trips.filter(status__in=(TripStatus.STARTED, TripStatus.COLLECTED)).update(
        status=TripStatus.DONE
    )


# --- After a failed trip


@transaction.atomic
def retry_handover(order, direction, *, actor, by_self=False, is_charged=True):
    """
    Try again with another trip, or switch to self-service. A second trip is charged, unless an
    administrator says it is not the customer's fault.
    """
    order = lock_order(order.pk)
    handover = order.handover(direction)
    handover.order = order
    if handover.status != HandoverStatus.FAILED or not can_move(handover):
        raise BusinessRuleError("This trip does not need another try.", "nothing_to_retry")
    if by_self:
        if not order.branch.offers_self_service:
            raise BusinessRuleError("This laundry has no self-service.", "method_not_offered")
        _drop_unpaid_retry(handover)
        handover.method, handover.fee = HandoverMethod.SELF_SERVICE, 0
        set_handover_status(handover, HandoverStatus.SCHEDULED, actor=actor)
        if direction == Direction.RETURN:
            send_collection_code(order)
        return order
    if handover.retry_pay_by and is_charged:
        return order
    if not is_charged or not handover.fee:
        _drop_unpaid_retry(handover)
        set_handover_status(handover, HandoverStatus.SCHEDULED, actor=actor)
        return order
    handover.charged += handover.fee
    handover.save()
    recalculate(order)
    if not amount_due(order):
        # A laundry's own trip before counting is paid together with the washing.
        set_handover_status(handover, HandoverStatus.SCHEDULED, actor=actor)
        return order
    handover.retry_pay_by = order.answer_by = hours_from_now(
        PlatformSettings.load().customer_answer_hours
    )
    handover.save()
    order.save(update_fields=["answer_by", "updated_at"])
    return order


def _drop_unpaid_retry(handover):
    if handover.retry_pay_by:
        handover.charged -= handover.fee
        handover.retry_pay_by = None
        handover.save()
        recalculate(handover.order)


def start_paid_retries(order):
    """Called when the order is fully paid."""
    for handover in order.handovers.filter(retry_pay_by__isnull=False):
        handover.order = order
        set_handover_status(handover, HandoverStatus.SCHEDULED, retry_pay_by=None)


# --- Collection codes


def send_collection_code(order):
    """Make a new code, which replaces any older one, and text it to the customer."""
    code = random_digits(settings.COLLECTION_CODE_LENGTH)
    order.collection_codes.filter(used_at=None).update(expires_at=timezone.now())
    CollectionCode.objects.create(
        order=order,
        code_hash=hash_secret(COLLECTION_PURPOSE, f"{order.pk}:{code}"),
        expires_at=hours_from_now(PlatformSettings.load().collection_code_hours),
    )
    branch = order.branch
    notify_customer(
        "ready_collection",
        order,
        collection_code=code,
        directions=map_link(branch.latitude, branch.longitude),
        hours=describe_hours(branch),
    )
    return code


def describe_hours(branch):
    """Groups days with the same times: 'Mon-Fri 08:00-18:00, Sat 09:00-15:00'."""
    groups = []
    for day in branch.hours.all():
        times = f"{day.opens_at:%H:%M}-{day.closes_at:%H:%M}"
        name = day.get_weekday_display()[:3]
        if groups and groups[-1]["times"] == times and groups[-1]["last"] == day.weekday - 1:
            groups[-1].update(last=day.weekday, end=name)
        else:
            groups.append({"times": times, "start": name, "end": name, "last": day.weekday})
    return ", ".join(
        f"{g['start'] if g['start'] == g['end'] else g['start'] + '-' + g['end']} {g['times']}"
        for g in groups
    )


def _waiting_collection(order):
    handover = order.handover(Direction.RETURN)
    handover.order = order
    is_waiting = (
        handover.is_self_service
        and handover.status == HandoverStatus.SCHEDULED
        and order.status == OrderStatus.READY
    )
    if not is_waiting:
        raise BusinessRuleError("This order is not waiting for collection.", "not_collectable")
    return handover


@transaction.atomic
def new_collection_code(order):
    order = lock_order(order.pk)
    _waiting_collection(order)
    return send_collection_code(order)


def collect_with_code(order, code, *, item_count, actor):
    """Attempts always count, even when the code is wrong."""
    with transaction.atomic():
        order = lock_order(order.pk)
        handover = _waiting_collection(order)
        stored = order.collection_codes.select_for_update().first()
        is_usable = (
            stored
            and not stored.used_at
            and stored.expires_at > timezone.now()
            and stored.attempts < settings.COLLECTION_CODE_MAX_ATTEMPTS
        )
        is_right = False
        if is_usable:
            stored.attempts += 1
            is_right = secret_matches(COLLECTION_PURPOSE, f"{order.pk}:{code}", stored.code_hash)
            if is_right:
                stored.used_at = timezone.now()
            stored.save()
        if is_right:
            finish_order(order, handover, actor=actor, item_count=item_count)
    if not is_right:
        raise BusinessRuleError(
            "That code is wrong or has expired. Ask the customer for a new code.", "code_rejected"
        )


@transaction.atomic
def release_without_code(order, *, actor, reason):
    """An administrator's override, for example when the customer lost their phone."""
    order = lock_order(order.pk)
    handover = _waiting_collection(order)
    finish_order(order, handover, actor=actor, note=f"Released without a code: {reason}")


# --- Regular checks


def expire_trip_offers():
    """Free trips whose rider never started, so they can be given to someone else."""
    late = Trip.objects.filter(
        status__in=(TripStatus.OFFERED, TripStatus.ACCEPTED), expires_at__lt=timezone.now()
    )
    for trip in late.select_related("handover"):
        with transaction.atomic():
            order = lock_order(trip.handover.order_id)
            handover = order.handover(trip.handover.direction)
            handover.order = order
            close_trips(handover)
            if handover.status == HandoverStatus.RIDER_ASSIGNED:
                set_handover_status(handover, HandoverStatus.SCHEDULED, note="The offer expired")


def expire_unpaid_retries():
    for handover in Handover.objects.filter(retry_pay_by__lt=timezone.now()):
        with transaction.atomic():
            order = lock_order(handover.order_id)
            current = order.handover(handover.direction)
            current.order = order
            _drop_unpaid_retry(current)
