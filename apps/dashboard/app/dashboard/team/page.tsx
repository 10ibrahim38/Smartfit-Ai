"use client";
/** Team — invite store staff as Merchandisers and remove them (AM-06). Owner only. */
import { useCallback, useEffect, useState } from "react";
import Shell, { useMerchant } from "@/components/Shell";
import ConnectStore from "@/components/ConnectStore";
import { api, ApiError, fmtDate, fmtDateTime, type Invite, type Member } from "@/lib/api";

export default function TeamPage() {
  return <Shell active="team"><TeamBody /></Shell>;
}

type Confirm = { kind: "member"; item: Member } | { kind: "invite"; item: Invite };

function TeamBody() {
  const me = useMerchant();
  const store = me.store;
  const [members, setMembers] = useState<Member[]>([]);
  const [invites, setInvites] = useState<Invite[]>([]);
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [link, setLink] = useState<{ url: string; email: string } | null>(null);
  const [copied, setCopied] = useState(false);
  const [confirm, setConfirm] = useState<Confirm | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    if (!store) return;
    const [m, i] = await Promise.all([
      api<Member[]>(`/v1/stores/${store.id}/members`),
      api<Invite[]>(`/v1/stores/${store.id}/invites`),
    ]);
    setMembers(m); setInvites(i);
  }, [store]);
  useEffect(() => { load(); }, [load]);

  async function createInvite(e: React.FormEvent) {
    e.preventDefault();
    if (!store) return;
    setError(null); setLink(null); setCopied(false);
    if (!/^\S+@\S+\.\S+$/.test(email.trim())) return setError("Enter a valid email address.");
    setBusy(true);
    try {
      const out = await api<Invite & { invite_url: string }>(`/v1/stores/${store.id}/invites`, { method: "POST", body: { email: email.trim() } });
      setLink({ url: out.invite_url, email: out.email });
      setEmail("");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create the invite.");
    } finally { setBusy(false); }
  }

  async function confirmAction() {
    if (!store || !confirm) return;
    setBusy(true);
    try {
      const path = confirm.kind === "member" ? `members/${confirm.item.id}` : `invites/${confirm.item.id}`;
      await api(`/v1/stores/${store.id}/${path}`, { method: "DELETE" });
      setConfirm(null);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Please try again.");
    } finally { setBusy(false); }
  }

  return (
    <>
      <div className="pagehead">
        <div>
          <h1 className="serif">Team</h1>
          <div className="muted">Invite staff to help with your store. Merchandisers can edit size charts; only you see keys, domains and usage.</div>
        </div>
      </div>

      {!store ? <ConnectStore onDone={() => window.location.reload()} /> : (
        <div className="grid g2">
          <div className="card">
            <h3>Invite a merchandiser</h3>
            <p className="sub">You get a one-time link to send them yourself. It works for 7 days, only for this email.</p>
            <form onSubmit={createInvite} style={{ display: "flex", gap: 8, marginTop: 14 }}>
              <input className="input" type="email" placeholder="name@yourstore.com" value={email} onChange={(e) => setEmail(e.target.value)} aria-label="Staff email" />
              <button className="btn primary" disabled={busy}>Create invite</button>
            </form>
            {error && <div className="alert" role="alert">{error}</div>}
            {link && (
              <div className="reveal">
                <div style={{ fontWeight: 600, marginBottom: 6 }}>Copy this link now — it won’t be shown again.</div>
                <p className="small" style={{ margin: "0 0 8px" }}>Send it to <b>{link.email}</b> (for example by email or WhatsApp). They sign in with that email to join.</p>
                <div style={{ display: "flex", gap: 8 }}>
                  <input className="input mono" readOnly value={link.url} onFocus={(e) => e.currentTarget.select()} aria-label="Invite link" />
                  <button className="btn" onClick={() => { navigator.clipboard.writeText(link.url); setCopied(true); }}>{copied ? "Copied" : "Copy"}</button>
                </div>
              </div>
            )}

            <h3 style={{ marginTop: 26 }}>Pending invites</h3>
            <div className="tablewrap">
              <table className="t">
                <thead><tr><th>Email</th><th>Status</th><th><span className="sr">Actions</span></th></tr></thead>
                <tbody>
                  {invites.length === 0 && <tr><td colSpan={3} className="muted">No pending invites.</td></tr>}
                  {invites.map((i) => (
                    <tr key={i.id} className={i.status === "expired" ? "dim" : ""}>
                      <td>{i.email}</td>
                      <td>{i.status === "pending"
                        ? <span className="pill warn">Valid until {fmtDateTime(i.expires_at)}</span>
                        : <span className="pill bad">Expired</span>}</td>
                      <td className="keyactions"><button className="btn link small" onClick={() => setConfirm({ kind: "invite", item: i })}>{i.status === "pending" ? "Cancel" : "Remove"}</button></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="card">
            <h3>Members</h3>
            <p className="sub">People who can sign in to this store’s dashboard.</p>
            {confirm && (
              <div className="confirm revoke" role="alertdialog" aria-label="Confirm">
                <p>{confirm.kind === "member"
                  ? <><b>Remove {confirm.item.email}?</b> They lose access to this store at once. You can invite them again later.</>
                  : <><b>Cancel the invite for {confirm.item.email}?</b> The link stops working.</>}</p>
                <div style={{ display: "flex", gap: 8 }}>
                  <button className="btn danger" disabled={busy} onClick={confirmAction}>{busy ? "Please wait…" : confirm.kind === "member" ? "Remove" : "Cancel invite"}</button>
                  <button className="btn" disabled={busy} onClick={() => setConfirm(null)}>Keep</button>
                </div>
              </div>
            )}
            <div className="tablewrap">
              <table className="t">
                <thead><tr><th>Email</th><th>Role</th><th>Joined</th><th><span className="sr">Actions</span></th></tr></thead>
                <tbody>
                  <tr>
                    <td>{me.email} <span className="muted small">(you)</span></td>
                    <td><span className="pill ok">Owner</span></td>
                    <td className="muted">—</td>
                    <td />
                  </tr>
                  {members.map((m) => (
                    <tr key={m.id}>
                      <td>{m.email}</td>
                      <td><span className="pill">Merchandiser</span></td>
                      <td>{fmtDate(m.added_at)}</td>
                      <td className="keyactions"><button className="btn link small" onClick={() => setConfirm({ kind: "member", item: m })}>Remove</button></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="small muted" style={{ marginBottom: 0 }}>Merchandisers can create, edit and delete size charts. They can’t see API keys, allowed domains, usage or this page.</p>
          </div>
        </div>
      )}
    </>
  );
}
