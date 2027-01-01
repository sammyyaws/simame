"""The checks in "Ready for the pilot when" from the SRS, and the rules behind them."""

import hashlib
import hmac
import json
import re
import time
from datetime import timedelta
from unittest import mock

import pytest
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db.models import Sum
from django.utils import timezone

from apps.accounts.models import RoleCode
from apps.logistics.models import Handover, Rider, Trip
from apps.orders.models import Order, OrderStatus
from apps.partners.models import Branch, Partner
from apps.payments.ledger import earnings, owed
from apps.payments.models import Account, CommissionRule, LedgerEntry, Payment, Payout, Refund
from apps.payments.payouts import payable, prepare_payouts
from apps.payments.services import confirm_payment, handle_webhook
from common.management.commands.run_due_tasks import run_all
from common.models import PlatformSettings
from integrations.payments import PaymentProviderError, Split
from integrations.payments.paystack import PaystackPaymentProvider
from integrations.payments.sandbox import SandboxPaymentProvider
from integrations.sms.memory import MemorySmsProvider

from .conftest import API, price, pricing

pytestmark = pytest.mark.django_db
CUSTOMER = "+233205555555"
NEAR = {
    "phone": "0205555555",
    "address": "Hall 7",
    "landmark": "Main gate",
    "latitude": "6.690000",  # About 1.7 km away, so 2.2 km by road.
    "longitude": "-1.565000",
}


@pytest.fixture(autouse=True)
def commits(django_capture_on_commit_callbacks):
    """Run what waits for a commit straight away, as it would in production."""
    with mock.patch("django.db.transaction.on_commit", side_effect=lambda fn, **_: fn()):
        yield


@pytest.fixture(autouse=True)
def no_payout_today(db):
    """Keep results the same on every day of the week."""
    PlatformSettings.load()
    PlatformSettings.objects.update(payout_weekday=(timezone.now().weekday() + 1) % 7)


def photo():
    return SimpleUploadedFile("p.jpg", b"\xff\xd8\xff\xe0 photo", content_type="image/jpeg")


class Shop:
    """An approved laundry open every day, and the actions its staff take."""

    def __init__(self, client, branch):
        self.client, self.id = client, branch

    @property
    def branch(self):
        return Branch.objects.get(pk=self.id)

    def do(self, order, action, data=None, status=200):
        response = self.client.post(f"{API}/partner/orders/{order}/{action}/", data or {})
        assert response.status_code == status, response.data
        return response.data

    def photo(self, order, stage="received"):
        url = f"{API}/partner/orders/{order}/photos/"
        data = {"stage": stage, "file": photo()}
        assert self.client.post(url, data, format="multipart").status_code == 201

    def count(self, order, quantity=None, extras=(), status=200):
        items = Order.objects.get(pk=order).items.all()
        counts = [
            {"item": str(i.pk), "quantity": i.quantity if quantity is None else quantity}
            for i in items
        ]
        return self.do(order, "count", {"counts": counts, "extras": list(extras)}, status)

    def wash(self, order):
        self.do(order, "start")
        return self.do(order, "ready")


@pytest.fixture
def make_shop(sign_in, register, admin, city):
    def _make(phone="+233201234567", name="Adom Laundry", **fields):
        client = sign_in(phone)
        branch = register(client, name)
        schedule = {
            "daily_capacity": 20,
            "hours": [
                {"weekday": day, "opens_at": "00:00", "closes_at": "23:59"} for day in range(7)
            ],
            "special_days": [],
        }
        client.put(f"{API}/partner/branches/{branch}/schedule/", schedule)
        prices = {"prices": [price(6000, "suit", "dry-clean"), price(500)]}
        client.put(f"{API}/partner/branches/{branch}/prices/", prices)
        options = {"offers_partner_rider": True, "offers_simame_rider": True, **fields}
        response = client.patch(f"{API}/partner/branches/{branch}/", options)
        assert response.status_code == 200, response.data
        client.post(f"{API}/partner/submit/")
        partner = Partner.objects.get(owner=client.user)
        url = f"{API}/admin/partners/{partner.pk}/decision/"
        assert admin.post(url, {"decision": "approve"}).status_code == 200
        city.accepts_orders = True
        city.save()
        return Shop(client, branch)

    return _make


@pytest.fixture
def shop(make_shop):
    return make_shop()


@pytest.fixture
def customer(sign_in):
    return sign_in(CUSTOMER)


def basket(shop, inbound="self_service", back="self_service", lines=None, **extra):
    def choice(method):
        return {"method": method, "place": None if method == "self_service" else NEAR}

    suit = price(0, "suit", "dry-clean")
    return {
        "branch": shop.id,
        "lines": lines
        or [{"service": suit["service"], "garment_type": suit["garment_type"], "quantity": 1}],
        "scheduled_date": str(shop.branch.today + timedelta(days=1)),
        "inbound": choice(inbound),
        "return_trip": choice(back),
        **extra,
    }


def quote(customer, shop, *args, **kwargs):
    response = customer.post(f"{API}/quotes/", basket(shop, *args, **kwargs))
    assert response.status_code == 201, response.data
    return response.data


def place(customer, shop, *args, **kwargs):
    response = customer.post(
        f"{API}/orders/", {"quote": quote(customer, shop, *args, **kwargs)["id"]}
    )
    assert response.status_code == 201, response.data
    return response.data["id"]


def pay(customer, order, is_paid=True):
    payment = act(customer, order, "pay")
    reference = payment["reference"]
    data = {"reference": reference, "is_paid": is_paid}
    assert customer.post(f"{API}/payments/sandbox/", data).status_code == 204
    return customer.post(f"{API}/payments/{reference}/check/").data


def act(client, order, action, data=None, status=200):
    response = client.post(f"{API}/orders/{order}/{action}/", data or {})
    assert response.status_code == status, response.data
    return response.data


def see(customer, order):
    return customer.get(f"{API}/orders/{order}/").data


def book(customer, shop, *args, **kwargs):
    """A confirmed order. Only trips by Simame riders are paid in advance."""
    order = place(customer, shop, *args, **kwargs)
    if see(customer, order)["amount_due"]:
        assert pay(customer, order)["status"] == "paid"
    assert see(customer, order)["status"] == "confirmed"
    return order


def count_and_pay(customer, shop, order, quantity=None):
    shop.photo(order)
    shop.count(order, quantity)
    assert pay(customer, order)["status"] == "paid"
    assert see(customer, order)["status"] == "at_laundry"


def washed(customer, shop, *args, **kwargs):
    """A self-service order that is washed and ready."""
    order = book(customer, shop, *args, **kwargs)
    count_and_pay(customer, shop, order)
    shop.wash(order)
    return order


