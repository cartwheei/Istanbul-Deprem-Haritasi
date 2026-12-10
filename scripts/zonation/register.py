"""Rapor şekillerini EPSG:2320 hücre kümesine kaydeden ortak kütüphane.

  load_cells        out/<yaka>-cells.csv hücre merkezlerini okur
  fit_registration  maske ile hücre merkezleri arasında afin (piksel = s*x + o) bulur
  sample_cells      her hücre merkezi çevresinde lejant rengi oylaması
  write_geojson     sınıf başına birleştirilmiş WGS84 GeoJSON
  write_qa          kontrol amaçlı bindirme PNG'si

Düz modül: göreli import yok; çağıran betik bu klasörü sys.path'e ekler.
"""
import csv
import json
from collections import Counter, namedtuple
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from pyproj import Transformer
from shapely.geometry import box, mapping
from shapely.ops import transform as shp_transform, unary_union

OUT_DIR = Path(__file__).resolve().parent / "out"
CELL = 250.0
SOURCE_CRS = "EPSG:2320"
SIDES = {"anadolu": "anadolu.py", "avrupa": "avrupa.py"}

Cell = namedtuple("Cell", "col row x_src y_src")
# Affine = (sx, ox, sy, oy): px = sx*x_src + ox, py = sy*y_src + oy


def load_cells(side):
    if side not in SIDES:
        raise ValueError(f"bilinmeyen yaka {side!r}; beklenen: {sorted(SIDES)}")
    path = OUT_DIR / f"{side}-cells.csv"
    if not path.exists():
        raise FileNotFoundError(
            f"{path} yok; önce `python -I scripts/zonation/{SIDES[side]}` çalıştırın")
    with open(path, newline="", encoding="utf-8") as f:
        return [Cell(int(r["col"]), int(r["row"]), float(r["x_src"]), float(r["y_src"]))
                for r in csv.DictReader(f)]


def _xy(cells):
    return (np.array([c.x_src for c in cells], float),
            np.array([c.y_src for c in cells], float))


def _hits(mask, px, py):
    """Piksel koordinatları maskede True olan noktaların bool dizisi (dışarısı False)."""
    h, w = mask.shape
    ix = np.rint(px).astype(int)
    iy = np.rint(py).astype(int)
    ok = (ix >= 0) & (ix < w) & (iy >= 0) & (iy < h)
    out = np.zeros(px.shape, bool)
    out[ok] = mask[iy[ok], ix[ok]]
    return out


