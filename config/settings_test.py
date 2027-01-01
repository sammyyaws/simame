"""Settings for the automated tests: self-contained apart from the database."""

import os
import tempfile

os.environ.setdefault("SECRET_KEY", "test-only-key-that-is-long-enough-for-signing")
os.environ.setdefault("DATABASE_URL", "postgres://simame:simame@localhost:5432/simame")
os.environ["FRONTEND_URL"] = "https://simame.test"
os.environ["CACHE_URL"] = "locmemcache://"

from .settings import *  # noqa: E402, F403

DEBUG = False
ALLOWED_HOSTS = ["testserver"]
SECURE_SSL_REDIRECT = False
REST_FRAMEWORK["TEST_REQUEST_DEFAULT_FORMAT"] = "json"  # noqa: F405
PAYMENT_PROVIDER = "integrations.payments.sandbox.SandboxPaymentProvider"
SMS_PROVIDER = "integrations.sms.memory.MemorySmsProvider"
STORAGES["default"]["OPTIONS"]["location"] = tempfile.mkdtemp(prefix="simame-test-")  # noqa: F405
