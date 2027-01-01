"""The account where the payment company sends a laundry its share."""

import logging

from django.core.cache import cache
from django.db import transaction

from apps.partners.models import Partner
from apps.support.notifications import notify
from common.audit import record_audit
from common.exceptions import BusinessRuleError, ServiceUnavailableError
from integrations.payments import PaymentProviderError, get_payment_provider

from .models import CommissionRule

logger = logging.getLogger(__name__)
NETWORKS_CACHE_SECONDS = 60 * 60 * 24
SHOWN_DIGITS = 4


def payout_networks(currency):
    provider = get_payment_provider()
    key = f"payout-networks:{provider.name}:{currency}"
    if (networks := cache.get(key)) is None:
        try:
            networks = provider.networks(currency)
        except PaymentProviderError as exc:
            raise ServiceUnavailableError("The list of banks could not be loaded.") from exc
        cache.set(key, networks, NETWORKS_CACHE_SECONDS)
    return networks


def save_payment_account(partner, *, network, number, name, actor):
    """Register the account, and tell the owner by SMS in case it was not them."""
    networks = {item.code: item.name for item in payout_networks(partner.country.currency)}
    if network not in networks:
        raise BusinessRuleError("Choose a network or bank from the list.", "unknown_network")
    provider = get_payment_provider()
    existing = partner.split_account if partner.split_provider == provider.name else ""
    default = CommissionRule.objects.get(city=None, partner=None)
    try:
        account = provider.save_split_account(
            existing=existing,
            name=partner.name,
            network_code=network,
            number=number,
            platform_percent=default.rate,
        )
    except PaymentProviderError as exc:
        logger.warning("Payment account for %s was refused: %s", partner.pk, exc)
        raise BusinessRuleError(
            "This account was not accepted. Check the network, number and name.",
            "account_refused",
        ) from exc
    with transaction.atomic():
        partner = Partner.objects.select_for_update().get(pk=partner.pk)
        before = {"network": partner.payout_network, "number": partner.payout_number}
        partner.payout_network, partner.payout_number = networks[network], number
        partner.payout_name = name
        partner.split_account, partner.split_provider = account, provider.name
        partner.save()
        record_audit(
            actor=actor,
            action="partner.payment_account",
            target=partner,
            before=before,
            after={"network": networks[network], "number": number},
        )
        notify(
            "payment_account",
            partner.owner.phone,
            network=networks[network],
            digits=number[-SHOWN_DIGITS:],
        )
    return partner
