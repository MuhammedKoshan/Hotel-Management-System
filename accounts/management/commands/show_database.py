from django.core.management.base import BaseCommand
from django.db import connection

from stays.models import Guest
from stays.privacy import protect


class Command(BaseCommand):
    help = "Read-only class demo of the live schema, without account secrets or guest data."

    def handle(self, *args, **options):
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT current_database(), inet_server_addr(), inet_server_port(),
                       current_setting('server_version')
            """)
            name, host, port, version = cursor.fetchone()
            self.stdout.write(f"PostgreSQL {version} | {name} | {host}:{port}")
            cursor.execute("""
                SELECT table_name, string_agg(column_name, ', ' ORDER BY ordinal_position)
                FROM information_schema.columns
                WHERE table_schema = current_schema()
                AND table_name IN ('roles', 'staff', 'inventory_roomtype',
                                   'inventory_room', 'stays_guest', 'reservations',
                                   'billing_service', 'billing_serviceorder', 'billing_payment',
                                   'billing_invoice', 'billing_invoiceline', 'housekeeping_cleaningtask')
                GROUP BY table_name ORDER BY table_name
            """)
            for table, fields in cursor.fetchall():
                self.stdout.write(f"{table} | {fields}")
            cursor.execute("SELECT status, count(*) FROM inventory_room GROUP BY status")
            self.stdout.write(f"Room counts by status | {dict(cursor.fetchall())}")
            cursor.execute("SELECT count(*), count(identity_ciphertext) FROM stays_guest")
            guests, encrypted = cursor.fetchone()
            self.stdout.write(f"Guests | {guests} rows, {encrypted} non-null identity tokens")
        token, _ = protect("DEMO-0001")
        self.stdout.write(f"Fictional example only | DEMO-0001 → {token[:26]}…")
        sql, params = Guest.objects.filter(last_name="O'Neil").values("id").query.sql_with_params()
        self.stdout.write(f"Example ORM query | {sql}\nSeparate parameters | {params}")
