// PGA (peak ground acceleration) and liquefaction hazard constants and pure
// helpers, shared by the map layers, the legend and the info popups.

export const DATA_FILES = {
  pga: { anadolu: "pga-anadolu.geojson", avrupa: "pga-avrupa.geojson" },
  liq: { anadolu: "sivilasma-anadolu.geojson", avrupa: "sivilasma-avrupa.geojson" },
  mahalle: "mahalle-senaryo.geojson",
};

// [PGA in g, color]
export const PGA_RAMP = [
  [0.2, "#ffffb2"],
  [0.4, "#fecc5c"],
  [0.6, "#fd8d3c"],
  [0.8, "#f03b20"],
  [1.0, "#bd0026"],
];

export const LIQ_CLASSES = {
  AL: { label: "Yüksek", color: "#08519c" },
  BL: { label: "Orta", color: "#3182bd" },
  CL: { label: "Düşük", color: "#9ecae1" },
};

const liqColorExpr = [
  "match",
  ["get", "liq"],
  ...Object.entries(LIQ_CLASSES).flatMap(([k, { color }]) => [k, color]),
  "#cccccc",
];

export const pgaFillLayer = {
  id: "pga-fill",
  type: "fill",
  paint: {
    "fill-color": ["interpolate", ["linear"], ["get", "pga_rep"], ...PGA_RAMP.flat()],
    "fill-opacity": 0.55,
  },
};

export const liqFillLayer = {
  id: "liq-fill",
  type: "fill",
  paint: { "fill-color": liqColorExpr, "fill-opacity": 0.35 },
};

export const liqLineLayer = {
  id: "liq-line",
  type: "line",
  paint: { "line-color": liqColorExpr, "line-width": 1.2, "line-opacity": 0.9 },
};

const trComma = (n) => String(n).replace(".", ",");

export function formatPga({ pga_min, pga_max }) {
  if (pga_min == null) return `en fazla ${trComma(pga_max)} g`;
  if (pga_max == null) return `en az ${trComma(pga_min)} g`;
  return `${trComma(pga_min.toFixed(2))}–${trComma(pga_max.toFixed(2))} g`;
}

// Felt intensity from PGA (Wald et al. 1999); lower bound of each class in g.
const INTENSITY = [
  { from: 1.24, mmi: "X+", label: "Aşırı şiddetli" },
  { from: 0.65, mmi: "IX", label: "Çok şiddetli" },
  { from: 0.34, mmi: "VIII", label: "Şiddetli" },
  { from: 0.18, mmi: "VII", label: "Çok güçlü" },
  { from: 0.092, mmi: "VI", label: "Güçlü" },
  { from: -Infinity, mmi: "V", label: "Hafif" },
];

export function pgaToIntensity({ pga_min, pga_max }) {
  let value;
  let qualifier = "";
  if (pga_min == null) {
    value = pga_max;
    qualifier = "veya altı";
  } else if (pga_max == null) {
    value = pga_min;
    qualifier = "veya üstü";
  } else {
    value = (pga_min + pga_max) / 2;
  }
  const { mmi, label } = INTENSITY.find((c) => value >= c.from);
  // Below VI the class is open-ended downwards by definition.
  if (mmi === "V" && !qualifier) qualifier = "veya altı";
  return { mmi, label, qualifier };
}

// Ray casting on one ring of [lng, lat] pairs.
function inRing([x, y], ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i];
    const [xj, yj] = ring[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) {
      inside = !inside;
    }
  }
  return inside;
}

function inPolygon(point, rings) {
  return inRing(point, rings[0]) && !rings.slice(1).some((hole) => inRing(point, hole));
}

// Returns the properties of the first feature containing [lng, lat], or null.
export function findFeatureAt(collections, point) {
  for (const fc of collections ?? []) {
    for (const feature of fc?.features ?? []) {
      const { type, coordinates } = feature.geometry;
      const polygons = type === "Polygon" ? [coordinates] : coordinates;
      if (polygons.some((rings) => inPolygon(point, rings))) {
        return feature.properties;
      }
    }
  }
  return null;
}
