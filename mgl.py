"""
mgl.py — Motion Graphics Library (Pillow + numpy + ffmpeg).

Modelo: todo es un Sprite (imagen RGBA) colocado en un Canvas con
posicion / escala / rotacion / opacidad / desenfoque, animado con curvas de
easing. Un Timeline compone escenas y transiciones, y exporta a MP4/WebM/GIF.

Ventajas frente a ASS: composicion real con alfa, degradados, bloom, mascaras,
desenfoques y control tipografico exacto (shaping arabe via raqm).
"""
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ------------------------------------------------------------------ easing
def lin(p):
    return p


def out_cubic(p):
    return 1 - (1 - p) ** 3


def in_cubic(p):
    return p ** 3


def in_out_cubic(p):
    return 4 * p ** 3 if p < 0.5 else 1 - ((-2 * p + 2) ** 3) / 2


def out_quint(p):
    return 1 - (1 - p) ** 5


def out_expo(p):
    return 1.0 if p >= 1 else 1 - 2 ** (-10 * p)


def in_out_expo(p):
    if p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    return 2 ** (20 * p - 10) / 2 if p < 0.5 else (2 - 2 ** (-20 * p + 10)) / 2


def out_back(p, s=1.70158):
    p -= 1
    return 1 + (s + 1) * p ** 3 + s * p ** 2


def out_elastic(p):
    if p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    return 2 ** (-10 * p) * math.sin((p * 10 - 0.75) * (2 * math.pi) / 3) + 1


def spring(t, freq=2.2, damp=6.0):
    """Respuesta tipo muelle 0->1 con rebote."""
    if t <= 0:
        return 0.0
    return 1 - math.exp(-damp * t) * math.cos(freq * 2 * math.pi * t)


def bezier(p, x1, y1, x2, y2):
    """cubic-bezier como en CSS: controla la sensacion del movimiento."""
    if p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    t = p
    for _ in range(12):
        mt = 1 - t
        bx = 3 * mt * mt * t * x1 + 3 * mt * t * t * x2 + t ** 3
        dbx = 3 * mt * mt * x1 + 6 * mt * t * (x2 - x1) + 3 * t * t * (1 - x2)
        if abs(dbx) < 1e-6:
            break
        t -= (bx - p) / dbx
        t = min(max(t, 0.0), 1.0)
    mt = 1 - t
    return 3 * mt * mt * t * y1 + 3 * mt * t * t * y2 + t ** 3


EASE = {
    "linear": lin, "in": in_cubic, "out": out_cubic, "inout": in_out_cubic,
    "out5": out_quint, "expo": out_expo, "expoio": in_out_expo,
    "back": out_back, "elastic": out_elastic,
    "smooth": lambda p: bezier(p, 0.4, 0.0, 0.2, 1.0),
    "snap": lambda p: bezier(p, 0.2, 0.9, 0.1, 1.0),
    "soft": lambda p: bezier(p, 0.33, 0.0, 0.67, 1.0),
    "dramatic": lambda p: bezier(p, 0.7, 0.0, 0.1, 1.0),
}


def ramp(t, t0, t1, e="smooth"):
    """Progreso 0..1 de t dentro de [t0,t1] con easing `e`."""
    if t1 <= t0:
        return 1.0 if t >= t1 else 0.0
    p = min(max((t - t0) / (t1 - t0), 0.0), 1.0)
    f = EASE[e] if isinstance(e, str) else e
    return f(p)


def lerp(a, b, p):
    return a + (b - a) * p


_LAUNCH = {}


def resolve(exe):
    """Android no deja ejecutar binarios del prefix (EACCES): se lanzan con
    el linker dinamico del sistema."""
    import shutil
    if exe in _LAUNCH:
        return _LAUNCH[exe]
    path = shutil.which(exe) or exe
    try:
        subprocess.run([path, "-version"], capture_output=True)
        _LAUNCH[exe] = [path]
        return _LAUNCH[exe]
    except OSError:
        pass
    for linker in ("/system/bin/linker64", "/system/bin/linker"):
        try:
            if subprocess.run([linker, path, "-version"],
                              capture_output=True).returncode == 0:
                _LAUNCH[exe] = [linker, path]
                return _LAUNCH[exe]
        except OSError:
            continue
    raise SystemExit(f"no se pudo ejecutar {exe}")


