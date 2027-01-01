from datetime import timedelta

import pytest
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import LoginCode, User
from integrations.sms.memory import MemorySmsProvider

from .conftest import API

pytestmark = pytest.mark.django_db
PHONE = "+233201234567"


def request_code(client):
    return client.post(f"{API}/auth/code/", {"phone": "020 123 4567"})


def verify(client, code):
    return client.post(f"{API}/auth/session/", {"phone": PHONE, "code": code})


def test_sign_in_creates_a_customer(last_code):
    client = APIClient()
    assert request_code(client).data["phone"] == PHONE
    response = verify(client, last_code())
    assert response.data["user"]["roles"] == ["customer"]
    assert client.get(f"{API}/auth/session/").data["user"]["phone"] == PHONE
    assert client.delete(f"{API}/auth/session/").status_code == 204
    assert client.get(f"{API}/auth/session/").data["user"] is None


def test_code_is_stored_hashed_and_works_once(last_code):
    client = APIClient()
    request_code(client)
    code = last_code()
    assert code not in LoginCode.objects.get().code_hash
    assert verify(client, code).status_code == 200
    assert verify(APIClient(), code).status_code == 409


def test_expired_code_is_refused(last_code):
    request_code(APIClient())
    LoginCode.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    assert verify(APIClient(), last_code()).data["error"]["code"] == "code_rejected"


def test_wrong_attempts_lock_the_code(last_code, settings):
    request_code(APIClient())
    code = last_code()
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(settings.LOGIN_CODE_MAX_ATTEMPTS):
        assert verify(APIClient(), wrong).status_code == 409
    assert verify(APIClient(), code).status_code == 409


def test_codes_cannot_be_requested_back_to_back():
    assert request_code(APIClient()).status_code == 200
    assert request_code(APIClient()).data["error"]["code"] == "code_just_sent"
    assert len(MemorySmsProvider.outbox) == 1


def test_sign_in_needs_a_csrf_token(last_code):
    client = APIClient(enforce_csrf_checks=True)
    request_code(client)
    assert verify(client, last_code()).status_code == 403


def test_user_cannot_give_themselves_a_role(sign_in):
    client = sign_in(PHONE)
    response = client.patch(
        f"{API}/me/", {"full_name": "Ama", "roles": ["administrator"]}, format="json"
    )
    assert response.data["full_name"] == "Ama"
    assert response.data["roles"] == ["customer"]


def test_grant_role_command():
    call_command("grant_role", "0201234567", "administrator", verbosity=0)
    assert User.objects.get(phone=PHONE).has_role("administrator")
