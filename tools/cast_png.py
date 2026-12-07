#!/usr/bin/env python3
"""لوحة الشخصيات الكرتونية — رسم كامل (وجه + جسم + ملابس) بلا متصفح.

تُستخدم لتصميم الشكل محليًا في أقل من ثانية، ثم يُنقل نفس الهندسة إلى
`sm-rig.js` (نفس الإحداثيات بوحدات نصف قطر الرأس).

    python3 tools/cast_png.py out.png                 # الثلاثة بأوضاع مختلفة
    python3 tools/cast_png.py out.png --heads         # الوجوه فقط، ٣ تعبيرات
"""
import math
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, "tools")
from pose_png import load_poses, joint, LEN, LEG_REACH, HIP_K  # noqa: E402

PAPER = (247, 243, 234)
INK = (26, 22, 18)
SKIN = (247, 243, 234)
LINEW = 3.0          # سماكة الخط الأساسية (تُقاس على H=470)


def wd(v):
    """PIL يريد عرضًا صحيحًا."""
    return max(1, int(round(float(v))))

# ---------------------------------------------------------------- الشخصيات
CAST = {
    "hamed": dict(skin="#F2E4D0", shirt="#2E6F6A", pants="#22201C",
                  hair="short", hair_color="#1A1612", brow="flat"),
    "noura": dict(skin="#F7E7D3", shirt="#E8B21C", pants="#2A2722",
                  hair="ponytail", hair_color="#1A1612", cap="#B3272D", brow="angle"),
    "shaker": dict(skin="#EBD9C2", shirt="#3E7C74", pants="#22201C",
                  hair="buzz", hair_color="#2A241C", glasses=True, brow="flat"),
}


# ---------------------------------------------------------------- الوجه
def head_geo(cx, cy, r, expr="neutral", talk=0.0):
    """تعبيرات الوجه في وحدات r. +x أمام (يمين)، +y أسفل."""
    base = dict(
        eye_w=0.40, eye_h=0.44, eye_y=-0.10,
        iris=0.15, brow_y=-0.46, brow_tilt=0.0, brow_w=0.34,
        mouth_y=0.44, mouth_w=0.40, mouth_h=0.10,
        pupil_dx=0.04, lid=0.0,
    )
    if expr == "shout":
        base.update(mouth_h=0.34, mouth_w=0.44, brow_tilt=-0.16, lid=-0.14, eye_h=0.34)
    elif expr == "laugh":
        base.update(lid=0.22, mouth_h=0.28, mouth_w=0.46, brow_tilt=-0.08)
    elif expr == "angry":
        base.update(brow_tilt=0.20, mouth_h=0.08, mouth_w=0.34, mouth_y=0.46)
    elif expr == "hit":
        base.update(lid=0.26, mouth_h=0.26, mouth_w=0.34, brow_tilt=-0.1)
    if talk:
        base["mouth_h"] = max(base["mouth_h"], 0.06 + 0.30 * talk)
    return base