# ------------------------------------------------------------------ colores
def rgb(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(c[:3])


def rgba(c, a=255):
    return rgb(c) + (int(a),)


# ---------------------------------------------------------------- gradientes
def gradient(w, h, c0, c1, angle=90.0):
    """Degradado lineal en cualquier angulo -> numpy uint8 (h,w,3)."""
    a = math.radians(angle)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = xx * math.cos(a) + yy * math.sin(a)
    u = (u - u.min()) / max(float(np.ptp(u)), 1e-6)
    g = (np.array(rgb(c0), np.float32)[None, None, :] * (1 - u[..., None])
         + np.array(rgb(c1), np.float32)[None, None, :] * u[..., None])
    return g.astype(np.uint8)


def radial_glow(w, h, cx, cy, r, color, power=2.0, alpha=1.0):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / max(r, 1.0)
    a = np.clip(1.0 - d, 0, 1) ** power * 255.0 * alpha
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = np.array(rgb(color), np.uint8)
    out[..., 3] = a.astype(np.uint8)
    return Image.fromarray(out, "RGBA")


# ------------------------------------------------------------------ sprites
class Sprite:
    """Imagen RGBA con punto de anclaje relativo (0..1).

    `base` deja construir la imagen en pequeño y estirarla al dibujar
    (util para resplandores: mismo resultado, mucho mas rapido).
    Cachea la version ya transformada para que animar sea barato.
    """

    def __init__(self, img, ax=0.5, ay=0.5, base=1.0):
        self.img = img
        self.ax, self.ay = ax, ay
        self.base = base
        self.w, self.h = img.size
        self._c = {}

    def _processed(self, scale, rot, alpha, blur):
        key = (round(scale * self.base, 2), round(rot, 1),
               round(alpha, 2), round(blur, 1))
        img = self._c.get(key)
        if img is not None:
            return img
        img = self.img
        s = scale * self.base
        if abs(s - 1.0) > 1e-3:
            nw = max(1, int(img.width * s))
            nh = max(1, int(img.height * s))
            img = img.resize((nw, nh), Image.LANCZOS)
        if abs(rot) > 1e-3:
            img = img.rotate(rot, resample=Image.BICUBIC, expand=True)
        if alpha < 0.999:
            img = img.copy()
            img.putalpha(img.getchannel("A").point(lambda v: int(v * alpha)))
        if blur > 0.05:
            img = img.filter(ImageFilter.GaussianBlur(blur))
        if len(self._c) > 300:
            self._c.clear()
        self._c[key] = img
        return img

    def draw(self, canvas, x, y, scale=1.0, rot=0.0, alpha=1.0, blur=0.0,
             anchor=None):
        if alpha <= 0.003 or scale <= 0.002:
            return
        img = self._processed(scale, rot, alpha, blur)
        ax, ay = anchor if anchor else (self.ax, self.ay)
        px = int(round(x - img.width * ax))
        py = int(round(y - img.height * ay))
        composite(canvas, img, px, py)


def composite(canvas, img, px, py):
    """alpha_composite pero recortando al area del sprite (mucho mas rapido)."""
    cw, ch = canvas.size
    iw, ih = img.size
    x0, y0 = max(0, px), max(0, py)
    x1, y1 = min(cw, px + iw), min(ch, py + ih)
    if x1 <= x0 or y1 <= y0:
        return
    ox, oy = x0 - px, y0 - py
    region = canvas.crop((x0, y0, x1, y1))
    region.alpha_composite(img.crop((ox, oy, ox + (x1 - x0), oy + (y1 - y0))))
    canvas.paste(region, (x0, y0))


def shape_sprite(w, h, painter, ss=3):
    """Dibuja una figura a `ss`x y la reduce (antialias limpio)."""
    img = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    painter(d, ss)
    return Sprite(img.resize((w, h), Image.LANCZOS))


def filled(mask_img, fill):
    """Colorea una mascara L con color solido o degradado numpy."""
    w, h = mask_img.size
    if isinstance(fill, np.ndarray):
        col = Image.fromarray(fill, "RGB").convert("RGBA")
        col = col.resize((w, h))
    else:
        col = Image.new("RGBA", (w, h), rgba(fill))
    col.putalpha(mask_img)
    return col


# ------------------------------------------------------------------- texto
class Fonts:
    def __init__(self, base):
        self.base = base
        self.cache = {}

    def __call__(self, name, size, weight=None):
        key = (name, size, weight)
        if key in self.cache:
            return self.cache[key]
        path = os.path.join(self.base, name)
        f = ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)
        if weight is not None:
            try:
                f.set_variation_by_axes([weight])
            except Exception:
                pass
        self.cache[key] = f
        return f


