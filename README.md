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
docker compose exec api python manage.py grant_role 0201234567 administrator
```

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
| `common` | Base models, audit log, errors, private files |
| `integrations` | Replaceable providers, such as SMS |
| `seed` | Starting data, loaded by `seed_reference_data` |

- Business rules live in each app's `services.py`. Views check access and call them.
- Everything that differs between environments is in `.env`; see `.env.example`.
- Cities, fees, services, garments and required documents are data, not code. Seeding never overwrites changes made by administrators.
- Money is stored in the currency's smallest unit, with a currency code.

## Before going live

- Add an SMS adapter: subclass `SmsProvider` in `integrations/sms/` and set `SMS_PROVIDER` to it.
- Set `DEBUG=false`, a new `SECRET_KEY`, and the production block in `.env.example`.
- Run `python manage.py check --deploy`.
- Keep `PRIVATE_MEDIA_ROOT` on storage that is backed up.
