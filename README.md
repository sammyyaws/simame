# Simame: API

Django REST Framework API for Simame. The web app is on the `main` branch.

## Run it with Docker

```sh
cp .env.example .env      # then change SECRET_KEY and POSTGRES_PASSWORD
docker compose up --build
```

The API runs at http://localhost:8000/api/v1/, with interactive docs at `/api/v1/docs/`. Migrations and starting data (Kumasi, services, garments) load by themselves.

Sign-in codes are printed in the log: `docker compose logs -f api`.

Create the first administrator:

```sh
docker compose exec api python manage.py grant_role 0201234567 super_administrator
docker compose exec api python manage.py grant_role 0201234567 administrator
```

A new city does not take orders. Switch on "Customers can order" under Cities and fees when it is ready.

## Guides

| Guide | Covers |
|---|---|
| [Order flow](docs/order-flow.md) | Every step of an order, who acts, and what happens when people disagree or do not answer |
| [Payments](docs/payments.md) | Who is paid what and when, splits, refunds, debts and the ledger |
| [API](docs/api.md) | Signing in, errors, money, photos, and how to extend the API |
| [Going live](docs/going-live.md) | Checklist, accounts, scheduled tasks and backups |

Every endpoint is described at `/api/v1/docs/` while `DEBUG=true`. A test fails if one is missing.

## Checks

The tests create their own database, so they need `DATABASE_URL` from the container:

```sh
docker compose exec api pytest
docker compose exec api ruff check .
```

## Structure

| Folder | Covers |
|---|---|
| `apps/accounts` | Phone sign-in, roles |
| `apps/locations` | Countries, regions, cities, delivery fees per city |
| `apps/catalogue` | Services, garments, branch prices, price history |
| `apps/partners` | Laundries, documents, approval, branches, hours, capacity |
| `apps/orders` | Quotes, orders, counting, price changes, tracking |
| `apps/logistics` | Delivery fees, riders, trip links, collection codes |
| `apps/payments` | Payments, refunds, ledger, commission, payouts |
| `apps/support` | Problem reports, reviews, text messages |
| `common` | Base models, audit log, errors, private files |
| `integrations` | Replaceable providers for SMS and payments |
| `seed` | Starting data, loaded by `seed_reference_data` |

- Business rules live in each app's `services.py`. Views check access and call them.
- Order statuses only change through `apps/orders/history.py`, which locks the order and records who did what.
- The ledger only adds entries, and every transaction adds up to zero. Corrections are new entries.
- Rules that depend on time (unpaid orders, reminders, completion, payouts) run in the `tasks` container, with `python manage.py run_due_tasks --forever`. Time limits are edited under Settings in the admin area.
- Everything that differs between environments is in `.env`; see `.env.example`.
- Cities, fees, services, garments and required documents are data, not code. Seeding never overwrites changes made by administrators.
- Money is stored in the currency's smallest unit, with a currency code.
