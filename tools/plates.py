#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MALFUFA · «حكاية تنلف» — placas cinematográficas 2400×1350.

Fotos reales del cliente. Dos acabados:
  · cream   : estudio de lino cálido (producto)
  · emerald : hoja en penumbra esmeralda (apertura)

  python3 tools/plates.py
"""
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
import numpy as np
import os

OUT = "hf/plates"
os.makedirs(OUT, exist_ok=True)
W, H = 2400, 1350
rng = np.random.default_rng(11)


def cover(src, box):
    im = Image.open(src).convert("RGB").crop(box)
    s = max(W / im.width, H / im.height) * 1.02
    im = im.resize((max(W, int(im.width * s)), max(H, int(im.height * s))), Image.LANCZOS)
    x = (im.width - W) // 2
    y = (im.height - H) // 2
    return im.crop((x, y, x + W, y + H))


def cream_bg():
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W * 0.5) / (W * 0.74)) ** 2 + ((yy - H * 0.5) / (H * 0.74)) ** 2)
    g = np.clip(1 - r, 0, 1)[..., None]
    base = np.array([252, 246, 232], np.float32) * (0.84 + 0.16 * g)
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGB")


def finish(im, mode, exposure=1.0):
    a = np.asarray(im).astype(np.float32) * exposure
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.clip(np.sqrt(((xx - W * .5) / (W * .66)) ** 2 + ((yy - H * .5) / (H * .66)) ** 2), 0, 1)
    if mode == "cream":
        a = a * np.array([1.015, 1.0, 0.975])          # blanco -> lino
        a = a + (1 - a / 255.0) * np.array([10, 7, 3])  # sombras tibias
        gold = np.array([255, 205, 120], np.float32)
        beam = np.clip(1 - np.abs((xx - W * .30) / (W * .34)), 0, 1) * np.clip(1 - yy / (H * 1.5), 0, 1)
        a = a + beam[..., None] * gold * 0.10
        vig = 1 - r * 0.20
    else:
        a = a * np.array([0.26, 0.48, 0.36]) + np.array([2, 8, 5])
        a = (a - 128) * 1.16 + 128
        a = 255.0 * np.power(np.clip(a, 0, 255) / 255.0, 1.22)
        gold = np.array([255, 200, 110], np.float32)
        beam = np.clip(1 - np.abs((xx - W * .22) / (W * .30)), 0, 1) * np.clip(1 - yy / (H * 1.25), 0, 1)
        a = a + beam[..., None] * gold * 0.42
        vig = 1 - r * 0.62
    a = a * vig[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    im = ImageEnhance.Contrast(im).enhance(1.04)
    im = ImageEnhance.Color(im).enhance(1.06)
    im = im.filter(ImageFilter.UnsharpMask(radius=2.0, percent=52, threshold=3))
    return im


def grain(im, amt=0.026):
    a = np.asarray(im).astype(np.float32)
    n = rng.normal(0, 1, (im.height, im.width, 1)).astype(np.float32)
    return Image.fromarray(np.clip(a + n * 255 * amt, 0, 255).astype(np.uint8))


def save(im, name):
    im = grain(im)
    im.save(f"{OUT}/{name}.jpg", quality=94, subsampling=0)
    print(f"{OUT}/{name}.jpg", im.size)


# ---- hoja en esmeralda -------------------------------------------------
save(finish(cover("media/new/b4.png", (830, 30, 1490, 470)), "emerald", 1.16), "leaf")

# ---- hoja sobre lino ---------------------------------------------------
save(finish(cover("media/new/b4.png", (0, 120, 764, 900)), "cream"), "leaf_cream")

# ---- rollo macro -------------------------------------------------------
save(finish(cover("media/new/b3.png", (0, 150, 764, 700)), "cream", 1.03), "roll")

# ---- plato -------------------------------------------------------------
save(finish(cover("media/new/b3.png", (771, 491, 1536, 1024)), "cream", 1.04), "dish")

# ---- frascos sobre lino -----------------------------------------------
# Lienzo crema cálido, frascos multiplicados encima y sombra de contacto.
yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W * 0.5) / (W * 0.80)) ** 2 + ((yy - H * 0.46) / (H * 0.80)) ** 2)
g = np.clip(1 - r, 0, 1)[..., None]
canvas = np.array([253, 247, 233], np.float32) * (0.86 + 0.14 * g)
canvas = canvas * np.array([1.01, 0.995, 0.965])
# haz dorado suave desde la izquierda
beam = np.clip(1 - np.abs((xx - W * 0.22) / (W * 0.42)), 0, 1) * np.clip(1 - yy / (H * 1.35), 0, 1)
canvas = canvas + beam[..., None] * np.array([255, 196, 120], np.float32) * 0.13
canvas = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).convert("RGB")

src = Image.open("media/new/a1.jpg").convert("RGB")
sc = 900 / 731.0                       # alto real de los frascos -> 900 px
src = src.resize((int(src.width * sc), int(src.height * sc)), Image.LANCZOS)

# sombra de contacto
sh = Image.new("L", (W, H), 0)
ImageDraw.Draw(sh).ellipse([W * 0.5 - 620, 1055, W * 0.5 + 130, 1255], fill=255)
sh = sh.filter(ImageFilter.GaussianBlur(70))
sh = np.asarray(sh).astype(np.float32) / 255.0 * 0.30
a = np.asarray(canvas).astype(np.float32) * (1 - sh[..., None])
canvas = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

# composición multiplicativa: el blanco del estudio se vuelve lino
px = int(W * 0.5 - (71 + 959) / 2 * sc)
py = int(H * 0.44 - (179 + 910) / 2 * sc)
region = canvas.crop((px, py, px + src.width, py + src.height))
arr = np.asarray(region).astype(np.float32) * np.asarray(src).astype(np.float32) / 255.0
canvas.paste(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), (px, py))

save(finish(canvas, "cream", 1.0), "jars")
