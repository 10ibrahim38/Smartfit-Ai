"""Runtime settings, read from environment variables (Cloud Run sets these)."""
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./smartfit.db")
# "firebase" in every deployed environment. "dev" accepts fake tokens and exists only for local tests.
AUTH_MODE = os.getenv("AUTH_MODE", "firebase")
FIREBASE_PROJECT_ID = os.getenv("FIREBASE_PROJECT_ID", "")
# Public Firebase web-app settings handed to the dashboard at runtime (not secrets).
FIREBASE_WEB_CONFIG = {
    "apiKey": os.getenv("FIREBASE_API_KEY", ""),
    "authDomain": os.getenv("FIREBASE_AUTH_DOMAIN", ""),
    "projectId": FIREBASE_PROJECT_ID,
    "appId": os.getenv("FIREBASE_APP_ID", ""),
}
POLICY_VERSION = os.getenv("POLICY_VERSION", "2026-11")
DEFAULT_MONTHLY_QUOTA = int(os.getenv("DEFAULT_MONTHLY_QUOTA", "1000"))
# WG-06: how long one visit lasts after the shopper's consent. Within it the widget can size the shopper on other
# product pages without asking again; after it the shopper starts from the 18+ check.
VISIT_HOURS = float(os.getenv("VISIT_HOURS", "2"))

# Fit-profile limits agreed for WG-03 (decision table DT7)
HEIGHT_CM_MIN, HEIGHT_CM_MAX = 120, 220
WEIGHT_KG_MIN, WEIGHT_KG_MAX = 35, 200

# Internal measurement service (services/measurement). On Cloud Run set MEASUREMENT_AUTH=gcp so the gateway sends
# a Google-signed ID token (the measurement service is deployed without public access).
# 127.0.0.1, not "localhost": on Windows "localhost" tries IPv6 first and adds about 2 s to each new connection.
MEASUREMENT_URL = os.getenv("MEASUREMENT_URL", "http://127.0.0.1:8001").rstrip("/")
MEASUREMENT_AUTH = os.getenv("MEASUREMENT_AUTH", "none")
MEASUREMENT_TIMEOUT_S = float(os.getenv("MEASUREMENT_TIMEOUT_S", "5"))
# Photo measuring (BM-01) takes longer, especially on a cold start of the service.
MEASUREMENT_PHOTO_TIMEOUT_S = float(os.getenv("MEASUREMENT_PHOTO_TIMEOUT_S", "15"))

# NFR-05 rate limits on /v1/widget/*: requests per minute as "per IP / per key" for each group of endpoints.
# Starting values chosen for Sprint 2, not measured; override e.g. RATE_LIMITS="photo=10/120,config=60/1200".
RATE_LIMIT_ENABLED = os.getenv("RATE_LIMIT_ENABLED", "1") == "1"
_DEFAULT_LIMITS = {"config": (60, 1200), "profile": (20, 600), "recommend": (20, 600), "photo": (10, 120)}


def _parse_limits(raw: str) -> dict:
    limits = dict(_DEFAULT_LIMITS)
    for part in filter(None, (p.strip() for p in raw.split(","))):
        name, _, value = part.partition("=")
        per_ip, _, per_key = value.partition("/")
        limits[name.strip()] = (int(per_ip), int(per_key))
    return limits


RATE_LIMITS = _parse_limits(os.getenv("RATE_LIMITS", ""))
# Requests with a missing, wrong or revoked key, per IP per minute (stops key guessing).
RATE_LIMIT_BAD_KEY_PER_IP = int(os.getenv("RATE_LIMIT_BAD_KEY_PER_IP", "30"))
# Proxies in front of the app that append to X-Forwarded-For (Cloud Run: 1). The client IP is the entry that many
# places from the end; earlier entries can be faked by the caller. 0 = use the connection's address.
TRUSTED_PROXY_HOPS = int(os.getenv("TRUSTED_PROXY_HOPS", "1"))
