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


class ChartType(str, Enum):
    ADULT = "ADULT"  # rows XS–XXL matched on body girths
    KIDS = "KIDS"  # rows matched on the child's age and height


class FabricStretch(str, Enum):
    NONE = "NONE"
    LOW = "LOW"
    HIGH = "HIGH"


class MeasureUnit(str, Enum):
    CM = "CM"
    IN = "IN"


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
    # AM-07: set when the key is rotated; the old key keeps working until then so the store has no downtime.
    expires_at: Optional[datetime] = None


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


# ---------------------------------------------------------------- Sprint 2: PC-03 size charts
class SizeChart(SQLModel, table=True):
    """A brand size chart. All lengths are stored in cm; `unit` only remembers how the merchant edits it."""
    __tablename__ = "size_charts"
    __table_args__ = (UniqueConstraint("store_id", "name"),)
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    store_id: uuid.UUID = Field(foreign_key="stores.id", index=True)
    name: str = Field(max_length=120)
    chart_type: ChartType
    unit: MeasureUnit = MeasureUnit.CM
    fabric_stretch: FabricStretch = FabricStretch.LOW
    ease_cm: float = 0
    created_at: datetime = Field(default_factory=now)
    updated_at: datetime = Field(default_factory=now)


class SizeChartRow(SQLModel, table=True):
    """One size (e.g. M, or 4-5Y). Ranges are [min, max] in cm; kids' ages are in years."""
    __tablename__ = "size_chart_rows"
    __table_args__ = (UniqueConstraint("chart_id", "position"),)
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    chart_id: uuid.UUID = Field(foreign_key="size_charts.id", index=True)
    position: int
    label: str = Field(max_length=20)
    chest_min: Optional[float] = None
    chest_max: Optional[float] = None
    waist_min: Optional[float] = None
    waist_max: Optional[float] = None
    hip_min: Optional[float] = None
    hip_max: Optional[float] = None
    shoulder_min: Optional[float] = None
    shoulder_max: Optional[float] = None
    length_cm: Optional[float] = None  # garment length, shown to shoppers but not matched
    age_min: Optional[float] = None
    age_max: Optional[float] = None
    height_min: Optional[float] = None
    height_max: Optional[float] = None


# ---------------------------------------------------------------- Sprint 2: BM-02 size recommendations
class SizeRecommendation(SQLModel, table=True):
    """One recommendation shown to a shopper. chart_id has no foreign key so merchants can still delete charts;
    chart_name keeps a copy for reporting."""
    __tablename__ = "size_recommendations"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    session_id: uuid.UUID = Field(foreign_key="shopper_sessions.id", index=True)
    store_id: uuid.UUID = Field(foreign_key="stores.id", index=True)
    chart_id: Optional[uuid.UUID] = None
    chart_name: Optional[str] = Field(default=None, max_length=120)
    size_label: Optional[str] = Field(default=None, max_length=20)  # None when the store has no usable chart
    confidence: Optional[int] = None
    chest_cm: float
    waist_cm: float
    hip_cm: float
    shoulder_cm: float
    method: str = Field(max_length=40)
    model_version: str = Field(max_length=60)
    # WG-06: enough to size the same measurements against another product's chart later in the visit
    # (expected error per measurement, and the photo note). Photos themselves are never stored.
    chest_err_cm: Optional[float] = None
    waist_err_cm: Optional[float] = None
    hip_err_cm: Optional[float] = None
    shoulder_err_cm: Optional[float] = None
    outside_training_range: bool = False
    photo_note: Optional[str] = Field(default=None, max_length=400)
    photo_note_code: Optional[str] = Field(default=None, max_length=40)
    created_at: datetime = Field(default_factory=now)


class KidsRecommendation(SQLModel, table=True):
    """WG-07: one kids' size shown to a parent. Only the answer is kept, for the merchant's counts: the child's
    age and height are used for that one answer and never stored."""
    __tablename__ = "kids_recommendations"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    store_id: uuid.UUID = Field(foreign_key="stores.id", index=True)
    consent_id: uuid.UUID = Field(foreign_key="consent_records.id", index=True)
    chart_id: Optional[uuid.UUID] = None
    chart_name: Optional[str] = Field(default=None, max_length=120)
    size_label: Optional[str] = Field(default=None, max_length=20)  # None when the store has no kids' chart
    confidence: Optional[int] = None
    created_at: datetime = Field(default_factory=now)


class RateLimitCounter(SQLModel, table=True):
    """NFR-05: requests counted per bucket (e.g. "ip:photo:203.0.113.5" or "key:photo:pk_test_1a2b3c4d") per
    one-minute window. Rows older than a few minutes are deleted; nothing here identifies a shopper by name."""
    __tablename__ = "rate_limit_counters"
    bucket: str = Field(primary_key=True, max_length=120)
    window_start: datetime = Field(primary_key=True)
    count: int = 0


# ---------------------------------------------------------------- Sprint 2: AM-06 store staff
class StaffRole(str, Enum):
    MERCHANDISER = "MERCHANDISER"  # edits size charts; cannot see keys, domains, quota or the team


class StoreMember(SQLModel, table=True):
    """A staff account that joined a store through an invite. The owner is Store.merchant_id, not a row here.
    One account belongs to at most one store (firebase_uid is unique)."""
    __tablename__ = "store_members"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    store_id: uuid.UUID = Field(foreign_key="stores.id", index=True)
    firebase_uid: str = Field(index=True, unique=True, max_length=128)
    email: str = Field(max_length=254)
    role: StaffRole = StaffRole.MERCHANDISER
    added_at: datetime = Field(default_factory=now)


class StoreInvite(SQLModel, table=True):
    """A one-time invite link. Only the SHA-256 of the token is stored; the link is shown to the owner once."""
    __tablename__ = "store_invites"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    store_id: uuid.UUID = Field(foreign_key="stores.id", index=True)
    email: str = Field(max_length=254)  # lower case; only an account with this email can accept
    role: StaffRole = StaffRole.MERCHANDISER
    token_hash: str = Field(index=True, unique=True, max_length=64)
    created_at: datetime = Field(default_factory=now)
    expires_at: datetime
    accepted_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