def texts(word):
    return [body for _, body in MemorySmsProvider.outbox if word in body]


def collection_code():
    return re.search(r"collection code is (\d+)", texts("collection code")[-1]).group(1)


def totals():
    rows = LedgerEntry.objects.order_by().values("account").annotate(total=Sum("amount"))
    return {row["account"]: row["total"] for row in rows}


def assert_books_match():
    """SRS: ledger totals match payments, refunds and payouts for every test order."""
    account = totals()
    assert sum(account.values()) == 0
    paid = Payment.objects.exclude(status__in=("pending", "failed"))
    money_in = paid.aggregate(t=Sum("amount"))["t"] or 0
    fees = paid.aggregate(t=Sum("fee"))["t"] or 0
    refunds = Refund.objects.aggregate(t=Sum("amount"))["t"] or 0
    direct = paid.aggregate(t=Sum("laundry_amount"))["t"] or 0
    sent = Payout.objects.filter(status="paid").aggregate(t=Sum("amount"))["t"] or 0
    assert account.get(Account.CASH, 0) == money_in - fees - direct - refunds - sent


def finish_self_service(customer, shop, order):
    count_and_pay(customer, shop, order)
    shop.wash(order)
    shop.do(order, "collect", {"code": collection_code(), "item_count": 1})


@pytest.fixture
def rider(city):
    return Rider.objects.create(
        city=city,
        name="Kofi",
        phone="+233207777777",
        guarantor_name="Yaw",
        guarantor_phone="+233207777778",
        allows_recovery=True,
        status="approved",
    )


class RiderLink:
    def __init__(self, client, token):
        self.client, self.url = client, f"{API}/trips/{token}"

    def see(self):
        return self.client.get(f"{self.url}/")

    def do(self, action, status=200, **data):
        response = self.client.post(
            f"{self.url}/status/", {"action": action, **data}, content_type="application/json"
        )
        assert response.status_code == status, response.json()
        return response.json()

    def photo(self):
        assert self.client.post(f"{self.url}/photos/", {"file": photo()}).status_code == 201

    def run(self, *actions):
        for action in actions:
            data = {"item_count": 1, "seal_tag": "A1"} if action == "collect" else {}
            if action in ("collect", "hand_over"):
                self.photo()
            self.do(action, **data)


@pytest.fixture
def send_rider(admin, rider, client):
    def _send(order, direction):
        handover = Handover.objects.get(order=order, direction=direction)
        response = admin.post(
            f"{API}/admin/handovers/{handover.pk}/assign/", {"rider": str(rider.pk)}
        )
        assert response.status_code == 201, response.data
        token = re.search(r"/trips/(\S+)", texts("/trips/")[-1]).group(1)
        return RiderLink(client, token)

    return _send


# --- Ready for the pilot when


def test_self_service_from_order_to_payout(customer, shop, admin):
    order = book(customer, shop)
    assert Payment.objects.count() == 0  # Nothing is paid before counting.
    data = see(customer, order)
    assert data["branch"]["map_link"].endswith("6.675000,-1.565000")
    assert data["branch"]["landmark"] == "Opposite the school"
    finish_self_service(customer, shop, order)
    data = act(customer, order, "complete")
    assert data["status"] == "completed"
    assert [step["code"] for step in data["timeline"]] == [
        "confirmed",
        "waiting_drop_off",
        "received",
        "paid",
        "washing",
        "ready_for_collection",
        "collected",
    ]
    assert all(step["at"] for step in data["timeline"])

    # The worked example in the SRS, self-service column. The laundry's share went straight to it.
    assert Payment.objects.get().laundry_amount == 5100
    account = totals()
    assert account[Account.LAUNDRY_EARNINGS] == 0
    assert account[Account.COMMISSION] == -900
    assert account[Account.PAYMENT_FEES] == 117
    assert account[Account.CUSTOMER_FUNDS] == 0
    assert account[Account.CASH] == 783
    assert prepare_payouts() == []
    assert_books_match()


def test_simame_rider_both_ways(customer, shop, send_rider, rider):
    order = place(customer, shop, "simame_rider", "simame_rider")
    data = see(customer, order)
    assert (data["status"], data["amount_due"]) == ("awaiting_payment", 2 * 1200)
    pay(customer, order)
    assert see(customer, order)["total"] == 6000 + 2 * 1200
    link = send_rider(order, "inbound")
    assert link.see().json()["customer"] is None
    link.do("accept")
    assert link.see().json()["customer"]["landmark"] == "Main gate"
    link.run("start", "collect")
    act(customer, order, "confirm-pickup")
    act(customer, order, "confirm-pickup", status=409)
    handover = see(customer, order)["handovers"][0]
    assert handover["item_count"] == 1
    assert handover["count_confirmed_at"]
    link.run("hand_over")
    assert link.see().status_code == 404  # The link ends with the trip.
    count_and_pay(customer, shop, order)
    shop.wash(order)
    back = send_rider(order, "return")
    back.run("accept", "start", "collect", "hand_over")
    data = act(customer, order, "complete")
    assert [step["code"] for step in data["timeline"]] == [
        "confirmed",
        "rider_to_customer",
        "to_laundry",
        "received",
        "paid",
        "washing",
        "ready",
        "to_customer",
        "delivered",
    ]
    assert all(step["at"] for step in data["timeline"])
    # The worked example in the SRS, Simame rider column, paid in two parts.
    sent = sorted(Payment.objects.values_list("amount", "laundry_amount"))
    assert sent == [(2400, 0), (6000, 5100)]
    account = totals()
    assert account[Account.RIDER_EARNINGS] == -2400
    assert account[Account.COMMISSION] == -900
    assert account[Account.PAYMENT_FEES] == 47 + 117
    assert_books_match()


def test_drop_off_then_delivery_by_the_laundry(customer, shop):
    order = book(customer, shop, "self_service", "partner_rider")
    count_and_pay(customer, shop, order)
    shop.wash(order)
    for action in ("start", "collect", "hand_over"):
        stage = {"collect": "collected_from_laundry", "hand_over": "delivered"}.get(action)
        data = {"direction": "return", "action": action, "item_count": 1}
        if stage:
            shop.do(order, "trip", data, status=409)
            shop.photo(order, stage)
        shop.do(order, "trip", data)
    act(customer, order, "complete")
    # Laundries keep their own delivery fee, without commission.
    payment = Payment.objects.get()
    assert (payment.amount, payment.laundry_amount) == (7200, 5100 + 1200)
    assert_books_match()


