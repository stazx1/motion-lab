"""رياضيات الريغ: أوضاع، مفاصل، IK، استيفاء.

المصدر الوحيد للحقيقة هو جدول الأوضاع في `hf/stick/*.js`، فنقرأه ولا ننسخه.
إحداثيات محلية: الورك (0,0)، +x أمام، +y أسفل. الزوايا درجات مطلقة
(0 = أمام، 90 = أسفل، -90 = أعلى) — نفس اتفاقية المحرّك.
"""
import math
import os
import re

ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "hf", "stick")

LEN = {"torso": .315, "sh": .29, "ua": .195, "fa": .185, "th": .24, "shin": .235, "head": .1}
HIP_K = 0.995
ARM_REACH = LEN["ua"] + LEN["fa"]
LEG_REACH = LEN["th"] + LEN["shin"]
BONES = ("uaL", "faL", "uaR", "faR", "thL", "shL", "thR", "shR", "T", "H")

_cache = {}


def load_poses():
    """{اسم الوضع: {T,H,uaL,...}} من ملفات المحرّك."""
    if _cache:
        return _cache
    poses = {}
    for fname in ("sm-rig.js", "sm-fight.js"):
        path = os.path.join(ROOT, fname)
        if not os.path.exists(path):
            continue
        src = open(path, encoding="utf-8").read()
        for marker in ("const POSES = SM.poses =", "Object.assign(SM.poses,"):
            pos = 0
            while True:
                i = src.find(marker, pos)
                if i < 0:
                    break
                pos = i + 1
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
                    vals = {kk: float(v) for kk, v in
                            re.findall(r"(\w+)\s*:\s*(-?\d+(?:\.\d+)?)", body)}
                    if "T" in vals:
                        vals.setdefault("H", vals["T"])
                        poses[name] = vals
    try:
        from .poses_extra import EXTRA
        for k, v in EXTRA.items():
            poses.setdefault(k, v)
            poses[k] = dict(poses[k], **{"_hip": v["_hip"]} if "_hip" in v else {})
    except ImportError:
        pass
    _cache.update(poses)
    return poses


# ------------------------------------------------------------------ مفاصل
def joint(H, p):
    T = math.radians(p["T"])
    ux, uy = math.cos(T), math.sin(T)
    sh = (LEN["sh"] * H * ux, LEN["sh"] * H * uy)
    pts = {
        "hip": (0.0, 0.0),
        "shoulder": sh,
        "neck": (LEN["torso"] * H * ux, LEN["torso"] * H * uy),
        "headc": ((LEN["torso"] + LEN["head"] * .95) * H * ux,
                  (LEN["torso"] + LEN["head"] * .95) * H * uy),
        "head_r": LEN["head"] * H,
    }
    for s in ("L", "R"):
        for kind, a1, a2, L1, L2, root in (("arm", "ua", "fa", LEN["ua"], LEN["fa"], sh),
                                          ("leg", "th", "sh", LEN["th"], LEN["shin"], (0.0, 0.0))):
            d1, d2 = math.radians(p[a1 + s]), math.radians(p[a2 + s])
            mid = (root[0] + L1 * H * math.cos(d1), root[1] + L1 * H * math.sin(d1))
            end = (mid[0] + L2 * H * math.cos(d2), mid[1] + L2 * H * math.sin(d2))
            nm = ("elbow" if kind == "arm" else "knee") + s
            pts[nm] = mid
            pts[("hand" if kind == "arm" else "foot") + s] = end
    return pts


def landmark(H, p, name):
    T = math.radians(p["T"])
    hr = LEN["head"] * H
    hc = ((LEN["torso"] + LEN["head"] * .95) * H * math.cos(T),
          (LEN["torso"] + LEN["head"] * .95) * H * math.sin(T))

    def on(deg, k):
        return (hc[0] + hr * k * math.cos(T + math.radians(deg)),
                hc[1] + hr * k * math.sin(T + math.radians(deg)))

    def along(k):
        return (LEN["torso"] * H * k * math.cos(T), LEN["torso"] * H * k * math.sin(T))

    if name in ("eye", "mouth", "chin", "forehead"):
        return {"eye": on(76, .52), "mouth": on(88, .84),
                "chin": on(118, .90), "forehead": on(16, .90)}[name]
    if name == "head":
        return hc
    if name == "neck":
        return along(1.0)
    if name == "chest":
        return along(.66)
    if name == "belly":
        return along(.40)
    if name == "hip":
        return (0.0, 0.0)
    if name == "knee":
        return joint(H, p)["kneeR"]
    if name == "ground":
        return (LEN["shin"] * H * .5, LEG_REACH * H * HIP_K)
    return None


