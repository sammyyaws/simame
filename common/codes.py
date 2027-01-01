"""One-time codes and links. Only hashes are stored."""

import secrets

from django.utils.crypto import constant_time_compare, salted_hmac

# No 0/O, 1/I/L: these are read aloud at a counter.
READABLE = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"


def random_digits(length):
    return "".join(secrets.choice("0123456789") for _ in range(length))


def random_readable(length):
    return "".join(secrets.choice(READABLE) for _ in range(length))


def hash_secret(purpose, value):
    return salted_hmac(f"simame.{purpose}", value, algorithm="sha256").hexdigest()


def secret_matches(purpose, value, stored_hash):
    return constant_time_compare(stored_hash, hash_secret(purpose, value))
