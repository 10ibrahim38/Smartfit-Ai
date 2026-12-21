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

/** WG-07: a child's height and age (entered by the parent). */
export const KID_HEIGHT_CM = { min: 40, max: 180 };

export function kidHeightError(cm: number | null): FieldError {
  if (cm === null || Number.isNaN(cm)) return "missing";
  if (cm < KID_HEIGHT_CM.min || cm > KID_HEIGHT_CM.max) return "range";
  return null;
}

/** Total age in months, or the problem: years are needed (0 for babies); under 18 only; months 0–11. */
export function kidAge(years: number | null, months: number | null): { months: number } | { error: Exclude<FieldError, null> } {
  if (years === null || Number.isNaN(years)) return { error: "missing" };
  const m = months ?? 0;
  if (!Number.isInteger(years) || years < 0 || years > 17 || !Number.isInteger(m) || m < 0 || m > 11) return { error: "range" };
  return { months: years * 12 + m };
}

/** API values keep one decimal and are clamped so a value that passed the check never fails on the server. */
export function toApi(value: number, min: number, max: number): number {
  const r = Math.round(value * 10) / 10;
  return Math.min(max, Math.max(min, r));
}
