from datetime import timedelta

import pytest

from apps.catalogue.models import PriceHistory
from apps.locations.models import DistanceBand
from apps.partners.models import Branch, Document, Partner
from common.models import AuditLog

from .conftest import API, price

pytestmark = pytest.mark.django_db


@pytest.fixture
def partner_client(sign_in, register):
    client = sign_in()
    client.branch_id = register(client)
    return client


def decide(admin, decision, reason=""):
    url = f"{API}/admin/partners/{Partner.objects.get().pk}/decision/"
    return admin.post(url, {"decision": decision, "reason": reason}, format="json")


def put(client, part, data, branch_id=None):
    url = f"{API}/partner/branches/{branch_id or client.branch_id}/{part}/"
    return client.put(url, data, format="json")


def test_application_lists_what_is_missing(sign_in, city):
    client = sign_in()
    assert client.get(f"{API}/partner/profile/").data == {"partner": None}
    data = {"name": "Adom", "phone": "0201234567", "country": str(city.region.country_id)}
    partner = client.post(f"{API}/partner/profile/", data).data["partner"]
    assert partner["missing_steps"] == [
        "documents",
        "branches",
        "schedule",
        "payment_account",
        "prices",
    ]
    assert client.post(f"{API}/partner/submit/").data["error"]["code"] == "application_incomplete"
    assert client.post(f"{API}/partner/profile/", data).data["error"]["code"] == "partner_exists"


def test_approval_gives_the_partner_role(partner_client, admin):
    assert partner_client.post(f"{API}/partner/submit/").data["partner"]["status"] == "submitted"
    response = decide(admin, "approve")
    assert response.data["status"] == "approved"
    assert [d["decision"] for d in response.data["available_decisions"]] == ["suspend"]
    assert Partner.objects.get().owner.has_role("partner")
    actions = set(AuditLog.objects.values_list("action", flat=True))
    assert actions == {"partner.payment_account", "partner.submitted", "partner.approve"}


def test_rejection_needs_a_reason_and_allows_another_try(partner_client, admin):
    partner_client.post(f"{API}/partner/submit/")
    assert "reason" in decide(admin, "reject").data["error"]["fields"]
    assert decide(admin, "reject", "The ID photo is blurred.").status_code == 200
    assert partner_client.post(f"{API}/partner/submit/").status_code == 200


def test_decisions_follow_the_status(partner_client, admin):
    assert decide(admin, "approve").data["error"]["code"] == "status_changed"


def test_details_are_locked_during_review(partner_client, pdf):
    partner_client.post(f"{API}/partner/submit/")
    response = partner_client.patch(f"{API}/partner/profile/", {"name": "Other"})
    assert response.data["error"]["code"] == "partner_locked"
    data = {"type": str(Document.objects.get().type_id), "file": pdf()}
    response = partner_client.post(f"{API}/partner/documents/", data, format="multipart")
    assert response.data["error"]["code"] == "partner_locked"


def test_partners_cannot_reach_each_other(partner_client, sign_in):
    other = sign_in("+233208888888")
    url = f"{API}/partner/branches/{partner_client.branch_id}/"
    assert other.get(url).status_code == 404
    assert other.patch(url, {"name": "Mine now"}).status_code == 404
    assert put(other, "prices", {"prices": []}, partner_client.branch_id).status_code == 404
    assert other.get(f"{API}/admin/partners/").status_code == 403


def test_branch_must_be_inside_its_city(partner_client, branch_data):
    data = {**branch_data, "latitude": "5.603700", "longitude": "-0.187000"}  # Accra
    response = partner_client.post(f"{API}/partner/branches/", data)
    assert "latitude" in response.data["error"]["fields"]


def test_price_changes_are_kept(partner_client):
    data = {"prices": [price(650), price(900, "suit", "dry-clean")]}
    response = put(partner_client, "prices", data)
    assert response.data["currency"] == "GHS"
    assert sorted(p["amount"] for p in response.data["prices"]) == [650, 900]
    put(partner_client, "prices", {"prices": [price(650)]})
    put(partner_client, "prices", {"prices": [price(650)]})
    history = PriceHistory.objects.order_by("created_at").values_list("old_amount", "new_amount")
    assert sorted(history, key=str) == [(500, 650), (900, None), (None, 500), (None, 900)]


@pytest.mark.parametrize("amount", [0, -5, "abc"])
def test_bad_prices_are_refused(partner_client, amount):
    assert put(partner_client, "prices", {"prices": [price(amount)]}).status_code == 400


def test_schedule_rules(partner_client):
    today = Branch.objects.get().today
    day = {"weekday": 0, "opens_at": "08:00", "closes_at": "18:00"}
    good = {
        "daily_capacity": 5,
        "hours": [day],
        "special_days": [{"date": str(today), "max_orders": 0}],
    }
    response = put(partner_client, "schedule", good)
    assert response.data["schedule"]["special_days"] == good["special_days"]
    past = [{"date": str(today - timedelta(days=1)), "max_orders": 0}]
    for bad in (
        {"hours": [day, day]},
        {"hours": [{**day, "closes_at": "07:00"}]},
        {"hours": []},
        {"special_days": past},
        {"daily_capacity": 0},
    ):
        assert put(partner_client, "schedule", {**good, **bad}).status_code == 400, bad


def test_documents_are_private_and_links_expire(partner_client, client, settings):
    partner = partner_client.get(f"{API}/partner/profile/").data["partner"]
    url = next(d["url"] for d in partner["documents"] if d["url"])
    response = client.get(url)
    assert b"".join(response.streaming_content).startswith(b"%PDF-")
    settings.PRIVATE_FILE_LINK_SECONDS = -1
    assert client.get(url).status_code == 404


def test_replacing_a_document_deletes_the_old_file(
    partner_client, pdf, django_capture_on_commit_callbacks
):
    document = Document.objects.get()
    storage, old_name = document.file.storage, document.file.name
    with django_capture_on_commit_callbacks(execute=True):
        data = {"type": str(document.type_id), "file": pdf()}
        partner_client.post(f"{API}/partner/documents/", data, format="multipart")
    assert not storage.exists(old_name)
    assert storage.exists(Document.objects.get().file.name)


def test_renamed_files_are_refused(partner_client):
    from django.core.files.uploadedfile import SimpleUploadedFile

    file = SimpleUploadedFile("id.pdf", b"<html>not a pdf</html>")
    data = {"type": str(Document.objects.get().type_id), "file": file}
    response = partner_client.post(f"{API}/partner/documents/", data, format="multipart")
    assert "file" in response.data["error"]["fields"]


def test_administrator_sees_the_whole_application(partner_client, admin):
    partner_client.post(f"{API}/partner/submit/")
    results = admin.get(f"{API}/admin/partners/?status=submitted").data["results"]
    detail = admin.get(f"{API}/admin/partners/{results[0]['id']}/").data
    assert detail["branches"][0]["prices"][0]["amount"] == 500
    assert detail["missing_steps"] == []


def test_seed_matches_the_srs_placeholder_fees(city):
    fees = DistanceBand.objects.values_list("up_to_km", "fee")
    assert [(float(km), fee) for km, fee in fees] == [(2, 800), (5, 1200), (8, 1800)]
