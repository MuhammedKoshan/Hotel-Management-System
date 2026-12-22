# Hotel Management System

Django 5.2 and PostgreSQL. This is a local single-property application. All money is recorded in TRY and business dates use Europe/Istanbul.

## Using the hotel

1. Sign in as an administrator. Create room types and rooms, set service prices and manage staff accounts. On a fresh demonstration database you can optionally run `python manage.py demo_inventory` once to add six rooms and three services. It refuses to overwrite an existing catalog.
2. Sign in as a receptionist. Register a guest, search availability and confirm a booking. For a same-day demonstration use today as arrival and two days later as departure. A booking reserves nights up to the exclusive departure date. The agreed nightly rate survives price changes.
3. Open the booking, verify identity and check in. Add services, then record one or more payments actually received. The application records cash and externally approved cards. No card details are collected. The full booked duration is billed even for early departure.
4. Check out with a zero balance. Print or re-open the saved internal receipt under Invoices. Checkout automatically requests cleaning.
5. In the administrator cleaning queue assign the room. Sign in as the assigned housekeeper, start cleaning and confirm the checklist. Only completion makes the room available. An administrator can also request cleaning for a vacant room.
6. Open Daily report as administrator. Receipts and payments are grouped separately by their event dates. Occupancy reflects the current state.

The application does not process real card payments, calculate taxes, issue regulated fiscal documents, or handle refunds or deposits. Before external deployment use a restricted PostgreSQL runtime account, managed secrets, verified backups and HTTPS with appropriate cookie and transport settings. The original encryption and index keys are required when restoring existing data.

## Local setup

Use Python 3.12 and PostgreSQL 19 (tested locally). Python 3.9 is too old for this project. Use a new database named hotel owned by your local development user. Create it in pgAdmin or with createdb hotel. Keep unrelated project databases separate.

### macOS / Linux
From the folder containing manage.py run

    python3.12 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python setup_local.py

### Windows PowerShell

    py -3.12 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    python setup_local.py

### Both systems

Open the generated .env file. Set DB_USER, DB_PASSWORD and the other database parameters for your local PostgreSQL installation. Keep the generated secret private. Do not commit this file.

    python manage.py migrate
    python manage.py create_staff desk01 Receptionist
    python manage.py create_staff clean01 Housekeeping
    python manage.py create_staff admin01 Administrator
    python manage.py runserver

Choose your own passwords at the prompts. Visit http://127.0.0.1:8000/ and try one account at a time. There are no preconfigured credentials. Stop the local server with Ctrl+C. The project is configured only for local development.

## Checks

    python manage.py check
    python manage.py makemigrations --check
    python manage.py test

Tests require permission to create and drop a separate test database. Use a dedicated local test role. The test credentials inside accounts/tests.py exist only in the temporary test database.

## Security demonstration

See [the Turkish presentation guide](SECURITY_DEMO.md) and [read-only queries](HMS-demo.sql). For a fresh installation run setup_local.py before migrating. Existing encrypted databases require the original GUEST_ENCRYPTION_KEY and GUEST_INDEX_KEY. Back up these keys separately. Never regenerate them for a restored database.
