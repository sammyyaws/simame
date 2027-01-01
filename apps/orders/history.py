"""The only place order statuses change, so every change is recorded."""

from .models import Order, OrderEvent

SYSTEM = "Simame"


def lock_order(pk):
    """Every change to an order starts here, so two changes can never overlap."""
    return (
        Order.objects.select_for_update(of=("self",))
        .select_related("branch__partner", "branch__city__region__country", "customer")
        .get(pk=pk)
    )


def record_event(order, record, old, new, *, actor=None, label="", note=""):
    return OrderEvent.objects.create(
        order=order,
        record=record,
        old_status=old,
        new_status=new,
        actor=actor,
        actor_label=label or (str(actor) if actor else SYSTEM),
        note=note,
    )


def set_status(order, status, *, actor=None, note="", **fields):
    old = order.status
    order.status = status
    for name, value in fields.items():
        setattr(order, name, value)
    order.save()
    record_event(order, "order", old, status, actor=actor, note=note)


def set_handover_status(handover, status, *, actor=None, label="", note="", **fields):
    old = handover.status
    handover.status = status
    for name, value in fields.items():
        setattr(handover, name, value)
    handover.save()
    record_event(
        handover.order, handover.direction, old, status, actor=actor, label=label, note=note
    )


def recalculate(order):
    """Work out the total again from what is billed and the trips that are charged."""
    order.items_total = sum(i.billed_quantity * i.unit_amount for i in order.items.all())
    order.delivery_total = sum(h.charged for h in order.handovers.all())
    order.total = order.items_total + order.express_charge + order.delivery_total
    order.save(update_fields=["items_total", "delivery_total", "total", "updated_at"])
