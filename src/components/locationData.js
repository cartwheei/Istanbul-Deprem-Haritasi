// Pure helpers that assemble the location card data from the loaded datasets.
import { findFeatureAt } from "./hazard.js";

// The study behind each side's PGA layer, cited on the answer card.
export const STUDIES = {
  anadolu: { side: "Anadolu Yakası", title: "İBB Anadolu Yakası Mikrobölgeleme", year: 2009, figure: "Şekil 13.5.23" },
  avrupa: { side: "Avrupa Yakası", title: "İBB Avrupa Yakası Güneyi Mikrobölgeleme", year: 2007, figure: "Şekil 8.3.2.1.7" },
};

export const LINKS = {
  assembly:
    "https://www.turkiye.gov.tr/afet-ve-acil-durum-yonetimi-acil-toplanma-alani-sorgulama",
  ibb: "https://depremzemin.ibb.istanbul/",
};

// "CAFERAĞA" -> "Caferağa", "KÜÇÜKÇEKMECE" -> "Küçükçekmece"; handles dotted/dotless i.
export function titleCaseTr(text) {
  return String(text ?? "")
    .split(/(\s+|-)/)
    .map((part) =>
      /^(\s+|-)$/.test(part) || !part
        ? part
        : part.charAt(0).toLocaleUpperCase("tr") + part.slice(1).toLocaleLowerCase("tr")
    )
    .join("");
}

// Combine per-file states ("ok" | "loading" | "error") into one dataset status
// for a lookup. A hit always counts as ok; otherwise an unfinished or failed
// file means "no hit" cannot be trusted.
export function datasetStatus(states, hit) {
  if (hit) return "ok";
  if (states.includes("loading")) return "loading";
  if (states.includes("error")) return "error";
  return "ok";
}

// files: { pga: [{state, fc}], liq: [...], mahalle: [...] }
export function lookupAt(point, files) {
  const collect = (list) => list.filter((f) => f.state === "ok").map((f) => f.fc);
  const pga = findFeatureAt(collect(files.pga), point);
  const liq = findFeatureAt(collect(files.liq), point);
  const mahalle = findFeatureAt(collect(files.mahalle), point);
  return {
    pga,
    liq,
    mahalle,
    status: {
      pga: datasetStatus(files.pga.map((f) => f.state), pga),
      liq: datasetStatus(files.liq.map((f) => f.state), liq),
      mahalle: datasetStatus(files.mahalle.map((f) => f.state), mahalle),
    },
  };
}
