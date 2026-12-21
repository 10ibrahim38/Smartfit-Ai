"""Calls the internal measurement service (services/measurement) from the gateway."""
from dataclasses import dataclass
from typing import Dict

import httpx

from . import config

# Cloud Run's metadata server issues ID tokens for the service account this gateway runs as.
METADATA_TOKEN_URL = "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/identity"


class MeasurementUnavailable(Exception):
    """The measurement service could not be reached or returned an error."""


@dataclass
class Estimate:
    measurements: Dict[str, float]  # chest, waist, hip, shoulder in cm
    expected_error_cm: Dict[str, float]
    method: str
    model_version: str
    outside_training_range: bool


def _headers() -> Dict[str, str]:
    if config.MEASUREMENT_AUTH != "gcp":
        return {}
    r = httpx.get(METADATA_TOKEN_URL, params={"audience": config.MEASUREMENT_URL},
                  headers={"Metadata-Flavor": "Google"}, timeout=config.MEASUREMENT_TIMEOUT_S)
    r.raise_for_status()
    return {"Authorization": f"Bearer {r.text}"}


def estimate(height_cm: float, weight_kg: float, age_bracket: str, gender: str) -> Estimate:
    """BM-07 no-photo estimate."""
    body = {"height_cm": height_cm, "weight_kg": weight_kg, "age_bracket": age_bracket, "gender": gender}
    try:
        r = httpx.post(f"{config.MEASUREMENT_URL}/v1/estimate", json=body, headers=_headers(),
                       timeout=config.MEASUREMENT_TIMEOUT_S)
        r.raise_for_status()
        data = r.json()
    except (httpx.HTTPError, ValueError) as err:
        raise MeasurementUnavailable(str(err)) from err
    m = data["measurements"]
    return Estimate(
        measurements={"chest": m["chest_cm"], "waist": m["waist_cm"], "hip": m["hip_cm"],
                      "shoulder": m["shoulder_cm"]},
        expected_error_cm=data["expected_error_cm"],
        method=data["method"],
        model_version=data["model_version"],
        outside_training_range=data["outside_training_range"],
    )
