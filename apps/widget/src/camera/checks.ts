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

export type Source = "live" | "photo"; // live camera frames are guided; uploaded photos only need to be usable
export type Box = { x0: number; y0: number; x1: number; y1: number }; // 0–1 fractions of the image
/** Mean brightness (0–255) of the whole image, or of one part of it. */
export type Luma = (box?: Box) => number;

export const LIMITS = {
  minVisibility: 0.5,
  footVisibility: 0.3, // feet are often in shoes or under trousers, so MediaPipe is less sure of them
  dark: 45, // mean brightness 0–255 of the person, not the background
  bright: 235,
  backlight: 70, // background this much brighter than the person: light behind them
  minBodyHeight: 0.55, // live: head-to-feet as a share of the frame height
  maxBodyHeight: 0.93,
  photoMinBodyHeight: 0.3, // photo: any crop is fine as long as the person isn't tiny
  centre: [0.3, 0.7] as const, // live: hips must be in the middle part of the frame
  frontMinRatio: 0.45, // shoulder width ÷ torso height (in pixels): facing the camera
  sideMaxRatio: 0.3, // shoulders almost overlap: turned sideways
  maxMovement: 0.012, // live: average landmark movement between analysed frames
};

/** Mean brightness (0–255) of an RGBA pixel buffer, e.g. the frame scaled down to 24 × 24. */
export function brightness(rgba: Uint8ClampedArray): number {
  let sum = 0;
  for (let i = 0; i < rgba.length; i += 4) sum += 0.2126 * rgba[i] + 0.7152 * rgba[i + 1] + 0.0722 * rgba[i + 2];
  return rgba.length ? sum / (rgba.length / 4) : 0;
}

const seen = (p: Lm | undefined, min = LIMITS.minVisibility) =>
  !!p && (p.visibility ?? 1) >= min && p.x >= 0 && p.x <= 1 && p.y >= 0 && p.y <= 1;
const mid = (a: Lm, b: Lm) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 });
const clamp = (v: number) => Math.min(1, Math.max(0, v));

/** The person's outline from the torso landmarks, padded a little: where light is measured. */
function bodyBox(p: Lm[]): Box {
  const pts = [NOSE, L_SHOULDER, R_SHOULDER, L_HIP, R_HIP].map((i) => p[i]);
  const xs = pts.map((q) => q.x), ys = pts.map((q) => q.y);
  const pad = 0.03;
  return { x0: clamp(Math.min(...xs) - pad), y0: clamp(Math.min(...ys) - pad), x1: clamp(Math.max(...xs) + pad), y1: clamp(Math.max(...ys) + pad) };
}

const WORDS = {
  live: {
    none: "Step into the frame so we can see you",
    many: "Only one person in the frame, please",
    dark: "Too dark — turn on a light or face a window",
    bright: "Too bright — move away from direct light",
    backlit: "There’s bright light behind you — face the window or lamp instead",
    head: "Step back so your whole head is in view",
    feet: "Step back so your feet are in view",
    small: "Come a little closer",
    front: "Face the camera with your arms slightly away from your body",
    side: "Turn sideways to the camera",
  },
  photo: {
    none: "We couldn’t find a person in it.",
    many: "Only one person should be in the photo.",
    dark: "You look too dark in it. Choose a photo taken in better light.",
    bright: "You look washed out by bright light in it. Choose a photo with softer light.",
    backlit: "There’s strong light behind you, so you look too dark. Choose a photo where the light is on you.",
    head: "Your head is cut off. Choose a photo that shows you from head to feet.",
    feet: "Your feet aren’t in it. Choose a photo that shows you from head to feet.",
    small: "You’re very small in it. Choose a closer photo, or crop it around you.",
    front: "Choose a photo where you face the camera, arms slightly away from your body.",
    side: "Choose a photo where you stand sideways to the camera.",
  },
};

export function assess(poses: Lm[][], width: number, height: number, luma: Luma, view: View,
  previous: Lm[] | null = null, source: Source = "live"): Assessment {
  const w = WORDS[source];
  const result = (onePerson: boolean, fullBody: boolean, goodLight: boolean, message: string, pose: Lm[] | null = null): Assessment =>
    ({ ok: false, onePerson, fullBody, goodLight, message, pose });

  if (poses.length === 0) {
    const frame = luma(); // nobody found: often because the whole picture is too dark or too bright
    if (frame < LIMITS.dark) return result(false, false, false, w.dark);
    if (frame > LIMITS.bright) return result(false, false, false, w.bright);
    return result(false, false, true, w.none);
  }
  if (poses.length > 1) return result(false, false, true, w.many);
  const p = poses[0];

  // Light is judged on the person, so a white wall or bright sky behind them is fine.
  const body = luma(bodyBox(p));
  if (body < LIMITS.dark) return result(true, false, false, luma() - body > LIMITS.backlight ? w.backlit : w.dark, p);
  if (body > LIMITS.bright) return result(true, false, false, w.bright, p);

  // Full body: head and feet visible. Live frames need a margin; a photo cropped tightly around the person is fine.
  const photo = source === "photo";
  const shoulders = mid(p[L_SHOULDER], p[R_SHOULDER]);
  const hips = mid(p[L_HIP], p[R_HIP]);
  const headTop = p[NOSE].y - 0.6 * Math.max(0, shoulders.y - p[NOSE].y);
  // MediaPipe also guesses where hidden feet are, below the picture's edge, so the lowest guessed foot point
  // (heels and toes, however unsure) must be inside the picture, and at least one foot point must actually be seen.
  const feetSeen = [L_ANKLE, R_ANKLE, ...FEET].some((i) => seen(p[i], LIMITS.footVisibility));
  const feetY = Math.max(...[L_ANKLE, R_ANKLE, ...FEET].map((i) => p[i].y));
  if (!seen(p[NOSE]) || headTop < (photo ? -0.05 : 0.01)) return result(true, false, true, w.head, p);
  if (!feetSeen || feetY > (photo ? 1.01 : 0.99)) return result(true, false, true, w.feet, p);

  const bodyHeight = feetY - headTop;
  if (photo) {
    if (bodyHeight < LIMITS.photoMinBodyHeight) return result(true, true, true, w.small, p);
  } else {
    if (bodyHeight > LIMITS.maxBodyHeight) return result(true, false, true, "Step back a little", p);
    if (bodyHeight < LIMITS.minBodyHeight) return result(true, false, true, w.small, p);
    if (hips.x < LIMITS.centre[0] || hips.x > LIMITS.centre[1]) return result(true, true, true, "Move to the centre of the frame", p);
  }

  // Front or side: compare shoulder width with torso height, both in pixels.
  const ratio = (Math.abs(p[L_SHOULDER].x - p[R_SHOULDER].x) * width) / Math.max(1, Math.abs(hips.y - shoulders.y) * height);
  if (view === "front" && ratio < LIMITS.frontMinRatio) return result(true, true, true, w.front, p);
  if (view === "side" && ratio > LIMITS.sideMaxRatio) return result(true, true, true, w.side, p);

  if (previous && !photo) {
    const moved = STILL_POINTS.reduce((s, i) => s + Math.hypot(p[i].x - previous[i].x, p[i].y - previous[i].y), 0)
      / STILL_POINTS.length;
    if (moved > LIMITS.maxMovement) return result(true, true, true, "Hold still", p);
  }
  return { ok: true, onePerson: true, fullBody: true, goodLight: true, message: photo ? "" : "Perfect — hold still", pose: p };
}
