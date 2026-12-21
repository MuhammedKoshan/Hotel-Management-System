from django.db import models
from django.core.validators import MinValueValidator
from django.db.models import Q


class RoomType(models.Model):

    name = models.CharField(max_length=50, unique=True)

    capacity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    price_per_night = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(capacity__gte=1),
                name='roomtype_capacity_positive'
            ),
            models.CheckConstraint(
                condition=Q(price_per_night__gte=0),
                name='roomtype_price_nonnegative'
            )
        ]

    def __str__(self):
        return self.name


class Room(models.Model):

    class Status(models.TextChoices):
        AVAILABLE = 'Available', 'Available'
        OCCUPIED = 'Occupied', 'Occupied'
        CLEANING = 'Cleaning', 'Cleaning'

    room_number = models.CharField(
        max_length=10,
        unique=True
    )

    room_type = models.ForeignKey(
        RoomType,
        on_delete=models.PROTECT,
        related_name='rooms'
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(
                    status__in=['Available', 'Occupied', 'Cleaning']
                ),
                name='room_valid_status'
            )
        ]

    def __str__(self):
        return self.room_number