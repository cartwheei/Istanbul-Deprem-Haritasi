#!/usr/bin/env python3
"""Anadolu sıvılaşma (Cilt 2 s.123, Şekil 13.4.10) -> public/data/sivilasma-anadolu.geojson

Sayfa 90° saat yönünde döndürülür. Harita TM30 eksenli (meridyenler yakınsama kadar eğik),
yani eksenlere hizalı bir afin yeterlidir (dönme yok).
Kayıt:
  1. 40°55'K paralelinin 8 graticule artısı (beyaz denizde silik "+") şablonla bulunur,
     lon/lat -> EPSG:2320 çevrilip (sx, ox, sy=-sx, oy) başlangıç afini kurulur.
  2. Renkli (AL/BL/CL) piksel maskesi: renk tonu (HSV) ile (gölgelenmiş/nehirle örtülü kareler de
     yakalansın diye), 3x3 açma ile ince çizgiler (kırmızı proje sınırı, yol) elenir.
  3. Renkli kareler seyrek olduğundan IoU için tüm 8743 hücre kullanılamaz: hücre merkezlerinde
     örneklenen renkli oranın karesi toplamı (kare ağına hizalanma) graticule başlangıcı çevresinde
     taranıp koordinat inişiyle ince ayarlanır; sonra renkli oranı >=0.7 olan alt küme S üzerinde
     fit_registration (IoU) ile son ayar ve skor alınır (skor S üzerindedir).
  4. Hücre çekirdeğinde (7x7) açılmış maskedeki baskın sınıf yazılır. PL=0 (renksiz) yazılmaz.
"""
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw
from PIL import Image
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).parent))
import register as R  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "kaynaklar/anadolu/Anadolu_Sivilasma_Sekil_13.4.10_s123_sayfa_250dpi.png"
OUT = ROOT / "public/data/sivilasma-anadolu.geojson"
QA = ROOT / "scripts/zonation/out/liq-anadolu-qa.png"
# lejant kutuları (döndürülmüş görüntüde piksel); renkler kutulardan örneklenir
SWATCH = {"AL": (2189, 397), "BL": (2189, 420), "CL": (2189, 444)}
EXCLUDE = (2100, 330, 2680, 620)  # lejant (x0,y0,x1,y1)
# graticule artıları: 40°55'K, lon 28°55'..29°30' (5' aralık); yaklaşık piksel konumları
CROSSES = [(404, 1126), (686, 1128), (969, 1131), (1252, 1131), (1534, 1136), (1817, 1139),
           (2100, 1142), (2382, 1144)]
CELL = R.CELL
SAT_MIN = 0.22
AL_OPEN = 5  # kırmızı çekirdek açma boyutu (çizgi 2-3 px, dolu kare >=6 px)
DOM = 0.6
TOL = 90  # kareler bulanık (çekirdek ~(235,60,80)); lejant renginden RGB uzaklığı eşiği
MIN_PIX = 8  # 7x7=49 pikselin ~%25'i
REPORT = {"AL": 358, "BL": 374, "CL": 183}


def cross_init(gray):
    dark = 255 - gray
    ah = sw(np.pad(dark, ((0, 0), (7, 7))), 15, axis=1).mean(2)
    av = sw(np.pad(dark, ((7, 7), (0, 0))), 15, axis=0).mean(2)
    sh = lambda a, dy, dx: np.roll(np.roll(a, dy, 0), dx, 1)
    resp = np.minimum(ah - 0.5 * (sh(ah, 4, 0) + sh(ah, -4, 0)), av - 0.5 * (sh(av, 0, 4) + sh(av, 0, -4)))
    tr = Transformer.from_crs("EPSG:4326", "EPSG:2320", always_xy=True)
    P, C = [], []
    for i, (x, y) in enumerate(CROSSES):
        w = resp[y - 8:y + 9, x - 8:x + 9]
        k = np.unravel_index(w.argmax(), w.shape)
        x, y = x - 8 + k[1], y - 8 + k[0]
        w = resp[y - 4:y + 5, x - 4:x + 5].clip(0)
        yy, xx = np.mgrid[y - 4:y + 5, x - 4:x + 5]
        P.append(((w * xx).sum() / w.sum(), (w * yy).sum() / w.sum()))
        C.append(tr.transform(28 + 55 / 60 + 5 / 60 * i, 40 + 55 / 60))
    P, C = np.array(P), np.array(C)
    sx, ox = np.polyfit(C[:, 0], P[:, 0], 1)
    res = P[:, 0] - (sx * C[:, 0] + ox)
    ok = np.abs(res) < 2.5
    sx, ox = np.polyfit(C[ok, 0], P[ok, 0], 1)
    oy = (P[ok, 1] + sx * C[ok, 1]).mean()
    return (sx, ox, -sx, oy), int(ok.sum())


