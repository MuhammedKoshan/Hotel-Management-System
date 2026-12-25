from django.conf import settings
from django.db import models
from django.db.models import Q, F


class Reservation(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = 'Confirmed'
        CHECKED_IN = 'Checked-in'
        CHECKED_OUT = 'Checked-out'
        CANCELLED = 'Cancelled'

    guest = models.ForeignKey('stays.Guest', on_delete=models.PROTECT, related_name='reservations')
    room = models.ForeignKey('inventory.Room', on_delete=models.PROTECT, related_name='reservations')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   related_name='created_reservations')
    arrival = models.DateField()
    departure = models.DateField()
    guest_count = models.PositiveIntegerField()
    agreed_rate = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.CONFIRMED)
    checked_in_at = models.DateTimeField(null=True, blank=True)
    checked_out_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'reservations'
        indexes = [models.Index(fields=['room','arrival','departure'],name='stay_room_dates')]
        constraints = [
            models.UniqueConstraint(fields=["room"], condition=Q(status="Checked-in"), name="one_occupant"),
            models.CheckConstraint(condition=Q(departure__gt=F('arrival')),name='stay_dates_valid'),
            models.CheckConstraint(condition=Q(guest_count__gt=0, agreed_rate__gte=0),name='stay_values_valid'),
            models.CheckConstraint(condition=(
                Q(status__in=['Confirmed','Cancelled'], checked_in_at=None, checked_out_at=None)
                | Q(status='Checked-in', checked_in_at__isnull=False, checked_out_at=None)
                | Q(status='Checked-out', checked_in_at__isnull=False,
                    checked_out_at__isnull=False, checked_out_at__gte=F('checked_in_at'))
            ),name='stay_status_valid'),
        ]

    @property
    def reference(self):
        return f'RES-{self.pk:06d}'

    @property
    def nights(self):
        return (self.departure - self.arrival).days

    @property
    def room_total(self):
        return self.nights * self.agreed_rate

    def __str__(self):
        return self.reference