def test_two_cities_have_different_fees(admin, customer, shop, city):
    url = f"{API}/branches/{shop.id}/"
    where = {"latitude": NEAR["latitude"], "longitude": NEAR["longitude"]}

    def fee():
        branch = customer.get(f"{API}/branches/", where).data[0]
        return next(o["fee"] for o in branch["delivery"] if o["method"] == "simame_rider")

    assert fee() == 1200
    other = admin.post(
        f"{API}/admin/cities/",
        {
            "region": str(city.region_id),
            "slug": "twin",
            "name": "Twin",
            "timezone": "Africa/Accra",
            "latitude": str(city.latitude),
            "longitude": str(city.longitude),
            "radius_km": "25.0",
            "accepts_orders": True,
            "pricing": pricing(),
        },
    ).data
    Branch.objects.filter(pk=shop.id).update(city=other["id"])
    assert fee() == 900
    assert customer.get(url).data["city"] == "Twin"


def test_changing_settings_never_changes_an_order(admin, customer, shop, city):
    order = book(customer, shop, "simame_rider", "simame_rider")
    admin.patch(f"{API}/admin/cities/{city.pk}/pricing/", pricing())
    CommissionRule.objects.update(rate=50)
    data = see(customer, order)
    assert data["delivery_total"] == 2400
    shares = admin.get(f"{API}/admin/orders/{order}/").data["shares"]
    assert shares["laundry"] == 5100


def test_refusal_waits_for_the_customer(customer, shop, make_shop):
    order = book(customer, shop, "simame_rider", "simame_rider")
    shop.do(order, "refuse", {"reason": "Machine broke"}, status=204)
    data = see(customer, order)
    assert data["status"] == "choosing_laundry"
    assert data["branch"]["id"] == shop.id
    assert Refund.objects.count() == 0
    assert shop.client.get(f"{API}/partner/orders/{order}/").status_code == 404

    other = make_shop("+233201111111", "Nyame Laundry")
    new = quote(customer, other, lines=shirts(2))
    data = act(customer, order, "move", {"quote": new["id"]})
    assert (data["status"], data["branch"]["id"], data["total"]) == ("confirmed", other.id, 1000)
    assert Refund.objects.get().amount == 2400  # No rider is needed any more.
    finish_self_service(customer, other, order)
    act(customer, order, "complete")
    assert_books_match()


def test_moving_to_a_dearer_laundry_asks_for_the_difference(customer, shop, make_shop):
    order = book(customer, shop, "simame_rider", "self_service")
    shop.do(order, "refuse", {"reason": "Full"}, status=204)
    other = make_shop("+233201111111", "Nyame Laundry")
    new = quote(customer, other, "simame_rider", "simame_rider")
    data = act(customer, order, "move", {"quote": new["id"]})
    assert (data["status"], data["amount_due"]) == ("awaiting_payment", 1200)
    pay(customer, order)
    assert see(customer, order)["status"] == "confirmed"


def test_refusal_has_a_time_limit(customer, shop):
    order = book(customer, shop)
    Order.objects.update(confirmed_at=timezone.now() - timedelta(minutes=31))
    assert shop.do(order, "refuse", {"reason": "Busy"}, status=409)["error"]["code"] == "too_late"


def test_the_same_notification_twice_makes_one_payment(customer, shop):
    order = book(customer, shop)
    shop.photo(order)
    shop.count(order)
    reference = act(customer, order, "pay")["reference"]
    SandboxPaymentProvider().finish(reference, True)
    for _ in range(3):
        assert handle_webhook({}, reference.encode())
        confirm_payment(reference)
    assert Payment.objects.filter(status="paid").count() == 1
    assert LedgerEntry.objects.filter(account=Account.CUSTOMER_FUNDS).count() == 1
    assert len(texts("You can start washing")) == 1


def test_wrong_and_expired_codes_are_refused(customer, shop, settings):
    order = book(customer, shop)
    count_and_pay(customer, shop, order)
    shop.wash(order)
    code = collection_code()
    wrong = "000000" if code != "000000" else "111111"
    assert (
        shop.do(order, "collect", {"code": wrong, "item_count": 1}, 409)["error"]["code"]
        == "code_rejected"
    )
    Order.objects.get().collection_codes.update(expires_at=timezone.now())
    shop.do(order, "collect", {"code": code, "item_count": 1}, 409)

    fresh = act(customer, order, "collection-code")["code"]
    for _ in range(settings.COLLECTION_CODE_MAX_ATTEMPTS):
        shop.do(order, "collect", {"code": wrong, "item_count": 1}, 409)
    shop.do(
        order, "collect", {"code": fresh, "item_count": 1}, 409
    )  # Too many tries locks the code.
    last = act(customer, order, "collection-code")["code"]
    assert shop.do(order, "collect", {"code": last, "item_count": 1})["finished_at"]
    from apps.support.models import Notification

    assert not Notification.objects.filter(body__contains=last).exists()


def test_people_only_see_their_own_orders(customer, shop, make_shop, sign_in):
    order = book(customer, shop, "simame_rider")
    other_shop = make_shop("+233201111111", "Nyame Laundry")
    stranger = sign_in("+233206666666")
    assert other_shop.client.get(f"{API}/partner/orders/{order}/").status_code == 404
    other_shop.do(order, "start", status=404)
    assert other_shop.client.get(f"{API}/partner/earnings/").data["results"] == []
    assert stranger.get(f"{API}/orders/{order}/").status_code == 404
    for action in ("cancel", "recount", "choose", "take-back"):
        assert stranger.post(f"{API}/orders/{order}/{action}/", {}).status_code in (400, 404)
    assert stranger.get(f"{API}/admin/orders/").status_code == 403
    assert stranger.get(f"{API}/partner/earnings/").status_code == 404
    reference = Payment.objects.get().reference
    assert stranger.post(f"{API}/payments/{reference}/check/").status_code == 404


# --- Quotes and capacity


def test_a_quote_holds_a_place(customer, sign_in, shop):
    Branch.objects.update(daily_capacity=1)
    first = quote(customer, shop)
    other = sign_in("+233206666666")
    response = other.post(f"{API}/quotes/", basket(shop))
    assert response.data["error"]["code"] == "day_full"
    quote(customer, shop)  # Asking again moves the customer's own hold.
    assert customer.post(f"{API}/orders/", {"quote": first["id"]}).status_code == 404
    customer.user.quotes.update(expires_at=timezone.now())
    assert quote(other, shop)


def test_an_expired_quote_cannot_be_used(customer, shop):
    old = quote(customer, shop)
    customer.user.quotes.update(expires_at=timezone.now())
    response = customer.post(f"{API}/orders/", {"quote": old["id"]})
    assert response.data["error"]["code"] == "quote_expired"


