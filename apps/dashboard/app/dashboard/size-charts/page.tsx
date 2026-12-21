"use client";
/** PID11 — Size Chart Editor (PC-03): adult (XS–XXL) and kids' charts, edited in cm or inches. */
import { useCallback, useEffect, useState } from "react";
import Shell from "@/components/Shell";
import ConnectStore from "@/components/ConnectStore";
import { api, ApiError, fmtDate, type ChartType, type Overview, type SizeChart, type Stretch, type Unit } from "@/lib/api";
import {
  blankRow, COL_LABEL, fromChart, newDraft, OPTIONAL_COLS, RANGE_COLS, switchUnit, toBody, unitLabel,
  type Col, type Draft, type DraftRow,
} from "@/lib/sizecharts";

export default function SizeChartsPage() {
  return <Shell active="sizecharts"><SizeChartsBody /></Shell>;
}

function SizeChartsBody() {
  const [ov, setOv] = useState<Overview | null>(null);
  const [charts, setCharts] = useState<SizeChart[]>([]);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async (selectId?: string | null) => {
    const o = await api<Overview>("/v1/stores/overview");
    setOv(o);
    if (!o.store) return;
    const list = await api<SizeChart[]>(`/v1/stores/${o.store.id}/size-charts`);
    setCharts(list);
    const pick = list.find((c) => c.id === selectId) ?? list[0];
    setDraft(pick ? fromChart(pick) : newDraft("ADULT"));
  }, []);
  useEffect(() => { load(); }, [load]);

  if (!ov || (ov.store && !draft)) return <div className="center">Loading…</div>;
  const store = ov.store;

  const edit = (patch: Partial<Draft>) => { setDraft((d) => (d ? { ...d, ...patch } : d)); setSaved(null); };
  const open = (d: Draft) => { setDraft(d); setError(null); setSaved(null); };

  async function save() {
    if (!store || !draft) return;
    if (!draft.name.trim()) return setError("Give the chart a name, e.g. “Women tops”.");
    setBusy(true); setError(null);
    try {
      const path = `/v1/stores/${store.id}/size-charts${draft.id ? `/${draft.id}` : ""}`;
      const out = await api<SizeChart>(path, { method: draft.id ? "PUT" : "POST", body: toBody(draft) });
      await load(out.id);
      setSaved("Size chart saved.");
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not save the size chart.");
    } finally { setBusy(false); }
  }

  async function remove() {
    if (!store || !draft?.id || !window.confirm(`Delete the size chart “${draft.name}”? This cannot be undone.`)) return;
    await api(`/v1/stores/${store.id}/size-charts/${draft.id}`, { method: "DELETE" });
    setError(null); setSaved(null);
    await load();
  }

  function discard() {
    const original = charts.find((c) => c.id === draft?.id);
    open(original ? fromChart(original) : newDraft(draft?.chart_type ?? "ADULT"));
  }

  return (
    <>
      <div className="pagehead">
        <div>
          <h1 className="serif">Size charts</h1>
          <div className="muted">Your brand’s sizes. SmartFit compares each shopper’s measurements with these ranges.</div>
        </div>
        {store && draft && (
          <div className="actions">
            <button className="btn" onClick={discard} disabled={busy}>Discard</button>
            <button className="btn primary" onClick={save} disabled={busy}>{busy ? "Saving…" : "Save chart"}</button>
          </div>
        )}
      </div>

      {!store ? <ConnectStore onDone={() => load()} /> : draft && (
        <div className="charts">
          <aside className="card chartlist">
            <h3>Your charts</h3>
            <p className="sub">{charts.length === 0 ? "No charts yet." : `${charts.length} chart${charts.length > 1 ? "s" : ""}`}</p>
            <div className="chartlist-items">
              {charts.map((c) => (
                <button key={c.id} className={`chartitem ${draft.id === c.id ? "on" : ""}`} onClick={() => open(fromChart(c))}>
                  <span>{c.name}</span>
                  <span className="small muted">{c.chart_type === "KIDS" ? "Kids" : "Adult"} · {c.rows.length} sizes · {fmtDate(c.updated_at)}</span>
                </button>
              ))}
              {!draft.id && <div className="chartitem on"><span>New chart</span><span className="small muted">Not saved yet</span></div>}
            </div>
            <div className="newchart">
              <button className="btn" onClick={() => open(newDraft("ADULT"))}>+ Adult chart</button>
              <button className="btn" onClick={() => open(newDraft("KIDS"))}>+ Kids’ chart</button>
            </div>
          </aside>

          <Editor draft={draft} edit={edit} onDelete={remove} error={error} saved={saved} />
        </div>
      )}
    </>
  );
}

function Seg<T extends string>({ value, options, onChange, label }: {
  value: T; options: [T, string][]; onChange: (v: T) => void; label: string;
}) {
  return (
    <div className="seg" role="radiogroup" aria-label={label}>
      {options.map(([v, text]) => (
        <button key={v} type="button" role="radio" aria-checked={value === v} className={value === v ? "on" : ""} onClick={() => onChange(v)}>{text}</button>
      ))}
    </div>
  );
}

