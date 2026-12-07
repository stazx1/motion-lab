#!/usr/bin/env python3
"""معاينة محلية فورية للهيكل العصوي — بلا متصفح ولا CI (أقل من ثانية).

ترسم بنفس رياضيات المحرّك: زوايا مطلقة (0 = أمام، 90 = أسفل)، نفس نسب
التشريح، ونفس قاعدة الورك `hipY = g - legLen*0.995`.

والأهم: **تحسب المسافة الصحيحة** بين الشخصيتين لتصيب الضربة، فتعطيك الرقم
الذي تكتبه في المشهد بدل أن تجرب ٥ مرات.

صيغة الخلية (تُفصل بمسافة):

    guard                          وضع فقط
    lunge punch chin               IK: الذراع إلى الذقن على نفس الشخصية
    lunge punch chin @ guard       A يلكم ذقن B (المسافة تُحسب تلقائيًا)
    kickBase kick chest @ guard    A يرفس صدر B

المخارج: 0 = سليم، 1 = توجد مشاكل مطبوعة.
"""
import math
import re
import sys

from PIL import Image, ImageDraw

ROOT = "hf/stick/"
INK = (31, 27, 22)
PAPER = (242, 237, 224)
MUTED = (150, 141, 124)
ACC = (179, 39, 45)

LEN = {"torso": .315, "sh": .29, "ua": .195, "fa": .185, "th": .24, "shin": .235, "head": .1}
HIP_K = 0.995
ARM_REACH = LEN["ua"] + LEN["fa"]
LEG_REACH = LEN["th"] + LEN["shin"]
ARM_TARGETS = {"eye", "mouth", "chin", "forehead", "head", "neck"}
LEG_TARGETS = {"chest", "belly", "hip", "knee", "ground"}


# ------------------------------------------------------------------ الأوضاع
def load_poses():
    poses = {}
    for fname in ("sm-rig.js", "sm-fight.js"):
        try:
            src = open(ROOT + fname, encoding="utf-8").read()
        except FileNotFoundError:
            continue
        for marker in ("const POSES = SM.poses =", "Object.assign(SM.poses,"):
            start = 0
            while True:
                i = src.find(marker, start)
                if i < 0:
                    break
                start = i + 1
                j = src.find("{", i)
                depth, k = 0, j
                while k < len(src):
                    if src[k] == "{":
                        depth += 1
                    elif src[k] == "}":
                        depth -= 1
                        if depth == 0:
                            break
                    k += 1
                block = src[j:k + 1]
                for m in re.finditer(r"(\w+)\s*:\s*\{([^{}]*)\}", block):
                    name, body = m.group(1), m.group(2)
                    body = re.sub(r"//[^\n]*", "", body)
                    vals = {k2: float(v) for k2, v in
                            re.findall(r"(\w+)\s*:\s*(-?\d+(?:\.\d+)?)", body)}
                    if "T" in vals:
                        vals.setdefault("H", vals["T"])
                        poses[name] = vals
    return poses


# ------------------------------------------------------------------ رياضيات
def r(deg):
    return math.radians(deg)


def joint(H, p):
    T = r(p["T"])
    ux, uy = math.cos(T), math.sin(T)
    sh = (LEN["sh"] * H * ux, LEN["sh"] * H * uy)
    pts = {
        "hip": (0.0, 0.0), "shoulder": sh,
        "neck": (LEN["torso"] * H * ux, LEN["torso"] * H * uy),
        "headc": ((LEN["torso"] + LEN["head"] * .95) * H * ux,
                  (LEN["torso"] + LEN["head"] * .95) * H * uy),
    }
    for s in ("L", "R"):
        ua, fa = r(p["ua" + s]), r(p["fa" + s])
        elbow = (sh[0] + LEN["ua"] * H * math.cos(ua), sh[1] + LEN["ua"] * H * math.sin(ua))
        pts["elbow" + s] = elbow
        pts["hand" + s] = (elbow[0] + LEN["fa"] * H * math.cos(fa),
                           elbow[1] + LEN["fa"] * H * math.sin(fa))
        th, sn = r(p["th" + s]), r(p["sh" + s])
        knee = (LEN["th"] * H * math.cos(th), LEN["th"] * H * math.sin(th))
        pts["knee" + s] = knee
        pts["foot" + s] = (knee[0] + LEN["shin"] * H * math.cos(sn),
                           knee[1] + LEN["shin"] * H * math.sin(sn))
    return pts


def landmark(H, p, name):
    """مطابق لـ P.landmark في sm-fight.js، بإحداثيات نسبية للورك."""
    T = r(p["T"])
    hr = LEN["head"] * H
    hc = ((LEN["torso"] + LEN["head"] * .95) * H * math.cos(T),
          (LEN["torso"] + LEN["head"] * .95) * H * math.sin(T))

    def on(deg, k):
        return (hc[0] + hr * k * math.cos(T + r(deg)), hc[1] + hr * k * math.sin(T + r(deg)))

    def along(k):
        return (LEN["torso"] * H * k * math.cos(T), LEN["torso"] * H * k * math.sin(T))

    pts = joint(H, p)
    return {
        "eye": on(70, .55), "mouth": on(82, .86), "chin": on(112, .92),
        "forehead": on(4, .96), "head": hc, "neck": along(1),
        "chest": along(.62), "belly": along(.38), "hip": (0.0, 0.0),
        "knee": pts["kneeR"], "ground": (LEN["shin"] * H * .5, LEG_REACH * H * HIP_K),
    }.get(name)


