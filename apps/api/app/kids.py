"""WG-07 kids' size matching: a parent gives the child's age and height; the store's kids' chart gives the size.

How a size is chosen
1. Height decides first: kids' clothes are sized mainly by height. The size whose height range holds the child's
   height wins. If the height sits on a boundary shared by two sizes, the child's age picks between them.
2. If the height falls in a gap between two sizes, the larger one is chosen (children grow). Below the smallest or
   above the largest size, the closest size is given with low confidence.
3. Confidence: high when both height and age sit inside the chosen size and the height is not near an edge of the
   range; medium near an edge, or when the age points to another size; low outside the chart.
4. Growing room: when the height is in the top fifth of the size's range and a larger size exists, a tip suggests it.

No photo is used, and nothing about the child is stored. The constants are design choices for this sprint, not
measured facts.
"""
from dataclasses import dataclass
from typing import Optional, Sequence

from .models import SizeChartRow

EDGE = 0.2  # the outer fifth of a height range counts as "near the edge"
HIGH_C, NEAR_EDGE_C, AGE_DIFFERS_C, BOTH_C, OUTSIDE_C = 90, 70, 60, 55, 30
CM_UR = "سینٹی میٹر"


@dataclass
class KidsMatch:
    size: str
    confidence: int
    level: str  # High / Medium / Low
    reason: str
    reason_ur: str
    growth_note: Optional[str]
    growth_note_ur: Optional[str]


