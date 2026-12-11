import { describe, it, expect } from "vitest";
import { formatMag, formatWhen, placeTr, quakeQueryUrl, quakeSummary } from "./quakes.js";

describe("quakeQueryUrl", () => {
  it("starts 30 days back and sets no endtime, so today is included", () => {
    const url = new URL(quakeQueryUrl(new Date("2026-12-11T10:00:00Z")));
    expect(url.searchParams.get("starttime")).toBe("2026-11-11T10:00:00");
    expect(url.searchParams.has("endtime")).toBe(false);
    expect(url.searchParams.get("orderby")).toBe("time");
    expect(url.searchParams.get("minlongitude")).toBe("26.5");
  });
});

describe("placeTr", () => {
  it("rewrites USGS relative places in Turkish", () => {
    expect(placeTr("12 km SW of Silivri, Turkey")).toBe("Silivri · 12 km GB");
    expect(placeTr("5 km NNE of Gemlik, Türkiye")).toBe("Gemlik · 5 km KKD");
  });
  it("translates named regions and tolerates empty input", () => {
    expect(placeTr("Sea of Marmara")).toBe("Marmara Denizi");
    expect(placeTr(null)).toBe("Marmara");
  });
});

describe("formatting", () => {
  const now = new Date("2026-12-11T15:00:00");
  it("labels today's events and dates older ones", () => {
    expect(formatWhen(new Date("2026-12-11T09:05:00").getTime(), now)).toBe("Bugün 09:05");
    expect(formatWhen(new Date("2026-12-09T22:47:00").getTime(), now)).toBe("09.12 · 22:47");
  });
  it("formats magnitude with a comma", () => {
    expect(formatMag(2.94)).toBe("2,9");
    expect(formatMag(null)).toBe("–");
  });
  it("counts today's events in the summary", () => {
    const f = (iso) => ({ properties: { time: new Date(iso).getTime() } });
    expect(quakeSummary([f("2026-12-11T01:00:00"), f("2026-12-02T01:00:00")], now)).toBe("Bugün 1 · 30 günde 2");
  });
});
