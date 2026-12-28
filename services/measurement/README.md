# SmartFit AI — measurement service

Internal FastAPI service that estimates body measurements. Only the API gateway (`apps/api`) calls it; on
Cloud Run it is deployed **without** public access (`--no-allow-unauthenticated`).

| Endpoint | Purpose | Story |
|---|---|---|
| `POST /v1/estimate` | Chest, waist, hip and shoulder (cm) from height, weight, age range and gender — no photo | BM-07 |
| `POST /v1/measure` | The same from a front photo (and optional side photo) plus the profile; multipart form | BM-01 |
| `GET /v1/model` | Model version, training data and measured accuracy | BM-07 |
| `GET /health` | Health check | — |

Photos sent to `/v1/measure` are processed in memory and never stored. How it works, accuracy and limits:
[ACCURACY.md](ACCURACY.md).

## Example

```
POST /v1/estimate
{"height_cm": 162, "weight_kg": 58, "age_bracket": "25-34", "gender": "FEMALE"}
```
returns the measurements, `method: "no_photo_model"`, the model version, the expected error per measurement
and `outside_training_range` (true when the shopper's height or weight is beyond the training data).

## The model (BM-07)

* **Data:** ANSUR II public release (US Army anthropometric survey, 2012): 4,082 men and 1,986 women.
  Download from https://www.openlab.psu.edu/ansur2/ and save `ANSUR_II_MALE_Public.csv` and
  `ANSUR_II_FEMALE_Public.csv` in `data/` (not stored in git).
* **Inputs:** height, weight, BMI, age-range midpoint, gender. "Prefer not to say" averages the female and
  male estimates.
* **Model:** one LightGBM regressor per measurement (small trees with a linear fit in each leaf).
* **Shoulder** means biacromial breadth (shoulder bone to shoulder bone).
* **Waist** is measured at the navel in ANSUR II. Many brand charts use the natural (narrowest) waist, which is
  smaller, so size matching (BM-02) has to allow for the difference.
* **Accuracy** on 1,214 people kept out of training is in `model/metadata.json` and printed by the training script.
* **Limitation:** ANSUR II measures US soldiers, not South Asian shoppers, so real errors for our users may be
  larger until we can check against local measurements.

## Run locally

```
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt -r requirements-train.txt
.venv\Scripts\python training\train.py          # retrain BM-07 (needs data/)
.venv\Scripts\python training\train_photo.py    # retrain the BM-01 photo models (needs data/)
.venv\Scripts\python -m app.pose_model           # download the pose model (checked by SHA-256; not in git)
.venv\Scripts\uvicorn app.main:app --port 8001  # run
.venv\Scripts\pytest -q                         # quick checks
```
