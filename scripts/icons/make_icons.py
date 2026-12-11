# Rasterise the favicon design (mirrors public/favicon.svg) at several sizes.
# Usage (repo root): .venv-zonation/bin/python -I scripts/icons/make_icons.py public
# Writes favicon-32, apple-touch-icon, icon-192/512, icon-maskable-512 and a
# preview.png contact sheet (delete it, it is only for review).
import sys
from PIL import Image, ImageDraw

out = sys.argv[1]
RAMP = [(0, "#F6EBC8"), (.25, "#EDC27A"), (.5, "#D98A45"), (.75, "#B0503A"), (1, "#6B2438")]
hexrgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))

def ramp(t):
    for (a, ca), (b, cb) in zip(RAMP, RAMP[1:]):
        if a <= t <= b:
            u = (t - a) / (b - a)
            return tuple(round(x * (1 - u) + y * u) for x, y in zip(hexrgb(ca), hexrgb(cb)))
    return hexrgb(RAMP[-1][1])

LINE = [(3.5, 15), (8, 15), (9.4, 12.5), (10.8, 17.5), (12.3, 8.5), (14.2, 21), (16.2, 9.5), (18, 19), (19.6, 12), (21.1, 17.5), (22.5, 13.5), (23.8, 16), (25, 15), (28.5, 15)]

def render(size, rounded=True, inset=0.0):
    ss = 8
    S = size * ss
    k = S / 32
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    tile = Image.new("RGBA", (S, S), hexrgb("#1C1C1E") + (255,))
    d = ImageDraw.Draw(tile)
    for x in range(S):
        d.line([(x, 23 * k), (x, S)], fill=ramp(x / (S - 1)) + (255,))
    # artwork can be shrunk toward the centre (maskable / touch icons need safe area)
    art = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    da = ImageDraw.Draw(art)
    pts = [(((x - 16) * (1 - inset) + 16) * k, ((y - 16) * (1 - inset) + 16) * k) for x, y in LINE]
    w = round(2.1 * k * (1 - inset))
    da.line(pts, fill=hexrgb("#F6EBC8") + (255,), width=w, joint="curve")
    for p in (pts[0], pts[-1]):
        da.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=hexrgb("#F6EBC8") + (255,))
    tile.alpha_composite(art)
    mask = Image.new("L", (S, S), 0)
    if rounded:
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=7 * k, fill=255)
    else:
        mask.paste(255, (0, 0, S, S))
    img.paste(tile, (0, 0), mask)
    return img.resize((size, size), Image.LANCZOS)

render(32).save(f"{out}/favicon-32.png")
render(180, rounded=False).save(f"{out}/apple-touch-icon.png")
render(192).save(f"{out}/icon-192.png")
render(512).save(f"{out}/icon-512.png")
render(512, rounded=False, inset=0.2).save(f"{out}/icon-maskable-512.png")
# contact sheet for review: 16, 32, 64 on light and dark tab strips
sheet = Image.new("RGB", (420, 140), (236, 236, 236))
dark = Image.new("RGB", (420, 70), (40, 40, 42))
sheet.paste(dark, (0, 70))
x = 10
for s in (16, 32, 64):
    ic = render(s)
    sheet.paste(ic, (x, 35 - s // 2), ic)
    sheet.paste(ic, (x, 105 - s // 2), ic)
    x += s + 30
big = render(128)
sheet.paste(big, (280, 6), big)
sheet.save(f"{out}/preview.png")
