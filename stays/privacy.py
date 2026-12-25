"""Guest identity storage format v1. Keep these helpers available to migration 0004."""
import hmac

from cryptography.fernet import Fernet
from django.conf import settings
from django.core.exceptions import ValidationError


def protect(value):
    normalized = value.strip().upper()
    if not 1 <= len(normalized) <= 30:
        raise ValidationError("Use 1 to 30 characters for the identity number.")
    raw = normalized.encode()
    token = Fernet(settings.GUEST_ENCRYPTION_KEY).encrypt(raw).decode()
    fingerprint = hmac.digest(settings.GUEST_INDEX_KEY.encode(), raw, "sha256").hex()
    return token, fingerprint


def reveal(token):
    return Fernet(settings.GUEST_ENCRYPTION_KEY).decrypt(token.encode()).decode()
