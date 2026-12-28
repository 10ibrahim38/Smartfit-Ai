"""WG-07 quick checks: kids' sizes from age and height, nothing about the child stored."""
from sqlmodel import Session, select

from app.db import engine
from app.kids import match_kids
from app.models import KidsRecommendation, SizeChartRow

from .conftest import STORE_ORIGIN, auth

SPEC = [("2-3Y", 2, 3, 92, 98), ("3-4Y", 3, 4, 98, 104), ("4-5Y", 4, 5, 104, 110), ("6-7Y", 6, 7, 116, 122)]
# Saved charts can't have gaps (PC-03); the matching still handles one safely, so ROWS keeps a gap at 5-6Y.
FULL = SPEC[:3] + [("5-6Y", 5, 6, 110, 116)] + SPEC[3:]
ROWS = [SizeChartRow(position=i, label=lb, age_min=a0, age_max=a1, height_min=h0, height_max=h1)
        for i, (lb, a0, a1, h0, h1) in enumerate(SPEC)]


def test_height_decides_and_age_agrees():
    m = match_kids(ROWS, 3.5, 101)
    assert m is not None and m.size == "3-4Y" and m.level == "High" and m.growth_note is None
    assert "age fits 3-4Y too" in m.reason and "3-4Y" in m.reason_ur


def test_age_points_elsewhere_and_boundaries():
    m = match_kids(ROWS, 2.2, 101)  # tall for a 2-year-old: height wins
    assert m is not None and m.size == "3-4Y" and m.level == "Medium" and "Their age points to 2-3Y" in m.reason
    on_edge = match_kids(ROWS, 3.2, 98)  # 98 cm ends 2-3Y and starts 3-4Y: age picks 3-4Y
    assert on_edge is not None and on_edge.size == "3-4Y" and "boundary" in on_edge.reason


def test_growing_room_tip_and_outside_the_chart():
    m = match_kids(ROWS, 3.9, 103.5)  # top fifth of 3-4Y
    assert m is not None and m.size == "3-4Y" and m.growth_note and "choose 4-5Y" in m.growth_note
    gap = match_kids(ROWS, 5.5, 113)  # between 4-5Y and 6-7Y: the larger
    assert gap is not None and gap.size == "6-7Y" and "between two sizes" in gap.reason
    small = match_kids(ROWS, 1, 80)
    big = match_kids(ROWS, 9, 140)
    assert small is not None and small.size == "2-3Y" and small.level == "Low"
    assert big is not None and big.size == "6-7Y" and big.level == "Low" and big.growth_note is None
    assert match_kids([], 3, 100) is None


def kids_chart(client, store, name="Kids tops"):
    chart = {"name": name, "chart_type": "KIDS", "unit": "CM",
             "rows": [{"label": lb, "age_min": a0, "age_max": a1, "height_min": h0, "height_max": h1}
                      for lb, a0, a1, h0, h1 in FULL]}
    r = client.post(f"/v1/stores/{store['id']}/size-charts", json=chart, headers=auth())
    assert r.status_code == 201, r.text
    return r.json()["id"]


def ask(client, key, token, lang="en", **extra):
    body = {"consent_token": token, "age_months": 42, "height_cm": 101, **extra}
    return client.post(f"/v1/widget/kids/recommendation?key={key}", json=body,
                       headers={"Origin": STORE_ORIGIN, "Accept-Language": lang})


def test_endpoint_sizes_the_child_and_stores_nothing_about_them(client, store, live_key, consent_token):
    r = ask(client, live_key, consent_token)
    assert r.status_code == 200 and r.json()["size"] is None and "kids’ size chart" in r.json()["reason"]
    adult = {"name": "Women tops", "chart_type": "ADULT", "unit": "CM",
             "rows": [{"label": "S", "chest_min": 80, "chest_max": 86},
                      {"label": "M", "chest_min": 86, "chest_max": 92}]}
    adult_id = client.post(f"/v1/stores/{store['id']}/size-charts", json=adult, headers=auth()).json()["id"]
    kids_chart(client, store)
    out = ask(client, live_key, consent_token, lang="ur", chart_id=adult_id).json()  # adult page: kids' chart used
    assert out["size"] == "3-4Y" and out["chart_name"] == "Kids tops" and out["confidence_level"] == "High"
    assert out["reason"] == out["texts"]["ur"]["reason"] and "age fits" in out["texts"]["en"]["reason"]
    with Session(engine) as db:
        rows = db.exec(select(KidsRecommendation)).all()
        assert [r.size_label for r in rows] == [None, "3-4Y"]
        kept = rows[1].model_dump()
        assert not {"age_months", "height_cm", "age", "height"} & set(kept)  # only the answer is counted


def test_endpoint_checks(client, live_key, consent_token):
    assert ask(client, live_key, "wrong").status_code == 401
    assert ask(client, live_key, consent_token, age_months=18 * 12).status_code == 422  # adults use the adult flow
    assert ask(client, live_key, consent_token, height_cm=30).status_code == 422
