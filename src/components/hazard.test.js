import { describe, it, expect } from "vitest";
import {
  DATA_FILES,
  LIQ_CLASSES,
  PGA_RAMP,
  findFeatureAt,
  formatPga,
  liqFillLayer,
  noDataLayer,
  liqLineLayer,
  markGroundCoverage,
  opacityFrom,
  pgaFillLayer,
  pgaToIntensity,
} from "./hazard.js";

describe("formatPga", () => {
  it("formats closed ranges with two decimals and an en dash", () => {
    expect(formatPga({ pga_min: 0.5, pga_max: 0.65 })).toBe("0,50–0,65 g");
  });
  it("formats open ranges", () => {
    expect(formatPga({ pga_min: null, pga_max: 0.3 })).toBe("en fazla 0,3 g");
    expect(formatPga({ pga_min: 0.9, pga_max: null })).toBe("en az 0,9 g");
  });
});

describe("pgaToIntensity", () => {
  it("uses the midpoint for closed ranges", () => {
    expect(pgaToIntensity({ pga_min: 0.5, pga_max: 0.65 })).toEqual({
      mmi: "VIII",
      label: "Şiddetli",
      qualifier: "",
    });
    expect(pgaToIntensity({ pga_min: 0.2, pga_max: 0.35 }).mmi).toBe("VII");
  });
  it("adds qualifiers for open ranges", () => {
    expect(pgaToIntensity({ pga_min: null, pga_max: 0.3 })).toMatchObject({
      mmi: "VII",
      qualifier: "veya altı",
    });
    expect(pgaToIntensity({ pga_min: 0.9, pga_max: null })).toMatchObject({
      mmi: "IX",
      qualifier: "veya üstü",
    });
  });
  it("handles the extremes without throwing", () => {
    expect(pgaToIntensity({ pga_min: 1.3, pga_max: null }).mmi).toBe("X+");
    expect(pgaToIntensity({ pga_min: null, pga_max: 0.05 })).toMatchObject({ mmi: "V", label: "Orta" });
  });
});

describe("findFeatureAt", () => {
  const square = [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]];
  const hole = [[4, 4], [6, 4], [6, 6], [4, 6], [4, 4]];
  const fc = {
    features: [
      { properties: { id: "poly" }, geometry: { type: "Polygon", coordinates: [square, hole] } },
      {
        properties: { id: "multi" },
        geometry: {
          type: "MultiPolygon",
          coordinates: [[[[20, 0], [30, 0], [30, 10], [20, 10], [20, 0]]]],
        },
      },
    ],
  };
  it("finds a point inside", () => {
    expect(findFeatureAt([fc], [1, 1])).toEqual({ id: "poly" });
  });
  it("returns null inside a hole and outside", () => {
    expect(findFeatureAt([fc], [5, 5])).toBeNull();
    expect(findFeatureAt([fc], [15, 5])).toBeNull();
  });
  it("supports MultiPolygon", () => {
    expect(findFeatureAt([fc], [25, 5])).toEqual({ id: "multi" });
  });
  it("tolerates empty and undefined collections", () => {
    expect(findFeatureAt([], [1, 1])).toBeNull();
    expect(findFeatureAt([undefined, { features: [] }], [1, 1])).toBeNull();
  });
});

describe("constants", () => {
  it("exposes layer ids and styling", () => {
    expect(pgaFillLayer.id).toBe("pga-fill");
    expect(liqFillLayer.id).toBe("liq-fill");
    expect(noDataLayer.paint["fill-pattern"]).toBe("no-data-hatch");
    expect(liqFillLayer.paint["fill-color"].slice(0, 2)).toEqual(["match", ["get", "liq"]]);
    expect(liqLineLayer.id).toBe("liq-line");
    expect(pgaFillLayer.paint["fill-opacity"]).toBe(0.6);
    expect(pgaFillLayer.paint["fill-color"].slice(0, 3)).toEqual(["interpolate", ["linear"], ["get", "pga_rep"]]);
    expect(PGA_RAMP).toHaveLength(5);
    expect(LIQ_CLASSES.AL).toEqual({ label: "Yüksek", color: "#1F4E79" });
    expect(DATA_FILES.mahalle).toBe("mahalle-senaryo.geojson");
    expect(DATA_FILES.pga.avrupa).toBe("pga-avrupa.geojson");
  });
});

describe("opacityFrom", () => {
  it("turns transparency percent into opacity", () => {
    expect(opacityFrom(40)).toBe(0.6);
    expect(opacityFrom(0)).toBe(1);
    expect(opacityFrom(100)).toBe(0);
  });
});

describe("markGroundCoverage", () => {
  const sq = (x) => [[x, 0], [x + 1, 0], [x + 1, 1], [x, 1], [x, 0]];
  const pga = [{ features: [{ properties: { pga_rep: 0.5 }, geometry: { type: "Polygon", coordinates: [sq(0)] } }] }];
  const mahalle = {
    features: [
      { properties: { uavt: "in" }, geometry: { type: "Polygon", coordinates: [sq(0)] } },
      { properties: { uavt: "out" }, geometry: { type: "MultiPolygon", coordinates: [[sq(5)]] } },
    ],
  };
  it("flags mahalle with and without ground data", () => {
    const out = markGroundCoverage(mahalle, pga).features.map((f) => [f.properties.uavt, f.properties.hasGround]);
    expect(out).toEqual([["in", true], ["out", false]]);
  });
});