function Editor({ draft, edit, onDelete, error, saved }: {
  draft: Draft; edit: (p: Partial<Draft>) => void; onDelete: () => void; error: string | null; saved: string | null;
}) {
  const kids = draft.chart_type === "KIDS";
  const u = unitLabel(draft.unit);
  const rangeCols: ("age" | "height" | (typeof RANGE_COLS)[number])[] = [
    ...(kids ? (["age", "height"] as const) : []),
    ...RANGE_COLS.filter((c) => draft.cols.includes(c)),
  ];
  const showLength = draft.cols.includes("length");

  const setRow = (i: number, row: DraftRow) => edit({ rows: draft.rows.map((r, j) => (j === i ? row : r)) });
  const toggleCol = (c: Col) => edit({ cols: draft.cols.includes(c) ? draft.cols.filter((x) => x !== c) : [...draft.cols, c] });

  return (
    <div className="card editor">
      <div className="editor-head">
        <div style={{ flex: 1, minWidth: 220 }}>
          <label className="lbl" htmlFor="chart-name" style={{ marginTop: 0 }}>Chart name</label>
          <input id="chart-name" className="input" placeholder="e.g. Women tops · Linen Relaxed Shirt" maxLength={120}
            value={draft.name} onChange={(e) => edit({ name: e.target.value })} />
        </div>
        <div>
          <label className="lbl" style={{ marginTop: 0 }}>Type</label>
          {draft.id ? <div className="pill">{kids ? "Kids’ chart" : "Adult chart"}</div>
            : <Seg label="Chart type" value={draft.chart_type} options={[["ADULT", "Adult"], ["KIDS", "Kids"]]}
              onChange={(t: ChartType) => edit({ ...newDraft(t), name: draft.name })} />}
        </div>
        <div>
          <label className="lbl" style={{ marginTop: 0 }}>Units</label>
          <Seg label="Units" value={draft.unit} options={[["CM", "cm"], ["IN", "inches"]]}
            onChange={(to: Unit) => edit(switchUnit(draft, to))} />
        </div>
      </div>

      <div className="colpicker">
        <span className="small muted">Columns:</span>
        {kids && <><span className="chip on fixed">Age</span><span className="chip on fixed">Height</span></>}
        {OPTIONAL_COLS.map((c) => (
          <button key={c} type="button" className={`chip ${draft.cols.includes(c) ? "on" : ""}`} aria-pressed={draft.cols.includes(c)} onClick={() => toggleCol(c)}>
            {COL_LABEL[c]}
          </button>
        ))}
      </div>

      <div className="tablewrap">
        <table className="t sizetable">
          <thead>
            <tr>
              <th>Size</th>
              {rangeCols.map((c) => <th key={c}>{COL_LABEL[c]} <span className="unit">({c === "age" ? "years" : u})</span></th>)}
              {showLength && <th>Length <span className="unit">({u})</span></th>}
              <th aria-label="Remove" />
            </tr>
          </thead>
          <tbody>
            {draft.rows.map((r, i) => (
              <tr key={i}>
                <td><input className="cell label" aria-label={`Size ${i + 1} label`} value={r.label} maxLength={20}
                  onChange={(e) => setRow(i, { ...r, label: e.target.value })} /></td>
                {rangeCols.map((c) => (
                  <td key={c}>
                    <div className="range">
                      <input className="cell" inputMode="decimal" aria-label={`${r.label} ${c} from`} value={r[c].min}
                        onChange={(e) => setRow(i, { ...r, [c]: { ...r[c], min: e.target.value } })} />
                      <span>–</span>
                      <input className="cell" inputMode="decimal" aria-label={`${r.label} ${c} to`} value={r[c].max}
                        onChange={(e) => setRow(i, { ...r, [c]: { ...r[c], max: e.target.value } })} />
                    </div>
                  </td>
                ))}
                {showLength && <td><input className="cell" inputMode="decimal" aria-label={`${r.label} length`} value={r.length}
                  onChange={(e) => setRow(i, { ...r, length: e.target.value })} /></td>}
                <td>
                  <button className="btn link small" disabled={draft.rows.length === 1} aria-label={`Remove size ${r.label}`}
                    onClick={() => edit({ rows: draft.rows.filter((_, j) => j !== i) })}>Remove</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="rowtools">
        <button className="btn" disabled={draft.rows.length >= 20} onClick={() => edit({ rows: [...draft.rows, blankRow()] })}>+ Add size</button>
        <span className="small muted">Sizes go from smallest to largest. Each size must start where the previous one ends — no gaps or overlaps.</span>
      </div>

      <div className="grid g3" style={{ marginTop: 6 }}>
        <div>
          <label className="lbl">Fabric stretch</label>
          <Seg label="Fabric stretch" value={draft.fabric_stretch} options={[["NONE", "None"], ["LOW", "Low"], ["HIGH", "High"]]}
            onChange={(v: Stretch) => edit({ fabric_stretch: v })} />
        </div>
        <div>
          <label className="lbl" htmlFor="ease">Ease allowance</label>
          <div className="input suffix"><input id="ease" inputMode="decimal" value={draft.ease} onChange={(e) => edit({ ease: e.target.value })} /><span className="muted">{u}</span></div>
        </div>
      </div>

      {error && <div className="alert" role="alert">{error}</div>}
      {saved && <div className="alert ok" role="status">{saved}</div>}

      {draft.id && (
        <div style={{ borderTop: "1px solid var(--line)", marginTop: 18, paddingTop: 14 }}>
          <button className="btn link small" onClick={onDelete}>Delete this chart</button>
        </div>
      )}
    </div>
  );
}
