from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from housekeeping.models import CleaningTask
from inventory.models import Room
from stays.models import Reservation
from stays.reservation_service import ledger
from .models import Invoice, InvoiceLine, Payment, Service, ServiceOrder


def require(condition, message):
    if not condition:
        raise ValidationError(message)


@transaction.atomic
def process(stay, actor, action, data):
    # Inventory updates and booking edits lock rooms before reservations too.
    room = Room.objects.select_for_update().get(pk=stay.room_id)
    current = Reservation.objects.select_for_update().get(pk=stay.pk)
    require(current.room_id == room.pk, "The room changed. Reload the reservation.")
    if action == "check-in":
        require(current.status == "Confirmed", "Only confirmed bookings can check in.")
        require(current.arrival <= timezone.localdate() < current.departure, "Outside the arrival window.")
        require(room.status == "Available", "The room is not ready.")
        current.status = "Checked-in"
        current.checked_in_at = timezone.now()
        current.save(update_fields=["status", "checked_in_at"])
        room.status = "Occupied"
        room.save(update_fields=["status"])
        return

    require(current.status == "Checked-in" and room.status == "Occupied", "No active stay.")
    paid, extras = ledger(current)
    total = current.room_total + extras
    if action in ("service", "payment"):
        common = dict(reservation=current, actor=actor, request_key=data["request_key"])
        if action == "service":
            item = Service.objects.select_for_update().filter(pk=data["service"].pk, active=True).first()
            require(item and item.unit_price == data["price"], "Service changed. Review the current price.")
            ServiceOrder.objects.create(**common, service=item, quantity=data["quantity"],
                                        description=item.name, unit_price=item.unit_price)
        else:
            require(0 < data["amount"] <= total - paid, "Payment must not exceed the unpaid balance.")
            Payment.objects.create(**common, method=data["method"], amount=data["amount"])
        return

    require(action == "checkout" and total == paid, "Settle the full balance before checkout.")
    invoice = Invoice.objects.create(reservation=current, issuer=actor, guest_name=str(current.guest),
                                     room_number=room.room_number, total=total, paid=paid)
    invoice.lines.create(description=f"Room · {current.arrival} to {current.departure}",
                         quantity=current.nights, unit_price=current.agreed_rate)
    InvoiceLine.objects.bulk_create([
        InvoiceLine(invoice=invoice, description=o.description, quantity=o.quantity, unit_price=o.unit_price)
        for o in current.serviceorder_set.order_by("pk")
    ])
    current.status = "Checked-out"
    current.checked_out_at = timezone.now()
    current.save(update_fields=["status", "checked_out_at"])
    room.status = "Cleaning"
    room.save(update_fields=["status"])
    CleaningTask.objects.create(room=room, reservation=current)
    return invoice
