import uuid

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class Service(models.Model):
    name = models.CharField(max_length=90, unique=True)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.CheckConstraint(condition=Q(unit_price__gte=0), name="service_price_valid")]

    def __str__(self):
        return f"{self.name} · TRY {self.unit_price}"


class Posting(models.Model):
    reservation = models.ForeignKey("stays.Reservation", on_delete=models.PROTECT)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    request_key = models.UUIDField(default=uuid.uuid4, unique=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        abstract = True


class ServiceOrder(Posting):
    service = models.ForeignKey(Service, on_delete=models.PROTECT)
    description = models.CharField(max_length=90)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)

    @property
    def total(self):
        return self.unit_price * self.quantity

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(quantity__gt=0, unit_price__gte=0),
                                              name="order_values_valid")]


class Payment(Posting):
    METHOD = [("Cash", "Cash"), ("Card", "Card · already approved externally")]
    method = models.CharField(max_length=8, choices=METHOD)
    amount = models.DecimalField(max_digits=20, decimal_places=2)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(amount__gt=0, method__in=["Cash", "Card"]),
                                              name="payment_values_valid")]


class Invoice(models.Model):
    reservation = models.OneToOneField("stays.Reservation", on_delete=models.PROTECT)
    issuer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    issued_at = models.DateTimeField(auto_now_add=True, db_index=True)
    guest_name = models.CharField(max_length=110)
    room_number = models.CharField(max_length=10)
    total = models.DecimalField(max_digits=20, decimal_places=2)
    paid = models.DecimalField(max_digits=20, decimal_places=2)

    @property
    def number(self):
        return f"INV-{self.pk:06d}"

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(total__gte=0, paid=models.F("total")),
                                              name="invoice_settled")]


class InvoiceLine(models.Model):
    invoice = models.ForeignKey(Invoice, related_name="lines", on_delete=models.PROTECT)
    description = models.CharField(max_length=160)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)

    @property
    def total(self):
        return self.quantity * self.unit_price

    class Meta:
        ordering = ["pk"]
        constraints = [models.CheckConstraint(condition=Q(quantity__gt=0, unit_price__gte=0),
                                              name="invoice_line_valid")]
