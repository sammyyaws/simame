# API

The address of every endpoint starts with `/api/v1/`. The full reference is at `/api/v1/docs/` while `API_DOCS_ENABLED` is on, and can be written to a file:

```sh
python manage.py spectacular --file schema.yml
```

## Areas

| Path | For | Access |
|---|---|---|
| `auth/`, `me/`, `addresses/` | Signing in, own details | Everyone; own data only |
| `countries/`, `catalogue/`, `branches/` | Cities, services, finding a laundry | Public |
| `quotes/`, `orders/`, `claims/` | Customers | Own orders only |
| `partner/` | Laundries | The owner's own laundry only |
| `trips/{token}/` | Riders | Whoever holds the secret link |
| `admin/` | Administrators | Administrator role |

## Signing in

1. `POST /auth/code/` with a phone number sends a code.
2. `POST /auth/session/` with the phone number and code starts a session cookie.

Requests that change something need the `X-CSRFToken` header, with the value of the `csrftoken` cookie.

## Errors

Every error has the same shape:

```json
{"error": {"code": "wrong_status", "message": "Words to show the person", "fields": {"phone": ["Enter a valid phone number."]}}}
```

| Status | Meaning |
|---|---|
| 400 | A field is missing or wrong; see `fields` |
| 403 | Not signed in, or not allowed |
| 404 | It does not exist, or it is not yours |
| 409 | A business rule does not allow it now; `code` says which |
| 429 | Too many tries |
| 503 | The SMS or payment company could not be reached |

## Conventions

- Money is a whole number in the currency's smallest unit, next to a currency code. `1999` with `GHS` is GH₵19.99.
- Times are in UTC. Dates such as `scheduled_date` are in the city's own calendar.
- Lists come in pages: `count`, `next`, `previous` and `results`. Use `page` and `page_size`.
- Photos are sent first, on their own, and then the step that needs them. A slow connection never loses a whole form.
- Links to private files stop working after a few minutes. Ask for the record again to get a new one.

## Adding an endpoint

1. Put the rule in the app's `services.py`, and lock the order with `lock_order` if it changes one.
2. Read the input with `self.read(SomeSerializer)`.
3. Describe it with `@extend_schema`. `tests/test_docs.py` fails if you forget.
