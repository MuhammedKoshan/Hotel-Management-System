import uuid
from datetime import timedelta
from unittest.mock import patch

from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Staff, Role
from housekeeping.models import CleaningTask
from inventory.models import Room, RoomType
from stays.models import Guest, Reservation
from .models import Invoice, Payment, Service, ServiceOrder


class HotelFlowTests(TestCase):
    def setUp(self):
        def member(name, role):
            return Staff.objects.create_user(username=name, role=Role.objects.get(name=role))
        self.admin = member("manager", Role.Name.ADMIN)
        self.desk = member("reception", Role.Name.DESK)
        self.worker = member("worker", Role.Name.CLEANER)
        self.other = member("other", Role.Name.CLEANER)
        self.client.force_login(self.desk)
        kind = RoomType.objects.create(name="Twin", capacity=2, price_per_night=1200)
        self.room = Room.objects.create(room_number="204", room_type=kind)
        self.item = Service.objects.create(name="Breakfast", unit_price=150)
        self.guest = Guest.objects.create(first_name="Ada", last_name="Deniz", identity_number="DEMO1234",
                                          nationality="TR", phone="5551234567")
        self.day = timezone.localdate()
        self.stay = Reservation.objects.create(guest=self.guest, room=self.room, arrival=self.day,
            departure=self.day+timedelta(days=2), created_by=self.desk, guest_count=2, agreed_rate=1200)
        self.pk = self.stay.pk
        self.arrive = reverse("check-in", args=[self.pk])
        self.leave = reverse("checkout", args=[self.pk])
        self.pay = reverse("payment", args=[self.pk])
        self.order = reverse("order", args=[self.pk, self.item.pk])
        self.detail = reverse("reservations:detail", args=[self.pk])

    def checkin(self):
        self.assertRedirects(self.client.post(self.arrive, {"confirm": "on"}), self.detail)
        self.room.refresh_from_db()
        self.assertEqual(self.room.status, "Occupied")

    def payment(self, amount):
        return dict(amount=amount, request_key=uuid.uuid4(), method="Cash", received="on")

    def test_complete_stay(self):
        self.assertContains(self.client.get(self.arrive), "1234")
        self.checkin()
        for url in (self.order, self.pay, self.leave, self.detail, "/invoices/"):
            self.assertEqual(self.client.get(url).status_code, 200)
        data = dict(price="150", quantity=2, request_key=uuid.uuid4())
        self.assertRedirects(self.client.post(self.order, data), self.detail)
        self.client.post(self.order, data)
        self.assertEqual(ServiceOrder.objects.count(), 1)
        self.item.unit_price = 199
        self.item.save()
        self.assertContains(self.client.get(self.detail), "2700.00")
        first = self.payment("700")
        self.client.post(self.pay, first)
        self.client.post(self.pay, first)
        self.client.post(self.pay, self.payment("2001"))
        self.assertEqual(Payment.objects.count(), 1)
        self.assertContains(self.client.post(self.leave, {"confirm": "on"}), "Settle the full balance")
        self.client.post(self.pay, self.payment("2000"))
        response = self.client.post(self.leave, {"confirm": "on"}, follow=True)
        self.assertContains(response, "Breakfast")
        bill = Invoice.objects.get()
        self.assertEqual(bill.total, 2700)
        self.assertEqual(bill.lines.count(), 2)
        self.guest.first_name = "Changed"
        self.guest.save()
        self.assertContains(self.client.get(reverse("invoice", args=[bill.pk])), "Ada Deniz")
        self.client.post(self.leave, {"confirm": "on"})
        self.client.post(self.pay, self.payment("1"))
        self.assertEqual(Invoice.objects.count(), 1)
        self.assertEqual(Payment.objects.count(), 2)
        self.room.refresh_from_db()
        self.assertEqual(self.room.status, "Cleaning")
        task = CleaningTask.objects.get()
        self.client.force_login(self.admin)
        self.assertContains(self.client.get("/reports/"), "2700.00")
        self.assertContains(self.client.get("/housekeeping/"), "Unassigned")
        self.client.post(reverse("assign", args=[task.pk]), {"worker": self.worker.pk})
        self.client.force_login(self.other)
        start = reverse("start", args=[task.pk])
        finish = reverse("complete", args=[task.pk])
        self.assertEqual(self.client.post(start).status_code, 404)
        self.client.force_login(self.worker)
        self.assertContains(self.client.get("/housekeeping/"), "Start cleaning")
        self.client.post(start)
        self.assertContains(self.client.get("/housekeeping/"), "Inspect room")
        self.client.post(finish, {"linen": "on"})
        self.room.refresh_from_db()
        self.assertEqual(self.room.status, "Cleaning")
        checks = dict(linen="on", bathroom="on", inspection="on")
        self.client.post(finish, checks)
        self.room.refresh_from_db()
        self.assertEqual(self.room.status, "Available")
        self.room.status = "Occupied"
        self.room.save()
        self.client.post(finish, checks)
        self.room.refresh_from_db()
        self.assertEqual(self.room.status, "Occupied")

    def test_rollback(self):
        self.checkin()
        self.client.post(self.pay, self.payment(2400))
        with patch("billing.operations.CleaningTask.objects.create", side_effect=IntegrityError):
            self.client.post(self.leave, {"confirm": "on"})
        self.assertFalse(Invoice.objects.exists())
        self.stay.refresh_from_db()
        self.room.refresh_from_db()
        self.assertEqual(self.stay.status, "Checked-in")
        self.assertEqual(self.room.status, "Occupied")

    def test_guarded_arrival(self):
        self.client.post(self.arrive)
        self.room.status = "Cleaning"
        self.room.save()
        self.assertContains(self.client.post(self.arrive, {"confirm": "on"}), "not ready")
        self.room.status = "Available"
        self.room.save()
        self.stay.arrival += timedelta(days=1)
        self.stay.save()
        self.assertContains(self.client.post(self.arrive, {"confirm": "on"}), "Outside")
        self.assertEqual(self.client.get(self.detail).status_code, 200)

    def test_changed_price(self):
        self.checkin()
        response = self.client.post(self.order, dict(price=125, quantity=2, request_key=uuid.uuid4()))
        self.assertContains(response, "Review the current price")
        self.assertFalse(ServiceOrder.objects.exists())

    def test_roles(self):
        for user, urls in [(self.worker, [self.detail, self.order, self.pay, self.arrive, "/invoices/"]),
                           (self.admin, [self.arrive, self.leave, self.pay, self.order]),
                           (self.desk, ["/reports/", "/staff/", "/services/"])]:
            self.client.force_login(user)
            for url in urls:
                self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.get("/housekeeping/").status_code, 403)

    def test_admin(self):
        self.client.force_login(self.admin)
        for url in ("/staff/", "/reports/", "/services/", "/invoices/", "/housekeeping/"):
            self.assertEqual(self.client.get(url).status_code, 200)
        self.assertContains(self.client.post(reverse("staff_edit", args=[self.admin.pk]),
            {"username": "manager", "role": self.desk.role_id, "is_active": "on"}), "one active")
        data = dict(username="newstaff", role=self.worker.role_id, new_password="Example-for-test-829!",
                    repeat_password="Example-for-test-829!", is_active="on")
        self.assertRedirects(self.client.post("/staff/", data), "/staff/")
        self.assertTrue(Staff.objects.get(username="newstaff").check_password(data["new_password"]))
        self.assertRedirects(self.client.post("/services/", dict(name="Tea", unit_price=15, active="on")),
                             "/services/")
        self.assertTrue(Service.objects.filter(name="Tea", active=True).exists())

    def test_inventory_cannot_release_occupied_room(self):
        self.checkin()
        self.client.force_login(self.admin)
        url = reverse("inventory:room_update", args=[self.room.pk])
        response = self.client.post(url, {"room_number": "204", "room_type": self.room.room_type_id,
                                          "status": "Available"})
        self.assertIn("status", response.context["form"].errors)
        self.room.refresh_from_db()
        self.assertEqual(self.room.status, "Occupied")


class SetupTests(TestCase):
    def test_example_catalog(self):
        from django.core.management import call_command, CommandError
        call_command("demo_inventory")
        self.assertEqual(Room.objects.count(), 6)
        self.assertEqual(Service.objects.count(), 3)
        with self.assertRaises(CommandError):
            call_command("demo_inventory")
        self.assertEqual(Room.objects.count(), 6)
