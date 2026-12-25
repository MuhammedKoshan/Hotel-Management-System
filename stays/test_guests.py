from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from accounts.models import Role, Staff
from inventory.models import Room, RoomType
from .models import Guest, Reservation


class GuestTests(TestCase):
    def setUp(self):
        self.user = Staff.objects.create_user(username="desk", role=Role.objects.get(name=Role.Name.DESK))
        self.client.force_login(self.user)
        self.data = dict(first_name="Ada", last_name="Example", phone="+90 555 1234567",
                         identity_number="id123456", nationality="TR", email="ada@example.org")
        self.client.post("/guests/new/", self.data)
        self.guest = Guest.objects.get()
        self.url = f"/guests/{self.guest.pk}/"

    def test_directory_and_booking(self):
        self.assertContains(self.client.get("/", follow=True), "/guests/")
        self.assertContains(self.client.get("/guests/?q=ada+exam"), "Ada Example")
        self.assertNotContains(self.client.get("/guests/?q=other"), "Ada Example")
        self.assertContains(self.client.get(self.url), "Book for this guest")
        booking = self.client.get("/reservations/new/", {"guest": self.guest.pk})
        self.assertContains(booking, f'value="{self.guest.pk}" selected>Ada Example')
        self.assertEqual(self.guest.identity_number, "ID123456")

    def test_validation_and_edit(self):
        for change in ({}, {"phone": "abc"}, {"email": "bad"}):
            response = self.client.post("/guests/new/", self.data | change)
            self.assertTrue(response.context["form"].errors)
        self.assertEqual(Guest.objects.count(), 1)
        self.assertRedirects(self.client.post(self.url+"edit/", self.data | {"first_name": "Amy"}), self.url)
        self.guest.refresh_from_db()
        self.assertEqual(self.guest.first_name, "Amy")

    def test_access(self):
        for role, status in [(Role.Name.ADMIN, 200), (Role.Name.CLEANER, 403)]:
            self.user.role = Role.objects.get(name=role)
            self.user.save()
            self.assertEqual(self.client.get(self.url).status_code, status)
            for path in ["/guests/new/", self.url+"edit/", self.url+"delete/"]:
                self.assertEqual(self.client.post(path, self.data).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get("/guests/").status_code, 302)

    def test_delete_requires_post(self):
        self.assertContains(self.client.get(self.url+"delete/"), "Permanently remove")
        self.assertRedirects(self.client.post(self.url+"delete/"), "/guests/")
        self.assertFalse(Guest.objects.exists())

    def test_protect_history_and_capacity(self):
        kind = RoomType.objects.create(name="Twin", capacity=2, price_per_night=100)
        room = Room.objects.create(room_number="12", room_type=kind)
        today = timezone.localdate()
        stay = Reservation.objects.create(guest=self.guest, room=room, created_by=self.user,
                                          guest_count=2, agreed_rate=100, arrival=today,
                                          departure=today+timedelta(days=1))
        self.assertContains(self.client.post(self.url+"delete/", follow=True), stay.reference)
        self.user.role = Role.objects.get(name=Role.Name.ADMIN)
        self.user.save()
        response = self.client.post(f"/inventory/room-types/{kind.pk}/edit/",
                                    dict(name="Twin", capacity=1, price_per_night=100))
        self.assertIn("capacity", response.context["form"].errors)
        single = RoomType.objects.create(name="Single", capacity=1, price_per_night=90)
        response = self.client.post(f"/inventory/rooms/{room.pk}/edit/",
                                    dict(room_number="12", room_type=single.pk, status="Available"))
        self.assertIn("room_type", response.context["form"].errors)
