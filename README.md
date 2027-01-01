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

## Before going live

- For Sailup, register a sender ID in the Sailup project and wait until it is active. Then set `SMS_PROVIDER` to `integrations.sms.sailup.SailupSmsProvider` and fill in `SAILUP_API_KEY` and `SAILUP_SENDER_ID`. Check it with `python manage.py send_test_sms 0201234567`. Sailup covers Ghana; for another country, subclass `SmsProvider` in `integrations/sms/`.
- For Paystack, set `PAYMENT_PROVIDER` to `integrations.payments.paystack.PaystackPaymentProvider` and add `PAYSTACK_SECRET_KEY` and `PAYSTACK_WEBHOOK_SECRET`. In the Paystack dashboard, set the webhook address to `https://<your site>/api/v1/payments/webhook/`.
- Run `run_due_tasks --forever` next to the API, and use Redis for `CACHE_URL`.
- Payouts are prepared by the app and sent by a person, who then enters the transfer reference.
- Set `DEBUG=false`, a new `SECRET_KEY`, and the production block in `.env.example`.
- Run `python manage.py check --deploy`.
- Keep `PRIVATE_MEDIA_ROOT` on storage that is backed up.
