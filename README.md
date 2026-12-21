# Hotel Management System — first implementation milestone

SBTÜ Software Engineering · Django 5.2 · PostgreSQL

This starter implements login, logout, three roles, an interactive account creation command and role-protected workspace previews. Inventory, stays, billing and housekeeping are app skeletons. Operational CRUD and UI account administration are pending. Django's built-in authentication adds framework fields and tables to the logical design. Hotel permissions use Staff.role only.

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

## Code walkthrough

1. config/settings.py registers accounts.Staff before the first migration.
2. accounts/models.py defines Role and Staff. The second migration seeds the three roles.
3. config/urls.py connects login and logout to Django's built-in views.
4. accounts/views.py enforces current permissions on every workspace request.
5. templates/ contains the shared page, sign-in form and workspace preview.

## Git collaboration

The ZIP is a source snapshot. To restore the initial Git commit instead, from the parent of this extracted folder run

    git clone hotel-management-system/starter.bundle hms-work
    cd hms-work

Work inside hms-work and follow local setup there. The initial commit is attributed to the starter generator. Each student should use their own Git identity for their contributions. The clone initially points to the local bundle. After creating an empty team repository, replace YOUR_ACCOUNT with the actual owner.

    git remote set-url origin https://github.com/YOUR_ACCOUNT/hotel-management-system.git
    git push -u origin main

## Next milestone

Implement RoomType and Room in inventory, with unique room numbers, positive capacity and nonnegative rates. Enforce the administrator role for changes and test the restrictions before moving to bookings.
