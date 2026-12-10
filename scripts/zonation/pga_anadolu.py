#!/usr/bin/env python3
"""Anadolu PGA (Cilt 2 s.151, Şekil 13.5.23) -> public/data/pga-anadolu.geojson

1. Dikey/yatay 10 km TM30 ızgara çizgilerinden (alt-piksel) başlangıç afini.
2. Lejant renkli piksellerin maskesi ile fit_registration (250 m kare IoU).
3. sample_cells ile sınıflama; düşük güvenli kareler >=5 sınıflı komşunun çoğunluğuyla doldurulur.
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import register as R  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "kaynaklar/anadolu/Anadolu_PGA_Sekil_13.5.23_s151_orijinal.jpeg"
OUT = ROOT / "public/data/pga-anadolu.geojson"
QA = ROOT / "scripts/zonation/out/pga-anadolu-qa.png"

BINS = {  # sınıf: (min, max) g
    "p1": (0.20, 0.35), "p2": (0.35, 0.50), "p3": (0.50, 0.65),
    "p4": (0.65, 0.85), "p5": (0.85, 1.20),
}
# lejant kutusundaki renk örnekleri (merkez piksel), kutu içi koordinatlar
SWATCH = {"p1": (100, 608), "p2": (100, 634), "p3": (100, 660), "p4": (100, 686), "p5": (100, 710)}
LEGEND_BOX = (55, 555, 206, 735)
GRID_X = {420000: 336, 430000: 543, 440000: 750, 450000: 956}
GRID_Y = {4550000: 94, 4540000: 301, 4530000: 508, 4520000: 715}


def _shift_all(m, fn):
    p = np.pad(m, 1, constant_values=fn is np.all)
    return fn([p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx]
               for dy in (-1, 0, 1) for dx in (-1, 0, 1)], axis=0)


def _close(m, n):
    for _ in range(n):
        m = _shift_all(m, np.any)
    for _ in range(n):
        m = _shift_all(m, np.all)
    return m


def line_pos(profile, c):
    w = np.clip(profile[c - 3:c + 4].max() - profile[c - 3:c + 4], 0, None)
    return float((w * np.arange(c - 3, c + 4)).sum() / w.sum())


def init_affine(gray):
    xs = [line_pos(np.median(gray[100:290, :], 0), c) for c in GRID_X.values()]
    ys = [line_pos(np.median(gray[:, 140:330], 1), c) for c in GRID_Y.values()]
    sx, ox = np.polyfit(list(GRID_X), xs, 1)
    sy, oy = np.polyfit(list(GRID_Y), ys, 1)
    return (sx, ox, sy, oy)


def main():
    rgb = np.asarray(Image.open(SRC).convert("RGB"))
    gray = rgb.astype(float).mean(2)
    legend = {k: tuple(int(v) for v in np.median(rgb[y - 3:y + 4, x - 8:x + 9].reshape(-1, 3), 0))
              for k, (x, y) in SWATCH.items()}
    print("legend", legend)
    init = init_affine(gray)
    cells = R.load_cells("anadolu")
    # maske: lejant renklerine yakın pikseller (lejant kutusu hariç)
    leg = np.array([legend[k] for k in BINS], float)
    d = np.sqrt(((rgb[:, :, None, :].astype(float) - leg) ** 2).sum(3)).min(2)
    mask = _close(d < 70, 2)  # grid/kontur çizgilerinin deldiği kareler kapatılır
    x0, y0, x1, y1 = LEGEND_BOX
    mask[y0:y1, x0:x1] = False
    aff, score = R.fit_registration(mask, cells, init)
    print("init", init, "\naffine", aff, "score", round(score, 4))
    assert score >= 0.97, score

    res = R.sample_cells(rgb, cells, aff, legend, tol=70, r=2)
    cls = {k: v[0] for k, v in res.items()}
    conf = {k: v[1] for k, v in res.items()}
    by_rc = {(c.col, c.row): (c.x_src, c.y_src) for c in cells}
    final = {}
    n_hi = n_low = n_unres = 0
    for k, (c, cf) in res.items():
        if c is not None:
            final[k] = (c, cf)
    n_hi = sum(1 for v in final.values() if v[1] == "high")
    n_low_read = sum(1 for v in final.values() if v[1] == "low")
    # komşu doldurma (8-komşuluk, >=5 sınıflı komşu, çoğunluk), iteratif ama sadece 'high/low-read' temelli tek geçiş sonra yineleme
    rc = {(c.col, c.row): (c.x_src, c.y_src) for c in cells}
    inv = {v: k for k, v in rc.items()}
    missing = [k for k in res if k not in final]
    n_filled = 0
    changed = True
    while changed:
        changed = False
        for k in sorted(missing):
            if k in final:
                continue
            col, row = inv[k]
            nb = Counter(final[rc[(col + dc, row + dr)]][0]
                         for dc in (-1, 0, 1) for dr in (-1, 0, 1)
                         if (dc or dr) and (col + dc, row + dr) in rc and rc[(col + dc, row + dr)] in final)
            if sum(nb.values()) >= 5:
                final[k] = (nb.most_common(1)[0][0], "low")
                n_filled += 1
                changed = True
    n_total = len(cells)
    n_cls = len(final)
    print(f"cells {n_total} classified {n_cls} ({100*n_cls/n_total:.2f}%) high {n_hi} low-read {n_low_read} filled {n_filled}")
    assert n_cls / n_total >= 0.98
    cells_cls = {k: v[0] for k, v in final.items()}
    counts = Counter(cells_cls.values())
    meta = {
        "side": "anadolu",
        "source": "İBB Anadolu Yakası Mikrobölgeleme (2009), Cilt 2 s.151, Şekil 13.5.23",
        "source_crs": R.SOURCE_CRS, "cell_size_m": 250,
        "cell_counts": {k: counts.get(k, 0) for k in BINS},
        "generated_by": "scripts/zonation/pga_anadolu.py",
    }

    def props(cls):
        lo, hi = BINS[cls]
        return {"pga_min": lo, "pga_max": hi, "pga_rep": round((lo + hi) / 2, 3)}
    R.write_geojson(OUT, "anadolu", cells_cls, props, meta)
    R.write_qa(QA, rgb, cells_cls, aff, legend)
    print("counts", meta["cell_counts"], "low total", n_low_read + n_filled)


if __name__ == "__main__":
    main()
