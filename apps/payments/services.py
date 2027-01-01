import logging
import secrets
from datetime import timedelta
from hashlib import sha256

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Q, Sum
from django.utils import timezone

from apps.logistics.models import Trip
from apps.orders.history import lock_order, record_event
from apps.orders.models import HandoverMethod, Order, OrderStatus
from common.exceptions import BusinessRuleError, ServiceUnavailableError
from common.links import payment_return_link
from common.money import percentage_of
from integrations.payments import PaymentProviderError, Split, get_payment_provider

from .ledger import earnings, post
from .models import (
    RECEIVED,
    Account,
    Payment,
    PaymentStatus,
    Refund,
    RefundKind,
    RefundStatus,
    WebhookEvent,
)
from .signals import payment_received

logger = logging.getLogger(__name__)
CHECKOUT_REUSE = timedelta(minutes=30)


def new_reference(prefix):
    return f"{prefix}-{secrets.token_hex(12)}"


# --- What has been paid


def refunded(payment):
    return payment.refunds.aggregate(total=Sum("amount"))["total"] or 0


def paid_net(order):
    """Money received for the order's own price. Compensation is counted separately."""
    paid = order.payments.filter(status__in=RECEIVED).aggregate(t=Sum("amount"))["t"] or 0
    returned = Refund.objects.filter(payment__order=order, kind=RefundKind.BALANCE)
    return paid - (returned.aggregate(t=Sum("amount"))["t"] or 0)


def refundable(order):
    payments = order.payments.filter(status__in=RECEIVED)
    return sum(payment.amount - refunded(payment) for payment in payments)


def owed_so_far(order):
    """
    Washing is only paid after counting. Before that, only trips by Simame riders are due;
    a laundry's own trips are paid together with the washing.
    """
    if order.received_at:
        return order.total
    return sum(h.charged for h in order.handovers.all() if h.method == HandoverMethod.SIMAME_RIDER)


def amount_due(order):
    return max(owed_so_far(order) - paid_net(order), 0)


# --- The laundry's part of a payment


def sent_to_laundry(order):
    payments = order.payments.filter(status__in=RECEIVED)
    return payments.aggregate(t=Sum("laundry_amount"))["t"] or 0


def laundry_debt(partner, *, currency, but_not=None):
    """
    What a laundry owes Simame, for example after an accepted claim. Money it was paid for
    orders still being washed is not a debt, as long as the order finishes.
    """
    entries = earnings(partner).filter(currency=currency)
    # Count these even when nothing was sent, because a debt may already have been taken off.
    running = Order.objects.filter(
        Q(agreed_at__isnull=False)
        | Q(payments__laundry_amount__gt=0, payments__status__in=RECEIVED),
        branch__partner=partner,
        currency=currency,
    ).exclude(status__in=(OrderStatus.COMPLETED, OrderStatus.CANCELLED))
    if but_not:
        entries = entries.exclude(transaction__order=but_not)
        running = running.exclude(pk=but_not.pk)
    balance = entries.aggregate(t=Sum("amount"))["t"] or 0
    return max(balance - sum(earning_shares(order)[0] for order in running.distinct()), 0)


def laundry_part(order, amount, provider):
    """How much of this payment goes straight to the laundry, less anything it owes."""
    partner = order.partner
    if not order.received_at or not partner.split_account:
        return 0
    if partner.split_provider != provider.name:
        return 0
    share = earning_shares(order)[0] - sent_to_laundry(order)
    share -= laundry_debt(partner, currency=order.currency, but_not=order)
    fee = percentage_of(amount, str(settings.PAYMENT_FEE_PERCENT))
    return max(min(share, amount - fee), 0)


# --- Taking money


