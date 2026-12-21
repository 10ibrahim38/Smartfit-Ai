"""PC-03 size charts: create/edit in cm or inches, refuse gaps and overlaps, keep charts per store."""
from .conftest import auth

ADULT_CM = {
    "name": "Women tops", "chart_type": "ADULT", "unit": "CM", "fabric_stretch": "LOW", "ease": 2,
    "rows": [
        {"label": "XS", "chest_min": 78, "chest_max": 82, "waist_min": 60, "waist_max": 64, "length": 66},
        {"label": "S", "chest_min": 82, "chest_max": 86, "waist_min": 64, "waist_max": 68, "length": 67},
        {"label": "M", "chest_min": 86, "chest_max": 91, "waist_min": 68, "waist_max": 73, "length": 68},
    ],
}


def url(store, chart_id=""):
    return f"/v1/stores/{store['id']}/size-charts" + (f"/{chart_id}" if chart_id else "")


def test_create_list_edit_delete(client, store):
    r = client.post(url(store), json=ADULT_CM, headers=auth())
    assert r.status_code == 201, r.text
    chart = r.json()
    assert [row["label"] for row in chart["rows"]] == ["XS", "S", "M"]
    assert chart["rows"][0]["chest_min"] == 78 and chart["rows"][0]["length_cm"] == 66
    assert chart["rows"][0]["hip_min"] is None and chart["ease_cm"] == 2

    assert len(client.get(url(store), headers=auth()).json()) == 1

    edited = {**ADULT_CM, "name": "Women tops 2026", "rows": ADULT_CM["rows"][:2]}
    r = client.put(url(store, chart["id"]), json=edited, headers=auth())
    assert r.status_code == 200 and r.json()["name"] == "Women tops 2026" and len(r.json()["rows"]) == 2

    assert client.delete(url(store, chart["id"]), headers=auth()).status_code == 204
    assert client.get(url(store, chart["id"]), headers=auth()).status_code == 404


def test_inches_are_stored_in_cm(client, store):
    body = {"name": "Men shirts", "chart_type": "ADULT", "unit": "IN", "ease": 1,
            "rows": [{"label": "S", "chest_min": 34, "chest_max": 36},
                     {"label": "M", "chest_min": 36, "chest_max": 38}]}
    r = client.post(url(store), json=body, headers=auth())
    assert r.status_code == 201, r.text
    out = r.json()
    assert out["unit"] == "IN" and out["ease_cm"] == 2.5
    assert out["rows"][0]["chest_min"] == 86.4 and out["rows"][1]["chest_max"] == 96.5


def test_gap_and_overlap_are_refused(client, store):
    gap = {**ADULT_CM, "rows": [ADULT_CM["rows"][0], {**ADULT_CM["rows"][1], "chest_min": 83}]}
    r = client.post(url(store), json=gap, headers=auth())
    assert r.status_code == 422 and "Gap in chest between XS and S" in r.json()["detail"]

    overlap = {**ADULT_CM, "rows": [ADULT_CM["rows"][0], {**ADULT_CM["rows"][1], "waist_min": 62}]}
    r = client.post(url(store), json=overlap, headers=auth())
    assert r.status_code == 422 and "Overlap in waist between XS and S" in r.json()["detail"]

    missing = {**ADULT_CM, "rows": [ADULT_CM["rows"][0], {**ADULT_CM["rows"][1], "waist_min": None, "waist_max": None}]}
    assert client.post(url(store), json=missing, headers=auth()).status_code == 422


def test_kids_chart_needs_age_and_height(client, store):
    kids = {"name": "Kids kurta", "chart_type": "KIDS", "unit": "CM",
            "rows": [{"label": "4-5Y", "age_min": 4, "age_max": 5, "height_min": 104, "height_max": 110},
                     {"label": "5-6Y", "age_min": 5, "age_max": 6, "height_min": 110, "height_max": 116}]}
    assert client.post(url(store), json=kids, headers=auth()).status_code == 201
    no_height = {**kids, "name": "Kids 2", "rows": [{"label": "4-5Y", "age_min": 4, "age_max": 5}]}
    assert client.post(url(store), json=no_height, headers=auth()).status_code == 422


def test_duplicate_name_and_other_merchants(client, store):
    assert client.post(url(store), json=ADULT_CM, headers=auth()).status_code == 201
    assert client.post(url(store), json=ADULT_CM, headers=auth()).status_code == 409
    other = auth("intruder", "x@example.com")
    client.post("/v1/merchants/register", json={"business_name": "Other"}, headers=other)
    assert client.get(url(store), headers=other).status_code == 404
