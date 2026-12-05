#!/usr/bin/env python3
"""
MALFUFA · prepara la foto hero para 1080p.

La referencia llega como collage 2x2 (~822x462 por panel), demasiado pequena
para 1920. Aqui se aisla el panel elegido y se reescala con Lanczos + un
enfoque leve, para que el grano de pelicula y el desenfoque de la composicion
disimulen la falta de pixeles en vez de mostrar bordes duros.

  python3 tools/prep_hero.py origen.png hf/assets/hero.jpg --panel tl --width 2304
"""
import argparse
import os
from PIL import Image, ImageEnhance, ImageFilter

PANELS = {
    "tl": (0.000, 0.000, 0.492, 0.492),
    "tr": (0.497, 0.000, 1.000, 0.492),
    "bl": (0.000, 0.505, 0.492, 1.000),
    "br": (0.497, 0.505, 1.000, 1.000),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--panel", default="tl", choices=list(PANELS))
    ap.add_argument("--width", type=int, default=2304)
    ap.add_argument("--sharp", type=float, default=1.35)
    ap.add_argument("--contrast", type=float, default=1.04)
    ap.add_argument("--saturation", type=float, default=1.05)
    args = ap.parse_args()

    im = Image.open(args.src).convert("RGB")
    W, H = im.size

    if max(W, H) > 1200 and args.panel in PANELS:
        l, t, r, b = PANELS[args.panel]
        im = im.crop((int(W * l), int(H * t), int(W * r), int(H * b)))

    tw = args.width
    th = int(round(tw * im.size[1] / im.size[0]))
    out = im.resize((tw, th), Image.LANCZOS)
    out = out.filter(ImageFilter.UnsharpMask(radius=2.0, percent=int(args.sharp * 100), threshold=2))
    out = ImageEnhance.Contrast(out).enhance(args.contrast)
    out = ImageEnhance.Color(out).enhance(args.saturation)

    os.makedirs(os.path.dirname(args.dst) or ".", exist_ok=True)
    out.save(args.dst, "JPEG", quality=93, subsampling=1)
    print(f"{args.dst} · {out.size[0]}x{out.size[1]} · {os.path.getsize(args.dst)//1024} KB")


if __name__ == "__main__":
    main()
