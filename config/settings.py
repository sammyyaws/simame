"""
One settings file for every environment. Anything that can differ between a laptop,
a test server and production is read from the environment; see `.env.example`.
"""

from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")

# --- Core ---------------------------------------------------------------------

DEBUG = env.bool("DEBUG", default=False)
SECRET_KEY = env("SECRET_KEY")
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=[])
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "accounts.User"

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "rest_framework",
    "django_filters",
    "drf_spectacular",
    "common",
    "integrations",
    "apps.accounts",
    "apps.locations",
    "apps.catalogue",
    "apps.partners",
    "apps.orders",
    "apps.logistics",
    "apps.payments",
    "apps.support",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
    }
]

# --- Data stores --------------------------------------------------------------

DATABASES = {"default": env.db("DATABASE_URL")}
DATABASES["default"]["CONN_MAX_AGE"] = env.int("DATABASE_CONN_MAX_AGE", default=60)
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True

CACHES = {"default": env.cache("CACHE_URL")}

# Identity documents are never given a public URL; they are only served through
# short-lived signed links (see common/private_files.py).
PRIVATE_MEDIA_ROOT = env("PRIVATE_MEDIA_ROOT", default=str(BASE_DIR / "private_media"))

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
        "OPTIONS": {"location": PRIVATE_MEDIA_ROOT, "base_url": None},
    },
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

# --- Language and time ----------------------------------------------------------

LANGUAGE_CODE = env("LANGUAGE_CODE", default="en")
TIME_ZONE = "UTC"  # Stored in UTC, shown in each city's own time zone.
USE_I18N = True
USE_TZ = True

# --- Sessions and transport security --------------------------------------------

SESSION_COOKIE_AGE = env.int("SESSION_AGE_SECONDS", default=60 * 60 * 24 * 30)
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = env.bool("SECURE_COOKIES", default=not DEBUG)
SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=False)
SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=0)
if env.bool("TRUST_PROXY_SSL_HEADER", default=False):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# --- API --------------------------------------------------------------------------

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    # JSON only: form posts would read a missing checkbox as "false". Uploads opt in per view.
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_FILTER_BACKENDS": ["django_filters.rest_framework.DjangoFilterBackend"],
    "DEFAULT_PAGINATION_CLASS": "common.pagination.StandardPagination",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_RATES": {
        "login_code": env("THROTTLE_LOGIN_CODE", default="20/hour"),
        "login_verify": env("THROTTLE_LOGIN_VERIFY", default="60/hour"),
        "trip": env("THROTTLE_TRIP", default="300/hour"),
    },
    "EXCEPTION_HANDLER": "common.exceptions.exception_handler",
    "NUM_PROXIES": env.int("NUM_PROXIES", default=1),
}
API_PAGE_SIZE = env.int("API_PAGE_SIZE", default=20)
API_MAX_PAGE_SIZE = env.int("API_MAX_PAGE_SIZE", default=100)

SPECTACULAR_SETTINGS = {
    "TITLE": "Simame API",
    "DESCRIPTION": "Customers, laundries, riders and administrators. Guides are in docs/.",
    "VERSION": "1.0.0",
    "ENUM_NAME_OVERRIDES": {
        "PartnerStatusEnum": "apps.partners.models.PartnerStatus",
        "OrderStatusEnum": "apps.orders.models.OrderStatus",
        "HandoverStatusEnum": "apps.logistics.models.HandoverStatus",
        "RiderStatusEnum": "apps.logistics.models.RiderStatus",
        "TripStatusEnum": "apps.logistics.models.TripStatus",
        "PaymentStatusEnum": "apps.payments.models.PaymentStatus",
        "RefundStatusEnum": "apps.payments.models.RefundStatus",
        "RefundKindEnum": "apps.payments.models.RefundKind",
        "PayoutStatusEnum": "apps.payments.models.PayoutStatus",
        "ClaimStatusEnum": "apps.support.models.ClaimStatus",
        "ClaimKindEnum": "apps.support.models.ClaimKind",
    },
}
API_DOCS_ENABLED = env.bool("API_DOCS_ENABLED", default=DEBUG)

