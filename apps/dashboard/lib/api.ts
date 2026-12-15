"use client";
import { idToken } from "./auth";

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

/** Calls the FastAPI merchant API with the signed-in user's Firebase ID token. */
export async function api<T>(path: string, init: { method?: string; body?: unknown } = {}): Promise<T> {
  const token = await idToken();
  const res = await fetch(path, {
    method: init.method ?? "GET",
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(init.body !== undefined ? { "Content-Type": "application/json" } : {}),
    },
    body: init.body !== undefined ? JSON.stringify(init.body) : undefined,
  });
  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = Array.isArray(data.detail) ? data.detail.map((d: { msg: string }) => d.msg.replace(/^Value error, /, "")).join(" ") : data.detail;
    throw new ApiError(res.status, detail || "Request failed.");
  }
  return data as T;
}

export type Store = { id: string; store_name: string; platform: string; status: string; monthly_quota: number; created_at: string };
export type Overview = { store: Store | null; embed_snippet: string | null; quota_used: number; quota_limit: number; allowed_domains: number; active_keys: number };
export type Key = { id: string; key_type: "LIVE" | "TEST"; key_prefix: string; created_at: string; revoked_at: string | null };
export type Domain = { id: string; origin: string; added_at: string };
export type Merchant = { id: string; business_name: string; email: string; created_at: string };

export const fmtDate = (s: string) => new Date(s).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
