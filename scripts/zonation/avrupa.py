#!/usr/bin/env python3
"""Avrupa (Güney) yer sarsıntısı bölgelemesi: rapor şeklinden vektör GeoJSON.

Kaynak şekil : kaynaklar/avrupa/Avrupa_Yer_Sarsintisi_Sekil_8.3.3.3.1_s231_orijinal.png
               (976x630 PNG, her 250 m'lik hücre ince gri çizgilerle çerçevelenmiş)
Çapraz kontrol: kaynaklar/avrupa/Avrupa_Yer_Sarsintisi_Haritasi_Sek_8.1.3.3.jpeg
               (2007 kısa rapor, aynı veri, ızgara çizgisi yok, farklı renkler)

Adımlar
  1. Gri ızgara çizgilerinden piksel kafesi (periyot ~8.4 px = 250 m) bulunur.
  2. Piksel -> ED50 / TM30 (EPSG:2320) dönüşümü: ölçek = 250 m / kafes periyodu,
     öteleme = şekildeki kırmızı proje sınırı çizgisinin, 2007 raporunda metin olarak
     verilen çokgen köşe koordinatlarına en küçük hata ile oturtulmasından.
  3. Her hücrenin iç kısmı (ızgara çizgisi pikselleri hariç) örneklenir, açıklamadaki
     dört renge en yakın renk çoğunluk oylamasıyla seçilir; güven derecesi atanır.
  4. Çapraz kontrol şekli hizalanır, hücre hücre karşılaştırılır; düşük güvenli hücreler
     ikinci şekille çözülür.
  5. Hücreler kaynak CRS'de kare olarak kurulur, sınıfa göre birleştirilir (unary_union),
     köşeler WGS84'e dönüştürülür (always_xy) ve 6 ondalıkla yazılır.

Kıyı doğrulaması (isteğe bağlı): scripts/zonation/out/avrupa-osm-cache.json varsa hücre merkezlerinin
OSM kıyı çizgisi/Küçükçekmece Gölü'ne göre denizde/gölde kalıp kalmadığı sayılır. Önbellek, Overpass'tan
(out geom) natural=coastline yolları + "Küçükçekmece Gölü" ilişkisi, bbox 40.92,28.62,41.10,29.05 ile alınır.

Çalıştırma (depo kökünden):  python -I scripts/zonation/avrupa.py
Bağımlılıklar: numpy, pillow, pyproj, shapely
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from pyproj import Transformer
from shapely.geometry import box, mapping
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[2]
SRC_PNG = ROOT / "kaynaklar/avrupa/Avrupa_Yer_Sarsintisi_Sekil_8.3.3.3.1_s231_orijinal.png"
SRC_JPG = ROOT / "kaynaklar/avrupa/Avrupa_Yer_Sarsintisi_Haritasi_Sek_8.1.3.3.jpeg"
OUT_GEOJSON = ROOT / "public/data/yer-sarsintisi-avrupa.geojson"
OUT_DIR = ROOT / "scripts/zonation/out"
OUT_CSV = OUT_DIR / "avrupa-cells.csv"
OUT_XCHK = OUT_DIR / "avrupa-crosscheck.csv"
OUT_QA = OUT_DIR / "avrupa-qa.png"
OSM_CACHE = OUT_DIR / "avrupa-osm-cache.json"  # isteğe bağlı doğrulama verisi (bkz. validate_osm)

SOURCE_CRS = "EPSG:2320"  # ED50 / TM30 (rapordaki datum: "1950 Avrupa Başlangıç Noktası")
CELL = 250.0
ZONES = ["Ags", "Bgs", "Cgs", "Dgs"]

# 2007 raporu s.6: çalışma alanı çokgeni köşeleri (ED50 / TM30, X doğu, Y kuzey)
POLY = np.array([
    [388598.72, 4547051.31],
    [388430.19, 4535945.17],
    [407375.58, 4535681.75],
    [415860.39, 4541134.16],
    [415892.19, 4543910.66],
    [411720.15, 4546736.56],
])

GRID_RGB = np.array([107, 109, 107])  # hücre çerçeve çizgisi rengi (birincil şekil)
# Açıklama (lejant) kutuları: x aralığı ve y aralığı (birincil şekil, piksel)
LEG_BOX_A = {"Ags": (586, 599, 497, 504), "Bgs": (586, 599, 507, 513),
             "Cgs": (586, 599, 519, 525), "Dgs": (586, 599, 531, 537)}
# Çapraz kontrol şeklinin lejantı (x0,x1,y0,y1)
LEG_BOX_B = {"Ags": (942, 972, 498, 518), "Bgs": (942, 972, 523, 543),
             "Cgs": (942, 972, 548, 568), "Dgs": (942, 972, 573, 593)}


def mode_color(img, bx):
    x0, x1, y0, y1 = bx
    blk = img[y0:y1, x0:x1].reshape(-1, 3)
    vals, cnt = np.unique(blk, axis=0, return_counts=True)
    # gri çizgi pikselini ve beyazı dışla
    order = np.argsort(-cnt)
    for k in order:
        c = vals[k]
        if np.abs(c - GRID_RGB).sum() < 30 or c.min() > 245:
            continue
        return c
    raise RuntimeError("lejant rengi bulunamadı")


# ---------------------------------------------------------------- 1. kafes
def detect_lattice(im):
    """Gri çizgi sütun/satırlarını bulup doğrusal uydurma ile (başlangıç, periyot) verir."""
    g = np.abs(im - GRID_RGB).sum(2) < 12
    redm = (im[:, :, 0] > 230) & (im[:, :, 1] < 40) & (im[:, :, 2] < 40)  # proje sınırı çizgisi çizgiyi örter
    col = g[200:420].sum(0)
    row = g[:, 300:800].sum(1)

    def fit(prof, lo, hi, thr):
        pos = np.array([k for k in range(lo, hi) if prof[k] > thr])
        # ilk tahmin: ortalama aralık ~8.4; bütün çizgileri indeksle, aykırıları at
        idx = np.round((pos - pos[0]) / 8.4).astype(int)
        for _ in range(3):
            a, b = np.polyfit(idx, pos, 1)
            keep = np.abs(pos - (a * idx + b)) < 1.0
            pos, idx = pos[keep], idx[keep]
        a, b = np.polyfit(idx, pos, 1)
        res = pos - (a * idx + b)
        return b, a, res.std(), len(pos)

    x0, px, sx, nx = fit(col, 75, 935, 150)
    y0, py, sy, ny = fit(row, 118, 480, 300)
    # En kuzey satır çizgisi kırmızı proje sınırının altında kalıp eşiği geçemeyebilir:
    # batı kesiminde (x=82..250, kafes tam) bir önceki çizgiyi arayıp kuzeye uzat.
    while True:
        yy = int(round(y0 - py))
        sup = (g | redm)[yy - 1: yy + 2, 82:250].any(0).sum()
        if sup < 100:
            break
        y0 -= py
    # Aynı şekilde güneybatıda (poligon batı kenarı eğik) bir sütun daha batıya taşan hücreler olabilir.
    while True:
        xx = int(round(x0 - px))
        sup = g[380:436, xx - 1: xx + 2].any(1).sum()
        if sup < 30:
            break
        x0 -= px
    return x0, y0, (px + py) / 2, dict(px=px, py=py, sx=sx, sy=sy, nx=nx, ny=ny)


# ---------------------------------------------------------------- 2. georef
def fit_georef(im, pitch, x_line0, y_line0):
    """Kırmızı proje sınırını POLY köşelerine oturtur: piksel -> (X,Y) = (X0+s*px, Y0-s*py)."""
    s = CELL / pitch
    red = (im[:, :, 0] > 230) & (im[:, :, 1] < 40) & (im[:, :, 2] < 40)
    ys, xs = np.nonzero(red)
    m = ys < 460  # lejanttaki "Proje Alanı" çizgisini dışla
    pts = np.c_[xs[m], ys[m]].astype(float)

    def dist(X0, Y0):
        V = np.c_[(POLY[:, 0] - X0) / s, (Y0 - POLY[:, 1]) / s]
        d = np.full(len(pts), 1e9)
        for i in range(len(V)):
            a, b = V[i], V[(i + 1) % len(V)]
            ab = b - a
            t = np.clip(((pts - a) * ab).sum(1) / float(ab @ ab), 0, 1)
            q = a + t[:, None] * ab
            d = np.minimum(d, np.hypot(*(pts - q).T))
        return d

    def score(X0, Y0):
        d = np.sort(dist(X0, Y0))
        return d[: int(0.8 * len(d))].mean()  # kırpılmış ortalama (yollarla örtüşen parçalara dayanıklı)

    # ilk tahmin: köşe-1'in pikseli yaklaşık (78.3, 123.5)
    cx = POLY[0, 0] - 78.3 * s
    cy = POLY[0, 1] + 123.5 * s
    best = (score(cx, cy), cx, cy)
    for step, rng in ((8.0, 240), (2.0, 24), (0.5, 4)):  # kaba -> ince arama
        c0x, c0y = best[1], best[2]
        for X0 in c0x + np.arange(-rng, rng + 1e-9, step):
            for Y0 in c0y + np.arange(-rng, rng + 1e-9, step):
                sc = score(X0, Y0)
                if sc < best[0]:
                    best = (sc, X0, Y0)
    sc, X0, Y0 = best
    d = dist(X0, Y0)
    info = dict(s=s, trimmed_mean_px=sc, median_px=float(np.median(d)),
                median_m=float(np.median(d) * s), p90_m=float(np.percentile(d, 90) * s),
                n_red=len(pts))
    # kafes sol/üst kenarının kaynak koordinatı
    Xw = X0 + s * x_line0
    Yn = Y0 - s * y_line0
    return X0, Y0, s, Xw, Yn, info


# ---------------------------------------------------------------- 3. sınıflandırma
def classify_primary(im, legend, x_line0, y_line0, pitch, ncol, nrow):
    """Her hücre için (sınıf, kapsama oranı, oy saflığı) döndürür."""
    leg = np.array([legend[z] for z in ZONES])
    cls = -np.ones((nrow, ncol), int)
    cover = np.zeros((nrow, ncol))
    purity = np.zeros((nrow, ncol))
    H, W = im.shape[:2]
    for j in range(nrow):
        for i in range(ncol):
            xa = int(round(x_line0 + i * pitch)) + 2
            xb = int(round(x_line0 + (i + 1) * pitch)) - 1
            ya = int(round(y_line0 + j * pitch)) + 2
            yb = int(round(y_line0 + (j + 1) * pitch)) - 1
            if xb >= W or yb >= H or xa >= xb or ya >= yb:
                continue
            # şekil içindeki "Lejant" ve "Not" kutuları veri değildir
            if (xb >= 578 and yb >= 462) or (xb >= 684 and yb >= 434):
                continue
            blk = im[ya:yb, xa:xb].reshape(-1, 3)
            d = np.abs(blk[:, None, :] - leg[None]).sum(2)
            k = d.argmin(1)
            ok = d.min(1) <= 24
            if ok.sum() == 0:
                continue
            cnt = np.bincount(k[ok], minlength=4)
            cls[j, i] = cnt.argmax()
            cover[j, i] = ok.mean()
            purity[j, i] = cnt.max() / ok.sum()
    return cls, cover, purity


# ---------------------------------------------------------------- 4. çapraz kontrol
def class_map(imb, legend_b, tol=60):
    leg = np.array([legend_b[z] for z in ZONES])
    d = np.abs(imb[:, :, None, :] - leg[None, None]).sum(3)
    k = d.argmin(2)
    k[d.min(2) > tol] = -1
    return k


def vote(cm, cx, cy, r=2):
    """(cx,cy) merkezli (2r+1)^2 penceredeki oyla sınıf + saflık + kapsama."""
    n = len(cx)
    out = -np.ones(n, int)
    pur = np.zeros(n)
    cov = np.zeros(n)
    H, W = cm.shape
    for t in range(n):
        x, y = int(round(cx[t])), int(round(cy[t]))
        w = cm[max(0, y - r): y + r + 1, max(0, x - r): x + r + 1]
        w = w[w >= 0] if w.size else w
        tot = (2 * r + 1) ** 2
        if w.size == 0:
            continue
        cnt = np.bincount(w, minlength=4)
        out[t] = cnt.argmax()
        pur[t] = cnt.max() / w.size
        cov[t] = w.size / tot
    return out, pur, cov


def align_crosscheck(cm, J, I, cls):
    """İkinci şeklin kafesini (pitch_b, ox, oy) birincil sınıflarla uyumu en yükseğe çıkararak bulur."""
    H, W = cm.shape

    def agree(q, ox, oy):
        cx = ox + (I + 0.5) * q
        cy = oy + (J + 0.5) * q
        xi = np.clip(np.round(cx).astype(int), 0, W - 1)
        yi = np.clip(np.round(cy).astype(int), 0, H - 1)
        return (cm[yi, xi] == cls[J, I]).mean()

    best = (0, None)
    for q in np.arange(9.55, 9.95, 0.025):
        for ox in np.arange(20, 47, 0.5):
            for oy in np.arange(112, 129, 0.5):
                a = agree(q, ox, oy)
                if a > best[0]:
                    best = (a, (q, ox, oy))
    q, ox, oy = best[1]
    for dq in np.arange(-0.03, 0.0301, 0.005):
        for dx in np.arange(-0.8, 0.81, 0.1):
            for dy in np.arange(-0.8, 0.81, 0.1):
                a = agree(q + dq, ox + dx, oy + dy)
                if a > best[0]:
                    best = (a, (q + dq, ox + dx, oy + dy))
    return best


# ---------------------------------------------------------------- yardımcılar
def validate_osm(Xc, Yc, to_utm):
    """İsteğe bağlı: OSM kıyı çizgisi/göl önbelleği varsa denizde/gölde kalan hücre merkezlerini say."""
    if not OSM_CACHE.exists():
        return None
    from shapely.geometry import Point, Polygon
    osm = json.loads(OSM_CACHE.read_text())
    w84 = Transformer.from_crs(4326, 32635, always_xy=True)
    segs, polys = [], []
    for e in osm["elements"]:
        g = e.get("geometry")
        if e["type"] == "way" and e["tags"].get("natural") == "coastline":
            xy = np.array(w84.transform([q["lon"] for q in g], [q["lat"] for q in g])).T
            segs.append(np.c_[xy[:-1], xy[1:]])
        elif e["type"] == "relation":
            for m in e["members"]:
                if m["role"] == "outer" and "geometry" in m:
                    xy = np.array(w84.transform([q["lon"] for q in m["geometry"]],
                                                [q["lat"] for q in m["geometry"]])).T
                    polys.append(Polygon(xy))
    S = np.vstack(segs)
    a, b = S[:, :2], S[:, 2:]
    ab = b - a
    u = np.array(to_utm.transform(Xc, Yc)).T
    in_sea = 0
    dists = []
    wet = []
    for q in u:
        t = np.clip(((q - a) * ab).sum(1) / (ab * ab).sum(1), 0, 1)
        d = np.hypot(*(q - (a + t[:, None] * ab)).T)
        k = d.argmin()
        cr = ab[k, 0] * (q[1] - a[k, 1]) - ab[k, 1] * (q[0] - a[k, 0])
        if cr < 0:
            in_sea += 1
            wet.append(('sea', len(dists)))
        dists.append(d[k] * (1 if cr >= 0 else -1))
    lake_idx = [n for n, q in enumerate(u) if any(p.contains(Point(q)) for p in polys)]
    wet += [('lake', n) for n in lake_idx]
    return dict(in_sea=in_sea, in_lake=len(lake_idx), n=len(u), coast_dist=np.array(dists), wet=wet)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_GEOJSON.parent.mkdir(parents=True, exist_ok=True)
    im = np.array(Image.open(SRC_PNG).convert("RGB")).astype(int)
    imb = np.array(Image.open(SRC_JPG).convert("RGB")).astype(int)

    legend = {z: mode_color(im, LEG_BOX_A[z]) for z in ZONES}
    legend_b = {z: mode_color(imb, LEG_BOX_B[z]) for z in ZONES}
    print("birincil lejant:", {k: v.tolist() for k, v in legend.items()})
    print("çapraz kontrol lejant:", {k: v.tolist() for k, v in legend_b.items()})

    # 1. kafes
    x_line0, y_line0, pitch, li = detect_lattice(im)
    print(f"kafes: x0={x_line0:.2f} y0={y_line0:.2f} periyot={pitch:.4f}px "
          f"(px={li['px']:.4f}, py={li['py']:.4f}; çizgi sayısı {li['nx']}/{li['ny']}, "
          f"çizgi konum sapması {li['sx']:.2f}/{li['sy']:.2f}px)")

    # 2. georeferans
    X0, Y0, s, Xw, Yn, gi = fit_georef(im, pitch, x_line0, y_line0)
    print(f"georef: s={s:.4f} m/px  X0={X0:.2f} Y0={Y0:.2f}  kafes batı kenarı X={Xw:.2f} kuzey kenarı Y={Yn:.2f}")
    print(f"  kırmızı sınır uyumu: medyan {gi['median_px']:.2f}px = {gi['median_m']:.1f} m, "
          f"p90 {gi['p90_m']:.1f} m (n={gi['n_red']})")
    print(f"  Xw mod 250 = {Xw % 250:.1f}, Yn mod 250 = {Yn % 250:.1f} (250 m'nin tam katı değil)")

    # 3. sınıflandırma
    ncol, nrow = 107, 46
    cls, cover, purity = classify_primary(im, legend, x_line0, y_line0, pitch, ncol, nrow)
    present = cover >= 0.5
    # kısmi örtülü (etiket/yol/kıyı) adaylar: 0.08 <= cover < 0.5, çapraz kontrol ile karar verilir
    partial = (cover >= 0.08) & ~present
    Jp, Ip = np.nonzero(present)

    # 4. çapraz kontrol
    cmb = class_map(imb, legend_b)
    agree_best, (qb, oxb, oyb) = align_crosscheck(cmb, Jp, Ip, cls)
    print(f"çapraz kontrol hizası: periyot={qb:.3f}px ofset=({oxb:.1f},{oyb:.1f}) ön uyum={agree_best:.3%}")
    sb = CELL / qb  # m/px, ikinci şekil

    def b_center(I_, J_):
        return oxb + (np.asarray(I_) + 0.5) * qb, oyb + (np.asarray(J_) + 0.5) * qb

    cxb, cyb = b_center(Ip, Jp)
    clsb, purb, covb = vote(cmb, cxb, cyb, r=2)

    # kısmi hücreler: ikinci şekil temiz okuyorsa dahil et
    Jq, Iq = np.nonzero(partial)
    cxq, cyq = b_center(Iq, Jq)
    clsq, purq, covq = vote(cmb, cxq, cyq, r=2)
    added = []
    for t in range(len(Jq)):
        if clsq[t] >= 0 and purq[t] >= 0.8 and covq[t] >= 0.8:
            added.append((Jq[t], Iq[t], clsq[t]))

    # güven dereceleri ve çözümleme
    final = {}  # (j,i) -> (zone_idx, conf, note)
    notes = []
    for t in range(len(Jp)):
        j, i = Jp[t], Ip[t]
        k = cls[j, i]
        hi = cover[j, i] >= 0.8 and purity[j, i] >= 0.9
        conf = "high" if hi else "medium"
        note = ""
        kb = clsb[t]
        if kb >= 0 and kb != k:
            if hi:
                note = f"disagree xcheck={ZONES[kb]} (kept primary)"
            else:
                # birincil temiz değil: ikincil temizse onu al
                if purb[t] >= 0.9 and covb[t] >= 0.8:
                    k = kb
                    conf = "low"
                    note = f"low-confidence primary; resolved by xcheck={ZONES[kb]}"
                else:
                    conf = "low"
                    note = f"disagree xcheck={ZONES[kb]} (kept primary, both unclear)"
        elif kb < 0 and not hi:
            conf = "low"
            note = "xcheck unreadable"
        final[(j, i)] = (k, conf, note)
    for (j, i, kb) in added:
        final[(j, i)] = (kb, "low", "partly covered in primary; read from xcheck")

    # etiket/simge kutularıyla örtülmüş "delik" hücreler: >=3 komşusu veri olan boş kafes yerleri.
    # Sınıf çapraz kontrol şeklinden okunur; orada da boşsa (göl/deniz) hücre eklenmez.
    n_holes = 0
    for _ in range(2):
        new_cells = {}
        for j in range(-1, nrow + 1):
            for i in range(-1, ncol + 1):
                if (j, i) in final or (j, i) in new_cells:
                    continue
                nb = [final[(j + a, i + b)][0] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))
                      if (j + a, i + b) in final]
                if len(nb) < 3:
                    continue
                cxh, cyh = b_center([i], [j])
                kh, ph, ch = vote(cmb, cxh, cyh, r=1)
                if kh[0] >= 0 and ph[0] >= 0.6:
                    new_cells[(j, i)] = (int(kh[0]), "low", "hole (label/symbol covers primary); read from xcheck")
                # çapraz kontrol de boşsa (beyaz) hücre göl/deniz sayılır, doldurulmaz
        final.update(new_cells)
        n_holes += len(new_cells)
        if not new_cells:
            break

    # 5. sayım
    zone_idx = np.array([v[0] for v in final.values()])
    counts = {z: int((zone_idx == n).sum()) for n, z in enumerate(ZONES)}
    total = sum(counts.values())

    # hücre geometrisi (kaynak CRS)
    fwd = Transformer.from_crs(SOURCE_CRS, "EPSG:4326", always_xy=True)
    to_utm = Transformer.from_crs(SOURCE_CRS, "EPSG:32635", always_xy=True)
    from pyproj.transformer import TransformerGroup
    print("dönüşüm hattı (pyproj en iyi işlem):",
          TransformerGroup(SOURCE_CRS, "EPSG:4326", always_xy=True).transformers[0].description)

    rows_out = []
    squares = {z: [] for z in ZONES}
    keys = sorted(final.keys())
    for (j, i) in keys:
        k, conf, note = final[(j, i)]
        x0 = Xw + CELL * i
        y1 = Yn - CELL * j
        xc, yc = x0 + CELL / 2, y1 - CELL / 2
        lon, lat = fwd.transform(xc, yc)
        rows_out.append([i, j, f"{xc:.2f}", f"{yc:.2f}", f"{lon:.6f}", f"{lat:.6f}", ZONES[k], conf])
        squares[ZONES[k]].append(box(x0, y1 - CELL, x0 + CELL, y1))
    with open(OUT_CSV, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["col", "row", "x_src", "y_src", "lon", "lat", "zone", "confidence"])
        w.writerows(rows_out)

    # çapraz kontrol karşılaştırma dosyası + istatistik
    n_cmp = n_ag = 0
    cm_mat = np.zeros((4, 4), int)
    with open(OUT_XCHK, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["col", "row", "primary_raw", "xcheck", "xcheck_purity", "final", "confidence", "note"])
        for t in range(len(Jp)):
            j, i = Jp[t], Ip[t]
            fk, conf, note = final[(j, i)]
            kb = clsb[t]
            if kb >= 0:
                n_cmp += 1
                n_ag += int(kb == cls[j, i])
                cm_mat[cls[j, i], kb] += 1
            w.writerow([i, j, ZONES[cls[j, i]], ZONES[kb] if kb >= 0 else "", f"{purb[t]:.2f}",
                        ZONES[fk], conf, note])
        for (j, i, kb) in added:
            w.writerow([i, j, "", ZONES[kb], "", ZONES[kb], "low", "added from xcheck"])

    # çapraz kontrolde olup birincilde olmayan hücreler (kafes içinde)
    allJ, allI = np.meshgrid(np.arange(nrow), np.arange(ncol), indexing="ij")
    cxa, cya = b_center(allI.ravel(), allJ.ravel())
    clsa, pura, cova = vote(cmb, cxa, cya, r=2)
    xonly = [(int(jj), int(ii)) for jj, ii, kk, pp, cc in
             zip(allJ.ravel(), allI.ravel(), clsa, pura, cova)
             if kk >= 0 and pp >= 0.8 and cc >= 0.8 and (jj, ii) not in final
             and not (x_line0 + (ii + 1) * pitch >= 578 and y_line0 + (jj + 1) * pitch >= 434)]

    # GeoJSON
    feats = []
    for z in ZONES:
        if not squares[z]:
            continue
        geom = unary_union(squares[z]).simplify(0.01, preserve_topology=True)

        def tr(coords):
            xs, ys = zip(*coords)
            lo, la = fwd.transform(xs, ys)
            return [[round(a, 6), round(b, 6)] for a, b in zip(lo, la)]

        gj = mapping(geom)
        if gj["type"] == "Polygon":
            gj = {"type": "Polygon", "coordinates": [tr(r) for r in gj["coordinates"]]}
        else:
            gj = {"type": "MultiPolygon",
                  "coordinates": [[tr(r) for r in poly] for poly in gj["coordinates"]]}
        feats.append({"type": "Feature", "properties": {"zone": z, "side": "avrupa"}, "geometry": gj})
    fc = {
        "type": "FeatureCollection",
        "metadata": {
            "side": "avrupa",
            "source": ("İBB Avrupa Yakası (Güney) Mikrobölgeleme Raporu, Şekil 8.3.3.3.1 "
                       "(Yer Sarsıntı Tehlikesine dayalı Bölgeleme), s.231; çapraz kontrol: 2007 kısa rapor Şek. 8.1.3.3, s.39"),
            "source_crs": SOURCE_CRS,
            "cell_size_m": 250,
            "cell_counts": counts,
            "generated_by": "scripts/zonation/avrupa.py",
        },
        "features": feats,
    }
    OUT_GEOJSON.write_text(json.dumps(fc, ensure_ascii=False, separators=(",", ":")))

    # QA görseli: sol orijinal, sağ yeniden çizim (şekil ölçeğinde)
    H, W = im.shape[:2]
    pal = {0: (230, 60, 60), 1: (250, 170, 40), 2: (240, 235, 60), 3: (110, 200, 70)}
    redraw = Image.new("RGB", (W, H), (255, 255, 255))
    dr = ImageDraw.Draw(redraw)
    for (j, i), (k, conf, note) in final.items():
        xa = x_line0 + i * pitch
        ya = y_line0 + j * pitch
        dr.rectangle([xa, ya, xa + pitch - 1, ya + pitch - 1], fill=pal[k], outline=(90, 90, 90))
        if conf == "low":
            dr.rectangle([xa + 2, ya + 2, xa + pitch - 3, ya + pitch - 3], outline=(0, 0, 0))
        elif note:
            dr.point([xa + pitch / 2, ya + pitch / 2], fill=(0, 0, 0))
    orig = Image.fromarray(im.astype("uint8"))
    blend = Image.blend(orig, redraw, 0.5)
    qa = Image.new("RGB", (W * 2, H * 2 - 0), (255, 255, 255))
    qa.paste(orig, (0, 0))
    qa.paste(redraw, (W, 0))
    qa.paste(blend, (0, H))
    # sağ alt: farklı olan hücreler (birincil != çapraz kontrol)
    dif = Image.new("RGB", (W, H), (255, 255, 255))
    dd = ImageDraw.Draw(dif)
    for (j, i), (k, conf, note) in final.items():
        xa = x_line0 + i * pitch
        ya = y_line0 + j * pitch
        col = (200, 200, 200)
        if note.startswith("disagree"):
            col = (0, 0, 255)
        elif conf == "low":
            col = (255, 0, 255)
        dd.rectangle([xa, ya, xa + pitch - 1, ya + pitch - 1], fill=col)
    qa.paste(dif, (W, H))
    qa.save(OUT_QA)

    # ---- rapor
    print(f"\nhücre sayısı: {total}  (raporda 2912 'grid', Proje Dışı olanlar dahil olabilir)")
    exp = {"Ags": 9, "Bgs": 56, "Cgs": 22, "Dgs": 13}
    for z in ZONES:
        print(f"  {z}: {counts[z]:5d}  {100 * counts[z] / total:5.1f}%  (lejant {exp[z]}%)")
    print(f"çapraz kontrol: karşılaştırılan {n_cmp}, ham uyum {n_ag} = {n_ag / n_cmp:.2%}")
    print("karışıklık (satır=birincil, sütun=çapraz):\n", cm_mat)
    nd = sum(1 for v in final.values() if v[2].startswith("disagree"))
    nl = sum(1 for v in final.values() if v[1] == "low")
    nres = sum(1 for v in final.values() if "resolved" in v[2])
    print(f"uyuşmayan (birincil tutuldu): {nd}; düşük güven: {nl}; ikinciyle çözülen: {nres}; "
          f"ikinciden eklenen kısmi hücre: {len(added)}; etiket deliği doldurulan: {n_holes}; yalnız çapraz kontrolde görünen: {len(xonly)}")
    print(f"düşük güvenli hücrelerin sınıf dağılımı sonrası toplam: {total}")

    # OSM doğrulama (önbellek varsa)
    Xc = np.array([Xw + CELL * (i + 0.5) for (j, i) in keys])
    Yc = np.array([Yn - CELL * (j + 0.5) for (j, i) in keys])
    v = validate_osm(Xc, Yc, to_utm)
    if v:
        cd = v["coast_dist"]
        print(f"OSM doğrulama: {v['n']} hücre merkezinden denizde {v['in_sea']}, gölde {v['in_lake']}")
        for kind, n in v["wet"]:
            j, i = keys[n]
            print(f"   {kind}: col={i} row={j} zone={ZONES[final[(j, i)][0]]} conf={final[(j, i)][1]} {final[(j, i)][2]}")
    else:
        print("OSM önbelleği yok; kıyı doğrulaması atlandı.")

    print("çıktılar:", OUT_GEOJSON.relative_to(ROOT), f"{OUT_GEOJSON.stat().st_size / 1024:.0f} KB;",
          OUT_CSV.relative_to(ROOT), f"{OUT_CSV.stat().st_size / 1024:.0f} KB;", OUT_QA.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
