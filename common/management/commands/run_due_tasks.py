import logging
import time

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import close_old_connections

from apps.logistics.services import expire_trip_offers, expire_unpaid_retries
from apps.orders import tasks as orders
from apps.payments.payouts import prepare_weekly_payouts
from apps.payments.services import check_open_payments, send_waiting_refunds
from apps.support.claims import unanswered_claims
from apps.support.notifications import retry_undelivered

logger = logging.getLogger(__name__)

TASKS = [
    check_open_payments,
    send_waiting_refunds,
    orders.unanswered_orders,
    orders.unanswered_counts,
    orders.unanswered_recounts,
    orders.missed_drop_offs,
    orders.uncollected_orders,
    orders.finished_orders,
    expire_trip_offers,
    expire_unpaid_retries,
    unanswered_claims,
    prepare_weekly_payouts,
    retry_undelivered,
]


def run_all():
    for task in TASKS:
        try:
            task()
        except Exception:  # One broken rule must not stop the others.
            logger.exception("Due task %s failed", task.__name__)


class Command(BaseCommand):
    help = "Apply every rule that depends on time, such as cancelling unpaid orders."

    def add_arguments(self, parser):
        parser.add_argument("--forever", action="store_true", help="Keep running.")

    def handle(self, *args, forever, **options):
        while True:
            close_old_connections()
            run_all()
            if not forever:
                return
            time.sleep(settings.DUE_TASKS_SECONDS)
