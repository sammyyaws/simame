import re
from decimal import Decimal

import pytest
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.accounts.models import RoleCode, User
from apps.catalogue.models import GarmentType, Service
from apps.locations.models import City
from integrations.sms.memory import MemorySmsProvider

API = "/api/v1"


@pytest.fixture(autouse=True)
def clean_state():
    cache.clear()
    MemorySmsProvider.outbox.clear()


@pytest.fixture
def reference_data(db):
    call_command("seed_reference_data", verbosity=0)


@pytest.fixture
def city(reference_data):
    return City.objects.get(slug="kumasi")


@pytest.fixture
def sign_in(db):
    """Return an API client signed in as a (new) user."""

    def _sign_in(phone="+233201234567", *roles):
        user = User.objects.filter(phone=phone).first() or User.objects.create_user(phone)
        for role in roles:
            user.grant_role(role)
        client = APIClient()
        client.force_login(user)
        client.user = user
        return client

    return _sign_in


@pytest.fixture
def admin(sign_in):
    return sign_in("+233209999999", RoleCode.ADMINISTRATOR)


@pytest.fixture
def last_code():
    return lambda: re.search(r"\d{6}", MemorySmsProvider.outbox[-1][1]).group()


@pytest.fixture
def pdf():
    return lambda: SimpleUploadedFile("id.pdf", b"%PDF-1.7 test", content_type="application/pdf")


@pytest.fixture
def branch_data(city):
    return {
        "name": "Ayeduase branch",
        "phone": "0201234567",
        "city": str(city.pk),
        "address": "Ayeduase Road",
        "landmark": "Opposite the school",
        "latitude": "6.675000",
        "longitude": "-1.565000",
    }


@pytest.fixture
def register(city, branch_data, pdf):
    """Take a client from nothing to a complete application; returns the branch id."""

    def _register(client, name="Adom Laundry"):
        country = city.region.country
        profile = {"name": name, "phone": "0201234567", "country": str(country.pk)}
        assert client.post(f"{API}/partner/profile/", profile).status_code == 201
        for document_type in country.document_types.filter(is_required=True):
            data = {"type": str(document_type.pk), "file": pdf()}
            response = client.post(f"{API}/partner/documents/", data, format="multipart")
            assert response.status_code == 200, response.data
        branch = client.post(f"{API}/partner/branches/", branch_data).data["id"]
        schedule = {
            "daily_capacity": 20,
            "hours": [{"weekday": 0, "opens_at": "08:00", "closes_at": "18:00"}],
            "special_days": [],
        }
        url = f"{API}/partner/branches/{branch}"
        assert client.put(f"{url}/schedule/", schedule, format="json").status_code == 200
        account = {"network": "TEST1", "number": "0241234567", "name": name}
        response = client.post(f"{API}/partner/payment-account/", account)
        assert response.status_code == 200, response.data
        prices = {"prices": [price(500)]}
        assert client.put(f"{url}/prices/", prices, format="json").status_code == 200
        return branch

    return _register


def price(amount, garment="shirt", service="wash-and-fold"):
    return {
        "service": str(Service.objects.get(slug=service).pk),
        "garment_type": str(GarmentType.objects.get(slug=garment).pk),
        "amount": amount,
    }


def pricing(**changes):
    return {
        "road_factor": "1.30",
        "max_distance_km": "5.00",
        "minimum_order": 0,
        "express_charge": 0,
        "rider_commission_rate": Decimal(0),
        "distance_bands": [{"up_to_km": "2.00", "fee": 500}, {"up_to_km": "5.00", "fee": 900}],
        **changes,
    }
