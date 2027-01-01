# Order flow

The customer's numbers are an estimate. Washing is paid after the laundry counts the clothes and the customer agrees.

```mermaid
stateDiagram-v2
    [*] --> awaiting_payment: Simame rider, trip paid first
    [*] --> confirmed: no trip to pay
    awaiting_payment --> confirmed: trip paid
    confirmed --> choosing_laundry: laundry refuses
    choosing_laundry --> confirmed: customer chooses another
    confirmed --> awaiting_approval: laundry counts
    awaiting_approval --> at_laundry: customer pays
    awaiting_approval --> recount: customer disagrees
    recount --> awaiting_approval: laundry counts again
    awaiting_approval --> disputed: still disagrees
    disputed --> awaiting_approval: Simame decides
    awaiting_approval --> ready: taken back unwashed
    at_laundry --> processing: washing starts
    processing --> ready: washed
    ready --> completed: clothes are back
    confirmed --> cancelled
    awaiting_payment --> cancelled
    choosing_laundry --> cancelled
```

## Booking

1. `POST /quotes/` prices the basket and holds a place at the laundry.
2. `POST /orders/` turns the quote into an order. Sending the same quote twice returns the same order.
3. Trips by a Simame rider are paid now, because the rider travels before anything is counted. Everything else is paid after counting.

Booking is free without a rider, so a customer can only have a few open bookings at a time.

## Counting and paying

The laundry adds a photo and counts every line with `POST /partner/orders/{id}/count/`. It can add items the customer did not list. The customer then has these choices:

| Choice | Endpoint under `/orders/{id}/` | Result |
|---|---|---|
| Agree | `pay/` | Washing can start once the payment arrives |
| Disagree | `recount/` | The laundry counts again with a new photo |
| Wash only some | `choose/` | Only those are charged; the rest comes back unwashed |
| Take everything back | `take-back/` | Nothing is charged for washing, only trips |

- After the allowed recounts, the order is `disputed`. An administrator checks the photos and sets the count with `POST /admin/orders/{id}/count/`. That count is final.
- When a rider brings the clothes, the rider's own count is shown next to the laundry's. The customer can confirm the rider's count at the door.
- A laundry can correct its count until washing starts. If it charged too much, the difference is refunded. If it charged too little, the customer has to agree again.
- Every count is kept in `OrderCount`. Administrators see how often each laundry's count is questioned.

## When nobody answers

These rules run in `run_due_tasks`. The limits are under Settings in the admin area.

| Waiting for | What happens |
|---|---|
| Trip payment | The order is cancelled |
| Customer to choose another laundry | Cancelled and refunded |
| Customer to check the count | A reminder halfway, then the clothes go back unwashed |
| Customer to accept a later, higher count | What was already paid for is washed |
| Laundry to count again | The order becomes `disputed` |
| Customer to drop off | A reminder on the day, then cancelled |
| Customer to collect | Reminders after 1, 3 and 7 days, then it is listed for an administrator |
| Customer to confirm the end | The order completes |

## Where the rules live

| File | Rules |
|---|---|
| `apps/orders/booking.py` | Open days, capacity, prices |
| `apps/orders/services.py` | Everything that changes an order |
| `apps/orders/tasks.py` | Time limits |
| `apps/orders/history.py` | Locking and recording every change |
| `apps/logistics/services.py` | Trips, riders, collection codes |
| `apps/support/claims.py` | Problem reports |