def test_ordering_twice_makes_one_order(customer, shop):
    data = {"quote": quote(customer, shop)["id"]}
    first, second = (customer.post(f"{API}/orders/", data).data["id"] for _ in range(2))
    assert first == second


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"inbound": "simame_rider", "back": "partner_rider"}, "mixed_riders"),
        ({"scheduled_date": "2020-01-01"}, "closed_day"),
        ({"is_express": True}, "no_express"),
    ],
)
def test_quotes_that_break_a_rule(customer, shop, changes, code):
    response = customer.post(f"{API}/quotes/", basket(shop, **changes))
    assert response.data["error"]["code"] == code


def test_far_addresses_are_self_service_only(customer, shop):
    far = {"method": "simame_rider", "place": {**NEAR, "latitude": "6.760000"}}
    response = customer.post(f"{API}/quotes/", {**basket(shop), "inbound": far})
    assert response.data["error"]["code"] == "too_far"


def test_minimum_order_only_applies_to_riders(customer, shop, city):
    city.pricing.minimum_order = 7000
    city.pricing.save()
    response = customer.post(f"{API}/quotes/", basket(shop, "simame_rider"))
    assert response.data["error"]["code"] == "below_minimum"
    assert quote(customer, shop)


def test_closed_cities_and_laundries_are_hidden(client, shop, city):
    assert len(client.get(f"{API}/branches/").json()) == 1
    Partner.objects.update(status="suspended")
    assert client.get(f"{API}/branches/").json() == []
    Partner.objects.update(status="approved")
    city.accepts_orders = False
    city.save()
    assert client.get(f"{API}/branches/{shop.id}/").status_code == 404


# --- Payments


def test_a_failed_payment_can_be_tried_again(customer, shop):
    order = book(customer, shop)
    shop.photo(order)
    shop.count(order)
    assert pay(customer, order, is_paid=False)["status"] == "failed"
    assert see(customer, order)["status"] == "awaiting_approval"
    shop.do(order, "start", status=409)
    assert pay(customer, order)["status"] == "paid"
    shop.do(order, "start")


def test_a_payment_of_the_wrong_amount_is_refused(customer, shop):
    order = place(customer, shop, "simame_rider")
    reference = act(customer, order, "pay")["reference"]
    SandboxPaymentProvider().finish(reference, True)
    key = SandboxPaymentProvider._key(reference)
    cache.set(key, {**cache.get(key), "amount": 1})
    confirm_payment(reference)
    assert see(customer, order)["status"] == "awaiting_payment"
    assert LedgerEntry.objects.count() == 0


def test_unpaid_orders_are_cancelled_and_late_money_returned(customer, shop):
    order = place(customer, shop, "simame_rider")
    reference = act(customer, order, "pay")["reference"]
    Order.objects.update(answer_by=timezone.now() - timedelta(minutes=1))
    run_all()
    assert see(customer, order)["status"] == "cancelled"
    SandboxPaymentProvider().finish(reference, True)
    confirm_payment(reference)
    assert Payment.objects.get().status == "refunded"
    assert Refund.objects.get().amount == 1200
    assert see(customer, order)["status"] == "cancelled"
    assert_books_match()


def test_a_payment_without_a_notification_is_still_found(customer, shop):
    order = place(customer, shop, "simame_rider")
    reference = act(customer, order, "pay")["reference"]
    SandboxPaymentProvider().finish(reference, True)
    Order.objects.update(answer_by=timezone.now() - timedelta(minutes=1))
    run_all()
    assert see(customer, order)["status"] == "confirmed"


def test_an_unsent_refund_is_tried_again(customer, shop):
    order = book(customer, shop, "simame_rider")
    failing = mock.patch.object(
        SandboxPaymentProvider, "refund", side_effect=PaymentProviderError("offline")
    )
    with failing:
        act(customer, order, "cancel")
    refund = Refund.objects.get()
    assert (refund.status, refund.failure) == ("pending", "offline")
    Refund.objects.update(updated_at=timezone.now() - timedelta(minutes=5))
    run_all()
    assert Refund.objects.get().status == "done"
    assert Refund.objects.get().reference == refund.reference


def test_ledger_entries_cannot_change(customer, shop):
    book(customer, shop, "simame_rider")
    entry = LedgerEntry.objects.first()
    entry.amount = 1
    with pytest.raises(TypeError):
        entry.save()
    with pytest.raises(TypeError):
        entry.delete()


class TestPaystackWebhook:
    body = json.dumps({"event": "charge.success", "data": {"reference": "pay-1"}}).encode()

    def header(self, secret="whsec_test", sent_at=None):
        sent_at = str(int(sent_at or time.time()))
        digest = hmac.new(secret.encode(), sent_at.encode() + b"." + self.body, hashlib.sha512)
        return {"Paystack-Signature": f"t={sent_at},v1=whk_old:bad,v1=whk_1:{digest.hexdigest()}"}

    @pytest.fixture(autouse=True)
    def secrets(self, settings):
        settings.PAYSTACK_WEBHOOK_SECRET = "whsec_test"
        settings.PAYSTACK_SECRET_KEY = "sk_test"

    def read(self, headers):
        return PaystackPaymentProvider().read_webhook(headers, self.body)

    def test_genuine(self):
        assert self.read(self.header()).payment_reference == "pay-1"

    def test_forged_old_or_missing(self):
        assert self.read(self.header(secret="other")) is None
        assert self.read(self.header(sent_at=time.time() - 301)) is None
        assert self.read({}) is None
        assert self.read({"Paystack-Signature": "t=é,v1=é"}) is None

    def test_older_header_only_until_a_webhook_secret_is_set(self, settings):
        digest = hmac.new(b"sk_test", self.body, hashlib.sha512).hexdigest()
        assert self.read({"X-Paystack-Signature": digest}) is None
        settings.PAYSTACK_WEBHOOK_SECRET = ""
        assert self.read({"X-Paystack-Signature": digest})

    def test_the_endpoint_refuses_a_bad_signature(self, client, settings):
        settings.PAYMENT_PROVIDER = "integrations.payments.paystack.PaystackPaymentProvider"
        response = client.post(
            f"{API}/payments/webhook/", self.body, content_type="application/json"
        )
        assert response.status_code == 401

    def test_the_pretend_checkout_is_gone_with_a_real_provider(self, customer, settings):
        settings.PAYMENT_PROVIDER = "integrations.payments.paystack.PaystackPaymentProvider"
        data = {"reference": "x", "is_paid": True}
        assert customer.post(f"{API}/payments/sandbox/", data).status_code == 404


# --- Counting


def shirts(quantity):
    line = price(0)
    return [
        {"service": line["service"], "garment_type": line["garment_type"], "quantity": quantity}
    ]


