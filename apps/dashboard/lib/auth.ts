"use client";
/**
 * Merchant authentication (AM-01). Firebase Authentication issues the ID token; FastAPI verifies it on every call.
 * The Firebase web settings are read at runtime from /v1/public-config, so one build works in every environment.
 * AUTH_MODE=dev (local tests only) swaps Firebase for a fake token the API accepts in dev mode.
 */
import { initializeApp, type FirebaseApp } from "firebase/app";
import {
  createUserWithEmailAndPassword, getAuth, onAuthStateChanged, sendEmailVerification, signInWithEmailAndPassword,
  signOut as fbSignOut, type Auth,
} from "firebase/auth";

export type PublicConfig = { firebase: Record<string, string>; policy_version: string; auth_mode: string };
export type SessionUser = { email: string; uid: string };

let cfgPromise: Promise<PublicConfig> | null = null;
let auth: Auth | null = null;
const DEV_KEY = "smartfit.devUser";

export function publicConfig() {
  cfgPromise ??= fetch("/v1/public-config").then((r) => r.json());
  return cfgPromise;
}

async function firebaseAuth(): Promise<Auth | null> {
  const cfg = await publicConfig();
  if (cfg.auth_mode === "dev") return null;
  if (!auth) {
    const app: FirebaseApp = initializeApp(cfg.firebase);
    auth = getAuth(app);
  }
  return auth;
}

function devUser(): SessionUser | null {
  try { return JSON.parse(localStorage.getItem(DEV_KEY) || "null"); } catch { return null; }
}

export async function watchUser(cb: (u: SessionUser | null) => void): Promise<() => void> {
  const a = await firebaseAuth();
  if (!a) { cb(devUser()); return () => {}; }
  return onAuthStateChanged(a, (u) => cb(u ? { email: u.email ?? "", uid: u.uid } : null));
}

export async function idToken(): Promise<string | null> {
  const a = await firebaseAuth();
  if (!a) { const u = devUser(); return u ? `dev:${u.uid}:${u.email}` : null; }
  return a.currentUser ? a.currentUser.getIdToken() : null;
}

export async function signIn(email: string, password: string) {
  const a = await firebaseAuth();
  if (!a) { localStorage.setItem(DEV_KEY, JSON.stringify({ email, uid: "dev-" + email.replace(/[^a-z0-9]/gi, "") })); return; }
  await signInWithEmailAndPassword(a, email, password);
}

export async function createAccount(email: string, password: string) {
  const a = await firebaseAuth();
  if (!a) { await signIn(email, password); return; }
  await createUserWithEmailAndPassword(a, email, password);
}

/** AM-06: invites are accepted only by a verified email. Dev mode counts every email as verified. */
export async function emailVerified(): Promise<boolean> {
  const a = await firebaseAuth();
  if (!a) return true;
  if (!a.currentUser) return false;
  await a.currentUser.reload();
  if (a.currentUser.emailVerified) await a.currentUser.getIdToken(true); // the next API call sees the new state
  return a.currentUser.emailVerified;
}

export async function sendVerification(continueUrl: string) {
  const a = await firebaseAuth();
  if (a?.currentUser) await sendEmailVerification(a.currentUser, { url: continueUrl });
}

export async function signOut() {
  const a = await firebaseAuth();
  if (!a) { localStorage.removeItem(DEV_KEY); return; }
  await fbSignOut(a);
}

/** Maps Firebase error codes to the messages shown on PID7 (decision table DT1). */
export function authMessage(err: unknown): string {
  const code = (err as { code?: string })?.code ?? "";
  const map: Record<string, string> = {
    "auth/invalid-credential": "Incorrect email or password.",
    "auth/wrong-password": "Incorrect email or password.",
    "auth/user-not-found": "Incorrect email or password.",
    "auth/invalid-email": "Enter a valid email address.",
    "auth/email-already-in-use": "An account with this email already exists. Sign in instead.",
    "auth/weak-password": "Password must be at least 6 characters.",
    "auth/missing-password": "Enter your password.",
    "auth/too-many-requests": "Too many attempts. Please wait a minute and try again.",
    "auth/network-request-failed": "Network error. Check your connection and try again.",
  };
  return map[code] ?? (err instanceof Error ? err.message : "Something went wrong. Please try again.");
}
