"""Calls the internal measurement service (services/measurement) from the gateway."""
from dataclasses import dataclass
from functools import lru_cache
from typing import Dict, Optional

import httpx

from . import config

# Cloud Run's metadata server issues ID tokens for the service account this gateway runs as.
METADATA_TOKEN_URL = "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/identity"


@lru_cache(maxsize=1)
def _client() -> httpx.Client:
    """One shared client for the whole process: it keeps connections open, and creating a client is slow
    (about a second on some machines, mostly loading TLS certificates). httpx clients are safe to share
    between threads."""
    return httpx.Client(timeout=config.MEASUREMENT_TIMEOUT_S)


def warm_up() -> None:
    _client()


class MeasurementUnavailable(Exception):
    """The measurement service could not be reached or returned an error."""


@dataclass
class Estimate:
    measurements: Dict[str, float]  # chest, waist, hip, shoulder in cm
    expected_error_cm: Dict[str, float]
    method: str
    model_version: str
    outside_training_range: bool
    photo_used: bool = False
    photo_note: Optional[str] = None  # why the photo wasn't used (safe to show)
    photo_note_code: Optional[str] = None  # the same as a code, for translation (WG-05)


def _headers() -> Dict[str, str]:
    if config.MEASUREMENT_AUTH != "gcp":
        return {}
    r = _client().get(METADATA_TOKEN_URL, params={"audience": config.MEASUREMENT_URL},
                  headers={"Metadata-Flavor": "Google"}, timeout=config.MEASUREMENT_TIMEOUT_S)
    r.raise_for_status()
    return {"Authorization": f"Bearer {r.text}"}


def _estimate_from(data: dict) -> Estimate:
    m = data["measurements"]
    return Estimate(
        measurements={"chest": m["chest_cm"], "waist": m["waist_cm"], "hip": m["hip_cm"],
                      "shoulder": m["shoulder_cm"]},
        expected_error_cm=data["expected_error_cm"],
        method=data["method"],
        model_version=data["model_version"],
        outside_training_range=data["outside_training_range"],
        photo_used=data.get("photo_used", False),
        photo_note=data.get("photo_note"),
        photo_note_code=data.get("photo_note_code"),
    )


def measure(height_cm: float, weight_kg: float, age_bracket: str, gender: str, front: bytes,
            side: Optional[bytes]) -> Estimate:
    """BM-01: measurements from the photos plus the profile. The photos go straight through, in memory."""
    form = {"height_cm": str(height_cm), "weight_kg": str(weight_kg), "age_bracket": age_bracket, "gender": gender}
    files = {"front": ("front.jpg", front, "image/jpeg")}
    if side is not None:
        files["side"] = ("side.jpg", side, "image/jpeg")
    try:
        r = _client().post(f"{config.MEASUREMENT_URL}/v1/measure", data=form, files=files, headers=_headers(),
                       timeout=config.MEASUREMENT_PHOTO_TIMEOUT_S)
        r.raise_for_status()
        return _estimate_from(r.json())
    except (httpx.HTTPError, ValueError, KeyError) as err:
        raise MeasurementUnavailable(str(err)) from err


def estimate(height_cm: float, weight_kg: float, age_bracket: str, gender: str) -> Estimate:
    """BM-07 no-photo estimate."""
    body = {"height_cm": height_cm, "weight_kg": weight_kg, "age_bracket": age_bracket, "gender": gender}
    try:
        r = _client().post(f"{config.MEASUREMENT_URL}/v1/estimate", json=body, headers=_headers(),
                       timeout=config.MEASUREMENT_TIMEOUT_S)
        r.raise_for_status()
        data = r.json()
    except (httpx.HTTPError, ValueError) as err:
        raise MeasurementUnavailable(str(err)) from err
    return _estimate_from(data)