def test_the_customer_pays_for_what_is_counted(customer, shop):
    """A different count only changes the price; nothing was paid yet, so nothing is refunded."""
    for counted, due in ((3, 1500), (7, 3500)):
        order = book(customer, shop, lines=shirts(5))
        shop.photo(order)
        data = shop.count(order, quantity=counted)
        assert (data["status"], data["total"]) == ("awaiting_approval", due)
        assert data["original_total"] == 2500
        assert data["items"][0]["quantity"] == 5  # The customer's own number is kept.
        assert f"counted {counted} items" in texts("You entered 5")[-1]
        pay(customer, order)
        assert see(customer, order)["status"] == "at_laundry"
    assert Refund.objects.count() == 0


def test_items_the_customer_did_not_list(customer, shop):
    """Something the customer did not list is added on its own line, at the branch's price."""
    order = book(customer, shop, lines=shirts(2))
    shop.photo(order)
    suit = price(0, "suit", "dry-clean")
    extra = {"service": suit["service"], "garment_type": suit["garment_type"], "quantity": 1}
    data = shop.count(order, quantity=2, extras=[extra])
    assert (data["status"], data["total"]) == ("awaiting_approval", 7000)
    shop.do(order, "start", status=409)
    pay(customer, order)
    assert see(customer, order)["status"] == "at_laundry"


def test_receiving_needs_a_photo_and_a_full_count(customer, shop):
    order = book(customer, shop)
    assert shop.count(order, status=409)["error"]["code"] == "photo_required"
    shop.photo(order)
    shop.do(order, "count", {"counts": []}, status=400)
    assert shop.count(order, quantity=0, status=409)["error"]["code"] == "nothing_counted"


# --- Cancelling and time limits


def test_cancelling_before_a_trip_refunds_everything(customer, shop):
    order = book(customer, shop, "simame_rider", "simame_rider")
    assert act(customer, order, "cancel")["status"] == "cancelled"
    assert Refund.objects.get().amount == 2400
    assert_books_match()


def test_cancelling_after_a_trip_started_charges_that_trip(customer, shop, send_rider, rider):
    order = book(customer, shop, "simame_rider", "simame_rider")
    send_rider(order, "inbound").run("accept", "start")
    act(customer, order, "cancel")
    assert Refund.objects.get().amount == 1200
    assert payable(rider) == {"GHS": 1200}
    assert totals()[Account.CUSTOMER_FUNDS] == 0
    assert_books_match()


def test_no_cancelling_once_the_clothes_have_left(customer, shop, send_rider):
    order = book(customer, shop, "simame_rider")
    send_rider(order, "inbound").run("accept", "start", "collect")
    act(customer, order, "cancel", status=409)


def test_missed_drop_off(customer, shop):
    order = book(customer, shop)
    Order.objects.update(scheduled_date=shop.branch.today)
    run_all()
    run_all()
    assert len(texts("is expecting order")) == 1
    Order.objects.update(scheduled_date=shop.branch.today - timedelta(days=4))
    run_all()
    assert see(customer, order)["status"] == "cancelled"


def test_uncollected_clothes(customer, shop, admin):
    order = book(customer, shop)
    count_and_pay(customer, shop, order)
    shop.wash(order)
    url = f"{API}/admin/orders/?uncollected_days=7"
    for days, reminders in ((0, 0), (1, 1), (2, 1), (3, 2), (7, 3), (9, 3)):
        Order.objects.update(ready_at=timezone.now() - timedelta(days=days, minutes=1))
        run_all()
        run_all()
        assert len(texts("is waiting for you")) == reminders
        assert admin.get(url).data["count"] == int(days >= 7)
    response = admin.post(f"{API}/admin/orders/{order}/release/", {"reason": "Lost phone"})
    assert response.data["finished_at"]


def test_orders_complete_by_themselves(customer, shop):
    order = book(customer, shop)
    finish_self_service(customer, shop, order)
    run_all()
    assert see(customer, order)["status"] == "ready"
    Order.objects.update(finished_at=timezone.now() - timedelta(hours=49))
    run_all()
    assert see(customer, order)["status"] == "completed"


def test_no_laundry_chosen_in_time_refunds(customer, shop):
    order = book(customer, shop, "simame_rider")
    shop.do(order, "refuse", {"reason": "Full"}, status=204)
    Order.objects.update(answer_by=timezone.now() - timedelta(minutes=1))
    run_all()
    assert see(customer, order)["status"] == "cancelled"
    assert Refund.objects.get().amount == 1200


def test_a_later_date_is_told_to_the_customer(customer, shop):
    order = book(customer, shop)
    count_and_pay(customer, shop, order)
    later = timezone.now() + timedelta(days=5)
    shop.do(order, "ready-date", {"expected_ready_at": later.isoformat(), "reason": "No power"})
    assert len(texts("needs more time")) == 1


# --- Riders


def test_nobody_home_and_a_second_trip(customer, shop, send_rider, rider):
    order = book(customer, shop, "simame_rider")
    link = send_rider(order, "inbound")
    link.run("accept", "start")
    link.do("fail", status=400)
    assert link.do("fail", reason="Nobody home")["is_over"]
    data = act(customer, order, "retry", {"direction": "inbound"})
    assert data["amount_due"] == 1200
    act(customer, order, "retry", {"direction": "inbound"})  # Asking twice charges once.
    assert see(customer, order)["amount_due"] == 1200
    pay(customer, order)
    send_rider(order, "inbound").run("accept", "start", "collect", "hand_over")
    count_and_pay(customer, shop, order)
    shop.wash(order)
    shop.do(order, "collect", {"code": collection_code(), "item_count": 1})
    act(customer, order, "complete")
    assert payable(rider) == {"GHS": 2400}
    assert_books_match()


def test_an_unpaid_second_trip_is_dropped(customer, shop, send_rider):
    order = book(customer, shop, "simame_rider")
    link = send_rider(order, "inbound")
    link.run("accept", "start")
    link.do("fail", reason="Nobody home")
    act(customer, order, "retry", {"direction": "inbound"})
    Handover.objects.filter(direction="inbound").update(retry_pay_by=timezone.now())
    run_all()
    assert see(customer, order)["amount_due"] == 0
    data = act(customer, order, "retry", {"direction": "inbound", "by_self": True})
    assert data["handovers"][0]["method"] == "self_service"
    count_and_pay(customer, shop, order)


