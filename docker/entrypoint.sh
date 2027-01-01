#!/bin/sh
# Prepares the database, then runs the command given to the container.
set -e

if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
    python manage.py migrate --noinput
    python manage.py seed_reference_data
fi

exec "$@"
