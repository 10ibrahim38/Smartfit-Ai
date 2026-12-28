import { useEffect, useRef, useState } from "preact/hooks";
import type { Api, Recommendation } from "./api";
import { ApiError } from "./api";
import { Scan, type Photos } from "./Scan";
import { ftInToCm, heightError, HEIGHT_CM, lbToKg, toApi, weightError, WEIGHT_KG } from "./units";

type Step = "age" | "under18" | "consent" | "profile" | "scan" | "result";
type Mode = "camera" | "upload" | "none"; // how the shopper chose to be measured (PID2)
type Props = { api: Api; base: string; storeName: string; policyVersion: string; floating: boolean; chartId?: string };

const AGES = ["18-24", "25-34", "35-44", "45-54", "55+"];
const GENDERS: [string, string][] = [["FEMALE", "Female"], ["MALE", "Male"], ["PREFER_NOT_TO_SAY", "Prefer not to say"]];
const FITS: [string, string][] = [["SLIM", "Slim"], ["REGULAR", "Regular"], ["LOOSE", "Loose"]];

export function Widget({ api, base, storeName, policyVersion, floating, chartId }: Props) {
  const [open, setOpen] = useState(false);
  const [step, setStep] = useState<Step>("age");
  const [token, setToken] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [mode, setMode] = useState<Mode>("camera");
  const [photos, setPhotos] = useState<Photos | null>(null); // in memory only; sent once for measuring (BM-01), then dropped

  const start = () => { setStep("age"); setToken(null); setSessionId(null); setPhotos(null); setOpen(true); };
  const total = mode === "none" ? 3 : 4; // the scan is an extra step
  const lost = (msg: string) => { setToken(null); setNotice(msg); setStep("age"); };
  const close = () => { setOpen(false); setNotice(null); };

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && close();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open]);

  // TID13: under-18 shoppers see an exit message and the widget closes; nothing is sent or stored.
  useEffect(() => {
    if (step !== "under18") return;
    const t = setTimeout(close, 4000);
    return () => clearTimeout(t);
  }, [step]);

  return (
    <>
      <div class={floating ? "floating" : ""}>
        <button class="launch" onClick={start} aria-haspopup="dialog"><span class="dot" />Try It On</button>
      </div>
      {open && (
        <div class="overlay" onClick={(e) => e.target === e.currentTarget && close()}>
          <div class="sheet" role="dialog" aria-modal="true" aria-label="SmartFit">
            <div class="grab" />
            <div class="top">
              <div class="brand"><span class="dot" />SmartFit <small>for {storeName}</small></div>
              <button class="x" onClick={close} aria-label="Close">×</button>
            </div>
            {step === "age" && <AgeGate notice={notice} onAdult={() => { setNotice(null); setStep("consent"); }} onMinor={() => setStep("under18")} />}
            {step === "under18" && <Under18 onClose={close} />}
            {step === "consent" && (
              <Consent mode={mode} onMode={setMode} onAccept={async () => {
                const res = await api.consent(policyVersion);
                setToken(res.consent_token);
                setStep("profile");
              }} />
            )}
            {step === "profile" && token && (
              <Profile api={api} token={token} step={`Step 2 of ${total}`}
                onSaved={(id) => { setSessionId(id); setStep(mode === "none" ? "result" : "scan"); }}
                onConsentLost={lost} />
            )}
            {step === "scan" && mode !== "none" && (
              <Scan base={base} mode={mode} step={`Step 3 of ${total}`}
                onDone={(p) => { setPhotos(p); setStep("result"); }}
                onSkip={() => { setMode("none"); setStep("result"); }} />
            )}
            {step === "result" && token && sessionId && (
              <Result api={api} token={token} sessionId={sessionId} chartId={chartId} step={`Step ${total} of ${total}`}
                photos={photos} onMeasured={() => setPhotos(null)} onClose={close} onRestart={start} onConsentLost={lost} />
            )}
          </div>
        </div>
      )}
    </>
  );
}

