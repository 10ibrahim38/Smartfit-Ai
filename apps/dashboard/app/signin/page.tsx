"use client";
/** PID7 — Merchant sign-in and account creation (AM-01, decision table DT1) and password reset (AM-05). */
import { useEffect, useState } from "react";
import { Logo } from "@/components/Logo";
import { api, ApiError, homeFor, type Me } from "@/lib/api";
import { authMessage, createAccount, publicConfig, resetPassword, signIn, signOut, watchUser } from "@/lib/auth";

type Mode = "signin" | "create" | "finish" | "reset";
const RESEND_AFTER_S = 30;

export default function SignInPage() {
  const [mode, setMode] = useState<Mode>("signin");
  const [business, setBusiness] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [devMode, setDevMode] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [cooldown, setCooldown] = useState(0); // seconds until "Send again" is allowed

  // Firebase's reset page links back here with ?reset=done after the new password is saved.
  useEffect(() => {
    if (new URLSearchParams(window.location.search).get("reset") === "done") {
      setNotice("Your password has been changed. Sign in with your new password.");
    }
  }, []);

  useEffect(() => {
    if (cooldown <= 0) return;
    const t = setTimeout(() => setCooldown((c) => c - 1), 1000);
    return () => clearTimeout(t);
  }, [cooldown]);

  function go(next: Mode) { setMode(next); setError(null); setNotice(null); }

  async function sendReset(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setNotice(null);
    if (!/^\S+@\S+\.\S+$/.test(email)) return setError("Enter a valid email address.");
    setBusy(true);
    try {
      const sent = await resetPassword(email.trim());
      // Same message whether or not the account exists, so the form can't be used to discover who has an account.
      setNotice(sent
        ? `If an account exists for ${email.trim()}, we've sent a link to reset your password. It expires in 1 hour — check your spam folder if you don't see it.`
        : "Local test mode: no email is sent. Any 6+ character password signs you in, so go back and sign in.");
      setCooldown(RESEND_AFTER_S);
    } catch (err) {
      setError(authMessage(err));
    }
    setBusy(false);
  }

  useEffect(() => { publicConfig().then((c) => setDevMode(c.auth_mode === "dev")).catch(() => {}); }, []);

  // A signed-in owner or staff member goes straight to the dashboard (staff: to Size charts, AM-06).
  useEffect(() => {
    let stop = () => {};
    watchUser(async (u) => {
      if (!u) return;
      try { window.location.replace(homeFor(await api<Me>("/v1/me"))); }
      catch (e) { if (e instanceof ApiError && e.status === 404) setMode("finish"); }
    }).then((s) => (stop = s));
    return () => stop();
  }, []);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (mode !== "finish") {
      if (!/^\S+@\S+\.\S+$/.test(email)) return setError("Enter a valid email address.");
      if (password.length < 6) return setError("Password must be at least 6 characters.");
    }
    if (mode !== "signin" && !business.trim()) return setError("Business name is required.");
    setBusy(true);
    try {
      if (mode === "signin") {
        await signIn(email, password);
        try { window.location.replace(homeFor(await api<Me>("/v1/me"))); }
        catch (err) { if (err instanceof ApiError && err.status === 404) { setMode("finish"); setBusy(false); return; } throw err; }
      } else {
        if (mode === "create") await createAccount(email, password);
        try { await api("/v1/merchants/register", { method: "POST", body: { business_name: business.trim() } }); }
        catch (err) { if (!(err instanceof ApiError && err.status === 409)) throw err; } // already registered
        window.location.replace("/dashboard/");
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : authMessage(err));
      setBusy(false);
    }
  }

  const titles: Record<Mode, [string, string]> = {
    signin: ["Welcome back", "Sign in to manage your store, keys and allowed domains."],
    create: ["Create your merchant account", "Set up SmartFit for your store in a few minutes."],
    finish: ["Finish setting up", "Tell us your business name to create your merchant account."],
    reset: ["Reset your password", "Enter your business email and we\u2019ll send you a link to choose a new password."],
  };

  return (
    <div className="auth">
      <div className="auth-form">
        <Logo />
        {(mode === "signin" || mode === "create") && (
          <div className="tabs" role="tablist">
            <button className={mode === "signin" ? "on" : ""} onClick={() => go("signin")}>Sign in</button>
            <button className={mode === "create" ? "on" : ""} onClick={() => go("create")}>Create account</button>
          </div>
        )}
        <h1 className="serif" style={{ fontSize: 36, margin: "18px 0 6px" }}>{titles[mode][0]}</h1>
        <p className="muted" style={{ margin: 0 }}>{titles[mode][1]}</p>
        {devMode && mode !== "reset" && <div className="alert ok small">Local test mode: any email and a 6+ character password will sign you in.</div>}
        {notice && mode !== "reset" && <div className="alert ok" role="status">{notice}</div>}
        {mode === "reset" ? (
          <form onSubmit={sendReset} noValidate style={{ marginTop: 10 }}>
            <label className="lbl" htmlFor="remail">Business email</label>
            <input id="remail" className="input" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@yourstore.com" />
            {error && <div className="alert" role="alert">{error}</div>}
            {notice && <div className="alert ok" role="status">{notice}</div>}
            <div style={{ marginTop: 18 }}>
              <button className="btn primary full" disabled={busy || cooldown > 0} type="submit">
                {busy ? "Sending…" : cooldown > 0 ? `Send again in ${cooldown} s` : notice ? "Send again" : "Send reset link"}
              </button>
            </div>
            <p className="small muted" style={{ marginTop: 14 }}><button type="button" className="btn link quiet" onClick={() => go("signin")}>← Back to sign in</button></p>
          </form>
        ) : (
        <form onSubmit={submit} noValidate>
          {mode !== "signin" && (<>
            <label className="lbl" htmlFor="biz">Business name</label>
            <input id="biz" className="input" value={business} onChange={(e) => setBusiness(e.target.value)} placeholder="Noor & Thread" />
          </>)}
          {mode !== "finish" && (<>
            <label className="lbl" htmlFor="email">Business email</label>
            <input id="email" className="input" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@yourstore.com" />
            <label className="lbl" htmlFor="pw">Password</label>
            <input id="pw" className="input" type="password" autoComplete={mode === "create" ? "new-password" : "current-password"} value={password} onChange={(e) => setPassword(e.target.value)} placeholder="At least 6 characters" />
            {mode === "signin" && <div className="forgot"><button type="button" className="btn link quiet" onClick={() => go("reset")}>Forgot password?</button></div>}
          </>)}
          {error && <div className="alert" role="alert">{error}</div>}
          <div style={{ marginTop: 18 }}>
            <button className="btn primary full" disabled={busy} type="submit">
              {busy ? "Please wait…" : mode === "signin" ? "Sign in" : mode === "create" ? "Create account" : "Create merchant account"}
            </button>
          </div>
          {mode === "finish" && <p className="small muted" style={{ marginTop: 14 }}><button type="button" className="btn link" onClick={() => signOut().then(() => setMode("signin"))}>Use a different account</button></p>}
        </form>
        )}
        <p className="small muted" style={{ marginTop: 28 }}>Secured by Firebase Authentication · Data processing agreement applies to all stores</p>
      </div>
      <div className="auth-side">
        <q className="serif">See it on you before you buy.</q>
        <p style={{ color: "#bdb6aa", marginTop: 14 }}>Measurements, size and a try-on preview — inside your own store.</p>
      </div>
    </div>
  );
}
