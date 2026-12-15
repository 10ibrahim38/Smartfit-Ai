"""Request / response bodies (Pydantic v2)."""
import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator

from . import config
from .models import (
    AgeBracket,
    FitPreference,
    Gender,
    KeyType,
    PlatformType,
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


class KeyCreated(KeyOut):
    raw_key: str  # shown once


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


class PublicConfig(BaseModel):
    firebase: dict
    policy_version: str
    auth_mode: str


class Paged(BaseModel):
    items: List[dict]
