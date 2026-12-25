from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum, F
from django.utils import timezone
from inventory.models import Room, RoomType
from .models import Reservation

ACTIVE = ('Confirmed', 'Checked-in')


def conflicts(arrival, departure, exclude=None):
    rows = Reservation.objects.filter(status__in=ACTIVE, arrival__lt=departure, departure__gt=arrival)
    return rows.exclude(pk=exclude) if exclude else rows


def available(arrival, departure, guest_count):
    busy = conflicts(arrival, departure).values('room_id')
    return Room.objects.select_related('room_type').filter(
        room_type__capacity__gte=guest_count
    ).exclude(pk__in=busy).order_by('room_number')


def ledger(stay):
    paid = stay.payment_set.aggregate(total=Sum("amount"))["total"]
    extras = stay.serviceorder_set.aggregate(total=Sum(F("quantity") * F("unit_price")))["total"]
    return paid or Decimal("0.00"), extras or Decimal("0.00")


@transaction.atomic
def save_booking(user, data, pk=None):
    room = Room.objects.select_for_update().get(pk=data['room'].pk)
    kind = RoomType.objects.select_for_update().get(pk=room.room_type_id)
    if pk:
        obj = Reservation.objects.select_for_update().get(pk=pk)
        if obj.status != 'Confirmed':
            raise ValidationError('Only confirmed reservations can be edited.')
    else:
        if data.get('quoted_rate') is not None and data['quoted_rate'] != kind.price_per_night:
            raise ValidationError('The rate changed. Review the current price and submit again.')
        obj = Reservation(created_by=user, guest=data['guest'], agreed_rate=kind.price_per_night)
    obj.room = room
    obj.arrival, obj.departure, obj.guest_count = data['arrival'], data['departure'], data['guest_count']
    if obj.arrival < timezone.localdate() or obj.departure <= obj.arrival:
        raise ValidationError('Check the arrival and departure dates.')
    if not 1 <= obj.guest_count <= kind.capacity:
        raise ValidationError(f'This room accommodates up to {kind.capacity} guests.')
    if conflicts(obj.arrival,obj.departure,pk).filter(room=room).exists():
        raise ValidationError('This room is already booked for those dates. Choose another room or dates.')
    if pk:
        paid, extras = ledger(obj)
        if paid and paid > obj.room_total + (extras or 0):
            raise ValidationError('The revised total would be below the amount already paid.')
    obj.full_clean()
    obj.save()
    return obj


@transaction.atomic
def cancel_booking(pk):
    obj = Reservation.objects.select_for_update().get(pk=pk)
    if obj.status != 'Confirmed':
        raise ValidationError('Only confirmed reservations can be cancelled.')
    paid, _ = ledger(obj)
    if paid:
        raise ValidationError('A payment has already been recorded. Cancellation is blocked.')
    obj.status = 'Cancelled'
    obj.save(update_fields=['status'])
