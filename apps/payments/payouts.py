from django.db import transaction
from django.utils import timezone

from apps.logistics.models import Rider
from apps.partners.models import Partner
from apps.support.models import OPEN_CLAIM
from common.audit import record_audit
from common.exceptions import BusinessRuleError
from common.models import PlatformSettings

from .ledger import earnings, owed, post
from .models import Account, Payout, PayoutStatus


def payable(payee):
    """What can be paid out now, by currency. Orders with an open claim are held back."""
    held = owed(earnings(payee).filter(transaction__order__claims__status__in=OPEN_CLAIM))
    return {
        currency: total - max(held.get(currency, 0), 0)
        for currency, total in owed(earnings(payee)).items()
    }


def _account(payee):
    return {"partner": Account.LAUNDRY_EARNINGS, "rider": Account.RIDER_EARNINGS}[
        payee._meta.model_name
    ]


@transaction.atomic
def _prepare(model, pk, minimum):
    payee = model.objects.select_for_update().get(pk=pk)
    created = []
    for currency, amount in payable(payee).items():
        if amount <= 0 or amount < minimum:
            continue
        payout = Payout.objects.create(
            amount=amount, currency=currency, **{model._meta.model_name: payee}
        )
        post(
            f"payout:{payout.pk}:prepared",
            [(_account(payee), amount, payee), (Account.PAYOUTS_DUE, -amount, None)],
            currency=currency,
        )
        created.append(payout)
    return created


def prepare_payouts():
    """Set aside what every laundry and rider has earned. Running it twice pays nobody twice."""
    minimum = PlatformSettings.load().minimum_payout
    return [
        payout
        for model in (Partner, Rider)
        for pk in model.objects.values_list("pk", flat=True)
        for payout in _prepare(model, pk, minimum)
    ]


def prepare_weekly_payouts():
    """Runs with the regular checks, but only acts once, on payout day."""
    today = timezone.now().date()
    due = PlatformSettings.objects.filter(pk=PlatformSettings.load().pk).exclude(
        last_payout_on=today
    )
    if due.filter(payout_weekday=today.weekday()).update(last_payout_on=today):
        prepare_payouts()


@transaction.atomic
def _close(payout, status, *, actor, credit, transfer_reference=""):
    payout = Payout.objects.select_for_update().get(pk=payout.pk)
    if payout.status != PayoutStatus.PENDING:
        raise BusinessRuleError("This payout is already closed.", "payout_closed")
    post(
        f"payout:{payout.pk}:{status}",
        [(Account.PAYOUTS_DUE, payout.amount, None), credit],
        currency=payout.currency,
    )
    payout.status = status
    payout.transfer_reference = transfer_reference
    payout.paid_at = timezone.now() if status == PayoutStatus.PAID else None
    payout.save()
    record_audit(
        actor=actor,
        action=f"payout.{status}",
        target=payout,
        before={"status": PayoutStatus.PENDING},
        after={"status": status, "transfer_reference": transfer_reference},
    )
    return payout


def mark_paid(payout, *, actor, transfer_reference):
    return _close(
        payout,
        PayoutStatus.PAID,
        actor=actor,
        credit=(Account.CASH, -payout.amount, None),
        transfer_reference=transfer_reference,
    )


def cancel_payout(payout, *, actor):
    return _close(
        payout,
        PayoutStatus.CANCELLED,
        actor=actor,
        credit=(_account(payout.payee), -payout.amount, payout.payee),
    )
