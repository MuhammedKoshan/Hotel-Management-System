from django.test import TestCase
from django.urls import reverse

from accounts.models import Role, Staff
from .models import Room, RoomType


class RoomTests(TestCase):
    def setUp(self):
        self.admin = self.staff(Role.Name.ADMIN, "rooms_admin")
        self.client.force_login(self.admin)
        self.kind = RoomType.objects.create(name="Double", capacity=2, price_per_night="1500.00")
        self.room = Room.objects.create(room_number="101", room_type=self.kind)
        self.list_url = reverse("inventory:room_list")
        self.add = reverse("inventory:room_create")
        self.edit = reverse("inventory:room_update", args=[self.room.pk])
        self.delete = reverse("inventory:room_delete", args=[self.room.pk])
        self.data = {"room_number": "102", "room_type": self.kind.pk, "status": "Available"}

    def staff(self, name, username):
        role, _ = Role.objects.get_or_create(name=name)
        return Staff.objects.create_user(username=username, role=role)

    def test_list(self):
        page = self.client.get(self.list_url)
        for value in ("Double", "101", "Available", self.edit, self.delete):
            self.assertContains(page, value)

    def test_number_guidance(self):
        for number in ("1", "2", "4", "A1"):
            Room.objects.create(room_number=number, room_type=self.kind)
        page = self.client.get(self.add)
        self.assertEqual(page.context["suggestion"], "3")
        self.assertContains(page, "Use 3")
        self.assertContains(page, "<span>A1</span>")
        self.assertNotIn("101", self.client.get(self.edit).context["taken"])
        duplicate = self.client.post(self.add, {**self.data, "room_number": "2"})
        self.assertIn("room_number", duplicate.context["form"].errors)
        self.assertContains(duplicate, "Use 3")

    def test_add(self):
        self.assertContains(self.client.get(self.add), "Double")
        self.assertRedirects(self.client.post(self.add, self.data), self.list_url)
        self.assertEqual(Room.objects.get(room_number="102").room_type, self.kind)

    def test_edit(self):
        self.assertContains(self.client.get(self.edit), "101")
        response = self.client.post(self.edit, {**self.data, "status": "Cleaning"})
        self.assertRedirects(response, self.list_url)
        self.room.refresh_from_db()
        self.assertEqual((self.room.room_number, self.room.status), ("102", "Cleaning"))
        self.assertEqual(Room.objects.count(), 1)

    def test_invalid_inputs(self):
        for field, value in (("room_number", "101"), ("status", "Unknown"), ("room_type", "")):
            with self.subTest(field=field):
                response = self.client.post(self.add, {**self.data, field: value})
                self.assertEqual(response.status_code, 200)
                self.assertIn(field, response.context["form"].errors)
        self.assertEqual(Room.objects.count(), 1)

    def test_delete_confirmation_and_post(self):
        self.assertContains(self.client.get(self.delete), "Confirm Delete")
        self.assertTrue(Room.objects.filter(pk=self.room.pk).exists())
        self.assertRedirects(self.client.post(self.delete), self.list_url)
        self.assertFalse(Room.objects.filter(pk=self.room.pk).exists())
        self.assertTrue(RoomType.objects.filter(pk=self.kind.pk).exists())

    def test_empty_inventory(self):
        self.room.delete()
        self.kind.delete()
        self.assertContains(self.client.get(self.list_url), "No rooms yet")
        self.assertContains(self.client.get(self.add), reverse("inventory:room_type_create"))

    def test_role_restrictions(self):
        for name in (Role.Name.DESK, Role.Name.CLEANER):
            self.client.force_login(self.staff(name, "rooms_" + name))
            for url in (self.list_url, self.add, self.edit, self.delete):
                with self.subTest(role=name, url=url):
                    self.assertEqual(self.client.get(url).status_code, 403)
                    if url != self.list_url:
                        self.assertEqual(self.client.post(url, self.data).status_code, 403)
        self.assertEqual(list(Room.objects.values_list("room_number", flat=True)), ["101"])

    def test_anonymous_redirect(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.list_url).status_code, 302)

    def test_room_type_protection(self):
        url = reverse("inventory:room_type_delete", args=[self.kind.pk])
        self.assertRedirects(self.client.post(url), reverse("inventory:room_type_list"),
                             fetch_redirect_response=False)
        self.assertTrue(RoomType.objects.filter(pk=self.kind.pk).exists())
