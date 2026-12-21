"""Merchant dashboard API — stories AM-01, AM-02, AM-03, AM-07. Every endpoint here is for the store owner only
(AM-06: a staff member gets 403)."""
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, func, select

from .. import config
from ..auth import FirebaseUser, current_user
from ..db import get_session
from ..models import AllowedDomain, ApiKey, KeyType, Merchant, ShopperSession, Store, StoreMember
from ..schemas import (
    DomainIn,
    DomainOut,
    KeyCreated,
    KeyIn,
    KeyOut,
    KeyRotated,
    MerchantOut,
    RegisterIn,
    StoreIn,
    StoreOut,
    StoreOverview,
)
from ..security import as_utc, generate_key, key_status, normalize_origin

router = APIRouter(prefix="/v1", tags=["merchant"])
OWNER_ONLY = "Only the store owner can do this."


def current_merchant(user: FirebaseUser = Depends(current_user), db: Session = Depends(get_session)) -> Merchant:
    merchant = db.exec(select(Merchant).where(Merchant.firebase_uid == user.uid)).first()
    if merchant is None:
        if db.exec(select(StoreMember).where(StoreMember.firebase_uid == user.uid)).first():
            raise HTTPException(status.HTTP_403_FORBIDDEN, OWNER_ONLY)
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Merchant account not registered.")
    return merchant


def public_base(request: Request) -> str:
    """This service's public address (https behind Cloud Run's proxy)."""
    base = str(request.base_url).rstrip("/")
    if request.headers.get("x-forwarded-proto") == "https":
        base = base.replace("http://", "https://", 1)
    return base


def owned_store(store_id: uuid.UUID, merchant: Merchant, db: Session) -> Store:
    store = db.get(Store, store_id)
    if store is None or store.merchant_id != merchant.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Store not found.")
    return store


# ---------------------------------------------------------------- AM-01
@router.post("/merchants/register", response_model=MerchantOut, status_code=201)
def register_merchant(body: RegisterIn, user: FirebaseUser = Depends(current_user), db: Session = Depends(get_session)):
    if db.exec(select(Merchant).where(Merchant.firebase_uid == user.uid)).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "This account is already registered.")
    if db.exec(select(StoreMember).where(StoreMember.firebase_uid == user.uid)).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "This account is already staff of a store.")
    merchant = Merchant(firebase_uid=user.uid, business_name=body.business_name, email=user.email)
    db.add(merchant)
    db.commit()
    db.refresh(merchant)
    return merchant


@router.get("/merchants/me", response_model=MerchantOut)
def me(merchant: Merchant = Depends(current_merchant)):
    return merchant


# ---------------------------------------------------------------- AM-02
@router.post("/stores", response_model=StoreOut, status_code=201)
def connect_store(body: StoreIn, merchant: Merchant = Depends(current_merchant), db: Session = Depends(get_session)):
    store = Store(merchant_id=merchant.id, store_name=body.store_name.strip(), platform=body.platform,
                  monthly_quota=config.DEFAULT_MONTHLY_QUOTA)
    db.add(store)
    db.commit()
    db.refresh(store)
    return store


@router.get("/stores", response_model=List[StoreOut])
def list_stores(merchant: Merchant = Depends(current_merchant), db: Session = Depends(get_session)):
    return db.exec(select(Store).where(Store.merchant_id == merchant.id).order_by(col(Store.created_at))).all()


# ---------------------------------------------------------------- AM-02 keys, AM-07 rotate / revoke
ROTATION_GRACE = timedelta(hours=24)  # the old key keeps working this long after a rotation


def key_out(key: ApiKey) -> KeyOut:
    # Times are stored as UTC without a zone; send them with one so browsers don't read them as local time.
    times = {f: as_utc(v) for f in ("created_at", "revoked_at", "expires_at") if (v := getattr(key, f)) is not None}
    return KeyOut(**{**key.model_dump(), **times}, status=key_status(key.revoked_at, key.expires_at))


def owned_key(store: Store, key_id: uuid.UUID, db: Session) -> ApiKey:
    key = db.get(ApiKey, key_id)
    if key is None or key.store_id != store.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Key not found.")
    return key


def insert_key(db: Session, store: Store, key_type: KeyType, old: Optional[ApiKey] = None) -> Tuple[ApiKey, str]:
    """Adds a new key; when rotating, the old key's expiry is saved in the same transaction."""
    for _ in range(3):  # the lookup prefix is unique; retry on the (very unlikely) collision
        raw, prefix, key_hash = generate_key(key_type)
        key = ApiKey(store_id=store.id, key_type=key_type, key_prefix=prefix, key_hash=key_hash)
        db.add(key)
        if old is not None:
            old.expires_at = datetime.now(timezone.utc) + ROTATION_GRACE
            db.add(old)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            continue
        db.refresh(key)
        return key, raw
    raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Could not generate a unique key. Please try again.")


@router.post("/stores/{store_id}/keys", response_model=KeyCreated, status_code=201)
def create_key(store_id: uuid.UUID, body: KeyIn, merchant: Merchant = Depends(current_merchant),
               db: Session = Depends(get_session)):
    store = owned_store(store_id, merchant, db)
    key, raw = insert_key(db, store, body.key_type)
    return KeyCreated(**key_out(key).model_dump(), raw_key=raw)


