"""Slayt görsellerini (1080x1350 PNG) Pillow ile çizer. Dış görsel API'si gerekmez."""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1350
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]
FONT_REG_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/Library/Fonts/Arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
]
PALETTES = {  # sütun -> (üst renk, alt renk, vurgu)
    "iyi_haber": ((10, 60, 50), (5, 25, 30), (110, 231, 183)),
    "gelecek": ((30, 20, 80), (8, 8, 30), (167, 139, 250)),
    "biliyor_muydun": ((70, 40, 10), (25, 15, 8), (251, 191, 36)),
    "ya_olsaydi": ((70, 15, 50), (20, 8, 25), (244, 114, 182)),
}


def _font(cands, size):
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def _wrap(draw, text, font, max_w):
    lines, cur = [], ""
    for word in text.split():
        test = f"{cur} {word}".strip()
        if draw.textlength(test, font=font) <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def _gradient(top, bottom):
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        for x in range(W):
            px[x, y] = c
    return img


def render_slide(path, pillar, title, body, index, total, badge=None, handle="@bilgikulagi"):
    top, bottom, accent = PALETTES.get(pillar, PALETTES["gelecek"])
    img = _gradient(top, bottom)
    d = ImageDraw.Draw(img)
    margin = 90
    max_w = W - 2 * margin

    if badge:
        bf = _font(FONT_CANDIDATES, 30)
        bw = int(d.textlength(badge, font=bf)) + 50
        d.rounded_rectangle([margin, 90, margin + bw, 150], radius=30, outline=accent, width=3)
        d.text((margin + 25, 103), badge, font=bf, fill=accent)

    tf = _font(FONT_CANDIDATES, 76 if index == 0 else 62)
    lines = _wrap(d, title, tf, max_w)
    y = 330 if index == 0 else 250
    for ln in lines[:6]:
        d.text((margin, y), ln, font=tf, fill="white")
        y += int(tf.size * 1.25)

    if body:
        y += 50
        d.rectangle([margin, y, margin + 120, y + 6], fill=accent)
        y += 50
        bf2 = _font(FONT_REG_CANDIDATES, 42)
        for ln in _wrap(d, body, bf2, max_w)[:12]:
            d.text((margin, y), ln, font=bf2, fill=(225, 225, 235))
            y += int(bf2.size * 1.45)

    ff = _font(FONT_CANDIDATES, 34)
    d.text((margin, H - 110), f"👂 Bilgi Kulağı".replace("👂 ", ""), font=ff, fill=accent)
    hw = d.textlength(handle, font=ff)
    d.text((W - margin - hw, H - 110), handle, font=ff, fill=(180, 180, 195))
    if total > 1:
        pf = _font(FONT_REG_CANDIDATES, 30)
        label = f"{index + 1}/{total}"
        d.text((W - margin - d.textlength(label, font=pf), 100), label, font=pf, fill=(180, 180, 195))

    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, "PNG", optimize=True)
