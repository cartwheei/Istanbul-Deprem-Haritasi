// PGA (peak ground acceleration) and liquefaction hazard constants and pure
// helpers, shared by the map layers, the legend and the info popups.

export const DATA_FILES = {
  pga: { anadolu: "pga-anadolu.geojson", avrupa: "pga-avrupa.geojson" },
  liq: { anadolu: "sivilasma-anadolu.geojson", avrupa: "sivilasma-avrupa.geojson" },
  mahalle: "mahalle-sinirlari.geojson",
};

// [PGA in g, color]: one warm sequential ramp, light to dark, read as
// "stronger shaking". No traffic-light hues; lightness alone carries order.
export const PGA_RAMP = [
  [0.2, "#F6EBC8"],
  [0.4, "#EDC27A"],
  [0.6, "#D98A45"],
  [0.8, "#B0503A"],
  [1.0, "#6B2438"],
];

// Liquefaction uses blues, a hue family the warm PGA ramp never touches, so
// the two hazards stay apart even where they overlap. Darker = higher.
export const LIQ_CLASSES = {
  AL: { label: "Yüksek", color: "#1F4E79" },
  BL: { label: "Orta", color: "#3F7FB6" },
  CL: { label: "Düşük", color: "#8DB9DD" },
};

export const BASEMAPS = {
  sade: { label: "Sade", style: "mapbox://styles/mapbox/dark-v11" },
  sokak: { label: "Sokak", style: "mapbox://styles/mapbox/streets-v12" },
  uydu: { label: "Uydu", style: "mapbox://styles/mapbox/satellite-streets-v12" },
};

// Default analysis-layer transparency (0–100). 40 means 60 % opaque.
export const DEFAULT_TRANSPARENCY = 40;
export const opacityFrom = (transparency) => Math.round(100 - transparency) / 100;

export const pgaFillLayer = {
  id: "pga-fill",
  type: "fill",
  paint: {
    "fill-color": ["interpolate", ["linear"], ["get", "pga_rep"], ...PGA_RAMP.flat()],
    "fill-opacity": opacityFrom(DEFAULT_TRANSPARENCY),
  },
};

const liqColor = ["match", ["get", "liq"], ...Object.entries(LIQ_CLASSES).flatMap(([k, { color }]) => [k, color]), "#8DB9DD"];

export const liqFillLayer = {
  id: "liq-fill",
  type: "fill",
  paint: { "fill-color": liqColor, "fill-opacity": opacityFrom(DEFAULT_TRANSPARENCY) },
};

export const liqLineLayer = {
  id: "liq-line",
  type: "line",
  paint: { "line-color": liqColor, "line-width": 1.2, "line-opacity": 0.95 },
};

// Mahalle polygons cover all of Istanbul; they carry the place name and the
// selection outline. Places without ground data stay uncoloured on purpose.
export const mahalleLineLayer = {
  id: "mahalle-line",
  type: "line",
  minzoom: 10.5,
  paint: { "line-color": "#FFFFFF", "line-opacity": 0.35, "line-width": 0.6 },
};

export const selectionLayers = (key) => {
  const filter = ["==", ["get", "uavt"], key ?? ""];
  return [
    { id: "selection-halo", type: "line", filter, paint: { "line-color": "#FFFFFF", "line-width": 5 } },
    { id: "selection-line", type: "line", filter, paint: { "line-color": "#141414", "line-width": 2 } },
  ];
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
  { from: -Infinity, mmi: "V", label: "Orta" },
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
