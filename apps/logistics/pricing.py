from dataclasses import dataclass
from decimal import Decimal

from apps.orders.models import HandoverMethod
from common.geo import straight_line_km


@dataclass(frozen=True)
class TripPrice:
    distance_km: Decimal
    fee: int


def price_trip(branch, method, latitude, longitude):
    """The fee for one trip, or None when the place is too far away."""
    pricing = branch.city.pricing
    straight = straight_line_km(branch.latitude, branch.longitude, latitude, longitude)
    distance = (Decimal(str(straight)) * pricing.road_factor).quantize(Decimal("0.01"))
    band = next((b for b in pricing.distance_bands.all() if distance <= b.up_to_km), None)
    if band is None or distance > pricing.max_distance_km:
        return None
    own_fee = branch.partner_delivery_fee
    if method == HandoverMethod.PARTNER_RIDER and own_fee is not None:
        return TripPrice(distance, own_fee)
    return TripPrice(distance, band.fee)


def offered_methods(branch):
    options = {
        HandoverMethod.SELF_SERVICE: branch.offers_self_service,
        HandoverMethod.PARTNER_RIDER: branch.offers_partner_rider,
        HandoverMethod.SIMAME_RIDER: branch.offers_simame_rider,
    }
    return [method.value for method, is_offered in options.items() if is_offered]
