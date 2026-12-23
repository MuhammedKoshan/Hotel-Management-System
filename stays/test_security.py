from io import StringIO

from django.core.management import call_command
from django.db import connection
from django.test import TestCase

from accounts.models import Role, Staff
from inventory.models import Room, RoomType
from .models import Guest
from .privacy import protect


class SecurityTests(TestCase):
    def setUp(self):
        self.staff = Staff.objects.create_user(username="demo", role=Role.objects.get(name=Role.Name.DESK))
        self.client.force_login(self.staff)
        self.data = dict(first_name="Test", last_name="O'Neil", phone="5551234567",
                         email="guest@example.org", nationality="TR", identity_number="DEMO-0001")
        self.guest = Guest.objects.create(**self.data)

    def test_database_storage_and_edit(self):
        with connection.cursor() as cursor:
            cursor.execute("SELECT identity_ciphertext, identity_index FROM stays_guest WHERE id=%s",
                           [self.guest.pk])
            token, index = cursor.fetchone()
        self.assertNotIn("DEMO-0001", token)
        new_token, new_index = protect("demo-0001")
        self.assertNotEqual(token, new_token)
        self.assertEqual(index, new_index)
        url = f"/guests/{self.guest.pk}/edit/"
        self.assertNotContains(self.client.get(url), "DEMO-0001")
        self.assertEqual(self.client.post(url, self.data | {"identity_number": ""}).status_code, 302)
        self.guest.refresh_from_db()
        self.assertEqual(self.guest.identity_number, "DEMO-0001")
        self.assertNotContains(self.client.get(f"/guests/{self.guest.pk}/"), "DEMO-0001")

    def test_optional_email_format(self):
        data = self.data | {"identity_number": "DEMO-0002", "email": "invalid"}
        response = self.client.post("/guests/new/", data)
        self.assertIn("email", response.context["form"].errors)
        self.assertEqual(Guest.objects.count(), 1)
        self.assertEqual(self.client.post("/guests/new/", data | {"email": ""}).status_code, 302)

    def test_query_parameters(self):
        response = self.client.get("/guests/", {"q": "O'Neil"})
        query = response.context["rows"].paginator.object_list.query
        sql, params = query.sql_with_params()
        self.assertNotIn("O'Neil", sql)
        self.assertIn("%O'Neil%", params)
        self.assertEqual(response.context["rows"].paginator.count, 1)

    def test_directory_binds_each_word_across_all_four_fields(self):
        response = self.client.get("/guests/", {"q": "Test O'Neil"})
        rows = response.context["rows"]
        sql, params = rows.paginator.object_list.query.sql_with_params()
        for term in ("Test", "O'Neil"):
            self.assertNotIn(term, sql)
            self.assertEqual(params.count(f"%{term}%"), 4)
        self.assertEqual(list(rows), [self.guest])

    def test_room_summary(self):
        kind = RoomType.objects.create(name="Twin", capacity=2, price_per_night=100)
        Room.objects.create(room_number="204", room_type=kind)
        url = "/api/rooms/summary/"
        self.assertContains(self.client.get("/workspace/reception/"), url)
        for role in (Role.Name.ADMIN, Role.Name.DESK):
            self.staff.role = Role.objects.get(name=role)
            self.staff.save()
            response = self.client.get(url)
            self.assertEqual(response.json(), {"Available": 1, "Occupied": 0, "Cleaning": 0})
            self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(self.client.post(url).status_code, 405)
        self.staff.role = Role.objects.get(name=Role.Name.CLEANER)
        self.staff.save()
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 401)

    def test_demo_output_has_no_guest_records(self):
        output = StringIO()
        call_command("show_database", stdout=output)
        self.assertIn("identity_ciphertext", output.getvalue())
        self.assertNotIn(self.guest.email, output.getvalue())
        self.assertNotIn(self.guest.identity_ciphertext, output.getvalue())
