from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.fields import normalise_phone
from integrations.sms import SmsDeliveryError, get_sms_provider


class Command(BaseCommand):
    help = "Send one text message, to check the SMS settings."

    def add_arguments(self, parser):
        parser.add_argument("phone")

    def handle(self, *args, phone, **options):
        try:
            phone = normalise_phone(phone)
            get_sms_provider().send(phone, f"{settings.SMS_SENDER_NAME}: text messages work.")
        except (ValueError, SmsDeliveryError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(self.style.SUCCESS(f"Handed to {settings.SMS_PROVIDER} for {phone}."))
