from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from billing.models import Service
from inventory.models import Room, RoomType


class Command(BaseCommand):
    help = "Add example rooms and services to an empty development catalog."

    @transaction.atomic
    def handle(self, **options):
        if any(model.objects.exists() for model in (RoomType, Room, Service)):
            raise CommandError("Demo requires an empty inventory and service catalog. No changes made.")
        for name, size, price, numbers in [
            ("Single", 1, 900, ["101", "102"]),
            ("Twin", 2, 1200, ["203", "204"]),
            ("Suite", 4, 2100, ["301", "302"]),
        ]:
            kind = RoomType.objects.create(name=name, capacity=size, price_per_night=price)
            for number in numbers:
                Room.objects.create(room_number=number, room_type=kind)
        for name, price in [("Breakfast", 150), ("Laundry", 200), ("Airport transfer", 600)]:
            Service.objects.create(name=name, unit_price=price)
        self.stdout.write("Added 6 rooms and 3 services. No accounts or guest records created.")
