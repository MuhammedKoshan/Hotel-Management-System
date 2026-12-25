"""Initialize a new local environment or add both guest keys to a legacy one."""
from pathlib import Path
from secrets import token_urlsafe

from cryptography.fernet import Fernet
from dotenv import dotenv_values

base = Path(__file__).resolve().parent
path = base / ".env"
if not path.exists():
    sample = (base / ".env.example").read_text()
    with path.open("x") as output:
        output.write(sample.replace("DJANGO_SECRET_KEY=", "DJANGO_SECRET_KEY=" + token_urlsafe(48)))
path.chmod(0o600)
values = dotenv_values(path)
keys = ("GUEST_ENCRYPTION_KEY", "GUEST_INDEX_KEY")
if not any(values.get(key) for key in keys):
    # Never replace either key on a configured installation.
    lines = [line for line in path.read_text().splitlines() if line.strip() not in {k+"=" for k in keys}]
    lines.extend(key + "=" + Fernet.generate_key().decode() for key in keys)
    path.write_text("\n".join(lines) + "\n")
elif not all(values.get(key) for key in keys):
    raise SystemExit("Incomplete guest keys. Restore the original keys from backup.")
print("Check PostgreSQL settings in .env. Back up both guest keys securely before use.")
