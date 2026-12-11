#!/usr/bin/env python3
"""İstanbul mahalle sınırları -> public/data/mahalle-sinirlari.geojson

Çıktı yalnızca sınır, ad ve UAVT kodu taşır (ilce, mahalle, uavt). Uygulama
senaryo rakamlarını göstermediği için onlar dosyaya yazılmaz.

Bağımlılık: shapely (+ standart kütüphane). Test için: pytest.
Çalıştırma:  python -I scripts/mahalle/build_mahalle.py   (depo kökünden)

Girdiler (ilk çalıştırmada indirilir, scripts/mahalle/out/ altında önbelleğe alınır; git dışı):
  - İBB Açık Veri: deprem senaryosu analiz sonuçları (CSV, cp1254, ';'); yalnızca
    resmî mahalle adları ve UAVT kodları için kullanılır
  - OpenStreetMap / Overpass: İstanbul içindeki admin_level 6 (ilçe) ve 8 (mahalle) sınırları
Lisans: çıktı OSM'den türetildiği için ODbL 1.0; adlar ve kodlar İBB Açık Veri Lisansı.
"""
import csv
import json
import sys
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = Path(__file__).resolve().parent / "out"
GEOJSON = ROOT / "public" / "data" / "mahalle-sinirlari.geojson"
UA = "istanbul-deprem-haritasi-build/1.0"

SENARYO_URL = ("https://data.ibb.gov.tr/dataset/c13514d9-86b1-4b83-a9b9-1a15cb5f254c/resource/"
               "9c3ac492-de4b-4245-b418-7ad3df67a193/download/deprem-senaryosu-analiz-sonuclar.csv")
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
OVERPASS_QUERY = (
    '[out:json][timeout:300];'
    'area["name"="İstanbul"]["admin_level"="4"]["boundary"="administrative"]->.a;'
    '(relation["boundary"="administrative"]["admin_level"~"^(6|8)$"](area.a););out geom;'
)

ILCE_ALIAS = {"eyup": "eyupsultan"}
_TR = str.maketrans({"ı": "i", "İ": "i", "ş": "s", "Ş": "s", "ğ": "g", "Ğ": "g",
                     "ü": "u", "Ü": "u", "ö": "o", "Ö": "o", "ç": "c", "Ç": "c"})
_SUFFIXES = (" mahallesi", " mahalle", " mah.", " mah")


def fold_mahalle(s: str) -> str:
    """Türkçe harfleri ASCII'ye indirger, küçük harfe çevirir, 'mahallesi/mah.' ekini atar."""
    s = s.translate(_TR)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = " ".join(s.split())
    for suf in _SUFFIXES:
        if s.endswith(suf):
            s = s[: -len(suf)].strip()
            break
    return s


def normalize_name(s: str) -> str:
    """fold_mahalle + ilçe eş anlamlıları (İBB 'EYÜP' = OSM 'Eyüpsultan')."""
    s = fold_mahalle(s)
    return ILCE_ALIAS.get(s, s)


def _fetch(url, dest, data=None):
    if dest.exists():
        return
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=330) as r:
        dest.write_bytes(r.read())


def read_csv(path):
    text = path.read_bytes().decode("cp1254")
    return list(csv.DictReader(text.splitlines(), delimiter=";"))


def to_int(v):
    v = (v or "").strip().replace(".", "").replace(",", ".")
    return int(round(float(v))) if v else 0


def relation_geometry(rel):
    from shapely.geometry import LineString
    from shapely.ops import polygonize, unary_union
    lines = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]])
             for m in rel.get("members", [])
             if m["type"] == "way" and m.get("role") in ("outer", "") and len(m.get("geometry", [])) > 1]
    polys = list(polygonize(unary_union(lines))) if lines else []
    return unary_union(polys) if polys else None


def round_coords(c):
    if isinstance(c, (list, tuple)) and c and isinstance(c[0], (int, float)):
        return [round(x, 5) for x in c]  # ~1 m; boundaries are simplified to ~5 m
    return [round_coords(x) for x in c]


