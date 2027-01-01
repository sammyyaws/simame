import logging
from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone

from common.audit import record_audit
from common.codes import hash_secret, random_digits, secret_matches
from common.exceptions import BusinessRuleError, ServiceUnavailableError
from integrations.sms import SmsDeliveryError, get_sms_provider

from .models import LoginCode, RoleCode, User

logger = logging.getLogger(__name__)
LOGIN_PURPOSE = "login-code"


def send_login_code(phone):
    """Text a new one-time code. Only the newest code for a number works."""
    lock = f"login-code:{phone}"
    if not cache.add(lock, True, timeout=settings.LOGIN_CODE_RESEND_SECONDS):
        raise BusinessRuleError(
            "A code was just sent. Wait a moment before asking for another.", "code_just_sent"
        )

    now = timezone.now()
    recent = LoginCode.objects.filter(phone=phone, created_at__gt=now - timedelta(hours=1))
    if recent.count() >= settings.LOGIN_CODE_MAX_PER_HOUR:
        raise BusinessRuleError(
            "Too many codes were requested for this number. Try again in an hour.",
            "too_many_codes",
        )

    code = random_digits(settings.LOGIN_CODE_LENGTH)
    LoginCode.objects.create(
        phone=phone,
        code_hash=hash_secret(LOGIN_PURPOSE, f"{phone}:{code}"),
        expires_at=now + timedelta(seconds=settings.LOGIN_CODE_TTL_SECONDS),
    )
    minutes = settings.LOGIN_CODE_TTL_SECONDS // 60
    message = (
        f"{code} is your {settings.SMS_SENDER_NAME} code. "
        f"It works for {minutes} minutes. Do not share it."
    )
    try:
        get_sms_provider().send(phone, message)
    except SmsDeliveryError as exc:
        logger.error("A sign-in code was not delivered: %s", exc)
        cache.delete(lock)
        raise ServiceUnavailableError("The code could not be sent. Try again.") from exc


def _use_code(phone, code):
    """Spend one attempt. Commits even when the code is wrong, so attempts always count."""
    with transaction.atomic():
        login_code = (
            LoginCode.objects.select_for_update()
            .filter(phone=phone)
            .order_by("-created_at")
            .first()
        )
        if (
            login_code is None
            or login_code.used_at
            or login_code.expires_at <= timezone.now()
            or login_code.attempts >= settings.LOGIN_CODE_MAX_ATTEMPTS
        ):
            return False
        login_code.attempts += 1
        matches = secret_matches(LOGIN_PURPOSE, f"{phone}:{code}", login_code.code_hash)
        if matches:
            login_code.used_at = timezone.now()
        login_code.save(update_fields=["attempts", "used_at", "updated_at"])
        return matches


def verify_login_code(phone, code):
    """Return the user for a correct code, creating the account on first sign-in."""
    if not _use_code(phone, code):
        raise BusinessRuleError(
            "That code is wrong or has expired. Check it or ask for a new one.", "code_rejected"
        )
    with transaction.atomic():
        user = User.objects.filter(phone=phone).first() or User.objects.create_user(phone)
    if not user.is_active:
        raise BusinessRuleError("This account is closed. Contact support.", "account_closed")
    return user


@transaction.atomic
def set_administrator(phone, is_administrator, *, actor):
    """Add someone to the admin team or take them out. Super administrators stay."""
    user = User.objects.filter(phone=phone).first()
    if user is None:
        if not is_administrator:
            return
        user = User.objects.create_user(phone)
    before = {"roles": sorted(user.role_codes)}
    if is_administrator:
        user.grant_role(RoleCode.ADMINISTRATOR)
    else:
        user.revoke_role(RoleCode.ADMINISTRATOR)
    record_audit(
        actor=actor,
        action="user.administrator_changed",
        target=user,
        before=before,
        after={"roles": sorted(user.role_codes)},
    )
