"""BM-01 pipeline: photos plus profile -> measurements. Shared by the service and training/check_photos.py."""
from dataclasses import dataclass
from typing import Dict, Optional

from . import estimator, photo

DISAGREE = ("Your photo and your height and weight gave very different results, often because of loose clothing, "
            "so we used your height and weight.")


@dataclass
class Result:
    measurements: Dict[str, float]
    method: str  # photo_front, photo_front_side or profile_fallback
    note: Optional[str]  # why a photo (or the side photo) wasn't used
    # The same as a code for translation (WG-05): "front:<problem>", "side:<problem>" or "disagree".
    note_code: Optional[str] = None


def run(front: bytes, side: Optional[bytes], height_cm: float, weight_kg: float, bracket: str,
        gender: str) -> Result:
    profile = estimator.estimate(height_cm, weight_kg, bracket, gender)
    try:
        widths = photo.measure(front, height_cm, "front").values
    except photo.PhotoProblem as err:
        return Result(profile, "profile_fallback", str(err), f"front:{err.code}")
    depths, note, code = None, None, None
    if side is not None:
        try:
            depths = photo.measure(side, height_cm, "side").values
        except photo.PhotoProblem as err:
            note, code = f"We used only your front photo: {err}", f"side:{err.code}"
    m = estimator.photo_estimate(widths, depths, height_cm, weight_kg, bracket, gender)
    if estimator.disagreement(m, profile):
        return Result(profile, "profile_fallback", DISAGREE, "disagree")
    return Result(m, "photo_front_side" if depths is not None else "photo_front", note, code)
