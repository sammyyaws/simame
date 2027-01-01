# Screens

Every address is defined in `src/config/routes.ts`. Pages in `src/app/` only choose which feature to show; the screens themselves are in `src/features/`.

## Customers

| Address | Screen | File |
|---|---|---|
| `/` | Home | `app/page.tsx`, `features/home/` |
| `/laundries` | Find a laundry | `features/booking/search.tsx` |
| `/laundries/[id]` | Choose clothes, trips and a day; see the estimate | `features/booking/booking-page.tsx` |
| `/orders`, `/orders/[id]` | Orders, tracking and the next step | `features/orders/customer-order.tsx` |
| `/pay/return` | Checks a payment after the payment page | `features/payments/pages.tsx` |
| `/pay/sandbox` | Pretend payment page, for testing only | `features/payments/pages.tsx` |

The order page shows one thing to do at a time. `NextStep` in `customer-order.tsx` chooses it from the order's status. Checking the count and paying is in `check-count.tsx`.

## Laundries

| Address | Screen | File |
|---|---|---|
| `/partner` | Registration, then the steps before approval | `features/partner/overview.tsx` |
| `/partner/orders/[id]` | Count, correct, wash, hand over | `features/partner/order-page.tsx` |
| `/partner/branches/[id]` | Details, hours and prices | `features/partner/branch-pages.tsx` |
| `/partner/earnings` | Payments received, debts, payment account | `features/partner/earnings.tsx` |

## Riders

`/trips/[token]` opens from a text message and needs no account. Everything is in `features/trips/trip-page.tsx`.

## Administrators

| Address | Screen |
|---|---|
| `/admin/orders` | Search orders, decide counts, cancel, release without a code |
| `/admin/dispatch` | Give trips to riders |
| `/admin/claims` | Problem reports |
| `/admin` | Approve and suspend laundries |
| `/admin/riders` | Riders and their documents |
| `/admin/money` | Payouts, refunds and totals |
| `/admin/cities`, `/admin/catalogue`, `/admin/settings` | Fees, services, time limits, commission, admin team |

The number next to a menu item is how many things are waiting there.
