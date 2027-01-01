# Payments

## Who is paid, and when

| Money | Paid by the customer | Reaches |
|---|---|---|
| Washing | After agreeing with the count | The laundry, less commission, straight from the payment company |
| Trip by the laundry's own rider | Together with the washing | The laundry, without commission |
| Trip by a Simame rider | When booking | Simame, which pays the rider through a payout |

Simame does not hold the laundry's share. It is split off when the customer pays.

## The split

`apps/payments/services.py` works out the laundry's part of each payment, in the smallest currency unit:

```
laundry's part = its share of the order
               − what it was already sent for this order
               − anything it owes Simame
```

The part is limited so that Simame's side always covers the payment fee. Whatever is held back for that reason is credited when the order completes.

With Paystack, the laundry is a subaccount. `transaction_charge` sets exactly how much Simame keeps, so the percentage saved on the subaccount is only a fallback.

A laundry chooses its account under Earnings. The owner gets a text message each time it changes.

A laundry without a payment account still works: Simame receives the whole payment, and the laundry is paid through a payout after the order completes.

## Refunds and debts

- Refunds always go back through the original payment.
- Simame sends the refund. If the laundry was already paid for that work, the amount becomes a debt.
- A debt is taken from the laundry's next payments automatically, and only once. The laundry sees it under Earnings.
- If a laundry stops taking orders, its debt has to be collected by hand.

## The ledger

Every movement is a balanced transaction in `LedgerTransaction` and `LedgerEntry`. Debits are positive and credits are negative, so each transaction adds up to zero. Entries are never edited.

A GH₵60 order with 15% commission and a 1.95% fee, in pesewas:

| Moment | cash | payment_fees | laundry_earnings | commission | customer_funds |
|---|---|---|---|---|---|
| Customer pays | +783 | +117 | +5100 | | −6000 |
| Order completes | | | −5100 | −900 | +6000 |

`laundry_earnings` is positive while a laundry has been paid for work in progress, and returns to zero when the order completes. What is left above zero is a debt.

`GET /admin/finance/` shows the totals and whether the books balance.

## Payment notifications

`POST /payments/webhook/` checks the signature, then asks the payment company about the payment itself. A notification is only a hint: amount, currency and reference come from that check. Repeated notifications change nothing. Payments whose notification never arrives are found by `run_due_tasks`.

## Another payment company

Subclass `PaymentProvider` in `integrations/payments/`, and point `PAYMENT_PROVIDER` at the new class. `sandbox.py` is the shortest example.
