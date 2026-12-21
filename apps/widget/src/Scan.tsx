/**
 * PID4 — guided camera scan and photo upload (WG-04).
 * - The camera starts only when the shopper presses "Start camera"; that is when the browser asks for permission.
 * - Pose, framing and light are checked on the device (widget-camera.js + MediaPipe, loaded only here).
 * - When every check passes, a 3-second countdown runs and the photo is taken automatically.
 * - Live video never leaves the device; the camera is switched off as soon as the photo is taken or the screen closes.
 */
import { useEffect, useRef, useState } from "preact/hooks";
import type { Assessment, Engine, View } from "./camera/engine";

export type Photos = { front: Blob; side?: Blob };
type Phase = "intro" | "live" | "review" | "next" | "problem";
type Props = { base: string; mode: "camera" | "upload"; step: string; onDone: (p: Photos) => void; onSkip: () => void };

const MAX_SIDE = 1280; // captured photos are scaled down to this longest side
const MAX_UPLOAD_MB = 15;
const COUNTDOWN_MS = 3000;

let enginePromise: Promise<Engine> | null = null;
function loadEngine(base: string): Promise<Engine> {
  enginePromise ??= import(/* @vite-ignore */ `${base}/widget-camera.js`)
    .then((m: { createEngine: (b: string) => Promise<Engine> }) => m.createEngine(base))
    .catch((err) => { enginePromise = null; throw err; });
  return enginePromise;
}

const cameraSupported = () => typeof navigator !== "undefined" && !!navigator.mediaDevices?.getUserMedia;

function cameraProblem(err: unknown): string {
  const name = (err as { name?: string })?.name ?? "";
  if (!window.isSecureContext) return "The camera only works on secure (https) pages. You can upload a photo instead.";
  if (name === "NotAllowedError" || name === "SecurityError") {
    return "Camera access was blocked. To use it, allow the camera for this site in your browser’s settings (the camera or lock icon next to the address), then try again — or upload a photo instead.";
  }
  if (name === "NotFoundError" || name === "OverconstrainedError") return "We couldn’t find a camera on this device. You can upload a photo instead.";
  if (name === "NotReadableError" || name === "AbortError") {
    return "Your camera couldn’t start. It may be in use by another app or browser tab (for example Zoom, Teams or the Camera app) — close it and try again, or upload a photo instead.";
  }
  return "We couldn’t start the camera. You can try again or upload a photo instead.";
}

// Infrared sensors used for face sign-in (e.g. "HP IR Camera") are listed as cameras but can't stream normal video.
const IR = /\bIR\b|infrared/i;
const BASE: MediaTrackConstraints = { width: { ideal: 1280 }, height: { ideal: 720 } };
const NO_RETRY = ["NotAllowedError", "SecurityError"]; // the shopper said no: don't try other cameras

/** Cameras on this device, ordinary ones first and infrared sensors last (labels are known once permission is given). */
async function listCameras(): Promise<MediaDeviceInfo[]> {
  const all = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === "videoinput" && d.deviceId);
  return [...all.filter((d) => !IR.test(d.label)), ...all.filter((d) => IR.test(d.label))];
}

/**
 * Opens a camera. Asking for the front camera can pick a laptop's infrared sensor or a busy camera, which fails with
 * NotReadableError; then every other camera is tried in turn before giving up.
 */
async function openCamera(deviceId?: string): Promise<MediaStream> {
  const get = (video: MediaTrackConstraints | true) => navigator.mediaDevices.getUserMedia({ video, audio: false });
  let first: unknown;
  try {
    return await get(deviceId ? { ...BASE, deviceId: { exact: deviceId } } : { ...BASE, facingMode: "user" });
  } catch (err) {
    if (NO_RETRY.includes((err as { name?: string })?.name ?? "")) throw err;
    first = err;
  }
  for (const cam of await listCameras().catch(() => [])) {
    if (cam.deviceId === deviceId) continue;
    try { return await get({ ...BASE, deviceId: { exact: cam.deviceId } }); } catch { /* try the next camera */ }
  }
  try { return await get(true); } catch { throw first; }
}

