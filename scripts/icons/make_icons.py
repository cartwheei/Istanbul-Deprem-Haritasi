"""Build every app icon from one square source image.

Usage (repo root):
  .venv-zonation/bin/python -I scripts/icons/make_icons.py <source-image> public

The source may have its own rounded corners on a white page; those corners are
painted with the tile colour and a small border is trimmed, so no white halo is
left. Outputs (in the given folder):
  favicon-32.png, favicon-64.png   rounded, transparent corners (browser tab)
  icon-192.png, icon-512.png       rounded, transparent corners (manifest)
  icon-maskable-512.png            full bleed, artwork in the safe zone
  apple-touch-icon.png (180)       full bleed square (iOS rounds it)
  scripts/icons/icon-source.png    the cleaned 1024 px master, kept for reuse
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

TILE = (29, 29, 31)
CORNER = 90   # px of the 1024 source checked at each corner
TRIM = 10     # px trimmed from every side to drop edge antialiasing


def clean(src: Image.Image) -> Image.Image:
    im = src.convert("RGB").resize((1024, 1024), Image.LANCZOS)
    px = im.load()
    n = im.size[0]
    for cx in (0, n - CORNER):
        for cy in (0, n - CORNER):
            for x in range(cx, cx + CORNER):
                for y in range(cy, cy + CORNER):
                    r, g, b = px[x, y]
                    if r + g + b > 3 * 45:  # white page or its antialiased edge
                        px[x, y] = TILE
    im = im.crop((TRIM, TRIM, n - TRIM, n - TRIM)).resize((1024, 1024), Image.LANCZOS)
    return im


def rounded(im: Image.Image, size: int, radius=0.2) -> Image.Image:
    ss = 4
    big = im.resize((size * ss, size * ss), Image.LANCZOS).convert("RGBA")
    mask = Image.new("L", big.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, big.size[0] - 1, big.size[1] - 1], radius=radius * big.size[0], fill=255)
    big.putalpha(mask)
    return big.resize((size, size), Image.LANCZOS)


def maskable(im: Image.Image, size: int, scale=0.82) -> Image.Image:
    canvas = Image.new("RGB", (size, size), TILE)
    inner = im.resize((round(size * scale), round(size * scale)), Image.LANCZOS)
    off = (size - inner.size[0]) // 2
    canvas.paste(inner, (off, off))
    return canvas


def main(source, out):
    out = Path(out)
    master = clean(Image.open(source))
    master.save(Path(__file__).with_name("icon-source.png"))
    rounded(master, 32).save(out / "favicon-32.png")
    rounded(master, 64).save(out / "favicon-64.png")
    rounded(master, 192).save(out / "icon-192.png")
    rounded(master, 512).save(out / "icon-512.png")
    maskable(master, 512).save(out / "icon-maskable-512.png")
    master.resize((180, 180), Image.LANCZOS).save(out / "apple-touch-icon.png")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
