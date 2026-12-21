"""BM-01: body widths (front photo) and depths (side photo) in cm, read from the shopper's outline.

Steps for one photo, all in memory (the photo is never written to disk or logged):
1. MediaPipe Pose finds the body landmarks and an outline mask (which pixels are the person).
2. The person's height in pixels (top of the head to the soles) and their real height give cm per pixel.
3. Chest, waist and hip lines are placed between the shoulder and hip landmarks; the outline's width along each
   line, times cm per pixel, is the width (front photo) or depth (side photo) in cm.
"""
import threading
from dataclasses import dataclass
from functools import lru_cache
from typing import Dict, Optional

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import PoseLandmarker, PoseLandmarkerOptions, RunningMode

from . import pose_model

NOSE, L_SH, R_SH, L_HIP, R_HIP = 0, 11, 12, 23, 24
L_ELBOW, R_ELBOW, L_WRIST, R_WRIST, L_INDEX, R_INDEX = 13, 14, 15, 16, 19, 20
ARM_HALF_CM = 4.0  # about half an adult's upper arm / elbow width
FEET = [27, 28, 29, 30, 31, 32]  # ankles, heels, toes
MAX_SIDE = 1280  # the widget already sends at most 1280 px; larger uploads are shrunk to this
# Where each line sits, as a share of the torso (shoulder landmarks = 0, hip landmarks = 1)
CHEST_AT = 0.28
SHOULDER_AT = 0.10  # deltoids: outer shoulder width
WAIST_BAND = (0.62, 0.78)  # around the navel, where ANSUR II measures the waist
HIP_BAND = (0.90, 1.15)  # widest part of the hips and seat
FRONT_MIN_RATIO, SIDE_MAX_RATIO = 0.45, 0.3  # as in the widget (apps/widget/src/camera/checks.ts)
# Plausible adult ranges (cm); anything outside means the outline was misread
RANGE = {"chest_w": (20, 60), "waist_w": (18, 65), "hip_w": (25, 70), "shoulder_w": (30, 70),
         "chest_d": (14, 50), "waist_d": (12, 55), "hip_d": (15, 55)}


class PhotoProblem(Exception):
    """The photo can't be measured; the message is safe to show to the shopper. `code` names the problem so the
    gateway can show it in the shopper's language (WG-05)."""

    def __init__(self, message: str, code: str = "unreadable"):
        super().__init__(message)
        self.code = code


@dataclass
class Reading:
    values: Dict[str, float]  # cm
    px_height: int  # the person's height in pixels, for the report


_lock = threading.Lock()  # one MediaPipe graph, used by one request at a time


@lru_cache(maxsize=1)
def landmarker() -> PoseLandmarker:
    options = PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path=str(pose_model.ensure())),
                                    running_mode=RunningMode.IMAGE, num_poses=2, output_segmentation_masks=True,
                                    min_pose_detection_confidence=0.5)
    return PoseLandmarker.create_from_options(options)


