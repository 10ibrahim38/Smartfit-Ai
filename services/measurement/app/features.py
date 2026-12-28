"""Model inputs, shared by training and the running service so both build features the same way."""
from typing import Dict, List

TARGETS: List[str] = ["chest", "waist", "hip", "shoulder"]
FEATURES: List[str] = ["height_cm", "weight_kg", "bmi", "age", "is_female"]

# The widget asks for an age range, not an exact age, so the model is trained on the same midpoints.
AGE_MIDPOINT: Dict[str, float] = {"18-24": 21.0, "25-34": 29.5, "35-44": 39.5, "45-54": 49.5, "55+": 57.0}


def age_bracket(age: float) -> str:
    """Exact age -> the widget's age range (ANSUR II includes a few 17-year-olds; they count as 18-24)."""
    if age < 25:
        return "18-24"
    if age < 35:
        return "25-34"
    if age < 45:
        return "35-44"
    if age < 55:
        return "45-54"
    return "55+"


def feature_row(height_cm: float, weight_kg: float, bracket: str, gender: str) -> List[float]:
    """gender is FEMALE or MALE here; 'prefer not to say' is handled by averaging both (see estimator)."""
    bmi = weight_kg / (height_cm / 100) ** 2
    return [height_cm, weight_kg, bmi, AGE_MIDPOINT[bracket], 1.0 if gender == "FEMALE" else 0.0]


# BM-01: body widths (front photo) and depths (side photo) in cm, measured from the shopper's outline.
# Training uses the matching ANSUR II columns; the running service measures them from photos.
FRONT: List[str] = ["chest_w", "waist_w", "hip_w", "shoulder_w"]
SIDE: List[str] = ["chest_d", "waist_d", "hip_d"]


def photo_row(widths: Dict[str, float], height_cm: float, weight_kg: float, bracket: str, gender: str,
              depths: Dict[str, float] | None = None) -> List[float]:
    """Profile inputs, then front widths, then (if the model uses a side photo) depths."""
    row = feature_row(height_cm, weight_kg, bracket, gender) + [widths[k] for k in FRONT]
    return row + [depths[k] for k in SIDE] if depths is not None else row
