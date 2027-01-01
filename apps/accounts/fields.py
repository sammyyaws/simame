import phonenumbers
from django.conf import settings
from rest_framework import serializers


def normalise_phone(value):
    """Return an E.164 number, or raise ValueError. Local numbers use the default region."""
    try:
        parsed = phonenumbers.parse(value, settings.DEFAULT_PHONE_REGION)
    except phonenumbers.NumberParseException as exc:
        raise ValueError("not a phone number") from exc
    if not phonenumbers.is_valid_number(parsed):
        raise ValueError("not a valid phone number")
    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)


class PhoneField(serializers.CharField):
    default_error_messages = {"invalid_phone": "Enter a valid phone number."}

    def to_internal_value(self, data):
        try:
            return normalise_phone(super().to_internal_value(data))
        except ValueError:
            self.fail("invalid_phone")
