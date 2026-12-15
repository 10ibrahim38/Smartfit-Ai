/** Unit conversion and client-side checks for the Fit Profile form (WG-03, decision table DT7). */
export const HEIGHT_CM = { min: 120, max: 220 };
export const WEIGHT_KG = { min: 35, max: 200 };

export const ftInToCm = (ft: number, inch: number) => (ft * 12 + inch) * 2.54;
export const lbToKg = (lb: number) => lb * 0.45359237;

/** Returns an error message, or null when the value is inside the agreed range. */
export function heightError(cm: number | null): string | null {
  if (cm === null || Number.isNaN(cm)) return "Enter your height.";
  if (cm < HEIGHT_CM.min || cm > HEIGHT_CM.max) return `Height must be between ${HEIGHT_CM.min} and ${HEIGHT_CM.max} cm.`;
  return null;
}

export function weightError(kg: number | null): string | null {
  if (kg === null || Number.isNaN(kg)) return "Enter your weight.";
  if (kg < WEIGHT_KG.min || kg > WEIGHT_KG.max) return `Weight must be between ${WEIGHT_KG.min} and ${WEIGHT_KG.max} kg (78–440 lb).`;
  return null;
}

/** API values keep one decimal and are clamped so a value that passed the check never fails on the server. */
export function toApi(value: number, min: number, max: number): number {
  const r = Math.round(value * 10) / 10;
  return Math.min(max, Math.max(min, r));
}
