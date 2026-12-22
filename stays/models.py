from django.db import models
from .privacy import protect, reveal


class Guest(models.Model):
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    identity_ciphertext = models.TextField(editable=False)
    identity_index = models.CharField(max_length=64, unique=True, editable=False)

    @property
    def identity_number(self):
        return reveal(self.identity_ciphertext)

    @identity_number.setter
    def identity_number(self, value):
        self.identity_ciphertext, self.identity_index = protect(value)

    @property
    def identity_hint(self):
        value = self.identity_number
        return "••••" + (value[-4:] if len(value) > 4 else "")
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    nationality = models.CharField(max_length=50)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

from .reservation_models import Reservation