def main():
    from shapely.geometry import mapping
    from shapely.ops import unary_union
    from shapely.strtree import STRtree

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    _fetch(SENARYO_URL, OUT_DIR / "senaryo.csv")
    _fetch(OVERPASS_URL, OUT_DIR / "osm.json", urllib.parse.urlencode({"data": OVERPASS_QUERY}).encode())

    senaryo = read_csv(OUT_DIR / "senaryo.csv")

    elements = json.loads((OUT_DIR / "osm.json").read_text(encoding="utf-8"))["elements"]
    ilceler = []
    for e in elements:
        if e["tags"].get("admin_level") == "6":
            g = relation_geometry(e)
            if g is not None:
                ilceler.append((normalize_name(e["tags"]["name"]), g))
    ilce_tree = STRtree([g for _, g in ilceler])

    def ilce_of(geom):
        pt = geom.representative_point()
        for i in ilce_tree.query(pt, predicate="intersects"):
            return ilceler[i][0]
        return None

    osm = []  # (ilce_norm, mahalle_fold, geom, name)
    for e in elements:
        if e["tags"].get("admin_level") != "8":
            continue
        g = relation_geometry(e)
        if g is None:
            continue
        osm.append({"ilce": ilce_of(g), "key": fold_mahalle(e["tags"]["name"]),
                    "geom": g, "name": e["tags"]["name"], "used": False})
    by_pair, by_name = {}, {}
    for o in osm:
        by_pair.setdefault((o["ilce"], o["key"]), []).append(o)
        by_name.setdefault(o["key"], []).append(o)

    ilce_geom = dict(ilceler)
    features, unmatched, stats = [], [], {"pair": 0, "name_in_ilce": 0}
    for r in senaryo:
        ilce_n, key = normalize_name(r["ilce_adi"]), fold_mahalle(r["mahalle_adi"])
        cand = by_pair.get((ilce_n, key))
        how = "pair"
        if not cand:
            # yedek: yalnızca mahalle adı; geometrik olarak ilçe içinde olmalı
            cand = [o for o in by_name.get(key, [])
                    if ilce_n in ilce_geom and ilce_geom[ilce_n].buffer(0.002).contains(o["geom"].representative_point())]
            how = "name_in_ilce"
        if not cand:
            unmatched.append([r["ilce_adi"], r["mahalle_adi"], r["mahalle_koy_uavt"]])
            continue
        stats[how] += 1
        for o in cand:
            o["used"] = True
        geom = unary_union([o["geom"] for o in cand]).simplify(0.00005, preserve_topology=True)
        uavt = r["mahalle_koy_uavt"].strip()
        props = {"ilce": r["ilce_adi"].strip(), "mahalle": r["mahalle_adi"].strip(), "uavt": uavt}
        m = mapping(geom)
        features.append({"type": "Feature", "properties": props,
                         "geometry": {"type": m["type"], "coordinates": round_coords(m["coordinates"])}})

    fc = {
        "type": "FeatureCollection",
        "metadata": {
            "title": "İstanbul mahalle sınırları",
            "license": "ODbL 1.0 (https://opendatacommons.org/licenses/odbl/1-0/)",
            "sources": [
                {"name": "Mahalle sınırları: OpenStreetMap (Overpass API)",
                 "attribution": "© OpenStreetMap katkıcıları, ODbL",
                 "url": "https://www.openstreetmap.org/copyright",
                 "license": "ODbL 1.0"},
                {"name": "Mahalle adları ve UAVT kodları: İBB Açık Veri Portalı - Deprem Senaryosu Analiz Sonuçları",
                 "url": "https://data.ibb.gov.tr/dataset/c13514d9-86b1-4b83-a9b9-1a15cb5f254c",
                 "license": "İstanbul Büyükşehir Belediyesi Açık Veri Lisansı"},
            ],
            "notes": "Sınırlar OSM'den İBB mahalle listesine eşlenmiş ve sadeleştirilmiştir (0.00005 derece), koordinatlar 5 basamağa yuvarlanmıştır.",
        },
        "features": features,
    }
    GEOJSON.parent.mkdir(parents=True, exist_ok=True)
    GEOJSON.write_text(json.dumps(fc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    with open(OUT_DIR / "unmatched.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ilce_adi", "mahalle_adi", "uavt"])
        w.writerows(unmatched)

    n = len(senaryo)
    print(f"eşleşen {len(features)}/{n} ({100*len(features)/n:.1f}%)  ayrıntı={stats}  eşleşmeyen={len(unmatched)}")
    print(f"dosya boyutu: {GEOJSON.stat().st_size/1e6:.2f} MB")
    return 0 if len(features) >= 0.95 * n else 1


if __name__ == "__main__":
    sys.exit(main())
