from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import Staff, Role
from inventory.models import Room, RoomType
from .models import Guest, Reservation


def url(name, *args):
    return reverse('reservations:'+name,args=args)


class ReservationTests(TestCase):
    def setUp(self):
        self.desk = self.login(Role.Name.DESK)
        self.g = Guest.objects.create(first_name='Sample',last_name='Visitor',identity_number='X101',
                                       phone='5550000000',email='sample@example.org',nationality='TR')
        self.kind = RoomType.objects.create(name='Test double',capacity=2,price_per_night=1200)
        self.r = Room.objects.create(room_number='T101',room_type=self.kind)
        self.a = timezone.localdate()+timedelta(days=10)
        self.d = self.a+timedelta(days=3)
        self.data = dict(guest=self.g.pk,room=self.r.pk,arrival=str(self.a),departure=str(self.d),
                         guest_count=2,quoted_rate='1200.00',confirm='yes')

    def login(self,name):
        role,_=Role.objects.get_or_create(name=name)
        user = Staff.objects.create_user(username='test_'+name,role=role)
        self.client.force_login(user)
        return user

    def create(self):
        response=self.client.post(url('create'),self.data)
        self.assertEqual(response.status_code,302)
        return Reservation.objects.get()

    def test_review_then_confirm(self):
        self.assertContains(self.client.get(url('create')),'Review booking')
        review=self.client.post(url('create'),dict(self.data,confirm=''))
        self.assertContains(review,'Confirm booking')
        self.assertContains(review,'value="1200.00"')
        self.assertFalse(Reservation.objects.exists())
        obj=self.create()
        self.assertEqual(obj.created_by,self.desk)
        self.assertEqual(obj.room_total,3600)
        self.assertContains(self.client.get(url('detail',obj.pk)),obj.reference)

    def test_search_and_dates(self):
        obj=self.create()
        for q in ('Sample Visitor',obj.reference):
            self.assertContains(self.client.get(url('list'),{'q':q}),obj.reference)
        self.assertNotContains(self.client.get(url('list'),{'start':str(self.d)}),obj.reference)

    def test_availability(self):
        self.create()
        self.assertNotContains(self.client.get(url('availability'),self.data),'T101')
        self.r.status='Cleaning'
        self.r.save()
        result=self.client.get(url('availability'),dict(self.data,arrival=str(self.d),departure=str(self.d+timedelta(days=1))))
        self.assertContains(result,'T101')
        self.assertContains(result,'Cleaning')

    def test_invalid_data(self):
        for changes in [dict(guest_count=0),dict(guest_count=3),dict(departure=str(self.a)),
                        dict(arrival='2000-01-01'),dict(quoted_rate='1'),dict(room=0)]:
            self.assertEqual(self.client.post(url('create'),{**self.data,**changes}).status_code,200)
            self.assertFalse(Reservation.objects.exists())

    def test_overlap_and_adjacent(self):
        self.create()
        self.assertContains(self.client.post(url('create'),self.data),'already booked')
        self.client.post(url('create'),dict(self.data,arrival=str(self.d),departure=str(self.d+timedelta(days=1))))
        self.assertEqual(Reservation.objects.count(),2)

    def test_database_guard(self):
        self.create()
        with self.assertRaises(IntegrityError),transaction.atomic():
            Reservation.objects.create(guest=self.g,room=self.r,created_by=self.desk,guest_count=1,
                                       agreed_rate=1,arrival=self.a,departure=self.d)

    def test_self_edit_and_price_lock(self):
        obj=self.create()
        self.kind.price_per_night=3500
        self.kind.save()
        self.assertEqual(self.client.post(url('edit',obj.pk),dict(self.data,guest_count=1)).status_code,302)
        obj.refresh_from_db()
        self.assertEqual((obj.guest_count,obj.agreed_rate),(1,1200))

    def test_failed_edit_keeps_original(self):
        obj=self.create()
        other=Room.objects.create(room_number='T102',room_type=self.kind)
        self.client.post(url('create'),dict(self.data,room=other.pk))
        self.assertContains(self.client.post(url('edit',obj.pk),dict(self.data,room=other.pk)),'already booked')
        obj.refresh_from_db()
        self.assertEqual(obj.room,self.r)

    def test_cancel_and_rebook(self):
        obj=self.create()
        self.assertContains(self.client.get(url('cancel',obj.pk)),'Confirm cancellation')
        self.assertEqual(Reservation.objects.get().status,'Confirmed')
        self.client.post(url('cancel',obj.pk))
        self.assertEqual(Reservation.objects.get().status,'Cancelled')
        self.client.post(url('edit',obj.pk),self.data)
        self.assertEqual(Reservation.objects.get().status,'Cancelled')
        self.client.post(url('create'),self.data)
        self.assertEqual(Reservation.objects.count(),2)

    def test_paid_block(self):
        obj=self.create()
        with patch('stays.reservation_service.ledger',return_value=(Decimal('100'),None)):
            self.client.post(url('cancel',obj.pk))
        self.assertEqual(Reservation.objects.get().status,'Confirmed')

    def test_roles(self):
        obj=self.create()
        self.login(Role.Name.ADMIN)
        self.assertContains(self.client.get(url('list')),obj.reference)
        for path in (url('create'),url('edit',obj.pk),url('cancel',obj.pk)):
            self.assertEqual(self.client.post(path,self.data).status_code,403)
        self.login(Role.Name.CLEANER)
        self.assertEqual(self.client.get(url('detail',obj.pk)).status_code,403)
        self.client.logout()
        self.assertEqual(self.client.get(url('list')).status_code,302)
