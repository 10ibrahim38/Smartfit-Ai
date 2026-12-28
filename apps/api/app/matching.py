"""BM-02 size matching: compares estimated body measurements with a brand's adult size chart.

How a size is chosen
1. Fit preference moves the shopper's measurements a little: slim -2 cm, loose +2 cm (so near a boundary a
   slim-fit shopper gets the smaller size and a loose-fit shopper the larger one).
2. Fabric stretch lets a body be slightly above a size's largest value and still fit: none 0, low 1, high 3 cm.
3. The estimates are not exact (BM-07 reports its average error per measurement). For each size we work out how
   likely the shopper's true measurement falls inside that size's range, per measurement, and combine them
   (chest and hip count most; waist counts less because the model's waist is measured at the navel while
   brand charts usually use the natural waist).
4. The most likely size wins. Confidence is the lower of (a) that size's share of the total likelihood across all
   sizes (how clearly it wins) and (b) the chance that it really fits on every measurement. (b) matters at the ends
   of a chart: the largest size always "wins" for a shopper bigger than the chart, but it may not fit them.

The constants below are design choices for this sprint, not measured facts; tune them with real shopper feedback.
"""
import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence

from . import i18n
from .models import FabricStretch, FitPreference, SizeChartRow

DIMS = ("chest", "waist", "hip", "shoulder")
FIT_SHIFT_CM = {FitPreference.SLIM: -2.0, FitPreference.REGULAR: 0.0, FitPreference.LOOSE: 2.0}
STRETCH_ALLOWANCE_CM = {FabricStretch.NONE: 0.0, FabricStretch.LOW: 1.0, FabricStretch.HIGH: 3.0}
WEIGHT = {"chest": 1.0, "hip": 1.0, "shoulder": 0.6, "waist": 0.5}
MAE_TO_SD = 1.25  # for normally distributed errors, standard deviation ~ 1.25 x mean absolute error
HIGH, MEDIUM = 75, 50
CAP_OUTSIDE_TRAINING = 60  # shopper taller/shorter/heavier/lighter than anyone the model learned from
CAP_OUTSIDE_CHART = 40  # shopper smaller than the smallest size or larger than the largest
FIT_WORDS = {FitPreference.SLIM: "slim", FitPreference.REGULAR: "regular", FitPreference.LOOSE: "loose"}


@dataclass
class Match:
    size: str
    confidence: int  # 1-99
    level: str  # High / Medium / Low
    reason: str
    alternative: Optional[str]
    alternative_note: Optional[str]
    reason_ur: str = ""  # WG-05: the same sentences in Urdu
    alternative_note_ur: Optional[str] = None


def _phi(z: float) -> float:
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def _fmt(v: float) -> str:
    return f"{round(v, 1):g}"


def _range(row: SizeChartRow, dim: str) -> tuple[float, float]:
    lo, hi = getattr(row, f"{dim}_min"), getattr(row, f"{dim}_max")
    assert lo is not None and hi is not None
    return lo, hi


