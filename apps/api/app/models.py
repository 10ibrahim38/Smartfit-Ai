"""Domain classes from the Sprint 1 Design Class Diagram (Part A and Part B)."""
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from sqlmodel import Field, SQLModel, UniqueConstraint


def now() -> datetime:
    return datetime.now(timezone.utc)


class PlatformType(str, Enum):
    SHOPIFY = "SHOPIFY"
    WOOCOMMERCE = "WOOCOMMERCE"
    CUSTOM = "CUSTOM"


class StoreStatus(str, Enum):
    PENDING = "PENDING"
    CONNECTED = "CONNECTED"
    DISABLED = "DISABLED"


class KeyType(str, Enum):
    LIVE = "LIVE"
    TEST = "TEST"


class AgeBracket(str, Enum):
    AGE_18_24 = "18-24"
    AGE_25_34 = "25-34"
    AGE_35_44 = "35-44"
    AGE_45_54 = "45-54"
    AGE_55_PLUS = "55+"


class Gender(str, Enum):
    FEMALE = "FEMALE"
    MALE = "MALE"
    PREFER_NOT_TO_SAY = "PREFER_NOT_TO_SAY"


class FitPreference(str, Enum):
    SLIM = "SLIM"
    REGULAR = "REGULAR"
    LOOSE = "LOOSE"


class Merchant(SQLModel, table=True):
    __tablename__ = "merchants"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    firebase_uid: str = Field(index=True, unique=True, max_length=128)
    business_name: str = Field(max_length=120)
    email: str = Field(max_length=254)
    created_at: datetime = Field(default_factory=now)


class Store(SQLModel, table=True):
    __tablename__ = "stores"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    merchant_id: uuid.UUID = Field(foreign_key="merchants.id", index=True)
    store_name: str = Field(max_length=120)
    platform: PlatformType
    status: StoreStatus = StoreStatus.CONNECTED
    monthly_quota: int = 1000
    created_at: datetime = Field(default_factory=now)


class ApiKey(SQLModel, table=True):
    __tablename__ = "api_keys"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    store_id: uuid.UUID = Field(foreign_key="stores.id", index=True)
    key_type: KeyType
    key_prefix: str = Field(index=True, unique=True, max_length=24)
    key_hash: str = Field(max_length=64)
    created_at: datetime = Field(default_factory=now)
    revoked_at: Optional[datetime] = None


class AllowedDomain(SQLModel, table=True):
    __tablename__ = "allowed_domains"
    __table_args__ = (UniqueConstraint("store_id", "origin"),)
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    store_id: uuid.UUID = Field(foreign_key="stores.id", index=True)
    origin: str = Field(max_length=255)
    added_at: datetime = Field(default_factory=now)


class ConsentRecord(SQLModel, table=True):
    __tablename__ = "consent_records"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    store_id: uuid.UUID = Field(foreign_key="stores.id", index=True)
    consent_token: str = Field(index=True, unique=True, max_length=64)
    policy_version: str = Field(max_length=20)
    age_confirmed: bool = True
    accepted_at: datetime = Field(default_factory=now)


class ShopperSession(SQLModel, table=True):
    __tablename__ = "shopper_sessions"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    consent_id: uuid.UUID = Field(foreign_key="consent_records.id", unique=True)
    store_id: uuid.UUID = Field(foreign_key="stores.id", index=True)
    height_cm: float
    weight_kg: float
    age_bracket: AgeBracket
    gender: Gender
    fit_preference: FitPreference
    created_at: datetime = Field(default_factory=now)
