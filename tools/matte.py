#!/usr/bin/env python3
"""
MALFUFA · recorta el fondo de los renders de Forma.

Forma rasteriza RGB sobre un degrade claro (luminancia >= 0.93) y el objeto
es verde oscuro (luminancia <= 0.75). El histograma es bimodal, asi que un
rampa suave entre 0.76 y 0.93 deja un alfa limpio sin halos.

  python3 tools/matte.py frames [--lo 0.76] [--hi 0.93] [--trim]
"""
import sys
import os
import argparse
from PIL import Image
import numpy as np

def matte(path, lo, hi, trim):
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(np.float32) / 255.0
    lum = 0.2126 * a[:, :, 0] + 0.7152 * a[:, :, 1] + 0.0722 * a[:, :, 2]
    # 1 donde el objeto es oscuro, 0 donde el fondo es claro
    alpha = np.clip((hi - lum) / (hi - lo), 0.0, 1.0)
    rgba = np.dstack([a, alpha])
    out = Image.fromarray((rgba * 255.0 + 0.5).astype(np.uint8), "RGBA")

    if trim:
        bbox = out.getchannel("A").getbbox()
        if bbox:
            out = out.crop(bbox)

    out.save(path)
    return out.size

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--lo", type=float, default=0.76)
    ap.add_argument("--hi", type=float, default=0.93)
    ap.add_argument("--trim", action="store_true")
    ap.add_argument("--keep-size", action="store_true")
    args = ap.parse_args()

    files = sorted(
        f for f in os.listdir(args.folder)
        if f.lower().endswith(".png")
    )
    if not files:
        sys.exit("no hay PNG en " + args.folder)

    sizes = set()
    for f in files:
        p = os.path.join(args.folder, f)
        sizes.add(matte(p, args.lo, args.hi, args.trim and not args.keep_size))

    print(f"recortadas {len(files)} imagenes · tamanos {sorted(sizes)}")

    # verificacion rapida de transparencia
    probe = Image.open(os.path.join(args.folder, files[len(files) // 2]))
    ex = probe.getchannel("A").getextrema()
    print(f"alfa min={ex[0]} max={ex[1]}")

if __name__ == "__main__":
    main()