def start_payment(order):
    """Return a payment with a checkout page, reusing a recent one if the amount is the same."""
    with transaction.atomic():
        order = lock_order(order.pk)
        due = amount_due(order)
        is_late = order.answer_by is None or order.answer_by < timezone.now()
        if not due or is_late or order.status in (OrderStatus.RECOUNT, OrderStatus.DISPUTED):
            raise BusinessRuleError("There is nothing to pay on this order.", "nothing_due")
        provider = get_payment_provider()
        laundry_amount = laundry_part(order, due, provider)
        recent = order.payments.filter(
            status=PaymentStatus.PENDING,
            amount=due,
            laundry_amount=laundry_amount,
            provider=provider.name,
            created_at__gt=timezone.now() - CHECKOUT_REUSE,
        ).exclude(checkout_url="")
        if payment := recent.last():
            return payment
        payment = Payment.objects.create(
            order=order,
            reference=new_reference("pay"),
            provider=provider.name,
            amount=due,
            laundry_amount=laundry_amount,
            currency=order.currency,
        )
    split = None
    if laundry_amount:
        split = Split(order.partner.split_account, due - laundry_amount)
    customer = order.customer
    email = customer.email or f"{customer.phone.lstrip('+')}@{settings.PAYMENT_EMAIL_DOMAIN}"
    try:
        payment.checkout_url = provider.start(
            reference=payment.reference,
            amount=payment.amount,
            currency=payment.currency,
            email=email,
            return_url=payment_return_link(),
            split=split,
        )
    except PaymentProviderError as exc:
        logger.exception("Payment %s could not start", payment.reference)
        raise ServiceUnavailableError("The payment page could not be opened. Try again.") from exc
    payment.save(update_fields=["checkout_url", "updated_at"])
    return payment


def confirm_payment(reference):
    """
    Ask the payment company what happened and record it. Safe to call any number of times:
    only the first call that sees the money changes anything.
    """
    payment = Payment.objects.filter(reference=reference).first()
    if payment is None or payment.status in RECEIVED:
        return payment
    try:
        charge = get_payment_provider().check(reference)
    except PaymentProviderError:
        logger.warning("Payment %s could not be checked", reference)
        return payment

    with transaction.atomic():
        order = lock_order(payment.order_id)
        payment = Payment.objects.select_for_update().get(pk=payment.pk)
        if payment.status in RECEIVED or charge.state == "pending":
            return payment
        old = payment.status
        matches = (charge.amount, charge.currency) == (payment.amount, payment.currency)
        if charge.state != "paid" or not matches:
            if charge.state == "paid":
                logger.error("Payment %s does not match its order", reference)
            payment.status = PaymentStatus.FAILED
            payment.save(update_fields=["status", "updated_at"])
            if old != payment.status:
                record_event(order, "payment", old, payment.status)
            return payment

        payment.status = PaymentStatus.PAID
        payment.fee = charge.fee
        payment.paid_at = timezone.now()
        payment.save()
        record_event(order, "payment", old, payment.status)
        post(
            f"payment:{payment.pk}",
            [
                (Account.CASH, payment.amount - payment.fee - payment.laundry_amount, None),
                (Account.PAYMENT_FEES, payment.fee, None),
                # Paid ahead: the laundry earns it when the order completes.
                (Account.LAUNDRY_EARNINGS, payment.laundry_amount, order.partner),
                (Account.CUSTOMER_FUNDS, -payment.amount, None),
            ],
            currency=payment.currency,
            order=order,
        )
        payment_received.send(sender=Payment, order=order)
    return payment


def handle_webhook(headers, body):
    """Return False when the signature is wrong. Repeated notifications do nothing."""
    provider = get_payment_provider()
    notice = provider.read_webhook(headers, body)
    if notice is None:
        return False
    try:
        with transaction.atomic():
            event = WebhookEvent.objects.create(
                provider=provider.name,
                fingerprint=sha256(body).hexdigest(),
                payload={
                    "payment": notice.payment_reference,
                    "refund": notice.refund_reference,
                    "state": notice.refund_state,
                },
            )
    except IntegrityError:
        event = WebhookEvent.objects.get(fingerprint=sha256(body).hexdigest())
        if event.processed_at:
            return True
    if notice.payment_reference:
        confirm_payment(notice.payment_reference)
    if notice.refund_reference:
        finish_refund(notice.refund_reference, notice.refund_state)
    event.processed_at = timezone.now()
    event.save(update_fields=["processed_at", "updated_at"])
    return True


# --- Giving money back


def refund_order(order, amount, reason, kind=RefundKind.BALANCE):
    """Refund against the original payments, newest first. Call with the order locked."""
    for payment in order.payments.filter(status__in=RECEIVED).order_by("-paid_at"):
        part = min(amount, payment.amount - refunded(payment))
        if part <= 0:
            continue
        refund = Refund.objects.create(
            payment=payment, kind=kind, amount=part, reason=reason, reference=new_reference("ref")
        )
        post(
            f"refund:{refund.pk}",
            [(Account.CUSTOMER_FUNDS, part, None), (Account.CASH, -part, None)],
            currency=payment.currency,
            order=order,
        )
        old = payment.status
        is_full = refunded(payment) == payment.amount
        payment.status = PaymentStatus.REFUNDED if is_full else PaymentStatus.PARTLY_REFUNDED
        payment.save(update_fields=["status", "updated_at"])
        record_event(order, "payment", old, payment.status, note=reason)
        transaction.on_commit(lambda pk=refund.pk: send_refund(pk))
        amount -= part
    if amount > 0:
        raise BusinessRuleError("That is more than the customer paid.", "refund_too_large")


