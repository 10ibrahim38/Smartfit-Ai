"""Store staff — story AM-06. The owner invites staff with a one-time link; staff join as Merchandisers.

Roles: the owner (Store.merchant_id) can do everything. A merchandiser can only use the size chart endpoints;
every other dashboard endpoint answers 403 (see merchant.current_merchant). An invite link works once, for 7 days,
and only for a signed-in account with the invited, verified email. Only the SHA-256 of the link's token is stored.
"""
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from ..auth import FirebaseUser, current_user
from ..db import get_session
from ..models import Merchant, StaffRole, Store, StoreInvite, StoreMember
from ..schemas import AcceptIn, InviteCreated, InviteIn, InviteOut, InvitePreview, MemberOut, MeOut, StoreOut
from ..security import as_utc, hash_key
from .merchant import current_merchant, owned_store, public_base

router = APIRouter(prefix="/v1", tags=["team"])

INVITE_DAYS = 7
MAX_MEMBERS = 20


def _now() -> datetime:
    return datetime.now(timezone.utc)


def first_store(db: Session, merchant: Merchant) -> Optional[Store]:
    return db.exec(select(Store).where(Store.merchant_id == merchant.id).order_by(col(Store.created_at))).first()


def membership(db: Session, uid: str) -> Optional[StoreMember]:
    return db.exec(select(StoreMember).where(StoreMember.firebase_uid == uid)).first()


def chart_store(store_id: uuid.UUID, user: FirebaseUser, db: Session) -> Store:
    """The store, if the signed-in account is its owner or one of its merchandisers (size chart endpoints)."""
    store = db.get(Store, store_id)
    if store is not None:
        merchant = db.exec(select(Merchant).where(Merchant.firebase_uid == user.uid)).first()
        if merchant is not None and store.merchant_id == merchant.id:
            return store
        member = membership(db, user.uid)
        if member is not None and member.store_id == store.id:
            return store
    raise HTTPException(status.HTTP_404_NOT_FOUND, "Store not found.")


def invite_state(invite: StoreInvite) -> str:
    if invite.accepted_at:
        return "used"
    if invite.cancelled_at:
        return "cancelled"
    return "expired" if as_utc(invite.expires_at) <= _now() else "pending"


def invite_out(invite: StoreInvite) -> InviteOut:
    return InviteOut(id=invite.id, email=invite.email, role=invite.role, created_at=invite.created_at,
                     expires_at=invite.expires_at, status=invite_state(invite))


def me_for(db: Session, user: FirebaseUser) -> MeOut:
    merchant = db.exec(select(Merchant).where(Merchant.firebase_uid == user.uid)).first()
    if merchant is not None:
        store = first_store(db, merchant)
        return MeOut(email=merchant.email, role="OWNER", business_name=merchant.business_name,
                     store=StoreOut(**store.model_dump()) if store else None)
    member = membership(db, user.uid)
    if member is not None:
        store = db.get(Store, member.store_id)
        owner = db.get(Merchant, store.merchant_id) if store else None
        return MeOut(email=member.email, role=member.role.value, business_name=owner.business_name if owner else "",
                     store=StoreOut(**store.model_dump()) if store else None)
    raise HTTPException(status.HTTP_404_NOT_FOUND, "Merchant account not registered.")


# ---------------------------------------------------------------- who am I
@router.get("/me", response_model=MeOut)
def me(user: FirebaseUser = Depends(current_user), db: Session = Depends(get_session)):
    return me_for(db, user)


# ---------------------------------------------------------------- invites (owner only)
@router.post("/stores/{store_id}/invites", response_model=InviteCreated, status_code=201)
def create_invite(store_id: uuid.UUID, body: InviteIn, request: Request,
                  merchant: Merchant = Depends(current_merchant), db: Session = Depends(get_session)):
    store = owned_store(store_id, merchant, db)
    if body.email == merchant.email.lower():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "That is your own email: you are already the owner.")
    members = db.exec(select(StoreMember).where(StoreMember.store_id == store.id)).all()
    if any(m.email.lower() == body.email for m in members):
        raise HTTPException(status.HTTP_409_CONFLICT, "This person is already in your team.")
    if len(members) >= MAX_MEMBERS:
        raise HTTPException(status.HTTP_409_CONFLICT, f"A store can have up to {MAX_MEMBERS} staff members.")
    open_invites = db.exec(select(StoreInvite).where(StoreInvite.store_id == store.id, StoreInvite.email == body.email,
                                                     col(StoreInvite.accepted_at).is_(None),
                                                     col(StoreInvite.cancelled_at).is_(None))).all()
    if any(invite_state(i) == "pending" for i in open_invites):
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "This email already has a pending invite. Cancel it first to make a new link.")
    token = secrets.token_urlsafe(32)
    invite = StoreInvite(store_id=store.id, email=body.email, role=StaffRole.MERCHANDISER,
                         token_hash=hash_key(token), expires_at=_now() + timedelta(days=INVITE_DAYS))
    db.add(invite)
    db.commit()
    db.refresh(invite)
    # The token goes after "#", so browsers never send it to a server (it stays out of request logs).
    url = f"{public_base(request)}/invite/#token={token}"
    return InviteCreated(**invite_out(invite).model_dump(), invite_url=url)