def draw_head(d, cx, cy, r, ch, expr="neutral", talk=0.0, w=None):
    w = w or max(1.5, LINEW * r / 47)
    g = head_geo(cx, cy, r, expr, talk)
    ink = INK

    # أذن خلفية
    d.ellipse([cx - r * 0.94, cy - r * 0.16, cx - r * 0.62, cy + r * 0.30],
              fill=ch["skin"], outline=ink, width=wd(w))
    # رقبة
    d.rectangle([cx - r * .2, cy + r * .55, cx + r * .2, cy + r * 1.15], fill=ch["skin"])

    # شعر خلفي
    hair = ch.get("hair")
    if hair == "ponytail":
        d.ellipse([cx - r * 1.45, cy - r * .2, cx - r * .55, cy + r * .75],
                  fill=ch["hair_color"])
    if hair in ("short", "buzz", "ponytail"):
        d.pieslice([cx - r * 1.02, cy - r * 1.06, cx + r * 1.02, cy + r * 1.02],
                   180, 360, fill=ch["hair_color"])
        if hair == "short":
            d.ellipse([cx - r * 1.1, cy - r * 1.15, cx + r * .35, cy + r * .15],
                      fill=ch["hair_color"])
        if hair == "buzz":
            d.rectangle([cx - r * 1.0, cy - r * .55, cx + r * .55, cy - r * .1],
                        fill=ch["hair_color"])

    # الرأس
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ch["skin"], outline=ink, width=wd(w * 1.25))

    # قبعة
    if ch.get("cap"):
        capc = ch["cap"]
        d.pieslice([cx - r * 1.04, cy - r * 1.06, cx + r * 1.04, cy + r * .98],
                   180, 360, fill=capc, outline=ink, width=wd(w))
        d.rectangle([cx - r * 1.04, cy - r * .1, cx + r * 1.04, cy + r * .02], fill=capc)
        d.polygon([(cx + r * .3, cy - r * .14), (cx + r * 1.55, cy - r * .16),
                   (cx + r * 1.5, cy + r * .12), (cx + r * .3, cy + r * .02)],
                  fill=capc, outline=ink, width=wd(w))
        d.line([cx - r * 1.04, cy - r * .04, cx + r * 1.04, cy - r * .04], fill=ink, width=wd(w))

    # العينان: بياض + حدقة
    for k, (ex, scale) in enumerate(((r * .20, 1.0), (r * .66, 0.78))):
        ew, eh = r * g["eye_w"] * scale, r * g["eye_h"] * scale
        ey = cy + r * g["eye_y"]
        lid = g["lid"] * r
        d.ellipse([cx + ex - ew, ey - eh + lid, cx + ex + ew, ey + eh],
                  fill=(255, 255, 255), outline=ink, width=wd(w * .8))
        pr = r * g["iris"] * scale
        pxc, pyc = cx + ex + r * g["pupil_dx"], ey + (lid + r * .02)
        d.ellipse([pxc - pr, pyc - pr, pxc + pr, pyc + pr], fill=ink)
        d.ellipse([pxc - pr * .45, pyc - pr * .55, pxc, pyc - pr * .1], fill=(255, 255, 255))
        # جفن يغطي الجزء العلوي
        if lid > 0:
            d.ellipse([cx + ex - ew, ey - eh + lid, cx + ex + ew, ey + eh],
                      outline=ink, width=wd(w * .8))

    # الحواجب
    bt = g["brow_tilt"] * r
    bw = r * g["brow_w"]
    by = cy + r * g["brow_y"]
    for ex, scale in ((r * .20, 1.0), (r * .66, 0.8)):
        d.line([cx + ex - bw * scale, by + bt, cx + ex + bw * scale, by - bt * .4],
               fill=ink, width=wd(w * 2.0))

    # أنف
    d.line([cx + r * .93, cy + r * .02, cx + r * 1.02, cy + r * .16], fill=ink, width=wd(w * .9))

    # الفم
    mw, mh = r * g["mouth_w"], r * g["mouth_h"]
    mx = cx + r * .46
    my = cy + r * g["mouth_y"]
    if mh > r * .12:
        d.ellipse([mx - mw, my - mh * .5, mx + mw * .5, my + mh * .6],
                  fill=(90, 30, 30), outline=ink, width=wd(w * .8))
        d.ellipse([mx - mw * .55, my + mh * .05, mx + mw * .2, my + mh * .5],
                  fill=(200, 90, 90))
        d.rectangle([mx - mw * .9, my - mh * .5, mx + mw * .4, my - mh * .34], fill=(255, 255, 255))
    else:
        d.arc([mx - mw, my - mh * 1.6, mx + mw * .6, my + mh * 1.6], 15, 150, fill=ink, width=wd(w * 1.2))

    # نظارة
    if ch.get("glasses"):
        for ex, scale in ((r * .20, 1.0), (r * .66, 0.8)):
            ew = r * .30 * scale
            d.ellipse([cx + ex - ew, cy + r * g["eye_y"] - ew, cx + ex + ew,
                       cy + r * g["eye_y"] + ew], outline=ink, width=wd(w * 1.1))
        d.line([cx + r * .5, cy + r * g["eye_y"] - r * .1, cx + r * .58, cy + r * g["eye_y"] - r * .06],
               fill=ink, width=wd(w))


# ---------------------------------------------------------------- الجسم
def offset_poly(pts, widths):
    """شكل متدرّج العرض حول خط المفاصل."""
    left, right = [], []
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        if i == 0:
            dx, dy = pts[1][0] - x, pts[1][1] - y
        elif i == n - 1:
            dx, dy = x - pts[i - 1][0], y - pts[i - 1][1]
        else:
            dx, dy = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L, dx / L
        hw = widths[i] / 2
        left.append((x + nx * hw, y + ny * hw))
        right.append((x - nx * hw, y - ny * hw))
    return left + right[::-1]


