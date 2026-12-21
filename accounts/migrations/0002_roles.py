from django.db import migrations


def populate(apps, schema_editor):
    Role = apps.get_model("accounts", "Role")
    for name in ("Administrator", "Receptionist", "Housekeeping"):
        Role.objects.using(schema_editor.connection.alias).get_or_create(name=name)


class Migration(migrations.Migration):
    dependencies = [("accounts", "0001_initial")]
    operations = [migrations.RunPython(populate, migrations.RunPython.noop)]
