"use client";
/** Sidebar layout shared by the dashboard pages (PID8 / PID9 shell). Redirects to /signin when signed out. */
import { createContext, useContext, useEffect, useState } from "react";
import { api, ApiError, type Merchant } from "@/lib/api";
import { signOut, watchUser } from "@/lib/auth";

const MerchantCtx = createContext<Merchant | null>(null);
export const useMerchant = () => useContext(MerchantCtx)!;

const initials = (s: string) => s.split(/[\s&]+/).filter(Boolean).slice(0, 2).map((w) => w[0]).join("").toUpperCase();

export default function Shell({ active, children }: { active: "overview" | "keys" | "sizecharts"; children: React.ReactNode }) {
  const [merchant, setMerchant] = useState<Merchant | null>(null);

  useEffect(() => {
    let stop = () => {};
    watchUser(async (u) => {
      if (!u) return window.location.replace("/signin/");
      try { setMerchant(await api<Merchant>("/v1/merchants/me")); }
      catch (e) { if (e instanceof ApiError && (e.status === 401 || e.status === 404)) window.location.replace("/signin/"); }
    }).then((s) => (stop = s));
    return () => stop();
  }, []);

  if (!merchant) return <div className="center">Loading your dashboard…</div>;

  return (
    <MerchantCtx.Provider value={merchant}>
      <div className="shell">
        <aside className="side">
          <div className="logo" style={{ padding: "4px 6px" }}><i />SmartFit</div>
          <div className="storebox">
            <div className="avatar">{initials(merchant.business_name)}</div>
            <div style={{ minWidth: 0 }}>
              <div style={{ fontWeight: 600, fontSize: 14 }}>{merchant.business_name}</div>
              <div className="small muted" style={{ overflow: "hidden", textOverflow: "ellipsis" }}>{merchant.email}</div>
            </div>
          </div>
          <nav className="nav">
            <a href="/dashboard/" className={active === "overview" ? "on" : ""}>Overview</a>
            <a href="/dashboard/size-charts/" className={active === "sizecharts" ? "on" : ""}>Size charts</a>
            <a href="/dashboard/keys/" className={active === "keys" ? "on" : ""}>API &amp; domains</a>
            {["Products", "Widget", "Analytics", "Billing"].map((n) => (
              <span key={n} className="soon">{n} <em>Soon</em></span>
            ))}
          </nav>
          <div className="foot">
            <div className="avatar">{initials(merchant.business_name)}</div>
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{ fontWeight: 600, fontSize: 14 }}>Owner</div>
              <button className="btn link small" style={{ color: "var(--muted)" }} onClick={() => signOut().then(() => window.location.replace("/signin/"))}>Sign out</button>
            </div>
          </div>
        </aside>
        <main className="main">{children}</main>
      </div>
    </MerchantCtx.Provider>
  );
}
