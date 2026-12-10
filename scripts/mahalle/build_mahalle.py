#!/usr/bin/env python3
"""Mahalle bazlı İBB deprem senaryosu (7.5 Mw, gece) -> public/data/mahalle-senaryo.geojson

Bağımlılık: shapely (+ standart kütüphane). Test için: pytest.
Çalıştırma:  python -I scripts/mahalle/build_mahalle.py   (depo kökünden)

Girdiler (ilk çalıştırmada indirilir, scripts/mahalle/out/ altında önbelleğe alınır; git dışı):
  - İBB Açık Veri: deprem senaryosu analiz sonuçları (CSV, cp1254, ';')
  - İBB Açık Veri: 2017 mahalle bazlı bina sayıları (CSV, cp1254, ';')
  - OpenStreetMap / Overpass: İstanbul içindeki admin_level 6 (ilçe) ve 8 (mahalle) sınırları
Lisans: İBB Açık Veri Lisansı; © OpenStreetMap contributors, ODbL.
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
GEOJSON = ROOT / "public" / "data" / "mahalle-senaryo.geojson"
UA = "istanbul-deprem-haritasi-build/1.0"

SENARYO_URL = ("https://data.ibb.gov.tr/dataset/c13514d9-86b1-4b83-a9b9-1a15cb5f254c/resource/"
               "9c3ac492-de4b-4245-b418-7ad3df67a193/download/deprem-senaryosu-analiz-sonuclar.csv")
BINA_URL = ("https://data.ibb.gov.tr/dataset/be3582eb-09d7-42f8-84d3-b3817dc9ab0a/resource/"
            "cef193d5-0bd2-4e8d-8a69-275c50288875/download/2017-yl-mahalle-bazl-bina-saylar.csv")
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
        return [round(x, 6) for x in c]
    return [round_coords(x) for x in c]


def main():
    from shapely.geometry import mapping
    from shapely.ops import unary_union
    from shapely.strtree import STRtree

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    _fetch(SENARYO_URL, OUT_DIR / "senaryo.csv")
    _fetch(BINA_URL, OUT_DIR / "bina.csv")
    _fetch(OVERPASS_URL, OUT_DIR / "osm.json", urllib.parse.urlencode({"data": OVERPASS_QUERY}).encode())

    senaryo = read_csv(OUT_DIR / "senaryo.csv")
    bina = {r["mahalle_uavt"].strip(): r for r in read_csv(OUT_DIR / "bina.csv")}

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
    bina_join = bina_equal = bina_diff = 0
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
        props = {
            "ilce": r["ilce_adi"].strip(), "mahalle": r["mahalle_adi"].strip(), "uavt": uavt,
            "cok_agir": to_int(r["cok_agir_hasarli_bina_sayisi"]),
            "agir": to_int(r["agir_hasarli_bina_sayisi"]),
            "orta": to_int(r["orta_hasarli_bina_sayisi"]),
            "hafif": to_int(r["hafif_hasarli_bina_sayisi"]),
            "can_kaybi": to_int(r["can_kaybi_sayisi"]),
            "agir_yarali": to_int(r["agir_yarali_sayisi"]),
            "hastanede_tedavi": to_int(r["hastanede_tedavi_sayisi"]),
            "hafif_yarali": to_int(r["hafif_yarali_sayisi"]),
            "gecici_barinma": to_int(r["gecici_barinma"]),
        }
        b = bina.get(uavt)
        if b:
            bina_join += 1
            age = to_int(b["1980_oncesi"]) + to_int(b["1980-2000_arasi"]) + to_int(b["2000_sonrasi"])
            floors = to_int(b["1-4 kat_arasi"]) + to_int(b["5-9 kat_arasi"]) + to_int(b["9-19 kat_arasi"])
            bina_equal += age == floors
            bina_diff += age != floors
            props["bina_sayisi"] = age
        m = mapping(geom)
        features.append({"type": "Feature", "properties": props,
                         "geometry": {"type": m["type"], "coordinates": round_coords(m["coordinates"])}})

    fc = {
        "type": "FeatureCollection",
        "metadata": {
            "title": "İstanbul mahalle bazlı deprem senaryosu (7.5 Mw, gece)",
            "sources": [
                {"name": "İBB Açık Veri Portalı - Deprem Senaryosu Analiz Sonuçları",
                 "url": "https://data.ibb.gov.tr/dataset/c13514d9-86b1-4b83-a9b9-1a15cb5f254c",
                 "license": "İstanbul Büyükşehir Belediyesi Açık Veri Lisansı"},
                {"name": "İBB Açık Veri Portalı - 2017 Yılı Mahalle Bazlı Bina Sayıları",
                 "url": "https://data.ibb.gov.tr/dataset/be3582eb-09d7-42f8-84d3-b3817dc9ab0a",
                 "license": "İstanbul Büyükşehir Belediyesi Açık Veri Lisansı"},
                {"name": "Mahalle sınırları: OpenStreetMap (Overpass API)",
                 "attribution": "© OpenStreetMap contributors, ODbL",
                 "url": "https://www.openstreetmap.org/copyright",
                 "license": "ODbL 1.0"},
            ],
            "notes": "bina_sayisi = 1980 öncesi + 1980-2000 + 2000 sonrası (2017). Sınırlar OSM'den eşlenmiş ve sadeleştirilmiştir (0.00005 derece).",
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
    print(f"bina join: {bina_join}/{n}; yaş toplamı==kat toplamı: {bina_equal}, fark: {bina_diff}")
    print(f"dosya boyutu: {GEOJSON.stat().st_size/1e6:.2f} MB")
    return 0 if len(features) >= 0.95 * n else 1


if __name__ == "__main__":
    sys.exit(main())
