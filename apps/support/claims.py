from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.logistics.models import Direction, HandoverStatus, TripStatus
from apps.orders.history import lock_order, record_event
from apps.orders.models import WITH_LAUNDRY, HandoverMethod, OrderPhoto, PhotoStage
from apps.payments.services import pay_compensation, refundable
from common.exceptions import BusinessRuleError
from common.models import PlatformSettings
from common.time import hours_from_now

from .models import OPEN_CLAIM, Claim, ClaimMessage, ClaimStatus, Responsible
from .notifications import notify_customer, notify_laundry


def _set_status(claim, status, *, actor=None, note="", **fields):
    old, claim.status = claim.status, status
    for name, value in fields.items():
        setattr(claim, name, value)
    claim.save()
    record_event(claim.order, "claim", old, status, actor=actor, note=note)


def last_simame_rider(order):
    """The Simame rider who last carried the clothes, if one did."""
    back = order.handover(Direction.RETURN)
    if back.method != HandoverMethod.SIMAME_RIDER or back.status != HandoverStatus.DONE:
        return None
    trip = back.trips.filter(status=TripStatus.DONE).select_related("rider").first()
    return trip.rider if trip else None


def can_report(order):
    """From when the laundry has the clothes until the window after they come back closes."""
    if order.claims.filter(status__in=OPEN_CLAIM).exists():
        return False
    if order.finished_at is None:
        return order.status in WITH_LAUNDRY
    window = timedelta(hours=PlatformSettings.load().claim_window_hours)
    return timezone.now() <= order.finished_at + window


@transaction.atomic
def open_claim(order, *, actor, kind, description):
    order = lock_order(order.pk)
    if not can_report(order):
        raise BusinessRuleError("A problem cannot be reported on this order now.", "claim_closed")
    hours = PlatformSettings.load().claim_response_hours
    rider = last_simame_rider(order)
    claim = Claim(order=order, kind=kind, description=description, status="", rider=rider)
    # A rider has no account, so Simame talks to them; a laundry answers in the app.
    status = ClaimStatus.OPEN if rider else ClaimStatus.WAITING_LAUNDRY
    _set_status(claim, status, actor=actor, answer_by=hours_from_now(hours))
    if not rider:
        notify_laundry("claim_laundry", order, hours_left=hours)
    return claim


def _lock_claim(claim):
    order = lock_order(claim.order_id)
    claim = Claim.objects.select_for_update(of=("self",)).get(pk=claim.pk)
    claim.order = order
    if claim.status not in OPEN_CLAIM:
        raise BusinessRuleError("This report is already decided.", "claim_decided")
    return claim


@transaction.atomic
def add_message(claim, *, actor, role, body):
    """An answer from the side Simame is waiting for puts the report back under review."""
    claim = _lock_claim(claim)
    ClaimMessage.objects.create(claim=claim, author=actor, author_role=role, body=body)
    answers = {
        "customer": ClaimStatus.WAITING_CUSTOMER,
        "laundry": ClaimStatus.WAITING_LAUNDRY,
    }
    if claim.status == answers.get(role):
        _set_status(claim, ClaimStatus.UNDER_REVIEW, actor=actor, answer_by=None)
    return claim


@transaction.atomic
def ask(claim, *, actor, side, body):
    """Simame asks the customer or the laundry a question."""
    claim = _lock_claim(claim)
    ClaimMessage.objects.create(claim=claim, author=actor, author_role="simame", body=body)
    hours = PlatformSettings.load().claim_response_hours
    status = ClaimStatus.WAITING_CUSTOMER if side == "customer" else ClaimStatus.WAITING_LAUNDRY
    _set_status(claim, status, actor=actor, answer_by=hours_from_now(hours))
    if side == "customer":
        notify_customer("claim_update", claim.order)
    else:
        notify_laundry("claim_laundry", claim.order, hours_left=hours)
    return claim


@transaction.atomic
def withdraw(claim, *, actor):
    claim = _lock_claim(claim)
    _set_status(claim, ClaimStatus.CLOSED, actor=actor, decided_at=timezone.now(), answer_by=None)
    return claim


def compensation_limit(order):
    """The city's published cap, and never more than the customer can still be refunded."""
    return min(order.city.pricing.compensation_cap, refundable(order))


@transaction.atomic
def decide_claim(claim, *, actor, is_upheld, reason, responsible="", compensation=0):
    claim = _lock_claim(claim)
    order = claim.order
    decided = {"decision_reason": reason, "decided_at": timezone.now(), "answer_by": None}
    if not is_upheld:
        _set_status(claim, ClaimStatus.REJECTED, actor=actor, note=reason, **decided)
        notify_customer("claim_update", order)
        return claim
    if compensation > compensation_limit(order):
        raise BusinessRuleError("The compensation is above the limit.", "above_limit")
    payee = None
    if responsible == Responsible.LAUNDRY:
        payee = order.partner
    elif responsible == Responsible.RIDER:
        payee = claim.rider
        if payee is None or not payee.allows_recovery:
            raise BusinessRuleError(
                "This rider's agreement does not allow recovery, so Simame pays.",
                "recovery_not_allowed",
            )
    _set_status(
        claim,
        ClaimStatus.UPHELD,
        actor=actor,
        note=reason,
        responsible=responsible,
        compensation=compensation,
        **decided,
    )
    if compensation:
        pay_compensation(claim, payee)
    notify_customer("claim_update", order)
    return claim


def claim_photos(claim):
    return OrderPhoto.objects.filter(order=claim.order, stage=PhotoStage.CLAIM)


def unanswered_claims():
    """No answer in time: an administrator decides with what is there."""
    late = Claim.objects.filter(
        answer_by__lt=timezone.now(),
        status__in=(
            ClaimStatus.OPEN,
            ClaimStatus.WAITING_CUSTOMER,
            ClaimStatus.WAITING_LAUNDRY,
        ),
    )
    for claim in late:
        with transaction.atomic():
            _set_status(_lock_claim(claim), ClaimStatus.UNDER_REVIEW, answer_by=None)
