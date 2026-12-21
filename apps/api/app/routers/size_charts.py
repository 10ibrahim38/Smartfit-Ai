"""Size chart API for the merchant dashboard — story PC-03 (PID11 Size Chart Editor).
AM-06: the owner and the store's merchandisers can all use it."""
import uuid
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from ..auth import FirebaseUser, current_user
from ..db import get_session
from ..models import SizeChart, SizeChartRow, Store
from ..schemas import SizeChartIn, SizeChartOut, SizeChartRowOut
from ..sizecharts import ChartError, validate_and_convert
from .team import chart_store

router = APIRouter(prefix="/v1/stores/{store_id}/size-charts", tags=["size charts"])

DUPLICATE = "A size chart with this name already exists in your store."


def chart_out(db: Session, chart: SizeChart) -> SizeChartOut:
    rows = db.exec(select(SizeChartRow).where(SizeChartRow.chart_id == chart.id)
                   .order_by(col(SizeChartRow.position))).all()
    return SizeChartOut(**chart.model_dump(), rows=[SizeChartRowOut(**r.model_dump()) for r in rows])


def owned_chart(db: Session, store: Store, chart_id: uuid.UUID) -> SizeChart:
    chart = db.get(SizeChart, chart_id)
    if chart is None or chart.store_id != store.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Size chart not found.")
    return chart


def checked(body: SizeChartIn) -> tuple[float, list]:
    try:
        return validate_and_convert(body)
    except ChartError as err:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(err)) from err


def name_taken(db: Session, store: Store, name: str, except_id: uuid.UUID | None = None) -> bool:
    query = select(SizeChart).where(SizeChart.store_id == store.id, SizeChart.name == name)
    found = db.exec(query).first()
    return found is not None and found.id != except_id


@router.get("", response_model=List[SizeChartOut])
def list_charts(store_id: uuid.UUID, user: FirebaseUser = Depends(current_user),
                db: Session = Depends(get_session)):
    store = chart_store(store_id, user, db)
    charts = db.exec(select(SizeChart).where(SizeChart.store_id == store.id).order_by(col(SizeChart.created_at))).all()
    return [chart_out(db, c) for c in charts]


@router.post("", response_model=SizeChartOut, status_code=201)
def create_chart(store_id: uuid.UUID, body: SizeChartIn, user: FirebaseUser = Depends(current_user),
                 db: Session = Depends(get_session)):
    store = chart_store(store_id, user, db)
    ease_cm, rows = checked(body)
    if name_taken(db, store, body.name):
        raise HTTPException(status.HTTP_409_CONFLICT, DUPLICATE)
    chart = SizeChart(store_id=store.id, name=body.name, chart_type=body.chart_type, unit=body.unit,
                      fabric_stretch=body.fabric_stretch, ease_cm=ease_cm)
    db.add(chart)
    db.flush()
    db.add_all(SizeChartRow(chart_id=chart.id, **r) for r in rows)
    try:
        db.commit()
    except IntegrityError as err:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, DUPLICATE) from err
    db.refresh(chart)
    return chart_out(db, chart)


@router.get("/{chart_id}", response_model=SizeChartOut)
def get_chart(store_id: uuid.UUID, chart_id: uuid.UUID, user: FirebaseUser = Depends(current_user),
              db: Session = Depends(get_session)):
    store = chart_store(store_id, user, db)
    return chart_out(db, owned_chart(db, store, chart_id))


@router.put("/{chart_id}", response_model=SizeChartOut)
def update_chart(store_id: uuid.UUID, chart_id: uuid.UUID, body: SizeChartIn,
                 user: FirebaseUser = Depends(current_user), db: Session = Depends(get_session)):
    """Replaces the chart's settings and all of its rows."""
    store = chart_store(store_id, user, db)
    chart = owned_chart(db, store, chart_id)
    ease_cm, rows = checked(body)
    if name_taken(db, store, body.name, except_id=chart.id):
        raise HTTPException(status.HTTP_409_CONFLICT, DUPLICATE)
    for old in db.exec(select(SizeChartRow).where(SizeChartRow.chart_id == chart.id)).all():
        db.delete(old)
    db.flush()
    chart.name, chart.chart_type, chart.unit = body.name, body.chart_type, body.unit
    chart.fabric_stretch, chart.ease_cm = body.fabric_stretch, ease_cm
    chart.updated_at = datetime.now(timezone.utc)
    db.add(chart)
    db.add_all(SizeChartRow(chart_id=chart.id, **r) for r in rows)
    try:
        db.commit()
    except IntegrityError as err:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, DUPLICATE) from err
    db.refresh(chart)
    return chart_out(db, chart)


@router.delete("/{chart_id}", status_code=204)
def delete_chart(store_id: uuid.UUID, chart_id: uuid.UUID, user: FirebaseUser = Depends(current_user),
                 db: Session = Depends(get_session)):
    store = chart_store(store_id, user, db)
    chart = owned_chart(db, store, chart_id)
    for row in db.exec(select(SizeChartRow).where(SizeChartRow.chart_id == chart.id)).all():
        db.delete(row)
    db.flush()
    db.delete(chart)
    db.commit()