@router.get("/stores/{store_id}/keys", response_model=List[KeyOut])
def list_keys(store_id: uuid.UUID, merchant: Merchant = Depends(current_merchant),
              db: Session = Depends(get_session)):
    store = owned_store(store_id, merchant, db)
    keys = db.exec(select(ApiKey).where(ApiKey.store_id == store.id).order_by(col(ApiKey.created_at))).all()
    return [key_out(k) for k in keys]


@router.post("/stores/{store_id}/keys/{key_id}/rotate", response_model=KeyRotated, status_code=201)
def rotate_key(store_id: uuid.UUID, key_id: uuid.UUID, merchant: Merchant = Depends(current_merchant),
               db: Session = Depends(get_session)):
    """New key of the same type; the old one keeps working for 24 hours so the store can swap it without downtime."""
    store = owned_store(store_id, merchant, db)
    old = owned_key(store, key_id, db)
    if key_status(old.revoked_at, old.expires_at) != "active":
        raise HTTPException(status.HTTP_409_CONFLICT, "Only an active key can be rotated.")
    key, raw = insert_key(db, store, old.key_type, old=old)
    db.refresh(old)
    assert old.expires_at is not None
    return KeyRotated(**key_out(key).model_dump(), raw_key=raw, old_key_id=old.id,
                      old_key_expires_at=as_utc(old.expires_at))


@router.post("/stores/{store_id}/keys/{key_id}/revoke", response_model=KeyOut)
def revoke_key(store_id: uuid.UUID, key_id: uuid.UUID, merchant: Merchant = Depends(current_merchant),
               db: Session = Depends(get_session)):
    """Blocks the key immediately (also ends a rotation's grace period). Revoking twice changes nothing."""
    store = owned_store(store_id, merchant, db)
    key = owned_key(store, key_id, db)
    if key.revoked_at is None:
        key.revoked_at = datetime.now(timezone.utc)
        db.add(key)
        db.commit()
        db.refresh(key)
    return key_out(key)


@router.post("/stores/{store_id}/domains", response_model=DomainOut, status_code=201)
def add_domain(store_id: uuid.UUID, body: DomainIn, merchant: Merchant = Depends(current_merchant),
               db: Session = Depends(get_session)):
    store = owned_store(store_id, merchant, db)
    origin = normalize_origin(body.origin)
    if origin is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            "Enter a valid origin such as https://shop.example (scheme and host only).")
    exists = db.exec(select(AllowedDomain).where(AllowedDomain.store_id == store.id,
                                                 AllowedDomain.origin == origin)).first()
    if exists:
        raise HTTPException(status.HTTP_409_CONFLICT, "Origin already on the allow-list.")
    domain = AllowedDomain(store_id=store.id, origin=origin)
    db.add(domain)
    try:
        db.commit()
    except IntegrityError as err:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Origin already on the allow-list.") from err
    db.refresh(domain)
    return domain


@router.get("/stores/{store_id}/domains", response_model=List[DomainOut])
def list_domains(store_id: uuid.UUID, merchant: Merchant = Depends(current_merchant),
                 db: Session = Depends(get_session)):
    store = owned_store(store_id, merchant, db)
    query = select(AllowedDomain).where(AllowedDomain.store_id == store.id).order_by(col(AllowedDomain.added_at))
    return db.exec(query).all()


@router.delete("/stores/{store_id}/domains/{domain_id}", status_code=204)
def remove_domain(store_id: uuid.UUID, domain_id: uuid.UUID, merchant: Merchant = Depends(current_merchant),
                  db: Session = Depends(get_session)):
    store = owned_store(store_id, merchant, db)
    domain = db.get(AllowedDomain, domain_id)
    if domain is None or domain.store_id != store.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Domain not found.")
    db.delete(domain)
    db.commit()


# ---------------------------------------------------------------- AM-03
@router.get("/stores/overview", response_model=StoreOverview)
def overview(request: Request, merchant: Merchant = Depends(current_merchant), db: Session = Depends(get_session)):
    store = db.exec(select(Store).where(Store.merchant_id == merchant.id).order_by(col(Store.created_at))).first()
    if store is None:
        return StoreOverview(store=None)
    month_start = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    used = db.exec(select(func.count()).select_from(ShopperSession).where(
        ShopperSession.store_id == store.id, ShopperSession.created_at >= month_start)).one()
    all_keys = db.exec(select(ApiKey).where(ApiKey.store_id == store.id).order_by(col(ApiKey.created_at))).all()
    keys = [k for k in all_keys if key_status(k.revoked_at, k.expires_at) in ("active", "expiring")]
    domains = db.exec(select(func.count()).select_from(AllowedDomain).where(AllowedDomain.store_id == store.id)).one()
    base = public_base(request)
    key_hint = f"{keys[-1].key_prefix}…" if keys else "YOUR_PUBLISHABLE_KEY"
    snippet = f'<script async src="{base}/widget.js" data-key="{key_hint}"></script>'
    return StoreOverview(store=StoreOut(**store.model_dump()), embed_snippet=snippet, quota_used=used,
                         quota_limit=store.monthly_quota, allowed_domains=domains, active_keys=len(keys))