def hue_class(rgb):
    """Soluk/gölgelenmiş kareleri de yakalamak için renk tonu (HSV) ile sınıf: (indeks, maske).
    Sıra: AL kırmızı, BL sarı, CL yeşil. Gri tepe gölgesi doygunluğu düşük, dere camgöbeği ton dışı."""
    f = rgb.astype(float) / 255
    mx, mn = f.max(2), f.min(2)
    c = mx - mn
    sat = np.where(mx > 0, c / np.maximum(mx, 1e-9), 0)
    r_, g_, b_ = f[..., 0], f[..., 1], f[..., 2]
    hue = np.zeros_like(mx)
    cc = np.maximum(c, 1e-9)
    hue = np.where(mx == r_, ((g_ - b_) / cc) % 6, np.where(mx == g_, (b_ - r_) / cc + 2, (r_ - g_) / cc + 4)) * 60
    ok = (sat >= SAT_MIN) & (mx >= 0.3)
    k = np.full(mx.shape, -1)
    k[ok & (sat >= 0.5) & ((hue < 15) | (hue >= 345))] = 0
    k[ok & (hue >= 42) & (hue < 70)] = 1
    k[ok & (hue >= 85) & (hue < 150)] = 2
    river = (sat >= 0.2) & (hue >= 150) & (hue <= 200) & (mx >= 0.3)
    return np.where(k < 0, 0, k), k >= 0, river


def open_k(m, k):
    """kxk kare ile açma (k çift olabilir)."""
    H, W = m.shape
    e = np.pad(m, ((0, k - 1), (0, k - 1)))
    er = np.all([e[dy:dy + H, dx:dx + W] for dy in range(k) for dx in range(k)], axis=0)
    p = np.pad(er, ((k - 1, 0), (k - 1, 0)))
    return np.any([p[dy:dy + H, dx:dx + W] for dy in range(k) for dx in range(k)], axis=0)


def morph(m, k, fn):
    p = k // 2
    pad = np.pad(m, p, constant_values=(fn is np.all))
    return fn(sw(pad, (k, k)).reshape(m.shape + (k * k,)), axis=2)


def integral(mask_b):
    return np.pad(mask_b.astype(np.int32).cumsum(0).cumsum(1), ((1, 0), (1, 0)))


def window_frac(ii, pts_x, pts_y, r):
    """Her nokta çevresindeki (2r+1)^2 penceredeki True oranı (integral görüntüden)."""
    x0, x1 = pts_x - r, pts_x + r + 1
    y0, y1 = pts_y - r, pts_y + r + 1
    H, W = ii.shape[0] - 1, ii.shape[1] - 1
    ok = (x0 >= 0) & (y0 >= 0) & (x1 <= W) & (y1 <= H)
    x0, x1 = np.clip(x0, 0, W), np.clip(x1, 0, W)
    y0, y1 = np.clip(y0, 0, H), np.clip(y1, 0, H)
    s = ii[y1, x1] - ii[y0, x1] - ii[y1, x0] + ii[y0, x0]
    return np.where(ok, s / (2 * r + 1) ** 2, 0.0)


