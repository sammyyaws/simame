from django.db.models import Q

from common.exceptions import ServiceUnavailableError

from .models import CommissionRule


def laundry_rate(branch):
    """The most specific rule: this laundry, then its city, then the default."""
    rules = CommissionRule.objects.filter(
        Q(partner=branch.partner) | Q(city=branch.city) | Q(partner=None, city=None)
    )
    rule = min(rules, key=lambda r: (r.partner_id is None, r.city_id is None), default=None)
    if rule is None:
        raise ServiceUnavailableError("The commission is not set up yet.")
    return rule.rate