def settle_balance(order, reason):
    """Return anything paid above what the customer owes."""
    surplus = paid_net(order) - owed_so_far(order)
    if surplus > 0:
        refund_order(order, surplus, reason)


def send_refund(pk):
    refund = Refund.objects.select_related("payment").get(pk=pk)
    if refund.status not in (RefundStatus.PENDING, RefundStatus.FAILED):
        return refund
    if refund.status == RefundStatus.FAILED:
        refund.reference = new_reference("ref")  # A refused refund needs a new reference.
    try:
        is_done = get_payment_provider().refund(
            payment_reference=refund.payment.reference,
            reference=refund.reference,
            amount=refund.amount,
        )
        refund.status = RefundStatus.DONE if is_done else RefundStatus.PROCESSING
        refund.failure = ""
    except PaymentProviderError as exc:
        # Stays pending with the same reference, so trying again cannot refund twice.
        logger.warning("Refund %s was not sent: %s", refund.reference, exc)
        refund.failure = str(exc)[:200]
    refund.save()
    return refund


def finish_refund(reference, state):
    status = RefundStatus.DONE if state == "done" else RefundStatus.FAILED
    Refund.objects.filter(reference=reference).exclude(status=RefundStatus.DONE).update(
        status=status, updated_at=timezone.now()
    )


# --- Sharing the money out


def earning_shares(order):
    """
    Who gets what from an order's current total: the laundry, each rider, and the rest to Simame.
    Laundries keep the whole fee for trips their own riders make.
    """
    washing = order.items_total + order.express_charge
    own_trips = sum(
        h.charged for h in order.handovers.all() if h.method == HandoverMethod.PARTNER_RIDER
    )
    laundry = washing - percentage_of(washing, order.laundry_commission_rate) + own_trips
    trips = Trip.objects.filter(handover__order=order, started_at__isnull=False)
    riders = [(trip.rider, trip.rider_pay) for trip in trips.select_related("rider")]
    return laundry, riders


def release_earnings(order):
    """Move the customer's money to the people who earned it. Happens once per order."""
    laundry, riders = earning_shares(order)
    simame = order.total - laundry - sum(pay for _, pay in riders)
    post(
        f"release:{order.pk}",
        [
            (Account.CUSTOMER_FUNDS, order.total, None),
            (Account.LAUNDRY_EARNINGS, -laundry, order.partner),
            *((Account.RIDER_EARNINGS, -pay, rider) for rider, pay in riders),
            (Account.COMMISSION, -simame, None),
        ],
        currency=order.currency,
        order=order,
    )


def pay_compensation(claim, payee):
    """Refund the customer from the responsible side's earnings, or from Simame's."""
    account = {"partner": Account.LAUNDRY_EARNINGS, "rider": Account.RIDER_EARNINGS}
    source = account[payee._meta.model_name] if payee else Account.COMMISSION
    order, amount = claim.order, claim.compensation
    post(
        f"claim:{claim.pk}",
        [(source, amount, payee), (Account.CUSTOMER_FUNDS, -amount, None)],
        currency=order.currency,
        order=order,
    )
    refund_order(order, amount, "Compensation", RefundKind.COMPENSATION)


# --- Regular checks


def check_open_payments():
    """Catches payments whose notification never arrived."""
    now = timezone.now()
    waiting = Payment.objects.filter(
        status=PaymentStatus.PENDING,
        created_at__lt=now - timedelta(minutes=2),
        created_at__gt=now - timedelta(days=1),
    ).exclude(checkout_url="")
    for reference in waiting.values_list("reference", flat=True):
        confirm_payment(reference)


def send_waiting_refunds():
    old = timezone.now() - timedelta(minutes=2)
    for pk in Refund.objects.filter(
        Q(status=RefundStatus.PENDING) & Q(updated_at__lt=old)
    ).values_list("pk", flat=True):
        send_refund(pk)