def test_trip_links(customer, shop, send_rider, client):
    order = book(customer, shop, "simame_rider")
    first = send_rider(order, "inbound")
    second = send_rider(order, "inbound")
    assert first.see().status_code == 404  # A new rider replaces the old link.
    second.do("collect", item_count=1, seal_tag="A", status=409)
    second.do("decline")
    assert Handover.objects.get(direction="inbound").status == "scheduled"
    third = send_rider(order, "inbound")
    Trip.objects.update(expires_at=timezone.now())
    assert third.see().status_code == 404
    run_all()
    assert Handover.objects.get(direction="inbound").status == "scheduled"
    assert client.get(f"{API}/trips/guess/").status_code == 404


def test_riders_are_checked_before_approval(admin, city, pdf):
    data = {
        "name": "Kwame",
        "phone": "0207777777",
        "city": str(city.pk),
        "guarantor_name": "Yaw",
        "guarantor_phone": "0207777778",
    }
    rider = admin.post(f"{API}/admin/riders/", data).data
    url = f"{API}/admin/riders/{rider['id']}"
    assert admin.post(f"{url}/status/", {"status": "approved"}).status_code == 409
    for kind in ("id_document", "agreement"):
        data = {"kind": kind, "file": pdf()}
        assert admin.post(f"{url}/files/", data, format="multipart").status_code == 200
    assert admin.post(f"{url}/status/", {"status": "approved"}).data["status"] == "approved"


# --- Claims


def claim(customer, order):
    data = {"kind": "missing", "description": "One suit is missing"}
    return act(customer, order, "claims", data)["claims"][0]["id"]


def decide(admin, claim_id, **data):
    return admin.post(
        f"{API}/admin/claims/{claim_id}/decision/", {"is_upheld": True, "reason": "Lost", **data}
    )


def test_an_upheld_claim_is_paid_by_the_laundry(customer, shop, admin):
    order = book(customer, shop)
    finish_self_service(customer, shop, order)
    claim_id = claim(customer, order)
    act(customer, order, "complete", status=409)
    Order.objects.update(finished_at=timezone.now() - timedelta(hours=49))
    run_all()
    assert see(customer, order)["status"] == "ready"  # An open claim stops completion.
    answer = shop.client.post(f"{API}/claims/{claim_id}/messages/", {"body": "We are looking"})
    assert answer.data["status"] == "under_review"
    too_much = decide(admin, claim_id, responsible="laundry", compensation=6001)
    assert too_much.data["error"]["code"] == "above_limit"
    response = decide(admin, claim_id, responsible="laundry", compensation=4000)
    assert response.data["status"] == "upheld"
    run_all()
    assert see(customer, order)["status"] == "completed"
    assert Refund.objects.get().kind == "compensation"
    assert totals()[Account.CUSTOMER_FUNDS] == 0
    assert_books_match()

    # The laundry was already paid, so the debt comes out of its next orders, and only once.
    def debt():
        return shop.client.get(f"{API}/partner/earnings/").data["balances"][0]["owes"]

    assert debt() == 4000
    later = [book(customer, shop, lines=shirts(8)) for _ in range(2)]  # 3400 each.
    for order in later:
        count_and_pay(customer, shop, order)
    sent = [Payment.objects.get(order=order).laundry_amount for order in later]
    assert sent == [0, 2 * 3400 - 4000]
    assert debt() == 0
    for order in later:
        shop.wash(order)
        shop.do(order, "collect", {"code": collection_code(), "item_count": 8})
        act(customer, order, "complete")
    assert debt() == 0
    assert prepare_payouts() == []
    assert_books_match()


def test_a_claim_after_completion_holds_the_earnings(customer, shop, admin):
    Partner.objects.update(split_account="")
    order = book(customer, shop)
    finish_self_service(customer, shop, order)
    act(customer, order, "complete")
    assert payable(shop.branch.partner) == {"GHS": 5100}
    claim_id = claim(customer, order)
    assert payable(shop.branch.partner) == {"GHS": 0}
    assert prepare_payouts() == []
    admin.post(
        f"{API}/admin/claims/{claim_id}/decision/", {"is_upheld": False, "reason": "All there"}
    )
    assert payable(shop.branch.partner) == {"GHS": 5100}


def test_rider_claims_only_recover_when_the_agreement_allows(
    customer, shop, admin, send_rider, rider
):
    order = book(customer, shop, "self_service", "simame_rider")
    count_and_pay(customer, shop, order)
    shop.wash(order)
    send_rider(order, "return").run("accept", "start", "collect", "hand_over")
    claim_id = claim(customer, order)
    Rider.objects.update(allows_recovery=False)
    assert decide(admin, claim_id, responsible="rider", compensation=1000).status_code == 409
    assert decide(admin, claim_id, responsible="simame", compensation=1000).status_code == 200
    run_all()
    act(customer, order, "complete")
    assert totals()[Account.COMMISSION] == -(900 - 1000)
    assert_books_match()


def test_claims_have_a_window(customer, shop):
    order = book(customer, shop)
    act(customer, order, "claims", {"kind": "other", "description": "Hi"}, status=409)
    finish_self_service(customer, shop, order)
    Order.objects.update(finished_at=timezone.now() - timedelta(hours=49))
    act(customer, order, "claims", {"kind": "other", "description": "Hi"}, status=409)


def test_a_silent_laundry_does_not_block_a_claim(customer, shop):
    order = book(customer, shop)
    finish_self_service(customer, shop, order)
    claim(customer, order)
    Order.objects.get().claims.update(answer_by=timezone.now() - timedelta(minutes=1))
    run_all()
    assert see(customer, order)["claims"][0]["status"] == "under_review"


# --- Reviews, rates and the admin team


def test_one_review_after_completion(customer, shop, client):
    order = book(customer, shop)
    act(customer, order, "review", {"rating": 5}, status=409)
    finish_self_service(customer, shop, order)
    act(customer, order, "complete")
    act(customer, order, "review", {"rating": 6}, status=400)
    act(customer, order, "review", {"rating": 4, "comment": "Very clean"})
    act(customer, order, "review", {"rating": 1}, status=409)
    branch = client.get(f"{API}/branches/{shop.id}/").json()
    assert (branch["rating"], branch["review_count"]) == (4.0, 1)
    assert branch["reviews"][0]["comment"] == "Very clean"


def test_the_most_specific_commission_wins(shop, sign_in, city, admin):
    from apps.payments.commission import laundry_rate

    url = f"{API}/admin/commission-rules/"
    assert admin.post(url, {"city": str(city.pk), "rate": 10}).status_code == 403
    boss = sign_in("+233200000001", RoleCode.SUPER_ADMINISTRATOR)
    assert laundry_rate(shop.branch) == 15
    assert boss.post(url, {"city": str(city.pk), "rate": 10}).status_code == 201
    assert laundry_rate(shop.branch) == 10
    partner = str(shop.branch.partner_id)
    rule = boss.post(url, {"partner": partner, "rate": 5}).data
    assert laundry_rate(shop.branch) == 5
    assert boss.post(url, {"partner": partner, "rate": 6}).status_code == 400
    assert boss.delete(f"{url}{rule['id']}/").status_code == 204
    default = CommissionRule.objects.get(city=None, partner=None)
    assert boss.delete(f"{url}{default.pk}/").status_code == 403


