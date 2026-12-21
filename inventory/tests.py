from django.test import TestCase

# Create your tests here.
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.db.models.deletion import ProtectedError

from accounts.models import Staff, Role
from .models import RoomType, Room
from .forms import RoomTypeForm, RoomForm


class RoomTypeTests(TestCase):

    def setUp(self):

        self.admin_role, _ = Role.objects.get_or_create(
            name=Role.Name.ADMIN
        )

        self.desk_role, _ = Role.objects.get_or_create(
            name=Role.Name.DESK
        )

        self.cleaner_role, _ = Role.objects.get_or_create(
            name=Role.Name.CLEANER
        )

        self.admin = Staff.objects.create_user(
            username='test_inventory_admin',
            role=self.admin_role
        )

        self.receptionist = Staff.objects.create_user(
            username='test_inventory_desk',
            role=self.desk_role
        )

        self.cleaner = Staff.objects.create_user(
            username='test_inventory_cleaner',
            role=self.cleaner_role
        )

        self.room_type = RoomType.objects.create(
            name='Single',
            capacity=1,
            price_per_night=Decimal('1000.00')
        )

        self.client.force_login(self.admin)

    def test_room_type_list(self):

        response = self.client.get(
            reverse('inventory:room_type_list')
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Single')
        self.assertContains(response, 'Add Room Type')

    def test_create_room_type(self):

        response = self.client.post(
            reverse('inventory:room_type_create'),
            {
                'name': 'Double',
                'capacity': 2,
                'price_per_night': '1500.00',
            }
        )

        self.assertRedirects(
            response,
            reverse('inventory:room_type_list')
        )

        self.assertTrue(
            RoomType.objects.filter(name='Double').exists()
        )

    def test_update_room_type(self):

        response = self.client.post(
            reverse(
                'inventory:room_type_update',
                args=[self.room_type.pk]
            ),
            {
                'name': 'Deluxe',
                'capacity': 3,
                'price_per_night': '2500.00',
            }
        )

        self.assertEqual(response.status_code, 302)

        self.room_type.refresh_from_db()

        self.assertEqual(self.room_type.name, 'Deluxe')
        self.assertEqual(self.room_type.capacity, 3)
        self.assertEqual(
            self.room_type.price_per_night,
            Decimal('2500.00')
        )

    def test_delete_room_type(self):

        pk = self.room_type.pk

        response = self.client.post(
            reverse(
                'inventory:room_type_delete',
                args=[pk]
            )
        )

        self.assertEqual(response.status_code, 302)

        self.assertFalse(
            RoomType.objects.filter(pk=pk).exists()
        )

    def test_delete_get_does_not_delete(self):

        response = self.client.get(
            reverse(
                'inventory:room_type_delete',
                args=[self.room_type.pk]
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Confirm Delete')

        self.assertTrue(
            RoomType.objects.filter(
                pk=self.room_type.pk
            ).exists()
        )

    def test_duplicate_room_type(self):

        form = RoomTypeForm(data={
            'name': 'Single',
            'capacity': 2,
            'price_per_night': '1500.00',
        })

        self.assertFalse(form.is_valid())
        self.assertIn('name', form.errors)

    def test_invalid_capacity(self):

        form = RoomTypeForm(data={
            'name': 'Double',
            'capacity': 0,
            'price_per_night': '1500.00',
        })

        self.assertFalse(form.is_valid())
        self.assertIn('capacity', form.errors)

    def test_negative_price(self):

        form = RoomTypeForm(data={
            'name': 'Double',
            'capacity': 2,
            'price_per_night': '-100.00',
        })

        self.assertFalse(form.is_valid())
        self.assertIn('price_per_night', form.errors)

    def test_protected_room_type(self):

        Room.objects.create(
            room_number='101',
            room_type=self.room_type
        )

        with self.assertRaises(ProtectedError):
            self.room_type.delete()

    def test_protected_delete_view(self):

        Room.objects.create(
            room_number='102',
            room_type=self.room_type
        )

        response = self.client.post(
            reverse(
                'inventory:room_type_delete',
                args=[self.room_type.pk]
            ),
            follow=True
        )

        self.assertContains(
            response,
            'Cannot delete this room type'
        )

        self.assertTrue(
            RoomType.objects.filter(
                pk=self.room_type.pk
            ).exists()
        )

    def test_unauthorized_roles(self):

        urls = [
            reverse('inventory:room_type_list'),
            reverse('inventory:room_type_create'),
            reverse(
                'inventory:room_type_update',
                args=[self.room_type.pk]
            ),
            reverse(
                'inventory:room_type_delete',
                args=[self.room_type.pk]
            ),
        ]

        for user in [self.receptionist, self.cleaner]:

            self.client.force_login(user)

            for url in urls:

                with self.subTest(user=user.username, url=url):

                    response = self.client.get(url)

                    self.assertEqual(
                        response.status_code, 403
                    )

    def test_login_required(self):

        self.client.logout()

        response = self.client.get(
            reverse('inventory:room_type_list')
        )

        self.assertEqual(response.status_code, 302)

    def test_room_form(self):

        form = RoomForm(data={
            'room_number': '101',
            'room_type': self.room_type.pk,
            'status': Room.Status.AVAILABLE,
        })

        self.assertTrue(form.is_valid(), form.errors)