def solve_2bone(origin, L1, L2, tx, ty, prefer="down"):
    """IK لذراع/رجل. يعيد (زاوية العظم الأول، زاوية الثاني، هل خارج المتناول)."""
    dx, dy = tx - origin[0], ty - origin[1]
    dist = math.hypot(dx, dy)
    d = max(abs(L1 - L2) + 1e-6, min(dist, L1 + L2 - 1e-6))
    base = math.atan2(dy, dx)
    off = math.acos(max(-1.0, min(1.0, (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d))))
    best = None
    for sgn in (1, -1):
        a1 = base + sgn * off
        ex, ey = origin[0] + L1 * math.cos(a1), origin[1] + L1 * math.sin(a1)
        a2 = math.atan2(origin[1] + d * math.sin(base) - ey, origin[0] + d * math.cos(base) - ex)
        score = ey if prefer == "down" else -ey
        if best is None or score > best[0]:
            best = (score, a1, a2)
    return math.degrees(best[1]), math.degrees(best[2]), dist > L1 + L2


def gap_for(H, poseA, poseB, target, limb):
    """المسافة بين الوركين التي تجعل الضربة تصيب الهدف بالضبط."""
    a, b = dict(poseA), dict(poseB)
    reach = (ARM_REACH if limb == "arm" else LEG_REACH) * H * 0.985
    pt = landmark(H, b, target)
    if pt is None:
        return None
    org = joint(H, a)["shoulder" if limb == "arm" else "hip"]
    dy = pt[1] - org[1]
    if abs(dy) > reach:
        return None
    dx = math.sqrt(max(0.0, reach * reach - dy * dy))
    # هدف على B وهو مواجه لليسار: إحداثيته المحلية الموجبة تصبح سالبة في العالم
    return org[0] + dx + pt[0]


# ------------------------------------------------------------------ الرسم
def draw_fig(d, ox, ground, H, p, facing=1, color=INK, w=6):
    pts = joint(H, p)
    hipY = ground - LEG_REACH * H * HIP_K

    def P(name):
        q = pts[name]
        return ox + q[0] * facing, hipY + q[1]

    def line(n1, n2):
        d.line([*P(n1), *P(n2)], fill=color, width=w)

    line("hip", "neck")
    line("hip", "kneeL"); line("kneeL", "footL")
    line("hip", "kneeR"); line("kneeR", "footR")
    line("shoulder", "elbowL"); line("elbowL", "handL")
    line("shoulder", "elbowR"); line("elbowR", "handR")
    hr = LEN["head"] * H
    cx, cy = P("headc")
    d.ellipse([cx - hr, cy - hr, cx + hr, cy + hr], outline=color, width=w)
    eye = landmark(H, p, "eye")
    if eye:
        ex, ey = ox + eye[0] * facing, hipY + eye[1]
        rr = max(2.0, w * .75)
        d.ellipse([ex - rr, ey - rr, ex + rr, ey + rr], fill=color)
    return pts


def parse_cell(spec):
    """-> (poseA, limb|None, target|None, poseB|None)."""
    toks = spec.split()
    poseA = toks[0]
    limb = target = poseB = None
    if len(toks) >= 3 and toks[1] in ("punch", "kick"):
        limb = "arm" if toks[1] == "punch" else "leg"
        target = toks[2]
        if len(toks) >= 5 and toks[3] == "@":
            poseB = toks[4]
    return poseA, limb, target, poseB