def test_managing_administrators(sign_in, admin):
    url = f"{API}/admin/administrators/"
    data = {"phone": "0206666666", "is_administrator": True}
    assert admin.post(url, data).status_code == 403
    boss = sign_in("+233200000001", RoleCode.SUPER_ADMINISTRATOR)
    assert "+233206666666" in [user["phone"] for user in boss.post(url, data).data]
    left = boss.post(url, {**data, "is_administrator": False}).data
    assert "+233206666666" not in [user["phone"] for user in left]


def test_weekly_payouts_run_once_on_payout_day(customer, shop):
    Partner.objects.update(split_account="")

    def earn():
        order = book(customer, shop)
        finish_self_service(customer, shop, order)
        act(customer, order, "complete")

    earn()
    run_all()
    assert Payout.objects.count() == 0
    PlatformSettings.objects.update(payout_weekday=timezone.now().weekday())
    run_all()
    earn()
    run_all()
    assert Payout.objects.get().amount == 5100


def test_settings_and_reports(admin, customer, shop):
    url = f"{API}/admin/settings/"
    assert customer.get(url).status_code == 403
    assert admin.patch(url, {"quote_hold_minutes": 0}).status_code == 400
    assert admin.patch(url, {"quote_hold_minutes": 20}).data["quote_hold_minutes"] == 20
    assert PlatformSettings.load().quote_hold_minutes == 20
    book(customer, shop, "simame_rider")
    report = admin.get(f"{API}/admin/finance/").data[0]
    assert report["is_balanced"]
    assert admin.get(f"{API}/admin/workload/").status_code == 200
    for path in ("orders", "dispatch", "claims", "refunds", "payouts", "riders"):
        assert admin.get(f"{API}/admin/{path}/").status_code == 200, path
    first = admin.get(f"{API}/admin/orders/").data["results"][0]
    assert first["status"] == OrderStatus.CONFIRMED


def test_changing_the_payment_account(shop):
    """The payment account can, but the details the approval rests on cannot."""
    url = f"{API}/partner/payment-account/"
    assert [n["code"] for n in shop.client.get(url).data] == ["TEST1", "TEST2"]
    account = {"network": "TEST2", "number": "0209999999", "name": "Ama"}
    partner = shop.client.post(url, account).data["partner"]
    assert (partner["payout_network"], partner["payout_number"]) == ("Test bank", "0209999999")
    assert "ending 9999" in texts("is now paid to")[-1]
    assert shop.client.post(url, {**account, "network": "NOPE"}).status_code == 409
    assert shop.client.post(url, {**account, "number": "abc"}).status_code == 400
    profile = f"{API}/partner/profile/"
    assert shop.client.patch(profile, {"payout_number": "1", "name": "X"}).status_code == 409


def test_shopfront_photo_is_public(shop, client):
    url = f"{API}/partner/branches/{shop.id}/photo/"
    assert shop.client.post(url, {"file": photo()}, format="multipart").data["has_photo"]
    link = client.get(f"{API}/branches/{shop.id}/").json()["photo"]
    assert b"".join(client.get(link).streaming_content).startswith(b"\xff\xd8\xff")


def test_laundries_without_a_payment_account_get_payouts(customer, shop, admin):
    Partner.objects.update(split_account="")
    order = book(customer, shop)
    finish_self_service(customer, shop, order)
    act(customer, order, "complete")
    payout = prepare_payouts()[0]
    assert payout.amount == 5100
    assert prepare_payouts() == []
    url = f"{API}/admin/payouts/{payout.pk}/paid/"
    assert admin.post(url, {"transfer_reference": "T1"}).status_code == 200
    assert admin.post(url, {"transfer_reference": "T1"}).status_code == 409
    assert owed(earnings(shop.branch.partner)) == {"GHS": 0}
    assert_books_match()


def test_recount_then_simame_decides(customer, shop, admin):
    order = book(customer, shop, lines=shirts(5))
    shop.photo(order)
    shop.count(order, quantity=7)
    act(customer, order, "recount", status=400)  # A reason is needed.
    assert act(customer, order, "recount", {"reason": "I brought 5"})["status"] == "recount"
    act(customer, order, "pay", status=409)
    assert shop.count(order, quantity=6, status=409)["error"]["code"] == "photo_required"
    shop.photo(order)
    assert shop.count(order, quantity=6)["status"] == "awaiting_approval"
    assert act(customer, order, "recount", {"reason": "Still 5"})["status"] == "disputed"
    shop.count(order, quantity=9, status=409)
    assert admin.get(f"{API}/admin/workload/").data["disputes"] == 1

    item = str(Order.objects.get().items.get().pk)
    url = f"{API}/admin/orders/{order}/count/"
    response = admin.post(url, {"counts": [{"item": item, "quantity": 5}], "note": "Photo: 5"})
    assert response.status_code == 200, response.data
    data = see(customer, order)
    assert (data["status"], data["total"], data["is_count_final"]) == (
        "awaiting_approval",
        2500,
        True,
    )
    assert [count["item_count"] for count in data["counts"]] == [7, 6, 5]
    act(customer, order, "recount", {"reason": "No"}, status=409)
    shop.count(order, quantity=9, status=409)
    pay(customer, order)
    assert see(customer, order)["status"] == "at_laundry"
    partner = admin.get(f"{API}/admin/partners/{shop.branch.partner_id}/").data
    assert (partner["order_count"], partner["questioned_counts"]) == (1, 1)


def test_a_laundry_that_never_recounts_goes_to_simame(customer, shop):
    order = book(customer, shop)
    shop.photo(order)
    shop.count(order, quantity=2)
    act(customer, order, "recount", {"reason": "One suit"})
    Order.objects.update(answer_by=timezone.now() - timedelta(minutes=1))
    run_all()
    assert see(customer, order)["status"] == "disputed"


