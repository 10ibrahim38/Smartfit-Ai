"use client";
/** PID9 — API keys & allowed domains (AM-02, decision tables DT2 and DT4); rotate and revoke keys (AM-07). */
import { useCallback, useEffect, useState } from "react";
import Shell from "@/components/Shell";
import ConnectStore from "@/components/ConnectStore";
import { api, ApiError, fmtDate, fmtDateTime, type Domain, type Key, type Overview } from "@/lib/api";

export default function KeysPage() {
  return <Shell active="keys"><KeysBody /></Shell>;
}

const PLATFORM: Record<string, string> = { SHOPIFY: "Shopify", WOOCOMMERCE: "WooCommerce", CUSTOM: "Custom site" };

type Pending = { key: Key; action: "rotate" | "revoke" };

function StatusPill({ k }: { k: Key }) {
  if (k.status === "active") return <span className="pill ok">Active</span>;
  if (k.status === "expiring" && k.expires_at) return <span className="pill warn">Works until {fmtDateTime(k.expires_at)}</span>;
  return <span className="pill bad">{k.status === "revoked" ? "Revoked" : "Expired"}</span>;
}

function KeysBody() {
  const [ov, setOv] = useState<Overview | null>(null);
  const [keys, setKeys] = useState<Key[]>([]);
  const [domains, setDomains] = useState<Domain[]>([]);
  const [keyType, setKeyType] = useState<"TEST" | "LIVE">("TEST");
  const [revealed, setRevealed] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [origin, setOrigin] = useState("");
  const [domainError, setDomainError] = useState<string | null>(null);
  const [keyError, setKeyError] = useState<string | null>(null);
  const [pending, setPending] = useState<Pending | null>(null); // the key action waiting for confirmation
  const [busy, setBusy] = useState(false);
  const [rotatedNote, setRotatedNote] = useState<string | null>(null);

  const load = useCallback(async () => {
    const o = await api<Overview>("/v1/stores/overview");
    setOv(o);
    if (o.store) {
      const [k, d] = await Promise.all([
        api<Key[]>(`/v1/stores/${o.store.id}/keys`),
        api<Domain[]>(`/v1/stores/${o.store.id}/domains`),
      ]);
      setKeys(k); setDomains(d);
    }
  }, []);
  useEffect(() => { load(); }, [load]);

  if (!ov) return <div className="center">Loading…</div>;
  const store = ov.store;

  async function generate() {
    if (!store) return;
    setKeyError(null);
    try {
      const k = await api<Key & { raw_key: string }>(`/v1/stores/${store.id}/keys`, { method: "POST", body: { key_type: keyType } });
      setRevealed(k.raw_key); setCopied(false); setRotatedNote(null); setPending(null);
      await load();
    } catch (e) { setKeyError(e instanceof ApiError ? e.message : "Could not generate a key."); }
  }

  async function confirmAction() {
    if (!store || !pending) return;
    setKeyError(null); setBusy(true);
    const { key, action } = pending;
    try {
      if (action === "rotate") {
        const k = await api<Key & { raw_key: string; old_key_expires_at: string }>(
          `/v1/stores/${store.id}/keys/${key.id}/rotate`, { method: "POST" });
        setRevealed(k.raw_key); setCopied(false);
        setRotatedNote(`Your old key ${key.key_prefix}… keeps working until ${fmtDateTime(k.old_key_expires_at)}. Put the new key in your store before then.`);
      } else {
        await api(`/v1/stores/${store.id}/keys/${key.id}/revoke`, { method: "POST" });
        if (revealed?.startsWith(key.key_prefix)) setRevealed(null);
      }
      setPending(null);
      await load();
    } catch (e) {
      setKeyError(e instanceof ApiError ? e.message : `Could not ${action} the key.`);
    }
    setBusy(false);
  }

  async function addDomain(e: React.FormEvent) {
    e.preventDefault();
    if (!store) return;
    setDomainError(null);
    try {
      await api(`/v1/stores/${store.id}/domains`, { method: "POST", body: { origin: origin.trim() } });
      setOrigin(""); await load();
    } catch (err) {
      setDomainError(err instanceof ApiError
        ? (err.status === 409 ? "This domain is already on the list." : err.status === 422 ? "Enter a full origin such as https://yourstore.com (scheme and host only, no path)." : err.message)
        : "Could not add the domain.");
    }
  }

  async function removeDomain(id: string) {
    if (!store) return;
    await api(`/v1/stores/${store.id}/domains/${id}`, { method: "DELETE" });
    await load();
  }

  const here = typeof window !== "undefined" ? window.location.origin : "";

  return (
    <>
      <div className="pagehead">
        <div>
          <h1 className="serif">API keys &amp; domains</h1>
          <div className="muted">Connect your store, manage publishable keys and choose which domains may load the widget.</div>
        </div>
        {store && <a className="btn" href="/docs" target="_blank" rel="noreferrer">View API docs</a>}
      </div>

      {!store ? <ConnectStore onDone={load} /> : (
        <div className="grid" style={{ gap: 16 }}>
          <div className="card">
            <div style={{ display: "flex", justifyContent: "space-between" }}>
              <div><h3>Store connection</h3><p className="sub">The store this widget is installed on.</p></div>
              <span className="pill ok">{store.status === "CONNECTED" ? "Connected" : store.status}</span>
            </div>
            <div className="grid g3" style={{ marginTop: 14 }}>
              <div><label className="lbl">Store name</label><div className="input">{store.store_name}</div></div>
              <div><label className="lbl">Platform</label><div className="input">{PLATFORM[store.platform] ?? store.platform}</div></div>
              <div><label className="lbl">Connected on</label><div className="input">{fmtDate(store.created_at)}</div></div>
            </div>
          </div>

          <div className="grid g2">
            <div className="card">
              <div style={{ display: "flex", justifyContent: "space-between", gap: 10, flexWrap: "wrap" }}>
                <div><h3>Publishable keys</h3><p className="sub">Shown once when created. Only a hash is stored.</p></div>
                <div style={{ display: "flex", gap: 8 }}>
                  <select className="input" style={{ width: "auto", padding: "9px 10px" }} value={keyType} onChange={(e) => setKeyType(e.target.value as "TEST" | "LIVE")} aria-label="Key type">
                    <option value="TEST">Test</option><option value="LIVE">Live</option>
                  </select>
                  <button className="btn primary" onClick={generate}>Generate key</button>
                </div>
              </div>
              {keyError && <div className="alert">{keyError}</div>}
              {pending && (
                <div className={`confirm ${pending.action}`} role="alertdialog" aria-label={pending.action === "rotate" ? "Rotate key" : "Revoke key"}>
                  {pending.action === "rotate" ? (
                    <p><b>Rotate <span className="mono">{pending.key.key_prefix}…</span>?</b> You get a new key now. The old key keeps working for 24 hours, so your store has no downtime while you swap it.</p>
                  ) : (
                    <p><b>Revoke <span className="mono">{pending.key.key_prefix}…</span>?</b> Any store using this key stops working immediately. This can’t be undone.</p>
                  )}
                  <div style={{ display: "flex", gap: 8 }}>
                    <button className={`btn ${pending.action === "revoke" ? "danger" : "primary"}`} disabled={busy} onClick={confirmAction}>
                      {busy ? "Please wait…" : pending.action === "rotate" ? "Rotate key" : "Revoke key"}
                    </button>
                    <button className="btn" disabled={busy} onClick={() => setPending(null)}>Cancel</button>
                  </div>
                </div>
              )}
              {revealed && (
                <div className="reveal">
                  <div style={{ fontWeight: 600, marginBottom: 6 }}>Copy your new key now — it won’t be shown again.</div>
                  {rotatedNote && <p className="small" style={{ margin: "0 0 8px" }}>{rotatedNote}</p>}
                  <div style={{ display: "flex", gap: 8 }}>
                    <input className="input mono" readOnly value={revealed} onFocus={(e) => e.currentTarget.select()} />
                    <button className="btn" onClick={() => { navigator.clipboard.writeText(revealed); setCopied(true); }}>{copied ? "Copied" : "Copy"}</button>
                  </div>
                  <div className="small" style={{ marginTop: 10 }}>
                    <a href={`/demo/?key=${encodeURIComponent(revealed)}`} target="_blank" rel="noreferrer">Open the demo store with this key →</a>
                    <span className="muted"> (allow <span className="mono">{here}</span> first)</span>
                  </div>
                </div>
              )}
              <div className="tablewrap">
                <table className="t">
                  <thead><tr><th>Key</th><th>Type</th><th>Status</th><th>Created</th><th><span className="sr">Actions</span></th></tr></thead>
                  <tbody>
                    {keys.length === 0 && <tr><td colSpan={5} className="muted">No keys yet.</td></tr>}
                    {keys.map((k) => (
                      <tr key={k.id} className={k.status === "revoked" || k.status === "expired" ? "dim" : ""}>
                        <td className="mono">{k.key_prefix}…</td>
                        <td><span className={`pill ${k.key_type === "LIVE" ? "ok" : ""}`}>{k.key_type === "LIVE" ? "Live" : "Test"}</span></td>
                        <td><StatusPill k={k} /></td>
                        <td>{fmtDate(k.created_at)}</td>
                        <td className="keyactions">
                          {k.status === "active" && <button className="btn link quiet small" onClick={() => setPending({ key: k, action: "rotate" })}>Rotate</button>}
                          {(k.status === "active" || k.status === "expiring") && (
                            <button className="btn link small" onClick={() => setPending({ key: k, action: "revoke" })}>{k.status === "expiring" ? "Revoke now" : "Revoke"}</button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="small muted" style={{ marginBottom: 0 }}>Keys work only from the allowed domains. Rotate a key you think was exposed; revoke one to block it at once.</p>
            </div>

            <div className="card">
              <h3>Allowed domains (CORS)</h3>
              <p className="sub">Requests from any other origin are rejected (403).</p>
              <form onSubmit={addDomain} style={{ display: "flex", gap: 8, marginTop: 14 }}>
                <input className="input mono" placeholder="https://" value={origin} onChange={(e) => setOrigin(e.target.value)} aria-label="Domain origin" />
                <button className="btn primary">Add</button>
              </form>
              {domainError && <div className="alert">{domainError}</div>}
              {domains.map((d) => (
                <div className="domain" key={d.id}>
                  <span className="mono">{d.origin}</span>
                  <button className="btn link small" onClick={() => removeDomain(d.id)}>Remove</button>
                </div>
              ))}
              {!domains.some((d) => d.origin === here) && here && (
                <p className="small muted">To try the demo store, add <button className="btn link small mono" style={{ color: "var(--ink)", textDecoration: "underline" }} onClick={() => setOrigin(here)}>{here}</button></p>
              )}
              <p className="small muted" style={{ marginBottom: 0 }}>Validated on save: scheme + host only, no duplicates.</p>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