def sheet(specs, out, cell=(600, 680), H=400):
    poses = load_poses()
    cols = min(4, len(specs))
    rows = math.ceil(len(specs) / cols)
    W, Hh = cell[0] * cols, cell[1] * rows
    img = Image.new("RGB", (W, Hh), PAPER)
    d = ImageDraw.Draw(img)
    problems = []
    notes = []

    for i, spec in enumerate(specs):
        cx = (i % cols) * cell[0]
        cy = (i // cols) * cell[1]
        d.rectangle([cx + 5, cy + 5, cx + cell[0] - 5, cy + cell[1] - 5], outline=MUTED)
        ground = cy + cell[1] - 78
        d.line([cx + 18, ground, cx + cell[0] - 18, ground], fill=MUTED, width=2)
        d.text((cx + 14, cy + 12), spec, fill=MUTED)

        poseA, limb, target, poseB = parse_cell(spec)
        missing = [nm for nm in (poseA, poseB) if nm and nm not in poses]
        if missing:
            problems.append(f"{spec}: وضع غير موجود «{', '.join(missing)}»")
            continue
        if target and target not in ARM_TARGETS | LEG_TARGETS:
            problems.append(f"{spec}: عضو غير معروف «{target}»")

        a = dict(poses[poseA])
        b = dict(poses[poseB]) if poseB else None
        hipA = cx + cell[0] * (.30 if b else .40)

        if b and limb and target in ARM_TARGETS | LEG_TARGETS:
            gap = gap_for(H, poses[poseA], poses[poseB], target, limb)
            if gap is None:
                problems.append(f"{spec}: الهدف أعلى/أبعد من أن يصله "
                                f"{'الذراع' if limb == 'arm' else 'الرجل'}")
                gap = (ARM_REACH if limb == "arm" else LEG_REACH) * H * .98
            else:
                notes.append(f"{spec}: الوركان على {gap:.0f}px = {gap / H:.2f}H")
            hipB = hipA + gap
            hit = landmark(H, b, target)
            org = joint(H, a)["shoulder" if limb == "arm" else "hip"]
            wx, wy = hipB - hit[0], hit[1]          # B يواجه اليسار ⇒ انعكاس x
            ang1, ang2, out_of_reach = solve_2bone(
                org, (LEN["ua"] if limb == "arm" else LEN["th"]) * H,
                (LEN["fa"] if limb == "arm" else LEN["shin"]) * H,
                wx - hipA, wy, "down" if limb == "arm" else "up")
            if out_of_reach:
                problems.append(f"{spec}: الهدف خارج المتناول")
            a[("ua" if limb == "arm" else "th") + "R"] = ang1
            a[("fa" if limb == "arm" else "sh") + "R"] = ang2
            # قياس بعد الحل: الفرق بين القبضة/القدم والهدف
            tip = joint(H, a)["handR" if limb == "arm" else "footR"]
            contact_err = math.hypot(hipA + tip[0] - (hipB - hit[0]), tip[1] - hit[1])
            notes.append(f"{spec}: خطأ الإصابة {contact_err:.1f}px")
            if contact_err > 4:
                problems.append(f"{spec}: الضربة لا تصيب ({contact_err:.0f}px فرق)")
            mx, my = hipB - hit[0], ground - LEG_REACH * H * HIP_K + hit[1]
            d.line([mx - 11, my, mx + 11, my], fill=ACC, width=2)
            d.line([mx, my - 11, mx, my + 11], fill=ACC, width=2)
        else:
            hipB = None
            if target:
                pt = landmark(H, a, target)
                if pt is None:
                    problems.append(f"{spec}: عضو غير معروف «{target}»")
                else:
                    org = joint(H, a)["shoulder"]
                    ang1, ang2, out_of_reach = solve_2bone(
                        org, LEN["ua"] * H, LEN["fa"] * H, pt[0], pt[1], "down")
                    a["uaR"], a["faR"] = ang1, ang2
                    hand = joint(H, a)["handR"]
                    err = math.hypot(hand[0] - pt[0], hand[1] - pt[1])
                    if err > 3:
                        problems.append(f"{spec}: القبضة بعيدة {err:.0f}px")
                    mx, my = hipA + pt[0], ground - LEG_REACH * H * HIP_K + pt[1]
                    d.line([mx - 11, my, mx + 11, my], fill=ACC, width=2)
                    d.line([mx, my - 11, mx, my + 11], fill=ACC, width=2)

        ptsA = draw_fig(d, hipA, ground, H, a)
        # الرجل الضاربة في الهواء بطبيعتها — لا تُحسب طفوًا
        air = "R" if limb == "leg" else None
        for side in ("L", "R"):
            if side == air:
                continue
            err = ptsA["foot" + side][1] - LEG_REACH * H
            if abs(err) > LEG_REACH * H * .06:
                problems.append(f"{spec}: القدم {side} {'تطفو' if err < 0 else 'تحت الأرض'} "
                                f"{abs(err):.0f}px")
        if b:
            draw_fig(d, hipB, ground, H, b, facing=-1, color=(96, 88, 76))
            if limb == "arm":
                hand = joint(H, a)["handR"]
                d.line([hipA + hand[0], ground - LEG_REACH * H * HIP_K + hand[1],
                        hipB - landmark(H, b, target)[0],
                        ground - LEG_REACH * H * HIP_K + landmark(H, b, target)[1]],
                       fill=MUTED, width=1)
            d.line([hipA, ground + 14, hipB, ground + 14], fill=MUTED, width=1)
            d.text(((hipA + hipB) / 2 - 16, ground + 18), f"{hipB - hipA:.0f}px", fill=MUTED)

    img.save(out)
    print(f"  {out} · {len(specs)} خلية · {W}×{Hh}")
    for n in notes:
        print("  · ", n)
    if problems:
        for p in problems:
            print("  ⚠ ", p)
    else:
        print("  سليم: كل الأوضاع موجودة، الضربات تصيب، لا قدم تطفو")
    return problems


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    out = sys.argv[1]
    specs = sys.argv[2:] or ["guard", "lunge punch chin @ guard", "kickBase kick chest @ guard"]
    sys.exit(1 if sheet(specs, out) else 0)
