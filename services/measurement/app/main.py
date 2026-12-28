"""SmartFit AI measurement service (internal).

Only the API gateway (apps/api) calls this service; it is not reachable from shoppers' browsers.
Sprint 2: BM-07 estimate from height, weight, age range and gender; BM-01 measurement from a front photo (and an
optional side photo). Photos are processed in memory only: never written to disk, logged or kept after the request.
"""
import time
from contextlib import asynccontextmanager
from enum import Enum
from typing import Annotated, Dict, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from . import estimator, photo, pipeline


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Load the models at start-up so a broken model stops the service here, not on a shopper's request.
    estimator.models()
    estimator.metadata()
    estimator.photo_models()
    estimator.photo_metadata()
    photo.landmarker()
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


MAX_PHOTO_BYTES = 5 * 1024 * 1024


class MeasureOut(EstimateOut):
    photo_used: bool = Field(description="False when the photo couldn't be used and the profile estimate is returned")
    photo_note: Optional[str] = Field(default=None, description="Why the photo wasn't used (safe to show shoppers)")
    photo_note_code: Optional[str] = Field(default=None, description="The note as a code, for translation: "
                                           "front:<problem>, side:<problem> or disagree")
    photo_ms: int = Field(description="Time spent measuring the photos")


async def read_photo(upload: UploadFile) -> bytes:
    data = await upload.read(MAX_PHOTO_BYTES + 1)
    if len(data) > MAX_PHOTO_BYTES:
        raise HTTPException(413, "Photo is larger than 5 MB.")
    return data


@app.post("/v1/measure", response_model=MeasureOut)
async def measure(height_cm: Annotated[float, Form(ge=120, le=220)], weight_kg: Annotated[float, Form(ge=35, le=200)],
                  age_bracket: Annotated[AgeBracket, Form()], gender: Annotated[Gender, Form()],
                  front: Annotated[UploadFile, File()], side: Annotated[Optional[UploadFile], File()] = None):
    """BM-01. Measures the front photo (and the side photo, if sent) and combines it with the profile.
    Falls back to the BM-07 profile estimate, with a note, when the photo can't be used."""
    front_bytes = await read_photo(front)
    side_bytes = await read_photo(side) if side is not None else None
    start = time.perf_counter()
    try:
        r = pipeline.run(front_bytes, side_bytes, height_cm, weight_kg, age_bracket.value, gender.value)
    finally:
        del front_bytes, side_bytes  # the photos are not needed beyond this point
    used = r.method != "profile_fallback"
    return MeasureOut(
        measurements=Measurements(chest_cm=r.measurements["chest"], waist_cm=r.measurements["waist"],
                                  hip_cm=r.measurements["hip"], shoulder_cm=r.measurements["shoulder"]),
        method=r.method,
        model_version=(estimator.photo_metadata() if used else estimator.metadata())["model_version"],
        expected_error_cm=(estimator.photo_expected_error_cm(r.method == "photo_front_side") if used
                           else estimator.expected_error_cm()),
        outside_training_range=estimator.outside_training_range(height_cm, weight_kg),
        photo_used=used, photo_note=r.note, photo_note_code=r.note_code,
        photo_ms=round((time.perf_counter() - start) * 1000))
