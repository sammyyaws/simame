import logging
from collections import defaultdict

from django.conf import settings
from django.db import transaction

from common.links import order_link
from integrations.sms import SmsDeliveryError, get_sms_provider

from .messages import MESSAGES, SECRET_VALUES
from .models import Notification, NotificationStatus

logger = logging.getLogger(__name__)


def notify(kind, phone, *, order=None, **values):
    """Record a message and send it once the current transaction is safely stored."""
    about = {}
    if order:
        about = {"code": order.code, "laundry": order.branch.name, "link": order_link(order)}
    values = {"app": settings.SMS_SENDER_NAME, **about, **values}
    template = MESSAGES[kind]
    hidden = {name: "[hidden]" for name in SECRET_VALUES & values.keys()}
    notification = Notification.objects.create(
        order=order,
        kind=kind,
        phone=phone,
        body=template.format_map(defaultdict(str, values | hidden)),
    )
    text = template.format_map(defaultdict(str, values))
    transaction.on_commit(lambda: deliver(notification, text))
    return notification


def notify_customer(kind, order, **values):
    return notify(kind, order.customer.phone, order=order, **values)


def notify_laundry(kind, order, **values):
    return notify(kind, order.branch.phone, order=order, **values)


def deliver(notification, text=None):
    """A failed message never stops an order; it is logged and tried again later."""
    notification.attempts += 1
    try:
        get_sms_provider().send(notification.phone, text or notification.body)
        notification.status = NotificationStatus.SENT
    except SmsDeliveryError as exc:
        logger.warning("Message %s was not delivered: %s", notification.pk, exc)
        has_secret = "[hidden]" in notification.body
        if has_secret or notification.attempts >= settings.SMS_MAX_ATTEMPTS:
            notification.status = NotificationStatus.FAILED
    notification.save(update_fields=["status", "attempts", "updated_at"])


def retry_undelivered():
    for notification in Notification.objects.filter(
        status=NotificationStatus.PENDING, attempts__gt=0
    ):
        deliver(notification)