def match_size(measurements: Dict[str, float], errors_cm: Dict[str, float], rows: Sequence[SizeChartRow],
               fit: FitPreference, stretch: FabricStretch, outside_training_range: bool = False) -> Optional[Match]:
    """Returns the best size, or None when the chart has no measurement the model estimates."""
    dims = [d for d in DIMS if d in measurements and rows and getattr(rows[0], f"{d}_min") is not None]
    if not dims:
        return None
    shift, allow = FIT_SHIFT_CM[fit], STRETCH_ALLOWANCE_CM[stretch]
    eff = {d: measurements[d] + shift for d in dims}
    sd = {d: max(errors_cm.get(d, 3.0), 0.5) * MAE_TO_SD for d in dims}
    total_w = sum(WEIGHT[d] for d in dims)
    last = len(rows) - 1

    def likelihood(i: int, open_ends: bool) -> float:
        log_sum = 0.0
        for d in dims:
            lo, hi = _range(rows[i], d)
            # For choosing, the smallest size also covers anyone smaller and the largest anyone larger.
            p_lo = 0.0 if open_ends and i == 0 else _phi((lo - eff[d]) / sd[d])
            p_hi = 1.0 if open_ends and i == last else _phi((hi + allow - eff[d]) / sd[d])
            log_sum += WEIGHT[d] * math.log(max(p_hi - p_lo, 1e-9))
        return math.exp(log_sum / total_w)

    scores = [likelihood(i, open_ends=True) for i in range(len(rows))]
    best = max(range(len(rows)), key=lambda i: scores[i])
    share = scores[best] / sum(scores)
    fits = likelihood(best, open_ends=False)  # chance the chosen size really fits (weighted across measurements)
    confidence = max(1, min(99, round(min(share, fits) * 100)))

    main = max(dims, key=lambda d: WEIGHT[d])
    lo0, _ = _range(rows[0], main)
    _, hi_last = _range(rows[-1], main)
    below_chart = best == 0 and eff[main] < lo0
    above_chart = best == last and eff[main] > hi_last + allow
    if outside_training_range:
        confidence = min(confidence, CAP_OUTSIDE_TRAINING)
    if below_chart or above_chart:
        confidence = min(confidence, CAP_OUTSIDE_CHART)
    level = "High" if confidence >= HIGH else "Medium" if confidence >= MEDIUM else "Low"

    row = rows[best]
    reason, reason_ur = _reason(measurements, dims, main, row, allow, fit, below_chart, above_chart)

    alternative = alternative_note = alternative_note_ur = None
    ranked = sorted(range(len(rows)), key=lambda i: scores[i], reverse=True)
    if len(ranked) > 1 and scores[ranked[1]] / sum(scores) >= 0.2:
        alt = ranked[1]
        alternative = rows[alt].label
        alternative_note = (f"You’re close to {alternative} too — choose it for a roomier fit." if alt > best
                            else f"You’re close to {alternative} too — choose it for a closer fit.")
        alternative_note_ur = i18n.alternative_ur(alternative, roomier=alt > best)
    return Match(row.label, confidence, level, reason, alternative, alternative_note, reason_ur, alternative_note_ur)


def _reason(m: Dict[str, float], dims: List[str], main: str, row: SizeChartRow, allow: float, fit: FitPreference,
            below_chart: bool, above_chart: bool) -> tuple[str, str]:
    """The reason in English and in Urdu (WG-05)."""
    size = row.label
    lo, hi = _range(row, main)
    kind = ("below_chart" if below_chart else "above_chart" if above_chart else "inside" if lo <= m[main] <= hi
            else "just_below" if m[main] < lo else "just_above")
    ur = [i18n.reason_main_ur(kind, main, _fmt(m[main]), size, _fmt(lo), _fmt(hi))]
    if below_chart:
        parts = [f"Your estimated {main} ({_fmt(m[main])} cm) is below this brand’s smallest size, {size} "
                 f"({_fmt(lo)}–{_fmt(hi)} cm), so {size} is the closest it offers."]
    elif above_chart:
        parts = [f"Your estimated {main} ({_fmt(m[main])} cm) is above this brand’s largest size, {size} "
                 f"({_fmt(lo)}–{_fmt(hi)} cm), so {size} is the closest it offers."]
    elif lo <= m[main] <= hi:
        parts = [f"Your {main} ({_fmt(m[main])} cm) sits inside this brand’s {size} range ({_fmt(lo)}–{_fmt(hi)} cm)."]
    else:
        side = "just below" if m[main] < lo else "just above"
        parts = [f"Your {main} ({_fmt(m[main])} cm) is {side} this brand’s {size} range ({_fmt(lo)}–{_fmt(hi)} cm)."]

    # Mention the measurement that is furthest outside the chosen size, if any. Waist is left out: the model's
    # waist is taken at the navel, so comparing it with a natural-waist chart would give false warnings.
    worst, worst_gap = None, 0.0
    for d in dims:
        if d in (main, "waist"):
            continue
        d_lo, d_hi = _range(row, d)
        gap = d_lo - m[d] if m[d] < d_lo else m[d] - (d_hi + allow) if m[d] > d_hi + allow else 0.0
        if gap > worst_gap:
            worst, worst_gap = d, gap
    if worst is not None and worst_gap >= 1.5 and not (below_chart or above_chart):
        d_lo, d_hi = _range(row, worst)
        feel = "snug" if m[worst] > d_hi else "loose"
        parts.append(f"Your {worst} ({_fmt(m[worst])} cm) is outside {size}’s range ({_fmt(d_lo)}–{_fmt(d_hi)} cm), "
                     f"so it may feel {feel} there.")
        ur.append(i18n.reason_other_ur(worst, _fmt(m[worst]), size, _fmt(d_lo), _fmt(d_hi), feel))

    if fit != FitPreference.REGULAR:
        parts.append(f"We allowed for your {FIT_WORDS[fit]} fit preference.")
        ur.append(i18n.reason_fit_ur(fit.value))
    return " ".join(parts), " ".join(ur)
