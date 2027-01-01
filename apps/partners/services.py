from dataclasses import dataclass

from django.db import models, transaction
from django.utils import timezone

from apps.accounts.models import RoleCode
from common.audit import record_audit
from common.exceptions import BusinessRuleError

from .models import BranchCapacity, BranchHours, Document, DocumentType, Partner, PartnerStatus


class Decision(models.TextChoices):
    APPROVE = "approve", "Approve"
    REJECT = "reject", "Ask for changes"
    SUSPEND = "suspend", "Suspend"
    REINSTATE = "reinstate", "Reinstate"


@dataclass(frozen=True)
class Transition:
    from_status: str
    to_status: str
    needs_reason: bool = False


TRANSITIONS = {
    Decision.APPROVE: Transition(PartnerStatus.SUBMITTED, PartnerStatus.APPROVED),
    Decision.REJECT: Transition(PartnerStatus.SUBMITTED, PartnerStatus.REJECTED, True),
    Decision.SUSPEND: Transition(PartnerStatus.APPROVED, PartnerStatus.SUSPENDED, True),
    Decision.REINSTATE: Transition(PartnerStatus.SUSPENDED, PartnerStatus.APPROVED),
}


def available_decisions(partner):
    return [
        {"decision": decision.value, "needs_reason": transition.needs_reason}
        for decision, transition in TRANSITIONS.items()
        if transition.from_status == partner.status
    ]


def missing_steps(partner):
    """Codes for what is left to do before the application can be sent."""
    required = DocumentType.objects.filter(country=partner.country, is_required=True)
    branches = partner.branches.filter(is_active=True)
    checks = {
        "documents": not required.exclude(documents__partner=partner).exists(),
        "branches": branches.exists(),
        "schedule": branches.exists()
        and not branches.filter(
            models.Q(hours__isnull=True) | models.Q(daily_capacity__isnull=True)
        ).exists(),
        "payment_account": bool(partner.split_account),
        "prices": branches.exists() and not branches.filter(prices__isnull=True).exists(),
    }
    return [step for step, is_done in checks.items() if not is_done]


def _locked(partner):
    return Partner.objects.select_for_update().get(pk=partner.pk)


def ensure_editable(partner):
    if not partner.is_editable:
        raise BusinessRuleError(
            "These details are locked after you apply. Contact support to change them.",
            "partner_locked",
        )


def _set_status(partner, status, *, actor, action, reason="", **timestamps):
    before = {"status": partner.status, "reason": partner.status_reason}
    partner.status, partner.status_reason = status, reason
    for name, value in timestamps.items():
        setattr(partner, name, value)
    partner.save()
    record_audit(
        actor=actor,
        action=f"partner.{action}",
        target=partner,
        before=before,
        after={"status": status, "reason": reason},
    )
    return partner


@transaction.atomic
def submit_partner(partner, *, actor):
    partner = _locked(partner)
    if not partner.is_editable:
        raise BusinessRuleError("This application was already sent.", "already_submitted")
    if missing_steps(partner):
        raise BusinessRuleError("Finish every step before applying.", "application_incomplete")
    return _set_status(
        partner,
        PartnerStatus.SUBMITTED,
        actor=actor,
        action="submitted",
        submitted_at=timezone.now(),
    )


@transaction.atomic
def decide_partner(partner, decision, *, actor, reason=""):
    partner = _locked(partner)
    transition = TRANSITIONS[decision]
    if partner.status != transition.from_status:
        raise BusinessRuleError(
            "This laundry's status has changed. Reload the page.", "status_changed"
        )
    _set_status(
        partner,
        transition.to_status,
        actor=actor,
        action=decision,
        reason=reason,
        decided_at=timezone.now(),
    )
    if transition.to_status == PartnerStatus.APPROVED:
        partner.owner.grant_role(RoleCode.PARTNER)
    return partner


def delete_after_commit(stored):
    """Remove a replaced file, but only once the new one is safely saved."""
    storage, name = stored.storage, stored.name
    transaction.on_commit(lambda: storage.delete(name))


@transaction.atomic
def save_document(partner, *, type, file):
    """Keep one file per document type; the replaced file is removed from storage."""
    partner = _locked(partner)
    ensure_editable(partner)
    document = Document.objects.filter(partner=partner, type=type).first()
    if document:
        delete_after_commit(document.file)
    else:
        document = Document(partner=partner, type=type)
    document.file = file
    document.save()
    return document


@transaction.atomic
def save_branch_photo(branch, file):
    if branch.photo:
        delete_after_commit(branch.photo)
    branch.photo = file
    branch.save(update_fields=["photo", "updated_at"])


@transaction.atomic
def set_schedule(branch, *, daily_capacity, hours, special_days):
    """Replace the week, the usual capacity and every special day from today on."""
    type(branch).objects.select_for_update().get(pk=branch.pk)
    branch.daily_capacity = daily_capacity
    branch.save(update_fields=["daily_capacity", "updated_at"])
    branch.hours.all().delete()
    BranchHours.objects.bulk_create(BranchHours(branch=branch, **day) for day in hours)
    branch.upcoming_special_days.delete()
    BranchCapacity.objects.bulk_create(BranchCapacity(branch=branch, **day) for day in special_days)
