"""The simple timeline customers see, worked out from the order and its two handovers."""

from apps.logistics.models import Direction

from .models import OrderStatus


def timeline(order):
    """
    Return the steps in order. Each has a code, which the web app turns into words, and the time
    it happened or None.
    """
    inbound = order.handover(Direction.INBOUND)
    back = order.handover(Direction.RETURN)
    steps = [("confirmed", order.confirmed_at)]
    if inbound.is_self_service:
        steps.append(("waiting_drop_off", order.received_at or order.confirmed_at))
    else:
        steps += [
            ("rider_to_customer", inbound.started_at),
            ("to_laundry", inbound.in_transit_at),
        ]
    steps.append(("received", order.received_at))
    if not order.is_unwashed:
        steps += [("paid", order.agreed_at), ("washing", order.processing_at)]
    if back.is_self_service:
        steps += [("ready_for_collection", order.ready_at), ("collected", order.finished_at)]
    else:
        steps += [
            ("ready", order.ready_at),
            ("to_customer", back.in_transit_at),
            ("delivered", order.finished_at),
        ]
    if order.status == OrderStatus.CANCELLED:
        steps = [step for step in steps if step[1]]
        steps.append(("cancelled", order.updated_at))
    return [{"code": code, "at": at} for code, at in steps]
