"""Merchant dashboard API — stories AM-01, AM-02, AM-03."""
import uuid
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, func, select

from .. import config
from ..auth import FirebaseUser, current_user
from ..db import get_session
from ..models import AllowedDomain, ApiKey, Merchant, ShopperSession, Store
from ..schemas import (
    DomainIn,
    DomainOut,
    KeyCreated,
    KeyIn,
    KeyOut,
    MerchantOut,
    RegisterIn,
    StoreIn,
    StoreOut,
    StoreOverview,
)
from ..security import generate_key, normalize_origin

router = APIRouter(prefix="/v1", tags=["merchant"])


def current_merchant(user: FirebaseUser = Depends(current_user), db: Session = Depends(get_session)) -> Merchant:
    merchant = db.exec(select(Merchant).where(Merchant.firebase_uid == user.uid)).first()
    if merchant is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Merchant account not registered.")
    return merchant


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


@router.post("/stores/{store_id}/keys", response_model=KeyCreated, status_code=201)
def create_key(store_id: uuid.UUID, body: KeyIn, merchant: Merchant = Depends(current_merchant),
               db: Session = Depends(get_session)):
    store = owned_store(store_id, merchant, db)
    for _ in range(3):  # the lookup prefix is unique; retry on the (very unlikely) collision
        raw, prefix, key_hash = generate_key(body.key_type)
        key = ApiKey(store_id=store.id, key_type=body.key_type, key_prefix=prefix, key_hash=key_hash)
        db.add(key)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            continue
        db.refresh(key)
        return KeyCreated(**key.model_dump(), raw_key=raw)
    raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Could not generate a unique key. Please try again.")


@router.get("/stores/{store_id}/keys", response_model=List[KeyOut])
def list_keys(store_id: uuid.UUID, merchant: Merchant = Depends(current_merchant),
              db: Session = Depends(get_session)):
    store = owned_store(store_id, merchant, db)
    return db.exec(select(ApiKey).where(ApiKey.store_id == store.id).order_by(col(ApiKey.created_at))).all()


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
    keys = db.exec(select(ApiKey).where(ApiKey.store_id == store.id, col(ApiKey.revoked_at).is_(None))
                   .order_by(col(ApiKey.created_at))).all()
    domains = db.exec(select(func.count()).select_from(AllowedDomain).where(AllowedDomain.store_id == store.id)).one()
    base = str(request.base_url).rstrip("/")
    if request.headers.get("x-forwarded-proto") == "https":
        base = base.replace("http://", "https://", 1)
    key_hint = f"{keys[-1].key_prefix}…" if keys else "YOUR_PUBLISHABLE_KEY"
    snippet = f'<script async src="{base}/widget.js" data-key="{key_hint}"></script>'
    return StoreOverview(store=StoreOut(**store.model_dump()), embed_snippet=snippet, quota_used=used,
                         quota_limit=store.monthly_quota, allowed_domains=domains, active_keys=len(keys))
