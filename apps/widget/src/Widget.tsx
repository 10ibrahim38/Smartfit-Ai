import { useContext, useEffect, useLayoutEffect, useRef, useState } from "preact/hooks";
import type { Api, KidsRecommendation, Recommendation } from "./api";
import { ApiError } from "./api";
import { LangContext, ltr, saveLang, STRINGS, useT, type Lang, type Strings } from "./i18n";
import { Mark } from "./Mark";
import { clearVisit, loadVisit, saveVisit } from "./visit";
import { Scan, type Photos } from "./Scan";
import { ftInToCm, heightError, HEIGHT_CM, kidAge, kidHeightError, KID_HEIGHT_CM, lbToKg, toApi, weightError, WEIGHT_KG } from "./units";

type Step = "age" | "under18" | "consent" | "profile" | "addPhoto" | "scan" | "result" | "kids" | "kidsResult";
// how the shopper chose to be measured (PID2); "kids": a parent sizing their child, no photo (WG-07)
type Mode = "camera" | "upload" | "none" | "kids";
type Props = {
  api: Api; base: string; storeKey: string; storeName: string; policyVersion: string; floating: boolean;
  chartId?: string; lang: Lang; onLang: (l: Lang) => void;
};

const AGES = ["18-24", "25-34", "35-44", "45-54", "55+"];