def _fmt(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def _ltr(s: str) -> str:
    return f"\u2066{s}\u2069"  # keeps "92–98" in reading order inside Urdu


def _rng(lo: float, hi: float) -> str:
    return f"{_fmt(lo)}–{_fmt(hi)}"


def _h(r: SizeChartRow) -> tuple[float, float]:
    assert r.height_min is not None and r.height_max is not None
    return r.height_min, r.height_max


def _age_ok(r: SizeChartRow, age: float) -> bool:
    return r.age_min is not None and r.age_max is not None and r.age_min <= age <= r.age_max


def match_kids(rows: Sequence[SizeChartRow], age_years: float, height_cm: float) -> Optional[KidsMatch]:
    """rows in chart order (smallest first). None when the chart has no rows."""
    if not rows:
        return None
    h = height_cm
    holding = [i for i, r in enumerate(rows) if _h(r)[0] <= h <= _h(r)[1]]
    by_age = next((i for i, r in enumerate(rows) if _age_ok(r, age_years)), None)
    hs = _fmt(h)

    if holding:
        two = len(holding) > 1
        aged = [i for i in holding if _age_ok(rows[i], age_years)]
        best = aged[0] if aged else holding[-1]  # on a shared boundary without an age match: the larger size
        size = rows[best].label
        us = _ltr(size)  # keeps labels like 3-4Y in order inside Urdu
        lo, hi = _h(rows[best])
        if two:
            a, b = rows[holding[0]].label, rows[holding[-1]].label
            ua, ub = _ltr(a), _ltr(b)
            reason = (f"Your child’s height ({hs} cm) is on the boundary between {a} and {b}; "
                      + (f"their age points to {size}." if aged else f"we chose the larger, {size}, for growing room."))
            reason_ur = (f"آپ کے بچے کا قد ({hs} {CM_UR}) {ua} اور {ub} کی حد پر ہے؛ "
                         + (f"عمر کے لحاظ سے {us} بہتر ہے۔" if aged
                            else f"بڑھنے کی گنجائش کے لیے بڑا سائز {us} چنا گیا۔"))
        elif _age_ok(rows[best], age_years):
            reason = (f"Your child’s height ({hs} cm) is inside {size}’s range ({_rng(lo, hi)} cm), "
                      f"and their age fits {size} too.")
            reason_ur = (f"آپ کے بچے کا قد ({hs} {CM_UR}) سائز {us} کی حد ({_ltr(_rng(lo, hi))} {CM_UR}) کے اندر ہے، "
                         f"اور عمر بھی {us} کے مطابق ہے۔")
        elif by_age is not None:
            other = rows[by_age].label
            uo = _ltr(other)
            reason = (f"Your child’s height ({hs} cm) is inside {size}’s range ({_rng(lo, hi)} cm). Their age points "
                      f"to {other}, but height matters more for fit.")
            reason_ur = (f"آپ کے بچے کا قد ({hs} {CM_UR}) سائز {us} کی حد ({_ltr(_rng(lo, hi))} {CM_UR}) کے اندر ہے۔ "
                         f"عمر کے لحاظ سے {uo} بنتا ہے، لیکن فٹنگ کے لیے قد زیادہ اہم ہے۔")
        else:
            reason = (f"Your child’s height ({hs} cm) is inside {size}’s range ({_rng(lo, hi)} cm). Their age is "
                      f"outside this chart, so we went by height.")
            reason_ur = (f"آپ کے بچے کا قد ({hs} {CM_UR}) سائز {us} کی حد ({_ltr(_rng(lo, hi))} {CM_UR}) کے اندر ہے۔ "
                         f"عمر اس چارٹ سے باہر ہے، اس لیے ہم نے قد کو دیکھا۔")
        place = (h - lo) / (hi - lo) if hi > lo else 0.5
        near_edge = place < EDGE or place > 1 - EDGE
        age_fits = _age_ok(rows[best], age_years)
        if age_fits and not near_edge:
            confidence = HIGH_C
        elif age_fits:
            confidence = NEAR_EDGE_C
        else:
            confidence = BOTH_C if near_edge else AGE_DIFFERS_C
        growth = place > 1 - EDGE and best < len(rows) - 1
    else:
        first_lo, _ = _h(rows[0])
        _, last_hi = _h(rows[-1])
        if h < first_lo:
            best, kind = 0, "below"
        elif h > last_hi:
            best, kind = len(rows) - 1, "above"
        else:  # in a gap between two sizes: the next larger one
            best, kind = next(i for i, r in enumerate(rows) if _h(r)[0] > h), "gap"
        size = rows[best].label
        us = _ltr(size)  # keeps labels like 3-4Y in order inside Urdu
        lo, hi = _h(rows[best])
        r_en, r_ur = _rng(lo, hi), _ltr(_rng(lo, hi))
        if kind == "below":
            reason = f"Your child’s height ({hs} cm) is below this chart’s smallest size, {size} ({r_en} cm)."
            reason_ur = f"آپ کے بچے کا قد ({hs} {CM_UR}) اس چارٹ کے سب سے چھوٹے سائز {us} ({r_ur} {CM_UR}) سے کم ہے۔"
        elif kind == "above":
            reason = f"Your child’s height ({hs} cm) is above this chart’s largest size, {size} ({r_en} cm)."
            reason_ur = f"آپ کے بچے کا قد ({hs} {CM_UR}) اس چارٹ کے سب سے بڑے سائز {us} ({r_ur} {CM_UR}) سے زیادہ ہے۔"
        else:
            reason = (f"Your child’s height ({hs} cm) falls between two sizes, so we chose the larger, "
                      f"{size} ({r_en} cm).")
            reason_ur = (f"آپ کے بچے کا قد ({hs} {CM_UR}) دو سائزوں کے درمیان ہے، اس لیے بڑا سائز {us} "
                         f"({r_ur} {CM_UR}) چنا گیا۔")
        confidence = OUTSIDE_C if kind != "gap" else AGE_DIFFERS_C
        growth = False

    level = "High" if confidence >= 75 else "Medium" if confidence >= 50 else "Low"
    growth_note = growth_note_ur = None
    if growth:
        nxt = rows[best + 1].label
        un = _ltr(nxt)
        growth_note = f"Your child is near the top of {size}. For room to grow, choose {nxt}."
        growth_note_ur = f"آپ کا بچہ {us} کی بالائی حد کے قریب ہے۔ بڑھنے کی گنجائش کے لیے {un} منتخب کریں۔"
    return KidsMatch(size, confidence, level, reason, reason_ur, growth_note, growth_note_ur)
