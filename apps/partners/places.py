from django.urls import reverse

from common.links import map_link


def place_details(branch):
    """What someone needs to find a laundry."""
    return {
        "id": str(branch.pk),
        "name": branch.name,
        "address": branch.address,
        "landmark": branch.landmark,
        "city": branch.city.name,
        "timezone": branch.city.timezone,
        "phone": branch.phone,
        "latitude": str(branch.latitude),
        "longitude": str(branch.longitude),
        "map_link": map_link(branch.latitude, branch.longitude),
        "photo": reverse("branch-photo", args=[branch.pk]) if branch.photo else None,
        "hours": [
            {
                "weekday": day.weekday,
                "opens_at": f"{day.opens_at:%H:%M}",
                "closes_at": f"{day.closes_at:%H:%M}",
            }
            for day in branch.hours.all()
        ],
    }
