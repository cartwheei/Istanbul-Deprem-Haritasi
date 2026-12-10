import { describe, it, expect } from "vitest";
import { datasetStatus, lookupAt, scenarioSummary, titleCaseTr } from "./locationData.js";

const square = (props, [x, y] = [0, 0]) => ({
  type: "FeatureCollection",
  features: [
    {
      type: "Feature",
      properties: props,
      geometry: {
        type: "Polygon",
        coordinates: [[[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1], [x, y]]],
      },
    },
  ],
});
const ok = (fc) => ({ state: "ok", fc });

describe("titleCaseTr", () => {
  it("handles Turkish dotted and dotless i", () => {
    expect(titleCaseTr("KADIKÖY")).toBe("Kadıköy");
    expect(titleCaseTr("CAFERAĞA")).toBe("Caferağa");
    expect(titleCaseTr("İÇERENKÖY")).toBe("İçerenköy");
    expect(titleCaseTr("ÇANKAYA MAH")).toBe("Çankaya Mah");
  });
});

describe("datasetStatus", () => {
  it("prefers a hit, then loading, then error", () => {
    expect(datasetStatus(["error"], {})).toBe("ok");
    expect(datasetStatus(["ok", "loading"], null)).toBe("loading");
    expect(datasetStatus(["ok", "error"], null)).toBe("error");
    expect(datasetStatus(["ok", "ok"], null)).toBe("ok");
  });
});

describe("lookupAt", () => {
  const files = {
    pga: [ok(square({ pga_rep: 0.5 })), ok(square({ pga_rep: 0.9 }, [10, 10]))],
    liq: [ok(square({ liq: "AL" })), { state: "error" }],
    mahalle: [ok(square({ mahalle: "X" }))],
  };
  it("returns hits from every dataset", () => {
    const r = lookupAt([0.5, 0.5], files);
    expect(r.pga.pga_rep).toBe(0.5);
    expect(r.liq.liq).toBe("AL");
    expect(r.mahalle.mahalle).toBe("X");
    expect(r.status).toEqual({ pga: "ok", liq: "ok", mahalle: "ok" });
  });
  it("reports no ground data outside coverage and flags errors", () => {
    const r = lookupAt([5, 5], files);
    expect(r.pga).toBeNull();
    expect(r.status.pga).toBe("ok");
    expect(r.status.liq).toBe("error");
  });
  it("reports loading and ignores failed datasets", () => {
    const r = lookupAt([0.5, 0.5], {
      pga: [{ state: "loading" }],
      liq: [{ state: "error" }],
      mahalle: [{ state: "error" }],
    });
    expect(r.pga).toBeNull();
    expect(r.status).toEqual({ pga: "loading", liq: "error", mahalle: "error" });
  });
});

describe("scenarioSummary", () => {
  it("sums heavy damage and adds a percentage", () => {
    const s = scenarioSummary({
      mahalle: "CAFERAĞA", ilce: "KADIKÖY", agir: 80, cok_agir: 20,
      bina_sayisi: 400, can_kaybi: 12, gecici_barinma: 1234,
    });
    expect(s.title).toBe("Caferağa, Kadıköy");
    expect(s.buildings).toBe("100 / 400 (%25)");
    expect(s.casualties).toBe("12");
    expect(s.shelter).toBe("1.234");
  });
  it("omits the ratio without a building count", () => {
    expect(scenarioSummary({ mahalle: "A", ilce: "B", agir: 3, cok_agir: 0 }).buildings).toBe("3");
  });
});