def _bilinear(field, px, py):
    """field[y, x] üzerinde bilinear örnekleme; dışarısı 0."""
    h, w = field.shape
    x0 = np.floor(px).astype(int)
    y0 = np.floor(py).astype(int)
    fx, fy = px - x0, py - y0
    out = np.zeros(px.shape)
    for dx, wx in ((0, 1 - fx), (1, fx)):
        for dy, wy in ((0, 1 - fy), (1, fy)):
            xi, yi = x0 + dx, y0 + dy
            ok = (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
            out[ok] += (wx * wy)[ok] * field[yi[ok], xi[ok]]
    return out


def fit_registration(mask, cells, init):
    """`init` etrafında kaba ızgara (ölçek ±%5, kayma ±20 px) + desen araması ile afin bulur.

    `init` hücre kümesinin merkezi için ~±20 px doğru olmalıdır (ölçek hatası
    kümenin merkezi etrafında düşünülür). Dönüş: (affine, skor); skor =
    hücre merkezlerinin maskeye düşme oranı.

    Arama hedefi maske ile hücre ayak izi (250 m kareler) arasındaki IoU'dur.
    Ayak izi, doluluk ızgarasının bilinear örneklenip keskinleştirilmesiyle
    düzgün (piksel kuantizasyonundan bağımsız) tutulur. IoU hem ölçeği küçültmeyi
    hem büyütmeyi cezalandırır; sadece merkez isabeti dolu blokta belirsizdir.
    """
    mask = np.asarray(mask, bool)
    x, y = _xy(cells)
    xc, yc = x.mean(), y.mean()
    sx0, ox0, sy0, oy0 = init
    pcx, pcy = sx0 * xc + ox0, sy0 * yc + oy0
    cell_px = CELL * min(abs(sx0), abs(sy0))
    edge = max(1.0, cell_px / 3)  # kenar keskinliği (bilinear eğim çarpanı)

    my, mx = np.nonzero(mask)
    n_mask = len(mx)
    mxy = (mx.astype(float), my.astype(float))

    def subsample(n):
        """Sabit tohumlu rastgele alt örneklem (satır adımı sütun örüntüsü yaratır)."""
        if n_mask <= n:
            return mxy
        pick = np.sort(np.random.default_rng(0).choice(n_mask, n, replace=False))
        return mxy[0][pick], mxy[1][pick]

    coarse_pts, fine_pts = subsample(6000), subsample(60000)
    x_min, y_min = x.min(), y.min()
    gi = np.rint((x - x_min) / CELL).astype(int)
    gj = np.rint((y - y_min) / CELL).astype(int)
    occ = np.zeros((gj.max() + 1, gi.max() + 1))
    occ[gj, gi] = 1.0  # [j, i]

    def params(a, b, dx, dy):
        sx, sy = sx0 * (1 + a), sy0 * (1 + b)
        return sx, pcx + dx - sx * xc, sy, pcy + dy - sy * yc

    def objective(p, pts):
        sx, ox, sy, oy = p
        if n_mask == 0:
            return 0.0
        px_, py_ = pts
        cx, cy = (px_ - ox) / sx, (py_ - oy) / sy
        w = _bilinear(occ, (cx - x_min) / CELL, (cy - y_min) / CELL)
        foot = np.clip((w - 0.5) * edge + 0.5, 0.0, 1.0)
        inter = foot.sum() * n_mask / len(px_)
        area = len(x) * CELL * CELL * abs(sx * sy)
        return inter / (n_mask + area - inter)

    # Kaba tarama, sonra koordinat-desen araması (adım yarılanır).
    best, best_v = None, -1.0
    for a in np.arange(-0.05, 0.0501, 0.01):
        for b in np.arange(-0.05, 0.0501, 0.01):
            for dx in range(-20, 21, 3):
                for dy in range(-20, 21, 3):
                    v = objective(params(a, b, dx, dy), coarse_pts)
                    if v > best_v:
                        best, best_v = (a, b, dx, dy), v

    cur = list(best)
    best_v = objective(params(*cur), fine_pts)
    steps = [0.005, 0.005, 1.5, 1.5]
    while steps[2] > 0.02:
        improved = True
        while improved:
            improved = False
            for i in range(4):
                for sgn in (1, -1):
                    cand = list(cur)
                    cand[i] += sgn * steps[i]
                    v = objective(params(*cand), fine_pts)
                    if v > best_v + 1e-12:
                        cur, best_v, improved = cand, v, True
        steps = [s / 2 for s in steps]

    aff = params(*cur)
    score = float(_hits(mask, aff[0] * x + aff[1], aff[2] * y + aff[3]).mean())
    return aff, score


def sample_cells(rgb, cells, affine, legend, tol=60, r=2):
    """Hücre merkezi çevresindeki (2r+1)^2 pencerede lejant rengi oylaması.

    Dönüş: {(x_src, y_src): (sınıf|None, conf)}; conf: high (oy birliği, yeterli
    geçerli piksel), low (>=%60 çoğunluk), none.
    """
    rgb = np.asarray(rgb)
    h, w = rgb.shape[:2]
    names = list(legend)
    leg = np.array([legend[n] for n in names], np.float32)
    sx, ox, sy, oy = affine
    full = (2 * r + 1) ** 2
    out = {}
    inside = []
    cxs, cys = [], []
    for c in cells:
        key = (c.x_src, c.y_src)
        cx = int(round(sx * c.x_src + ox))
        cy = int(round(sy * c.y_src + oy))
        if cx - r < 0 or cy - r < 0 or cx + r + 1 > w or cy + r + 1 > h:
            out[key] = (None, "none")
        else:
            inside.append(key)
            cxs.append(cx)
            cys.append(cy)
    if inside:
        # Sadece hücre pencereleri için uzaklık hesaplanır: (n, (2r+1)^2, 3)
        off = np.arange(-r, r + 1)
        xx = np.array(cxs)[:, None, None] + off[None, None, :]
        yy = np.array(cys)[:, None, None] + off[None, :, None]
        win = rgb[yy, xx].reshape(len(inside), full, 3).astype(np.float32)
        dist = np.sqrt(((win[:, :, None, :] - leg) ** 2).sum(3))  # (n, full, L)
        kk = dist.argmin(2)
        valid = dist.min(2) < tol
        for key, kr, vr in zip(inside, kk, valid):
            n = int(vr.sum())
            if n < 4:
                out[key] = (None, "none")
                continue
            cnt = Counter(kr[vr].tolist())
            top, tc = cnt.most_common(1)[0]
            if tc == n and n >= full // 4:
                out[key] = (names[top], "high")
            elif tc / n >= 0.6:
                out[key] = (names[top], "low")
            else:
                out[key] = (None, "none")
    return out


def _cls(v):
    return v[0] if isinstance(v, tuple) else v


def _round_coords(o):
    if isinstance(o, (list, tuple)) and o and isinstance(o[0], (int, float)):
        return [round(v, 6) for v in o]
    return [_round_coords(i) for i in o]


def write_geojson(path, side, cells_cls, props_for, metadata):
    """Sınıf başına bir (Multi)Polygon: kareler birleştirilir, EPSG:2320 -> 4326."""
    by_cls = {}
    half = CELL / 2
    for (x, y), v in cells_cls.items():
        cls = _cls(v)
        if cls is None:
            continue
        # 1 mm'ye yuvarlama: komşu kenarlar bire bir örtüşsün (sliver oluşmasın)
        by_cls.setdefault(cls, []).append(
            box(round(x - half, 3), round(y - half, 3), round(x + half, 3), round(y + half, 3)))
    tr = Transformer.from_crs(SOURCE_CRS, "EPSG:4326", always_xy=True)
    features = []
    for cls in sorted(by_cls):
        geom = shp_transform(tr.transform, unary_union(by_cls[cls]))
        g = mapping(geom)
        features.append({
            "type": "Feature",
            "properties": {**props_for(cls), "side": side},
            "geometry": {"type": g["type"], "coordinates": _round_coords(g["coordinates"])},
        })
    fc = {"type": "FeatureCollection", "metadata": metadata, "features": features}
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(fc, ensure_ascii=False) + "\n", encoding="utf-8")


def write_qa(path, rgb, cells_cls, affine, legend):
    """Kaynak görüntü üzerine hücre kutuları (sınıf rengi, siyah kenarlı) çizer."""
    img = Image.fromarray(np.asarray(rgb).astype(np.uint8)).convert("RGB")
    d = ImageDraw.Draw(img)
    sx, ox, sy, oy = affine
    hw, hh = abs(sx) * CELL / 2, abs(sy) * CELL / 2
    for (x, y), v in cells_cls.items():
        cls = _cls(v)
        if cls is None:
            continue
        cx, cy = sx * x + ox, sy * y + oy
        d.rectangle([cx - hw * 0.5, cy - hh * 0.5, cx + hw * 0.5, cy + hh * 0.5],
                    outline=(0, 0, 0), fill=tuple(legend.get(cls, (128, 128, 128))))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
