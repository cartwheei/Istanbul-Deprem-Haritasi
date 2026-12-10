// Pure helpers that assemble the location card data from the loaded datasets.
import { findFeatureAt } from "./hazard.js";

export const SOURCE_LINE =
  "İBB Mikrobölgeleme (Anadolu 2009 / Avrupa Güneyi 2007) · 250 m kare · parsel bazlı zemin etüdünün yerini tutmaz";

export const LINKS = {
  assembly:
    "https://www.turkiye.gov.tr/afet-ve-acil-durum-yonetimi-acil-toplanma-alani-sorgulama",
  riskyBuilding: "https://www.turkiye.gov.tr/csb-riskli-yapi-tespiti-4609",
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

const fmt = (n) => Number(n).toLocaleString("tr");

export function scenarioSummary(m) {
  const heavy = (m.agir ?? 0) + (m.cok_agir ?? 0);
  const total = m.bina_sayisi;
  const pct = total > 0 ? ` (%${((heavy / total) * 100).toLocaleString("tr", { maximumFractionDigits: 1 })})` : "";
  return {
    title: `${titleCaseTr(m.mahalle)}, ${titleCaseTr(m.ilce)}`,
    buildings: total > 0 ? `${fmt(heavy)} / ${fmt(total)}${pct}` : fmt(heavy),
    casualties: fmt(m.can_kaybi ?? 0),
    shelter: fmt(m.gecici_barinma ?? 0),
  };
}
