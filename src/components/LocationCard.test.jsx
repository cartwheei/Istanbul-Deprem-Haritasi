import { describe, it, expect } from "vitest";
import { renderToString } from "react-dom/server";
import LocationCard from "./LocationCard.jsx";

const strip = (h) => h.replaceAll("<!-- -->", "");
const okStatus = { pga: "ok", liq: "ok", mahalle: "ok" };
const render = (props) =>
  strip(
  renderToString(<LocationCard place={null} pga={null} liq={null} mahalle={null} status={okStatus} {...props} />));

describe("LocationCard", () => {
  it("says there is no ground data without a PGA hit", () => {
    const html = render({});
    expect(html.match(/Bu bölge için zemin verisi yok/g)).toHaveLength(2);
  });
  it("says no liquefaction hazard when PGA hit but no liq", () => {
    const html = render({ pga: { pga_min: 0.5, pga_max: 0.65 } });
    expect(html).toContain("Haritada işaretli sıvılaşma tehlikesi yok (parsel bazlı etüt gerekir)");
    expect(html).toContain("0,50–0,65 g");
  });
  it("shows the felt line with qualifier", () => {
    const html = render({ pga: { pga_min: 0.8, pga_max: null } });
    expect(html).toContain("MMI IX veya üstü");
    expect(html).toContain("yaklaşık hissedilme");
  });
  it("shows dataset error and loading text", () => {
    const html = render({ status: { pga: "error", liq: "loading", mahalle: "error" } });
    expect(html).toContain("Veri yüklenemedi");
    expect(html).toContain("Yükleniyor");
  });
  it("shows dataset state instead of no-data in the liquefaction row when PGA failed", () => {
    const html = render({ status: { pga: "error", liq: "ok", mahalle: "ok" } });
    expect(html).not.toContain("Bu bölge için zemin verisi yok");
    expect(html.match(/Veri yüklenemedi/g)).toHaveLength(2);
    const loading = render({ status: { pga: "loading", liq: "ok", mahalle: "ok" } });
    expect(loading.match(/Yükleniyor/g)).toHaveLength(2);
  });
  it("shows the OSM attribution line only with the mahalle row", () => {
    const mahalle = { mahalle: "X", ilce: "Y" };
    const without = render({});
    expect(without).not.toContain("OpenStreetMap");
    const html = render({ mahalle });
    const a = html.match(/<a [^>]*href="https:\/\/www.openstreetmap.org\/copyright"[^>]*>/)?.[0];
    expect(a).toContain('target="_blank"');
    expect(a).toContain('rel="noreferrer"');
    expect(html).toContain("Mahalle verisi: İBB Açık Veri");
    expect(html.indexOf("İBB Mikrobölgeleme")).toBeLessThan(html.indexOf("Mahalle verisi:"));
  });
  it("renders both links safely", () => {
    const html = render({});
    for (const url of [
      "https://www.turkiye.gov.tr/afet-ve-acil-durum-yonetimi-acil-toplanma-alani-sorgulama",
      "https://www.turkiye.gov.tr/csb-riskli-yapi-tespiti-4609",
    ]) {
      const a = html.match(new RegExp(`<a [^>]*href="${url}"[^>]*>`))?.[0];
      expect(a).toContain('target="_blank"');
      expect(a).toContain('rel="noreferrer"');
    }
  });
});