def main():
    img = Image.open(SRC).convert("RGB").rotate(-90, expand=True)
    rgb = np.asarray(img)
    gray = rgb.astype(float).mean(2)
    legend = {k: tuple(int(v) for v in np.median(rgb[y - 3:y + 4, x - 10:x + 11].reshape(-1, 3), 0))
              for k, (x, y) in SWATCH.items()}
    print("legend", legend)
    init, ncross = cross_init(gray)
    print("graticule init", [round(float(v), 5) for v in init], "crosses used", ncross)

    names = list(legend)
    leg = np.array([legend[n] for n in names], float)
    dall = np.sqrt(((rgb[:, :, None, :].astype(float) - leg) ** 2).sum(3))
    d = dall
    kidx_h, near, river = hue_class(rgb)
    near &= ~morph(river, 3, np.any)  # dere kenarı yeşilimsi pikselleri sınıf sayılmasın
    x0, y0, x1, y1 = EXCLUDE
    near[y0:y1, x0:x1] = False
    near[:, :330] = False  # sol çerçeve dışı
    near[1700:] = False
    # açma: ince çizgileri (kırmızı proje sınırı, yol, nehir kenarı) ele
    mask = morph(morph(near, 3, np.all), 3, np.any)
    ii = integral(mask)

    cells = R.load_cells("anadolu")
    x = np.array([c.x_src for c in cells]); y = np.array([c.y_src for c in cells])
    sx0, ox0, sy0, oy0 = init
    xc, yc = x.mean(), y.mean()

    def center_px(aff, xs, ys):
        return np.rint(aff[0] * xs + aff[1]).astype(int), np.rint(aff[2] * ys + aff[3]).astype(int)

    # Kayıt: renkli piksel oranı (3x3 yumuşatılmış) hücre merkezlerinde bilinear örneklenir;
    # sum(oran^2) hücre ızgarasına hizalandıkça artar. Graticule başlangıcı etrafında kaba tarama
    # (kayma +-6 px, ölçek +-%1) + koordinat inişi. Skor (IoU) aşağıda fit_registration ile alınır.
    nf = sw(np.pad(near.astype(float), 1), (3, 3)).mean((2, 3))

    def bil(F, qx, qy):
        x0_ = np.floor(qx).astype(int); y0_ = np.floor(qy).astype(int)
        fx, fy = qx - x0_, qy - y0_
        o = 0
        for ddx, wx in ((0, 1 - fx), (1, fx)):
            for ddy, wy in ((0, 1 - fy), (1, fy)):
                o = o + wx * wy * F[np.clip(y0_ + ddy, 0, F.shape[0] - 1), np.clip(x0_ + ddx, 0, F.shape[1] - 1)]
        return o

    def to_aff(p_):
        sx_, sy_, dx_, dy_ = p_
        return (sx_, sx0 * xc + ox0 + dx_ - sx_ * xc, sy_, sy0 * yc + oy0 + dy_ - sy_ * yc)

    def obj(p_):
        a_ = to_aff(p_)
        return float((bil(nf, a_[0] * x + a_[1], a_[2] * y + a_[3]) ** 2).sum())

    best_p, best_v = None, -1.0
    for rx in np.arange(-0.01, 0.0101, 0.0025):
        for ry in np.arange(-0.01, 0.0101, 0.0025):
            for dx_ in np.arange(-6, 6.1, 1.0):
                for dy_ in np.arange(-6, 6.1, 1.0):
                    p_ = (sx0 * (1 + rx), sy0 * (1 + ry), dx_, dy_)
                    v_ = obj(p_)
                    if v_ > best_v:
                        best_p, best_v = p_, v_
    cur = list(best_p)
    steps = [2e-5, 2e-5, 0.5, 0.5]
    while steps[2] > 0.02:
        improved = True
        while improved:
            improved = False
            for i_ in range(4):
                for sg in (1, -1):
                    q_ = list(cur); q_[i_] += sg * steps[i_]
                    w_ = obj(q_)
                    if w_ > best_v + 1e-9:
                        cur, best_v, improved = q_, w_, True
        steps = [st / 2 for st in steps]
    best = to_aff(cur)
    print("coarse/fine objective", round(best_v, 1), "shift", [round(float(v), 3) for v in cur[2:]])
    print("lattice fit", [round(float(v), 5) for v in best], "init", [round(float(v), 5) for v in init])

    px, py = center_px(best, x, y)
    cov = window_frac(ii, px, py, 1)
    S = [c for c, f in zip(cells, cov) if f >= 0.7]
    aff, score = R.fit_registration(mask, S, best)
    print("S cells", len(S), "affine", [round(float(v), 5) for v in aff], "score", round(score, 4))
    assert score >= 0.95, score

    # sınıflama: hücre çekirdeği (7x7) içinde AÇILMIŞ maskedeki (ince çizgiler elenmiş) baskın
    # sınıf piksel sayısı; nehir/yol/etiket kareyi kısmen örtse de kalan çekirdekten okunur.
    px, py = center_px(aff, x, y)
    r = 3
    kidx = kidx_h
    # AL için katı çekirdek: ince kırmızı proje sınırı (2-3 px) 5x5 açmada yok olur, dolu kare
    # (~7x7) kalır. Sınıflama bu maske ile yapılır; böylece sınır çizgisi AL sayılmaz.
    al = kidx == 0
    al_core = open_k(mask & al, AL_OPEN)
    mask_cls = (mask & ~al) | al_core
    n_al_line = int(((mask & al) & ~al_core).sum())
    print("AL pixels removed as thin line:", n_al_line, "of", int((mask & al).sum()))
    cells_cls, conf_cnt = {}, Counter()
    for c, cx, cy in zip(cells, px, py):
        if cx - r < 0 or cy - r < 0 or cx + r + 1 > rgb.shape[1] or cy + r + 1 > rgb.shape[0]:
            continue
        win_m = mask_cls[cy - r:cy + r + 1, cx - r:cx + r + 1]
        if win_m.sum() < MIN_PIX:
            continue
        cnt = np.bincount(kidx[cy - r:cy + r + 1, cx - r:cx + r + 1][win_m], minlength=3)
        top = int(cnt.argmax())
        if cnt[top] >= MIN_PIX and cnt[top] >= DOM * win_m.sum():
            cells_cls[(c.x_src, c.y_src)] = names[top]
            conf_cnt["high" if cnt[top] >= 30 else "low"] += 1
    # Dere altında kalıp ince görünen AL kareleri: 4x4 çekirdekte AL baskın ve 4-komşusu zaten AL
    # olan hücreler eklenir (izole çizgi kırıkları katı 5x5 çekirdek olmadan eklenmez).
    n_al_core = sum(1 for v in cells_cls.values() if v == "AL")
    al4 = open_k(mask & al, 4)
    mask4 = (mask & ~al) | al4
    pos = {(c.col, c.row): (c, cx, cy) for c, cx, cy in zip(cells, px, py)}
    # Kenar hücreleri (kıyı/dış sınır): 8-komşudan biri hücre kümesi dışında. Orada kare kıyıda kesilir ve
    # kırmızı proje çizgisi biner; katı çekirdek yerine "iç kara pikselleri" okunur: beyaz/deniz, hücre
    # kümesi anahattına <=3 px, dere, siyah çizgi/etiket pikselleri dışlanır; kırmızı payı >=%50 ve >=8 piksel -> AL.
    foot = np.zeros(mask.shape, bool)
    for cx_, cy_ in zip(px, py):
        if 5 <= cx_ < rgb.shape[1] - 5 and 5 <= cy_ < rgb.shape[0] - 5:
            foot[cy_ - 5:cy_ + 5, cx_ - 5:cx_ + 5] = True
    inner = foot.copy()
    for _ in range(3):
        inner = morph(inner, 3, np.all)
    land = ~(rgb.min(2) > 235) & ~(rgb.max(2) < 90) & ~morph(river, 3, np.any) & inner
    red_raw = (kidx == 0) & near
    n_before_edge = sum(1 for v in cells_cls.values() if v == "AL")
    edge_al = set()
    for (col, row), (c, cx_, cy_) in pos.items():
        key = (c.x_src, c.y_src)
        if key in cells_cls or cx_ - r < 0 or cy_ - r < 0 or cx_ + r + 1 > rgb.shape[1] or cy_ + r + 1 > rgb.shape[0]:
            continue
        if all((col + dc, row + dr) in pos for dc in (-1, 0, 1) for dr in (-1, 0, 1)):
            continue
        # sadece kıyı kenarı: 11x11 komşulukta >=%10 beyaz/deniz (iç kesimdeki proje sınırı hariç)
        if (rgb.min(2) > 235)[cy_ - 5:cy_ + 6, cx_ - 5:cx_ + 6].mean() < 0.10:
            continue
        # adalar/çıplak proje çizgisi: yalnızca zaten katı çekirdekli bir AL komşusu (8-komşu) olan kenar hücreleri
        if not any(cells_cls.get((pos[(col + dc, row + dr)][0].x_src, pos[(col + dc, row + dr)][0].y_src)) == "AL"
                   and (pos[(col + dc, row + dr)][0].x_src, pos[(col + dc, row + dr)][0].y_src) not in edge_al
                   for dc in (-1, 0, 1) for dr in (-1, 0, 1) if (dc or dr) and (col + dc, row + dr) in pos):
            continue
        wl = land[cy_ - r:cy_ + r + 1, cx_ - r:cx_ + r + 1]
        if wl.sum() < 8:
            continue
        share = (red_raw[cy_ - r:cy_ + r + 1, cx_ - r:cx_ + r + 1] & wl).sum() / wl.sum()
        if share >= 0.5:
            cells_cls[key] = "AL"; edge_al.add(key); conf_cnt["low"] += 1
    print("AL coastal edge cells recovered:", len(edge_al), "(AL before edge rule:", n_before_edge, ")")
    grown = True
    while grown:
        grown = False
        for (col, row), (c, cx, cy) in pos.items():
            key = (c.x_src, c.y_src)
            if key in cells_cls or cx - r < 0 or cy - r < 0 or cx + r + 1 > rgb.shape[1] or cy + r + 1 > rgb.shape[0]:
                continue
            if not any(cells_cls.get((pos[n][0].x_src, pos[n][0].y_src)) == "AL"
                       for n in ((col + 1, row), (col - 1, row), (col, row + 1), (col, row - 1)) if n in pos):
                continue
            win_m = mask4[cy - r:cy + r + 1, cx - r:cx + r + 1]
            cnt = np.bincount(kidx[cy - r:cy + r + 1, cx - r:cx + r + 1][win_m], minlength=3)
            if cnt[0] >= MIN_PIX and cnt[0] >= DOM * win_m.sum() and cnt.argmax() == 0:
                cells_cls[key] = "AL"; conf_cnt["low"] += 1; grown = True
    print("AL from 5x5 cores:", n_al_core, "after neighbour growth:", sum(1 for v in cells_cls.values() if v == "AL"))
    counts = Counter(cells_cls.values())
    print("counts", {k: counts[k] for k in names}, "report", REPORT, "confidence", dict(conf_cnt))
    for k in names:
        print(f"  {k}: {counts[k]} vs {REPORT[k]} ({100*(counts[k]-REPORT[k])/REPORT[k]:+.1f}%)")

    import csv
    with open(R.OUT_DIR / "liq-anadolu-cells.csv", "w", newline="", encoding="utf-8") as f_:
        w_ = csv.writer(f_); w_.writerow(["x_src", "y_src", "liq", "cx", "cy"])
        for c, cx, cy in zip(cells, px, py):
            v_ = cells_cls.get((c.x_src, c.y_src))
            if v_:
                w_.writerow([c.x_src, c.y_src, v_, int(cx), int(cy)])
    meta = {
        "side": "anadolu",
        "source": "İBB Anadolu Yakası Mikrobölgeleme (2009), Cilt 2 s.123, Şekil 13.4.10",
        "source_crs": R.SOURCE_CRS, "cell_size_m": 250,
        "cell_counts": {k: counts.get(k, 0) for k in names},
        "generated_by": "scripts/zonation/liq_anadolu.py",
    }
    R.write_geojson(OUT, "anadolu", cells_cls, lambda cls: {"liq": cls}, meta)
    # QA: haritanın ilgili parçası, hücre kutuları
    R.write_qa(QA, rgb, cells_cls, aff, legend)


if __name__ == "__main__":
    main()
