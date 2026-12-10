// Ground-shaking hazard zonation (İBB microzonation studies), shared by the
// map layer, the legend and the info popups.

export const ZONES = {
  Ags: { color: "#d7191c", label: "Çok yüksek tehlike" },
  Bgs: { color: "#fd8d3c", label: "Yüksek tehlike" },
  Cgs: { color: "#fed976", label: "Orta tehlike" },
  Dgs: { color: "#74c476", label: "Düşük tehlike" },
};

export const ZONATION_SOURCES = {
  anadolu: {
    file: "yer-sarsintisi-anadolu.geojson",
    title: "Anadolu Yakası Mikrobölgeleme (İBB, 2009)",
  },
  avrupa: {
    file: "yer-sarsintisi-avrupa.geojson",
    title: "Avrupa Yakası Güneyi Mikrobölgeleme (İBB, 2007)",
  },
};

export const ZONATION_LAYER_ID = "zonation-fill";

export const zonationFillLayer = {
  id: ZONATION_LAYER_ID,
  type: "fill",
  paint: {
    "fill-color": [
      "match",
      ["get", "zone"],
      ...Object.entries(ZONES).flatMap(([zone, { color }]) => [zone, color]),
      "#cccccc",
    ],
    "fill-opacity": 0.55,
  },
};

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

// Returns { zone, side } for the feature containing [lng, lat], or null.
export function findZone(collections, point) {
  for (const fc of collections) {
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
