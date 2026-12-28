"""Request / response bodies (Pydantic v2)."""
import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator

from . import config
from .models import (
    AgeBracket,
    ChartType,
    FabricStretch,
    FitPreference,
    Gender,
    KeyType,
    MeasureUnit,
    PlatformType,
    StaffRole,
    StoreStatus,
)


class RegisterIn(BaseModel):
    business_name: str = Field(min_length=1, max_length=120)

    @field_validator("business_name")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Business name is required")
        return v


class MerchantOut(BaseModel):
    id: uuid.UUID
    business_name: str
    email: str
    created_at: datetime


class StoreIn(BaseModel):
    store_name: str = Field(min_length=1, max_length=120)
    platform: PlatformType


class StoreOut(BaseModel):
    id: uuid.UUID
    store_name: str
    platform: PlatformType
    status: StoreStatus
    monthly_quota: int
    created_at: datetime


class StoreOverview(BaseModel):
    store: Optional[StoreOut]
    embed_snippet: Optional[str] = None
    quota_used: int = 0
    quota_limit: int = 0
    allowed_domains: int = 0
    active_keys: int = 0


class KeyIn(BaseModel):
    key_type: KeyType


class KeyOut(BaseModel):
    id: uuid.UUID
    key_type: KeyType
    key_prefix: str
    created_at: datetime
    revoked_at: Optional[datetime]
    expires_at: Optional[datetime] = None  # AM-07: end of the grace period after a rotation
    status: str = "active"  # active / expiring / expired / revoked


class KeyCreated(KeyOut):
    raw_key: str  # shown once


class KeyRotated(KeyCreated):
    """The new key (raw value shown once) and when the old one stops working."""
    old_key_id: uuid.UUID
    old_key_expires_at: datetime


class DomainIn(BaseModel):
    origin: str = Field(min_length=1, max_length=255)


class DomainOut(BaseModel):
    id: uuid.UUID
    origin: str
    added_at: datetime


class WidgetConfig(BaseModel):
    store_name: str
    policy_version: str


class ConsentIn(BaseModel):
    age_confirmed: bool
    policy_version: str = Field(min_length=1, max_length=20)


class ConsentOut(BaseModel):
    consent_token: str


class SessionIn(BaseModel):
    consent_token: str = Field(min_length=1, max_length=64)
    height_cm: float = Field(ge=config.HEIGHT_CM_MIN, le=config.HEIGHT_CM_MAX)
    weight_kg: float = Field(ge=config.WEIGHT_KG_MIN, le=config.WEIGHT_KG_MAX)
    age_bracket: AgeBracket
    gender: Gender
    fit_preference: FitPreference


class SessionOut(BaseModel):
    session_id: uuid.UUID


class SizeChartRowIn(BaseModel):
    """Lengths in the chart's `unit` (cm or inches); ages in years."""
    label: str = Field(min_length=1, max_length=20)
    chest_min: Optional[float] = Field(default=None, ge=0)
    chest_max: Optional[float] = Field(default=None, ge=0)
    waist_min: Optional[float] = Field(default=None, ge=0)
    waist_max: Optional[float] = Field(default=None, ge=0)
    hip_min: Optional[float] = Field(default=None, ge=0)
    hip_max: Optional[float] = Field(default=None, ge=0)
    shoulder_min: Optional[float] = Field(default=None, ge=0)
    shoulder_max: Optional[float] = Field(default=None, ge=0)
    length: Optional[float] = Field(default=None, ge=0)
    age_min: Optional[float] = Field(default=None, ge=0)
    age_max: Optional[float] = Field(default=None, ge=0)
    height_min: Optional[float] = Field(default=None, ge=0)
    height_max: Optional[float] = Field(default=None, ge=0)

    @field_validator("label")
    @classmethod
    def label_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Every size needs a label")
        return v


class SizeChartIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    chart_type: ChartType
    unit: MeasureUnit = MeasureUnit.CM
    fabric_stretch: FabricStretch = FabricStretch.LOW
    ease: float = Field(default=0, ge=0, le=10)  # in `unit`
    rows: List[SizeChartRowIn] = Field(min_length=1, max_length=20)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Chart name is required")
        return v


