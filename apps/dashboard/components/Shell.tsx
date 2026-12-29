"use client";
/**
 * Sidebar layout shared by the dashboard pages (PID8 / PID9 shell). Redirects to /signin when signed out.
 * AM-06: a merchandiser sees only Size charts; owner-only pages send them there.
 */
import { createContext, useContext, useEffect, useState } from "react";
import { Logo } from "@/components/Logo";
import { api, ApiError, homeFor, type Me } from "@/lib/api";
import { signOut, watchUser } from "@/lib/auth";

const MerchantCtx = createContext<Me | null>(null);
export const useMerchant = () => useContext(MerchantCtx)!;

const initials = (s: string) => s.split(/[\s&]+/).filter(Boolean).slice(0, 2).map((w) => w[0]).join("").toUpperCase();

type Page = "overview" | "keys" | "sizecharts" | "team";
const STAFF_PAGES: Page[] = ["sizecharts"];

export default function Shell({ active, children }: { active: Page; children: React.ReactNode }) {
  const [merchant, setMerchant] = useState<Me | null>(null);

  useEffect(() => {
    let stop = () => {};
    watchUser(async (u) => {
      if (!u) return window.location.replace("/signin/");
      try {
        const me = await api<Me>("/v1/me");
        if (me.role !== "OWNER" && !STAFF_PAGES.includes(active)) return window.location.replace(homeFor(me));
        setMerchant(me);
      }
      catch (e) { if (e instanceof ApiError && (e.status === 401 || e.status === 404)) window.location.replace("/signin/"); }
    }).then((s) => (stop = s));
    return () => stop();
  }, [active]);

  if (!merchant) return <div className="center">Loading your dashboard…</div>;
  const owner = merchant.role === "OWNER";

  return (
    <MerchantCtx.Provider value={merchant}>
      <div className="shell">
        <aside className="side">
          <Logo style={{ padding: "4px 6px" }} />
          <div className="storebox">
            <div className="avatar">{initials(merchant.business_name)}</div>
            <div style={{ minWidth: 0 }}>
              <div style={{ fontWeight: 600, fontSize: 14 }}>{merchant.business_name}</div>
              <div className="small muted" style={{ overflow: "hidden", textOverflow: "ellipsis" }}>{merchant.email}</div>
            </div>
          </div>
          <nav className="nav">
            {owner && <a href="/dashboard/" className={active === "overview" ? "on" : ""}>Overview</a>}
            <a href="/dashboard/size-charts/" className={active === "sizecharts" ? "on" : ""}>Size charts</a>
            {owner && <a href="/dashboard/keys/" className={active === "keys" ? "on" : ""}>API &amp; domains</a>}
            {owner && <a href="/dashboard/team/" className={active === "team" ? "on" : ""}>Team</a>}
            {(owner ? ["Products", "Widget", "Analytics", "Billing"] : ["Products"]).map((n) => (
              <span key={n} className="soon">{n} <em>Soon</em></span>
            ))}
          </nav>
          <div className="foot">
            <div className="avatar">{initials(owner ? merchant.business_name : merchant.email)}</div>
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{ fontWeight: 600, fontSize: 14 }}>{owner ? "Owner" : "Merchandiser"}</div>
              <button className="btn link small" style={{ color: "var(--muted)" }} onClick={() => signOut().then(() => window.location.replace("/signin/"))}>Sign out</button>
            </div>
          </div>
        </aside>
        <main className="main">{children}</main>
      </div>
    </MerchantCtx.Provider>
  );
}
