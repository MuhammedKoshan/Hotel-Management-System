from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.Model):
    class Name(models.TextChoices):
        ADMIN = "Administrator"
        DESK = "Receptionist"
        CLEANER = "Housekeeping"

    name = models.CharField(max_length=24, unique=True, choices=Name.choices)
    description = models.TextField(blank=True)

    class Meta:
        db_table = "roles"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(name__in=["Administrator", "Receptionist", "Housekeeping"]),
                name="known_hotel_role",
            )
        ]

    def __str__(self):
        return self.name


class Staff(AbstractUser):
    role = models.ForeignKey(Role, on_delete=models.PROTECT)
    notify = models.BooleanField(default=False)
    REQUIRED_FIELDS = ["role"]

    class Meta:
        db_table = "staff"
