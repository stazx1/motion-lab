/*
 * sm-fight.js · طبقة قتال فوق محرّك Stickman Kino.
 *
 * المحرّك الأصلي (MIT, dsauce/stickman-kino) فيه: windup · release · push · pull ·
 * stumble · fall · getUp. هذا الملف يضيف ما ينقص لمشهد عراك حقيقي، بدون لمس
 * ملفات المحرّك — فالترقية من المصدر تبقى نظيفة.
 *
 *   f.guard(t)          رفع اليدين للحماية
 *   f.block(t, d)       صدّ بضربة واحدة (يد متقاطعة)
 *   f.kick(tx, ty, t)   رفسة موجّهة نحو هدف (تستخدم اتجاه الجسم)
 *   f.hitReact(t, dx)   ارتداد الرأس والجسم بعد الإصابة
 *   f.ko(t)             سقوط على الأرض
 *
 *   sc.fx.punchTrail(x1,y1,x2,y2,t)   خط سرعة خلف اللكمة
 *   sc.fx.speedLines(t, d)            خطوط سرعة أفقية
 */
(function (root) {
  if (!root.SM || !root.SM.Figure) return;
  const SM = root.SM;

  // ------------------------------------------------------------------ أوضاع
  // إحداثيات المحرّك: 0 = أمام، 90 = أسفل، -90 = أعلى، 180 = خلف.
  // كل الأرقام مطلقة (لا نسبية) — المحرّك يحوّلها داخليًا.
  Object.assign(SM.poses, {
    // حراسة الملاكمة: العضد للأمام-أسفل والساعد للأمام-أعلى، اليدان أمام الصدر
    guard:     { T: -88, H: -84, uaL: 62, faL: -38, uaR: 56, faR: -30, thL: 94, shL: 91, thR: 84, shR: 93 },
    // حراسة منخفضة: اليدان تنزلان بعد نهاية العراك
    guardLow:  { T: -89, H: -86, uaL: 84, faL: 22, uaR: 78, faR: 28, thL: 93, shL: 91, thR: 85, shR: 93 },
    // صدّ: الساعدان مرفوعان أمام الوجه
    block:     { T: -92, H: -80, uaL: 44, faL: -78, uaR: 38, faR: -84, thL: 96, shL: 90, thR: 82, shR: 94 },
    // كركم الرفسة: الركبة ترتفع والساق تنطوي
    kickWind:  { T: -86, H: -80, uaL: -28, faL: -66, uaR: 72, faR: 34, thL: 92, shL: 90, thR: 22, shR: 112 },
    // فرد الرفسة: الساق تمتد للأمام، والجسم يميل للخلف للاتزان
    kickOut:   { T: -102, H: -94, uaL: 22, faL: 58, uaR: 92, faR: 124, thL: 97, shL: 93, thR: -18, shR: -12 },
    // ارتداد الإصابة: الرأس يرجع والذراعان تتناثران
    recoil:    { T: -110, H: -62, uaL: -58, faL: -96, uaR: -38, faR: -78, thL: 100, shL: 96, thR: 74, shR: 86 },
    // استفزاز: كف مفتوح للأمام
    taunt:     { T: -91, H: -82, uaL: 104, faL: 98, uaR: 26, faR: -58, thL: 93, shL: 91, thR: 87, shR: 89 },
  });

  const P = SM.Figure.prototype;

  // ------------------------------------------------------------------ حركات
  P.guard = function (t, d) {
    this.pose("guard", t, d == null ? 0.22 : d, "power2.out");
    this.emote("determined", t);
    return t + (d == null ? 0.22 : d);
  };

  P.block = function (t, d) {
    this.pose("block", t, 0.1, "power3.out");
    this.emote("worried", t);
    // ارتداد صغير بعد الصدّ
    this.pose("guard", t + 0.16, 0.22, "sine.out");
    return t + (d == null ? 0.5 : d);
  };

  // رفسة: كركم ثم فرد الساق في زمن استجابة قصير
  P.kick = function (tx, ty, t, o) {
    o = o || {};
    if (tx != null) this.face(tx > this.x ? 1 : -1, t);
    const wind = o.wind == null ? 0.20 : o.wind;
    const out = o.out == null ? 0.16 : o.out;
    const hold = o.hold == null ? 0.18 : o.hold;
    this.pose("kickWind", t - wind, wind, "power2.in");
    this.pose("kickOut", t, out, "power3.out");
    this.emote(o.face || "angry", t);
    this.pose("guard", t + out + hold, 0.3, "sine.inOut");
    // الجسم يدفع للأمام قليلاً مع الرفسة
    this.sc.tl.to(this.el, { y: this.hipY - 10 * this.sc.u, duration: out, yoyo: true, repeat: 1 }, this.sc.T(t));
    return t + out + hold + 0.3;
  };

  // ارتداد بعد الإصابة: الرأس يتأخر، الجسم يرجع
  P.hitReact = function (t, dx) {
    const dir = dx == null ? -1 : (dx > 0 ? 1 : -1);
    this.emote("surprised", t);
    this.pose("recoil", t, 0.09, "power4.out");
    // اهتزاز سريع متناقص
    const amp = 12 * this.sc.u;
    this.sc.tl.to(this.el, {
      keyframes: [
        { x: this.x + dir * amp, duration: 0.05, ease: "none" },
        { x: this.x - dir * amp * 0.5, duration: 0.05, ease: "none" },
        { x: this.x + dir * amp * 0.2, duration: 0.05, ease: "none" },
        { x: this.x, duration: 0.06, ease: "none" },
      ],
    }, this.sc.T(t));
    this.pose("stumble", t + 0.22, 0.26, "power2.out");
    return t + 0.5;
  };

  P.ko = function (t) {
    this.emote("sad", t);
    this.pose("stumble", t, 0.3, "power2.in");
    this.pose("lie", t + 0.32, 0.5, "power3.in");
    this.emote("neutral", t + 0.5);
    return t + 0.9;
  };

  // ------------------------------------------------------------------ مؤثرات
  const FX = SM.FX && SM.FX.prototype;
  if (!FX) return;

  FX.punchTrail = function (x1, y1, x2, y2, t, o) {
    o = o || {};
    const sc = this.sc, u = sc.u, n = 3;
    for (let i = 0; i < n; i++) {
      const k = i / n;
      const p = SM.el("path", {
        d: `M${SM.lerp(x1, x2, k * 0.25)},${SM.lerp(y1, y2, k * 0.25)} L${x2},${y2}`,
        fill: "none", stroke: sc._col(o.color || "ink"),
        "stroke-width": (7 - i * 2) * u, "stroke-linecap": "round",
      }, this._layer(o));
      gsap.set(p, { opacity: 0 });
      sc.tl.to(p, { opacity: 0.85 - i * 0.2, duration: 0.04 }, this._T(t));
      sc.tl.to(p, { opacity: 0, duration: 0.14 }, this._T(t + 0.05 + i * 0.02));
    }
    return t + 0.24;
  };

  FX.speedLines = function (t, d, o) {
    o = o || {};
    const sc = this.sc, u = sc.u, g = SM.el("g", {}, this._layer(o));
    const n = o.n || 14;
    for (let i = 0; i < n; i++) {
      const y = (0.12 + this.rnd() * 0.72) * sc.H;
      const len = (140 + this.rnd() * 260) * u;
      const x0 = this.rnd() * sc.W;
      const ln = SM.el("line", {
        x1: x0, y1: y, x2: x0 + len, y2: y,
        stroke: sc._col(o.color || "muted"), "stroke-width": (2 + this.rnd() * 2) * u,
        "stroke-linecap": "round", opacity: 0,
      }, g);
      sc.tl.to(ln, { opacity: 0.5 + this.rnd() * 0.4, duration: 0.08, ease: "none" }, this._T(t + this.rnd() * d * 0.6));
      sc.tl.to(ln, { opacity: 0, x: -120 * u, duration: 0.18, ease: "none" }, this._T(t + d * 0.7));
    }
    return t + d;
  };

  SM.fight = true;
})(typeof window !== "undefined" ? window : globalThis);
