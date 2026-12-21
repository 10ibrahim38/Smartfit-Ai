"""Size chart rules for PC-03: unit conversion and range validation (risk R-04: no gaps or overlaps).

Checks run on the values exactly as the merchant typed them (cm or inches), so error messages use the
merchant's own numbers. Valid charts are then converted to cm for storage.
"""
from typing import Dict, List, Optional

from .models import ChartType, MeasureUnit
from .schemas import SizeChartIn, SizeChartRowIn

CM_PER_INCH = 2.54
GIRTHS = ("chest", "waist", "hip", "shoulder")
TOLERANCE = 0.01  # adjacent sizes must meet: the next size starts where the previous one ends

# Plausible limits, in cm (years for age)
LIMITS = {"chest": (10, 250), "waist": (10, 250), "hip": (10, 250), "shoulder": (10, 250),
          "height": (40, 200), "age": (0, 18), "length": (10, 250)}


class ChartError(ValueError):
    """A chart that breaks a rule; the message is shown to the merchant as is."""


def to_cm(value: Optional[float], unit: MeasureUnit) -> Optional[float]:
    if value is None:
        return None
    return round(value * CM_PER_INCH if unit == MeasureUnit.IN else value, 1)


def _fmt(v: float) -> str:
    return f"{v:g}"


def _suffix(dim: str, unit: MeasureUnit) -> str:
    if dim == "age":
        return " years"
    return " in" if unit == MeasureUnit.IN else " cm"


def _check_dimension(rows: List[SizeChartRowIn], dim: str, unit: MeasureUnit, required: bool) -> bool:
    """Validates one min/max column pair across all rows. Returns True when the column is used."""
    pairs = [(getattr(r, f"{dim}_min"), getattr(r, f"{dim}_max")) for r in rows]
    used = any(lo is not None or hi is not None for lo, hi in pairs)
    if not used and not required:
        return False
    sfx = _suffix(dim, unit)
    lo_limit, hi_limit = LIMITS[dim]
    for row, (lo, hi) in zip(rows, pairs, strict=False):
        if lo is None or hi is None:
            raise ChartError(f"Size {row.label}: enter both the smallest and largest {dim}"
                             f" (fill this column for every size, or leave it empty for all sizes).")
        if lo >= hi:
            raise ChartError(f"Size {row.label}: the {dim} range {_fmt(lo)}–{_fmt(hi)}{sfx} "
                             f"must go from small to large.")
        for v in (lo, hi):
            v_cm = v if dim == "age" else to_cm(v, unit)
            if v_cm is None or not lo_limit <= v_cm <= hi_limit:
                raise ChartError(f"Size {row.label}: {dim} {_fmt(v)}{sfx} is outside the allowed range.")
    for prev, nxt, (_, prev_hi), (next_lo, _) in zip(rows, rows[1:], pairs, pairs[1:], strict=False):
        assert prev_hi is not None and next_lo is not None
        if next_lo > prev_hi + TOLERANCE:
            raise ChartError(f"Gap in {dim} between {prev.label} and {nxt.label}: {prev.label} ends at "
                             f"{_fmt(prev_hi)}{sfx} but {nxt.label} starts at {_fmt(next_lo)}{sfx}. "
                             f"{nxt.label} should start at {_fmt(prev_hi)}{sfx}.")
        if next_lo < prev_hi - TOLERANCE:
            raise ChartError(f"Overlap in {dim} between {prev.label} and {nxt.label}: {prev.label} ends at "
                             f"{_fmt(prev_hi)}{sfx} but {nxt.label} starts at {_fmt(next_lo)}{sfx}. "
                             f"{nxt.label} should start at {_fmt(prev_hi)}{sfx}.")
    return True


def validate_and_convert(body: SizeChartIn) -> tuple[float, List[Dict[str, Optional[float] | str | int]]]:
    """Returns (ease_cm, rows in cm ready to store) or raises ChartError."""
    rows = body.rows
    labels = [r.label.lower() for r in rows]
    for i, label in enumerate(labels):
        if label in labels[:i]:
            raise ChartError(f"Size {rows[i].label} appears twice. Each size needs its own label.")

    kids = body.chart_type == ChartType.KIDS
    used = [d for d in GIRTHS if _check_dimension(rows, d, body.unit, required=False)]
    if kids:
        _check_dimension(rows, "age", body.unit, required=True)
        _check_dimension(rows, "height", body.unit, required=True)
    elif not used:
        raise ChartError("Add at least one body measurement column (chest, waist, hip or shoulder).")

    for r in rows:
        if r.length is not None:
            length_cm = to_cm(r.length, body.unit)
            lo, hi = LIMITS["length"]
            if length_cm is None or not lo <= length_cm <= hi:
                raise ChartError(f"Size {r.label}: length {_fmt(r.length)}{_suffix('length', body.unit)} "
                                 f"is outside the allowed range.")

    out = []
    for pos, r in enumerate(rows):
        row: Dict[str, Optional[float] | str | int] = {"position": pos, "label": r.label}
        for d in GIRTHS:
            row[f"{d}_min"] = to_cm(getattr(r, f"{d}_min"), body.unit) if d in used else None
            row[f"{d}_max"] = to_cm(getattr(r, f"{d}_max"), body.unit) if d in used else None
        row["length_cm"] = to_cm(r.length, body.unit)
        row["age_min"] = r.age_min if kids else None
        row["age_max"] = r.age_max if kids else None
        row["height_min"] = to_cm(r.height_min, body.unit) if kids else None
        row["height_max"] = to_cm(r.height_max, body.unit) if kids else None
        out.append(row)
    ease_cm = to_cm(body.ease, body.unit) or 0.0
    return ease_cm, out
