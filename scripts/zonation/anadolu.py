#!/usr/bin/env python3
"""Anadolu yakası yer sarsıntısı bölgelemesi (Şekil 13.5.29, Cilt 2 s.157) -> GeoJSON.

Adımlar
  1. Şekildeki 10 km'lik koordinat ızgarası çizgilerinden piksel<->metre dönüşümü bulunur.
  2. Renk geçişlerinden (Ags/Bgs/Cgs kareleri arası kenarlar) 250 m'lik kare ağının fazı bulunur.
  3. Her karenin merkezi çevresindeki küçük pencere örneklenir, en yakın lejant rengine
     göre oyla sınıflandırılır (çizgi/beyaz/JPEG gürültüsü pikselleri elenir).
  4. Düşük güvenli kareler komşu bilgisiyle çözülür.
  5. Kareler kaynak CRS'te kare olarak kurulur, aynı sınıftakiler birleştirilir,
     köşeler WGS84'e çevrilir -> public/data/yer-sarsintisi-anadolu.geojson
  Ayrıca out/anadolu-cells.csv ve out/anadolu-qa.png üretilir.

Kaynak CRS: ED50 / TM30 (EPSG:2320); gerekçe dosyanın sonundaki notta.
"""
import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from pyproj import Transformer
from shapely.geometry import box, mapping
from shapely.ops import transform as shp_transform, unary_union

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "kaynaklar/anadolu/Anadolu_Yer_Sarsintisi_Sekil_13.5.29_s157_orijinal.jpeg"
OUT_GEOJSON = ROOT / "public/data/yer-sarsintisi-anadolu.geojson"
OUT_DIR = ROOT / "scripts/zonation/out"
OUT_CSV = OUT_DIR / "anadolu-cells.csv"
OUT_QA = OUT_DIR / "anadolu-qa.png"

CELL = 250.0
# Şekil eksenlerinin CRS'i: ED50 / TM30 (EPSG:2320). Gerekçe dosya sonundaki nota bakın.
SOURCE_CRS = "EPSG:2320"
# Elle girilen yaklaşık ızgara çizgisi konumları (piksel); sadece arama başlangıcı.
GRID_X = {410000: 100, 420000: 311, 430000: 522, 440000: 733, 450000: 944}
GRID_Y = {4550000: 70, 4540000: 281, 4530000: 492, 4520000: 703}
# Lejant renkleri (RGB)
LEGEND = {"Ags": (255, 90, 0), "Bgs": (255, 255, 0), "Cgs": (153, 255, 102)}
ZONES = list(LEGEND)
LEG = np.array([LEGEND[z] for z in ZONES], float)
LEGEND_BOX = (35, 590, 185, 725)  # lejant kutusu (x0,y0,x1,y1 piksel)
COLOR_TOL = 60.0  # renk uzaklığı eşiği (RGB öklid)


def subpixel_line(profile, c):
    """Koyu çizginin alt-piksel merkezi (profil beyaz zeminde)."""
    w = 255 - profile[c - 2:c + 3]
    w = np.clip(w - w.min(), 0, None)
    return float((w * np.arange(c - 2, c + 3)).sum() / w.sum())


def fit_axes(gray):
    """Izgara çizgilerinden px = ax + bx*E ve py = ay + by*N (en küçük kareler)."""
    xs, es, ys, ns = [], [], [], []
    for e, c in GRID_X.items():
        # alt çerçeve şeridinde (lejanttan uzak, beyaz) medyan profil
        xs.append(subpixel_line(np.median(gray[724:742], 0), c)); es.append(e)
    for n, r in GRID_Y.items():
        ys.append(subpixel_line(np.median(gray[:, 1040:1075], 1), r)); ns.append(n)
    bx, ax = np.polyfit(es, xs, 1)
    by, ay = np.polyfit(ns, ys, 1)
    return (ax, bx), (ay, by), (xs, ys)


def classify_pixels(rgb):
    d = ((rgb[:, :, None, :] - LEG) ** 2).sum(3)
    return d.argmin(2), np.sqrt(d.min(2))


