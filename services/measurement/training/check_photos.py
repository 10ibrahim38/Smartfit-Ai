"""BM-01 real-photo accuracy check with tape-measured volunteers.

The model's accuracy in model/photo_metadata.json is measured on ANSUR II with *simulated* photo error. This script
measures the real error: for each volunteer it runs the same photo pipeline the service uses and compares the
result with tape measurements, alongside the no-photo (BM-07) estimate.

1. For each volunteer (18+, with their consent), take a front photo and, if possible, a side photo with the widget's
   guidance (fitted clothes, arms slightly away, head to feet), and tape-measure chest (fullest part), waist (at the
   navel), hip (fullest part of the seat) and shoulder (bone to bone across the back).
2. Put the photos in a folder and write volunteers.csv next to them:
       name,height_cm,weight_kg,age_bracket,gender,front,side,chest,waist,hip,shoulder
       V1,170,68,25-34,FEMALE,v1_front.jpg,v1_side.jpg,92,76,99,37
   (side may be left empty; gender is FEMALE or MALE)
3. Run from services/measurement:
       python training/check_photos.py path/to/folder

Volunteer photos are personal data: keep them out of git and delete them when the check is done.
"""
import csv
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app import estimator, pipeline  # noqa: E402

TARGETS = ["chest", "waist", "hip", "shoulder"]


def main(folder: Path) -> None:
    rows = list(csv.DictReader((folder / "volunteers.csv").open(encoding="utf-8")))
    errors: dict = {"photo": {t: [] for t in TARGETS}, "profile": {t: [] for t in TARGETS}}
    print(f"{'name':8} {'method':16} " + " ".join(f"{t:>16}" for t in TARGETS) + "   time")
    for r in rows:
        h, w, a, g = float(r["height_cm"]), float(r["weight_kg"]), r["age_bracket"], r["gender"]
        tape = {t: float(r[t]) for t in TARGETS}
        profile = estimator.estimate(h, w, a, g)
        start = time.perf_counter()
        side = (folder / r["side"]).read_bytes() if r.get("side") else None
        res = pipeline.run((folder / r["front"]).read_bytes(), side, h, w, a, g)
        est, method = res.measurements, res.method.replace("photo_", "").replace("_", "+")
        if res.note:
            print(f"  {r['name']}: {res.note}")
        ms = (time.perf_counter() - start) * 1000
        for t in TARGETS:
            errors["photo"][t].append(est[t] - tape[t])
            errors["profile"][t].append(profile[t] - tape[t])
        cells = " ".join(f"{est[t]:6.1f} ({est[t] - tape[t]:+5.1f})" for t in TARGETS)
        print(f"{r['name']:8} {method:16} {cells}   {ms:4.0f} ms")

    print(f"\nAverage error over {len(rows)} volunteers (cm); target is within ±3 cm")
    for kind in ("photo", "profile"):
        cells = " ".join(f"{sum(abs(e) for e in errors[kind][t]) / len(rows):>16.2f}" for t in TARGETS)
        print(f"{kind:25} {cells}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
