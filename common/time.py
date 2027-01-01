from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.utils import timezone


def hours_from_now(hours):
    return timezone.now() + timedelta(hours=hours)


def minutes_from_now(minutes):
    return timezone.now() + timedelta(minutes=minutes)


def hours_ago(hours):
    return timezone.now() - timedelta(hours=hours)


def local_now(zone):
    return datetime.now(ZoneInfo(zone))


def local_datetime(date, at: time, zone):
    """The moment a date and wall-clock time happen in a time zone."""
    return datetime.combine(date, at, tzinfo=ZoneInfo(zone))
