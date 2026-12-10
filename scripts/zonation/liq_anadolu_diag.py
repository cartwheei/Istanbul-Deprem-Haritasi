#!/usr/bin/env python3
"""Tanı: şekildeki renkli kareleri kare ağından bağımsız say (bağlı bileşen alan/birim-kare).

Çalıştırma: python -I scripts/zonation/liq_anadolu_diag.py
"""
import sys
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import liq_anadolu as L  # noqa: E402

rgb = np.asarray(Image.open(L.SRC).convert("RGB").rotate(-90, expand=True))
k, near, river = L.hue_class(rgb)
near &= ~L.morph(river, 3, np.any)
x0, y0, x1, y1 = L.EXCLUDE
near[y0:y1, x0:x1] = False
near[:, :330] = False
near[1700:] = False
m = L.morph(L.morph(near, 3, np.all), 3, np.any)
al = k == 0
mc = (m & ~al) | L.open_k(m & al, L.AL_OPEN)
H, W = mc.shape
for ci, name in enumerate(["AL", "BL", "CL"]):
    mm = mc & (k == ci)
    seen = np.zeros(mm.shape, bool)
    sizes = []
    for y0_, x0_ in zip(*np.nonzero(mm)):
        if seen[y0_, x0_]:
            continue
        q = deque([(y0_, x0_)]); seen[y0_, x0_] = True; n = 0
        while q:
            y, x = q.popleft(); n += 1
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and mm[yy, xx] and not seen[yy, xx]:
                    seen[yy, xx] = True; q.append((yy, xx))
        sizes.append(n)
    sizes = np.array(sizes)
    iso = sizes[(sizes >= 25) & (sizes <= 70)]
    unit = float(np.median(iso)) if len(iso) else 49.0
    big = sizes[sizes >= 0.5 * unit]
    print(f"{name}: bilesen {len(sizes)}, birim kare alani {unit:.0f} px, >=0.5 birim bilesen {len(big)}, "
          f"alan/birim tahmini {int(np.round(big / unit).clip(1).sum())}, tum piksel/birim {sizes.sum() / unit:.0f}, "
          f"rapor {L.REPORT[name]}")

# Izgara sayimiyla kiyas: sinifli hucrelerin 10x10 ayak izi disinda kalan maske alani
import csv
rows = list(csv.DictReader(open(L.R.OUT_DIR / "liq-anadolu-cells.csv", encoding="utf-8")))
foot = {n: np.zeros(mc.shape, bool) for n in ("AL", "BL", "CL")}
for r_ in rows:
    cx, cy = int(r_["cx"]), int(r_["cy"])
    foot[r_["liq"]][cy - 5:cy + 5, cx - 5:cx + 5] = True
for ci, name in enumerate(["AL", "BL", "CL"]):
    mm = mc & (k == ci)
    print(f"{name}: maske px {mm.sum()}, siniflanan hucre ayak izi icinde {(mm & foot[name]).sum()}, disinda {(mm & ~foot[name]).sum()}")
