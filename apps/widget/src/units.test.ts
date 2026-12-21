import { describe, expect, it } from "vitest";
import { ftInToCm, heightError, lbToKg, toApi, weightError } from "./units";

describe("Fit Profile boundaries (TID16, TID17)", () => {
  it("accepts the lower and upper boundaries", () => {
    expect(heightError(120)).toBeNull();
    expect(heightError(220)).toBeNull();
    expect(weightError(35)).toBeNull();
    expect(weightError(200)).toBeNull();
  });
  it("rejects values just outside the ranges", () => {
    expect(heightError(119)).not.toBeNull();
    expect(heightError(221)).not.toBeNull();
    expect(weightError(34)).not.toBeNull();
    expect(weightError(201)).not.toBeNull();
  });
  it("rejects 77 lb and accepts 78 lb", () => {
    expect(weightError(lbToKg(77))).not.toBeNull(); // 34.93 kg
    expect(weightError(lbToKg(78))).toBeNull(); // 35.38 kg
  });
  it("converts feet and inches", () => {
    expect(ftInToCm(5, 5)).toBeCloseTo(165.1, 1);
    expect(heightError(ftInToCm(3, 11))).not.toBeNull(); // 119.4 cm
    expect(heightError(ftInToCm(4, 0))).toBeNull(); // 121.9 cm
  });
  it("never rounds a valid value out of range", () => {
    expect(toApi(lbToKg(78), 35, 200)).toBe(35.4);
    expect(toApi(199.98, 35, 200)).toBe(200);
  });
  it("requires a value", () => {
    expect(heightError(null)).toBe("missing");
    expect(weightError(Number.NaN)).toBe("missing");
    expect(heightError(119)).toBe("range");
  });
});
