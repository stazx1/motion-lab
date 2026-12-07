"""الراسم: خط زمني ← إطارات ← ffmpeg عبر stdin (بلا ملفات PNG).

    python3 -m anim render stories/fight.json --preview
    python3 -m anim render stories/fight.json --final --audio audio/mix.wav
"""
import math
import os
import subprocess
import sys
import time

from . import director, rig
from .paint import Canvas, ACCENT, PAPER

PRESETS = {
    # معاينة: إيقاع وتخطيط فقط
    "preview": dict(size=(854, 480), ss=2, fps=15, crf=27, preset="ultrafast"),
    # مسودة: ١٠٨٠p بلا تنعيم — أسرع ٤×، كافية لمراجعة الحركة
    "fast": dict(size=(1920, 1080), ss=1, fps=24, crf=24, preset="veryfast"),
    # نهائي: ١٠٨٠p مع تنعيم ٢×
    "final": dict(size=(1920, 1080), ss=2, fps=24, crf=20, preset="veryfast"),
}


def shake_of(show, t):
    """اهتزاز قصير بعد كل مؤثر — بلا عشوائية حتى يكون الرندر قابل للتكرار."""
    for t0, kind, x, y in show.fx:
        dt = t - t0
        if 0 <= dt <= .22:
            k = (1 - dt / .22) ** 2
            return (math.sin(dt * 90) * 9 * k, math.cos(dt * 71) * 6 * k)
    return (0.0, 0.0)


def frame(show, t, c, preset):
    W, Hh = c.W, c.Hh
    c.paper(show.story.get("bg_color", PAPER))
    z, cx, cy = show.cam_at(t)
    shx, shy = shake_of(show, t)
    c.set_cam(z, cx, cy, shx, shy)
    G = show.ground_y
    c.ground(G)
    order = sorted(show.figs.values(), key=lambda f: 0)
    for f in order:
        H = show.H_of(f)
        c.shadow(c.px(f.x_at(t)), c.py(G), H * .55 * z)
    wraps = show.wraps_at(t)
    passers = show.passes_at(t)
    deferred = []
    style = show.story.get("style", "stick")
    order = sorted(order, key=lambda f: 1 if f.id in passers else 0)   # الماشي خلف
    for f in order:
        H = show.H_of(f)
        Gf = G
        if f.id in passers:                 # عمق: أصغر قليلًا وأعلى ٤px
            H = H * .96
            Gf = G - 4
        f_ground = Gf
        if any(f.id in pr and (pr - {f.id}) for pr in wraps):
            c.figure(f.x_at(t), f_ground, H, f.pose_at(t), f.look, facing=f.facing,
                     talk=f.talk_at(t), expr=f.expr_at(t), style=style, part="body")
            deferred.append((f, f_ground, H))
        else:
            c.figure(f.x_at(t), f_ground, H, f.pose_at(t), f.look, facing=f.facing,
                     talk=f.talk_at(t), expr=f.expr_at(t), style=style)
    for f, fg, H in deferred:               # الأذرع فوق الجميع = التفاف حقيقي
        c.figure(f.x_at(t), fg, H, f.pose_at(t), f.look, facing=f.facing,
                 talk=f.talk_at(t), expr=f.expr_at(t), style=style, part="arms")
    for t0, kind, x, y in show.fx:
        dt = t - t0
        if 0 <= dt <= .45:
            p = dt / .45
            if kind == "spark":
                c.spark(c.px(x), c.py(y), p)
            elif kind == "puff":
                c.puff(c.px(x), c.py(y), p)
    active = [(c0, c1, who, txt) for c0, c1, who, txt in show.captions if c0 <= t <= c1]
    if active:
        c.caption(active[-1][3], active[-1][2])
    if show.title and preset.get("title", True):
        c.title(show.title)


def pipe(show, preset="preview", limit=None):
    """يبثّ إطارات rawvideo إلى stdout — للإعداد الذي لا يسمح بتشغيل ffmpeg من بايثون."""
    p = PRESETS[preset]
    W, Hh = p["size"]
    show.W, show.Hh = W, Hh
    show.ground_y = int(Hh * 0.87)
    fps = p["fps"]
    dur = show.duration if limit is None else min(limit, show.duration)
    total = max(1, int(round(dur * fps)))
    c = Canvas(W, Hh, ss=p["ss"])
    out = sys.stdout.buffer
    t0 = time.time()
    for i in range(total):
        frame(show, i / fps, c, p)
        out.write(c.rgb_bytes())
    out.flush()
    sys.stderr.write(f"\n  {total} إطار · {time.time() - t0:.1f}ث · "
                     f"{total / max(1e-6, time.time() - t0):.1f} إطار/ث\n")


def render(show, preset="preview", out=None, audio=None, limit=None, quiet=False):
    p = dict(PRESETS[preset])
    W, Hh = p["size"]
    show.W, show.Hh = W, Hh
    show.ground_y = int(Hh * 0.87)
    fps = p["fps"]
    dur = show.duration if limit is None else min(limit, show.duration)
    total = max(1, int(round(dur * fps)))
    out = out or os.path.join("renders", f"{os.path.basename(show.story.get('_path', 'clip'))}.mp4")

    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{Hh}", "-r", str(fps), "-i", "-"]
    if audio:
        cmd += ["-i", audio, "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", p["preset"], "-crf", str(p["crf"]),
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", out]
    if os.path.dirname(out):
        os.makedirs(os.path.dirname(out), exist_ok=True)

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE)
    c = Canvas(W, Hh, ss=p["ss"])
    t_start = time.time()
    for i in range(total):
        t = i / fps
        frame(show, t, c, p)
        proc.stdin.write(c.rgb_bytes())
        if not quiet and i % max(1, total // 10) == 0:
            el = time.time() - t_start
            rate = (i + 1) / el if el else 0
            sys.stdout.write(f"\r  {i + 1}/{total} · {rate:.1f} إطار/ث · "
                             f"باقي {(total - i - 1) / rate if rate else 0:.0f}ث ")
            sys.stdout.flush()
    proc.stdin.close()
    err = proc.stderr.read().decode(errors="ignore")
    code = proc.wait()
    if code:
        print("\nffmpeg:", err[-800:])
        raise SystemExit(code)
    el = time.time() - t_start
    if not quiet:
        print(f"\r  تم: {out} · {dur:.1f}ث · {total} إطار · {el:.1f}ث "
              f"({total / el:.1f} إطار/ث)      ")
    return out, el, total
