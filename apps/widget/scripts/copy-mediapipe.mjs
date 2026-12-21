// WG-04: puts MediaPipe's runtime and the pose model next to widget.js, so the API serves them itself
// (apps/api/static/vendor/mediapipe/<version>/). The model is downloaded once into .cache and checked by SHA-256.
import { createHash } from "node:crypto";
import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";

const VERSION = "1.5.0"; // must match @mediapipe/tasks-vision in package.json and MEDIAPIPE_VERSION in engine.ts
const MODEL_URL = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task";
const MODEL_SHA256 = "59929e1d1ee95287735ddd833b19cf4ac46d29bc7afddbbf6753c459690d574a";

const here = (p) => new URL(p, import.meta.url);
const out = here(`../../api/static/vendor/mediapipe/${VERSION}/`);
const cache = here("../.cache/");
mkdirSync(out, { recursive: true });
mkdirSync(cache, { recursive: true });

for (const f of ["vision_wasm_internal.js", "vision_wasm_internal.wasm"]) {
  copyFileSync(here(`../node_modules/@mediapipe/tasks-vision/wasm/${f}`), new URL(f, out));
}

const model = new URL("pose_landmarker_lite.task", cache);
const sha = (buf) => createHash("sha256").update(buf).digest("hex");
if (!existsSync(model) || sha(readFileSync(model)) !== MODEL_SHA256) {
  console.log("Downloading the MediaPipe pose model…");
  const res = await fetch(MODEL_URL);
  if (!res.ok) throw new Error(`Model download failed: ${res.status}`);
  const buf = Buffer.from(await res.arrayBuffer());
  if (sha(buf) !== MODEL_SHA256) throw new Error("Model checksum mismatch: refusing to use the downloaded file.");
  writeFileSync(model, buf);
}
copyFileSync(model, new URL("pose_landmarker_lite.task", out));
console.log(`MediaPipe ${VERSION} runtime and pose model copied to apps/api/static/vendor/mediapipe/${VERSION}`);