def fit_phase(k, dist, ax, bx, ay, by):
    """Renk geçişlerinin E,N değerlerinin 250 m'ye göre dairesel ortalaması -> kare kenar fazı."""
    ok = dist < COLOR_TOL
    g = 2
    m = ok[:, g:] & ok[:, :-g] & (k[:, g:] != k[:, :-g])
    px = np.nonzero(m)[1] + g / 2
    E = (px - ax) / bx
    zx = np.exp(2j * np.pi * E / CELL).mean()
    m = ok[g:] & ok[:-g] & (k[g:] != k[:-g])
    py = np.nonzero(m)[0] + g / 2
    N = (py - ay) / by
    zy = np.exp(2j * np.pi * N / CELL).mean()
    phx = (np.angle(zx) / (2 * np.pi) * CELL) % CELL
    phy = (np.angle(zy) / (2 * np.pi) * CELL) % CELL
    return phx, phy, abs(zx), abs(zy)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    img = Image.open(SRC).convert("RGB")
    rgb = np.asarray(img).astype(float)
    H, W = rgb.shape[:2]
    gray = rgb.mean(2)
    (ax, bx), (ay, by), (xl, yl) = fit_axes(gray)
    print(f"x fit: px = {ax:.3f} + {bx:.6f}*E ; y fit: py = {ay:.3f} + {by:.6f}*N  (px/250m = {bx*CELL:.4f})")
    k, dist = classify_pixels(rgb)
    phx, phy, cx, cy = fit_phase(k, dist, ax, bx, ay, by)
    print(f"lattice edge phase: E mod 250 = {phx:.1f} (coh {cx:.2f}), N mod 250 = {phy:.1f} (coh {cy:.2f})")

    def to_px(E, N):
        return ax + bx * E, ay + by * N

    # Kare ağı: kenarlar E = phx + 250*i, N = phy + 250*j (kenar fazı).
    Emin, Emax = (0 - ax) / bx, (W - ax) / bx
    Nmax, Nmin = (0 - ay) / by, (H - ay) / by
    i0, i1 = int(np.floor((Emin - phx) / CELL)), int(np.ceil((Emax - phx) / CELL))
    j0, j1 = int(np.floor((Nmin - phy) / CELL)), int(np.ceil((Nmax - phy) / CELL))

    white = (rgb.min(2) > 215)
    cells = []
    for i in range(i0, i1):
        for j in range(j0, j1):
            E0, N0 = phx + CELL * i, phy + CELL * j
            pcx, pcy = to_px(E0 + CELL / 2, N0 + CELL / 2)
            if not (4 < pcx < W - 4 and 4 < pcy < H - 4):
                continue
            if LEGEND_BOX[0] <= pcx <= LEGEND_BOX[2] and LEGEND_BOX[1] <= pcy <= LEGEND_BOX[3]:
                continue  # lejant kutusu
            cells.append((i, j, E0, N0, pcx, pcy))

    # Piksel penceresi (merkez +-r) oylaması
    def vote(pcx, pcy, r):
        x0, x1 = int(round(pcx - r)), int(round(pcx + r)) + 1
        y0, y1 = int(round(pcy - r)), int(round(pcy + r)) + 1
        kk = k[y0:y1, x0:x1].ravel(); dd = dist[y0:y1, x0:x1].ravel(); ww = white[y0:y1, x0:x1].ravel()
        valid = dd < COLOR_TOL
        cnt = Counter(kk[valid].tolist())
        return cnt, int(valid.sum()), int(ww.sum()), kk.size

    res = {}
    for (i, j, E0, N0, pcx, pcy) in cells:
        cnt, nv, nw, n = vote(pcx, pcy, 1.5)  # ~3x3 piksel (hücre ~5.3 px)
        if nw >= 5 and nv <= 2:
            continue  # beyaz = veri yok
        if nv == 0:
            res[(i, j)] = (None, "nodata"); continue
        top, tc = cnt.most_common(1)[0]
        if tc == nv and nv >= 6:
            res[(i, j)] = (top, "high")
        else:
            res[(i, j)] = (top if tc / nv >= 0.8 and nv >= 4 else None, "mid")

    # Komşu duyarlı çözüm: belirsiz karelerde 5x5 pencere, olmazsa 8 komşu oyu
    n_low = n_resolved = 0
    dropped = []
    final = {}
    for (i, j, E0, N0, pcx, pcy) in cells:
        if (i, j) not in res:
            continue
        z, conf = res[(i, j)]
        if conf == "high":
            final[(i, j)] = (z, "high"); continue
        nb = Counter()
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                if (di or dj) and res.get((i + di, j + dj), (None,))[0] is not None:
                    nb[res[(i + di, j + dj)][0]] += 1
        if conf == "nodata" and sum(nb.values()) < 3:
            continue  # çizgi ile kaplı ama etrafı boş: veri yok sayılır (düşük güvenli sayılmaz)
        n_low += 1
        cnt, nv, nw, n = vote(pcx, pcy, 2.4)
        cand = None
        if nv >= 8:
            top, tc = cnt.most_common(1)[0]
            if tc / nv >= 0.6:
                cand = top
        if cand is None and nb:
            top, tc = nb.most_common(1)[0]
            own = res[(i, j)][0]
            # kendi oyu yoksa/komşuyla uyumluysa ve komşuların çoğu aynı sınıfsa komşu çoğunluğu
            if tc >= 4 and (own is None or own == top) and nw < 5:
                cand = top
        if cand is None:
            dropped.append((i, j))
            continue
        n_resolved += 1
        final[(i, j)] = (cand, "low")

    # Delik doldurma: çözülemeyen kare çoğunlukla sınıflı karelerle çevriliyse
    # (8 komşudan en az 5'i) kendi okuması, yoksa komşu çoğunluğu atanır.
    # Böylece haritanın içinde boşluk kalmaz; bu kareler "filled" işaretlenir.
    n_filled = 0
    changed = True
    while changed:
        changed = False
        for (i, j) in list(dropped):
            nb = Counter(
                final[(i + di, j + dj)][0]
                for di in (-1, 0, 1)
                for dj in (-1, 0, 1)
                if (di or dj) and (i + di, j + dj) in final
            )
            if sum(nb.values()) >= 5:
                own = res[(i, j)][0]
                final[(i, j)] = (own or nb.most_common(1)[0][0], "filled")
                dropped.remove((i, j))
                n_filled += 1
                changed = True
    n_dropped = len(dropped)
    print(
        f"low-confidence cells: {n_low}; resolved: {n_resolved}; "
        f"filled: {n_filled}; dropped: {n_dropped}"
    )

    to_ll = Transformer.from_crs(SOURCE_CRS, "EPSG:4326", always_xy=True)
    by_zone = {z: [] for z in ZONES}
    rows = []
    cellgeom = {}
    for (i, j, E0, N0, pcx, pcy) in cells:
        if (i, j) not in final:
            continue
        z, conf = final[(i, j)]
        zn = ZONES[z]
        xc, yc = E0 + CELL / 2, N0 + CELL / 2
        lon, lat = to_ll.transform(xc, yc)
        rows.append((i, j, round(xc, 1), round(yc, 1), round(lon, 6), round(lat, 6), zn, conf))
        by_zone[zn].append(box(E0, N0, E0 + CELL, N0 + CELL))
        cellgeom[(i, j)] = (E0, N0, zn)
    with open(OUT_CSV, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["col", "row", "x_src", "y_src", "lon", "lat", "zone", "confidence"])
        w.writerows(rows)

    def to_wgs(x, y, z=None):
        lon, lat = to_ll.transform(np.asarray(x), np.asarray(y))
        return (np.round(lon, 6), np.round(lat, 6))

    feats, counts = [], {z: len(by_zone[z]) for z in ["Ags", "Bgs", "Cgs", "Dgs"] if z in by_zone}
    counts.setdefault("Dgs", 0)
    for zn in ZONES:
        if not by_zone[zn]:
            continue
        g = unary_union(by_zone[zn])
        g = shp_transform(to_wgs, g)
        feats.append({"type": "Feature", "properties": {"zone": zn, "side": "anadolu"},
                      "geometry": json.loads(json.dumps(mapping(g)))})
    fc = {"type": "FeatureCollection",
          "metadata": {"side": "anadolu",
                       "source": "İBB Anadolu Yakası Mikrobölgeleme Raporu Cilt 2, Şekil 13.5.29 (s.157), Yer Sarsıntı Tehlikesine göre Bölgeleme",
                       "source_crs": SOURCE_CRS, "cell_size_m": 250, "cell_counts": counts,
                       "generated_by": "scripts/zonation/anadolu.py"},
          "features": feats}
    OUT_GEOJSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_GEOJSON, "w") as f:
        json.dump(fc, f, ensure_ascii=False, separators=(",", ":"))
    tot = sum(counts.values())
    print("cell counts:", counts, {z: f"{100*c/tot:.1f}%" for z, c in counts.items()}, "total", tot)

    # QA görüntüsü: solda orijinal, sağda yeniden çizilen kareler (+ düşük güvenli işaretli)
    qa = Image.new("RGB", (W * 2 + 10, H), "white")
    qa.paste(img, (0, 0))
    dr = ImageDraw.Draw(qa)
    for (i, j), (z, conf) in final.items():
        E0, N0, zn = cellgeom[(i, j)]
        x0, y0 = to_px(E0, N0 + CELL); x1, y1 = to_px(E0 + CELL, N0)
        dr.rectangle([W + 10 + x0, y0, W + 10 + x1 - 1, y1 - 1], fill=LEGEND[zn],
                     outline=(0, 0, 255) if conf == "low" else None)
    for e in GRID_X:
        x, _ = to_px(e, 0); dr.line([W + 10 + x, 0, W + 10 + x, H], fill=(120, 120, 120))
    for n in GRID_Y:
        _, y = to_px(0, n); dr.line([W + 10, y, W * 2 + 10, y], fill=(120, 120, 120))
    qa.save(OUT_QA)


if __name__ == "__main__":
    main()


# NOT - CRS seçimi (ED50/TM30 = EPSG:2320, ITRF96/TM30 = EPSG:5254)
# Rapor Cilt 1 s.58-61 iki sistemi de tanımlar (ED50->ITRF96 farkı ~(-34 m, -186 m)) ama son haritaların hangisinde
# olduğunu söylemez. Kanıt (OSM kıyı çizgisi, Overpass; kare merkezleri WGS84'e çevrilerek):
#  * Adalar (Kınalıada, Burgazada, Heybeliada, Sedef) kare kümesi centroid - OSM ada centroid farkı:
#      EPSG:5254: ortalama (dE,dN) = (+13, +163) m, RMS ~173 m
#      EPSG:2320: ortalama (dE,dN) = (-12, -23) m,  RMS ~65 m
#  * Kıyıya bitişik sınır karelerinde kıyıya medyan uzaklık: 5254 için 109 m, 2320 için 66 m.
# Bu yüzden eksenler ED50/TM30 kabul edilir (kare kenar fazı ~ E:110 m, N:39 m mod 250; kare ağı 250 m'nin
# tam katlarına oturmaz, faz şekilden ölçülür).
