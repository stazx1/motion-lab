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

    # ------------------------------------------------------------ خلفية
    def paper(self, color):
        self.d.rectangle([0, 0, self.W * self.ss, self.Hh * self.ss], fill=color)

    def ground(self, y, color=(226, 215, 195)):
        s = self.ss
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
               expr="neutral", alpha=255):
        s = self.ss
        j = rig.joint(H, pose)
        hipY = ground - rig.LEG_REACH * H * rig.HIP_K
        L = LOOKS.get(look, LOOKS["classic"])
        skin = L.get("skin") or PAPER
        shirt = L.get("shirt") or skin
        pants = L.get("pants") or skin
        pad = H * 0.016 * s

        def P(name):
            q = j[name]
            return ((x + q[0] * facing) * s, (hipY + q[1]) * s)

        # ---- رجل خلفية
        self.limb([P("hip"), P("kneeL"), P("footL")],
                  [H * .100 * s, H * .074 * s, H * .058 * s], mix(pants, 1.75), pad)
        self._shoe(P("footL"), H, s)
        # ---- ذراع خلفية
        armL = [P("shoulder"), P("elbowL"), P("handL")]
        self.limb(armL, [H * .078 * s, H * .064 * s, H * .052 * s], mix(skin, 1.04), pad)
        self._sleeve(armL, shirt, H, s, pad)
        self._fist(P("handL"), H, s, mix(skin, .95))
        # ---- جذع
        self.limb([P("hip"), P("neck")], [H * .182 * s, H * .232 * s], shirt, pad)
        # ---- رجل أمامية
        self.limb([P("hip"), P("kneeR"), P("footR")],
                  [H * .100 * s, H * .074 * s, H * .058 * s], pants, pad)
        self._shoe(P("footR"), H, s)
        # ---- رقبة + رأس
        hx, hy = P("headc")
        nx, ny = P("neck")
        self.limb([(nx, ny), (hx, hy)], [H * .050 * s, H * .050 * s], skin, pad * .6)
        hr = j["head_r"] * s * 1.16                       # رأس كرتوني أكبر
        dx, dy = hx - nx, hy - ny
        ln = math.hypot(dx, dy) or 1.0
        self._head(hx + dx / ln * hr * .16, hy + dy / ln * hr * .16, hr,
                   L, facing, expr, talk, H, s)
        # ---- ذراع أمامية
        armR = [P("shoulder"), P("elbowR"), P("handR")]
        self.limb(armR, [H * .078 * s, H * .064 * s, H * .052 * s], skin, pad)
        self._sleeve(armR, shirt, H, s, pad)
        self._fist(P("handR"), H, s, skin)
        return j

    def _shoe(self, q, H, s):
        x, y = q
        rx, ry = H * .050 * s, H * .024 * s
        self.d.ellipse([x - rx, y - ry, x + rx * 1.25, y + ry], fill=INK)

    def _fist(self, q, H, s, fill):
        r = H * .038 * s
        self.disc(q[0], q[1], r, fill, pad=H * .012 * s)

    def _sleeve(self, pts, color, H, s, pad):
        """كم قصير: تغطية الثلث الأول من الذراع."""
        (x0, y0), (x1, y1) = pts[0], pts[1]
        t = 0.62
        ex, ey = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        self.limb([(x0, y0), (ex, ey)], [H * .092 * s, H * .076 * s], color, pad)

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
