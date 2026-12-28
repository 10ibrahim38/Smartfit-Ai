"""SmartFit AI measurement service (internal).

Only the API gateway (apps/api) calls this service; it is not reachable from shoppers' browsers.
Sprint 2: BM-07 estimate from height, weight, age range and gender. BM-01 (from a photo) will be added here.
"""
from contextlib import asynccontextmanager
from enum import Enum
from typing import Dict

from fastapi import FastAPI
from pydantic import BaseModel, Field

from . import estimator


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Load the models at start-up so a broken model stops the service here, not on a shopper's request.
    estimator.models()
    estimator.metadata()
    yield


app = FastAPI(title="SmartFit AI measurement service", version="0.1.0", lifespan=lifespan)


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


class EstimateIn(BaseModel):
    """Same limits as the widget's fit profile (WG-03)."""
    height_cm: float = Field(ge=120, le=220)
    weight_kg: float = Field(ge=35, le=200)
    age_bracket: AgeBracket
    gender: Gender


class Measurements(BaseModel):
    chest_cm: float
    waist_cm: float
    hip_cm: float
    shoulder_cm: float


class EstimateOut(BaseModel):
    measurements: Measurements
    method: str = Field(description="no_photo_model: estimated from height, weight, age range and gender")
    model_version: str
    expected_error_cm: Dict[str, float] = Field(description="Average error per measurement on held-out people")
    outside_training_range: bool = Field(description="True when height or weight is beyond the training data; "
                                                     "treat the estimate as less certain")


@app.get("/health", include_in_schema=False)
def health():
    return {"status": "ok"}


@app.post("/v1/estimate", response_model=EstimateOut)
def estimate(body: EstimateIn):
    m = estimator.estimate(body.height_cm, body.weight_kg, body.age_bracket.value, body.gender.value)
    return EstimateOut(
        measurements=Measurements(chest_cm=m["chest"], waist_cm=m["waist"], hip_cm=m["hip"], shoulder_cm=m["shoulder"]),
        method="no_photo_model",
        model_version=estimator.metadata()["model_version"],
        expected_error_cm=estimator.expected_error_cm(),
        outside_training_range=estimator.outside_training_range(body.height_cm, body.weight_kg),
    )


@app.get("/v1/model")
def model_info():
    """Model version, training data and measured accuracy (for the report and the admin console)."""
    return estimator.metadata()