function AgeGate({ onAdult, onMinor, notice }: { onAdult: () => void; onMinor: () => void; notice: string | null }) {
  const first = useRef<HTMLButtonElement>(null);
  useEffect(() => first.current?.focus(), []);
  return (
    <div>
      {notice && <div class="alert" role="alert">{notice}</div>}
      <span class="badge">🛡 Adults only · 18+</span>
      <h2>Before we find your fit</h2>
      <p>SmartFit uses your body measurements to suggest your size. To protect young people, it can only be used by shoppers aged 18 or over.</p>
      <button ref={first} class="btn primary" onClick={onAdult}>I’m 18 or older</button>
      <button class="btn secondary" onClick={onMinor}>I’m under 18</button>
      <div class="note">📏<span>Shopping for a child? Kids’ sizing without photos is coming soon. We never take photos of children.</span></div>
    </div>
  );
}

function Under18({ onClose }: { onClose: () => void }) {
  return (
    <div role="status">
      <h2>SmartFit is for adults only</h2>
      <p>Sorry, you need to be 18 or over to use SmartFit. Nothing has been saved. You can keep shopping and use the store’s size chart.</p>
      <button class="btn secondary" onClick={onClose}>Back to the product</button>
    </div>
  );
}

function Consent({ mode, onMode, onAccept }: { mode: Mode; onMode: (m: Mode) => void; onAccept: () => Promise<void> }) {
  const [agreed, setAgreed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const opts: [Mode | null, string, string][] = [
    ["camera", "Scan with camera", "Guided, about 30 seconds. Video never leaves your device."],
    ["upload", "Upload a photo", "Full-body, front-facing photo from your gallery."],
    ["none", "No photo", "Use height, weight and fit preference only."],
    [null, "Sizing for my child", "Kids’ wear by age, height and weight. No photos."],
  ];
  const photo = mode !== "none";
  return (
    <div>
      <div class="step">Step 1 of {photo ? 4 : 3}</div>
      <h2>How should we size you?</h2>
      <p>Choose how SmartFit measures you. You can switch to another option later.</p>
      <div role="radiogroup" aria-label="How to measure">
        {opts.map(([m, title, sub]) => m ? (
          <button type="button" role="radio" aria-checked={mode === m} class={`opt ${mode === m ? "on" : ""}`} onClick={() => onMode(m)}>
            <span class="radio" /><div><b>{title}</b><span>{sub}</span></div>
          </button>
        ) : (
          <div class="opt off" aria-disabled="true">
            <span class="radio" /><div><b>{title}</b><span>{sub}</span></div><span class="tag">Coming soon</span>
          </div>
        ))}
      </div>
      <label class="check">
        <input type="checkbox" checked={agreed} onChange={(e) => setAgreed((e.target as HTMLInputElement).checked)} />
        <span>I agree to temporary processing of my measurements{photo ? " and photos" : ""}.
          <small>Stored only for this session and not linked to your name. No face recognition.{photo ? " Live video stays on your device; photos are used once to measure you and are never stored." : ""}</small></span>
      </label>
      {error && <div class="alert" role="alert">{error}</div>}
      <button class="btn primary" disabled={!agreed || busy} onClick={async () => {
        setBusy(true); setError(null);
        try { await onAccept(); } catch (e) { setError(e instanceof ApiError ? e.message : "Could not reach SmartFit. Please try again."); setBusy(false); }
      }}>{busy ? "Saving…" : "Continue"}</button>
    </div>
  );
}

function Chips({ items, value, onPick }: { items: [string, string][]; value: string; onPick: (v: string) => void }) {
  return (
    <div class="chips" role="radiogroup">
      {items.map(([v, label]) => (
        <button type="button" role="radio" aria-checked={value === v} class={`chip ${value === v ? "on" : ""}`} onClick={() => onPick(v)}>{label}</button>
      ))}
    </div>
  );
}

const num = (s: string) => (s.trim() === "" ? null : Number(s));

function Profile({ api, token, step, onSaved, onConsentLost }: {
  api: Api; token: string; step: string; onSaved: (id: string) => void; onConsentLost: (msg: string) => void;
}) {
  const [metric, setMetric] = useState(true);
  const [cm, setCm] = useState(""); const [ft, setFt] = useState(""); const [inch, setInch] = useState("");
  const [kg, setKg] = useState(""); const [lb, setLb] = useState("");
  const [age, setAge] = useState(""); const [gender, setGender] = useState(""); const [fit, setFit] = useState("REGULAR");
  const [tried, setTried] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const heightCm = metric ? num(cm) : (num(ft) === null && num(inch) === null ? null : ftInToCm(num(ft) ?? 0, num(inch) ?? 0));
  const weightKg = metric ? num(kg) : (num(lb) === null ? null : lbToKg(num(lb)!));
  const errs = {
    height: heightError(heightCm),
    weight: weightError(weightKg),
    age: age ? null : "Choose your age range.",
    gender: gender ? null : "Choose a body type.",
  };
  const valid = !errs.height && !errs.weight && !errs.age && !errs.gender;

  async function submit(e: Event) {
    e.preventDefault();
    setTried(true); setError(null);
    if (!valid) return; // TID17: invalid values never reach the API
    setBusy(true);
    try {
      const res = await api.session({
        consent_token: token,
        height_cm: toApi(heightCm!, HEIGHT_CM.min, HEIGHT_CM.max),
        weight_kg: toApi(weightKg!, WEIGHT_KG.min, WEIGHT_KG.max),
        age_bracket: age, gender, fit_preference: fit,
      });
      onSaved(res.session_id);
    } catch (err) {
      if (err instanceof ApiError && (err.status === 401 || err.status === 409)) {
        onConsentLost("Your consent has expired. Please start again from the 18+ check."); // TID18
      } else {
        setError(err instanceof ApiError ? err.message : "Could not reach SmartFit. Please try again.");
        setBusy(false);
      }
    }
  }

  const field = (v: string, set: (s: string) => void, unit: string, label: string, bad: boolean) => (
    <div class={`inp ${bad ? "bad" : ""}`}>
      <input inputMode="decimal" aria-label={label} value={v} onInput={(e) => set((e.target as HTMLInputElement).value.replace(/[^0-9.]/g, ""))} />
      <em>{unit}</em>
    </div>
  );

  return (
    <form onSubmit={submit} noValidate>
      <div class="step">{step}</div>
      <h2>A little about you</h2>
      <p>Used only to estimate your measurements and size.</p>
      <div class="seg" role="group" aria-label="Units">
        <button type="button" class={metric ? "on" : ""} onClick={() => setMetric(true)}>cm · kg</button>
        <button type="button" class={!metric ? "on" : ""} onClick={() => setMetric(false)}>ft-in · lb</button>
      </div>
      <label class="f">Height</label>
      <div class="row">
        {metric ? field(cm, setCm, "cm", "Height in centimetres", tried && !!errs.height)
          : <>{field(ft, setFt, "ft", "Height feet", tried && !!errs.height)}{field(inch, setInch, "in", "Height inches", tried && !!errs.height)}</>}
      </div>
      {tried && errs.height && <div class="err">{errs.height}</div>}
      <label class="f">Weight</label>
      <div class="row">
        {metric ? field(kg, setKg, "kg", "Weight in kilograms", tried && !!errs.weight) : field(lb, setLb, "lb", "Weight in pounds", tried && !!errs.weight)}
      </div>
      {tried && errs.weight && <div class="err">{errs.weight}</div>}
      <label class="f">Age range</label>
      <Chips items={AGES.map((a) => [a, a.replace("-", "–")])} value={age} onPick={setAge} />
      {tried && errs.age && <div class="err">{errs.age}</div>}
      <label class="f">Body type</label>
      <Chips items={GENDERS} value={gender} onPick={setGender} />
      {tried && errs.gender && <div class="err">{errs.gender}</div>}
      <label class="f">How do you like your clothes to fit?</label>
      <Chips items={FITS} value={fit} onPick={setFit} />
      {error && <div class="alert" role="alert">{error}</div>}
      <button class="btn primary" type="submit" disabled={busy}>{busy ? "Saving…" : "Find my size"}</button>
      <div class="note">🔒<span>Stored only for this session. Nothing is linked to your name.</span></div>
    </form>
  );
}

const FIT_LABEL = { SLIM: "Slim fit", REGULAR: "Regular fit", LOOSE: "Loose fit" } as const;

/** How the measurements were made, for the line under the tiles. */
function methodText(rec: Recommendation, photoCount: number): string {
  const profile = "your height, weight, age range and body type";
  const acc = ` Accurate to about ±${rec.typical_error_cm} cm.`;
  if (rec.method === "photo_front" || rec.method === "photo_front_side") {
    const note = rec.photo_note ? ` ${rec.photo_note}` : ""; // e.g. the side photo couldn't be used
    return `Measured from your ${rec.method === "photo_front_side" ? "front and side photos" : "photo"} and ${profile}.${acc}${note}`;
  }
  if (rec.method === "profile_fallback") {
    return `We couldn’t measure your ${photoCount > 1 ? "photos" : "photo"}: ${rec.photo_note ?? ""} Estimated from ${profile} instead.${acc}`;
  }
  return `Estimated from ${profile}.${acc}`;
}

/** PID5 size result (BM-02, BM-01): recommended size, confidence badge, plain reason and the measurements. */
function Result({ api, token, sessionId, chartId, step, photos, onMeasured, onClose, onRestart, onConsentLost }: {
  api: Api; token: string; sessionId: string; chartId?: string; step: string; photos: Photos | null;
  onMeasured: () => void; onClose: () => void; onRestart: () => void; onConsentLost: (msg: string) => void;
}) {
  const [photoCount] = useState(photos ? (photos.side ? 2 : 1) : 0);
  const [rec, setRec] = useState<Recommendation | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let live = true;
    setError(null);
    const body = { consent_token: token, session_id: sessionId, ...(chartId ? { chart_id: chartId } : {}) };
    (photos ? api.recommendFromPhotos(body, photos) : api.recommend(body))
      .then((r) => { if (!live) return; setRec(r); onMeasured(); }) // photos are dropped once measured
      .catch((err) => {
        if (!live) return;
        if (err instanceof ApiError && err.status === 401) onConsentLost("Your session has expired. Please start again from the 18+ check.");
        else setError(err instanceof ApiError ? err.message : "Could not reach SmartFit. Please try again.");
      });
    return () => { live = false; };
  }, [attempt]);

  if (error) {
    return (
      <div role="alert">
        <h2>We couldn’t get your size</h2>
        <div class="alert">{error}</div>
        <button class="btn primary" onClick={() => setAttempt((a) => a + 1)}>Try again</button>
        <button class="btn secondary" onClick={onClose}>Back to the product</button>
      </div>
    );
  }
  if (!rec) {
    return (
      <div role="status" aria-live="polite">
        <div class="step">{step}</div>
        <h2>{photos ? "Measuring your photo…" : "Finding your size…"}</h2>
        <div class="spin" aria-hidden="true" />
        <p>{photos ? "Measuring your body from the photo, then comparing it with this brand’s size chart. "
          + "The photo is used once and never stored." : "Estimating your measurements and comparing them with this brand’s size chart."}</p>
      </div>
    );
  }

  const m = rec.measurements;
  const tiles: [string, number][] = [["Chest", m.chest_cm], ["Waist", m.waist_cm], ["Hip", m.hip_cm], ["Shoulder", m.shoulder_cm]];
  return (
    <div role="status" aria-live="polite">
      <div class="step">{step}</div>
      <h2>Here’s your fit</h2>
      {rec.size ? (
        <div class="result">
          <div class="size" aria-label={`Recommended size ${rec.size}`}>{rec.size}</div>
          <div class="why">
            <b>Recommended size</b>
            <div class="pills">
              <span class={`pill ${(rec.confidence_level ?? "").toLowerCase()}`}>{rec.confidence_level} confidence · {rec.confidence}%</span>
              <span class="pill">{FIT_LABEL[rec.fit_preference]}</span>
            </div>
            <p>{rec.reason}</p>
            {rec.alternative_note && <p class="alt">{rec.alternative_note}</p>}
          </div>
        </div>
      ) : (
        <div class="note">📏<span>{rec.reason}</span></div>
      )}
      <div class="mhead">{rec.photo_used ? "Your measurements" : "Your estimated measurements"}</div>
      <div class="tiles">
        {tiles.map(([label, v]) => (
          <div class="tile"><span>{label}</span><b>{v.toFixed(1)}</b><em>cm</em></div>
        ))}
      </div>
      <p class="small">{methodText(rec, photoCount)}</p>
      <button class="btn primary" onClick={onClose}>{rec.size ? `Back to the product · size ${rec.size}` : "Back to the product"}</button>
      <button class="btn secondary" onClick={onRestart}>Start over</button>
    </div>
  );
}