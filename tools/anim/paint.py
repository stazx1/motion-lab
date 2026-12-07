"""رسم الشخصيات والخلفية والنصوص العربية — PIL فقط، بلا متصفح.

كل الهندسة بوحدات H (طول الشخصية): نصف قطر الرأس 0.1H.
الحدود تُرسم بالطريقة الكلاسيكية: شكل حبر أوسع ثم الشكل الملوّن فوقه،
لأن `outline=` في PIL يأكل الأشكال الضيقة ويحوّلها لخط أسود.

العربي يُرسم بـ raqm (تشكيل واتجاه صحيح): direction="rtl".
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

from . import rig

PAPER = (243, 238, 227)
INK = (26, 22, 18)
ACCENT = (179, 39, 45)
SECOND = (232, 178, 28)
FONT_AR = "/system/fonts/NotoNaskhArabic-Bold.ttf"
FONT_AR_R = "/system/fonts/NotoNaskhArabic-Regular.ttf"

LOOKS = {
    "hamed": dict(skin="#EFD9BE", shirt="#2E6F6A", pants="#24211C",
                  hair="short", hair_color="#1A1612", brow="flat"),
    "noura": dict(skin="#F6E3C8", shirt="#E8B21C", pants="#2A2722",
                  hair="ponytail", hair_color="#1A1612", cap="#B3272D", brow="angle"),
    "shaker": dict(skin="#E7D2B4", shirt="#3E7C74", pants="#22201C",
                   hair="buzz", hair_color="#2A241C", glasses=True, brow="flat"),
    "classic": dict(skin=PAPER, shirt=None, pants=None, hair=None),
    "zeke": dict(skin=PAPER, shirt="#FFC531", pants="#24211C", hair=None,
                 cap="#E63946", brow="flat"),
}

_fonts = {}


def font(size, bold=True):
    key = (int(size), bold)
    if key not in _fonts:
        path = FONT_AR if bold else FONT_AR_R
        if not os.path.exists(path):
            path = "/system/fonts/DroidSansFallback.ttf"
        _fonts[key] = ImageFont.truetype(path, max(8, int(size)))
    return _fonts[key]


def mix(color, k):
    """تغميق/تفتيح لون."""
    c = color.lstrip("#")
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(max(0, min(255, int(v * k))) for v in (r, g, b))


class Canvas:
    def __init__(self, w, h, ss=2, paper=PAPER):
        self.W, self.Hh, self.ss = w, h, ss
        self.img = Image.new("RGB", (w * ss, h * ss), paper)
        self.d = ImageDraw.Draw(self.img, "RGBA")
        self.ink = INK
        self.z, self.cx, self.cy = 1.0, w / 2, h / 2
        self.shx = self.shy = 0.0

    # ------------------------------------------------------------ كاميرا
    def set_cam(self, z=1.0, cx=None, cy=None, shx=0.0, shy=0.0):
        """التحويل يُطبَّق على الإحداثيات فقط — بلا قصّ ولا تصغير، فمجاني."""
        self.z = z
        self.cx = self.W / 2 if cx is None else cx
        self.cy = self.Hh * .5 if cy is None else cy
        self.shx, self.shy = shx, shy

    def px(self, x):
        return (x - self.cx) * self.z + self.W / 2 + self.shx

    def py(self, y):
        return (y - self.cy) * self.z + self.Hh / 2 + self.shy

    # ------------------------------------------------------------ خلفية
    def paper(self, color):
        self.d.rectangle([0, 0, self.W * self.ss, self.Hh * self.ss], fill=color)

    def ground(self, y, color=(226, 215, 195)):
        s = self.ss
        y = self.py(y)
        self.d.rectangle([0, y * s, self.W * s, self.Hh * s], fill=color)
        self.d.line([0, y * s, self.W * s, y * s], fill=INK, width=max(2, int(3 * s)))

    def shadow(self, x, y, w, alpha=38):
        s = self.ss
        self.d.ellipse([(x - w / 2) * s, (y - w * .085) * s,
                        (x + w / 2) * s, (y + w * .085) * s], fill=(20, 16, 12, alpha))

    def text(self, x, y, txt, size, color=INK, anchor="mm"):
        self.d.text((x * self.ss, y * self.ss), txt, font=font(size * self.ss),
                    fill=color, anchor=anchor, direction="rtl", language="ar")

    # ------------------------------------------------------------ أشكال
    def _taper(self, pts, widths, fill):
        """شكل متدرّج العرض حول خط مفاصل (بلا outline)."""
        left, right = [], []
        n = len(pts)
        for i, (x, y) in enumerate(pts):
            if i == 0:
                dx, dy = pts[1][0] - x, pts[1][1] - y
            elif i == n - 1:
                dx, dy = x - pts[-2][0], y - pts[-2][1]
            else:
                dx, dy = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
            ln = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / ln, dx / ln
            hw = widths[i] / 2
            left.append((x + nx * hw, y + ny * hw))
            right.append((x - nx * hw, y - ny * hw))
        self.d.polygon(left + right[::-1], fill=fill)

    def limb(self, pts, widths, fill, pad):
        self._taper(pts, [w + pad * 2 for w in widths], INK)
        self._taper(pts, widths, fill)

    def disc(self, x, y, r, fill, pad=0):
        if pad:
            self.d.ellipse([x - r - pad, y - r - pad, x + r + pad, y + r + pad], fill=INK)
        self.d.ellipse([x - r, y - r, x + r, y + r], fill=fill)

    def oval(self, cx, cy, rx, ry, fill, pad=0):
        if pad:
            self.d.ellipse([cx - rx - pad, cy - ry - pad, cx + rx + pad, cy + ry + pad], fill=INK)
        self.d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=fill)

    # ------------------------------------------------------------ شخصية
    def figure(self, x, ground, H, pose, look="hamed", facing=1, talk=0.0,
               expr="neutral", alpha=255, style="stick", part="all"):
        x, ground, H = self.px(x), self.py(ground), H * self.z
        if style == "stick":
            return self._stick(x, ground, H, pose, look, facing, talk, expr, part)
        s = self.ss
        j = rig.joint(H, pose)
        hipY = ground - rig.LEG_REACH * H * rig.hip_k(pose)
        j, dy = rig.plant(j, ground, hipY, H, rig.hip_k(pose))
        hipY += dy
        L = LOOKS.get(look, LOOKS["classic"])
        skin = L.get("skin") or PAPER
        shirt = L.get("shirt") or skin
        pants = L.get("pants") or skin
        pad = H * 0.017 * s
        back = 1.65 if L.get("pants") else 1.0

        def P(name):
            q = j[name]
            yy = hipY + q[1]
            if name in ("footL", "footR") and yy > ground:
                yy = ground
            return ((x + q[0] * facing) * s, yy * s)

        def limb(pts, widths, fill, extra=0):
            self.limb(pts, widths, fill, pad + extra)

        # ---- رجل خلفية (أفتح لتفصل عن الأمامية)
        limb([P("hip"), P("kneeL"), P("footL")],
             [H * .118 * s, H * .086 * s, H * .066 * s], mix(pants, back))
        self._shoe(P("footL"), H, s, mix(pants, back))
        # ---- ذراع خلفية
        armL = [P("shoulder"), P("elbowL"), P("handL")]
        limb(armL, [H * .086 * s, H * .070 * s, H * .058 * s], mix(skin, 1.05))
        self._sleeve(armL, mix(shirt, 1.12), H, s, pad)
        self._fist(P("handL"), H, s, mix(skin, 1.05))
        # ---- حوض (يربط الجذع بالرجلين)
        hip = P("hip")
        self.disc(hip[0], hip[1], H * .082 * s, pants, pad * .9)
        # ---- جذع
        limb([P("hip"), P("neck")], [H * .190 * s, H * .250 * s], shirt)
        # ---- كتفان مستديرة
        nk = P("neck")
        for _ in range(2):
            self.disc(nk[0], nk[1], H * .096 * s, shirt, pad * .7)
        # ---- رجل أمامية
        limb([P("hip"), P("kneeR"), P("footR")],
             [H * .118 * s, H * .086 * s, H * .066 * s], pants)
        self._shoe(P("footR"), H, s, pants)
        # ---- رقبة + رأس
        hx, hy = P("headc")
        nx, ny = P("neck")
        limb([(nx, ny), (hx, hy)], [H * .058 * s, H * .054 * s], skin, pad * .3)
        hr = j["head_r"] * s * 1.06
        dx, dy = hx - nx, hy - ny
        ln = math.hypot(dx, dy) or 1.0
        self._head(hx + dx / ln * hr * .16, hy + dy / ln * hr * .16, hr,
                   L, facing, expr, talk, H, s)
        # ---- ذراع أمامية
        armR = [P("shoulder"), P("elbowR"), P("handR")]
        limb(armR, [H * .086 * s, H * .070 * s, H * .058 * s], skin)
        self._sleeve(armR, shirt, H, s, pad)
        self._fist(P("handR"), H, s, skin)
        return j


    # ------------------------------------------------------------ ستيك
    def _stick(self, x, ground, H, pose, look="hamed", facing=1, talk=0.0,
               expr="neutral", part="all"):
        s = self.ss
        j = rig.joint(H, pose)
        hipY = ground - rig.LEG_REACH * H * rig.hip_k(pose)
        j, dy = rig.plant(j, ground, hipY, H, rig.hip_k(pose))
        hipY += dy
        L = LOOKS.get(look, {})
        ink = self.ink
        w = max(2, int(H * 0.030 * s))
        accent = L.get("cap") or L.get("shirt")

        def P(name):
            q = j[name]
            yy = hipY + q[1]
            if name in ("footL", "footR") and yy > ground:
                yy = ground
            return ((x + q[0] * facing) * s, yy * s)

        def seg(a, b, color=ink, width=w):
            self.d.line([*a, *b], fill=color, width=width, joint="curve")
            r = width / 2
            for q in (a, b):
                self.d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=color)

        # الأطراف الخلفية أفتح قليلًا (عمق)
        back = (60, 54, 48)
        if part == "body":
            self._stick_body(P, seg, j, L, facing, talk, expr, H, s, w, ink)
            return j
        if part == "arms":
            self._stick_arms(P, seg, ink, w)
            return j
        seg(P("hip"), P("kneeL"), back)
        seg(P("kneeL"), P("footL"), back)
        seg(P("shoulder"), P("elbowL"), back)
        seg(P("elbowL"), P("handL"), back)
        seg(P("hip"), P("neck"))
        seg(P("hip"), P("kneeR"))
        seg(P("kneeR"), P("footR"))
        seg(P("shoulder"), P("elbowR"))
        seg(P("elbowR"), P("handR"))

        # يد وقدم كنقاط
        for nm in ("handL", "handR"):
            q = P(nm)
            r = w * 0.95
            self.d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=ink)
        for nm in ("footL", "footR"):
            q = P(nm)
            self.d.ellipse([q[0] - w * 1.05, q[1] - w * .55, q[0] + w * 1.35, q[1] + w * .75],
                           fill=ink)

        # الرأس
        hx, hy = P("headc")
        r = j["head_r"] * s
        lw = max(2, int(H * 0.024 * s))
        self.d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=L.get("skin") or PAPER,
                       outline=ink, width=lw)
        # قبعة (اختصار: قوس فوق الرأس)
        if L.get("cap"):
            self.d.pieslice([hx - r, hy - r, hx + r, hy + r], 180, 360, fill=L["cap"])
            self.d.ellipse([hx - r, hy - r, hx + r, hy + r], outline=ink, width=lw)
            brim = [(hx + r * .1 * facing, hy - r * .34), (hx + r * 1.55 * facing, hy - r * .30),
                    (hx + r * 1.45 * facing, hy - r * .10), (hx + r * .1 * facing, hy - r * .12)]
            self.d.polygon(brim, fill=L["cap"])
            self.d.line(brim[:2], fill=ink, width=max(1, lw // 2))

        # وجه بسيط
        if r > 16 * s:
            er = r * .10
            for ex in (.18, .58):
                exx = hx + r * ex * facing
                self.d.ellipse([exx - er, hy - r * .12 - er, exx + er, hy - r * .12 + er], fill=ink)
            mh = .10 + (.20 * talk if talk else 0)
            if talk or expr in ("shout", "laugh", "angry", "smile"):
                mx = hx + r * .36 * facing
                my = hy + r * .40
                self.d.ellipse([mx - r * .16, my - r * mh * .5, mx + r * .16, my + r * mh * .6],
                               fill=(92, 34, 32) if mh > .14 else PAPER, outline=ink,
                               width=max(1, lw // 2))
            else:
                mx = hx + r * .36 * facing
                self.d.arc([mx - r * .17, hy + r * .30, mx + r * .17, hy + r * .52],
                           10, 170, fill=ink, width=max(1, lw // 2))
        return j

    def _stick_body(self, P, seg, j, L, facing, talk, expr, H, s, w, ink):
        back = (60, 54, 48)
        seg(P("hip"), P("kneeL"), back)
        seg(P("kneeL"), P("footL"), back)
        seg(P("hip"), P("neck"))
        seg(P("hip"), P("kneeR"))
        seg(P("kneeR"), P("footR"))
        for nm in ("footL", "footR"):
            q = P(nm)
            self.d.ellipse([q[0] - w * 1.05, q[1] - w * .55, q[0] + w * 1.35, q[1] + w * .75],
                           fill=ink)
        hx, hy = P("headc")
        r = j["head_r"] * s
        lw = max(2, int(H * 0.024 * s))
        self.d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=L.get("skin") or PAPER,
                       outline=ink, width=lw)
        if L.get("cap"):
            self.d.pieslice([hx - r, hy - r, hx + r, hy + r], 180, 360, fill=L["cap"])
            self.d.ellipse([hx - r, hy - r, hx + r, hy + r], outline=ink, width=lw)
            brim = [(hx + r * .02 * facing, hy - r * .50), (hx + r * 1.58 * facing, hy - r * .54),
                    (hx + r * 1.50 * facing, hy - r * .22), (hx + r * .02 * facing, hy - r * .14)]
            self.d.polygon(brim, fill=L["cap"])
            self.d.line(brim[:2], fill=ink, width=max(1, lw // 2))
        if r > 16 * s:
            er = r * .10
            for ex in (.18, .58):
                exx = hx + r * ex * facing
                self.d.ellipse([exx - er, hy - r * .12 - er, exx + er, hy - r * .12 + er],
                               fill=ink)
            mh = .10 + (.20 * talk if talk else 0)
            mx = hx + r * .36 * facing
            if talk or expr in ("shout", "laugh", "angry", "smile"):
                my = hy + r * .40
                self.d.ellipse([mx - r * .16, my - r * mh * .5, mx + r * .16, my + r * mh * .6],
                               fill=(92, 34, 32) if mh > .14 else PAPER, outline=ink,
                               width=max(1, lw // 2))
            else:
                self.d.arc([mx - r * .17, hy + r * .30, mx + r * .17, hy + r * .52],
                           10, 170, fill=ink, width=max(1, lw // 2))

    def _stick_arms(self, P, seg, ink, w):
        seg(P("shoulder"), P("elbowL"), (60, 54, 48))
        seg(P("elbowL"), P("handL"), (60, 54, 48))
        seg(P("shoulder"), P("elbowR"))
        seg(P("elbowR"), P("handR"))
        for nm in ("handL", "handR"):
            q = P(nm)
            r = w * 0.95
            self.d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=ink)

    def _shoe(self, q, H, s, color=INK):
        """حذاء: إسفين للأمام."""
        x, y = q
        L_, Hh = H * .085 * s, H * .040 * s
        self._taper([(x - L_ * .28, y - Hh * .35), (x + L_ * .22, y - Hh * .30), (x + L_ * .30, y + Hh * .25)],
                    [Hh * 1.5, Hh * 1.35, Hh * .9], INK)
        self._taper([(x - L_ * .30, y - Hh * .30), (x + L_ * .18, y - Hh * .26), (x + L_ * .26, y + Hh * .18)],
                    [Hh * 1.15, Hh * 1.05, Hh * .7], color)

    def _fist(self, q, H, s, fill):
        r = H * .044 * s
        self.disc(q[0], q[1], r, fill, pad=H * .013 * s)

    def _sleeve(self, pts, color, H, s, pad):
        """كم قصير: تغطية الثلث الأول من الذراع."""
        (x0, y0), (x1, y1) = pts[0], pts[1]
        t = 0.60
        ex, ey = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        self.limb([(x0, y0), (ex, ey)], [H * .108 * s, H * .092 * s], color, pad)

    # ------------------------------------------------------------ الرأس
    def _head(self, cx, cy, r, L, facing, expr, talk, H, s):
        d = self.d
        skin = L.get("skin") or PAPER
        f = facing
        pad = H * .015 * s
        hair = L.get("hair")

        # ذيل شعر خلفي
        if hair == "ponytail":
            self.oval(cx - r * 1.15 * f, cy + r * .10, r * .34, r * .50,
                      L["hair_color"], pad * .8)
        # الجمجمة
        self.disc(cx, cy, r, skin, pad)
        # شعر أعلى (قوس)
        if hair in ("short", "buzz", "ponytail"):
            box = [cx - r * 1.02 - pad, cy - r * 1.02 - pad,
                   cx + r * 1.02 + pad, cy + r * 1.02 + pad]
            d.pieslice(box, 182, 352, fill=L["hair_color"])
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=skin)
            inb = [cx - r * 1.02 - pad, cy - r * 1.02 - pad,
                   cx + r * 1.02 + pad, cy + r * 1.02 + pad]
            d.pieslice(inb, 186, 300, fill=L["hair_color"])
            if hair == "buzz":
                d.pieslice([cx - r * .99, cy - r * .99, cx + r * .99, cy + r * .99],
                           190, 330, fill=L["hair_color"])
        # أذن
        self.oval(cx - r * .93 * f, cy - r * .04, r * .16, r * .20, skin, pad * .7)

        # قبعة
        if L.get("cap"):
            cap = L["cap"]
            outer = [cx - r * 1.05 - pad, cy - r * 1.02 - pad,
                     cx + r * 1.05 + pad, cy + r * 1.02 + pad]
            d.pieslice(outer, 178, 356, fill=INK)
            d.pieslice([cx - r * 1.05, cy - r * 1.02, cx + r * 1.05, cy + r * 1.02],
                       180, 354, fill=cap)
            brim = [(.02, -.50), (1.58, -.54), (1.50, -.22), (.02, -.14)]
            pts = [(cx + bx * r * f, cy + by * r) for bx, by in brim]
            self._taper(pts + [pts[0]], [pad * 2] * 5, INK)
            d.polygon(pts, fill=cap)
            d.line([cx - r * .98 * f, cy - r * .30, cx + r * .95 * f, cy - r * .30],
                   fill=INK, width=max(2, int(pad * .8)))

        # ملامح
        lid, mh, mw, tilt = {
            "neutral": (0.00, .06, .19, 0.00),
            "angry": (0.01, .07, .17, .14),
            "shout": (-.08, .24, .21, -.13),
            "laugh": (.16, .20, .22, -.05),
            "hit": (.20, .18, .17, -.07),
            "sad": (.13, .09, .15, .20),
            "smile": (0.00, .10, .19, -.03),
        }.get(expr, (0.00, .06, .19, 0.00))
        if talk:
            mh = max(mh, .04 + .20 * talk)

        for ex, sc in ((.24, 1.0), (.66, .82)):
            ew, eh = r * .175 * sc, r * .205 * sc
            exx, eyy = cx + ex * r * f, cy - r * .06 + lid * r
            self.oval(exx, eyy, ew, eh, (255, 252, 246), pad * .55)
            self.disc(exx + r * .035 * f, eyy + r * .01, r * .088 * sc, INK)
            self.disc(exx - r * .01 * f, eyy - r * .045, r * .030 * sc, (255, 255, 255))

        for ex, sc in ((.24, 1.0), (.66, .8)):
            bx, by = cx + ex * r * f, cy - r * .38
            d.line([bx - r * .18 * sc, by + tilt * r, bx + r * .16 * sc, by - tilt * r * .6],
                   fill=INK, width=max(2, int(r * .075)))

        d.line([cx + r * .90 * f, cy - r * .02, cx + r * 1.00 * f, cy + r * .11],
               fill=INK, width=max(2, int(r * .045)))

        mx, my = cx + r * .48 * f, cy + r * .42
        if mh > .10:
            self.oval(mx, my, r * mw, r * mh * .62, (92, 34, 32), pad * .5)
            self.oval(mx - r * mw * .25, my + r * mh * .18, r * mw * .45, r * mh * .22, (198, 96, 96))
        else:
            d.arc([mx - r * mw, my - r * .10, mx + r * mw * .6, my + r * .10],
                  20, 160, fill=INK, width=max(2, int(r * .05)))

        if L.get("glasses"):
            for ex, sc in ((.24, 1.0), (.66, .8)):
                ew = r * .24 * sc
                exx, eyy = cx + ex * r * f, cy - r * .06
                self.oval(exx, eyy, ew, ew * .92, (255, 255, 255, 40), pad * .5)

    # ------------------------------------------------------------ مؤثرات
    def spark(self, x, y, t, accent=ACCENT):
        s = self.ss
        for i in range(9):
            a = (i / 9) * math.tau + .3
            r0 = (10 + 30 * t) * s
            r1 = r0 + (16 + 30 * t) * s
            self.d.line([x * s + math.cos(a) * r0, y * s + math.sin(a) * r0,
                         x * s + math.cos(a) * r1, y * s + math.sin(a) * r1],
                        fill=accent, width=max(2, int(4 * s * (1 - t * .55))))
        if t < .45:
            r = (12 + 30 * t) * s
            self.d.ellipse([x * s - r, y * s - r, x * s + r, y * s + r],
                           outline=accent, width=max(2, int(4 * s * (1 - t * 2.2))))

    def puff(self, x, y, t, color=(206, 194, 172)):
        s = self.ss
        for i in range(5):
            a = (i / 5) * math.tau
            r = (10 + 46 * t) * s
            rad = (8 + 14 * t) * s
            self.d.ellipse([x * s + math.cos(a) * r - rad, y * s + math.sin(a) * r * .45 - rad,
                            x * s + math.cos(a) * r + rad, y * s + math.sin(a) * r * .45 + rad],
                           fill=(*color, int(150 * (1 - t))))

    # ------------------------------------------------------------ نصوص
    def caption(self, text, who=None):
        s = self.ss
        W, Hh = self.W, self.Hh
        size = int(min(W, Hh) * .045)
        fnt = font(size * s)
        pad = int(size * .5 * s)
        tw = self.d.textlength(text, font=fnt, direction="rtl")
        wname = self.d.textlength(who, font=font(size * .74 * s), direction="rtl") if who else 0
        bw = min(W * s - 40 * s, tw + wname + pad * 2.6)
        bh = size * s * 1.85
        x1, y1 = W * s - 30 * s, Hh * s - 44 * s
        x0, y0 = x1 - bw, y1 - bh
        self.d.rounded_rectangle([x0, y0, x1, y1], radius=bh * .34, fill=(24, 20, 17, 240))
        tx = x1 - pad
        if who:
            self.d.text((tx, y1 - bh * .26), who, font=font(size * .74 * s),
                        fill=SECOND, anchor="rs", direction="rtl", language="ar")
            tx -= wname + size * .55 * s
        self.d.text((tx, y1 - bh * .20), text, font=fnt, fill=(250, 246, 238),
                    anchor="rs", direction="rtl", language="ar")

    def title(self, text, color=(126, 116, 100)):
        self.text(self.W / 2, 44, text, int(min(self.W, self.Hh) * .030), color)

    # ------------------------------------------------------------ تصدير
    def finish(self):
        if self.ss == 2:
            return self.img.reduce(2)          # أسرع ٥× من LANCZOS وجودته كافية
        if self.ss != 1:
            return self.img.resize((self.W, self.Hh), Image.BILINEAR)
        return self.img

    def rgb_bytes(self):
        return self.finish().tobytes()
