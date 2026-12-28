import { describe, expect, it } from "vitest";
import { STRINGS } from "./i18n";

/** WG-05: every English text has an Urdu version, with the same shape (lists, groups, functions). */
function shape(v: unknown): unknown {
  if (typeof v === "function") return `fn/${v.length}`;
  if (Array.isArray(v)) return v.map(shape);
  if (v && typeof v === "object") return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, shape(x)]));
  return typeof v;
}

function blanks(v: unknown, path = ""): string[] {
  if (typeof v === "string") return v.trim() ? [] : [path];
  if (v && typeof v === "object") return Object.entries(v).flatMap(([k, x]) => blanks(x, `${path}.${k}`));
  return [];
}

describe("English and Urdu text", () => {
  it("has the same keys in both languages", () => {
    expect(shape(STRINGS.ur)).toEqual(shape(STRINGS.en));
  });
  it("has no empty Urdu text where English has some", () => {
    const allowed = blanks(STRINGS.en);
    expect(blanks(STRINGS.ur).filter((p) => !allowed.includes(p))).toEqual([]);
  });
  it("keeps sizes and numbers in Western digits", () => {
    expect(STRINGS.ur.backWithSize("M")).toContain("M");
    expect(STRINGS.ur.accuracy(3)).toContain("3");
    expect(STRINGS.ur.stepOf(2, 4)).toMatch(/2.*4/);
  });
});
