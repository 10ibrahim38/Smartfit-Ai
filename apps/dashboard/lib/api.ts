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
export type KeyStatus = "active" | "expiring" | "expired" | "revoked";
export type Key = {
  id: string; key_type: "LIVE" | "TEST"; key_prefix: string; created_at: string; revoked_at: string | null;
  expires_at: string | null; status: KeyStatus; // AM-07
};
export type Domain = { id: string; origin: string; added_at: string };
export type Merchant = { id: string; business_name: string; email: string; created_at: string };
/** AM-06: who is signed in — the store owner or a merchandiser (size charts only). */
export type Role = "OWNER" | "MERCHANDISER";
export type Me = { email: string; role: Role; business_name: string; store: Store | null };
export type Invite = { id: string; email: string; role: Role; created_at: string; expires_at: string; status: "pending" | "expired" };
export type Member = { id: string; email: string; role: Role; added_at: string };
export const homeFor = (me: Me) => (me.role === "OWNER" ? "/dashboard/" : "/dashboard/size-charts/");

export type ChartType = "ADULT" | "KIDS";
export type Unit = "CM" | "IN";
export type Stretch = "NONE" | "LOW" | "HIGH";
/** Lengths in cm; kids' ages in years. */
export type SizeChartRow = {
  label: string;
  chest_min: number | null; chest_max: number | null;
  waist_min: number | null; waist_max: number | null;
  hip_min: number | null; hip_max: number | null;
  shoulder_min: number | null; shoulder_max: number | null;
  length_cm: number | null;
  age_min: number | null; age_max: number | null;
  height_min: number | null; height_max: number | null;
};
export type SizeChart = {
  id: string; name: string; chart_type: ChartType; unit: Unit; fabric_stretch: Stretch; ease_cm: number;
  rows: SizeChartRow[]; created_at: string; updated_at: string;
};

export const fmtDate = (s: string) => new Date(s).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
export const fmtDateTime = (s: string) => new Date(s).toLocaleString("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
