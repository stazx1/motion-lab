#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MALFUFA · tarjetas de la audicion de voces.

Genera una tarjeta 1920x1080 por voz (arabe con shaping real via libraqm)
y la lista de concatenacion para ffmpeg.

  python3 tools/cards.py          -> audio/audition/cards/c1..c8.png + list.txt
"""
import os
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
OUT = "audio/audition/cards"
AUD = "audio/audition/w"
FONT = "fonts/Tajawal-Bold.ttf"
FONT_XB = "fonts/Tajawal-ExtraBold.ttf"

EMERALD = (11, 42, 31)
GOLD = (233, 216, 166)
GOLD_DIM = (176, 150, 96)

CARDS = [
    ("١", "فاطمة", "لهجة إماراتية", ""),
    ("٢", "نورة", "لهجة كويتية", ""),
    ("٣", "أمل", "لهجة قطرية", ""),
    ("٤", "زارية", "لهجة سعودية", "الصوت المستخدم في الإعلان"),
    ("٥", "سناء", "لهجة أردنية", ""),
    ("٦", "أماني", "لهجة سورية", ""),
    ("٧", "سلمى", "لهجة مصرية", ""),
    ("٨", "زارية", "سعودية · بإعدادات الإعلان", "نفس الصوت مع تسريع وتخفيض نبرة"),
]


def dur(tag):
    """duración del segmento cuyo nombre termina en _<tag>.wav"""
    for n in os.listdir(AUD):
        if n.endswith("_%s.wav" % tag):
            with wave.open(os.path.join(AUD, n)) as f:
                return f.getnframes() / f.getframerate()
    raise FileNotFoundError("no encuentro _%s.wav en %s" % (tag, AUD))


def backdrop():
    y = np.linspace(0, 1, H)[:, None]
    x = np.linspace(0, 1, W)[None, :]
    base = np.zeros((H, W, 3), np.float32)
    for c in range(3):
        base[..., c] = EMERALD[c]
    # halo cálido arriba
    d = np.sqrt(((x - 0.5) * 1.5) ** 2 + ((y - 0.42) * 1.15) ** 2)
    halo = np.clip(1 - d / 0.62, 0, 1) ** 2.1
    for c, v in enumerate((46, 74, 48)):
        base[..., c] += halo * v
    # viñeta
    dv = np.sqrt(((x - 0.5) * 1.42) ** 2 + ((y - 0.5) * 1.0) ** 2)
    vig = np.clip((dv - 0.42) / 0.55, 0, 1) ** 1.7
    base *= (1 - vig * 0.55)[..., None]
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")
    return img.filter(ImageFilter.GaussianBlur(1.2))


def text(d, xy, s, font, fill, anchor="mm"):
    d.text(xy, s, font=font, fill=fill, anchor=anchor,
           direction="rtl", language="ar", features=["kern", "liga"])


def card(num, name, dialect, note):
    img = backdrop()
    d = ImageDraw.Draw(img)
    f_hdr = ImageFont.truetype(FONT, 40)
    f_num = ImageFont.truetype(FONT_XB, 260)
    f_name = ImageFont.truetype(FONT_XB, 150)
    f_dia = ImageFont.truetype(FONT, 56)
    f_note = ImageFont.truetype(FONT, 40)

    text(d, (W // 2, 132), "ملفوفة · مقارنة أصوات عربية", f_hdr, GOLD_DIM)
    d.line([(W // 2 - 210, 182), (W // 2 + 210, 182)], fill=(*GOLD_DIM, 90), width=2)

    text(d, (W // 2, 370), num, f_num, GOLD)
    text(d, (W // 2, 600), name, f_name, GOLD)
    text(d, (W // 2, 730), dialect, f_dia, (206, 190, 158))
    if note:
        text(d, (W // 2, 812), note, f_note, GOLD_DIM)

    d.line([(W // 2 - 120, 930), (W // 2 + 120, 930)], fill=(*GOLD_DIM, 70), width=2)
    text(d, (W // 2, 985), "malfufa.com", f_hdr, GOLD_DIM)
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    lines, t = [], 0.0
    for i, (num, name, dia, note) in enumerate(CARDS, 1):
        span = dur("n%d" % i) + dur("v%d" % i)
        p = os.path.join(OUT, "c%d.png" % i)
        card(num, name, dia, note).save(p, quality=95)
        lines.append("file '%s'" % os.path.abspath(p))
        lines.append("duration %.3f" % span)
        t += span
        print("c%d  %-8s %-26s %5.2fs" % (i, name, dia, span))
    lines.append("file '%s'" % os.path.abspath(os.path.join(OUT, "c8.png")))
    with open(os.path.join(OUT, "list.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("total %.2fs" % t)


if __name__ == "__main__":
    main()