# ------------------------------------------------------------------ IK
def solve_2bone(origin, L1, L2, tx, ty, prefer="down"):
    """يعيد (زاوية1, زاوية2, خارج_المتناول). prefer يحدد جهة الكوع/الركبة."""
    dx, dy = tx - origin[0], ty - origin[1]
    dist = math.hypot(dx, dy)
    d = max(abs(L1 - L2) + 1e-6, min(dist, L1 + L2 - 1e-4))
    base = math.atan2(dy, dx)
    off = math.acos(max(-1.0, min(1.0, (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d))))
    best = None
    for sgn in (1, -1):
        a1 = base + sgn * off
        mx, my = origin[0] + L1 * math.cos(a1), origin[1] + L1 * math.sin(a1)
        a2 = math.atan2(origin[1] + d * math.sin(base) - my, origin[0] + d * math.cos(base) - mx)
        score = my if prefer == "down" else -my
        if best is None or score > best[0]:
            best = (score, math.degrees(a1), math.degrees(a2))
    return best[1], best[2], dist > L1 + L2


def reach_gap(H, pose_attacker, pose_target, target, limb="arm"):
    """المسافة بين الوركين التي تجعل الضربة تصيب الهدف تمامًا."""
    org = joint(H, pose_attacker)["shoulder" if limb == "arm" else "hip"]
    pt = landmark(H, pose_target, target)
    if pt is None:
        return None
    reach = (ARM_REACH if limb == "arm" else LEG_REACH) * H * .985
    dy = pt[1] - org[1]
    if abs(dy) > reach:
        return None
    return org[0] + math.sqrt(reach * reach - dy * dy) + pt[0]


# ------------------------------------------------------------------ استيفاء
def ease(t, kind="sine.inOut"):
    t = max(0.0, min(1.0, t))
    if kind == "linear":
        return t
    if kind == "power2.out":
        return 1 - (1 - t) ** 2
    if kind == "power2.in":
        return t ** 2
    if kind == "power3.out":
        return 1 - (1 - t) ** 3
    if kind == "power3.in":
        return t ** 3
    if kind == "back.out":
        c = 1.7
        return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2
    if kind == "elastic.out":
        if t in (0.0, 1.0):
            return t
        return 2 ** (-9 * t) * math.sin((t * 10 - .75) * (2 * math.pi / 3)) + 1
    return -(math.cos(math.pi * t) - 1) / 2        # sine.inOut


def blend(a, b, t):
    """مزج وضعيتين (زوايا)."""
    if t <= 0:
        return dict(a)
    if t >= 1:
        return dict(b)
    out = {}
    for k in set(a) | set(b):
        dflt = HIP_K if k == "_hip" else 0
        va, vb = a.get(k, b.get(k, dflt)), b.get(k, a.get(k, dflt))
        out[k] = va + (vb - va) * t
    return out


def plant(j, ground, hipY, H, k):
    """تثبيت القدمين: يرجّع (المفاصل، إزاحة رأسية).

    واقفًا: تنزل الشخصية حتى تلمس أدنى قدم الأرض (هذا هو تمايل المشي الطبيعي).
    مستلقيًا/منخفضًا: تُقصّ كل قدم على حدة بلا تحريك الجسم.
    """
    if k >= 0.85:
        dy = ground - (hipY + max(j["footL"][1], j["footR"][1]))
        if abs(dy) <= H * .075:
            return {n: ((v[0], v[1] + dy) if isinstance(v, tuple) else v)
                    for n, v in j.items()}, dy
        return j, 0.0
    out = {}
    for n, v in j.items():
        if n in ("footL", "footR") and isinstance(v, tuple) and hipY + v[1] > ground:
            out[n] = (v[0], ground - hipY)
        else:
            out[n] = v
    return out, 0.0


def hip_k(pose):
    """نسبة ارتفاع الورك (للوضعيات المنخفضة/المستلقية)."""
    return pose.get("_hip", HIP_K)


def pose_of(name):
    p = load_poses().get(name)
    if p is None:
        raise KeyError(f"وضع غير موجود: {name}")
    return dict(p)


def mirror(p):
    """انعكاس يمين/يسار (لشخصية تواجه اليسار وهي مبنية لليمين)."""
    m = dict(p)
    for a, b in (("uaL", "uaR"), ("faL", "faR"), ("thL", "thR"), ("shL", "shR")):
        m[a], m[b] = p.get(b, p.get(a)), p.get(a, p.get(b))
    for k in ("uaL", "faL", "uaR", "faR", "thL", "shL", "thR", "shR", "T", "H"):
        if k in m:
            m[k] = 180 - m[k] if k in ("T", "H") else m[k]
    return m


def foot_error(H, p):
    """أقصى انحراف للقدم عن الأرض (px، سالب = طفو)."""
    j = joint(H, p)
    return max(j["footL"][1], j["footR"][1]) - LEG_REACH * H * HIP_K
