from django.db import migrations

# One singleton range per room. Both ranges use built-in GiST operators.
GUARD = """
ALTER TABLE reservations ADD CONSTRAINT reservations_no_overlap
EXCLUDE USING gist (
    int8range(room_id, room_id, '[]') WITH &&,
    daterange(arrival, departure, '[)') WITH &&
) WHERE (status IN ('Confirmed','Checked-in'))
"""


def install(apps, schema_editor):
    vendor = schema_editor.connection.vendor
    if vendor == 'postgresql':
        schema_editor.execute(GUARD)
    elif vendor == 'sqlite':
        for event in ('INSERT', 'UPDATE'):
            schema_editor.execute(f"""
                CREATE TRIGGER stay_guard_{event} BEFORE {event} ON reservations
                WHEN NEW.status IN ('Confirmed','Checked-in') AND EXISTS (
                 SELECT 1 FROM reservations r WHERE r.room_id=NEW.room_id
                 AND r.id != NEW.id AND r.status IN ('Confirmed','Checked-in')
                 AND r.arrival < NEW.departure AND r.departure > NEW.arrival
                ) BEGIN SELECT RAISE(ABORT,'reservations_no_overlap'); END
            """)
    else:
        raise RuntimeError("Use PostgreSQL or SQLite for reservations.")


def uninstall(apps, schema_editor):
    if schema_editor.connection.vendor == 'postgresql':
        schema_editor.execute('ALTER TABLE reservations DROP CONSTRAINT reservations_no_overlap')
    else:
        for event in ('INSERT','UPDATE'):
            schema_editor.execute(f'DROP TRIGGER IF EXISTS stay_guard_{event}')


class Migration(migrations.Migration):
    dependencies = [('stays','0002_reservations')]
    operations = [migrations.RunPython(install, uninstall)]
