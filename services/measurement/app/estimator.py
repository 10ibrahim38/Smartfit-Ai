"""BM-07 estimator: loads the trained LightGBM models once and predicts body measurements in cm."""
import json
from functools import lru_cache
from pathlib import Path
from typing import Dict

import lightgbm as lgb
import numpy as np

from .features import TARGETS, feature_row

MODEL_DIR = Path(__file__).resolve().parent.parent / "model"


@lru_cache(maxsize=1)
def models() -> Dict[str, lgb.Booster]:
    # Read as text and normalise line endings: LightGBM rejects model files with Windows (CRLF) line endings.
    def load(target: str) -> lgb.Booster:
        text = (MODEL_DIR / f"{target}.txt").read_text(encoding="utf-8").replace("\r\n", "\n")
        return lgb.Booster(model_str=text)
    return {t: load(t) for t in TARGETS}


@lru_cache(maxsize=1)
def metadata() -> dict:
    return json.loads((MODEL_DIR / "metadata.json").read_text(encoding="utf-8"))


def _predict(height_cm: float, weight_kg: float, bracket: str, gender: str) -> Dict[str, float]:
    x = np.array([feature_row(height_cm, weight_kg, bracket, gender)])
    return {t: float(m.predict(x)[0]) for t, m in models().items()}


def estimate(height_cm: float, weight_kg: float, bracket: str, gender: str) -> Dict[str, float]:
    """Measurements in cm, rounded to 0.1. 'Prefer not to say' averages the female and male estimates."""
    if gender == "PREFER_NOT_TO_SAY":
        f = _predict(height_cm, weight_kg, bracket, "FEMALE")
        m = _predict(height_cm, weight_kg, bracket, "MALE")
        raw = {t: (f[t] + m[t]) / 2 for t in TARGETS}
    else:
        raw = _predict(height_cm, weight_kg, bracket, gender)
    return {t: round(v, 1) for t, v in raw.items()}


def outside_training_range(height_cm: float, weight_kg: float) -> bool:
    """True when the shopper is taller/shorter/heavier/lighter than anyone in the training data."""
    rng = metadata()["training_range"]
    h_lo, h_hi = rng["height_cm"]
    w_lo, w_hi = rng["weight_kg"]
    return not (h_lo <= height_cm <= h_hi and w_lo <= weight_kg <= w_hi)


def expected_error_cm() -> Dict[str, float]:
    """Average error on people the model never saw during training (from metadata.json)."""
    acc = metadata()["accuracy_on_test_people"]
    return {t: acc[t]["mae_cm"] for t in TARGETS}