export function Widget({ api, base, storeKey, storeName, policyVersion, floating, chartId, lang, onLang }: Props) {
  const t = STRINGS[lang];
  const dir = lang === "ur" ? "rtl" : "ltr";
  const [open, setOpen] = useState(false);
  const [step, setStep] = useState<Step>("age");
  const [token, setToken] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [mode, setMode] = useState<Mode>("camera");
  const [photos, setPhotos] = useState<Photos | null>(null); // in memory only; sent once for measuring (BM-01), then dropped
  const [run, setRun] = useState(0); // a new result screen (and request) after adding a photo
  // WG-06: this page's result for a shopper already sized earlier in the visit (shown without a new request)
  const [known, setKnown] = useState<Recommendation | null>(null);
  const [fromVisit, setFromVisit] = useState(false);
  const [kidsRec, setKidsRec] = useState<KidsRecommendation | null>(null); // WG-07: in memory only

  const start = () => {
    setStep("age"); setToken(null); setSessionId(null); setPhotos(null); setFromVisit(false); setKidsRec(null);
    setOpen(true);
  };
  const forget = () => { clearVisit(storeKey); setKnown(null); };
  const launch = () => {
    if (!known) return start();
    setStep("result"); setRun((r) => r + 1); setOpen(true);
  };
  const restart = () => { forget(); start(); };
  const total = mode === "none" || mode === "kids" ? 3 : 4; // the scan is an extra step
  const lost = (msg: string) => { forget(); setToken(null); setNotice(msg); setStep("age"); };
  const close = () => { setOpen(false); setNotice(null); };
  const switchLang = () => { const next: Lang = lang === "en" ? "ur" : "en"; saveLang(next); onLang(next); };
  const toResult = () => { setRun((r) => r + 1); setFromVisit(false); setStep("result"); };
  const measured = (rec: Recommendation) => {
    setPhotos(null); // photos are dropped once measured
    if (token && sessionId) saveVisit(storeKey, { sessionId, token, at: loadVisit(storeKey)?.at ?? Date.now() });
    setKnown(rec);
  };

  // WG-06: a shopper sized earlier in this visit gets this page's size straight away. If the visit has ended
  // (tab closed, time limit, Start over) or was never measured, the widget simply starts fresh.
  useEffect(() => {
    const v = loadVisit(storeKey);
    if (!v) return;
    let live = true;
    api.recommendAgain({ consent_token: v.token, session_id: v.sessionId, ...(chartId ? { chart_id: chartId } : {}) })
      .then((r) => {
        if (!live) return;
        setToken(v.token); setSessionId(v.sessionId); setKnown(r); setFromVisit(true);
      })
      .catch((err) => { if (err instanceof ApiError && (err.status === 401 || err.status === 404)) clearVisit(storeKey); });
    return () => { live = false; };
  }, []);

  // Each step starts at its heading, also when the button that led there was at the bottom of a long step.
  const sheet = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => { if (sheet.current) sheet.current.scrollTop = 0; }, [step]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && close();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open]);

  // TID13: under-18 shoppers see an exit message and the widget closes; nothing is sent or stored.
  useEffect(() => {
    if (step !== "under18") return;
    const tm = setTimeout(close, 4000);
    return () => clearTimeout(tm);
  }, [step]);

  return (
    <LangContext.Provider value={{ t, lang }}>
      <div class={floating ? "floating" : ""} dir={dir} lang={lang}>
        <button class="launch" onClick={launch} aria-haspopup="dialog">
          <Mark />{known?.size ? <>{t.launchSize("")}<bdi dir="ltr">{known.size}</bdi></> : t.launch}
        </button>
      </div>
      {open && (
        <div class="overlay" onClick={(e) => e.target === e.currentTarget && close()}>
          <div class="sheet" ref={sheet} role="dialog" aria-modal="true" aria-label="SmartFit" dir={dir} lang={lang}>
            <div class="grab" />
            <div class="top">
              <div class="brand"><Mark tile /><bdi>SmartFit</bdi> <small>{t.forStore(storeName)}</small></div>
              <div class="tools">
                {/* WG-05: the button names the other language, in that language */}
                <button class="lang" onClick={switchLang} aria-label={t.langSwitch} lang={lang === "en" ? "ur" : "en"}>
                  {STRINGS[lang === "en" ? "ur" : "en"].langName}
                </button>
                <button class="x" onClick={close} aria-label={t.close}>×</button>
              </div>
            </div>
            {step === "age" && <AgeGate notice={notice} onAdult={() => { setNotice(null); setStep("consent"); }} onMinor={() => setStep("under18")} />}
            {step === "under18" && <Under18 onClose={close} />}
            {step === "consent" && (
              <Consent mode={mode} onMode={setMode} onAccept={async () => {
                const res = await api.consent(policyVersion);
                setToken(res.consent_token);
                setStep(mode === "kids" ? "kids" : "profile");
              }} />
            )}
            {step === "profile" && token && (
              <Profile api={api} token={token} step={t.stepOf(2, total)}
                onSaved={(id) => { setSessionId(id); if (mode === "none") toResult(); else setStep("scan"); }}
                onConsentLost={lost} />
            )}
            {step === "kids" && token && (
              <KidsForm api={api} token={token} chartId={chartId} step={t.stepOf(2, 3)}
                onResult={(r) => { setKidsRec(r); setStep("kidsResult"); }} onConsentLost={lost} />
            )}
            {step === "kidsResult" && kidsRec && (
              <KidsResult rec={kidsRec} step={t.stepOf(3, 3)} onClose={close}
                onAnother={() => { setKidsRec(null); setStep("kids"); }} onRestart={start} />
            )}
            {step === "addPhoto" && <AddPhoto onAgree={() => { setMode("camera"); setStep("scan"); }} onBack={() => setStep("result")} />}
            {step === "scan" && (mode === "camera" || mode === "upload") && (
              <Scan base={base} mode={mode} step={t.stepOf(3, total)}
                onDone={(p) => { setPhotos(p); toResult(); }}
                onSkip={() => { setMode("none"); toResult(); }} />
            )}
            {step === "result" && token && sessionId && (
              <Result key={run} api={api} token={token} sessionId={sessionId} chartId={chartId}
                step={fromVisit ? "" : t.stepOf(total, total)} initial={photos ? null : known} fromVisit={fromVisit}
                photos={photos} onMeasured={measured} onClose={close} onRestart={restart} onConsentLost={lost}
                onAddPhoto={() => setStep("addPhoto")} />
            )}
          </div>
        </div>
      )}
    </LangContext.Provider>
  );
}

const errorText = (t: Strings, e: unknown) => (e instanceof ApiError && e.message ? e.message : t.netError);

function AgeGate({ onAdult, onMinor, notice }: { onAdult: () => void; onMinor: () => void; notice: string | null }) {
  const t = useT();
  const first = useRef<HTMLButtonElement>(null);
  useEffect(() => first.current?.focus(), []);
  return (
    <div>
      {notice && <div class="alert" role="alert">{notice}</div>}
      <span class="badge">🛡 {t.adultsOnly}</span>
      <h2>{t.ageTitle}</h2>
      <p>{t.ageText}</p>
      <button ref={first} class="btn primary" onClick={onAdult}>{t.imAdult}</button>
      <button class="btn secondary" onClick={onMinor}>{t.imMinor}</button>
      <div class="note">📏<span>{t.kidsNote}</span></div>
    </div>
  );
}

