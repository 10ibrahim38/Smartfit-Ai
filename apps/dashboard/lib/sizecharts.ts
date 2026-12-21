/** Editor model for the Size Chart page (PC-03): what the merchant types, plus conversion to and from the API. */
import type { ChartType, SizeChart, SizeChartRow, Stretch, Unit } from "./api";

export const RANGE_COLS = ["chest", "waist", "hip", "shoulder"] as const;
export type RangeCol = (typeof RANGE_COLS)[number];
/** Columns the merchant can switch on or off. Kids' charts always have age and height. */
export type Col = RangeCol | "length";
export const OPTIONAL_COLS: Col[] = [...RANGE_COLS, "length"];
export const COL_LABEL: Record<Col | "age" | "height", string> = {
  chest: "Chest", waist: "Waist", hip: "Hip", shoulder: "Shoulder", length: "Length", age: "Age", height: "Height",
};

type Range = { min: string; max: string };
export type DraftRow = { label: string; length: string } & Record<RangeCol | "age" | "height", Range>;
export type Draft = {
  id: string | null;
  name: string;
  chart_type: ChartType;
  unit: Unit;
  fabric_stretch: Stretch;
  ease: string;
  cols: Col[];
  rows: DraftRow[];
};

const CM_PER_INCH = 2.54;
const round1 = (n: number) => Math.round(n * 10) / 10;
/** Inches keep 2 decimals so cm -> inches -> cm gives back the same cm value (stored to 0.1 cm). */
const round2 = (n: number) => Math.round(n * 100) / 100;
const blankRange = (): Range => ({ min: "", max: "" });

export function blankRow(label = ""): DraftRow {
  return { label, length: "", chest: blankRange(), waist: blankRange(), hip: blankRange(), shoulder: blankRange(),
    age: blankRange(), height: blankRange() };
}

export function newDraft(type: ChartType): Draft {
  const labels = type === "ADULT" ? ["XS", "S", "M", "L", "XL", "XXL"] : ["2-3Y", "3-4Y", "4-5Y", "5-6Y"];
  return {
    id: null, name: "", chart_type: type, unit: "CM", fabric_stretch: "LOW", ease: "2",
    cols: type === "ADULT" ? ["chest", "waist", "hip", "length"] : ["chest"],
    rows: labels.map((l) => blankRow(l)),
  };
}

/** Converts a typed value between cm and inches; leaves blanks and non-numbers alone. */
function convert(value: string, to: Unit): string {
  const n = Number(value);
  if (value.trim() === "" || Number.isNaN(n)) return value;
  return String(to === "IN" ? round2(n / CM_PER_INCH) : round1(n * CM_PER_INCH));
}

/** Switching units converts every length already typed, so the chart stays the same. Ages are not lengths. */
export function switchUnit(d: Draft, to: Unit): Draft {
  if (d.unit === to) return d;
  const c = (v: string) => convert(v, to);
  const cr = (r: Range): Range => ({ min: c(r.min), max: c(r.max) });
  return {
    ...d, unit: to, ease: c(d.ease),
    rows: d.rows.map((r) => ({
      ...r, length: c(r.length), chest: cr(r.chest), waist: cr(r.waist), hip: cr(r.hip), shoulder: cr(r.shoulder),
      height: cr(r.height),
    })),
  };
}

const show = (cm: number | null, unit: Unit) => (cm === null ? "" : String(unit === "IN" ? round2(cm / CM_PER_INCH) : cm));

export function fromChart(c: SizeChart): Draft {
  const has = (col: Col) => c.rows.some((r) => (col === "length" ? r.length_cm !== null : r[`${col}_min` as const] !== null));
  return {
    id: c.id, name: c.name, chart_type: c.chart_type, unit: c.unit, fabric_stretch: c.fabric_stretch,
    ease: show(c.ease_cm, c.unit),
    cols: OPTIONAL_COLS.filter(has),
    rows: c.rows.map((r) => {
      const rg = (col: RangeCol | "height"): Range => ({ min: show(r[`${col}_min` as const], c.unit), max: show(r[`${col}_max` as const], c.unit) });
      return {
        label: r.label, length: show(r.length_cm, c.unit),
        chest: rg("chest"), waist: rg("waist"), hip: rg("hip"), shoulder: rg("shoulder"), height: rg("height"),
        age: { min: r.age_min === null ? "" : String(r.age_min), max: r.age_max === null ? "" : String(r.age_max) },
      };
    }),
  };
}

const num = (v: string): number | null => (v.trim() === "" ? null : Number(v));

/** Body for POST/PUT. The server checks the ranges (no gaps or overlaps) and converts inches to cm. */
export function toBody(d: Draft) {
  const kids = d.chart_type === "KIDS";
  return {
    name: d.name.trim(), chart_type: d.chart_type, unit: d.unit, fabric_stretch: d.fabric_stretch,
    ease: num(d.ease) ?? 0,
    rows: d.rows.map((r) => {
      const row: Record<string, string | number | null> = { label: r.label.trim() };
      for (const col of RANGE_COLS) {
        const on = d.cols.includes(col);
        row[`${col}_min`] = on ? num(r[col].min) : null;
        row[`${col}_max`] = on ? num(r[col].max) : null;
      }
      row.length = d.cols.includes("length") ? num(r.length) : null;
      for (const col of ["age", "height"] as const) {
        row[`${col}_min`] = kids ? num(r[col].min) : null;
        row[`${col}_max`] = kids ? num(r[col].max) : null;
      }
      return row;
    }),
  };
}

export const unitLabel = (u: Unit) => (u === "IN" ? "in" : "cm");
