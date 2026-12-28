"""Widget size recommendation — story BM-02 (PID5 size result).

Flow: the widget has saved a fit profile (WG-03) -> the gateway asks the measurement service for an estimate
(BM-07) -> matches it against the brand's size chart (PC-03) -> returns size, confidence and a plain reason.
"""
import math

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, col, select

from .. import measurement_client
from ..db import get_session
from ..matching import match_size
from ..models import ChartType, ConsentRecord, ShopperSession, SizeChart, SizeChartRow, SizeRecommendation, Store
from ..schemas import MeasurementsOut, RecommendationIn, RecommendationOut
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


@router.post("/recommendation", response_model=RecommendationOut)
def recommend(body: RecommendationIn, store: Store = Depends(widget_store), db: Session = Depends(get_session)):
    shopper = db.get(ShopperSession, body.session_id)
    consent = db.get(ConsentRecord, shopper.consent_id) if shopper else None
    if (shopper is None or consent is None or shopper.store_id != store.id
            or consent.consent_token != body.consent_token):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED,
                            "Session missing or expired. Please restart from the 18+ check.")
    chart = pick_chart(db, store, body.chart_id)

    try:
        est = measurement_client.estimate(shopper.height_cm, shopper.weight_kg, shopper.age_bracket.value,
                                          shopper.gender.value)
    except measurement_client.MeasurementUnavailable as err:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE,
                            "Sizing is busy right now. Please try again in a moment.") from err

    match = None
    if chart is not None:
        rows = db.exec(select(SizeChartRow).where(SizeChartRow.chart_id == chart.id)
                       .order_by(col(SizeChartRow.position))).all()
        match = match_size(est.measurements, est.expected_error_cm, rows, shopper.fit_preference,
                           chart.fabric_stretch, est.outside_training_range)

    m = est.measurements
    db.add(SizeRecommendation(
        session_id=shopper.id, store_id=store.id, chart_id=chart.id if chart else None,
        chart_name=chart.name if chart else None, size_label=match.size if match else None,
        confidence=match.confidence if match else None, chest_cm=m["chest"], waist_cm=m["waist"], hip_cm=m["hip"],
        shoulder_cm=m["shoulder"], method=est.method, model_version=est.model_version))
    db.commit()

    errors = [est.expected_error_cm[d] for d in ("chest", "waist", "hip") if d in est.expected_error_cm]
    return RecommendationOut(
        size=match.size if match else None,
        confidence=match.confidence if match else None,
        confidence_level=match.level if match else None,
        reason=match.reason if match else NO_CHART,
        alternative_size=match.alternative if match else None,
        alternative_note=match.alternative_note if match else None,
        fit_preference=shopper.fit_preference,
        chart_name=chart.name if chart else None,
        measurements=MeasurementsOut(chest_cm=m["chest"], waist_cm=m["waist"], hip_cm=m["hip"],
                                     shoulder_cm=m["shoulder"]),
        typical_error_cm=math.ceil(max(errors)) if errors else 3,
        method=est.method,
    )