def text_mask(text, font, spacing=0.0, pad=None):
    """Mascara L ajustada al texto (shaping arabe correcto)."""
    probe = ImageDraw.Draw(Image.new("L", (8, 8)))
    if spacing:
        widths = [probe.textlength(ch, font=font) for ch in text]
        tw = int(sum(widths) + spacing * (len(text) - 1)) + 4
        asc, desc = font.getmetrics()
        img = Image.new("L", (max(tw, 4), asc + desc + 4), 0)
        d = ImageDraw.Draw(img)
        x = 2.0
        for ch, cw in zip(text, widths):
            d.text((x, 2), ch, font=font, fill=255)
            x += cw + spacing
        return img
    box = probe.textbbox((0, 0), text, font=font, anchor="la")
    tw, th = box[2] - box[0] + 4, box[3] - box[1] + 4
    img = Image.new("L", (int(tw), int(th)), 0)
    ImageDraw.Draw(img).text((2 - box[0], 2 - box[1]), text, font=font, fill=255)
    return img


def text_sprite(text, font, fill, spacing=0.0):
    return Sprite(filled(text_mask(text, font, spacing), fill))


def text_width(text, font, spacing=0.0):
    if not spacing:
        return font.getlength(text)
    return sum(font.getlength(ch) for ch in text) + spacing * (len(text) - 1)


def cached(fn):
    """Memoiza sprites: el texto y las figuras se rasterizan una sola vez."""
    store = {}

    def wrapper(*args, **kw):
        key = (args, tuple(sorted(kw.items())))
        if key not in store:
            store[key] = fn(*args, **kw)
        return store[key]
    return wrapper


# ------------------------------------------------------------------ efectos
def bloom(img, thresh=170, radius=28, amount=0.55):
    """Resplandor sobre las zonas claras (look cinematografico)."""
    a = np.asarray(img.convert("RGB"), np.float32) / 255.0
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    m = np.clip((lum - thresh / 255.0) * 3.0, 0, 1)[..., None]
    hi = Image.fromarray((a * m * 255).astype(np.uint8))
    hi = hi.filter(ImageFilter.GaussianBlur(radius))
    b = np.asarray(hi, np.float32) / 255.0
    out = np.clip(a + b * amount, 0, 1)
    return Image.fromarray((out * 255).astype(np.uint8))


def vignette(img, strength=0.45, power=2.2):
    w, h = img.size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = w / 2, h / 2
    d = np.sqrt(((xx - cx) / cx) ** 2 + ((yy - cy) / cy) ** 2) / 1.414
    v = 1.0 - strength * np.clip(d, 0, 1) ** power
    a = np.asarray(img.convert("RGB"), np.float32) * v[..., None]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def grain(img, amount=6, seed=0):
    rng = np.random.default_rng(seed)
    a = np.asarray(img.convert("RGB"), np.float32)
    n = rng.normal(0, amount, a.shape[:2])[..., None]
    return Image.fromarray((a + n).clip(0, 255).astype(np.uint8))


def blur_img(img, r):
    return img.filter(ImageFilter.GaussianBlur(r))


# -------------------------------------------------------------- transiciones
def transition_mask(kind, w, h, p, soft=60):
    """Mascara L (255 = entra la escena nueva)."""
    if kind == "fade":
        g = np.full((h, w), int(255 * p), np.uint8)
        return Image.fromarray(g, "L")
    if kind in ("wipe_rl", "wipe_lr", "wipe_up", "wipe_down"):
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        if kind == "wipe_lr":
            coord, edge = xx, p * (w + soft) - soft
        elif kind == "wipe_rl":
            coord, edge = w - xx, p * (w + soft) - soft
        elif kind == "wipe_up":
            coord, edge = h - yy, p * (h + soft) - soft
        else:
            coord, edge = yy, p * (h + soft) - soft
        g = np.clip((edge - coord) / soft, 0, 1) * 255
        return Image.fromarray(g.astype(np.uint8), "L")
    if kind == "circle":
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        cx, cy = w / 2, h / 2
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        rmax = math.hypot(cx, cy)
        g = np.clip((p * (rmax + 80) - d) / 80, 0, 1) * 255
        return Image.fromarray(g.astype(np.uint8), "L")
    raise ValueError(kind)


# ------------------------------------------------------------------ escenas
class Scene:
    """Una escena = duracion + funcion que pinta en un canvas RGBA."""

    def __init__(self, dur, draw, bg=None, transition="fade", trans_dur=0.6,
                 zoom=(1.0, 1.0)):
        self.dur = dur
        self.zoom = zoom
        self._draw = draw
        self.bg = bg
        self.transition = transition
        self.trans_dur = trans_dur

    def render(self, t, w, h):
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        if self.bg is not None:
            img.alpha_composite(self.bg if isinstance(self.bg, Image.Image)
                                else Image.new("RGBA", (w, h), rgba(self.bg)))
        self._draw(img, t)
        z0, z1 = self.zoom
        if abs(z1 - z0) > 1e-3:
            z = z0 + (z1 - z0) * min(max(t / self.dur, 0.0), 1.0)
            img = camera(img, z)
        return img


