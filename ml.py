"""
ml.py - mini motion-graphics toolkit (stdlib only).

Pipeline: Python builds an ASS script (libass = vector renderer with Arabic
shaping) -> ffmpeg renders/encodes to MP4 / GIF / WebM.

Everything is keyframe driven with easing, so text, shapes and logos can be
animated precisely: position, scale, rotation, alpha, clipping (reveals),
blur, colour.
"""
import os
import shutil
import subprocess

# ---------------------------------------------------------------- utilities
FPS = 30


def ms(t):
    return max(0, int(round(t * 1000)))


def ass_t(t):
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def clamp(p, a=0.0, b=1.0):
    return max(a, min(b, p))


# ------------------------------------------------------------------- easing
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


def out_back(p, s=1.9):
    p -= 1
    return 1 + (s + 1) * p ** 3 + s * p ** 2


def out_elastic(p):
    import math as _m
    if p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    return 2 ** (-10 * p) * _m.sin((p * 10 - 0.75) * (2 * _m.pi) / 3) + 1


# --------------------------------------------------------------- animation
def anim(t0, t1, fn, step=None):
    """Piecewise-linear \t() chain sampling fn(p) -> transform-tags string."""
    if step is None:
        step = 1.0 / 40
    n = max(1, int(round((t1 - t0) / step)))
    out = []
    for i in range(1, n + 1):
        a = t0 + (t1 - t0) * (i - 1) / n
        b = t0 + (t1 - t0) * i / n
        tag = fn(i / n)
        if tag:
            out.append(f"\\t({ms(a)},{ms(b)},{tag})")
    return "".join(out)


def a_move(t0, t1, x0, y0, x1, y1, ease=out_cubic, step=None):
    def fn(p):
        e = ease(p)
        return f"\\pos({x0 + (x1 - x0) * e:.1f},{y0 + (y1 - y0) * e:.1f})"
    return anim(t0, t1, fn, step)


def a_scale(t0, t1, s0, s1, ease=out_cubic, step=None):
    def fn(p):
        v = s0 + (s1 - s0) * ease(p)
        return f"\\fscx{v:.2f}\\fscy{v:.2f}"
    return anim(t0, t1, fn, step)


def a_rot(t0, t1, r0, r1, ease=out_cubic, step=None):
    def fn(p):
        return f"\\frz{r0 + (r1 - r0) * ease(p):.2f}"
    return anim(t0, t1, fn, step)


def a_alpha(t0, t1, a0, a1, ease=out_cubic, step=None):
    """a = 0 opaco, 1 transparente."""
    def fn(p):
        v = int(round(255 * (a0 + (a1 - a0) * ease(p))))
        return f"\\alpha&H{v:02X}&"
    return anim(t0, t1, fn, step)


def a_clip(t0, t1, box0, box1, ease=out_cubic, step=None):
    def fn(p):
        e = ease(p)
        b = [box0[i] + (box1[i] - box0[i]) * e for i in range(4)]
        return f"\\clip({b[0]:.0f},{b[1]:.0f},{b[2]:.0f},{b[3]:.0f})"
    return anim(t0, t1, fn, step)


def a_blur(t0, t1, b0, b1, ease=out_cubic, step=None):
    def fn(p):
        return f"\\blur{b0 + (b1 - b0) * ease(p):.1f}"
    return anim(t0, t1, fn, step)


def a_spacing(t0, t1, s0, s1, ease=out_cubic, step=None):
    def fn(p):
        return f"\\fsp{s0 + (s1 - s0) * ease(p):.2f}"
    return anim(t0, t1, fn, step)


def a_ca(t0, t1, comp, a0, a1, ease=out_cubic, step=None):
    """Alpha por componente: comp=1 relleno, comp=3 borde."""
    tag = "\\1a" if comp == 1 else "\\3a"

    def fn(p):
        v = int(round(255 * (a0 + (a1 - a0) * ease(p))))
        return f"{tag}&H{v:02X}&"
    return anim(t0, t1, fn, step)


def a_orbit(t0, t1, cx, cy, r, deg0, deg1, ease=lin, step=None):
    """Movimiento circular (para satelites/puntos orbitando)."""
    import math

    def fn(p):
        a = math.radians(deg0 + (deg1 - deg0) * ease(p))
        return f"\\pos({cx + r * math.cos(a):.1f},{cy + r * math.sin(a):.1f})"
    return anim(t0, t1, fn, step)


def hexcol(c):
    """#RRGGBB -> &HBBGGRR&"""
    c = c.lstrip("#")
    return f"&H{c[4:6]}{c[2:4]}{c[0:2]}&"


def ass_alpha(a):
    return f"&H{int(round(255 * clamp(a))):02X}&"


