// USGS FDSN query and display helpers for the recent-earthquakes strip.

export const QUAKE_WINDOW_DAYS = 30;
// The same box the map is bounded to (Istanbul province and its sea).
export const QUAKE_BBOX = { minlatitude: 40.55, maxlatitude: 41.62, minlongitude: 27.9, maxlongitude: 30.05 };

// No endtime: FDSN then defaults to "now", so today's events are included.
export function quakeQueryUrl(now = new Date()) {
  const start = new Date(now.getTime() - QUAKE_WINDOW_DAYS * 864e5);
  const params = new URLSearchParams({
    format: "geojson",
    starttime: start.toISOString().slice(0, 19),
    orderby: "time",
    limit: "20",
    ...Object.fromEntries(Object.entries(QUAKE_BBOX).map(([k, v]) => [k, String(v)])),
  });
  return `https://earthquake.usgs.gov/fdsnws/event/1/query?${params}`;
}

const DIR = { N: "K", S: "G", E: "D", W: "B" };
const PLACE_TR = [
  [/Sea of Marmara/i, "Marmara Denizi"],
  [/Black Sea/i, "Karadeniz"],
  [/western Turkey/i, "Batı Türkiye"],
  [/northwestern Turkey/i, "Kuzeybatı Türkiye"],
];

// "12 km SW of Silivri, Turkey" -> "Silivri · 12 km GB"
export function placeTr(place) {
  let text = String(place ?? "").replace(/,\s*(Turkey|Türkiye)$/i, "").trim();
  for (const [re, tr] of PLACE_TR) text = text.replace(re, tr);
  const m = text.match(/^(\d+)\s*km\s+([NSEW]{1,3})\s+of\s+(.+)$/i);
  if (m) {
    const dir = m[2].toUpperCase().split("").map((c) => DIR[c] ?? c).join("");
    return `${m[3]} · ${m[1]} km ${dir}`;
  }
  return text || "Marmara";
}

export const isSameDay = (t, now = new Date()) => new Date(t).toDateString() === now.toDateString();
export const formatMag = (mag) => (mag == null ? "–" : mag.toFixed(1).replace(".", ","));
const pad = (n) => String(n).padStart(2, "0");
const hhmm = (t) => { const d = new Date(t); return `${pad(d.getHours())}:${pad(d.getMinutes())}`; };
const ddmm = (t) => { const d = new Date(t); return `${pad(d.getDate())}.${pad(d.getMonth() + 1)}`; };
export const formatWhen = (t, now = new Date()) => (isSameDay(t, now) ? `Bugün ${hhmm(t)}` : `${ddmm(t)} · ${hhmm(t)}`);

export function quakeSummary(features, now = new Date()) {
  const today = features.filter((f) => isSameDay(f.properties.time, now)).length;
  return `Bugün ${today} · ${QUAKE_WINDOW_DAYS} günde ${features.length}`;
}
