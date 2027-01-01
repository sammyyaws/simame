from unittest import mock

import pytest
import requests
from django.core.management import CommandError, call_command
from rest_framework.test import APIClient

from integrations.checks import providers_are_real
from integrations.sms import SmsDeliveryError, get_sms_provider

from .conftest import API

PHONE = "+233201234567"


@pytest.fixture(autouse=True)
def sailup(settings):
    settings.SMS_PROVIDER = "integrations.sms.sailup.SailupSmsProvider"
    settings.SAILUP_API_KEY = "sailup_test"
    settings.SAILUP_SENDER_ID = "Simame"


@pytest.fixture
def post():
    with mock.patch("integrations.sms.sailup.requests.post") as fake:
        fake.return_value = answer(202, '{"count": 1, "messages": [{"status": "queued"}]}')
        yield fake


def answer(status, text):
    response = requests.Response()
    response.status_code, response._content = status, text.encode()
    return response


def test_the_request_matches_the_sailup_docs(post):
    get_sms_provider().send(PHONE, "Hello")
    (url,), sent = post.call_args
    assert url == "https://api.sailup.io/v1/sms/"
    assert sent["headers"] == {"Authorization": "Bearer sailup_test"}
    assert sent["json"] == {"from": "Simame", "to": [PHONE], "body": "Hello"}


@pytest.mark.parametrize(
    ("status", "text"),
    [
        (401, "{}"),
        (402, '{"code": "insufficient_balance"}'),
        (202, '{"messages": [{"status": "failed"}]}'),
        (202, '{"messages": []}'),
        (200, "<html>"),
    ],
)
def test_messages_that_were_not_sent(post, status, text):
    post.return_value = answer(status, text)
    with pytest.raises(SmsDeliveryError):
        get_sms_provider().send(PHONE, "Hello")


@pytest.mark.django_db
def test_sign_in_says_so_when_sailup_is_down(post):
    post.side_effect = requests.ConnectionError
    response = APIClient().post(f"{API}/auth/code/", {"phone": PHONE})
    assert response.status_code == 503
    post.side_effect = None
    assert APIClient().post(f"{API}/auth/code/", {"phone": PHONE}).status_code == 200


def test_a_missing_key_is_found_before_going_live(settings):
    settings.SAILUP_API_KEY = ""
    assert "integrations.E003" in [problem.id for problem in providers_are_real(None)]


def test_the_test_command(post):
    call_command("send_test_sms", "020 123 4567", verbosity=0)
    assert post.call_args.kwargs["json"]["to"] == [PHONE]
    post.return_value = answer(401, "bad key")
    with pytest.raises(CommandError, match="401 bad key"):
        call_command("send_test_sms", PHONE)