function Under18({ onClose }: { onClose: () => void }) {
  const t = useT();
  return (
    <div role="status">
      <h2>{t.minorTitle}</h2>
      <p>{t.minorText}</p>
      <button class="btn secondary" onClick={onClose}>{t.backToProduct}</button>
    </div>
  );
}

function Agree({ checked, onChange, text, small }: { checked: boolean; onChange: (v: boolean) => void; text: string; small: string }) {
  return (
    <label class="check">
      <input type="checkbox" checked={checked} onChange={(e) => onChange((e.target as HTMLInputElement).checked)} />
      <span>{text}<small>{small}</small></span>
    </label>
  );
}

function Consent({ mode, onMode, onAccept }: { mode: Mode; onMode: (m: Mode) => void; onAccept: () => Promise<void> }) {
  const t = useT();
  const [agreed, setAgreed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const opts: [Mode, string[]][] = [["camera", t.optCamera], ["upload", t.optUpload], ["none", t.optNone], ["kids", t.optKids]];
  const photo = mode === "camera" || mode === "upload";
  const kids = mode === "kids";
  return (
    <div>
      <div class="step">{t.stepOf(1, photo ? 4 : 3)}</div>
      <h2>{t.consentTitle}</h2>
      <p>{t.consentIntro}</p>
      <div role="radiogroup" aria-label={t.howToMeasure}>
        {opts.map(([m, [title, sub]]) => (
          <button type="button" role="radio" aria-checked={mode === m} class={`opt ${mode === m ? "on" : ""}`} onClick={() => onMode(m)}>
            <span class="radio" /><div><b>{title}</b><span>{sub}</span></div>
          </button>
        ))}
      </div>
      <Agree checked={agreed} onChange={setAgreed} text={kids ? t.agreeKids : t.agree(photo)}
        small={kids ? t.agreeKidsSmall : photo ? `${t.agreeSmall} ${t.agreeSmallPhoto}` : t.agreeSmall} />
      {error && <div class="alert" role="alert">{error}</div>}
      <button class="btn primary" disabled={!agreed || busy} onClick={async () => {
        setBusy(true); setError(null);
        try { await onAccept(); } catch (e) { setError(errorText(t, e)); setBusy(false); }
      }}>{busy ? t.saving : t.continue}</button>
    </div>
  );
}

/** WG-05: a shopper sized without a photo can add one from the result; photos need their own agreement first. */
function AddPhoto({ onAgree, onBack }: { onAgree: () => void; onBack: () => void }) {
  const t = useT();
  const [agreed, setAgreed] = useState(false);
  return (
    <div>
      <h2>{t.addPhotoTitle}</h2>
      <p>{t.addPhotoText}</p>
      <Agree checked={agreed} onChange={setAgreed} text={t.agreePhotos} small={t.agreeSmallPhoto} />
      <button class="btn primary" disabled={!agreed} onClick={onAgree}>{t.continue}</button>
      <button class="btn secondary" onClick={onBack}>{t.backToResult}</button>
    </div>
  );
}

function Chips({ items, value, onPick, label }: { items: [string, string][]; value: string; onPick: (v: string) => void; label: string }) {
  return (
    <div class="chips" role="radiogroup" aria-label={label}>
      {items.map(([v, text]) => (
        <button type="button" role="radio" aria-checked={value === v} class={`chip ${value === v ? "on" : ""}`} onClick={() => onPick(v)}>{text}</button>
      ))}
    </div>
  );
}

const num = (s: string) => (s.trim() === "" ? null : Number(s));

function Profile({ api, token, step, onSaved, onConsentLost }: {
  api: Api; token: string; step: string; onSaved: (id: string) => void; onConsentLost: (msg: string) => void;
}) {
  const t = useT();
  const [metric, setMetric] = useState(true);
  const [cm, setCm] = useState(""); const [ft, setFt] = useState(""); const [inch, setInch] = useState("");
  const [kg, setKg] = useState(""); const [lb, setLb] = useState("");
  const [age, setAge] = useState(""); const [gender, setGender] = useState(""); const [fit, setFit] = useState("REGULAR");
  const [tried, setTried] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const heightCm = metric ? num(cm) : (num(ft) === null && num(inch) === null ? null : ftInToCm(num(ft) ?? 0, num(inch) ?? 0));
  const weightKg = metric ? num(kg) : (num(lb) === null ? null : lbToKg(num(lb)!));
  const h = heightError(heightCm), w = weightError(weightKg);
  const errs = {
    height: h === "missing" ? t.heightMissing : h === "range" ? t.heightRange : null,
    weight: w === "missing" ? t.weightMissing : w === "range" ? t.weightRange : null,
    age: age ? null : t.chooseAge,
    gender: gender ? null : t.chooseBody,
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
        onConsentLost(t.consentExpired); // TID18
      } else {
        setError(errorText(t, err));
        setBusy(false);
      }
    }
  }

  const field = (v: string, set: (s: string) => void, unit: string, label: string, bad: boolean) => (
    <div class={`inp ${bad ? "bad" : ""}`}>
      <input inputMode="decimal" dir="ltr" aria-label={label} value={v} onInput={(e) => set((e.target as HTMLInputElement).value.replace(/[^0-9.]/g, ""))} />
      <em>{unit}</em>
    </div>
  );

  return (
    <form onSubmit={submit} noValidate>
      <div class="step">{step}</div>
      <h2>{t.profileTitle}</h2>
      <p>{t.profileIntro}</p>
      <div class="seg" role="group" aria-label={t.units}>
        <button type="button" class={metric ? "on" : ""} onClick={() => setMetric(true)}>{t.metric}</button>
        <button type="button" class={!metric ? "on" : ""} onClick={() => setMetric(false)}>{t.imperial}</button>
      </div>
      <label class="f">{t.height}</label>
      <div class="row">
        {metric ? field(cm, setCm, t.cm, t.heightCmAria, tried && !!errs.height)
          : <>{field(ft, setFt, t.ft, t.heightFtAria, tried && !!errs.height)}{field(inch, setInch, t.inch, t.heightInAria, tried && !!errs.height)}</>}
      </div>
      {tried && errs.height && <div class="err">{errs.height}</div>}
      <label class="f">{t.weight}</label>
      <div class="row">
        {metric ? field(kg, setKg, t.kg, t.weightKgAria, tried && !!errs.weight) : field(lb, setLb, t.lb, t.weightLbAria, tried && !!errs.weight)}
      </div>
      {tried && errs.weight && <div class="err">{errs.weight}</div>}
      <label class="f">{t.ageRange}</label>
      <Chips label={t.ageRange} items={AGES.map((a) => [a, ltr(a.replace("-", "–"))])} value={age} onPick={setAge} />
      {tried && errs.age && <div class="err">{errs.age}</div>}
      <label class="f">{t.bodyType}</label>
      <Chips label={t.bodyType} items={Object.entries(t.genders)} value={gender} onPick={setGender} />
      {tried && errs.gender && <div class="err">{errs.gender}</div>}
      <label class="f">{t.fitQuestion}</label>
      <Chips label={t.fitQuestion} items={Object.entries(t.fits)} value={fit} onPick={setFit} />
      {error && <div class="alert" role="alert">{error}</div>}
      <button class="btn primary" type="submit" disabled={busy}>{busy ? t.saving : t.findSize}</button>
      <div class="note">🔒<span>{t.profileNote}</span></div>
    </form>
  );
}

