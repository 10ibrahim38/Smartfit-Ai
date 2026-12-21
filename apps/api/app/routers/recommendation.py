"""Widget size recommendation — stories BM-02 (PID5 size result) and BM-01 (measurements from photos).

Flow: the widget has saved a fit profile (WG-03) -> the gateway asks the measurement service for measurements,
from the profile alone (BM-07) or from the shopper's photos plus the profile (BM-01) -> matches them against the
brand's size chart (PC-03) -> returns size, confidence and a plain reason.

Photos are passed to the measurement service in memory and dropped when the request ends. They are never saved,
logged or stored in the database; only the resulting measurements and the method used are recorded.
"""
import math
import uuid
from datetime import datetime, timedelta, timezone
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile, status
from sqlmodel import Session, col, select

from .. import config, i18n, measurement_client
from ..db import get_session
from ..matching import match_size
from ..models import ChartType, ConsentRecord, ShopperSession, SizeChart, SizeChartRow, SizeRecommendation, Store
from ..schemas import MeasurementsOut, RecommendationIn, RecommendationOut, ResultWords
from .widget import widget_store

router = APIRouter(prefix="/v1/widget", tags=["widget"])

NO_CHART = ("This store hasn’t added a size chart yet, so we can’t suggest a size. "
            "Here are your estimated measurements to compare with the store’s size guide.")


def pick_chart(db: Session, store: Store, chart_id) -> SizeChart | None:
    if chart_id is not None:
        chart = db.get(SizeChart, chart_id)
        if chart is None or chart.store_id != store.id or chart.chart_type != ChartType.ADULT:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Size chart not found for this store.")
        return chart
    query = (select(SizeChart).where(SizeChart.store_id == store.id, SizeChart.chart_type == ChartType.ADULT)
             .order_by(col(SizeChart.created_at)))
    return db.exec(query).first()


MAX_PHOTO_BYTES = 5 * 1024 * 1024
PHOTO_TYPES = {"image/jpeg", "image/png", "image/webp"}


def shopper_for(db: Session, store: Store, session_id, consent_token: str) -> ShopperSession:
    shopper = db.get(ShopperSession, session_id)
    consent = db.get(ConsentRecord, shopper.consent_id) if shopper else None
    if (shopper is None or consent is None or shopper.store_id != store.id
            or consent.consent_token != consent_token or not within_visit(consent.accepted_at)):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED,
                            "Session missing or expired. Please restart from the 18+ check.")
    return shopper


def within_visit(accepted_at: datetime) -> bool:
    """WG-06: a visit lasts VISIT_HOURS from consent. SQLite gives back times without a zone; they are UTC."""
    if accepted_at.tzinfo is None:
        accepted_at = accepted_at.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) - accepted_at < timedelta(hours=config.VISIT_HOURS)


def respond(db: Session, store: Store, shopper: ShopperSession, chart: SizeChart | None,
            est: measurement_client.Estimate, lang: str = "en") -> RecommendationOut:
    match = None
    if chart is not None:
        rows = db.exec(select(SizeChartRow).where(SizeChartRow.chart_id == chart.id)
                       .order_by(col(SizeChartRow.position))).all()
        match = match_size(est.measurements, est.expected_error_cm, rows, shopper.fit_preference,
                           chart.fabric_stretch, est.outside_training_range)

    m, err = est.measurements, est.expected_error_cm
    db.add(SizeRecommendation(
        session_id=shopper.id, store_id=store.id, chart_id=chart.id if chart else None,
        chart_name=chart.name if chart else None, size_label=match.size if match else None,
        confidence=match.confidence if match else None, chest_cm=m["chest"], waist_cm=m["waist"], hip_cm=m["hip"],
        shoulder_cm=m["shoulder"], method=est.method, model_version=est.model_version,
        chest_err_cm=err.get("chest"), waist_err_cm=err.get("waist"), hip_err_cm=err.get("hip"),
        shoulder_err_cm=err.get("shoulder"), outside_training_range=est.outside_training_range,
        photo_note=est.photo_note[:400] if est.photo_note else None, photo_note_code=est.photo_note_code))
    db.commit()

    errors = [est.expected_error_cm[d] for d in ("chest", "waist", "hip") if d in est.expected_error_cm]
    texts = {
        "en": ResultWords(reason=match.reason if match else NO_CHART,
                          alternative_note=match.alternative_note if match else None, photo_note=est.photo_note),
        "ur": ResultWords(reason=match.reason_ur if match else i18n.NO_CHART_UR,
                          alternative_note=match.alternative_note_ur if match else None,
                          photo_note=i18n.photo_note_ur(est.photo_note_code, est.photo_note)),
    }
    words = texts[lang]
    return RecommendationOut(
        size=match.size if match else None,
        confidence=match.confidence if match else None,
        confidence_level=match.level if match else None,
        reason=words.reason,
        alternative_size=match.alternative if match else None,
        alternative_note=words.alternative_note,
        fit_preference=shopper.fit_preference,
        chart_name=chart.name if chart else None,
        measurements=MeasurementsOut(chest_cm=m["chest"], waist_cm=m["waist"], hip_cm=m["hip"],
                                     shoulder_cm=m["shoulder"]),
        typical_error_cm=math.ceil(max(errors)) if errors else 3,
        method=est.method,
        photo_used=est.photo_used,
        photo_note=words.photo_note,
        texts=texts,
    )


