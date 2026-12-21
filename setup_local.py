"""Create local settings without overwriting an existing configuration."""
from pathlib import Path
from secrets import token_urlsafe

base = Path(__file__).resolve().parent
path = base / ".env"
if not path.exists():
    sample = (base / ".env.example").read_text()
    with path.open("x") as output:
        output.write(sample.replace("DJANGO_SECRET_KEY=", "DJANGO_SECRET_KEY=" + token_urlsafe(48)))
    path.chmod(0o600)
print("Check the PostgreSQL settings in .env before migrating.")
