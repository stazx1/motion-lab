"""فحص آلي لأي قصة قبل الرسم — يكشف التداخل والانزلاق والطيران.

    python3 -m anim check stories/moves.json

يفحص كل إطار:
  · تداخل الأجسام (مسافة الجذعين أقل من حدّ التلامس)
  · الأقدام: طفو (تسبح في الهواء) أو غوص (تدخل الأرض)
  · اليد تخترق جذع شخصية أخرى
  · قيم NaN / إحداثيات خارج الإطار
يطبع أسوأ حالة لكل نوع، ويخرج بكود 1 إذا كان فيه خطأ.
"""
import math

from . import director, moves, rig


def seg_dist(a, b, c, d):
    """أقصر مسافة بين قطعتين مستقيمتين."""
    def pt_seg(p, s0, s1):
        dx, dy = s1[0] - s0[0], s1[1] - s0[1]
        L = dx * dx + dy * dy
        if L <= 1e-9:
            return math.hypot(p[0] - s0[0], p[1] - s0[1])
        t = max(0.0, min(1.0, ((p[0] - s0[0]) * dx + (p[1] - s0[1]) * dy) / L))
        return math.hypot(p[0] - (s0[0] + dx * t), p[1] - (s0[1] + dy * t))

    if _cross(a, b, c, d):
        return 0.0
    return min(pt_seg(a, c, d), pt_seg(b, c, d),
               pt_seg(c, a, b), pt_seg(d, a, b))


def _cross(a, b, c, d):
    def o(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return (o(a, b, c) * o(a, b, d) < 0) and (o(c, d, a) * o(c, d, b) < 0)


class Snap:
    """مواضع شخصية في لحظة واحدة بوحدات البكسل داخل الإطار."""

    def __init__(self, fig, show, t):
        self.fig = fig
        self.H = show.H_of(fig)
        self.x = fig.x_at(t)
        pose = fig.pose_at(t)
        self.pose = pose
        j = rig.joint(self.H, pose)
        self.hipY = show.ground_y - rig.LEG_REACH * self.H * rig.hip_k(pose)
        self.k = rig.hip_k(pose)
        self.j, dy = rig.plant(j, show.ground_y, self.hipY, self.H, self.k)
        self.hipY += dy

    def p(self, name):
        q = self.j[name]
        return (self.x + q[0] * self.fig.facing, self.hipY + q[1])


def check(show, verbose=False):
    fps = show.fps
    n = max(2, int(show.duration * fps))
    issues = {"overlap": [], "float": [], "sink": [], "hand": [], "nan": [], "edge": []}
    run = {}
    hrun = {}

    for i in range(n + 1):
        t = min(show.duration, i / fps)
        snaps = []
        for f in show.figs.values():
            s = Snap(f, show, t)
            # NaN / إحداثيات
            for nm, q in s.j.items():
                if isinstance(q, tuple) and not all(math.isfinite(v) for v in q):
                    issues["nan"].append((t, f.id, nm))
                elif isinstance(q, float) and not math.isfinite(q):
                    issues["nan"].append((t, f.id, nm))
            head = s.p("headc")
            if not (-s.H * .2 <= head[0] <= show.W + s.H * .2):
                issues["edge"].append((t, f.id, round(head[0])))
            # قدمان
            feet = [show.ground_y - s.p(nm)[1] for nm in ("footL", "footR")]
            if s.k >= 0.9 and min(feet) > s.H * .035:
                # طافت القدمان معًا = الشخصية في الهواء بلا سبب
                issues["float"].append((t, f.id, "كلتاهما", round(min(feet))))
            for nm, gp in zip(("footL", "footR"), feet):
                if gp < -s.H * .030:
                    issues["sink"].append((t, f.id, nm, round(gp)))
            snaps.append(s)

        def wrapped(a, b):
            return any(p[2] - .06 <= t <= p[3] + .06 and {a, b} == {p[0], p[1]}
                       for p in show.wraps)

        # أزواج: تداخل أجسام + يد تخترق
        for a in range(len(snaps)):
            for b in range(a + 1, len(snaps)):
                A, B = snaps[a], snaps[b]
                d = seg_dist(A.p("hip"), A.p("neck"), B.p("hip"), B.p("neck"))
                limit = (A.H + B.H) * .5 * moves.BODY_W * .92
                if {A.fig.id, B.fig.id} in show.pass_pairs(t):
                    continue                            # عبور أمامي متعمّد
                pair = (A.fig.id, B.fig.id)
                if d < limit:
                    run[pair] = run.get(pair, 0) + 1
                    if run[pair] >= int(fps * .22):
                        issues["overlap"].append((t, A.fig.id, B.fig.id, round(d), round(limit)))
                else:
                    run[pair] = 0
                for nm in ("handL", "handR"):
                    if wrapped(A.fig.id, B.fig.id):
                        continue
                    h = A.p(nm)
                    dh = seg_dist(h, h, B.p("hip"), B.p("neck"))
                    dh2 = math.hypot(h[0] - B.p("headc")[0], h[1] - B.p("headc")[1])
                    hr = B.j["head_r"]
                    bad = dh < (A.H + B.H) * .5 * .062 or dh2 < hr * .62
                    hkey = (A.fig.id, nm, B.fig.id)
                    if bad:
                        hrun[hkey] = hrun.get(hkey, 0) + 1
                        if hrun[hkey] >= int(fps * .12):
                            issues["hand"].append(
                                (t, A.fig.id, nm, B.fig.id, round(min(dh, dh2))))
                    else:
                        hrun[hkey] = 0

    def worst(k, key):
        if not issues[k]:
            return None
        return min(issues[k], key=lambda r: key(r))

    print(f"  فحص {n} إطار · {show.duration:.2f}ث")
    names = {"overlap": "تداخل أجسام", "float": "قدم طافية", "sink": "قدم غاطسة",
             "hand": "يد تخترق", "nan": "قيمة NaN", "edge": "خارج الإطار"}
    bad = 0
    for k, label in names.items():
        lst = issues[k]
        if not lst:
            print(f"    ✅ {label}: 0")
            continue
        bad += 1
        w = lst[0]
        print(f"    ⚠️  {label}: {len(lst)} — أولها t={w[0]:.2f} {w[1:]}")
        if verbose:
            for r in lst[:6]:
                print("        ", r)
    if verbose:
        for k in issues:
            if issues[k]:
                print(f"\n  تفصيل {names[k]}:")
                for r in issues[k][:12]:
                    print("   ", r)
    return bad, issues