/** WG-07: the parent gives the child's age and height. Nothing is kept after the answer; no photo. */
function KidsForm({ api, token, chartId, step, onResult, onConsentLost }: {
  api: Api; token: string; chartId?: string; step: string;
  onResult: (r: KidsRecommendation) => void; onConsentLost: (msg: string) => void;
}) {
  const t = useT();
  const [metric, setMetric] = useState(true);
  const [years, setYears] = useState(""); const [months, setMonths] = useState("");
  const [cm, setCm] = useState(""); const [ft, setFt] = useState(""); const [inch, setInch] = useState("");
  const [tried, setTried] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const age = kidAge(num(years), num(months));
  const heightCm = metric ? num(cm) : (num(ft) === null && num(inch) === null ? null : ftInToCm(num(ft) ?? 0, num(inch) ?? 0));
  const h = kidHeightError(heightCm);
  const ageErr = "error" in age ? (age.error === "missing" ? t.childAgeMissing : t.childAgeRange) : null;
  const heightErr = h === "missing" ? t.kidHeightMissing : h === "range" ? t.kidHeightRange : null;

  async function submit(e: Event) {
    e.preventDefault();
    setTried(true); setError(null);
    if (ageErr || heightErr || "error" in age) return;
    setBusy(true);
    try {
      onResult(await api.kidsRecommend({
        consent_token: token, age_months: age.months,
        height_cm: toApi(heightCm!, KID_HEIGHT_CM.min, KID_HEIGHT_CM.max), ...(chartId ? { chart_id: chartId } : {}),
      }));
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) onConsentLost(t.consentExpired);
      else { setError(errorText(t, err)); setBusy(false); }
    }
  }

  const field = (v: string, set: (s: string) => void, unit: string, label: string, bad: boolean, whole = false) => (
    <div class={`inp ${bad ? "bad" : ""}`}>
      <input inputMode={whole ? "numeric" : "decimal"} dir="ltr" aria-label={label} value={v}
        onInput={(e) => set((e.target as HTMLInputElement).value.replace(whole ? /[^0-9]/g : /[^0-9.]/g, ""))} />
      <em>{unit}</em>
    </div>
  );

  return (
    <form onSubmit={submit} noValidate>
      <div class="step">{step}</div>
      <h2>{t.kidsTitle}</h2>
      <p>{t.kidsIntro}</p>
      <label class="f">{t.childAge}</label>
      <div class="row">
        {field(years, setYears, t.years, `${t.childAge} (${t.years})`, tried && !!ageErr, true)}
        {field(months, setMonths, t.months, `${t.childAge} (${t.months})`, tried && !!ageErr, true)}
      </div>
      {tried && ageErr && <div class="err">{ageErr}</div>}
      <label class="f">{t.childHeight}</label>
      <div class="seg" role="group" aria-label={t.units}>
        <button type="button" class={metric ? "on" : ""} onClick={() => setMetric(true)}>{t.cm}</button>
        <button type="button" class={!metric ? "on" : ""} onClick={() => setMetric(false)}>{`${t.ft} · ${t.inch}`}</button>
      </div>
      <div class="row">
        {metric ? field(cm, setCm, t.cm, t.heightCmAria, tried && !!heightErr)
          : <>{field(ft, setFt, t.ft, t.heightFtAria, tried && !!heightErr)}{field(inch, setInch, t.inch, t.heightInAria, tried && !!heightErr)}</>}
      </div>
      {tried && heightErr && <div class="err">{heightErr}</div>}
      {error && <div class="alert" role="alert">{error}</div>}
      <button class="btn primary" type="submit" disabled={busy}>{busy ? t.saving : t.findChildSize}</button>
      <div class="note">🔒<span>{t.agreeKidsSmall}</span></div>
    </form>
  );
}