/** Draws a video frame or image onto a canvas no larger than MAX_SIDE (never mirrored). */
function toCanvas(src: HTMLVideoElement | HTMLImageElement, w: number, h: number): HTMLCanvasElement {
  const scale = Math.min(1, MAX_SIDE / Math.max(w, h));
  const c = document.createElement("canvas");
  c.width = Math.round(w * scale); c.height = Math.round(h * scale);
  c.getContext("2d")!.drawImage(src, 0, 0, c.width, c.height);
  return c;
}
const toJpeg = (c: HTMLCanvasElement) =>
  new Promise<Blob>((ok, fail) => c.toBlob((b) => (b ? ok(b) : fail(new Error("capture failed"))), "image/jpeg", 0.9));

/** Upload wording for a failed check. Position in the frame and distance don't matter for a still photo. */
function uploadIssue(a: Assessment, view: View): string | null {
  if (a.ok) return null;
  if (!a.onePerson) return a.message.startsWith("Only one") ? "Only one person should be in the photo." : "We couldn’t find a person in it.";
  if (!a.goodLight) return "It’s too dark or too bright. Choose a photo taken in even light.";
  if (/head|feet|Step back/.test(a.message)) return "We need your whole body in the photo, from head to feet, with a little space around you.";
  if (/Face the camera/.test(a.message)) return "Choose a photo where you face the camera, arms slightly away from your body.";
  if (/sideways/.test(a.message)) return view === "side" ? "Choose a photo where you stand sideways to the camera." : null;
  return null; // "Come a little closer", "Move to the centre": fine for an uploaded photo
}

