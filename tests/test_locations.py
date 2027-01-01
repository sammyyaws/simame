import pytest

from apps.locations.models import City
from common.models import AuditLog

from .conftest import API, pricing

pytestmark = pytest.mark.django_db


def test_countries_are_public(client, city):
    country = client.get(f"{API}/countries/").json()[0]
    assert country["currency"] == "GHS"
    assert [item["slug"] for item in country["cities"]] == ["kumasi"]


def test_only_administrators_change_pricing(sign_in, city):
    response = sign_in().patch(f"{API}/admin/cities/{city.pk}/pricing/", {}, format="json")
    assert response.status_code == 403


def test_changing_fees_is_audited(admin, city):
    response = admin.patch(f"{API}/admin/cities/{city.pk}/pricing/", pricing(), format="json")
    assert response.status_code == 200, response.data
    assert [band["fee"] for band in response.data["distance_bands"]] == [500, 900]
    log = AuditLog.objects.get()
    assert log.actor == admin.user
    assert log.before["distance_bands"][0]["fee"] == 800
    assert log.after["distance_bands"][0]["fee"] == 500


@pytest.mark.parametrize(
    "changes",
    [
        {"max_distance_km": "9.00"},
        {"distance_bands": []},
        {"distance_bands": [{"up_to_km": "5.00", "fee": 1}, {"up_to_km": "5.00", "fee": 2}]},
        {"rider_commission_rate": "101"},
    ],
)
def test_incomplete_pricing_is_refused(admin, city, changes):
    url = f"{API}/admin/cities/{city.pk}/pricing/"
    assert admin.patch(url, pricing(**changes), format="json").status_code == 400


def test_a_new_city_has_its_own_fees(admin, city):
    data = {
        "region": str(city.region_id),
        "slug": "obuasi",
        "name": "Obuasi",
        "timezone": "Africa/Accra",
        "latitude": "6.206000",
        "longitude": "-1.662000",
        "radius_km": "10.0",
        "pricing": pricing(),
    }
    response = admin.post(f"{API}/admin/cities/", data, format="json")
    assert response.status_code == 201, response.data
    first_fees = {c.slug: c.pricing.distance_bands.first().fee for c in City.objects.all()}
    assert first_fees == {"kumasi": 800, "obuasi": 500}


def test_reseeding_keeps_administrator_changes(admin, city):
    from django.core.management import call_command

    admin.patch(f"{API}/admin/cities/{city.pk}/pricing/", pricing(), format="json")
    call_command("seed_reference_data", verbosity=0)
    assert city.pricing.distance_bands.count() == 2
