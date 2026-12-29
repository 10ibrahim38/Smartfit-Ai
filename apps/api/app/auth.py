"""Merchant authentication: FastAPI verifies the Firebase ID token on every request (AM-01)."""
from dataclasses import dataclass

from fastapi import Header, HTTPException, status

from . import config


@dataclass
class FirebaseUser:
    uid: str
    email: str
    email_verified: bool = True  # AM-06: invites are only accepted by an account whose email is verified


_firebase_ready = False


def _verify_with_firebase(token: str) -> FirebaseUser:
    global _firebase_ready
    import firebase_admin
    from firebase_admin import auth as fb_auth
    from firebase_admin import credentials
    from google.auth.credentials import AnonymousCredentials

    class NoCredentials(credentials.Base):
        """ID tokens are checked with Google's public keys, so no service account is needed on any host."""

        def get_credential(self):
            return AnonymousCredentials()

    if not _firebase_ready:
        if not firebase_admin._apps:
            firebase_admin.initialize_app(NoCredentials(), {"projectId": config.FIREBASE_PROJECT_ID})
        _firebase_ready = True
    try:
        decoded = fb_auth.verify_id_token(token)
    except Exception as err:  # expired, tampered or wrong project
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired sign-in. Please sign in again.") from err
    return FirebaseUser(uid=decoded["uid"], email=decoded.get("email", ""),
                        email_verified=bool(decoded.get("email_verified", False)))


def _verify_dev(token: str) -> FirebaseUser:
    # Local tests only: token format "dev:<uid>:<email>"
    parts = token.split(":", 2)
    if len(parts) != 3 or parts[0] != "dev" or not parts[1]:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired sign-in. Please sign in again.")
    return FirebaseUser(uid=parts[1], email=parts[2])


def current_user(authorization: str = Header(default="")) -> FirebaseUser:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign-in required.")
    token = authorization[len("Bearer "):].strip()
    if config.AUTH_MODE == "dev":
        return _verify_dev(token)
    return _verify_with_firebase(token)
