-- pgAdmin Query Tool, connected to hotel. Read-only, no guest or credential values.
SELECT current_database(), inet_server_addr(), inet_server_port(), current_setting('server_version');
SELECT table_name, column_name, data_type
FROM information_schema.columns
WHERE table_schema = current_schema()
AND table_name IN ('roles','staff','inventory_roomtype','inventory_room','stays_guest','reservations',
'billing_service','billing_serviceorder','billing_payment','billing_invoice',
'billing_invoiceline','housekeeping_cleaningtask')
ORDER BY table_name, ordinal_position;
SELECT status, count(*) AS room_count FROM inventory_room GROUP BY status;
SELECT count(*) AS guests, count(identity_ciphertext) AS tokens,
       count(DISTINCT identity_index) AS distinct_indexes FROM stays_guest;
SELECT conname, pg_get_constraintdef(oid) AS rule FROM pg_constraint
WHERE conrelid IN ('stays_guest'::regclass, 'reservations'::regclass)
ORDER BY conname;
