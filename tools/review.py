#!/usr/bin/env python3
"""
MALFUFA · hoja de control de los 4 fotogramas de un render.

  python3 tools/review.py renders/frames out/sheet.png

Toma las imagenes de la carpeta (1s, 4s, 8s, 11s), las ordena por tiempo,
las une en una tira 4x1 y avisa de problemas basicos: tamano distinto,
fotograma negro o casi blanco.
"""
import os
import sys
from PIL import Image, ImageStat

def key(name):
    digits = "".join(c for c in os.path.basename(name) if c.isdigit())
    return int(digits) if digits else 0

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "renders/frames"
    dst = sys.argv[2] if len(sys.argv) > 2 else "out/sheet.png"

    files = sorted(
        (f for f in os.listdir(src) if f.lower().endswith((".png", ".jpg"))),
        key=key,
    )
    if not files:
        sys.exit("sin fotogramas en " + src)

    ims = []
    for f in files:
        im = Image.open(os.path.join(src, f)).convert("RGB")
        st = ImageStat.Stat(im)
        mean = sum(st.mean) / 3.0
        sdev = sum(st.stddev) / 3.0
        flag = ""
        if mean < 12:
            flag = "  <-- NEGRO"
        elif mean > 246:
            flag = "  <-- BLANCO"
        elif sdev < 8:
            flag = "  <-- PLANO"
        print(f"{f:24s} {im.size[0]}x{im.size[1]}  media={mean:6.1f}  sd={sdev:5.1f}{flag}")
        ims.append(im)

    w, h = ims[0].size
    cols = len(ims)
    sheet = Image.new("RGB", (w * cols, h), (18, 18, 18))
    for i, im in enumerate(ims):
        sheet.paste(im.resize((w, h)), (i * w, 0))

    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    sheet.save(dst)
    print(f"\nhoja: {dst} · {sheet.size[0]}x{sheet.size[1]}")

if __name__ == "__main__":
    main()