def decode(data: bytes) -> np.ndarray:
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise PhotoProblem("We couldn’t open that photo.", "unreadable")
    h, w = img.shape[:2]
    scale = MAX_SIDE / max(h, w)
    if scale < 1:
        img = cv2.resize(img, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


def _run(row: np.ndarray, x: int, lo: Optional[int] = None, hi: Optional[int] = None) -> int:
    """Length in pixels of the outline segment on this row that contains column x (clipped to lo..hi)."""
    if not row.any():
        return 0
    if not row[x]:
        on = np.flatnonzero(row)
        x = int(on[np.argmin(np.abs(on - x))])
    left = x
    while left > 0 and row[left - 1]:
        left -= 1
    right = x
    while right < len(row) - 1 and row[right + 1]:
        right += 1
    if lo is not None:
        left = max(left, lo)
    if hi is not None:
        right = min(right, hi)
    return max(0, right - left + 1)


def measure(data: bytes, height_cm: float, view: str) -> Reading:
    """view is 'front' (widths) or 'side' (depths)."""
    rgb = decode(data)
    h, w = rgb.shape[:2]
    with _lock:
        res = landmarker().detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)))
    if not res.pose_landmarks:
        raise PhotoProblem("We couldn’t find a person in the photo.", "no_person")
    if len(res.pose_landmarks) > 1:
        raise PhotoProblem("There is more than one person in the photo.", "many_people")
    lm = res.pose_landmarks[0]
    px = lambda i: (lm[i].x * w, lm[i].y * h)  # noqa: E731
    mask = res.segmentation_masks[0].numpy_view().reshape(h, w) > 0.5

    # Keep only the outline piece that contains the torso (drops other objects the mask picked up).
    cx = int(np.clip(np.mean([px(i)[0] for i in (L_SH, R_SH, L_HIP, R_HIP)]), 0, w - 1))
    sh_y = (px(L_SH)[1] + px(R_SH)[1]) / 2
    hip_y = (px(L_HIP)[1] + px(R_HIP)[1]) / 2
    torso = hip_y - sh_y
    if torso < 0.12 * h:
        raise PhotoProblem("You’re too small in the photo to measure.", "too_small")
    # Same front/side test as the widget's live checks: shoulder width compared with torso height.
    ratio = abs(px(L_SH)[0] - px(R_SH)[0]) / torso
    if view == "front" and ratio < FRONT_MIN_RATIO:
        raise PhotoProblem("In the front photo you need to face the camera.", "not_front")
    if view == "side" and ratio > SIDE_MAX_RATIO:
        raise PhotoProblem("In the side photo you need to stand sideways to the camera.", "not_side")
    count, labels = cv2.connectedComponents(mask.astype(np.uint8))
    seed = labels[int(np.clip((sh_y + hip_y) / 2, 0, h - 1)), cx]
    if seed == 0:
        raise PhotoProblem("We couldn’t see your outline clearly. Try a plainer background.", "outline")
    body = labels == seed

    rows = np.flatnonzero(body.any(axis=1))
    top, bottom = int(rows[0]), int(rows[-1])
    feet_y = max(px(i)[1] for i in FEET)
    if top <= 1 or bottom >= h - 2 or feet_y > h:
        raise PhotoProblem("We need your whole body in the photo, head to feet.", "not_full_body")
    if abs(bottom - feet_y) > 0.06 * (bottom - top):
        raise PhotoProblem("We couldn’t see where your feet end. Stand on a plain floor, away from objects.", "feet")
    cm_per_px = height_cm / (bottom - top + 1)

    def at(frac: float) -> int:
        return int(np.clip(sh_y + frac * torso, 0, h - 1))

    # Arms often hang against the sides and merge with the torso in the outline. Each arm's centre line runs
    # through its shoulder, elbow, wrist and index-finger landmarks; the torso is cut about half an arm’s width
    # inside it.
    arm_half = ARM_HALF_CM / cm_per_px

    def arm_x(y: float, side: tuple) -> Optional[tuple]:
        """(x of the arm's centre line on row y, True if that part is below the elbow), or None."""
        pts = [px(i) for i in side]
        (x0, y0), (x1, y1) = pts[-2], pts[-1]  # the fingers reach past the index landmark: extend by a hand
        pts.append((x1 + 1.5 * (x1 - x0), y1 + 1.5 * (y1 - y0)))
        for n, ((x0, y0), (x1, y1)) in enumerate(zip(pts, pts[1:], strict=False)):
            if min(y0, y1) <= y <= max(y0, y1) and y1 != y0:
                return x0 + (x1 - x0) * (y - y0) / (y1 - y0), n > 0
        return None

    def run(r: int, lo: Optional[int] = None, hi: Optional[int] = None) -> int:
        """Torso width on row r. An arm along the outline's edge is cut off; an arm well inside the outline is
        in front of the body (e.g. hands in pockets), so the outline's edge is kept there."""
        if view == "front":
            row = body[r]
            left = right = None
            if row.any():
                full = _run(row, cx)
                on = np.flatnonzero(row)
                x = cx if row[cx] else int(on[np.argmin(np.abs(on - cx))])
                left = x
                while left > 0 and row[left - 1]:
                    left -= 1
                right = left + full - 1
            for side in ((L_SH, L_ELBOW, L_WRIST, L_INDEX), (R_SH, R_ELBOW, R_WRIST, R_INDEX)):
                hit = arm_x(r, side)
                if hit is None or left is None or right is None:
                    continue
                ax, forearm = hit
                inside = 1.5 * arm_half if forearm else float("inf")  # only forearms and hands go in front
                if ax < cx and ax - left < inside:
                    lo = max(lo if lo is not None else 0, int(ax + arm_half))
                elif ax >= cx and right - ax < inside:
                    hi = min(hi if hi is not None else w - 1, int(ax - arm_half))
        return _run(body[r], cx, lo, hi)

    def line(frac: float, lo: Optional[int] = None, hi: Optional[int] = None, arms: bool = True) -> float:
        y = at(frac)
        rows = range(max(0, y - 2), min(h, y + 3))
        return float(np.median([run(r, lo, hi) if arms else _run(body[r], cx, lo, hi) for r in rows]))

    def band(a: float, b: float, pct: float) -> float:
        return float(np.percentile([run(r) for r in range(at(a), at(b) + 1)], pct))

    if view == "front":
        # The chest is narrower than the shoulder joints, so anything wider there is arm.
        xs = sorted([px(L_SH)[0], px(R_SH)[0]])
        pad = 0.05 * (xs[1] - xs[0])
        values = {"shoulder_w": line(SHOULDER_AT, arms=False),
                  "chest_w": line(CHEST_AT, int(xs[0] - pad), int(xs[1] + pad)),
                  "waist_w": band(*WAIST_BAND, 50), "hip_w": band(*HIP_BAND, 80)}
    else:
        values = {"chest_d": line(CHEST_AT), "waist_d": band(*WAIST_BAND, 50), "hip_d": band(*HIP_BAND, 80)}
    values = {k: round(v * cm_per_px, 1) for k, v in values.items()}
    for k, v in values.items():
        lo, hi = RANGE[k]
        if not lo <= v <= hi:
            raise PhotoProblem("We couldn’t measure your outline. Wear fitted clothes and hold your arms slightly "
                               "away from your body.", "measure")
    return Reading(values=values, px_height=bottom - top + 1)
