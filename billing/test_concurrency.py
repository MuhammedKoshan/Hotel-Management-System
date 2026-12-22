import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier

from django.core.exceptions import ValidationError
from django.db import connections
from django.test import TransactionTestCase
from django.utils import timezone

from accounts.models import Role, Staff
from inventory.models import Room, RoomType
from stays.models import Reservation, Guest
from .models import Payment
from .operations import process


class PaymentRaceTests(TransactionTestCase):

    def test_concurrent_final_payments(self):
        role, _ = Role.objects.get_or_create(name=Role.Name.DESK)
        desk = Staff.objects.create_user(username="race_desk", role=role)
        guest = Guest.objects.create(first_name="Demo", last_name="Visitor", identity_number="TEST1",
                                     phone="5550000000", nationality="TR")
        kind = RoomType.objects.create(name="Solo", capacity=1, price_per_night=100)
        room = Room.objects.create(room_number="101", room_type=kind, status="Occupied")
        today = timezone.localdate()
        stay = Reservation.objects.create(room=room, guest=guest, guest_count=1, created_by=desk,
            arrival=today, departure=today + timedelta(days=1), checked_in_at=timezone.now(),
            agreed_rate=100, status="Checked-in")
        gate = Barrier(2)

        def pay():
            try:
                gate.wait(timeout=5)
                process(stay, desk, "payment", dict(amount=Decimal("100"), method="Cash", request_key=uuid.uuid4()))
                return "received"
            except ValidationError:
                return "blocked"
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            requests = [pool.submit(pay) for _ in range(2)]
            self.assertCountEqual([r.result(timeout=10) for r in requests], ["received", "blocked"])
        self.assertEqual(Payment.objects.count(), 1)
