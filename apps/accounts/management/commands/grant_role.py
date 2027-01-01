from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.fields import normalise_phone
from apps.accounts.models import RoleCode, User
from common.audit import record_audit


class Command(BaseCommand):
    help = "Give a phone number a role. Use it to create the first administrator."

    def add_arguments(self, parser):
        parser.add_argument("phone")
        parser.add_argument("role", choices=RoleCode.values)

    @transaction.atomic
    def handle(self, *args, phone, role, **options):
        try:
            phone = normalise_phone(phone)
        except ValueError as exc:
            raise CommandError(f"{phone} is {exc}.") from exc
        user = User.objects.filter(phone=phone).first() or User.objects.create_user(phone)
        before = {"roles": sorted(user.role_codes)}
        user.grant_role(role)
        record_audit(
            actor=None,
            action="user.role_granted",
            target=user,
            before=before,
            after={"roles": sorted(user.role_codes)},
        )
        self.stdout.write(self.style.SUCCESS(f"{phone} now has the role {role}."))
