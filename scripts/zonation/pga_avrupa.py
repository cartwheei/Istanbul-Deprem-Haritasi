"""Avrupa PGA katmanı: Şekil 8.3.2.1.7 (ana rapor s.226) -> public/data/pga-avrupa.geojson.

Çapraz kontrol: 2007 raporu s.36 (Şek. 8.1.2.3) ayrı kaydedilip hücre hücre karşılaştırılır.
"""
import csv
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import register as R  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "kaynaklar/avrupa/Avrupa_PGA_Sekil_8.3.2.1.7_s226_orijinal.jpeg"
SRC2 = ROOT / "kaynaklar/avrupa/Avrupa_2007_s36_orijinal.jpeg"
OUT = ROOT / "public/data/pga-avrupa.geojson"
QA = R.OUT_DIR / "pga-avrupa-qa.png"
XCHK = R.OUT_DIR / "pga-avrupa-crosscheck.csv"

# Lejant kutularından örneklenen renkler (RGB), düşükten yükseğe
LEGEND = {
    "<0.3": (114, 255, 223),
    "0.3-0.5": (87, 254, 0),
    "0.5-0.7": (253, 255, 0),
    "0.7-0.9": (253, 171, 1),
    ">=0.9": (254, 0, 2),
}
# sınıf -> (pga_min, pga_max, pga_rep)
BINS = {
    "<0.3": (None, 0.3, 0.25),
    "0.3-0.5": (0.3, 0.5, 0.4),
    "0.5-0.7": (0.5, 0.7, 0.6),
    "0.7-0.9": (0.7, 0.9, 0.8),
    ">=0.9": (0.9, None, 1.0),
}


def _shift_op(m, op, k):
    """(2k+1)^2 pencerede ayrılabilir dilate (logical_or) / erode (logical_and)."""
    for axis in (0, 1):
        out = m.copy()
        for s in range(1, k + 1):
            for sh in (s, -s):
                r = np.roll(m, sh, axis)
                out = op(out, r)
        m = out
    return m


def color_mask(rgb, tol=40, legend_box=None):
    leg = np.array(list(LEGEND.values()), np.float32)
    d = np.sqrt(((rgb[:, :, None, :].astype(np.float32) - leg) ** 2).sum(3)).min(2)
    m = d < tol
    # İlçe sınırı çizgileri (1-2 px) hücrelerin üstüne biner: kapatma (dilate sonra erode)
    m = _shift_op(_shift_op(m, np.logical_or, 2), np.logical_and, 2)
    if legend_box:
        x0, y0 = legend_box
        m[y0:, x0:] = False
    return m


def fit(rgb, cells, legend_box, init_scale_px_m):
    mask = color_mask(rgb, legend_box=legend_box)
    my, mx = np.nonzero(mask)
    x = np.array([c.x_src for c in cells]); y = np.array([c.y_src for c in cells])
    # başlangıç: ölçek çubuğundan piksel/m; kayma: maske ağırlık merkezi ~ hücre kümesi merkezi
    sx, sy = init_scale_px_m, -init_scale_px_m
    init = (sx, mx.mean() - sx * x.mean(), sy, my.mean() - sy * y.mean())
    return R.fit_registration(mask, cells, init) + (init,)


def fill_neighbors(cls, cells):
    """Sınıfsız hücreleri >=5 sınıflı komşunun (8-komşu) çoğunluğuyla doldurur."""
    key = {(c.col, c.row): (c.x_src, c.y_src) for c in cells}
    filled = {}
    for c in cells:
        k = (c.x_src, c.y_src)
        if cls[k] is not None:
            continue
        nb = [cls[key[(c.col + a, c.row + b)]] for a in (-1, 0, 1) for b in (-1, 0, 1)
              if (a or b) and (c.col + a, c.row + b) in key
              and cls[key[(c.col + a, c.row + b)]] is not None]
        if len(nb) >= 5:
            filled[k] = Counter(nb).most_common(1)[0][0]
    return filled


def main():
    cells = R.load_cells("avrupa")
    rgb = np.array(Image.open(SRC).convert("RGB"))
    aff, score, init = fit(rgb, cells, (940, 420), 39.1 / 1000)
    print(f"kayıt: affine={tuple(round(v, 6) for v in aff)} skor={score:.4f} init={tuple(round(v, 4) for v in init)}")
    print(f"piksel/hücre: {abs(aff[0]) * 250:.3f} x {abs(aff[2]) * 250:.3f}")
    assert score >= 0.97, score

    res = R.sample_cells(rgb, cells, aff, LEGEND)
    cls = {k: v[0] for k, v in res.items()}
    conf = {k: v[1] for k, v in res.items()}
    filled = fill_neighbors(cls, cells)
    n_total = len(cells)
    n_read = sum(v is not None for v in cls.values())
    print(f"okunan: {n_read}/{n_total} = {n_read / n_total:.2%}; komşu ile doldurulan: {len(filled)}")
    final = {}
    n_low = 0
    for c in cells:
        k = (c.x_src, c.y_src)
        if cls[k] is not None:
            final[k] = (cls[k], conf[k])
            n_low += conf[k] == "low"
        elif k in filled:
            final[k] = (filled[k], "low")
            n_low += 1
    n_cls = len(final)
    unclassified = n_total - n_cls
    print(f"sınıflı: {n_cls}/{n_total} = {n_cls / n_total:.2%}; sınıfsız: {unclassified}; low: {n_low}")
    assert n_cls / n_total >= 0.98

    counts = Counter(v[0] for v in final.values())
    meta = {
        "side": "avrupa",
        "source": "İBB Avrupa Yakası Güneyi Mikrobölgeleme, ana rapor s.226, Şekil 8.3.2.1.7",
        "source_crs": R.SOURCE_CRS,
        "cell_size_m": 250,
        "cell_counts": {k: counts.get(k, 0) for k in LEGEND},
        "generated_by": "scripts/zonation/pga_avrupa.py",
    }

    def props_for(k):
        lo, hi, rep = BINS[k]
        return {"pga_min": lo, "pga_max": hi, "pga_rep": rep}

    # Bir sınıf bir özellik; GeoJSON sınıf başına birleştirilir.
    R.write_geojson(OUT, "avrupa", final, props_for, meta)
    R.write_qa(QA, rgb, final, aff, LEGEND)
    print("sınıf dağılımı:", dict(meta["cell_counts"]))

    # ---- çapraz kontrol: 2007 şekli
    rgb2 = np.array(Image.open(SRC2).convert("RGB"))
    aff2, score2, init2 = fit(rgb2, cells, (940, 420), 39.1 / 1000 * 1084 / 1087)
    print(f"2007 kayıt: affine={tuple(round(v, 6) for v in aff2)} skor={score2:.4f}")
    res2 = R.sample_cells(rgb2, cells, aff2, LEGEND)
    both = diff = 0
    rows = []
    for c in cells:
        k = (c.x_src, c.y_src)
        a, b = final.get(k, (None,))[0], res2[k][0]
        if a is None or b is None:
            continue
        both += 1
        if a != b:
            diff += 1
            rows.append((c.col, c.row, c.x_src, c.y_src, a, b, final[k][1], res2[k][1]))
    agree = 1 - diff / both
    print(f"çapraz kontrol: {both} ortak hücre, uyuşma {agree:.2%} ({diff} fark)")
    with open(XCHK, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["col", "row", "x_src", "y_src", "main", "xcheck2007", "conf_main", "conf_xcheck"])
        w.writerows(rows)
    assert agree >= 0.97, agree


if __name__ == "__main__":
    main()
