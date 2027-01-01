"""Addresses in the web app that the API sends to people."""

from django.conf import settings


def _link(path):
    return f"{settings.FRONTEND_URL.rstrip('/')}{path}"


def order_link(order):
    return _link(f"/orders/{order.pk}")


def trip_link(token):
    return _link(f"/trips/{token}")


def payment_return_link():
    return _link("/pay/return")


def sandbox_payment_link(reference):
    return _link(f"/pay/sandbox?reference={reference}")


def map_link(latitude, longitude):
    return settings.MAP_LINK.format(latitude=latitude, longitude=longitude)
