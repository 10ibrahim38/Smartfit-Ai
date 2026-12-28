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
