"use client";
import { useState } from "react";
import { api, ApiError } from "@/lib/api";

/** Shown when the merchant has no store yet (AM-02 / AM-03, TID10). */
export default function ConnectStore({ onDone }: { onDone: () => void }) {
  const [name, setName] = useState("");
  const [platform, setPlatform] = useState("SHOPIFY");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  return (
    <div className="card" style={{ maxWidth: 560 }}>
      <h3>Connect your store</h3>
      <p className="sub">Add the store where the SmartFit widget will run. You can generate keys and allow domains next.</p>
      <form onSubmit={async (e) => {
        e.preventDefault(); setError(null);
        if (!name.trim()) return setError("Store name is required.");
        setBusy(true);
        try { await api("/v1/stores", { method: "POST", body: { store_name: name.trim(), platform } }); onDone(); }
        catch (err) { setError(err instanceof ApiError ? err.message : "Could not connect the store."); setBusy(false); }
      }}>
        <label className="lbl" htmlFor="sn">Store name</label>
        <input id="sn" className="input" value={name} onChange={(e) => setName(e.target.value)} placeholder="Noor & Thread" />
        <label className="lbl" htmlFor="pf">Platform</label>
        <select id="pf" className="input" value={platform} onChange={(e) => setPlatform(e.target.value)}>
          <option value="SHOPIFY">Shopify</option><option value="WOOCOMMERCE">WooCommerce</option><option value="CUSTOM">Custom site</option>
        </select>
        {error && <div className="alert">{error}</div>}
        <div style={{ marginTop: 16 }}><button className="btn primary" disabled={busy}>{busy ? "Connecting…" : "Connect store"}</button></div>
      </form>
    </div>
  );
}
