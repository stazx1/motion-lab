#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MALFUFA · «حكاية تنلف» — plates cinematográficos.

Convierte los recortes de las fotos reales en placas 16:9 (2400x1350 con
overscan) ya graduadas: crema cálida o esmeralda profunda, luz dorada,
viñeta y grano fino. La composición HTML sólo mueve la cámara encima.

  python3 tools/plates.py
"""
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
import numpy as np
import os

OUT = "hf/plates"
os.makedirs(OUT, exist_ok=True)

W, H = 2400, 1350


def load(src, box):
    im = Image.open(src).convert("RGB").crop(box)
    # encajar cubriendo 16:9
    s = max(W / im.width, H / im.height) * 1.02
    im = im.resize((max(W, int(im.width * s)), max(H, int(im.height * s))), Image.LANCZOS)
    x = (im.width - W) // 2
    y = (im.height - H) // 2
    return im.crop((x, y, x + W, y + H))


def grade(im, mode):
    a = np.asarray(im).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    cx, cy = W * 0.5, H * 0.5
    r = np.sqrt(((xx - cx) / (W * 0.62)) ** 2 + ((yy - cy) / (H * 0.62)) ** 2)
    r = np.clip(r, 0, 1)

    if mode == "cream":
        tint = np.array([247, 238, 219], np.float32) / 255.0
        a = a * (0.86 + 0.14 * tint)          # blanco -> crema
        a = a * np.array([1.02, 0.995, 0.95])
        # sombras cálidas
        a = a + (1 - a / 255.0) * np.array([18, 12, 4])
        gold = np.array([255, 190, 90], np.float32)
        beam = np.clip(1 - np.abs((xx - W * 0.28) / (W * 0.30)), 0, 1) * np.clip(1 - yy / (H * 1.35), 0, 1)
        a = a + beam[..., None] * gold * 0.16
    else:  # emerald
        a = a * np.array([0.42, 0.62, 0.50])          # blanco -> esmeralda
        a = a + np.array([6, 16, 10])                 # base verde
        # luces doradas
        gold = np.array([255, 196, 104], np.float32)
        beam = np.clip(1 - np.abs((xx - W * 0.30) / (W * 0.26)), 0, 1) * np.clip(1 - yy / (H * 1.2), 0, 1)
        a = a + beam[..., None] * gold * 0.30

    # viñeta
    v = 1 - r * 0.55
    a = a * v[..., None]

    # contraste y saturación suaves
    im2 = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    im2 = ImageEnhance.Contrast(im2).enhance(1.06)
    im2 = ImageEnhance.Color(im2).enhance(1.10 if mode == "cream" else 1.02)
    im2 = im2.filter(ImageFilter.UnsharpMask(radius=2.2, percent=58, threshold=3))
    return im2


def grain(im, amt=0.035):
    a = np.asarray(im).astype(np.float32)
    rng = np.random.default_rng(7)
    n = rng.normal(0, 1, (im.height, im.width, 1)).astype(np.float32)
    a = a + n * 255 * amt
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


plates = {
    # hoja macro · esmeralda profunda
    "leaf": ("media/new/b4.png", (800, 20, 1500, 500), "emerald"),
    # hoja + rollo · crema (horno de estudio)
    "leaf_cream": ("media/new/b4.png", (0, 120, 764, 900), "cream"),
    # rollo macro · crema
    "roll": ("media/new/b3.png", (0, 150, 764, 700), "cream"),
    # plato · crema
    "dish": ("media/new/b3.png", (771, 491, 1536, 1024), "cream"),
    # frascos · crema
    "jars": ("media/new/a1.jpg", (0, 60, 1024, 960), "cream"),
}

for name, (src, box, mode) in plates.items():
    im = grade(load(src, box), mode)
    im = grain(im, 0.028)
    im.save(f"{OUT}/{name}.jpg", quality=93, subsampling=0)
    print(f"{OUT}/{name}.jpg", im.size)