@router.get("/stores/{store_id}/invites", response_model=List[InviteOut])
def list_invites(store_id: uuid.UUID, merchant: Merchant = Depends(current_merchant),
                 db: Session = Depends(get_session)):
    store = owned_store(store_id, merchant, db)
    invites = db.exec(select(StoreInvite).where(StoreInvite.store_id == store.id,
                                                col(StoreInvite.accepted_at).is_(None),
                                                col(StoreInvite.cancelled_at).is_(None))
                      .order_by(col(StoreInvite.created_at).desc())).all()
    return [invite_out(i) for i in invites]


@router.delete("/stores/{store_id}/invites/{invite_id}", status_code=204)
def cancel_invite(store_id: uuid.UUID, invite_id: uuid.UUID, merchant: Merchant = Depends(current_merchant),
                  db: Session = Depends(get_session)):
    store = owned_store(store_id, merchant, db)
    invite = db.get(StoreInvite, invite_id)
    if invite is None or invite.store_id != store.id or invite.accepted_at:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Invite not found.")
    if not invite.cancelled_at:
        invite.cancelled_at = _now()
        db.add(invite)
        db.commit()


# ---------------------------------------------------------------- members (owner only)
@router.get("/stores/{store_id}/members", response_model=List[MemberOut])
def list_members(store_id: uuid.UUID, merchant: Merchant = Depends(current_merchant),
                 db: Session = Depends(get_session)):
    store = owned_store(store_id, merchant, db)
    return db.exec(select(StoreMember).where(StoreMember.store_id == store.id)
                   .order_by(col(StoreMember.added_at))).all()


@router.delete("/stores/{store_id}/members/{member_id}", status_code=204)
def remove_member(store_id: uuid.UUID, member_id: uuid.UUID, merchant: Merchant = Depends(current_merchant),
                  db: Session = Depends(get_session)):
    """Access ends at once: every request checks membership. (The owner is not a member row and can't be removed.)"""
    store = owned_store(store_id, merchant, db)
    member = db.get(StoreMember, member_id)
    if member is None or member.store_id != store.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Team member not found.")
    db.delete(member)
    db.commit()


# ---------------------------------------------------------------- joining
def find_invite(db: Session, token: str) -> StoreInvite:
    invite = db.exec(select(StoreInvite).where(StoreInvite.token_hash == hash_key(token))).first()
    if invite is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND,
                            "This invite link is not valid. Ask the store owner for a new one.")
    return invite


@router.get("/invites/preview", response_model=InvitePreview)
def preview_invite(token: str = Query(min_length=10, max_length=200), db: Session = Depends(get_session)):
    """Lets the join page say which store the link is for before the person signs in."""
    invite = find_invite(db, token)
    store = db.get(Store, invite.store_id)
    return InvitePreview(store_name=store.store_name if store else "", email=invite.email, status=invite_state(invite))


@router.post("/invites/accept", response_model=MeOut)
def accept_invite(body: AcceptIn, user: FirebaseUser = Depends(current_user), db: Session = Depends(get_session)):
    invite = find_invite(db, body.token)
    state = invite_state(invite)
    if state != "pending":
        words = {"used": "has already been used", "cancelled": "was cancelled", "expired": "has expired"}[state]
        raise HTTPException(status.HTTP_410_GONE, f"This invite {words}. Ask the store owner for a new one.")
    if user.email.lower() != invite.email:
        raise HTTPException(status.HTTP_403_FORBIDDEN,
                            f"This invite is for {invite.email}. Sign in with that email to accept it.")
    if not user.email_verified:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Please verify your email address first.")
    if db.exec(select(Merchant).where(Merchant.firebase_uid == user.uid)).first():
        raise HTTPException(status.HTTP_409_CONFLICT,
                            "This account already has its own merchant account. Use a different account to join.")
    if membership(db, user.uid):
        raise HTTPException(status.HTTP_409_CONFLICT, "This account is already part of a store team.")
    invite.accepted_at = _now()
    db.add(invite)
    db.add(StoreMember(store_id=invite.store_id, firebase_uid=user.uid, email=invite.email, role=invite.role))
    try:
        db.commit()
    except IntegrityError as err:  # the same account accepted twice at the same moment
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "This account is already part of a store team.") from err
    return me_for(db, user)
