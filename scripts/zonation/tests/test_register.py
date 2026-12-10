import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import register  # noqa: E402
from register import Cell, fit_registration, sample_cells, write_geojson, write_qa  # noqa: E402

TRUE = (0.032, -12000.0, -0.032, 145000.0)
LEGEND = {"A": (255, 90, 0), "B": (255, 255, 0)}


def make_cells(n=20, x0=380000.0, y0=4525000.0, step=250.0):
    return [Cell(i, j, x0 + i * step, y0 + j * step) for i in range(n) for j in range(n)]


def px_of(aff, x, y):
    sx, ox, sy, oy = aff
    return sx * x + ox, sy * y + oy


def draw(cells, aff, shape, colors=None):
    """Her hücreyi gerçek afinle kare olarak çizer (8 px = 250 m)."""
    img = np.full(shape + (3,), 255, np.uint8)
    for c in cells:
        cx, cy = px_of(aff, c.x_src, c.y_src)
        x0, x1 = int(round(cx - 4)), int(round(cx + 4))
        y0, y1 = int(round(cy - 4)), int(round(cy + 4))
        img[y0:y1, x0:x1] = colors(c) if colors else (0, 0, 0)
    return img


def test_fit_registration_recovers_known_affine():
    cells = make_cells()
    img = draw(cells, TRUE, (400, 400))
    mask = (img < 250).any(2)
    sx, ox, sy, oy = TRUE
    # başlangıç: ölçek %3 yanlış (hücre kümesinin merkezi etrafında), merkez ~10 px kaymış
    xc = np.mean([c.x_src for c in cells])
    yc = np.mean([c.y_src for c in cells])
    isx, isy = sx * 1.03, sy * 0.97
    init = (isx, sx * xc + ox + 10 - isx * xc, isy, sy * yc + oy - 9 - isy * yc)
    aff, score = fit_registration(mask, cells, init)
    for got, want in zip(aff, TRUE):
        assert got == pytest.approx(want, rel=0.005)
    xc = np.mean([c.x_src for c in cells])
    yc = np.mean([c.y_src for c in cells])
    gx, gy = px_of(aff, xc, yc)
    tx, ty = px_of(TRUE, xc, yc)
    # draw() 8 px'lik kareleri [cx-4, cx+4) dolduruyor: piksel-merkez gerçeği -0.5 px kaymış
    assert abs(gx - (tx - 0.5)) <= 0.5 and abs(gy - (ty - 0.5)) <= 0.5
    assert score > 0.95


def test_sample_cells_majority_vote():
    cells = make_cells(12)
    aff = TRUE
    img = draw(cells, aff, (400, 400), lambda c: LEGEND["A"] if c.col < 6 else LEGEND["B"])
    # 1 piksellik siyah çizgi, hücreleri dikey kesiyor
    cx, _ = px_of(aff, cells[3 * 12].x_src, 0)
    img[:, int(round(cx))] = 0
    res = sample_cells(img, cells, aff, LEGEND)
    assert len(res) == len(cells)
    for c in cells:
        cls, conf = res[(c.x_src, c.y_src)]
        assert cls == ("A" if c.col < 6 else "B")
        assert conf in ("high", "low")


def test_sample_cells_blank_is_none():
    cells = make_cells(2)
    img = np.full((600, 600, 3), 255, np.uint8)
    res = sample_cells(img, cells, TRUE, LEGEND)
    assert all(v == (None, "none") for v in res.values())


def test_write_geojson_merges_and_rounds(tmp_path):
    cells = [(416484.9, 4541663.8), (416734.9, 4541663.8),
             (416484.9, 4541913.8), (416734.9, 4541913.8)]
    cells_cls = {c: "Ags" for c in cells}
    cells_cls[(500000.1, 4541663.8)] = "Bgs"
    out = tmp_path / "x.geojson"
    write_geojson(out, "anadolu", cells_cls, lambda cls: {"zone": cls}, {"side": "anadolu"})
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["type"] == "FeatureCollection"
    assert data["metadata"] == {"side": "anadolu"}
    by = {f["properties"]["zone"]: f for f in data["features"]}
    assert set(by) == {"Ags", "Bgs"}
    assert by["Ags"]["properties"]["side"] == "anadolu"
    assert by["Ags"]["geometry"]["type"] == "Polygon"
    assert len(by["Ags"]["geometry"]["coordinates"]) == 1  # delik yok

    def walk(o):
        if isinstance(o, (int, float)):
            yield o
        else:
            for i in o:
                yield from walk(i)

    for f in data["features"]:
        for v in walk(f["geometry"]["coordinates"]):
            assert round(v, 6) == v
    lon, lat = by["Ags"]["geometry"]["coordinates"][0][0]
    assert 28.9 < lon < 29.1 and 40.9 < lat < 41.1


def test_write_qa_writes_png(tmp_path):
    cells = make_cells(3)
    img = draw(cells, TRUE, (400, 400), lambda c: LEGEND["A"])
    cc = {(c.x_src, c.y_src): "A" for c in cells}
    out = tmp_path / "qa.png"
    write_qa(out, img, cc, TRUE, LEGEND)
    assert out.stat().st_size > 0


def test_sample_cells_competing_classes_low_confidence():
    cells = [Cell(0, 0, 380000.0, 4525000.0)]
    cx, cy = (int(round(v)) for v in px_of(TRUE, 380000.0, 4525000.0))
    img = np.full((400, 400, 3), 255, np.uint8)
    win = np.zeros((5, 5, 3), np.uint8)
    flat = win.reshape(25, 3)
    flat[:15] = LEGEND["A"]
    flat[15:25] = LEGEND["B"]
    img[cy - 2:cy + 3, cx - 2:cx + 3] = flat.reshape(5, 5, 3)
    res = sample_cells(img, cells, TRUE, LEGEND)
    assert res[(380000.0, 4525000.0)] == ("A", "low")


def test_sample_cells_off_image_is_none():
    res = sample_cells(np.zeros((10, 10, 3), np.uint8), [Cell(0, 0, 380000.0, 4525000.0)],
                       TRUE, LEGEND)
    assert list(res.values()) == [(None, "none")]


def test_load_cells_missing_and_unknown_side(monkeypatch, tmp_path):
    with pytest.raises(ValueError):
        register.load_cells("yok")
    monkeypatch.setattr(register, "OUT_DIR", tmp_path)
    with pytest.raises(FileNotFoundError, match="anadolu.py"):
        register.load_cells("anadolu")


def test_load_cells_real():
    if not (register.OUT_DIR / "anadolu-cells.csv").exists():
        pytest.skip("out/anadolu-cells.csv yok")
    cells = register.load_cells("anadolu")
    assert len(cells) > 8000 and isinstance(cells[0].x_src, float)
