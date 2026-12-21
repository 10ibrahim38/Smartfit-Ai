/**
 * WG-06: remembers the shopper's visit while they move between product pages of one store.
 * Only the session id and consent token are kept, in this browser tab's sessionStorage (gone when the tab closes),
 * and for at most VISIT_MS. Measurements stay on the server. The server checks the same time limit.
 */
export type Visit = { sessionId: string; token: string; at: number };

export const VISIT_MS = 2 * 60 * 60 * 1000;
const keyFor = (storeKey: string) => `smartfit.visit.${storeKey}`;

export function loadVisit(storeKey: string, now = Date.now(), store: Storage | null = tabStorage()): Visit | null {
  try {
    const v = JSON.parse(store?.getItem(keyFor(storeKey)) ?? "null") as Visit | null;
    if (!v || typeof v.sessionId !== "string" || typeof v.token !== "string" || typeof v.at !== "number") return null;
    if (now - v.at >= VISIT_MS || v.at > now) { store?.removeItem(keyFor(storeKey)); return null; }
    return v;
  } catch {
    return null; // storage blocked or the note is damaged: start a fresh visit
  }
}

export function saveVisit(storeKey: string, v: Visit, store: Storage | null = tabStorage()) {
  try { store?.setItem(keyFor(storeKey), JSON.stringify(v)); } catch { /* storage full or blocked: not remembered */ }
}

export function clearVisit(storeKey: string, store: Storage | null = tabStorage()) {
  try { store?.removeItem(keyFor(storeKey)); } catch { /* nothing to clear */ }
}

function tabStorage(): Storage | null {
  try { return window.sessionStorage; } catch { return null; }
}
