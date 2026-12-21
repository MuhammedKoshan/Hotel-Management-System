from getpass import getpass
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from accounts.models import Role, Staff


class Command(BaseCommand):
    help = "Create one staff account with an interactive password prompt"

    def add_arguments(self, parser):
        parser.add_argument("username")
        parser.add_argument("role", choices=Role.Name.values)

    def handle(self, username, role, **options):
        person = Staff(username=username, role=Role.objects.get(name=role))
        password = getpass("Password: ")
        if password != getpass("Repeat password: "):
            raise CommandError("Passwords differ.")
        try:
            validate_password(password, person)
            person.set_password(password)
            person.full_clean()
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from exc
        person.save()
        self.stdout.write(f"Created {person.username} ({role})")
