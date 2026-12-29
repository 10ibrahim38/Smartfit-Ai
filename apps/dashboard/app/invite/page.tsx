"use client";
/**
 * Join a store from an invite link (AM-06): /invite/#token=…  The token sits after "#", so it is never sent to a
 * server with the page request. The person signs in (or creates an account) with the invited email, verifies it,
 * and joins as a Merchandiser.
 */
import { useCallback, useEffect, useState } from "react";
import { Logo } from "@/components/Logo";
import { api, ApiError, type Me } from "@/lib/api";
import { authMessage, createAccount, emailVerified, publicConfig, sendVerification, signIn, signOut, watchUser, type SessionUser } from "@/lib/auth";

type Preview = { store_name: string; email: string; status: "pending" | "expired" | "used" | "cancelled" };
const GONE: Record<string, string> = {
  expired: "This invite has expired.", used: "This invite has already been used.", cancelled: "This invite was cancelled.",
};

export default function InvitePage() {
  const [token, setToken] = useState<string | null>(null);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [fatal, setFatal] = useState<string | null>(null);
  const [user, setUser] = useState<SessionUser | null | undefined>(undefined);
  const [mode, setMode] = useState<"signin" | "create">("create");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const [needsVerify, setNeedsVerify] = useState(false);
  const [busy, setBusy] = useState(false);
  const [devMode, setDevMode] = useState(false);

  useEffect(() => {
    const t = new URLSearchParams(window.location.hash.slice(1)).get("token");
    if (!t) { setFatal("This invite link is incomplete. Open the full link the store owner sent you."); return; }
    setToken(t);
    fetch(`/v1/invites/preview?token=${encodeURIComponent(t)}`)
      .then(async (r) => (r.ok ? setPreview(await r.json()) : setFatal((await r.json().catch(() => ({}))).detail || "This invite link is not valid.")))
      .catch(() => setFatal("Could not reach SmartFit. Please try again."));
    publicConfig().then((c) => setDevMode(c.auth_mode === "dev")).catch(() => {});
    let stop = () => {};
    watchUser(setUser).then((s) => (stop = s));
    return () => stop();
  }, []);

  const accept = useCallback(async () => {
    if (!token) return;
    setBusy(true); setError(null);
    try {
      if (!(await emailVerified())) { setNeedsVerify(true); setBusy(false); return; }
      await api<Me>("/v1/invites/accept", { method: "POST", body: { token } });
      window.location.replace("/dashboard/size-charts/");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : authMessage(err));
      setBusy(false);
    }
  }, [token]);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!preview) return;
    setError(null);
    if (password.length < 6) return setError("Password must be at least 6 characters.");
    setBusy(true);
    try {
      if (mode === "create") await createAccount(preview.email, password);
      else await signIn(preview.email, password);
      if (devMode) setUser({ email: preview.email, uid: "" }); // dev mode has no auth listener
      await accept();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : authMessage(err));
      setBusy(false);
    }
  }

  async function verify() {
    setBusy(true); setError(null);
    try {
      await sendVerification(window.location.href);
      setNote("We sent a verification email. Open the link in it, then come back here and press “I’ve verified my email”.");
    } catch (err) { setError(authMessage(err)); }
    setBusy(false);
  }

  const wrongAccount = user && preview && user.email.toLowerCase() !== preview.email;

  let body: React.ReactNode;
  if (fatal) body = <div className="alert" role="alert">{fatal}</div>;
  else if (!preview || user === undefined) body = <p className="muted">Checking your invite…</p>;
  else if (preview.status !== "pending") body = <div className="alert" role="alert">{GONE[preview.status]} Ask the store owner for a new one.</div>;
  else if (needsVerify) body = (
    <>
      <div className="alert ok">Please verify <b>{preview.email}</b> before joining, so we know the invite reached the right person.</div>
      {note && <p className="small">{note}</p>}
      {error && <div className="alert" role="alert">{error}</div>}
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 12 }}>
        <button className="btn" disabled={busy} onClick={verify}>Send verification email</button>
        <button className="btn primary" disabled={busy} onClick={accept}>I’ve verified my email</button>
      </div>
    </>
  );
  else if (wrongAccount) body = (
    <>
      <div className="alert" role="alert">You’re signed in as <b>{user.email}</b>, but this invite is for <b>{preview.email}</b>.</div>
      <button className="btn primary" onClick={() => signOut().then(() => { setUser(null); setError(null); })}>Sign out and use {preview.email}</button>
    </>
  );
  else if (user) body = (
    <>
      <p>Signed in as <b>{user.email}</b>.</p>
      {error && <div className="alert" role="alert">{error}</div>}
      <button className="btn primary full" disabled={busy} onClick={accept}>{busy ? "Joining…" : `Join ${preview.store_name}`}</button>
    </>
  );
  else body = (
    <>
      <div className="tabs" role="tablist" style={{ marginTop: 18 }}>
        <button className={mode === "create" ? "on" : ""} onClick={() => { setMode("create"); setError(null); }}>Create account</button>
        <button className={mode === "signin" ? "on" : ""} onClick={() => { setMode("signin"); setError(null); }}>I have an account</button>
      </div>
      {devMode && <div className="alert ok small">Local test mode: any 6+ character password works.</div>}
      <form onSubmit={submit} noValidate>
        <label className="lbl" htmlFor="email">Email</label>
        <input id="email" className="input" value={preview.email} readOnly />
        <label className="lbl" htmlFor="pw">Password</label>
        <input id="pw" className="input" type="password" autoComplete={mode === "create" ? "new-password" : "current-password"}
          value={password} onChange={(e) => setPassword(e.target.value)} placeholder="At least 6 characters" />
        {error && <div className="alert" role="alert">{error}</div>}
        <div style={{ marginTop: 18 }}>
          <button className="btn primary full" disabled={busy} type="submit">{busy ? "Please wait…" : `Join ${preview.store_name}`}</button>
        </div>
      </form>
    </>
  );

  return (
    <div className="auth">
      <div className="auth-form">
        <Logo />
        <h1 className="serif" style={{ fontSize: 36, margin: "18px 0 6px" }}>
          {preview && preview.status === "pending" ? `Join ${preview.store_name}` : "Store invite"}
        </h1>
        {preview && preview.status === "pending" && (
          <p className="muted" style={{ margin: 0 }}>You’ve been invited as a <b>Merchandiser</b>: you’ll be able to create and edit the store’s size charts.</p>
        )}
        {body}
        <p className="small muted" style={{ marginTop: 28 }}>Secured by Firebase Authentication</p>
      </div>
      <div className="auth-side">
        <q className="serif">See it on you before you buy.</q>
        <p style={{ color: "#bdb6aa", marginTop: 14 }}>Measurements, size and a try-on preview — inside your own store.</p>
      </div>
    </div>
  );
}
