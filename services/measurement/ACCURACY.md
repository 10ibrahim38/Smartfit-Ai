# Measurement accuracy (BM-07 and BM-01)

All figures are average absolute error (MAE) in cm on **1,214 ANSUR II people kept out of training**, the same
people for both models. "Within 3 cm" is the share of those people whose estimate was within ±3 cm (the
document's target for BM-01).

| Measurement | No photo (BM-07) | Front photo (BM-01) | Front + side photo (BM-01) |
|---|---|---|---|
| Chest | 2.73 cm · 62.5 % within 3 cm | 2.53 cm · 65.6 % | 2.16 cm · 73.9 % |
| Waist (at the navel) | 3.33 cm · 54.7 % | 2.68 cm · 63.3 % | 2.30 cm · 69.2 % |
| Hip | 2.05 cm · 75.0 % | 1.74 cm · 82.8 % | 1.67 cm · 84.4 % |
| Shoulder (bone to bone) | 1.14 cm · 96.0 % | 1.04 cm · 97.3 % | 1.03 cm · 97.4 % |

Exact figures, also split by gender, are in `model/metadata.json` (BM-07) and `model/photo_metadata.json` (BM-01).

## What these numbers do and don't show

* **BM-01 figures assume** the widths and depths read from a photo are off by about **1.5 cm** on average
  (simulated by adding random error to ANSUR II's calliper measurements). This is an assumption, not a measurement.
* **Real photo accuracy has not been measured yet.** Clothing, hair, pose, camera angle and lens distortion all add
  error. It must be checked with tape-measured volunteers: `python training/check_photos.py <folder>` (instructions
  are at the top of that file). Until then, the ±3 cm target is **not shown to be met** for real photos.
* **Population:** ANSUR II measures US Army personnel. Errors for our shoppers may be larger.
* **Waist:** ANSUR II measures the waist at the navel. Brand charts often use the natural (narrowest) waist.

## How BM-01 measures a photo (`app/photo.py`)

1. MediaPipe Pose (full model, on the server) finds 33 body landmarks and an outline mask of the person.
2. The person's height in pixels (top of head to soles) and their entered height give cm per pixel.
3. Chest, waist and hip lines are placed between the shoulder and hip landmarks. The outline's width along each line
   is the width (front photo) or depth (side photo). Arms hanging against the body are cut off along each arm's
   line (shoulder → elbow → wrist → fingers); forearms and hands in front of the body (e.g. in pockets) are kept.
4. A LightGBM model per measurement, trained on ANSUR II widths/depths with simulated photo error, turns widths
   (and depths) plus height, weight, age range and gender into chest, waist and hip circumference and shoulder width.
5. **Fallback:** if the photo can't be read (no person, more than one person, cut off, wrong view, implausible
   widths) or the result disagrees strongly with the profile estimate (more than twice BM-07's 90th-percentile
   error, usually loose clothing), the BM-07 profile estimate is returned with a plain note. A bad side photo is
   skipped and the front photo is still used.

## Speed

Measured on the development PC (Windows, CPU only), through the gateway, one front photo (~550 × 370 px):
**about 250 ms per request** (median of 8). The photo step alone takes 40–170 ms. The target is 3 seconds.
Speed on Cloud Run must be re-checked after deployment.

## Privacy

Photos are read into memory, measured and dropped at the end of the request. They are never written to disk,
logged or stored in the database; only the resulting measurements, the method and the model version are saved
(`size_recommendations` table).
