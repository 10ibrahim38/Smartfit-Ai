/** Calls to the public widget API. Every call carries the publishable key; the browser adds the Origin header. */
export class ApiError extends Error {
  /** retryAfter: seconds to wait, sent with 429 Too Many Requests (NFR-05). */
  constructor(public status: number, message: string, public retryAfter = 0) {
    super(message);
  }
}

/** lang() is read on every call, so errors come back in the language the shopper has chosen (WG-05). */
export function createApi(base: string, key: string, lang: () => string = () => "en") {
  const url = (path: string) => `${base}/v1/widget/${path}?key=${encodeURIComponent(key)}`;
  async function call<T>(path: string, body?: unknown): Promise<T> {
    const headers: Record<string, string> = { "Accept-Language": lang() };
    const res = await fetch(url(path), body === undefined ? { headers } : body instanceof FormData
      ? { method: "POST", headers, body } // the browser sets the multipart Content-Type
      : { method: "POST", headers: { ...headers, "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new ApiError(res.status, typeof data.detail === "string" ? data.detail : "Request failed.",
        Number(res.headers.get("Retry-After")) || 0);
    }
    return data as T;
  }
  return {
    config: () => call<{ store_name: string; policy_version: string }>("config"),
    consent: (policy_version: string) => call<{ consent_token: string }>("consent", { age_confirmed: true, policy_version }),
    session: (profile: Record<string, unknown>) => call<{ session_id: string }>("sessions", profile),
    recommend: (body: { consent_token: string; session_id: string; chart_id?: string }) =>
      call<Recommendation>("recommendation", body),
    /** WG-06: the shopper's latest measurements in this visit, matched against this page's chart. */
    recommendAgain: (body: { consent_token: string; session_id: string; chart_id?: string }) =>
      call<Recommendation>("recommendation/again", body),
    /** BM-01: the photos are sent once, measured in memory on the server and never stored. */
    recommendFromPhotos: (body: { consent_token: string; session_id: string; chart_id?: string },
      photos: { front: Blob; side?: Blob }) => {
      const form = new FormData();
      Object.entries(body).forEach(([k, v]) => v && form.append(k, v));
      form.append("front", photos.front, "front.jpg");
      if (photos.side) form.append("side", photos.side, "side.jpg");
      return call<Recommendation>("recommendation/photo", form);
    },
    /** WG-07: a child's size from age and height, entered by the parent. No photo; not stored. */
    kidsRecommend: (body: { consent_token: string; age_months: number; height_cm: number; chart_id?: string }) =>
      call<KidsRecommendation>("kids/recommendation", body),
  };
}

export type KidsWords = { reason: string; growth_note?: string | null };
/** WG-07 result. size is null when the store has no kids' size chart. */
export type KidsRecommendation = {
  size: string | null;
  confidence: number | null;
  confidence_level: "High" | "Medium" | "Low" | null;
  reason: string;
  growth_note: string | null;
  chart_name: string | null;
  texts?: Record<"en" | "ur", KidsWords>;
};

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
  method: "no_photo_model" | "photo_front" | "photo_front_side" | "profile_fallback";
  photo_used?: boolean;
  photo_note?: string | null; // why the photo couldn't be used
  /** WG-05: the server's sentences in English and Urdu, so the shopper can switch language without a new request. */
  texts?: Record<"en" | "ur", ResultWords>;
};
export type ResultWords = { reason: string; alternative_note: string | null; photo_note?: string | null };
export type Api = ReturnType<typeof createApi>;
