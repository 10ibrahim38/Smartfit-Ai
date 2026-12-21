"""Public storefront-widget API — stories WG-01, WG-02, WG-03.

Every call carries ?key=<publishable key>; the browser's Origin header must be on the store's allow-list
(decision table DT3): no/unknown/revoked key -> 401, origin not allowed -> 403.
"""
import secrets
from typing import Optional
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from .. import config
from ..db import get_session
from ..models import AllowedDomain, ApiKey, ConsentRecord, ShopperSession, Store
from ..schemas import ConsentIn, ConsentOut, SessionIn, SessionOut, WidgetConfig
from ..security import PREFIX_LEN, key_matches, key_status, normalize_origin

router = APIRouter(prefix="/v1/widget", tags=["widget"])


def resolve_store(db: Session, raw_key: Optional[str], origin: Optional[str]) -> Store:
    if not raw_key:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Publishable key missing.")
    key = db.exec(select(ApiKey).where(ApiKey.key_prefix == raw_key[:PREFIX_LEN])).first()
    if (key is None or key_status(key.revoked_at, key.expires_at) in ("revoked", "expired")
            or not key_matches(raw_key, key.key_hash)):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or revoked publishable key.")
    norm = normalize_origin(origin or "")
    allowed = norm and db.exec(select(AllowedDomain).where(AllowedDomain.store_id == key.store_id,
                                                           AllowedDomain.origin == norm)).first()
    if not allowed:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Origin not allowed for this key.")
    store = db.get(Store, key.store_id)
    if store is None:  # cannot happen while the foreign key holds; never return a key without its store
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or revoked publishable key.")
    return store


def request_origin(origin: Optional[str], referer: Optional[str]) -> Optional[str]:
    """Browsers omit Origin on same-origin GETs (e.g. the hosted demo store), so fall back to the Referer's origin."""
    if origin:
        return origin
    if referer:
        parts = urlsplit(referer)
        return f"{parts.scheme}://{parts.netloc}" if parts.scheme and parts.netloc else None
    return None


def widget_store(key: Optional[str] = Query(default=None), origin: Optional[str] = Header(default=None),
                 referer: Optional[str] = Header(default=None), db: Session = Depends(get_session)) -> Store:
    return resolve_store(db, key, request_origin(origin, referer))


@router.get("/config", response_model=WidgetConfig)
def widget_config(store: Store = Depends(widget_store)):
    return WidgetConfig(store_name=store.store_name, policy_version=config.POLICY_VERSION)


@router.post("/consent", response_model=ConsentOut, status_code=201)
def record_consent(body: ConsentIn, store: Store = Depends(widget_store), db: Session = Depends(get_session)):
    if not body.age_confirmed:  # the widget never sends this; under-18 shoppers are stopped before consent
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Only adults (18+) can give consent.")
    record = ConsentRecord(store_id=store.id, consent_token=secrets.token_urlsafe(24),
                           policy_version=body.policy_version, age_confirmed=True)
    db.add(record)
    db.commit()
    return ConsentOut(consent_token=record.consent_token)


@router.post("/sessions", response_model=SessionOut, status_code=201)
def create_session(body: SessionIn, store: Store = Depends(widget_store), db: Session = Depends(get_session)):
    consent = db.exec(select(ConsentRecord).where(ConsentRecord.consent_token == body.consent_token)).first()
    if consent is None or consent.store_id != store.id or not consent.age_confirmed:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED,
                            "Consent missing or expired. Please restart from the 18+ check.")
    session = ShopperSession(consent_id=consent.id, store_id=store.id, height_cm=body.height_cm,
                             weight_kg=body.weight_kg, age_bracket=body.age_bracket, gender=body.gender,
                             fit_preference=body.fit_preference)
    db.add(session)
    try:
        db.commit()
    except IntegrityError as err:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "A profile was already saved for this consent.") from err
    return SessionOut(session_id=session.id)
