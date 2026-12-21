from django.test import Client, TestCase
from django.core.management import call_command
from unittest.mock import patch
from .models import Role, Staff


class AccessTests(TestCase):
    def setUp(self):
        self.staff = Staff.objects.create_user(
            username="desk", password="sample-for-tests", role=Role.objects.get(name="Receptionist")
        )

    def test_login(self):
        response = self.client.post("/login/", {"username": "desk", "password": "sample-for-tests"}, follow=True)
        self.assertContains(response, "Front desk")
        self.assertTrue(self.staff.password.startswith("argon2$"))
        self.assertFalse(self.staff.notify)

    def test_creation(self):
        with patch("accounts.management.commands.create_staff.getpass", return_value="test-only-Example987!"):
            call_command("create_staff", "clean01", "Housekeeping")
        self.assertTrue(Staff.objects.get(username="clean01").check_password("test-only-Example987!"))

    def test_anonymous(self):
        self.assertEqual(self.client.get("/").status_code, 302)

    def test_role_matrix(self):
        areas = {"Administrator":"administration","Receptionist":"reception","Housekeeping":"housekeeping"}
        self.client.force_login(self.staff)
        for name, area in areas.items():
            self.staff.role = Role.objects.get(name=name)
            self.staff.save()
            self.assertRedirects(self.client.get("/"), f"/workspace/{area}/")
            for target in areas.values():
                self.assertEqual(self.client.get(f"/workspace/{target}/").status_code, 200 if target == area else 403)

    def test_disabled(self):
        self.client.force_login(self.staff)
        self.staff.is_active = False
        self.staff.save()
        self.assertEqual(self.client.get("/workspace/reception/").status_code, 302)

    def test_logout(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get("/logout/").status_code, 405)
        self.assertRedirects(self.client.post("/logout/"), "/login/")
        self.assertEqual(self.client.get("/").status_code, 302)

    def test_csrf(self):
        self.assertEqual(Client(enforce_csrf_checks=True).post("/login/").status_code, 403)

    def test_failed_login(self):
        self.assertContains(self.client.post("/login/", {"username":"desk","password":"wrong"}), "Sign-in failed")
