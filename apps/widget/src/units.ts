/** Unit conversion and client-side checks for the Fit Profile form (WG-03, decision table DT7). */
export const HEIGHT_CM = { min: 120, max: 220 };
export const WEIGHT_KG = { min: 35, max: 200 };

export const ftInToCm = (ft: number, inch: number) => (ft * 12 + inch) * 2.54;
export const lbToKg = (lb: number) => lb * 0.45359237;

/** "missing" or "range" (shown in the shopper's language, WG-05), or null when the value is inside the agreed range. */
export type FieldError = "missing" | "range" | null;

export function heightError(cm: number | null): FieldError {
  if (cm === null || Number.isNaN(cm)) return "missing";
  if (cm < HEIGHT_CM.min || cm > HEIGHT_CM.max) return "range";
  return null;
}

export function weightError(kg: number | null): FieldError {
  if (kg === null || Number.isNaN(kg)) return "missing";
  if (kg < WEIGHT_KG.min || kg > WEIGHT_KG.max) return "range";
  return null;
}

/** API values keep one decimal and are clamped so a value that passed the check never fails on the server. */
export function toApi(value: number, min: number, max: number): number {
  const r = Math.round(value * 10) / 10;
  return Math.min(max, Math.max(min, r));
}
