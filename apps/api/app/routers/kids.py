"""WG-07 kids' wear sizing: an adult (past the 18+ check, with consent) sizes their child from age and height.

No photo is used. The child's details are used for this one answer and are not stored; only the size shown is
counted for the merchant (kids_recommendations).
"""
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlmodel import Session, col, select

from .. import i18n
from ..db import get_session
from ..kids import match_kids
from ..models import ChartType, ConsentRecord, KidsRecommendation, SizeChart, SizeChartRow, Store
from ..schemas import KidsRecommendationIn, KidsRecommendationOut, KidsWords
from .recommendation import within_visit
from .widget import widget_store

router = APIRouter(prefix="/v1/widget", tags=["widget"])

NO_KIDS_CHART = "This store hasn’t added a kids’ size chart yet, so we can’t suggest a size for your child."
NO_KIDS_CHART_UR = "اس اسٹور نے ابھی بچوں کا سائز چارٹ شامل نہیں کیا، اس لیے ہم آپ کے بچے کا سائز تجویز نہیں کر سکتے۔"
CONSENT_LOST = "Consent missing or expired. Please start again from the 18+ check."


def kids_chart(db: Session, store: Store, chart_id) -> SizeChart | None:
    """The page's chart if it is one of this store's kids' charts; otherwise the store's first kids' chart."""
    if chart_id is not None:
        chart = db.get(SizeChart, chart_id)
        if chart is not None and chart.store_id == store.id and chart.chart_type == ChartType.KIDS:
            return chart
    query = (select(SizeChart).where(SizeChart.store_id == store.id, SizeChart.chart_type == ChartType.KIDS)
             .order_by(col(SizeChart.created_at)))
    return db.exec(query).first()


@router.post("/kids/recommendation", response_model=KidsRecommendationOut)
def recommend_for_child(body: KidsRecommendationIn, store: Store = Depends(widget_store),
                        db: Session = Depends(get_session), accept_language: Optional[str] = Header(default=None)):
    consent = db.exec(select(ConsentRecord).where(ConsentRecord.consent_token == body.consent_token)).first()
    if (consent is None or consent.store_id != store.id or not consent.age_confirmed
            or not within_visit(consent.accepted_at)):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, CONSENT_LOST)

    chart = kids_chart(db, store, body.chart_id)
    rows = (db.exec(select(SizeChartRow).where(SizeChartRow.chart_id == chart.id)
                    .order_by(col(SizeChartRow.position))).all() if chart else [])
    match = match_kids(rows, body.age_months / 12, body.height_cm)
    db.add(KidsRecommendation(store_id=store.id, consent_id=consent.id, chart_id=chart.id if chart else None,
                              chart_name=chart.name if chart else None, size_label=match.size if match else None,
                              confidence=match.confidence if match else None))
    db.commit()

    texts = {
        "en": KidsWords(reason=match.reason if match else NO_KIDS_CHART,
                        growth_note=match.growth_note if match else None),
        "ur": KidsWords(reason=match.reason_ur if match else NO_KIDS_CHART_UR,
                        growth_note=match.growth_note_ur if match else None),
    }
    words = texts[i18n.lang_of(accept_language)]
    return KidsRecommendationOut(
        size=match.size if match else None, confidence=match.confidence if match else None,
        confidence_level=match.level if match else None, reason=words.reason, growth_note=words.growth_note,
        chart_name=chart.name if chart else None, texts=texts)
