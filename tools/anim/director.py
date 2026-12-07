"""المخرج: يحوّل story.json إلى خط زمني قابل للرسم.

كل ما هو «حساب» يُحسب هنا: مسافات الضربات، مدى اليد، توقيت الحوار،
الدخول/الخروج، الكاميرا. الراسم لا يقرر شيئًا.
"""
import json
import math
import os

from . import moves, rig, voice

STRIKE = {"punch": "lunge", "kick": "kickBase"}
WINDUP = {"punch": "cock", "kick": "kickBase"}


def auto_dur(text):
    """مدة كافية لنطق النص بالعربي (≈٧٠ملي ثانية للحرف)."""
    n = len(text.strip())
    return max(1.1, min(6.0, 0.42 + n * 0.072))


class Fig:
    def __init__(self, fid, spec):
        self.id = fid
        self.look = spec.get("look", fid)
        self.x0 = self.x = spec.get("x", 0)
        self.facing = spec.get("facing", 1)
        self.size = spec.get("size")
        self.keys = []          # (t0, t1, poseA, poseB, xA, xB, ease, cycle)
        self.talk = []          # (t0, t1, seed)

    def pose_at(self, t):
        active = None
        for k in self.keys:
            if k[0] <= t:
                active = k
            else:
                break
        if active is None:
            return {"T": -88, "H": -88, "uaL": 30, "faL": -30, "uaR": 30, "faR": -30,
                    "thL": 96, "shL": 92, "thR": 88, "shR": 92}
        t0, t1, pa, pb, xa, xb, ease, cycle = active
        u = 0.0 if t1 <= t0 else min(1.0, (t - t0) / (t1 - t0))
        e = rig.ease(u, ease)
        if cycle:
            pa, pb = rig.pose_of("walkA"), rig.pose_of("walkB")
            wob = 0.5 + 0.5 * math.sin(u * cycle * math.tau)
            return rig.blend(pa, pb, wob)
        return rig.blend(pa, pb, e)

    def x_at(self, t):
        active = None
        for k in self.keys:
            if k[0] <= t:
                active = k
            else:
                break
        if active is None:
            return self.x0
        t0, t1, pa, pb, xa, xb, ease, cycle = active
        u = 0.0 if t1 <= t0 else min(1.0, (t - t0) / (t1 - t0))
        return xa + (xb - xa) * rig.ease(u, ease)

    def talk_at(self, t):
        for t0, t1, seed in self.talk:
            if t0 <= t <= t1:
                u = (t - t0) / max(.001, t1 - t0)
                # فتح/إغلاق الفم بإيقاع الكلام
                v = abs(math.sin((t * 7.3 + seed) * 3.1)) * (1 - .25 * u)
                if math.sin((t * 2.7 + seed) * 2.0) < -.55:
                    v *= .15
                return min(1.0, v)
        return 0.0

    def expr_at(self, t):
        for t0, t1, ex in getattr(self, "exprs", []):
            if t0 <= t <= t1:
                return ex
        return "neutral"


