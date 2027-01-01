# Simame: web app

Simame ("wash for me" in Twi) lets customers choose a laundry, pay online and follow their clothes until they get them back.

| Branch | Contains |
|---|---|
| `main` | This web app: Next.js, TypeScript, Tailwind CSS |
| `backend` | The API: Django REST Framework, PostgreSQL, Redis, Docker |

## Run it

Start the API first (see the README on the `backend` branch), then:

```sh
cp .env.example .env.local
npm install
npm run dev
```

Open http://localhost:3000. With the default settings, sign-in codes appear in the API log.

## Who uses what

| Address | For |
|---|---|
| `/laundries`, `/orders` | Customers: find a laundry, order, pay, track, report a problem, review |
| `/partner` | Laundries: orders, branches, prices, earnings |
| `/trips/<secret>` | Riders: one trip, opened from an SMS link, without an account |
| `/admin` | Administrators: orders, trips, problem reports, riders, payouts, cities, settings |
| `/pay/sandbox` | Test payments, until the API is set to a real payment company |

The map in location forms uses the tiles in `NEXT_PUBLIC_MAP_TILES`. The public OpenStreetMap server suits testing and light use; choose a tile provider before the site gets busy.

## Guides

| Guide | Covers |
|---|---|
| [Screens](docs/screens.md) | Every page, who uses it, and the file behind it |
| [Design and text](docs/design.md) | Colours, light and dark mode, components, languages |
| [Working on the code](docs/code.md) | How data, forms and actions work, with examples |

How orders and payments work is explained on the `backend` branch, in `docs/`.

## Checks

```sh
npm run typecheck
npm run lint
npm test
npm run build
```

`API_URL` is read when the app is built, so build again after changing it.

## Where things live

| To change | Edit |
|---|---|
| Any colour, in light or dark mode | `src/app/globals.css` |
| Any text on screen | `src/content/en/` |
| Page addresses and API paths | `src/config/` |
| Buttons, lists, alerts | `src/components/ui/` |
| Form inputs and form behaviour | `src/components/forms/` |
| One area of the product | `src/features/<area>/` |

- Colours are named by purpose (`bg-surface`, `text-primary`). Tailwind's own palette is removed, so a colour that is not in `globals.css` does not work.
- Forms use `AppForm`, which also places the API's error messages next to the right fields.
- API data lives in React Query, in each feature's `api.ts`. Redux holds app-wide interface state only.
- Money travels in the currency's smallest unit. Convert it only with `src/lib/money.ts`.
