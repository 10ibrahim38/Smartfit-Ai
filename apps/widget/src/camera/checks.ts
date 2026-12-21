/**
 * WG-04 photo quality checks, run on the shopper's device for every analysed camera frame or uploaded photo.
 * Input: MediaPipe Pose landmarks (x, y are 0–1 fractions of the image width and height).
 * Output: the three PID4 chips (one person, full body, good light) and one plain guidance message.
 */
export type View = "front" | "side";
export type Lm = { x: number; y: number; z?: number; visibility?: number };
export type Assessment = {
  ok: boolean; // every check passed: start or continue the 3-second countdown
  onePerson: boolean;
  fullBody: boolean;
  goodLight: boolean;
  message: string;
  pose: Lm[] | null; // kept to check the shopper is holding still between frames
};

// MediaPipe Pose landmark numbers
const NOSE = 0, L_SHOULDER = 11, R_SHOULDER = 12, L_HIP = 23, R_HIP = 24, L_ANKLE = 27, R_ANKLE = 28;
const FEET = [29, 30, 31, 32]; // heels and toes
const STILL_POINTS = [NOSE, L_SHOULDER, R_SHOULDER, L_HIP, R_HIP, L_ANKLE, R_ANKLE];

export const LIMITS = {
  minVisibility: 0.5,
  dark: 50, // mean brightness 0–255
  bright: 220,
  minBodyHeight: 0.55, // head-to-feet as a share of the frame height
  maxBodyHeight: 0.93,
  centre: [0.3, 0.7] as const, // hips must be in the middle part of the frame
  frontMinRatio: 0.45, // shoulder width ÷ torso height (in pixels): facing the camera
  sideMaxRatio: 0.3, // shoulders almost overlap: turned sideways
  maxMovement: 0.012, // average landmark movement between analysed frames
};

/** Mean brightness (0–255) of an RGBA pixel buffer, e.g. the frame scaled down to 24 × 24. */
export function brightness(rgba: Uint8ClampedArray): number {
  let sum = 0;
  for (let i = 0; i < rgba.length; i += 4) sum += 0.2126 * rgba[i] + 0.7152 * rgba[i + 1] + 0.0722 * rgba[i + 2];
  return rgba.length ? sum / (rgba.length / 4) : 0;
}

const seen = (p: Lm | undefined) =>
  !!p && (p.visibility ?? 1) >= LIMITS.minVisibility && p.x >= 0 && p.x <= 1 && p.y >= 0 && p.y <= 1;
const mid = (a: Lm, b: Lm) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 });

export function assess(poses: Lm[][], width: number, height: number, luma: number, view: View,
  previous: Lm[] | null = null): Assessment {
  const goodLight = luma >= LIMITS.dark && luma <= LIMITS.bright;
  const lightMsg = luma < LIMITS.dark ? "Too dark — turn on a light or face a window"
    : "Too bright — don’t stand in front of a window or lamp";
  const result = (onePerson: boolean, fullBody: boolean, message: string, pose: Lm[] | null = null): Assessment =>
    ({ ok: false, onePerson, fullBody, goodLight, message, pose });

  if (poses.length === 0) return result(false, false, goodLight ? "Step into the frame so we can see you" : lightMsg);
  if (poses.length > 1) return result(false, false, "Only one person in the frame, please");
  const p = poses[0];
  if (!goodLight) return result(true, false, lightMsg, p);

  // Full body: head and at least one ankle visible, with the top of the head and the feet inside the frame.
  const shoulders = mid(p[L_SHOULDER], p[R_SHOULDER]);
  const hips = mid(p[L_HIP], p[R_HIP]);
  const headTop = p[NOSE].y - 0.6 * Math.max(0, shoulders.y - p[NOSE].y);
  const feet = [L_ANKLE, R_ANKLE, ...FEET].map((i) => p[i]).filter(seen);
  const feetY = feet.length ? Math.max(...feet.map((f) => f.y)) : 1;
  if (!seen(p[NOSE]) || headTop < 0.01) return result(true, false, "Step back so your whole head is in view", p);
  if ((!seen(p[L_ANKLE]) && !seen(p[R_ANKLE])) || feetY > 0.99) {
    return result(true, false, "Step back so your feet are in view", p);
  }

  const bodyHeight = feetY - headTop;
  if (bodyHeight > LIMITS.maxBodyHeight) return result(true, false, "Step back a little", p);
  if (bodyHeight < LIMITS.minBodyHeight) return result(true, false, "Come a little closer", p);
  if (hips.x < LIMITS.centre[0] || hips.x > LIMITS.centre[1]) return result(true, true, "Move to the centre of the frame", p);

  // Front or side: compare shoulder width with torso height, both in pixels.
  const ratio = (Math.abs(p[L_SHOULDER].x - p[R_SHOULDER].x) * width) / Math.max(1, Math.abs(hips.y - shoulders.y) * height);
  if (view === "front" && ratio < LIMITS.frontMinRatio) return result(true, true, "Face the camera with your arms slightly away from your body", p);
  if (view === "side" && ratio > LIMITS.sideMaxRatio) return result(true, true, "Turn sideways to the camera", p);

  if (previous) {
    const moved = STILL_POINTS.reduce((s, i) => s + Math.hypot(p[i].x - previous[i].x, p[i].y - previous[i].y), 0)
      / STILL_POINTS.length;
    if (moved > LIMITS.maxMovement) return result(true, true, "Hold still", p);
  }
  return { ok: true, onePerson: true, fullBody: true, goodLight: true, message: "Perfect — hold still", pose: p };
}
