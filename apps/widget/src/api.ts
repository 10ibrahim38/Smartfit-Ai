/** Calls to the public widget API. Every call carries the publishable key; the browser adds the Origin header. */
export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export function createApi(base: string, key: string) {
  const url = (path: string) => `${base}/v1/widget/${path}?key=${encodeURIComponent(key)}`;
  async function call<T>(path: string, body?: unknown): Promise<T> {
    const res = await fetch(url(path), body === undefined ? {} : {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new ApiError(res.status, typeof data.detail === "string" ? data.detail : "Request failed.");
    return data as T;
  }
  return {
    config: () => call<{ store_name: string; policy_version: string }>("config"),
    consent: (policy_version: string) => call<{ consent_token: string }>("consent", { age_confirmed: true, policy_version }),
    session: (profile: Record<string, unknown>) => call<{ session_id: string }>("sessions", profile),
    recommend: (body: { consent_token: string; session_id: string; chart_id?: string }) =>
      call<Recommendation>("recommendation", body),
  };
}

/** BM-02 result. size is null when the store has no usable size chart (measurements only). */
export type Recommendation = {
  size: string | null;
  confidence: number | null;
  confidence_level: "High" | "Medium" | "Low" | null;
  reason: string;
  alternative_size: string | null;
  alternative_note: string | null;
  fit_preference: "SLIM" | "REGULAR" | "LOOSE";
  chart_name: string | null;
  measurements: { chest_cm: number; waist_cm: number; hip_cm: number; shoulder_cm: number };
  typical_error_cm: number;
  method: string;
};
export type Api = ReturnType<typeof createApi>;
