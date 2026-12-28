import { describe, expect, it } from "vitest";
import { clearVisit, loadVisit, saveVisit, VISIT_MS } from "./visit";

function memory(): Storage {
  const m = new Map<string, string>();
  return {
    get length() { return m.size; }, clear: () => m.clear(), key: (i) => [...m.keys()][i] ?? null,
    getItem: (k) => m.get(k) ?? null, setItem: (k, v) => void m.set(k, v), removeItem: (k) => void m.delete(k),
  };
}

describe("visit memory (WG-06)", () => {
  it("keeps the visit per store and forgets it on Start over", () => {
    const s = memory();
    saveVisit("pk_a", { sessionId: "s1", token: "t1", at: 1000 }, s);
    expect(loadVisit("pk_a", 2000, s)).toEqual({ sessionId: "s1", token: "t1", at: 1000 });
    expect(loadVisit("pk_b", 2000, s)).toBeNull();
    clearVisit("pk_a", s);
    expect(loadVisit("pk_a", 2000, s)).toBeNull();
  });

  it("forgets a visit older than the time limit, and damaged notes", () => {
    const s = memory();
    saveVisit("pk_a", { sessionId: "s1", token: "t1", at: 0 }, s);
    expect(loadVisit("pk_a", VISIT_MS, s)).toBeNull();
    expect(s.length).toBe(0);
    s.setItem("smartfit.visit.pk_a", "{not json");
    expect(loadVisit("pk_a", 1, s)).toBeNull();
    s.setItem("smartfit.visit.pk_a", JSON.stringify({ sessionId: 5 }));
    expect(loadVisit("pk_a", 1, s)).toBeNull();
  });

  it("works when storage is unavailable", () => {
    expect(loadVisit("pk_a", 1, null)).toBeNull();
    expect(() => saveVisit("pk_a", { sessionId: "s", token: "t", at: 1 }, null)).not.toThrow();
  });
});