def draw_body(d, ox, ground, H, p, ch, facing=1, w=None):
    w = w or max(1.5, LINEW * H / 470)
    j = joint(H, p)
    hipY = ground - LEG_REACH * H * HIP_K

    def P(q):
        return (ox + q[0] * facing, hipY + q[1])

    hip, neck, sh = P(j["hip"]), P(j["neck"]), P(j["shoulder"])
    ink = INK

    def poly(pts, fill, width=wd(w)):
        d.polygon(pts, fill=fill, outline=ink, width=wd(width))

    # الأرجل (خلفية ثم أمامية)
    for side, col in (("L", "#1b1916"), ("R", ch["pants"])):
        pts = [P(j["hip"]), P(j["knee" + side]), P(j["foot" + side])]
        poly(offset_poly(pts, [H * .105, H * .078, H * .062]), col)
        fx, fy = pts[-1]
        d.ellipse([fx - H * .045, fy - H * .022, fx + H * .07, fy + H * .030],
                  fill=ink)
    # الجذع
    tw = (H * .215, H * .185)
    poly(offset_poly([hip, neck], [tw[1], tw[0]]), ch["shirt"])
    # ذراع خلفية
    for side, col in (("L", "#1b1916"), ("R", ch["shirt"])):
        pts = [P(j["shoulder"]), P(j["elbow" + side]), P(j["hand" + side])]
        poly(offset_poly(pts, [H * .085, H * .062, H * .052]), ch["shirt"] if side == "R" else col)
        hx, hy = pts[-1]
        d.ellipse([hx - H * .042, hy - H * .042, hx + H * .042, hy + H * .042],
                  fill=ch["skin"], outline=ink, width=wd(w))
    # رقبة
    nr = H * .035
    d.line([neck[0] - 0, neck[1] + nr, neck[0] + nr * .6, neck[1] - nr * 1.2],
           fill=ink, width=H * .05)
    return j


def cell(img, d, x0, y0, w, h, ch, poses, labels):
    d.rectangle([x0 + 6, y0 + 6, x0 + w - 6, y0 + h - 6], outline=(205, 196, 180))
    ground = y0 + h - 90
    d.line([x0 + 30, ground, x0 + w - 30, ground], fill=(205, 196, 180), width=2)
    H = 400
    for i, (pose, fx) in enumerate(poses):
        ox = x0 + w * fx
        p = dict(load_poses()[pose])
        draw_body(d, ox, ground, H, p, ch)
        j = joint(H, p)
        hx = ox + j["headc"][0]
        hy = ground - LEG_REACH * H * HIP_K + j["headc"][1]
        draw_head(d, hx, hy, LEN["head"] * H, ch, labels[i])
    d.text((x0 + 18, y0 + 16), ch.get("name", ""), fill=(120, 110, 98))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "cast.png"
    heads_only = "--heads" in sys.argv
    for k, v in CAST.items():
        v["name"] = k

    if heads_only:
        W, Hh = 1350, 460
        img = Image.new("RGB", (W, Hh), PAPER)
        d = ImageDraw.Draw(img)
        for ci, (name, ch) in enumerate(CAST.items()):
            for ei, expr in enumerate(("neutral", "angry", "shout")):
                cx = 225 + ci * 450 + ei * 0
                cy = 230
                x = 120 + ei * 130 + ci * 430
                draw_head(d, x, cy, 100, ch, expr, talk=0.0 if expr != "shout" else 1.0, w=3)
                d.text((x - 40, cy + 150), f"{name}", fill=(120, 110, 98))
                d.text((x - 40, cy + 170), f"{expr}", fill=(160, 150, 138))
    else:
        W, Hh = 1500, 700
        img = Image.new("RGB", (W, Hh), PAPER)
        d = ImageDraw.Draw(img)
        cw = W / 3
        for i, (name, ch) in enumerate(CAST.items()):
            cell(img, d, i * cw, 0, cw, Hh, ch,
                 [("guard", .42), ("lunge", .78)], ["neutral", "angry"])

    img.save(out)
    print(f"  {out} · {img.size[0]}×{img.size[1]}")


if __name__ == "__main__":
    main()
