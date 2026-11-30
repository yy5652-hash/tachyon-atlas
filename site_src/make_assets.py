#!/usr/bin/env python3
"""Generate the static brand assets (favicon PNGs, apple-touch-icon, og-image.png) into static/.
Needs Pillow; the outputs are committed, so the site build itself does not need it.
Usage: python3 site_src/make_assets.py"""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent / "static"
BG, INK, DIM = (5, 7, 11), (242, 244, 248), (150, 160, 176)


def font(paths, size, index=0):
    for p in paths:
        try:
            return ImageFont.truetype(p, size, index=index)
        except Exception:
            pass
    return ImageFont.load_default()


SANS = ["/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "DejaVuSans-Bold.ttf"]
MONO = ["/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/Supplemental/Courier New.ttf", "DejaVuSansMono.ttf"]


def mark(size, ss=8):
    """The brand mark (same geometry as the SVG), light on dark, with a rounded-square tile."""
    S = size * ss
    im = Image.new("RGB", (S, S), BG)
    d = ImageDraw.Draw(im)
    k = S / 24.0
    w = max(1, round(1.7 * k))
    d.arc([12 * k - 4.8 * k, 12 * k - 4.8 * k, 12 * k + 4.8 * k, 12 * k + 4.8 * k], 90, 360 + 0, fill=INK, width=w)
    d.arc([12 * k - 9.4 * k, 12 * k - 9.4 * k, 12 * k + 9.4 * k, 12 * k + 9.4 * k], 90, 360, fill=(120, 128, 142), width=w)
    r = 2.2 * k
    d.ellipse([12 * k - r, 12 * k - r, 12 * k + r, 12 * k + r], fill=INK)
    return im.resize((size, size), Image.LANCZOS)


def og():
    W, H, ss = 1200, 630, 2
    im = Image.new("RGB", (W * ss, H * ss), BG)
    d = ImageDraw.Draw(im)
    rnd = random.Random(11)
    # stars (Poisson-ish: reject close ones)
    pts = []
    while len(pts) < 70:
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        if x < 640 and 120 < y < 540:
            continue
        if all((x - a) ** 2 + (y - b) ** 2 > 60 ** 2 for a, b in pts):
            pts.append((x, y))
    for x, y in pts:
        m = rnd.random() ** 3
        r = 0.9 + 2.2 * m
        c = tuple(int(BG[i] + (INK[i] - BG[i]) * (0.45 + 0.55 * m)) for i in range(3))
        d.ellipse([(x - r) * ss, (y - r) * ss, (x + r) * ss, (y + r) * ss], fill=c)
    # rays bending toward a point mass (hairlines)
    mx, my = 975, 330
    for i in range(7):
        b = 60 + i * 80
        path = []
        for j in range(0, 101):
            u = j / 100
            x = 830 + u * (mx - 40 - 830)
            bend = (my - b) * (1 - 0.18) * (u ** 3.2)
            path.append((x * ss, (b + bend) * ss))
        a = 0.18 + 0.5 * (1 - abs(i - 3) / 3)
        col = tuple(int(BG[k] + (INK[k] - BG[k]) * a) for k in range(3))
        d.line(path, fill=col, width=ss)
    # mass + thin rings + crosshair ticks
    for rr, a in ((46, .5), (92, .25)):
        col = tuple(int(BG[k] + (INK[k] - BG[k]) * a) for k in range(3))
        d.ellipse([(mx - rr) * ss, (my - rr) * ss, (mx + rr) * ss, (my + rr) * ss], outline=col, width=ss)
    d.ellipse([(mx - 5) * ss, (my - 5) * ss, (mx + 5) * ss, (my + 5) * ss], fill=INK)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        d.line([((mx + dx * 100) * ss, (my + dy * 100) * ss), ((mx + dx * 116) * ss, (my + dy * 116) * ss)], fill=DIM, width=ss)
    # frame
    d.rectangle([28 * ss, 28 * ss, (W - 28) * ss, (H - 28) * ss], outline=(36, 43, 55), width=ss)
    for x in range(28, W - 27, 40):
        d.line([(x * ss, 28 * ss), (x * ss, (36 if x % 200 else 46) * ss)], fill=(60, 68, 82), width=ss)
    # text
    ft = font(SANS, 84 * ss, 1)
    fs = font(SANS, 38 * ss)
    fm = font(MONO, 22 * ss)
    d.text((72 * ss, 150 * ss), "TACHYON ATLAS", font=fm, fill=DIM)
    d.text((68 * ss, 215 * ss), "Physics problems,", font=ft, fill=INK)
    d.text((68 * ss, 315 * ss), "settled by checks.", font=ft, fill=INK)
    d.line([(72 * ss, 470 * ss), (232 * ss, 470 * ss)], fill=INK, width=2 * ss)
    d.text((72 * ss, 492 * ss), "OPEN PROBLEMS / CONTRACTS / VERIFICATION TIERS", font=fm, fill=DIM)
    return im.resize((W, H), Image.LANCZOS)


if __name__ == "__main__":
    mark(32).save(OUT / "favicon-32.png", optimize=True)
    mark(180).save(OUT / "apple-touch-icon.png", optimize=True)
    og().save(OUT / "og-image.png", optimize=True)
    (OUT / "favicon.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#0b0d12" stroke-width="1.6" stroke-linecap="round">'
        '<style>@media (prefers-color-scheme:dark){svg{stroke:#f2f4f8}circle{fill:#f2f4f8}}</style>'
        '<circle cx="12" cy="12" r="2.2"/><path d="M12 7.2a4.8 4.8 0 1 1-4.8 4.8"/><path d="M12 2.6a9.4 9.4 0 1 1-9.4 9.4" opacity=".6"/></svg>\n',
        encoding="utf-8")
    print("assets written to", OUT)