# ------------------------------------------------------------------- scene
STYLE_FMT = ("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
             "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
             "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
             "Alignment, MarginL, MarginR, MarginV, Encoding")


class Scene:
    def __init__(self, w=1080, h=1080, dur=3.0):
        self.w, self.h, self.dur = w, h, dur
        self.styles = []
        self.events = []

    def style(self, name, font, size, color="#FFFFFF", bold=1, spacing=0,
              outline=0, shadow=0, align=5, outline_col="#000000"):
        self.styles.append(
            f"Style: {name},{font},{size},{hexcol(color)},{hexcol(color)},"
            f"{hexcol(outline_col)},{hexcol(outline_col)},{bold},0,0,0,"
            f"100,100,{spacing},0,1,{outline},{shadow},{align},40,40,20,1")
        return name

    def add(self, start, end, style, text, tags="", layer=0):
        self.events.append(
            f"Dialogue: {layer},{ass_t(start)},{ass_t(end)},{style},,0,0,0,,"
            f"{{{tags}}}{text}")

    # ---- primitives -------------------------------------------------
    def text(self, t0, t1, style, body, x, y, tags="", layer=1, an=5):
        self.add(t0, t1, style, body, f"\\an{an}\\pos({x},{y}){tags}", layer)

    def shape(self, t0, t1, drawing, x, y, fill="#FFFFFF", fill_a=0.0,
              bord=0, bord_a=0.0, bord_col="#FFFFFF", tags="", layer=1,
              org=True, blur=0.0):
        t = (f"\\an7\\pos({x},{y})"
             + ("\\org(0,0)" if org else "")
             + f"\\p1\\bord{bord}\\shad0"
             + f"\\1c{hexcol(fill)}\\3c{hexcol(bord_col)}"
             + f"\\1a{ass_alpha(fill_a)}\\3a{ass_alpha(bord_a)}"
             + (f"\\blur{blur}" if blur else "")
             + tags)
        self.add(t0, t1, "Gfx", "{" + t + "}" + drawing, layer)

    def bar(self, t0, t1, x, y, w, h, grow=1.0, color="#FFFFFF", alpha=0.0,
            layer=2, riser=None):
        """Rectángulo que crece (grow=1 izq->der, rl con grow=0)."""
        if grow >= 1:
            d = f"m 0 0 l {w} 0 l {w} {h} l 0 {h}"
            tag = "\\fscx0" + a_scale(t0, t1, 0, 100, riser or out_expo)
        else:
            d = f"m {-w} 0 l 0 0 l 0 {h} l {-w} {h}"
            tag = "\\fscx0" + a_scale(t0, t1, 0, 100, riser or out_expo)
        self.shape(t0, t1, d, x, y, fill=color, fill_a=alpha, tags=tag,
                   layer=layer)

    def render_text(self):
        head = ["[Script Info]", "ScriptType: v4.00+", "WrapStyle: 2",
                "ScaledBorderAndShadow: yes", "YCbCr Matrix: TV.709",
                f"PlayResX: {self.w}", f"PlayResY: {self.h}", "",
                "[V4+ Styles]", STYLE_FMT,
                "Style: Gfx,Noto Sans,40,&H00FFFFFF,&H00FFFFFF,&H00000000,"
                "&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1"]
        head += self.styles
        head += ["", "[Events]",
                 "Format: Layer, Start, End, Style, Name, MarginL, MarginR, "
                 "MarginV, Effect, Text"]
        return "\n".join(head + self.events) + "\n"


# ---------------------------------------------------------------- ffmpeg io
FC_CONF = """<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "fonts.dtd">
<fontconfig>
  <dir>/system/fonts</dir>
  <cachedir>{cache}</cachedir>
</fontconfig>
"""


def ffmpeg_env(cache_dir):
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, "fonts.conf")
    with open(path, "w") as f:
        f.write(FC_CONF.format(cache=cache_dir))
    env = dict(os.environ)
    env["FONTCONFIG_FILE"] = path
    return env


_LAUNCH = {}


def resolve(exe):
    """En Android, los binarios del prefix no se pueden exec directamente
    (EACCES); se lanzan con el linker dinamico."""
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


def run(cmd, env=None, quiet=True):
    cmd = resolve(cmd[0]) + list(cmd[1:])
    r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"ffmpeg failed ({r.returncode}):\n{r.stderr[-4000:]}")
    if not quiet:
        print(r.stderr[-1500:])
    return r


def render_clip(scene, ass_path, out_path, bg="#0E1116", env=None):
    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(scene.render_text())
    vf = f"ass={ass_path}:fontsdir=/system/fonts"
    run(["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-i",
         f"color=c={bg}:s={scene.w}x{scene.h}:r={FPS}:d={scene.dur}",
         "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
         "-pix_fmt", "yuv420p", out_path], env=env)
    return out_path
