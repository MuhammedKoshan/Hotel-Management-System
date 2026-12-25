from django.db import migrations, models
from stays.privacy import protect, reveal


def encrypt_guests(apps, schema_editor):
    guests = apps.get_model("stays", "Guest").objects.using(schema_editor.connection.alias)
    for guest in guests.iterator():
        token, index = protect(guest.identity_number)
        guests.filter(pk=guest.pk).update(identity_ciphertext=token, identity_index=index)


def restore_guests(apps, schema_editor):
    guests = apps.get_model("stays", "Guest").objects.using(schema_editor.connection.alias)
    for guest in guests.iterator():
        guests.filter(pk=guest.pk).update(identity_number=reveal(guest.identity_ciphertext))


class Migration(migrations.Migration):
    dependencies = [("stays", "0003_booking_guard")]
    operations = [
        migrations.AlterField("guest", "identity_number", models.CharField(max_length=30, unique=True, null=True)),
        migrations.AddField("guest", "identity_ciphertext", models.TextField(null=True, editable=False)),
        migrations.AddField("guest", "identity_index", models.CharField(max_length=64, null=True, editable=False)),
        migrations.RunPython(encrypt_guests, restore_guests),
        migrations.AlterField("guest", "identity_ciphertext", models.TextField(editable=False)),
        migrations.AlterField("guest", "identity_index", models.CharField(max_length=64, unique=True, editable=False)),
        migrations.RemoveField("guest", "identity_number"),
    ]
