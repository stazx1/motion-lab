"""reel2.py — reel de demostracion con el motor mgl (Pillow + numpy)."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw

import mgl
from mgl import (Fonts, Sprite, Scene, Timeline, text_sprite, text_mask,
                 text_width, shape_sprite, filled, gradient, radial_glow,
                 rgba, ramp, lerp, contact_sheet)

W = H = int(os.environ.get("SIZE", "1080"))
FPS = int(os.environ.get("FPS", "30"))
INK = os.environ.get("INK", "#06080D")
PAPER = "#F4F8FB"
MINT = os.environ.get("ACCENT", "#5EEAD4")
MINT_D = "#22B8A0"
VIOLET = "#A78BFA"
DIM = "#7E8FA0"

HERE = os.path.dirname(os.path.abspath(__file__))
F = Fonts(os.path.join(HERE, "fonts"))
AR_B = "IBMPlexSansArabic-Bold.ttf"
AR_M = "Tajawal-Medium.ttf"
AR_R = "IBMPlexSansArabic-Regular.ttf"
LAT = "SpaceGrotesk[wght].ttf"


# ------------------------------------------------------------------ helpers
def hex_pts(r, rot=-90.0):
    return [(r * math.cos(math.radians(rot + 60 * i)),
             r * math.sin(math.radians(rot + 60 * i))) for i in range(6)]


def hex_path(r, rot=-90.0, close=True):
    p = hex_pts(r, rot)
    d = "m %.2f %.2f " % p[0] + " ".join("l %.2f %.2f" % q for q in p[1:])
    return d + (" l %.2f %.2f" % p[0] if close else "")


def partial(pts, p, close=True):
    """Devuelve los puntos recorridos hasta la fraccion p del perimetro."""
    seq = pts + ([pts[0]] if close else [])
    segs = [math.dist(seq[i], seq[i + 1]) for i in range(len(seq) - 1)]
    total = sum(segs)
    target = total * max(0.0, min(1.0, p))
    out, acc = [seq[0]], 0.0
    for i, s in enumerate(segs):
        if acc + s >= target:
            f = (target - acc) / s if s else 0
            a, b = seq[i], seq[i + 1]
            out.append((lerp(a[0], b[0], f), lerp(a[1], b[1], f)))
            return out
        acc += s
        out.append(seq[i + 1])
    return out


def stroke_sprite(pts, width, color, size=520, ss=3):
    """Trazo con uniones redondeadas (para dibujo progresivo)."""
    def paint(d, k):
        if len(pts) < 2:
            return
        d.line([(x * k + size * ss / 2, y * k + size * ss / 2) for x, y in pts],
               fill=rgba(color), width=int(width * k), joint="curve")
        r = width * k / 2
        for x, y in (pts[0], pts[-1]):
            cx, cy = x * k + size * ss / 2, y * k + size * ss / 2
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=rgba(color))
    return shape_sprite(size, size, paint, ss=ss)


_stroke_cache = {}


def hex_stroke(r, width, color, p, size=520, ss=3):
    key = (r, width, color, round(p, 3), size)
    if key not in _stroke_cache:
        _stroke_cache[key] = stroke_sprite(partial(hex_pts(r), p, True),
                                           width, color, size, ss)
    return _stroke_cache[key]


def grad_text(text, font, c0, c1, angle=110.0):
    m = text_mask(text, font)
    g = gradient(m.width, m.height, c0, c1, angle)
    return Sprite(filled(m, g))


@mgl.cached
def grad_text_c(text, font, c0, c1, angle=110.0):
    return grad_text(text, font, c0, c1, angle)


@mgl.cached
def txt(text, font, color):
    return text_sprite(text, font, color)


@mgl.cached
def hex_fill(r, color, alpha, size=520):
    def paint(d, k):
        c = size * k / 2
        d.polygon([(x * k + c, y * k + c) for x, y in hex_pts(r)], fill=rgba(color, alpha))
    return shape_sprite(size, size, paint, ss=3)


@mgl.cached
def ring_sprite(d, width, color, ss=3):
    return shape_sprite(d, d, lambda g, k: g.ellipse(
        [2 * k, 2 * k, (d - 2) * k, (d - 2) * k], outline=rgba(color),
        width=max(1, int(width * k))), ss=ss)


@mgl.cached
def bar_sprite(w, h, color, radius=0):
    def paint(dr, k):
        box = [0, 0, w * k, h * k]
        if radius:
            dr.rounded_rectangle(box, radius=radius * k, fill=rgba(color))
        else:
            dr.rectangle(box, fill=rgba(color))
    return shape_sprite(w, h, paint, ss=3)


def line_words(words, font, cx, cy, gap=1.0):
    """Coloca palabras en RTL y devuelve [(sprite, x)] con y centrada."""
    ws = [font.getlength(w) for w in words]
    sp = font.getlength(" ") * gap
    total = sum(ws) + sp * (len(words) - 1)
    x = cx + total / 2
    out = []
    for w, wd in zip(words, ws):
        out.append((w, x - wd / 2))
        x -= wd + sp
    return out, cy


def dot_grid(w, h, step=54, color=(255, 255, 255), alpha=8):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for y in range(step, h, step):
        for x in range(step, w, step):
            d.ellipse([x - 1.2, y - 1.2, x + 1.2, y + 1.2],
                      fill=rgba(color, alpha))
    return Sprite(img)


GRID = None
GLOW_MINT = None
GLOW_VIOLET = None


def glow_sprite(radius, color, power=2.2, alpha=0.5, down=3.0):
    """Resplandor circular centrado, rasterizado pequeño y estirado (rapido)."""
    r = radius / down
    size = int(r * 2.4)
    c = size / 2
    return Sprite(radial_glow(size, size, c, c, r, color, power, alpha),
                  base=down)


def init_assets():
    global GRID, GLOW_MINT, GLOW_VIOLET
    GRID = dot_grid(W, H, 54, (255, 255, 255), 9)
    GLOW_MINT = glow_sprite(620, MINT, 2.2, 0.5)
    GLOW_VIOLET = glow_sprite(640, VIOLET, 2.2, 0.5)


# ---------------------------------------------------------------- escena 1
def scene_open():
    head = F(AR_B, 118)
    sub = F(AR_M, 46)
    tag = F(LAT, 24, 600)
    words = os.environ.get("HEADLINE", "هوية تتحرك").split()
    subline = os.environ.get("SUBLINE", "بسيطة، نظيفة، حيّة")

    def draw(img, t):
        a = ramp(t, 0.0, 0.7)
        GLOW_MINT.draw(img, 470, 380, alpha=0.9 * a, scale=1.0 + 0.03 * t)
        GLOW_VIOLET.draw(img, 700, 760, alpha=0.75 * a, scale=1.0 + 0.03 * t)
        GRID.draw(img, W, H, alpha=0.5 * a)

        # anillo hexagonal dibujandose
        p = ramp(t, 0.15, 1.15, "smooth")
        if p > 0:
            s = hex_stroke(168, 9, MINT, p)
            s.draw(img, 540, 402, rot=-18 * (1 - p), alpha=1.0)

        # nucleo con rebote
        q = ramp(t, 0.78, 1.5, "back")
        if q > 0:
            hex_fill(104, MINT, 38).draw(img, 540, 402,
                                         scale=lerp(0.7, 1, q),
                                         alpha=min(1, q * 2))
            m = F(LAT, 96, 700)
            ms = txt("M", m, MINT)
            ms.draw(img, 540, 404, scale=lerp(0.55, 1.0, q), alpha=min(1, q * 1.6))

        # titular palabra por palabra
        placed, cy = line_words(words, head, 540, 690)
        for i, (word, x) in enumerate(placed):
            d = i * 0.09
            k = ramp(t, 1.15 + d, 1.85 + d, "expo")
            if k <= 0:
                continue
            sp = grad_text_c(word, head, PAPER, "#9FE9DC", 100)
            sp.draw(img, x, cy + lerp(46, 0, k), alpha=k,
                    blur=max(0.0, 9 * (1 - k)))

        # linea + subtitulo
        g = ramp(t, 1.95, 2.55, "expo")
        if g > 0:
            bw = int(240 * g)
            bar = Image.new("RGBA", (max(bw, 3), 5), rgba(MINT, 230))
            img.alpha_composite(bar, (int(540 - bw / 2), 744))
        k = ramp(t, 2.15, 2.65)
        if k > 0:
            txt(subline, sub, rgba(DIM)).draw(
                img, 540, 838, alpha=k, scale=lerp(0.96, 1, k))
            txt("MOTION  ·  IDENTITY", tag, rgba(MINT)).draw(
                img, 540, 1004, alpha=0.55 * k)

    return Scene(3.3, draw, bg=INK, transition="fade", trans_dur=0.6,
                 zoom=(1.0, 1.045))


# ---------------------------------------------------------------- escena 2
def scene_moves():
    big = F(AR_B, 132)
    small = F(AR_M, 44)

    rings = [ring_sprite(720, 2, rgba(MINT, 40))]

    def draw(img, t):
        a = ramp(t, 0.0, 0.6)
        GLOW_VIOLET.draw(img, 850, 210, alpha=0.85 * a)
        GLOW_MINT.draw(img, 200, 880, alpha=0.9 * a)
        r = rings[0]
        r.draw(img, 540, 470, scale=lerp(0.9, 1.05, t / 3.2), rot=20 * t,
               alpha=0.55 * a)

        for i, (word, t0, ease) in enumerate([("انتقالات", 0.10, "expo"),
                                              ("ناعمة", 0.34, "expo")]):
            k = ramp(t, t0, t0 + 0.75, ease)
            if k <= 0:
                continue
            sp = grad_text_c(word, big, PAPER, "#8FE3D6", 120 + i * 20)
            sp.draw(img, 540, (395 if i == 0 else 545) + lerp(52, 0, k),
                    alpha=k, blur=max(0.0, 12 * (1 - k)))

        # barrido de luz
        s = ramp(t, 0.95, 2.3, "inout")
        if 0 < s < 1:
            x = lerp(1400, -320, s)
            bar_sprite(150, 560, (255, 255, 255, 255), 75).draw(
                img, x, 470, alpha=0.5, blur=26)

        g = ramp(t, 1.25, 1.95, "expo")
        if g > 0:
            w = int(460 * g)
            img.alpha_composite(Image.new("RGBA", (max(w, 3), 3), rgba(MINT, 70)),
                                (int(540 - w / 2), 678))
        k = ramp(t, 1.45, 2.05)
        if k > 0:
            txt("منحنيات، إيقاع، تنفّس", small, rgba(DIM)).draw(
                img, 540, 762, alpha=k)

    return Scene(3.2, draw, bg=INK, transition="circle", trans_dur=0.65,
                 zoom=(1.04, 1.0))


# ---------------------------------------------------------------- escena 3
def scene_loop():
    word = F(AR_B, 120)
    cap = F(LAT, 26, 600)
    sub = F(AR_M, 38)

    def draw(img, t):
        GLOW_MINT.draw(img, 540, 412, alpha=0.95)
        ring = ring_sprite(550, 3, rgba(MINT, 60))
        ring2 = ring_sprite(464, 2, rgba(VIOLET, 45))

        q = ramp(t, 0.0, 0.8, "back")
        breath = 1.0 + 0.015 * math.sin(2 * math.pi * t / 2.9)
        ring.draw(img, 540, 412, scale=lerp(0.8, 1, q) * breath, alpha=q)
        ring2.draw(img, 540, 412, scale=lerp(0.7, 1, q) * (2 - breath), alpha=q * 0.9)

        core = hex_stroke(150, 8, MINT, ramp(t, 0.1, 0.7, "smooth"))
        core.draw(img, 540, 412, alpha=1)
        f = F(LAT, 108, 700)
        txt("M", f, MINT).draw(img, 540, 432,
                                       scale=lerp(0.6, 1, ramp(t, 0.45, 1.0, "back")),
                                       alpha=ramp(t, 0.45, 0.95))

        k = ramp(t, 1.0, 1.75, "expo")
        if k > 0:
            grad_text_c(os.environ.get("WORDMARK", "شعارك يتحرك"), word, PAPER, "#9FE9DC", 100).draw(
                img, 540, 772 + lerp(40, 0, k), alpha=k,
                blur=max(0, 10 * (1 - k)))
        k2 = ramp(t, 1.5, 2.1)
        if k2 > 0:
            txt("MP4  ·  WEBM  ·  GIF", cap, rgba(MINT)).draw(
                img, 540, 902, alpha=0.85 * k2)
            txt("مصمّم ليُكرَّر بلا نهاية", sub, rgba(DIM)).draw(
                img, 540, 956, alpha=0.7 * k2)

    return Scene(2.9, draw, bg=INK, transition="wipe_rl", trans_dur=0.6,
                 zoom=(1.0, 1.03))


def build():
    init_assets()
    tl = Timeline(W, H, FPS, bg=INK)
    tl.add(scene_open())
    tl.add(scene_moves())
    tl.add(scene_loop())
    return tl


if __name__ == "__main__":
    tl = build()
    out = os.path.join(HERE, "out")
    os.makedirs(out, exist_ok=True)
    print("duracion", round(tl.dur, 2), "s")
    if "--preview" in sys.argv:
        times = [0.7, 1.5, 2.3, 3.6, 4.6, 5.6, 6.6, 7.4, 8.2]
        contact_sheet(tl, times, os.path.join(out, "sheet2.png"), cols=3, post=True)
        print("sheet2.png ok")
    else:
        mp4 = os.path.join(out, "reel2.mp4")
        tl.export(mp4, crf=int(os.environ.get("CRF", "20")))
        print("reel2.mp4 ok")
        if "--all" in sys.argv and os.environ.get("FORMATS", "all") != "mp4":
            mgl.to_webm(mp4, os.path.join(out, "reel2.webm"))
            print("reel2.webm ok")
            mgl.to_gif(mp4, os.path.join(out, "reel2.gif"))
            print("reel2.gif ok")
            poster = tl.frame(2.4).convert("RGB")
            poster = mgl.vignette(mgl.bloom(poster, 175, 30, 0.45), 0.4)
            poster.save(os.path.join(out, "reel2_poster.png"))
            print("reel2_poster.png ok")