/** WG-07 result: the child's size, confidence, reason and an optional growing-room tip. */
function KidsResult({ rec, step, onClose, onAnother, onRestart }: {
  rec: KidsRecommendation; step: string; onClose: () => void; onAnother: () => void; onRestart: () => void;
}) {
  const { t, lang } = useContext(LangContext);
  const words = rec.texts?.[lang] ?? rec;
  return (
    <div role="status" aria-live="polite">
      <div class="step">{step}</div>
      <h2>{t.childSize}</h2>
      {rec.size ? (
        <div class="result">
          <div class={`size ${rec.size.length > 3 ? "long" : ""}`} dir="ltr" aria-label={t.recommendedAria(rec.size)}>{rec.size}</div>
          <div class="why">
            <b>{t.recommended}</b>
            <div class="pills">
              <span class={`pill ${(rec.confidence_level ?? "").toLowerCase()}`}>
                {t.confidence(rec.confidence_level ? t.levels[rec.confidence_level] : "", rec.confidence ?? 0)}
              </span>
            </div>
            <p>{words.reason}</p>
            {words.growth_note && <p class="alt">{words.growth_note}</p>}
          </div>
        </div>
      ) : (
        <div class="note">📏<span>{words.reason}</span></div>
      )}
      <p class="small">{t.kidsNoPhoto}</p>
      <button class="btn primary" onClick={onClose}>{rec.size ? t.backWithSize(rec.size) : t.backToProduct}</button>
      <button class="btn secondary" onClick={onAnother}>{t.sizeAnotherChild}</button>
      <button class="linkbtn" onClick={onRestart}>{t.startOver}</button>
    </div>
  );
}

/** How the measurements were made, for the line under the tiles. */
function methodText(t: Strings, rec: Recommendation, note: string | null, photoCount: number): string {
  const acc = ` ${t.accuracy(rec.typical_error_cm)}`;
  if (rec.method === "photo_front" || rec.method === "photo_front_side") {
    return `${t.measuredFrom(rec.method === "photo_front_side", t.profileWords)}${acc}${note ? ` ${note}` : ""}`;
  }
  if (rec.method === "profile_fallback") return `${t.couldNotMeasure(photoCount > 1, note ?? "", t.profileWords)}${acc}`;
  return `${t.estimatedFrom(t.profileWords)}${acc}`;
}

