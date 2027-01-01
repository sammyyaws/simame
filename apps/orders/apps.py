from django.apps import AppConfig


class OrdersConfig(AppConfig):
    name = "apps.orders"

    def ready(self):
        from apps.payments.signals import payment_received

        from .services import on_payment_received

        payment_received.connect(on_payment_received, dispatch_uid="orders.payment")
