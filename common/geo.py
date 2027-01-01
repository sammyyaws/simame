from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_KM = 6371.0088


def straight_line_km(lat1, lng1, lat2, lng2):
    """Great-circle distance between two points, in kilometres."""
    lat1, lng1, lat2, lng2 = (radians(float(value)) for value in (lat1, lng1, lat2, lng2))
    half = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lng2 - lng1) / 2) ** 2
    return 2 * EARTH_RADIUS_KM * asin(sqrt(half))