export function Scan({ base, mode, step, onDone, onSkip }: Props) {
  const [phase, setPhase] = useState<Phase>("intro");
  const [source, setSource] = useState<"camera" | "upload">(mode);
  const [view, setView] = useState<View>("front");
  const [engineState, setEngineState] = useState<"loading" | "ready" | "failed">("loading");
  const [problem, setProblem] = useState<string | null>(null);
  const [check, setCheck] = useState<Assessment | null>(null);
  const [count, setCount] = useState<number | null>(null);
  const [mirror, setMirror] = useState(true); // front cameras are shown mirrored, like a mirror
  const [cameraId, setCameraId] = useState<string | undefined>(undefined);
  const [cameraCount, setCameraCount] = useState(0); // usable (non-infrared) cameras, for the switch button
  const [shot, setShot] = useState<{ blob: Blob; url: string; view: View } | null>(null);
  const [photos, setPhotos] = useState<Partial<Photos>>({});
  const [busy, setBusy] = useState(false);
  const [streamNo, setStreamNo] = useState(0); // a new camera stream (e.g. after switching cameras) restarts the loop

  const engine = useRef<Engine | null>(null);
  const video = useRef<HTMLVideoElement>(null);
  const stream = useRef<MediaStream | null>(null);
  const file = useRef<HTMLInputElement>(null);
  const viewRef = useRef<View>(view);
  viewRef.current = view;

  // Start downloading the pose engine as soon as this step opens, while the shopper reads the tips.
  useEffect(() => {
    loadEngine(base).then((e) => { engine.current = e; setEngineState("ready"); }).catch(() => setEngineState("failed"));
    return () => stopCamera();
  }, []);
  useEffect(() => () => { if (shot) URL.revokeObjectURL(shot.url); }, [shot]);

  function stopCamera() {
    stream.current?.getTracks().forEach((t) => t.stop());
    stream.current = null;
  }

  async function startCamera(deviceId = cameraId) {
    setProblem(null);
    if (!window.isSecureContext || !cameraSupported()) { setProblem(cameraProblem(null)); setPhase("problem"); return; }
    stopCamera();
    try {
      stream.current = await openCamera(deviceId);
      const settings = stream.current.getVideoTracks()[0]?.getSettings() ?? {};
      setCameraId(settings.deviceId);
      setMirror(settings.facingMode !== "environment");
      listCameras().then((c) => setCameraCount(c.filter((d) => !IR.test(d.label)).length)).catch(() => {});
      setCheck(null); setCount(null);
      setStreamNo((n) => n + 1);
      setPhase("live");
    } catch (err) {
      setProblem(cameraProblem(err));
      setPhase("problem");
    }
  }

  /** Switch button: the next ordinary camera (front/back on phones, built-in/USB on laptops). */
  async function nextCamera() {
    const cams = (await listCameras()).filter((d) => !IR.test(d.label));
    if (cams.length < 2) return;
    const i = cams.findIndex((d) => d.deviceId === cameraId);
    startCamera(cams[(i + 1) % cams.length].deviceId);
  }

  // Live loop: about 10 checks a second; 3 s of passing checks takes the photo.
  useEffect(() => {
    if (phase !== "live") return;
    const v = video.current!;
    v.srcObject = stream.current;
    v.play().catch(() => {});
    let raf = 0, last = 0, okSince: number | null = null, bad = 0, done = false;
    const tick = (now: number) => {
      if (done) return;
      if (engine.current && v.readyState >= 2 && now - last > 95) {
        last = now;
        const a = engine.current.assessVideo(v, viewRef.current);
        setCheck(a);
        if (a.ok) { okSince ??= now; bad = 0; } else if (++bad >= 2) okSince = null; // ignore a single noisy frame
        setCount(okSince === null ? null : Math.max(1, Math.ceil((COUNTDOWN_MS - (now - okSince)) / 1000)));
        if (okSince !== null && now - okSince >= COUNTDOWN_MS) { done = true; capture(); return; }
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => { done = true; cancelAnimationFrame(raf); };
  }, [phase, view, streamNo]);

  async function capture() {
    const v = video.current;
    if (!v) return;
    const blob = await toJpeg(toCanvas(v, v.videoWidth, v.videoHeight));
    stopCamera(); // the camera is off as soon as the photo is taken
    setShot({ blob, url: URL.createObjectURL(blob), view: viewRef.current });
    setPhase("review");
  }

  async function onFile(e: Event) {
    const input = e.target as HTMLInputElement;
    const f = input.files?.[0];
    input.value = "";
    if (!f) return;
    setProblem(null);
    if (!f.type.startsWith("image/")) return setProblem("Please choose a photo (JPEG, PNG or HEIC).");
    if (f.size > MAX_UPLOAD_MB * 1024 * 1024) return setProblem(`That photo is larger than ${MAX_UPLOAD_MB} MB. Please choose a smaller one.`);
    setBusy(true);
    const url = URL.createObjectURL(f);
    try {
      const img = new Image();
      img.src = url;
      await img.decode();
      const canvas = toCanvas(img, img.naturalWidth, img.naturalHeight);
      if (engine.current) {
        const issue = uploadIssue(await engine.current.assessImage(canvas, view), view);
        if (issue) { setProblem(`We can’t use this photo. ${issue}`); return; }
      }
      const blob = await toJpeg(canvas);
      setShot({ blob, url: URL.createObjectURL(blob), view });
      setPhase("review");
    } catch {
      setProblem("We couldn’t open that photo. Please try a JPEG or PNG.");
    } finally {
      URL.revokeObjectURL(url);
      setBusy(false);
    }
  }

  function acceptPhoto() {
    if (!shot) return;
    const next = { ...photos, [shot.view]: shot.blob };
    setPhotos(next); setShot(null);
    if (shot.view === "side" || next.side) onDone(next as Photos);
    else { setView("side"); setPhase("next"); }
  }

  const pick = <input ref={file} type="file" accept="image/*" hidden onChange={onFile} />;
  const loadingNote = engineState === "loading" && <p class="small">Loading pose guidance…</p>;
  const failedNote = engineState === "failed" &&
    <div class="alert">Pose guidance couldn’t load on this device. You can still upload a photo, but we can’t check it first.</div>;

  if (phase === "live") {
    const c = check;
    return (
      <div class="live" role="dialog" aria-label="Camera scan">
        <div class="cam">
          <video ref={video} playsInline muted class={mirror ? "mirror" : ""} />
          <div class="ctop">
            <button class="cbtn" aria-label="Stop camera" onClick={() => { stopCamera(); setPhase("intro"); }}>✕</button>
            <span class="cpill"><i />{view === "front" ? "Front view" : "Side view"} · Live</span>
            {cameraCount > 1 ? <button class="cbtn" aria-label="Switch camera" onClick={nextCamera}>⟲</button> : <span class="cbtn-space" />}
          </div>
          <div class={`bubble ${c?.ok ? "good" : ""}`} aria-live="polite">
            {c?.ok && <span class="tick">✓</span>}
            {engineState === "failed" ? "Pose guidance unavailable — use Upload" : c?.message ?? "Getting ready…"}
          </div>
          <div class="frame" aria-hidden="true" />
          {count !== null && <div class="count" aria-live="assertive">{count}</div>}
          <div class="cbottom">
            <div class="checks">
              <span class={c?.onePerson ? "on" : ""}>{c?.onePerson ? "✓" : "•"} One person</span>
              <span class={c?.fullBody ? "on" : ""}>{c?.fullBody ? "✓" : "•"} Full body</span>
              <span class={c?.goodLight ? "on" : ""}>{c?.goodLight ? "✓" : "•"} Good light</span>
            </div>
            <div class="controls">
              <button class="up" onClick={() => { stopCamera(); setSource("upload"); setPhase("intro"); }}><span>⇪</span>Upload</button>
              <button class="shutter" aria-label="Take photo" disabled={!c?.ok} onClick={capture} />
              <div class="viewpick">
                <div class="vseg" role="group" aria-label="View">
                  <button class={view === "front" ? "on" : ""} onClick={() => setView("front")}>Front</button>
                  <button class={view === "side" ? "on" : ""} onClick={() => setView("side")}>Side</button>
                </div>
                <small>Side optional</small>
              </div>
            </div>
            <p class="lock">🔒 On-device pose guidance · video never leaves your device</p>
          </div>
        </div>
      </div>
    );
  }

  if (phase === "review" && shot) {
    return (
      <div>
        <div class="step">{step}</div>
        <h2>{shot.view === "front" ? "Your front photo" : "Your side photo"}</h2>
        <img class="shot" src={shot.url} alt={`Captured ${shot.view} photo`} />
        <p class="small">This photo stays on your device for now.</p>
        <button class="btn primary" onClick={acceptPhoto}>Use this photo</button>
        <button class="btn secondary" onClick={() => { setShot(null); if (source === "camera") startCamera(); else setPhase("intro"); }}>Retake</button>
      </div>
    );
  }

  if (phase === "next") {
    return (
      <div>
        <div class="step">{step}</div>
        <div class="ok" aria-hidden="true">✓</div>
        <h2>Front photo ready</h2>
        <p>A side photo can help us measure your depth more accurately. It’s optional.</p>
        <button class="btn primary" onClick={() => onDone(photos as Photos)}>Continue</button>
        <button class="btn secondary" onClick={() => (source === "camera" ? startCamera() : setPhase("intro"))}>Add a side photo</button>
      </div>
    );
  }

  const tips = (
    <ul class="tips">
      <li>Stand 2–3 m back so your whole body fits, head to feet.</li>
      <li>Wear fitted clothes and hold your arms slightly away from your body.</li>
      <li>Use good, even light — not in front of a bright window.</li>
      <li>Only you in the frame.</li>
    </ul>
  );

  return (
    <div>
      {pick}
      <div class="step">{step}</div>
      {phase === "problem" && problem ? (
        <>
          <h2>Camera unavailable</h2>
          <div class="alert" role="alert">{problem}</div>
          <button class="btn primary" onClick={() => file.current?.click()}>Upload a photo instead</button>
          {cameraSupported() && window.isSecureContext && <button class="btn secondary" onClick={() => startCamera()}>Try the camera again</button>}
        </>
      ) : source === "camera" ? (
        <>
          <h2>{view === "front" ? "Let’s scan you" : "Now a side photo"}</h2>
          <p>Prop your phone or laptop up, step back and we’ll guide you. The photo is taken automatically after a 3-second countdown.</p>
          {tips}
          {loadingNote}{failedNote}
          <button class="btn primary" onClick={() => startCamera()}>Start camera</button>
          <button class="btn secondary" onClick={() => setSource("upload")}>Upload a photo instead</button>
        </>
      ) : (
        <>
          <h2>{view === "front" ? "Upload a full-body photo" : "Upload a side photo"}</h2>
          <p>{view === "front" ? "A recent photo, facing the camera, head to feet." : "Standing sideways, head to feet."}</p>
          {tips}
          {problem && <div class="alert" role="alert">{problem}</div>}
          {loadingNote}{failedNote}
          <button class="btn primary" disabled={busy || engineState === "loading"} onClick={() => file.current?.click()}>
            {busy ? "Checking your photo…" : "Choose a photo"}
          </button>
          {cameraSupported() && <button class="btn secondary" onClick={() => setSource("camera")}>Use the camera instead</button>}
        </>
      )}
      {photos.front ? (
        <button class="linkbtn" onClick={() => { stopCamera(); onDone(photos as Photos); }}>Continue without a side photo</button>
      ) : (
        <button class="linkbtn" onClick={() => { stopCamera(); onSkip(); }}>Skip — size me without a photo</button>
      )}
      <div class="note">🔒<span>Live video stays on your device. Photos are not sent anywhere in this version.</span></div>
    </div>
  );
}
