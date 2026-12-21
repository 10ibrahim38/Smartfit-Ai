"""BM-01 training: chest, waist, hip and shoulder from body widths (and depths) measured on a photo.

The photo gives widths in cm (front photo) and depths in cm (side photo), scaled by the shopper's height.
ANSUR II measured the same widths and depths with callipers on 6,068 people, together with the circumferences,
so a model can learn how they relate. Photo outlines are never exact (clothes, hair, pose), so during training
every width and depth gets random measuring error of about PHOTO_ERROR_CM; the model then learns how much to
trust them compared with height, weight, age range and gender.

Run from services/measurement (needs data/, see README):
    python training/train_photo.py

Writes model/photo_front_<target>.txt, model/photo_side_<target>.txt and model/photo_metadata.json.
"""
import json
import sys
from datetime import date
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from train import PARAMS, SEED, SOURCE, report  # noqa: E402

from app.features import FEATURES, FRONT, SIDE, TARGETS, age_bracket, photo_row  # noqa: E402

DATA = ROOT / "data"
MODEL = ROOT / "model"
# ANSUR II column (mm) for each width / depth the photo measures
WIDTH = {"chest_w": "chestbreadth", "waist_w": "waistbreadth", "hip_w": "hipbreadth", "shoulder_w": "bideltoidbreadth"}
DEPTH = {"chest_d": "chestdepth", "waist_d": "waistdepth", "hip_d": "buttockdepth"}
PHOTO_ERROR_CM = 1.5  # assumed typical error of a width or depth read from a photo outline (standard deviation)
COPIES = 5  # each training person is used this many times, each with different random measuring error


def load() -> pd.DataFrame:
    frames = []
    for gender, file in (("MALE", "ANSUR_II_MALE_Public.csv"), ("FEMALE", "ANSUR_II_FEMALE_Public.csv")):
        df = pd.read_csv(DATA / file, encoding="latin-1")
        df["gender"] = gender
        frames.append(df)
    raw = pd.concat(frames, ignore_index=True)
    out = pd.DataFrame({"height_cm": raw["stature"] / 10, "weight_kg": raw["weightkg"] / 10,
                        "age_bracket": raw["Age"].map(age_bracket), "gender": raw["gender"]})
    for name, col in {**WIDTH, **DEPTH, **SOURCE}.items():
        out[name] = raw[col] / 10
    return out.dropna()


def with_error(df: pd.DataFrame, rng: np.random.Generator, copies: int) -> pd.DataFrame:
    noisy = pd.concat([df] * copies, ignore_index=True)
    for col in [*FRONT, *SIDE]:
        noisy[col] = noisy[col] + rng.normal(0, PHOTO_ERROR_CM, len(noisy))
    return noisy


def matrix(df: pd.DataFrame, side: bool) -> np.ndarray:
    rows = []
    for r in df.itertuples(index=False):
        d = r._asdict()
        rows.append(photo_row({k: d[k] for k in FRONT}, d["height_cm"], d["weight_kg"], d["age_bracket"],
                              d["gender"], {k: d[k] for k in SIDE} if side else None))
    return np.array(rows)


def main() -> None:
    rng = np.random.default_rng(SEED)
    df = load()
    # Same split as BM-07 (same seed and stratification), so both are tested on the same unseen people.
    train, test = train_test_split(df, test_size=0.2, random_state=SEED, stratify=df["gender"])
    train_noisy = with_error(train, rng, COPIES)
    test_noisy = with_error(test, rng, 1)  # test people get photo-like error too, once
    MODEL.mkdir(exist_ok=True)
    accuracy: dict = {}
    print(f"Training on {len(train)} people (x{COPIES} with simulated photo error), testing on {len(test)} unseen.\n")
    print(f"{'target':9} {'front photo':>12} {'front+side':>11}   (MAE, simulated {PHOTO_ERROR_CM} cm photo error)")
    for target in TARGETS:
        accuracy[target] = {}
        for kind, side in (("front", False), ("side", True)):
            model = lgb.LGBMRegressor(**PARAMS).fit(matrix(train_noisy, side), train_noisy[target].to_numpy())
            pred = model.predict(matrix(test_noisy, side))
            y = test[target].to_numpy()
            by_gender = {g: report(pred[(test["gender"] == g).to_numpy()] - y[(test["gender"] == g).to_numpy()])
                         for g in ("FEMALE", "MALE")}
            accuracy[target][kind] = {**report(pred - y), "by_gender": by_gender}
            model.booster_.save_model(str(MODEL / f"photo_{kind}_{target}.txt"))
        f, s = accuracy[target]["front"]["mae_cm"], accuracy[target]["side"]["mae_cm"]
        print(f"{target:9} {f:>9.2f} cm {s:>8.2f} cm")

    meta = {
        "model_version": f"bm01-photo-{date.today().isoformat()}",
        "method": "LightGBM regression per measurement; inputs: BM-07 profile inputs plus body widths from the "
                  "front photo (and depths from the side photo), in cm",
        "features_front": FEATURES + FRONT,
        "features_side": FEATURES + FRONT + SIDE,
        "dataset": "ANSUR II public release (US Army, 2012): calliper widths/depths and tape circumferences",
        "train_people": len(train),
        "test_people": len(test),
        "simulated_photo_error_cm": PHOTO_ERROR_CM,
        "accuracy_on_test_people": accuracy,
        "notes": ["Accuracy here assumes widths read from a photo are off by about "
                  f"{PHOTO_ERROR_CM} cm on average. Real error depends on clothing, pose and the camera, and must "
                  "be checked with tape-measured volunteers (training/check_photos.py).",
                  "Width = ANSUR chest/waist/hip breadth and bideltoid (outer shoulder) breadth; depth = chest, "
                  "waist and buttock depth."],
    }
    (MODEL / "photo_metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved photo models and metadata to {MODEL}")


if __name__ == "__main__":
    main()