# --- Sign-in codes ------------------------------------------------------------------

LOGIN_CODE_LENGTH = env.int("LOGIN_CODE_LENGTH", default=6)
LOGIN_CODE_TTL_SECONDS = env.int("LOGIN_CODE_TTL_SECONDS", default=600)
LOGIN_CODE_MAX_ATTEMPTS = env.int("LOGIN_CODE_MAX_ATTEMPTS", default=5)
LOGIN_CODE_RESEND_SECONDS = env.int("LOGIN_CODE_RESEND_SECONDS", default=60)
LOGIN_CODE_MAX_PER_HOUR = env.int("LOGIN_CODE_MAX_PER_HOUR", default=5)
DEFAULT_PHONE_REGION = env("DEFAULT_PHONE_REGION", default="GH")

# --- Providers (swap by changing the dotted path) --------------------------------------

SMS_PROVIDER = env("SMS_PROVIDER", default="integrations.sms.console.ConsoleSmsProvider")
SMS_SENDER_NAME = env("SMS_SENDER_NAME", default="Simame")
SMS_TIMEOUT_SECONDS = env.int("SMS_TIMEOUT_SECONDS", default=10)
SAILUP_URL = env("SAILUP_URL", default="https://api.sailup.io/v1")
SAILUP_API_KEY = env("SAILUP_API_KEY", default="")
SAILUP_SENDER_ID = env("SAILUP_SENDER_ID", default=SMS_SENDER_NAME)

# Payments: "sandbox" takes no real money and is for development only.
PAYMENT_PROVIDER = env(
    "PAYMENT_PROVIDER", default="integrations.payments.sandbox.SandboxPaymentProvider"
)
PAYMENT_TIMEOUT_SECONDS = env.int("PAYMENT_TIMEOUT_SECONDS", default=20)
# Payment companies need an email; this domain is used for customers who gave none.
PAYMENT_EMAIL_DOMAIN = env("PAYMENT_EMAIL_DOMAIN", default="customers.invalid")
PAYSTACK_URL = env("PAYSTACK_URL", default="https://api.paystack.co")
PAYSTACK_SECRET_KEY = env("PAYSTACK_SECRET_KEY", default="")
PAYSTACK_WEBHOOK_SECRET = env("PAYSTACK_WEBHOOK_SECRET", default="")
# Kept back from a laundry's share when the commission is too small to cover the fee.
PAYMENT_FEE_PERCENT = env.float("PAYMENT_FEE_PERCENT", default=1.95)

# --- Orders ---------------------------------------------------------------------------

FRONTEND_URL = env("FRONTEND_URL")
MAP_LINK = env(
    "MAP_LINK", default="https://www.google.com/maps/dir/?api=1&destination={latitude},{longitude}"
)
ORDER_CODE_LENGTH = env.int("ORDER_CODE_LENGTH", default=6)
COLLECTION_CODE_LENGTH = env.int("COLLECTION_CODE_LENGTH", default=6)
COLLECTION_CODE_MAX_ATTEMPTS = env.int("COLLECTION_CODE_MAX_ATTEMPTS", default=5)
# Days after "ready" when an uncollected order gets a reminder; the last one also flags it.
UNCOLLECTED_REMINDER_DAYS = env.list("UNCOLLECTED_REMINDER_DAYS", cast=int, default=[1, 3, 7])
SMS_MAX_ATTEMPTS = env.int("SMS_MAX_ATTEMPTS", default=3)
DUE_TASKS_SECONDS = env.int("DUE_TASKS_SECONDS", default=60)

# --- Private files -----------------------------------------------------------------------

PRIVATE_FILE_LINK_SECONDS = env.int("PRIVATE_FILE_LINK_SECONDS", default=300)
UPLOAD_MAX_BYTES = env.int("UPLOAD_MAX_BYTES", default=5 * 1024 * 1024)

# --- Logging ------------------------------------------------------------------------------

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", default="INFO")},
}