/** PID5 size result (BM-02, BM-01): recommended size, confidence badge, plain reason and the measurements. */
function Result({ api, token, sessionId, chartId, step, initial, fromVisit, photos, onMeasured, onClose, onRestart,
  onConsentLost, onAddPhoto }: {
  api: Api; token: string; sessionId: string; chartId?: string; step: string; photos: Photos | null;
  initial: Recommendation | null; fromVisit: boolean; // WG-06: a result already known for this page
  onMeasured: (rec: Recommendation) => void; onClose: () => void; onRestart: () => void;
  onConsentLost: (msg: string) => void; onAddPhoto: () => void;
}) {
  const { t, lang } = useContext(LangContext);
  const [photoCount] = useState(photos ? (photos.side ? 2 : 1) : 0);
  const sent = useRef(photos); // kept only for a retry after a network error; dropped once measured
  const [rec, setRec] = useState<Recommendation | null>(initial);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (initial && attempt === 0) return; // already known: no new request
    let live = true;
    setError(null);
    const body = { consent_token: token, session_id: sessionId, ...(chartId ? { chart_id: chartId } : {}) };
    (sent.current ? api.recommendFromPhotos(body, sent.current) : api.recommend(body))
      .then((r) => { if (!live) return; sent.current = null; setRec(r); onMeasured(r); }) // photos are dropped once measured
      .catch((err) => {
        if (!live) return;
        if (err instanceof ApiError && err.status === 401) onConsentLost(t.sessionExpired);
        else setError(errorText(t, err));
      });
    return () => { live = false; };
  }, [attempt]);

  if (error) {
    return (
      <div role="alert">
        <h2>{t.noSize}</h2>
        <div class="alert">{error}</div>
        <button class="btn primary" onClick={() => setAttempt((a) => a + 1)}>{t.tryAgain}</button>
        <button class="btn secondary" onClick={onClose}>{t.backToProduct}</button>
      </div>
    );
  }
  if (!rec) {
    return (
      <div role="status" aria-live="polite">
        <div class="step">{step}</div>
        <h2>{photoCount ? t.measuringPhoto : t.findingSize}</h2>
        <div class="spin" aria-hidden="true" />
        <p>{photoCount ? t.measuringText : t.findingText}</p>
      </div>
    );
  }

  // The server sends its sentences in both languages, so switching language needs no new request (WG-05).
  const words = rec.texts?.[lang] ?? rec;
  const m = rec.measurements;
  const tiles: [string, number][] = [[t.dims.chest, m.chest_cm], [t.dims.waist, m.waist_cm], [t.dims.hip, m.hip_cm], [t.dims.shoulder, m.shoulder_cm]];
  return (
    <div role="status" aria-live="polite">
      {step && <div class="step">{step}</div>}
      <h2>{t.yourFit}</h2>
      {fromVisit && <p class="small">{t.fromVisit}</p>}
      {rec.size ? (
        <div class="result">
          <div class={`size ${rec.size.length > 3 ? "long" : ""}`} dir="ltr" aria-label={t.recommendedAria(rec.size)}>{rec.size}</div>
          <div class="why">
            <b>{t.recommended}</b>
            <div class="pills">
              <span class={`pill ${(rec.confidence_level ?? "").toLowerCase()}`}>
                {t.confidence(rec.confidence_level ? t.levels[rec.confidence_level] : "", rec.confidence ?? 0)}
              </span>
              <span class="pill">{t.fitLabels[rec.fit_preference]}</span>
            </div>
            <p>{words.reason}</p>
            {words.alternative_note && <p class="alt">{words.alternative_note}</p>}
          </div>
        </div>
      ) : (
        <div class="note">📏<span>{words.reason}</span></div>
      )}
      <div class="mhead">{rec.photo_used ? t.yourMeasurements : t.yourEstimated}</div>
      <div class="tiles">
        {tiles.map(([label, v]) => (
          <div class="tile"><span>{label}</span><b dir="ltr">{v.toFixed(1)}</b><em>{t.cm}</em></div>
        ))}
      </div>
      <p class="small">{methodText(t, rec, words.photo_note ?? null, photoCount)}</p>
      <button class="btn primary" onClick={onClose}>{rec.size ? t.backWithSize(rec.size) : t.backToProduct}</button>
      {!rec.photo_used && <button class="btn secondary" onClick={onAddPhoto}>{t.addPhoto}</button>}
      <button class="linkbtn" onClick={onRestart}>{t.startOver}</button>
    </div>
  );
}