class Show:
    def __init__(self, story):
        self.story = story
        self.fps = story.get("fps", 30)
        self.W, self.Hh = story.get("size", [1920, 1080])
        self.title = story.get("title", "")
        self.ground_y = story.get("ground", int(self.Hh * 0.86))
        self.names = story.get("names", {})
        self.captions = []      # (t0, t1, who, text)
        self.lines = []         # {fid, t0, dur, text, file}
        self.wraps = []         # (a, b, t0, t1) — لحظات تلامس متعمّد
        self.passes = []        # (الماشي، الآخر، t0, t1) — يعبر خلفه
        self.fx = []            # (t, kind, x, y)
        self.figs = {}
        for fid, spec in story.get("cast", {}).items():
            self.figs[fid] = Fig(fid, spec)
            self.figs[fid].exprs = []
        self.cams = [(0.0, 1.0, self.W / 2, self.Hh * .46, "sine.inOut")]
        self.cursor = 0.0
        self.build(story.get("beats", []))

    def passes_at(self, t):
        out = set()
        for mover, other, t0, t1 in self.passes:
            if t0 <= t <= t1:
                out.add(mover)
        return out

    def pass_pairs(self, t):
        return [{m, o} for m, o, t0, t1 in self.passes if t0 - .04 <= t <= t1 + .04]

    def wraps_at(self, t):
        """أزواج متلامسة في هذه اللحظة — تُرسم أذرعها فوق الجسم الآخر."""
        return [{a, b} for a, b, t0, t1 in self.wraps if t0 - .06 <= t <= t1 + .06]

    def free_slot(self, gap, center, exclude):
        """مركز لشخصيتين تفصلهما gap، بأقصى بُعد عن الشخصيات الثالثة."""
        others = [f.x for fid, f in self.figs.items() if fid not in exclude]
        if not others:
            return center
        lo, hi = gap * .5 + self.W * .04, self.W - gap * .5 - self.W * .04
        need = gap * .42                       # هامش عن الشخصيات الثالثة
        best, best_score = center, -1e9
        c = lo
        while c <= hi:
            viol = 0.0
            for o in others:
                for slot in (c - gap / 2, c + gap / 2):
                    viol += max(0.0, need - abs(o - slot))
            score = -viol * 8 - abs(c - center) * .35
            if score > best_score:
                best, best_score = c, score
            c += 10.0
        return best

    # ------------------------------------------------------------------ كاميرا
    def cam_key(self, t, zoom, cx, cy=None, ease="sine.inOut"):
        self.cams.append((t, zoom, cx,
                          self.Hh * .46 if cy is None else cy, ease))

    def cam_at(self, t):
        keys = self.cams
        i = 0
        for k, key in enumerate(keys):
            if key[0] <= t:
                i = k
            else:
                break
        t0, z0, x0, y0, e0 = keys[i]
        if i + 1 >= len(keys):
            return z0, x0, y0
        t1, z1, x1, y1, _ = keys[i + 1]
        u = 0.0 if t1 <= t0 else min(1.0, (t - t0) / (t1 - t0))
        # إيزينغ المفتاح التالي يطبّق على الفترة قبله
        u = rig.ease(u, e0)
        return z0 + (z1 - z0) * u, x0 + (x1 - x0) * u, y0 + (y1 - y0) * u

    # ------------------------------------------------------------------
    def default_size(self):
        """طول الشخصية بحيث تناسب الإطار."""
        return int(self.Hh * (self.story.get("size_h") or 0.42))

    def H_of(self, f):
        return f.size or self.default_size()

    def build(self, beats):
        t = 0.0
        for b in beats:
            t = self.beat(b, t)
        self.duration = t
        for f in self.figs.values():
            if not f.keys:
                f.keys.append((0, max(.1, t), rig.pose_of("stand" if "stand" in rig.load_poses() else "guard"),
                               rig.pose_of("stand" if "stand" in rig.load_poses() else "guard"),
                               f.x, f.x, "linear", 0))

    def beat(self, b, t):
        kind = b.get("do", "line")
        who = b.get("who")
        f = self.figs.get(who)
        H = self.H_of(f) if f else self.default_size()

        if kind == "line":
            pose = b.get("pose", "guard")
            dur = b.get("dur") or auto_dur(b.get("say", ""))
            p = rig.pose_of(pose)
            f.keys.append((t, t + min(.35, dur * .3), f.pose_at(t), p, f.x, f.x, "sine.inOut", 0))
            f.talk.append((t + .12, t + dur - .08, hash(b.get("say", "")) % 97 / 97))
            f.exprs.append((t, t + dur, b.get("expr", "neutral")))
            if b.get("say"):
                self.lines.append({"fid": who, "t0": t, "dur": dur,
                                   "text": b["say"], "file": b.get("_vf")})
                self.names = story_names = getattr(self, "names", {})
                self.captions.append((t + .08, t + dur - .05,
                                      b.get("as") or story_names.get(who, who), b["say"]))
            if b.get("fx"):
                self.fx.append((t, b["fx"], f.x, self.ground_y - H * .55))
            return t + dur

        if kind == "wait":
            return t + (b.get("dur") or 0.6)

        if kind == "move":
            pose = b.get("pose", "run" if b.get("run") else "walk")
            dist = abs(b["to"] - f.x)
            speed = 1500 if b.get("run") else 760          # px/ثانية عند H=470
            dur = b.get("dur") or max(.25, dist / (speed * H / 470))
            # عدد دورات المشي من المسافة: خطوة واحدة ≈ 0.52H
            cycles = max(1.0, dist / (0.52 * H))
            f.keys.append((t, t + dur, f.pose_at(t), rig.pose_of(pose + "A"), f.x, b["to"],
                           "sine.inOut", cycles))
            lo, hi = min(f.x, b["to"]), max(f.x, b["to"])
            for other in self.figs.values():
                if other is f:
                    continue
                if lo - H * .12 <= other.x <= hi + H * .12:
                    self.passes.append((f.id, other.id, t, t + dur))
            f.x = b["to"]
            return t + dur

        if kind == "pose":
            p = rig.pose_of(b["to"])
            dur = b.get("dur") or .3
            f.keys.append((t, t + dur, f.pose_at(t), p, f.x, f.x, b.get("ease", "power2.out"), 0))
            return t + dur

        if kind == "emote":
            f.exprs.append((t, t + (b.get("dur") or 1.0), b.get("what", "angry")))
            return t + (b.get("dur") or 0)

        if kind == "enter":
            f.x = b["from"]
            f.keys.append((t - .01, t, f.pose_at(t), f.pose_at(t), b["from"], b["from"], "linear", 0))
            dur = b.get("dur") or .7
            f.keys.append((t, t + dur, rig.pose_of("runA"), rig.pose_of("runA"),
                           b["from"], b["to"], "sine.inOut", 4.5))
            f.x = b["to"]
            return t + dur

        if kind == "hit":
            atk = self.figs.get(b.get("by"))
            dfn = self.figs.get(b.get("on"))
            if not atk or not dfn:
                return t
            strike = b.get("kind", "punch")
            target = b.get("at", "chin" if strike == "punch" else "chest")
            limb = "arm" if strike == "punch" else "leg"
            Ha, Hd = self.H_of(atk), self.H_of(dfn)
            sp = rig.pose_of(STRIKE[strike])
            dp = rig.pose_of("guard")
            gap = rig.reach_gap(Ha, sp, dp, target, limb)
            if gap is None:
                gap = rig.ARM_REACH * Ha * .98
            # يقترب الضارب إلى مسافة الإصابة
            atk.x = dfn.x - gap * atk.facing * (1 if atk.facing > 0 else -1)
            atk.x = dfn.x - gap if atk.facing > 0 else dfn.x + gap
            wind = b.get("wind", .12)
            # ١) تراجع (anticipation)
            back = rig.pose_of(WINDUP[strike])
            atk.keys.append((t, t + wind, atk.pose_at(t), back,
                             atk.x - 10 * atk.facing, atk.x + 8 * atk.facing, "power2.out", 0))
            # ٢) الاندفاع والضربة
            atk.keys.append((t + wind, t + wind + .09, back, sp,
                             atk.x + 8 * atk.facing, atk.x, "power3.out", 0))
            # ٣) ارتداد (settle)
            atk.keys.append((t + wind + .09, t + wind + .30, sp, rig.pose_of("guard"),
                             atk.x, atk.x, "power2.inOut", 0))
            # المدافع: يرتد
            dp_hit = rig.pose_of("recoilHit")
            dfn.keys.append((t + wind + .07, t + wind + .19, dfn.pose_at(t), dp_hit,
                             dfn.x, dfn.x + 14 * dfn.facing, "power2.out", 0))
            dfn.keys.append((t + wind + .19, t + wind + .55, dp_hit, rig.pose_of("guard"),
                             dfn.x + 14 * dfn.facing, dfn.x + 10 * dfn.facing, "sine.inOut", 0))
            dfn.exprs.append((t + wind, t + wind + .7, "hit"))
            # موضع المؤثر: على الهدف الفعلي
            hit = rig.landmark(Hd, dp, target)
            hx = dfn.x + (hit[0] if dfn.facing > 0 else -hit[0])
            hy = self.ground_y - rig.LEG_REACH * Hd * rig.HIP_K + hit[1]
            if dfn.facing < 0:
                hx = dfn.x - hit[0]
            self.fx.append((t + wind + .085, "spark", hx, hy))
            th = t + wind + .085
            self.cam_key(th - .05, 1.0, (atk.x + dfn.x) / 2, self.Hh * .46)
            self.cam_key(th + .10, 1.13, (atk.x + dfn.x) / 2, hy, "power2.out")
            self.cam_key(th + .70, 1.0, (atk.x + dfn.x) / 2, self.Hh * .46)
            return t + wind + .55

        if kind == "motion":
            name = b.get("name")
            mv = moves.MOVES.get(name)
            if mv is None:
                raise KeyError(f"حركة غير موجودة: {name}")
            partner = self.figs.get(b.get("with")) if mv.get("two") else None
            Hp = self.H_of(partner) if partner else H
            Hm = max(H, Hp)
            gap = moves.gap_for(name, Hm, b.get("speed", 1))
            if partner:
                # يقتربان من نقطة الوسط إلى مسافة لا تُداخل الأجسام
                mid = self.free_slot(gap, (f.x + partner.x) / 2, {f.id, partner.id})
                left, right = (f, partner) if f.x <= partner.x else (partner, f)
                t_app = min(.55, max(.25, (abs(f.x - partner.x) - gap) / (760 * Hm / 470)))
                for fig, tx in ((left, mid - gap / 2), (right, mid + gap / 2)):
                    x0 = fig.x
                    fig.keys.append((t, t + t_app, fig.pose_at(t), rig.pose_of("walkA"),
                                     fig.x, tx, "sine.inOut",
                                     max(1.0, abs(tx - fig.x) / (0.52 * Hm))))
                    fig.x = tx
                    lo, hi = min(x0, tx), max(x0, tx)
                    for other in self.figs.values():
                        if other.id in (fig.id, partner.id):
                            continue
                        if lo - Hm * .12 <= other.x <= hi + Hm * .12:
                            self.passes.append((fig.id, other.id, t, t + t_app))
                czoom = 1.0 + .045 * (Hm / 475)
                ccy = self.ground_y - Hm * .55
                self.cam_key(t - t_app, self.cam_at(max(0, t - t_app))[0], mid, self.Hh * .46)
                self.cam_key(t + .18, czoom, mid, ccy)
                t += t_app
            if mv.get("wrap") and partner:
                self.wraps.append((f.id, partner.id, t, t + moves.total(name)))
            speed = b.get("speed", 1) or 1
            for frame, which in ((mv.get("frames", []), f), (mv.get("partner", []), partner)):
                if not frame or which is None:
                    continue
                tt = t
                base_x = which.x
                pdx = mv.get("partner_dx", 0) * Hm if which is partner else 0
                for fr in frame:
                    d = fr["dur"] / speed
                    px = rig.pose_of(fr["pose"])
                    which.keys.append((tt, tt + d, which.pose_at(tt), px,
                                       which.x, which.x + pdx * (1 if fr["dx"] or pdx else 0),
                                       fr.get("ease", "sine.inOut"), 0))
                    if pdx and fr["pose"] not in ("guard",):
                        which.x = base_x + pdx
                    tt += d
                if mv.get("hit_at") and which is partner:
                    hit = rig.landmark(Hm, rig.pose_of("guard"), mv["hit_at"])
                    hx = partner.x + (hit[0] if partner.facing > 0 else -hit[0])
                    hy = self.ground_y - rig.LEG_REACH * Hm * rig.HIP_K + hit[1]
                    self.fx.append((t + .16 / speed, "spark", hx, hy))
            t += sum(fr["dur"] for fr in mv.get("frames", [])) / speed
            self.cam_key(t + .12, 1.0, mid if partner else f.x, self.Hh * .46)
            if mv.get("hold"):
                last = mv["frames"][-1]["pose"] if mv.get("frames") else "guard"
                for which in (f, partner):
                    if which is None:
                        continue
                    which.keys.append((t, t + mv["hold"], rig.pose_of(last),
                                       rig.pose_of(last), which.x, which.x, "linear", 0))
                if mv.get("two"):
                    f.exprs.append((t - .3, t + mv["hold"], "smile"))
                    if partner:
                        partner.exprs.append((t - .3, t + mv["hold"], "smile"))
                t += mv["hold"]
            return t

        if kind == "camera":
            dur = b.get("dur") or .8
            at = b.get("at")
            cx = at[0] if at else (sum(f.x for f in self.figs.values()) /
                                   max(1, len(self.figs)))
            cy = at[1] if at else None
            self.cam_key(t, b.get("zoom_from") or self.cam_at(t)[0],
                         self.cam_at(t)[1], self.cam_at(t)[2])
            self.cam_key(t + dur, b.get("zoom", 1.15), cx, cy, b.get("ease", "sine.inOut"))
            return t + dur

        if kind == "fx":
            self.fx.append((t, b.get("what", "spark"), b.get("x", self.W / 2),
                            b.get("y", self.Hh / 2)))
            return t

        return t


def load(path, with_voice=False):
    with open(path, encoding="utf-8") as fh:
        story = json.load(fh)
    if with_voice:
        prep = voice.prepass(story)
        voice.apply_durations(story, prep)
        for i, (fp, _d, _v) in prep.items():
            story["beats"][i]["_vf"] = fp
    show = Show(story)
    show.story["_path"] = path
    return show


def summary(show):
    lines = [f"  {show.title or 'بلا عنوان'} · {show.duration:.2f}s · {show.fps}fps · "
             f"{show.W}×{show.Hh}"]
    for fid, f in show.figs.items():
        lines.append(f"  · {fid:8} {f.look:8} x={f.x:6.0f} facing={f.facing:+d} "
                     f"keys={len(f.keys)}")
    for c in show.captions:
        lines.append(f"  💬 {c[0]:5.2f}–{c[1]:5.2f} {c[2]}: {c[3]}")
    for x in show.fx:
        lines.append(f"  ✦ {x[0]:5.2f} {x[1]} @({x[2]:.0f},{x[3]:.0f})")
    return "\n".join(lines)