class SizeChartRowOut(BaseModel):
    """All lengths in cm."""
    label: str
    chest_min: Optional[float]
    chest_max: Optional[float]
    waist_min: Optional[float]
    waist_max: Optional[float]
    hip_min: Optional[float]
    hip_max: Optional[float]
    shoulder_min: Optional[float]
    shoulder_max: Optional[float]
    length_cm: Optional[float]
    age_min: Optional[float]
    age_max: Optional[float]
    height_min: Optional[float]
    height_max: Optional[float]


class SizeChartOut(BaseModel):
    id: uuid.UUID
    name: str
    chart_type: ChartType
    unit: MeasureUnit
    fabric_stretch: FabricStretch
    ease_cm: float
    rows: List[SizeChartRowOut]
    created_at: datetime
    updated_at: datetime


class RecommendationIn(BaseModel):
    consent_token: str = Field(min_length=1, max_length=64)
    session_id: uuid.UUID
    chart_id: Optional[uuid.UUID] = None  # from the embed snippet's data-chart; default: the store's first adult chart


class KidsRecommendationIn(BaseModel):
    """WG-07: entered by the parent; no photo. Used for one answer and not stored."""
    consent_token: str = Field(min_length=1, max_length=64)
    age_months: int = Field(ge=0, lt=18 * 12)  # under 18
    height_cm: float = Field(ge=40, le=180)
    chart_id: Optional[uuid.UUID] = None  # data-chart; used when it is one of the store's kids' charts


class KidsWords(BaseModel):
    reason: str
    growth_note: Optional[str] = None


class KidsRecommendationOut(BaseModel):
    size: Optional[str]  # None when the store has no kids' chart
    confidence: Optional[int]
    confidence_level: Optional[str]
    reason: str
    growth_note: Optional[str] = None  # "choose the next size for room to grow"
    chart_name: Optional[str]
    texts: dict[str, KidsWords] = {}  # the sentences in English and Urdu (WG-05)


class MeasurementsOut(BaseModel):
    chest_cm: float
    waist_cm: float
    hip_cm: float
    shoulder_cm: float


class ResultWords(BaseModel):
    """WG-05: the server's sentences in one language."""
    reason: str
    alternative_note: Optional[str] = None
    photo_note: Optional[str] = None


class RecommendationOut(BaseModel):
    size: Optional[str]  # None when the store has no usable size chart: show the measurements only
    confidence: Optional[int]  # 1-99
    confidence_level: Optional[str]  # High / Medium / Low
    reason: str
    alternative_size: Optional[str] = None
    alternative_note: Optional[str] = None
    fit_preference: FitPreference
    chart_name: Optional[str]
    measurements: MeasurementsOut
    typical_error_cm: int  # "estimates are accurate to about ±N cm"
    method: str  # no_photo_model, photo_front, photo_front_side or profile_fallback
    photo_used: bool = False
    photo_note: Optional[str] = None  # why a photo couldn't be used
    # The three sentences above in English and Urdu, so the widget can switch language without asking again.
    texts: dict[str, ResultWords] = {}


class PublicConfig(BaseModel):
    firebase: dict
    policy_version: str
    auth_mode: str


class Paged(BaseModel):
    items: List[dict]


# ---------------------------------------------------------------- AM-06 store staff
class MeOut(BaseModel):
    """Who is signed in to the dashboard: the store owner or a merchandiser."""
    email: str
    role: str  # "OWNER" or "MERCHANDISER"
    business_name: str
    store: Optional[StoreOut]


class InviteIn(BaseModel):
    email: str = Field(min_length=3, max_length=254)

    @field_validator("email")
    @classmethod
    def looks_like_email(cls, v: str) -> str:
        v = v.strip().lower()
        local, _, domain = v.partition("@")
        if not local or "." not in domain or " " in v or domain.startswith(".") or domain.endswith("."):
            raise ValueError("Enter a valid email address")
        return v


class InviteOut(BaseModel):
    id: uuid.UUID
    email: str
    role: StaffRole
    created_at: datetime
    expires_at: datetime
    status: str  # "pending" or "expired"


class InviteCreated(InviteOut):
    invite_url: str  # shown once; only a hash of its token is stored


class InvitePreview(BaseModel):
    store_name: str
    email: str
    status: str  # "pending", "expired", "used" or "cancelled"


class AcceptIn(BaseModel):
    token: str = Field(min_length=10, max_length=200)


class MemberOut(BaseModel):
    id: uuid.UUID
    email: str
    role: StaffRole
    added_at: datetime
