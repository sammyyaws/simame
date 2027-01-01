from django.dispatch import Signal

# Sent inside the transaction that marks a payment paid, with `order`.
# Payments do not know what an order does next; orders listen for this.
payment_received = Signal()
