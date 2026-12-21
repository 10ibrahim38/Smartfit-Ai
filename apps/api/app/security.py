"""Publishable API keys (pk_live_ / pk_test_) and origin validation."""
import hashlib
import hmac
import secrets
from datetime import datetime, timezone
from typing import Optional, Tuple
from urllib.parse import urlsplit

from .models import KeyType

PREFIX_LEN = 16  # e.g. "pk_test_3f1b9d02" — stored in clear so the key can be looked up


def generate_key(key_type: KeyType) -> Tuple[str, str, str]:
    """Return (raw_key, prefix, sha256_hash). The raw key is shown to the merchant once only."""
    raw = f"pk_{key_type.value.lower()}_{secrets.token_hex(16)}"
    return raw, raw[:PREFIX_LEN], hash_key(raw)


def hash_key(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def key_matches(raw: str, stored_hash: str) -> bool:
    return hmac.compare_digest(hash_key(raw), stored_hash)


def normalize_origin(value: str) -> Optional[str]:
    """Return 'scheme://host[:port]' in lower case, or None if value is not a bare origin."""
    value = (value or "").strip().rstrip("/")
    parts = urlsplit(value)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    if parts.path or parts.query or parts.fragment or parts.username or parts.password:
        return None
    host = parts.hostname.lower()
    if "." not in host and host != "localhost":
        return None
    return f"{parts.scheme}://{host}" + (f":{parts.port}" if parts.port else "")


# ---------------------------------------------------------------- AM-07 key status
def as_utc(dt: datetime) -> datetime:
    """SQLite and PostgreSQL 'timestamp' columns return naive datetimes; every stored time is UTC."""
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def key_status(revoked_at: Optional[datetime], expires_at: Optional[datetime], at: Optional[datetime] = None) -> str:
    """active: works · expiring: rotated, still works until expires_at · expired / revoked: rejected (401)."""
    at = at or datetime.now(timezone.utc)
    if revoked_at is not None:
        return "revoked"
    if expires_at is not None:
        return "expiring" if as_utc(expires_at) > at else "expired"
    return "active"
