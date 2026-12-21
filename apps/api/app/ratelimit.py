"""NFR-05: request limits per IP address and per publishable key on the widget endpoints (/v1/widget/*).

Each request adds 1 to two counters for the current one-minute window: one for the caller's IP and one for the
store's key, both per group of endpoints (config, profile, recommend, photo). If either is over its limit the
request is refused with 429 Too Many Requests and a Retry-After header. Requests that fail with 401 (missing,
wrong or revoked key) also count against the IP, so guessing keys is capped.

Counters live in the database, so the limits hold when Cloud Run runs several copies of the app.
"""
import time
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlmodel import Session
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from . import config, i18n
from .db import engine
from .models import RateLimitCounter
from .security import PREFIX_LEN

PREFIX = "/v1/widget/"
KEEP_MINUTES = 5
_last_cleanup = 0.0


def group(path: str) -> str:
    """Which limit applies to this widget path."""
    rest = path[len(PREFIX):].strip("/")
    if rest == "config":
        return "config"
    if rest == "recommendation/photo":
        return "photo"
    if rest in ("recommendation", "recommendation/again", "kids/recommendation"):
        return "recommend"
    return "profile"  # consent, sessions and anything added later


def client_ip(request: Request) -> str:
    hops = config.TRUSTED_PROXY_HOPS
    forwarded = request.headers.get("x-forwarded-for")
    if hops > 0 and forwarded:
        parts = [p.strip() for p in forwarded.split(",") if p.strip()]
        if parts:
            return parts[max(0, len(parts) - hops)]
    return request.client.host if request.client else "unknown"


def window() -> tuple[datetime, int]:
    """Start of the current minute (UTC, stored without time zone like the other tables) and seconds left in it."""
    now = datetime.now(timezone.utc)
    start = now.replace(second=0, microsecond=0)
    left = 60 - now.second
    return start.replace(tzinfo=None), max(1, left)


def hit(db: Session, bucket: str, start: datetime, add: int = 1) -> int:
    """Adds to the bucket's counter for this window and returns the new count (one statement, safe under load)."""
    insert = pg_insert if engine.dialect.name == "postgresql" else sqlite_insert
    table = RateLimitCounter.__table__  # type: ignore[attr-defined]
    upsert = insert(table).values(bucket=bucket[:120], window_start=start, count=add).on_conflict_do_update(
        index_elements=["bucket", "window_start"], set_={"count": table.c.count + add})
    return int(db.execute(upsert.returning(table.c.count)).scalar_one())


def count(db: Session, bucket: str, start: datetime) -> int:
    row = db.get(RateLimitCounter, (bucket[:120], start))
    return row.count if row else 0


def cleanup(db: Session, start: datetime) -> None:
    """Once a minute per app copy: delete windows older than KEEP_MINUTES."""
    global _last_cleanup
    if time.monotonic() - _last_cleanup < 60:
        return
    _last_cleanup = time.monotonic()
    db.execute(delete(RateLimitCounter).where(
        RateLimitCounter.window_start < start - timedelta(minutes=KEEP_MINUTES)))  # type: ignore[arg-type]


def too_many(retry_after: int, lang: str = "en") -> JSONResponse:
    return JSONResponse({"detail": i18n.too_many(retry_after, lang)},
                        status_code=429, headers={"Retry-After": str(retry_after)})


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if (not config.RATE_LIMIT_ENABLED or request.method == "OPTIONS"
                or not request.url.path.startswith(PREFIX)):
            return await call_next(request)
        name = group(request.url.path)
        per_ip, per_key = config.RATE_LIMITS[name]
        ip = client_ip(request)
        key: Optional[str] = request.query_params.get("key")
        start, left = window()

        with Session(engine) as db:
            cleanup(db, start)
            over = count(db, f"badkey:{ip}", start) >= config.RATE_LIMIT_BAD_KEY_PER_IP
            over = hit(db, f"ip:{name}:{ip}", start) > per_ip or over
            if key:
                # The key's public prefix identifies the store's key without storing the full key.
                over = hit(db, f"key:{name}:{key[:PREFIX_LEN]}", start) > per_key or over
            db.commit()
        if over:
            return too_many(left, i18n.lang_of(request.headers.get("accept-language")))

        response = await call_next(request)
        if response.status_code == 401:
            with Session(engine) as db:
                hit(db, f"badkey:{ip}", start)
                db.commit()
        return response
