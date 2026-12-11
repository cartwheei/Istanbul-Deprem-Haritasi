import { describe, it, expect } from "vitest";
import { renderToString } from "react-dom/server";
import LocationCard from "./LocationCard.jsx";

const strip = (h) => h.replaceAll("<!-- -->", "");
const okStatus = { pga: "ok", liq: "ok", mahalle: "ok" };
const render = (props) =>
  strip(renderToString(<LocationCard place={null} pga={null} liq={null} mahalle={null} status={okStatus} {...props} />));
const pga = { pga_min: 0.5, pga_max: 0.65, side: "anadolu" };
const mahalle = { mahalle: "CAFERAĞA", ilce: "KADIKÖY", uavt: "1" };

describe("LocationCard", () => {
  it("answers with the felt intensity first, then the measured range", () => {
    const html = render({ pga, mahalle });
    expect(html).toContain("Caferağa Mahallesi");
    expect(html).toContain("Kadıköy · Anadolu Yakası");
    expect(html).toContain('<span class="answer-felt">Şiddetli sarsıntı</span>');
    expect(html).toContain("0,50–0,65 g");
    expect(html).toContain("İBB Anadolu Yakası Mikrobölgeleme Raporu (2009)");
  });
  it("says no data never means low hazard", () => {
    const html = render({ mahalle });
    expect(html).toContain("Bu nokta için zemin sarsıntısı verisi bulunmuyor.");
    expect(html).toContain("düşük olacağı anlamına gelmez");
  });
  it("marks unmarked liquefaction as unmarked, not safe", () => {
    expect(render({ pga })).toContain("haritada işaretli değil");
    expect(render({ pga, liq: { liq: "AL" } })).toContain("Yüksek (AL)");
  });
  it("adds the qualifier for open ranges", () => {
    expect(render({ pga: { pga_min: 0.8, pga_max: null, side: "avrupa" } })).toContain("MMI IX veya üstü");
  });
  it("shows loading and error states instead of a false no-data answer", () => {
    expect(render({ status: { pga: "loading", liq: "ok", mahalle: "ok" } })).toContain("Zemin verisi yükleniyor");
    const err = render({ status: { pga: "error", liq: "ok", mahalle: "ok" } });
    expect(err).toContain("Zemin verisi yüklenemedi");
    expect(err).not.toContain("verisi bulunmuyor");
  });
  it("shows no scenario figures or building-risk link", () => {
    const html = render({ pga, mahalle: { ...mahalle, can_kaybi: 12, agir: 3 } });
    expect(html).not.toMatch(/can kaybı|riskli yapı|senaryo/i);
  });
  it("offers the location-based assembly-area query, safely in a new tab", () => {
    expect(render({ pga })).toContain("Konumuma göre toplanma alanı sorgula");
    const a = render({ pga }).match(/<a [^>]*href="https:\/\/www.turkiye.gov.tr\/afet[^"]*"[^>]*>/)?.[0];
    expect(a).toContain('target="_blank"');
    expect(a).toContain('rel="noreferrer"');
  });
});
