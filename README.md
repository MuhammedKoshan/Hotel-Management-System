# Hotel Management System — front desk milestone

SBTÜ Software Engineering · Django 5.2 · PostgreSQL

Receptionists can register and search guests, view stay history, check availability, review a quote, confirm or edit a reservation, and cancel an unpaid booking. Start from the Guest directory and select Book for this guest. Administrators maintain room types, prices and rooms and have read-only access to guests and bookings. Housekeeping has a separate workspace.

Bookings reserve one room from arrival through the night before departure. PostgreSQL prevents overlapping active stays. Editing a reservation retains its agreed nightly price. A guest with reservation history cannot be deleted. Billing is pending, so balances are estimates.

## Local setup

Use Python 3.12 and PostgreSQL 16 (tested versions). Python 3.9 is too old for this project. Use a new database named hotel owned by your local development user. Create it in pgAdmin or with createdb hotel. Keep unrelated project databases separate.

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

## Next milestones

Implement check-in and checkout, service orders and payments, housekeeping assignments and staff administration. Use individual Git identities and preserve team contributions when merging branches.

## Security demonstration

See [the Turkish presentation guide](SECURITY_DEMO.md) and [read-only queries](HMS-demo.sql). For a fresh installation run setup_local.py before migrating. Existing encrypted databases require the original GUEST_ENCRYPTION_KEY and GUEST_INDEX_KEY. Back up these keys separately. Never regenerate them for a restored database.