BUSY = "Sizing is busy right now. Please try again in a moment."


@router.post("/recommendation", response_model=RecommendationOut)
def recommend(body: RecommendationIn, store: Store = Depends(widget_store), db: Session = Depends(get_session),
              accept_language: Optional[str] = Header(default=None)):
    """No photo: measurements from the fit profile (BM-07)."""
    shopper = shopper_for(db, store, body.session_id, body.consent_token)
    chart = pick_chart(db, store, body.chart_id)
    try:
        est = measurement_client.estimate(shopper.height_cm, shopper.weight_kg, shopper.age_bracket.value,
                                          shopper.gender.value)
    except measurement_client.MeasurementUnavailable as err:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, BUSY) from err
    return respond(db, store, shopper, chart, est, i18n.lang_of(accept_language))


NOT_MEASURED = "No measurements for this visit yet."


def stored_estimate(rec: SizeRecommendation) -> measurement_client.Estimate:
    """The measurements of an earlier result in this visit, as if just measured (WG-06)."""
    errors = {d: e for d, e in (("chest", rec.chest_err_cm), ("waist", rec.waist_err_cm), ("hip", rec.hip_err_cm),
                                ("shoulder", rec.shoulder_err_cm)) if e is not None}
    return measurement_client.Estimate(
        measurements={"chest": rec.chest_cm, "waist": rec.waist_cm, "hip": rec.hip_cm, "shoulder": rec.shoulder_cm},
        expected_error_cm=errors, method=rec.method, model_version=rec.model_version,
        outside_training_range=rec.outside_training_range, photo_used=rec.method.startswith("photo_"),
        photo_note=rec.photo_note, photo_note_code=rec.photo_note_code)


@router.post("/recommendation/again", response_model=RecommendationOut)
def recommend_again(body: RecommendationIn, store: Store = Depends(widget_store), db: Session = Depends(get_session),
                    accept_language: Optional[str] = Header(default=None)):
    """WG-06: the same shopper on another product page of the store. Their latest measurements in this visit are
    matched against this page's size chart: nothing is measured again and no photo is needed."""
    shopper = shopper_for(db, store, body.session_id, body.consent_token)
    last = db.exec(select(SizeRecommendation).where(SizeRecommendation.session_id == shopper.id)
                   .order_by(col(SizeRecommendation.created_at).desc())).first()
    if last is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_MEASURED)
    chart = pick_chart(db, store, body.chart_id)
    return respond(db, store, shopper, chart, stored_estimate(last), i18n.lang_of(accept_language))


def read_photo(upload: UploadFile) -> bytes:
    if upload.content_type not in PHOTO_TYPES:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Please send a JPEG, PNG or WebP photo.")
    data = upload.file.read(MAX_PHOTO_BYTES + 1)
    if len(data) > MAX_PHOTO_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Photo is larger than 5 MB.")
    return data


@router.post("/recommendation/photo", response_model=RecommendationOut)
def recommend_from_photo(  # plain def: FastAPI runs it in its thread pool
    consent_token: Annotated[str, Form(min_length=1, max_length=64)],
    session_id: Annotated[uuid.UUID, Form()],
    front: Annotated[UploadFile, File()],
    side: Annotated[Optional[UploadFile], File()] = None,
    chart_id: Annotated[Optional[uuid.UUID], Form()] = None,
    store: Store = Depends(widget_store),
    db: Session = Depends(get_session),
    accept_language: Annotated[Optional[str], Header()] = None,
):
    """BM-01: front photo (and optional side photo) plus the fit profile. If the photo can't be used the
    measurement service falls back to the profile estimate and says why (photo_note)."""
    shopper = shopper_for(db, store, session_id, consent_token)
    chart = pick_chart(db, store, chart_id)
    front_bytes = read_photo(front)
    side_bytes = read_photo(side) if side is not None else None
    try:
        est = measurement_client.measure(shopper.height_cm, shopper.weight_kg, shopper.age_bracket.value,
                                         shopper.gender.value, front_bytes, side_bytes)
    except measurement_client.MeasurementUnavailable as err:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, BUSY) from err
    finally:
        del front_bytes, side_bytes
    return respond(db, store, shopper, chart, est, i18n.lang_of(accept_language))
