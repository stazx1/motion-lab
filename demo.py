"""reel de demostracion: 3 escenas + transiciones xfade -> mp4 / webm / gif."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ml import (Scene, a_move, a_scale, a_rot, a_alpha, a_clip, a_blur,
                a_spacing, a_ca, a_orbit, out_cubic, out_back, out_expo,
                in_out_cubic, out_quint, lin, render_clip, ffmpeg_env, run)

W = H = 1080
BG = "0E1116"
ACCENT = "#5EEAD4"
ACCENT2 = "#8FA8FF"
INK = "#F2F6F9"
DIM = "#8FA3B0"
CLIP = 3.0
TR = 0.55


def hexagon(r):
    pts = [(r * math.cos(math.radians(60 * i - 90)),
            r * math.sin(math.radians(60 * i - 90))) for i in range(6)]
    d = "m " + " l ".join(f"{x:.2f} {y:.2f}" for x, y in pts)
    return d + f" l {pts[0][0]:.2f} {pts[0][1]:.2f}"


def ellipse(rx, ry):
    return (f"m {-rx} 0 b {-rx} {-ry} {rx} {-ry} {rx} 0 "
            f"b {rx} {ry} {-rx} {ry} {-rx} 0")


def glow(sc, t0, t1, x, y, rx, ry, color=ACCENT, a=0.80, blur=110):
    sc.shape(t0, t1, ellipse(rx, ry), x, y, fill=color, fill_a=a, blur=blur,
             layer=0)


# ---------------------------------------------------------------- escena 1
def scene_one():
    sc = Scene(W, H, CLIP)
    sc.style("Head", "Noto Naskh Arabic", 104, INK, bold=1, spacing=-2)
    sc.style("Sub", "Noto Naskh Arabic", 42, DIM)
    sc.style("Tag", "Noto Sans", 21, ACCENT, bold=1, spacing=9)

    glow(sc, 0.0, CLIP, 540, 430, 380, 380, ACCENT, 0.82, 120)
    glow(sc, 0.2, CLIP, 540, 430, 190, 190, ACCENT, 0.70, 70)

    # anillo hexagonal: entra con overshoot y rotacion
    sc.shape(0.15, CLIP, hexagon(152), 540, 430, fill=ACCENT, fill_a=1.0,
             bord=7, bord_a=1.0, bord_col=ACCENT,
             tags="\\fscx0\\fscy0"
                  + a_scale(0.15, 0.95, 0, 100, out_back)
                  + a_ca(0.15, 0.55, 3, 1, 0.0)
                  + a_rot(0.15, 1.0, -60, 0, out_cubic), layer=2)
    # satelite orbitando (movimiento circular real)
    sc.shape(0.6, CLIP, ellipse(9, 9), 540, 430, fill=ACCENT, fill_a=0.0,
             tags="\\blur2" + a_orbit(0.6, CLIP, 540, 430, 152, -90, 210, lin)
                  + a_ca(0.6, 1.2, 1, 1, 0.0), layer=4)
    # nucleo
    sc.shape(0.5, CLIP, hexagon(96), 540, 430, fill=ACCENT, fill_a=0.18,
             tags="\\fscx0\\fscy0"
                  + a_scale(0.5, 1.15, 0, 100, out_back), layer=3)
    sc.shape(0.75, CLIP, hexagon(34), 540, 430, fill=ACCENT, fill_a=0.0,
             tags="\\fscx0\\fscy0" + a_scale(0.75, 1.3, 0, 100, out_back),
             layer=4)

    # titular (reveal de derecha a izquierda)
    sc.text(1.0, CLIP, "Head", "حركة بسيطة", 540, 706,
            tags="\\clip(1040,590,1040,800)"
                 + a_clip(1.0, 1.95, (1040, 590, 1040, 800),
                          (40, 590, 1040, 800), out_expo)
                 + "\\fscx105\\fscy105"
                 + a_scale(1.0, 2.3, 105, 100, out_cubic), layer=5)
    sc.text(1.0, CLIP, "Head", "حركة بسيطة", 540, 706,
            tags="\\alpha&HFF&" + a_alpha(1.0, 1.4, 1, 0.0), layer=5)

    sc.bar(1.8, CLIP, 540 + 130, 806, 260, 5, grow=0, color=ACCENT,
           alpha=0.25, riser=out_expo, layer=4)

    sc.text(2.0, CLIP, "Sub", "وأنيقة", 540, 862,
            tags="\\alpha&HFF&" + a_alpha(2.0, 2.5, 1, 0.0)
                 + a_move(2.0, 2.6, 540, 884, 540, 862, out_cubic), layer=5)

    sc.text(0.35, CLIP, "Tag", "MOTION LAB", 540, 1002,
            tags="\\alpha&HFF&" + a_alpha(0.35, 0.95, 1, 0.30), layer=1)
    return sc


# ---------------------------------------------------------------- escena 2
def scene_two():
    sc = Scene(W, H, CLIP)
    sc.style("Big", "Noto Naskh Arabic", 120, INK, bold=1, spacing=-3)
    sc.style("Small", "Noto Naskh Arabic", 40, DIM)

    glow(sc, 0.0, CLIP, 880, 230, 330, 330, ACCENT2, 0.86, 130)
    glow(sc, 0.0, CLIP, 210, 880, 340, 340, ACCENT, 0.88, 130)

    sc.text(0.1, CLIP, "Big", "انتقالات", 540, 410,
            tags="\\alpha&HFF&\\blur9"
                 + a_alpha(0.1, 0.62, 1, 0.0, out_quint)
                 + a_move(0.1, 0.8, 540, 462, 540, 410, out_expo)
                 + a_blur(0.1, 0.75, 9, 0, out_cubic), layer=3)
    sc.text(0.34, CLIP, "Big", "ناعمة", 540, 566,
            tags="\\alpha&HFF&\\blur11"
                 + a_alpha(0.34, 0.92, 1, 0.0, out_quint)
                 + a_move(0.34, 1.05, 540, 618, 540, 566, out_expo)
                 + a_blur(0.34, 1.0, 11, 0, out_cubic), layer=3)

    # barrido de brillo
    sc.shape(0.85, 2.3, "m -70 -240 l 70 -240 l 70 240 l -70 240", 1520, 470,
             fill="#FFFFFF", fill_a=0.88, blur=28,
             tags=a_move(0.85, 2.3, 1520, 470, -320, 470, in_out_cubic), layer=2)
    # divisor
    sc.bar(1.2, CLIP, 540 + 240, 664, 480, 4, grow=0, color=ACCENT, alpha=0.28,
           riser=out_expo, layer=2)
    sc.text(1.5, CLIP, "Small", "بمنحنيات ناعمة ومتوازنة", 540, 736,
            tags="\\alpha&HFF&" + a_alpha(1.5, 2.0, 1, 0.0), layer=3)
    return sc


# ---------------------------------------------------------------- escena 3
def scene_three():
    sc = Scene(W, H, CLIP)
    sc.style("Word", "Noto Naskh Arabic", 110, INK, bold=1, spacing=-2)
    sc.style("Mark", "Noto Sans", 112, ACCENT, bold=1)
    sc.style("Tag", "Noto Sans", 23, ACCENT, bold=1, spacing=2)

    glow(sc, 0.0, CLIP, 540, 460, 360, 360, ACCENT, 0.84, 120)

    sc.shape(0.0, CLIP, hexagon(196), 540, 460, fill=ACCENT, fill_a=1.0,
             bord=5, bord_a=0.55, bord_col=ACCENT,
             tags="\\fscx94\\fscy94"
                  + a_scale(0.0, 1.8, 94, 100, in_out_cubic)
                  + "\\frz0" + a_rot(0.0, CLIP, 0, 10, lin), layer=1)
    sc.shape(0.35, CLIP, hexagon(112), 540, 460, fill=ACCENT, fill_a=0.88,
             tags="\\fscx0\\fscy0" + a_scale(0.35, 1.0, 0, 100, out_back), layer=2)
    sc.text(0.55, CLIP, "Mark", "M", 540, 468,
            tags="\\alpha&HFF&\\fscx60\\fscy60"
                 + a_alpha(0.55, 1.05, 1, 0.0)
                 + a_scale(0.55, 1.05, 60, 100, out_back), layer=3)

    sc.text(1.0, CLIP, "Word", "شعارك", 540, 780,
            tags="\\clip(40,700,40,880)"
                 + a_clip(1.0, 1.9, (40, 700, 40, 880), (1040, 700, 1040, 880),
                          out_expo), layer=4)
    sc.text(1.0, CLIP, "Word", "شعارك", 540, 780,
            tags="\\alpha&HFF&" + a_alpha(1.0, 1.35, 1, 0.0), layer=4)

    sc.text(1.6, CLIP, "Tag", "READY TO LOOP", 540, 892,
            tags="\\alpha&HFF&\\fsp2"
                 + a_alpha(1.6, 2.15, 1, 0.10)
                 + a_spacing(1.6, 2.35, 2, 14, out_cubic), layer=4)
    return sc


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "out")
    os.makedirs(out, exist_ok=True)
    env = ffmpeg_env(os.path.join(here, ".cache", "fc"))

    clips = []
    for i, sc in enumerate([scene_one(), scene_two(), scene_three()], 1):
        p = os.path.join(out, f"_c{i}.mp4")
        render_clip(sc, os.path.join(out, f"_c{i}.ass"), p, BG, env)
        clips.append(p)
        print("escena", i, "ok")

    cmd = ["ffmpeg", "-y", "-v", "error"]
    for p in clips:
        cmd += ["-i", p]
    fc, prev = [], "[0:v]"
    for i in range(1, len(clips)):
        kind = "fade" if i == 1 else "smoothleft"
        off = round(i * (CLIP - TR), 3)
        fc.append(f"{prev}[{i}:v]xfade=transition={kind}:duration={TR}"
                  f":offset={off}[v{i}]")
        prev = f"[v{i}]"
    total = len(clips) * CLIP - (len(clips) - 1) * TR
    fc.append(f"{prev}vignette=angle=PI/7,noise=alls=3:allf=t+u,"
              f"fade=t=in:st=0:d=0.45,"
              f"fade=t=out:st={round(total - 0.5, 2)}:d=0.5[vout]")
    mp4 = os.path.join(out, "reel.mp4")
    run(cmd + ["-filter_complex", ";".join(fc), "-map", "[vout]",
               "-c:v", "libx264", "-preset", "medium", "-crf", "18",
               "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4], env=env)
    print("reel.mp4 ok", round(total, 2), "s")

    export(mp4, out, env)
    return mp4


def export(src, out, env):
    """MP4 -> WebM (VP9), GIF (paleta optimizada) y poster PNG."""
    run(["ffmpeg", "-y", "-v", "error", "-i", src,
         "-c:v", "libvpx-vp9", "-crf", "32", "-b:v", "0", "-row-mt", "1",
         "-cpu-used", "2", "-pix_fmt", "yuv420p",
         "-an", os.path.join(out, "reel.webm")], env=env)
    print("reel.webm ok")
    run(["ffmpeg", "-y", "-v", "error", "-i", src,
         "-vf", "fps=25,scale=720:-1:flags=lanczos,split[a][b];"
                "[a]palettegen=max_colors=192:stats_mode=diff[p];"
                "[b][p]paletteuse=dither=sierra2_4a:diff_mode=rectangle",
         "-loop", "0", os.path.join(out, "reel.gif")], env=env)
    print("reel.gif ok")
    run(["ffmpeg", "-y", "-v", "error", "-ss", "1.25", "-i", src,
         "-frames:v", "1", os.path.join(out, "poster.png")], env=env)
    print("poster.png ok")


if __name__ == "__main__":
    main()
