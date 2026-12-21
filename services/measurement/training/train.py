"""BM-07 training: body measurements from height, weight, age range and gender (no photo).

Data: ANSUR II public release (US Army anthropometric survey, 2012; 4,082 men and 1,986 women).
Download the two CSV files into services/measurement/data/ first (see README). They are not stored in git.

Run from services/measurement:
    python training/train.py

Writes model/<target>.txt (LightGBM models) and model/metadata.json (version, accuracy on held-out people).
"""
import json
import sys
from datetime import date
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.features import AGE_MIDPOINT, FEATURES, TARGETS, age_bracket, feature_row  # noqa: E402

DATA = ROOT / "data"
MODEL = ROOT / "model"
SEED = 42
# ANSUR II column (mm) for each target
SOURCE = {"chest": "chestcircumference", "waist": "waistcircumference", "hip": "buttockcircumference",
          "shoulder": "biacromialbreadth"}
# Body sizes grow almost linearly with height and weight, so small trees with a linear fit in each leaf
# work best: deeper trees did slightly worse than plain linear regression on the held-out people.
PARAMS = dict(n_estimators=400, learning_rate=0.03, num_leaves=4, min_child_samples=80, linear_tree=True,
              random_state=SEED, verbose=-1)


def load() -> pd.DataFrame:
    frames = []
    for gender, file in (("MALE", "ANSUR_II_MALE_Public.csv"), ("FEMALE", "ANSUR_II_FEMALE_Public.csv")):
        df = pd.read_csv(DATA / file, encoding="latin-1")
        df["gender"] = gender
        frames.append(df)
    raw = pd.concat(frames, ignore_index=True)
    out = pd.DataFrame({
        "height_cm": raw["stature"] / 10,
        "weight_kg": raw["weightkg"] / 10,
        "age_bracket": raw["Age"].map(age_bracket),
        "gender": raw["gender"],
        "race": raw["DODRace"],
    })
    for target, col in SOURCE.items():
        out[target] = raw[col] / 10
    return out.dropna()


def features(df: pd.DataFrame) -> np.ndarray:
    return np.array([feature_row(h, w, a, g) for h, w, a, g in
                     zip(df["height_cm"], df["weight_kg"], df["age_bracket"], df["gender"], strict=True)])


def report(err: np.ndarray) -> dict:
    a = np.abs(err)
    return {"mae_cm": round(float(a.mean()), 2), "p90_cm": round(float(np.percentile(a, 90)), 2),
            "within_3cm_pct": round(float((a <= 3).mean() * 100), 1)}


def main() -> None:
    df = load()
    train, test = train_test_split(df, test_size=0.2, random_state=SEED, stratify=df["gender"])
    x_train, x_test = features(train), features(test)
    MODEL.mkdir(exist_ok=True)
    accuracy: dict = {}
    print(f"Training on {len(train)} people, testing on {len(test)} people they have never seen.\n")
    print(f"{'target':9} {'baseline MAE':>13} {'LightGBM MAE':>13} {'within 3 cm':>12}   by gender (MAE)")
    for target in TARGETS:
        y_train, y_test = train[target].to_numpy(), test[target].to_numpy()
        base = LinearRegression().fit(x_train, y_train)
        model = lgb.LGBMRegressor(**PARAMS).fit(x_train, y_train)
        pred = model.predict(x_test)
        overall = report(pred - y_test)
        by_gender = {g: report(pred[(test["gender"] == g).to_numpy()] - y_test[(test["gender"] == g).to_numpy()])
                     for g in ("FEMALE", "MALE")}
        base_mae = report(base.predict(x_test) - y_test)["mae_cm"]
        accuracy[target] = {**overall, "baseline_linear_mae_cm": base_mae, "by_gender": by_gender}
        print(f"{target:9} {base_mae:>10.2f} cm {overall['mae_cm']:>10.2f} cm {overall['within_3cm_pct']:>10.1f} %"
              f"   F {by_gender['FEMALE']['mae_cm']:.2f} / M {by_gender['MALE']['mae_cm']:.2f}")
        model.booster_.save_model(str(MODEL / f"{target}.txt"))

    meta = {
        "model_version": f"bm07-tabular-{date.today().isoformat()}",
        "method": "LightGBM regression per measurement; inputs: height, weight, BMI, age-range midpoint, gender",
        "features": FEATURES,
        "dataset": "ANSUR II public release (US Army, 2012)",
        "train_people": len(train),
        "test_people": len(test),
        "age_midpoints": AGE_MIDPOINT,
        "training_range": {"height_cm": [float(df.height_cm.min()), float(df.height_cm.max())],
                           "weight_kg": [float(df.weight_kg.min()), float(df.weight_kg.max())]},
        "accuracy_on_test_people": accuracy,
        "notes": ["ANSUR II measures US soldiers; it is not a South Asian sample, so errors for our shoppers may be "
                  "larger than shown here until we can validate on local data.",
                  "'shoulder' is biacromial breadth (shoulder bone to shoulder bone).",
                  "'waist' is ANSUR II waist circumference at the navel (omphalion). Brand size charts often use "
                  "the natural (narrowest) waist, which is smaller, so size matching (BM-02) must allow for this."],
    }
    (MODEL / "metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved models and metadata to {MODEL}")


if __name__ == "__main__":
    main()
