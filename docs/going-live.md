# Going live

## Accounts

- [ ] **Sailup:** register the sender ID and wait until it is active. Set `SMS_PROVIDER`, `SAILUP_API_KEY` and `SAILUP_SENDER_ID`. Check with `python manage.py send_test_sms 0201234567`. Nobody can sign in when the balance is empty.
- [ ] **Paystack:** set `PAYMENT_PROVIDER` to `integrations.payments.paystack.PaystackPaymentProvider`, with `PAYSTACK_SECRET_KEY` and `PAYSTACK_WEBHOOK_SECRET`. Set the webhook address to `https://<your site>/api/v1/payments/webhook/`.

Try the whole flow with Paystack's test keys first. Ask Paystack to confirm:

- [ ] Laundries can be paid to mobile money numbers.
- [ ] Who covers a refund after a payment was split.
- [ ] Your fee, and set `PAYMENT_FEE_PERCENT` to match.

## Settings

- [ ] `DEBUG=false`, a new `SECRET_KEY`, and your own `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` and `FRONTEND_URL`.
- [ ] The production block in `.env.example`.
- [ ] `python manage.py check --deploy` reports no errors.

## Running

- [ ] Build the image without development tools: `docker build -t simame-api .`
- [ ] Run `python manage.py run_due_tasks --forever` in one more container. Without it, nothing expires, reminds or completes.
- [ ] Use Redis for `CACHE_URL`, so every container shares it.
- [ ] Back up the database and `PRIVATE_MEDIA_ROOT` every day, and try restoring them once.

## In the admin area

- [ ] Delivery fees, express charge and the most you pay for a problem, for each city.
- [ ] The commission and the time limits, under Settings.
- [ ] Switch on "Customers can order" for the city last.

## Outside the app

- [ ] Register with the Data Protection Commission.
- [ ] Have a lawyer review the customer terms, and the laundry and rider agreements. The laundry agreement must allow debts to be taken from later payments.
