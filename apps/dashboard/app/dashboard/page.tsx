"use client";
/** PID8 — Merchant dashboard overview (AM-03, decision table DT5). */
import { useCallback, useEffect, useState } from "react";
import Shell, { useMerchant } from "@/components/Shell";
import ConnectStore from "@/components/ConnectStore";
import { api, type Overview } from "@/lib/api";

export default function DashboardPage() {
  return <Shell active="overview"><OverviewBody /></Shell>;
}

function greeting() {
  const h = new Date().getHours();
  return h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening";
}

function OverviewBody() {
  const merchant = useMerchant();
  const [data, setData] = useState<Overview | null>(null);
  const [copied, setCopied] = useState(false);
  const load = useCallback(() => { api<Overview>("/v1/stores/overview").then(setData); }, []);
  useEffect(load, [load]);

  if (!data) return <div className="center">Loading overview…</div>;
  const s = data.store;
  const steps: [string, boolean][] = [
    ["Account verified", true],
    ["Store connected", !!s],
    ["Publishable key generated", data.active_keys > 0],
    ["Domain allow-listed", data.allowed_domains > 0],
    ["First shopper profile saved", data.quota_used > 0],
  ];
  const done = steps.filter((x) => x[1]).length;

  return (
    <>
      <div className="pagehead">
        <div>
          <h1 className="serif">{greeting()}, {merchant.business_name}</h1>
          <div className="muted">{s ? <>Here’s how SmartFit is set up on <b>{s.store_name}</b> this month.</> : "Connect a store to start using SmartFit."}</div>
        </div>
        {s && <a className="btn primary" href="/dashboard/keys/">Manage keys &amp; domains</a>}
      </div>

      {!s ? <ConnectStore onDone={load} /> : (
        <div className="grid" style={{ gap: 16 }}>
          <div className="grid g3">
            <div className="card stat">
              <div className="small muted">Shopper sessions this month</div>
              <div className="v">{data.quota_used.toLocaleString()}</div>
              <div className="small muted">of {data.quota_limit.toLocaleString()} included</div>
            </div>
            <div className="card stat">
              <div className="small muted">Active publishable keys</div>
              <div className="v">{data.active_keys}</div>
              <div className="small muted">Raw keys are shown once; only a hash is stored</div>
            </div>
            <div className="card stat">
              <div className="small muted">Allowed domains</div>
              <div className="v">{data.allowed_domains}</div>
              <div className="small muted">Other origins are rejected (403)</div>
            </div>
          </div>
          <div className="grid g2">
            <div className="card">
              <div style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "flex-start" }}>
                <div><h3>Install on any store</h3><p className="sub">Paste once before &lt;/body&gt;. The widget loads asynchronously (&lt;50 KB).</p></div>
                <button className="btn" onClick={() => { navigator.clipboard.writeText(data.embed_snippet ?? ""); setCopied(true); setTimeout(() => setCopied(false), 1500); }}>{copied ? "Copied" : "Copy"}</button>
              </div>
              <div className="snippet mono" style={{ marginTop: 14 }}>{data.embed_snippet ?? "Generate a key to get your snippet."}</div>
              <p className="small muted" style={{ marginBottom: 0 }}>Replace the shortened key with the full key you copied when it was generated.</p>
            </div>
            <div className="card">
              <div style={{ display: "flex", justifyContent: "space-between" }}><h3>Setup checklist</h3><span className="pill">{done} of {steps.length} done</span></div>
              <div style={{ marginTop: 10 }}>
                {steps.map(([label, ok]) => <div key={label} className="check"><b className={ok ? "done" : ""}>{ok ? "✓" : ""}</b>{label}</div>)}
              </div>
              <div style={{ marginTop: 14 }}>
                <div className="small muted">Monthly shopper sessions</div>
                <div style={{ height: 8, background: "var(--soft)", borderRadius: 8, marginTop: 6, overflow: "hidden" }}>
                  <div style={{ width: `${Math.min(100, (data.quota_used / Math.max(1, data.quota_limit)) * 100)}%`, height: "100%", background: "var(--ink)" }} />
                </div>
                <div className="small muted" style={{ marginTop: 6 }}>{data.quota_used} / {data.quota_limit} used</div>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