def camera(img, z):
    """Zoom de camara alrededor del centro (drift cinematografico)."""
    w, h = img.size
    nw, nh = int(w * z), int(h * z)
    big = img.resize((nw, nh), Image.BILINEAR)
    left, top = (nw - w) // 2, (nh - h) // 2
    return big.crop((left, top, left + w, top + h))


class Timeline:
    def __init__(self, w, h, fps=30, bg="#0B0E13"):
        self.w, self.h, self.fps = w, h, fps
        self.bg = bg
        self.scenes = []

    def add(self, scene):
        self.scenes.append(scene)
        return scene

    @property
    def dur(self):
        total = 0.0
        for i, s in enumerate(self.scenes):
            total += s.dur - (s.trans_dur if i else 0.0)
        return total

    def _starts(self):
        starts, t = [], 0.0
        for i, s in enumerate(self.scenes):
            if i:
                t -= s.trans_dur
            starts.append(t)
            t += s.dur
        return starts

    def frame(self, t):
        w, h = self.w, self.h
        base = Image.new("RGBA", (w, h), rgba(self.bg))
        starts = self._starts()
        for i, s in enumerate(self.scenes):
            st = starts[i]
            if not (st <= t < st + s.dur):
                continue
            nxt = self.scenes[i + 1] if i + 1 < len(self.scenes) else None
            if nxt and t >= st + s.dur - s.trans_dur:
                p = ramp(t, st + s.dur - s.trans_dur, st + s.dur,
                         nxt.transition_ease if hasattr(nxt, "transition_ease")
                         else "inout")
                a = s.render(t - st, w, h)
                b = nxt.render(t - (st + s.dur - s.trans_dur), w, h)
                base.alpha_composite(a)
                m = transition_mask(nxt.transition, w, h, p)
                b.putalpha(Image.composite(b.getchannel("A"), Image.new("L", (w, h), 0), m))
                base.alpha_composite(b)
            else:
                base.alpha_composite(s.render(t - st, w, h))
        return base

    def render_frames(self):
        n = int(round(self.dur * self.fps))
        for i in range(n):
            yield i, self.frame(i / self.fps)

    def export(self, path, post=True, out_dir=None, crf=20):
        out_dir = out_dir or os.path.dirname(path) or "."
        total = int(round(self.dur * self.fps))
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo",
               "-pix_fmt", "rgb24", "-s", f"{self.w}x{self.h}",
               "-r", str(self.fps), "-i", "-",
               "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
               "-pix_fmt", "yuv420p", "-movflags", "+faststart", path]
        cmd = resolve("ffmpeg") + cmd[1:]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for i, fr in self.render_frames():
            img = fr.convert("RGB")
            if post:
                img = bloom(img, 175, 30, 0.45)
                img = vignette(img, 0.4)
                img = grain(img, 3.5, i)
            p.stdin.write(img.tobytes())
        p.stdin.close()
        if p.wait() != 0:
            raise SystemExit("ffmpeg fallo al exportar")
        return path


def to_webm(mp4, out, crf=32):
    subprocess.run(resolve("ffmpeg") + ["-y", "-v", "error", "-i", mp4,
                    "-c:v", "libvpx-vp9", "-crf", str(crf), "-b:v", "0",
                    "-row-mt", "1", "-cpu-used", "2", "-pix_fmt", "yuv420p",
                    "-an", out], check=True)


def to_gif(mp4, out, fps=20, width=600, colors=128):
    vf = (f"fps={fps},scale={width}:-1:flags=lanczos,split[a][b];"
          f"[a]palettegen=max_colors={colors}:stats_mode=diff[p];"
          f"[b][p]paletteuse=dither=sierra2_4a:diff_mode=rectangle")
    subprocess.run(resolve("ffmpeg") + ["-y", "-v", "error", "-i", mp4,
                    "-vf", vf, "-loop", "0", out], check=True)


def contact_sheet(tl, times, path, cols=3, scale=0.36, post=False):
    thumbs = []
    for t in times:
        img = tl.frame(t).convert("RGB")
        if post:
            img = vignette(bloom(img, 175, 30, 0.45), 0.4)
        img = img.resize((int(tl.w * scale), int(tl.h * scale)), Image.LANCZOS)
        thumbs.append(img)
    rows = (len(thumbs) + cols - 1) // cols
    tw, th = thumbs[0].size
    sheet = Image.new("RGB", (tw * cols, th * rows), (8, 10, 14))
    for i, im in enumerate(thumbs):
        sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
    sheet.save(path)
    return path
