"""Share cards (1200x630 PNG) for problems and verification records. Pillow is optional: without it the build
falls back to the site-wide image. Uses Pillow's bundled font, so nothing is downloaded."""
import math

try:
    from PIL import Image, ImageDraw, ImageFont
    OK = True
except Exception:  # pragma: no cover
    OK = False

W, H = 1200, 630
BG, INK, MUTED, LINE = (5, 7, 11), (242, 244, 248), (150, 160, 176), (40, 48, 62)
GREEN, RED = (111, 220, 156), (255, 143, 163)


def _font(size):
    return ImageFont.load_default(size=size)


def _wrap(d, text, font, width, max_lines):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while lines[-1] and d.textlength(lines[-1] + "…", font=font) > width:
            lines[-1] = lines[-1].rsplit(" ", 1)[0] if " " in lines[-1] else lines[-1][:-1]
        lines[-1] += "…"
    return lines


def card(path, kicker, title, meta, badge=None, badge_ok=True):
    """kicker: small top line; title: big text; meta: list of short strings joined by ' · '; badge: e.g. 'VERIFIED'."""
    if not OK:
        return False
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    # motif: a few concentric hairline circles on the right, like an aperture
    cx, cy = 1010, 315
    for i, r in enumerate((60, 120, 190, 270, 360)):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=LINE, width=1)
    for k in range(48):
        a = k / 48 * 2 * math.pi
        r0, r1 = 190, 190 - (10 if k % 4 == 0 else 5)
        d.line((cx + r0 * math.cos(a), cy + r0 * math.sin(a), cx + r1 * math.cos(a), cy + r1 * math.sin(a)), fill=LINE, width=1)
    d.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=INK)
    x = 72
    d.text((x, 64), "TACHYON ATLAS", font=_font(24), fill=INK, stroke_width=1, stroke_fill=INK)
    d.text((x + 230, 64), "tachyonatlas.com", font=_font(24), fill=MUTED)
    y = 128
    if kicker:
        d.text((x, y), kicker.upper(), font=_font(22), fill=MUTED)
        y += 44
    tf = _font(60)
    lines = _wrap(d, title, tf, 800, 3)
    if len(lines) == 3:
        tf = _font(52)
        lines = _wrap(d, title, tf, 820, 3)
    for ln in lines:
        d.text((x, y), ln, font=tf, fill=INK, stroke_width=1, stroke_fill=INK)
        y += int(tf.size * 1.18)
    y += 18
    if meta:
        for ln in _wrap(d, "  ·  ".join(m for m in meta if m), _font(26), 820, 2):
            d.text((x, y), ln, font=_font(26), fill=MUTED)
            y += 36
    if badge:
        bf = _font(26)
        col = GREEN if badge_ok else RED
        tw = d.textlength(badge, font=bf)
        d.rounded_rectangle((x, H - 112, x + tw + 44, H - 62), radius=25, outline=col, width=2)
        d.text((x + 22, H - 101), badge, font=bf, fill=col, stroke_width=1, stroke_fill=col)
    im.save(path, optimize=True)
    return True