def test_a_laundry_corrects_its_own_count(customer, shop):
    order = book(customer, shop, lines=shirts(3))
    shop.photo(order)
    shop.count(order, quantity=5)
    assert shop.count(order, quantity=4)["total"] == 2000  # Before payment.
    old = act(customer, order, "pay")["reference"]
    shop.count(order, quantity=3)
    SandboxPaymentProvider().finish(old, True)
    confirm_payment(old)  # The customer paid the older, higher price.
    data = see(customer, order)
    assert (data["status"], data["total"], data["amount_due"]) == ("at_laundry", 1500, 0)
    assert Refund.objects.get().amount == 500

    data = shop.count(order, quantity=2)  # After payment: too much is returned.
    assert (data["status"], data["total"]) == ("at_laundry", 1000)
    data = shop.count(order, quantity=4)  # More needs the customer's yes again.
    assert data["status"] == "awaiting_approval"
    assert see(customer, order)["amount_due"] == 1000
    Order.objects.update(answer_by=timezone.now() - timedelta(minutes=1))
    run_all()
    data = see(customer, order)  # No answer: what was paid for is washed.
    assert (data["status"], data["total"], data["amount_due"]) == ("at_laundry", 1000, 0)
    shop.do(order, "start")
    shop.count(order, quantity=3, status=409)
    assert_books_match()


def test_washing_only_some_items(customer, shop):
    order = book(customer, shop, lines=shirts(5))
    shop.photo(order)
    shop.count(order, quantity=7)
    item = str(Order.objects.get().items.get().pk)
    act(customer, order, "choose", {"items": [{"item": item, "quantity": 0}]}, status=409)
    data = act(customer, order, "choose", {"items": [{"item": item, "quantity": 99}]})
    assert data["total"] == 3500  # Never more than was counted.
    data = act(customer, order, "choose", {"items": [{"item": item, "quantity": 4}]})
    assert (data["total"], data["items"][0]["counted_quantity"]) == (2000, 7)
    pay(customer, order)
    assert see(customer, order)["status"] == "at_laundry"


def test_taking_everything_back(customer, shop):
    order = book(customer, shop)
    shop.photo(order)
    shop.count(order)
    data = act(customer, order, "take-back")
    assert (data["status"], data["total"], data["is_unwashed"]) == ("ready", 0, True)
    assert "washing" not in [step["code"] for step in data["timeline"]]
    shop.do(order, "collect", {"code": collection_code(), "item_count": 1})
    act(customer, order, "complete")
    assert Payment.objects.count() == 0
    assert_books_match()


def test_taking_everything_back_still_pays_for_trips(customer, shop, send_rider, rider):
    order = book(customer, shop, "simame_rider", "simame_rider")
    send_rider(order, "inbound").run("accept", "start", "collect", "hand_over")
    shop.photo(order)
    shop.count(order)
    data = act(customer, order, "take-back", {"by_self": True})
    assert (data["status"], data["total"]) == ("ready", 1200)
    assert Refund.objects.get().amount == 1200
    shop.do(order, "collect", {"code": collection_code(), "item_count": 1})
    act(customer, order, "complete")
    assert payable(rider) == {"GHS": 1200}
    assert_books_match()


def test_the_laundrys_own_trips_are_paid_before_the_clothes_go_back(customer, shop):
    order = book(customer, shop, "partner_rider", "partner_rider")
    shop.photo(order, "collected_from_customer")
    for action in ("start", "collect"):
        shop.do(order, "trip", {"direction": "inbound", "action": action, "item_count": 1})
    shop.photo(order)
    shop.count(order)
    data = act(customer, order, "take-back")
    assert (data["status"], data["amount_due"]) == ("awaiting_approval", 2400)
    pay(customer, order)
    assert see(customer, order)["status"] == "ready"
    # A little is kept back for the payment fee, and paid out when the order completes.
    assert Payment.objects.get().laundry_amount == 2400 - 47


def test_no_answer_to_the_count(customer, shop):
    order = book(customer, shop, "self_service", "partner_rider")
    shop.photo(order)
    shop.count(order)
    run_all()
    assert texts("is waiting for you. Washing") == []
    Order.objects.update(answer_by=timezone.now() + timedelta(hours=11))
    run_all()
    run_all()
    assert len(texts("is waiting for you. Washing")) == 1
    Order.objects.update(answer_by=timezone.now() - timedelta(minutes=1))
    run_all()
    data = see(customer, order)
    assert (data["status"], data["total"], data["is_unwashed"]) == ("ready", 0, True)
    assert collection_code()


def test_booking_is_limited_because_it_is_free(customer, shop):
    limit = PlatformSettings.load().max_open_bookings
    orders = [book(customer, shop) for _ in range(limit)]
    response = customer.post(f"{API}/orders/", {"quote": quote(customer, shop)["id"]})
    assert response.data["error"]["code"] == "too_many_bookings"
    act(customer, orders[0], "cancel")
    book(customer, shop)


def test_a_second_trip_by_the_laundry_is_paid_after_counting(customer, shop):
    order = book(customer, shop, "partner_rider")
    shop.do(order, "trip", {"direction": "inbound", "action": "start"})
    shop.do(order, "trip", {"direction": "inbound", "action": "fail", "reason": "Nobody home"})
    data = act(customer, order, "retry", {"direction": "inbound"})
    assert (data["amount_due"], data["handovers"][0]["status"]) == (0, "scheduled")
    shop.photo(order, "collected_from_customer")
    for action in ("start", "collect"):
        shop.do(order, "trip", {"direction": "inbound", "action": action, "item_count": 1})
    shop.photo(order)
    shop.count(order)
    assert see(customer, order)["amount_due"] == 6000 + 2 * 1200


class TestPaystackSplit:
    @pytest.fixture
    def request_(self, settings):
        settings.PAYSTACK_SECRET_KEY = "sk_test"
        with mock.patch("integrations.payments.paystack.requests.request") as fake:
            fake.return_value.ok = True
            yield fake

    def test_simame_keeps_an_exact_amount(self, request_):
        request_.return_value.json.return_value = {
            "status": True,
            "data": {"authorization_url": "https://checkout.test"},
        }
        PaystackPaymentProvider().start(
            reference="pay-1",
            amount=6000,
            currency="GHS",
            email="a@b.c",
            return_url="https://simame.test",
            split=Split("ACCT_1", 900),
        )
        sent = request_.call_args.kwargs["json"]
        assert (sent["subaccount"], sent["transaction_charge"]) == ("ACCT_1", 900)
        assert sent["bearer"] == "account"

    def test_an_account_is_created_once_and_then_updated(self, request_):
        request_.return_value.json.return_value = {
            "status": True,
            "data": {"subaccount_code": "ACCT_1"},
        }
        details = {"name": "Adom", "network_code": "MTN", "number": "0241234567"}
        for existing, method in (("", "POST"), ("ACCT_1", "PUT")):
            code = PaystackPaymentProvider().save_split_account(
                existing=existing, platform_percent=15, **details
            )
            assert code == "ACCT_1"
            assert request_.call_args.args[0] == method
            assert request_.call_args.kwargs["json"]["settlement_bank"] == "MTN"
