"""Avrupa sıvılaşma katmanı: Şekil 8.4.2.6 (ana rapor s.248) -> public/data/sivilasma-avrupa.geojson.

Sayfa görüntüsü 90° saat yönünde döndürülür. Renkli (yarı saydam) hücreler tepe
gölgelendirmesinin üstündedir; sınıf, renk tonuna göre ayrılır. Kayıt maskesi:
renkli hücreler seyrek olduğundan, proje alanını dolduran gölgelendirme bölgesi
(beyaz göl/deniz ve siyah kıyı çizgisi hariç) hücre kümesine kaydedilir.
"""
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import register as R  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "kaynaklar/avrupa/Avrupa_Sivilasma_Sekil_8.4.2.6_s248_sayfa_250dpi.png"
OUT = ROOT / "public/data/sivilasma-avrupa.geojson"
QA = R.OUT_DIR / "liq-avrupa-qa.png"

# Lejant kutularından örneklenen saf renkler (QA için)
LEGEND = {"AL": (234, 9, 22), "BL": (248, 251, 10), "CL": (5, 110, 248)}
MIN_FRAC = 0.5   # hücre merkezi penceresinde sınıf renginin asgari oranı
R_WIN = 5        # (2r+1)^2 pencere, hücre ~19.6 px


def classify_pixels(a):
    """Yarı saydam lejant renklerini tona göre ayır: 0 yok, 1 AL, 2 BL, 3 CL."""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    cls = np.zeros(r.shape, np.uint8)
    cls[(r - g > 50) & (r - b > 50)] = 1
    cls[(r - b > 60) & (g - b > 60) & (abs(r - g) < 45)] = 2
    cls[(b - r > 40) & (b - g > 15)] = 3
    return cls


def _morph(m, op, k):
    for ax in (0, 1):
        o = m.copy()
        for s in range(1, k + 1):
            for d in (s, -s):
                o = op(o, np.roll(m, d, ax))
        m = o
    return m


def registration_mask(a):
    mx = a.max(2)
    m = (mx < 246) & (mx > 45)  # beyaz (göl/deniz/dış) ve siyah (kıyı, çerçeve) hariç
    m[:500] = False; m[:, :455] = False; m[:, 2540:] = False
    m[1300:, 1620:] = False; m[1400:] = False  # lejant ve alt bilgi
    return _morph(_morph(m, np.logical_and, 3), np.logical_or, 3)  # ince çizgileri aç


def main():
    img = Image.open(SRC).convert("RGB").rotate(-90, expand=True)
    a = np.asarray(img).astype(int)
    cells = R.load_cells("avrupa")
    x = np.array([c.x_src for c in cells]); y = np.array([c.y_src for c in cells])

    m = registration_mask(a)
    ys, xs = np.nonzero(m)
    s = (xs.max() - xs.min()) / (x.max() - x.min() + 250)  # px/m, kutu genişliğinden
    init = (s, xs.min() - s * (x.min() - 125), -s, ys.min() + s * (y.max() + 125))
    aff, score = R.fit_registration(m, cells, init)
    print(f"kayıt (gölgelendirme maskesi): affine={tuple(round(float(v), 6) for v in aff)} "
          f"skor={score:.4f} m/px=({1 / aff[0]:.3f},{-1 / aff[2]:.3f})")
    assert score >= 0.95, score

    pc = classify_pixels(a)
    sx, ox, sy, oy = aff
    names = ["AL", "BL", "CL"]
    final = {}
    n_amb = 0
    for c in cells:
        cx = int(round(sx * c.x_src + ox)); cy = int(round(sy * c.y_src + oy))
        win = pc[cy - R_WIN:cy + R_WIN + 1, cx - R_WIN:cx + R_WIN + 1]
        cnt = np.bincount(win.ravel(), minlength=4)[1:] / win.size
        k = int(cnt.argmax())
        if cnt[k] >= MIN_FRAC:
            final[(c.x_src, c.y_src)] = names[k]
        elif cnt.sum() >= MIN_FRAC:
            n_amb += 1
    counts = Counter(final.values())
    print("sınıf sayıları:", {k: counts.get(k, 0) for k in names},
          f"renkli toplam={len(final)}/{len(cells)}; belirsiz (renk karışık)={n_amb}")

    meta = {
        "side": "avrupa",
        "source": "İBB Avrupa Yakası Güneyi Mikrobölgeleme, ana rapor s.248, Şekil 8.4.2.6",
        "source_crs": R.SOURCE_CRS,
        "cell_size_m": 250,
        "cell_counts": {k: counts.get(k, 0) for k in names},
        "generated_by": "scripts/zonation/liq_avrupa.py",
    }
    R.write_geojson(OUT, "avrupa", final, lambda k: {"liq": k}, meta)
    R.write_qa(QA, np.asarray(img), final, aff, LEGEND)
    # QA: yalnızca harita çerçevesine kırp
    q = Image.open(QA).crop((440, 480, 2560, 1400))
    q.save(QA)


if __name__ == "__main__":
    main()
