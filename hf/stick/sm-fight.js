/*
 * sm-fight.js · طبقة قتال فوق محرّك Stickman Kino.
 *
 * المحرّك الأصلي (MIT, dsauce/stickman-kino) فيه: windup · release · push · pull ·
 * stumble · fall · getUp — أوضاع عامة، لا لكمات ولا رفسات موزونة. هذا الملف
 * يضيف طبقة قتال حقيقية بدون لمس ملفات المحرّك، فالترقية من المصدر تبقى نظيفة.
 *
 * إحداثيات المحرّك: زوايا مطلقة بالدرجات، 0 = أمام الشخصية، 90 = أسفل،
 * -90 = أعلى، 180 = خلف. الشخصية التي تنظر يمينًا هي الأساس، واليسرى مرآة.
 *
 *   f.stance(t)                 وقفة قتال
 *   f.punch(tx, ty, t)          لكمة تنتهي قبضةُها على الهدف بالضبط (حلّ ذراع)
 *   f.kickFoot(tx, ty, t)       رفسة تنتهي قدمُها على الهدف بالضبط (حلّ ساق)
 *   f.hurt(t, dir, o)           تلقّي الضربة: رجوع الجذع والرأس ثم ترنّح
 *   f.blockHit(t)               صدّ مع دفع للخلف
 *   f.duck(t, d)                انخفاض تحت اللكمة
 *   f.speak(t0, t1, base)       كلام: هزّ رأس ونطق فم على مدى السطر
 *
 *   sc.fx.hitSpark(x, y, t)     نجمة صغيرة + خطوط ارتداد
 *   sc.fx.punchTrail(...)       خط سرعة خلف اللكمة
 *   sc.fx.speedLines(t, d)      خطوط سرعة أفقية
 */
(function (root) {
  if (!root.SM || !root.SM.Figure) return;
  const SM = root.SM;
  const R = Math.PI / 180;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  // ------------------------------------------------------------------ أوضاع
  // كل وضع هنا مبني على تشريح الشخصية: العضد .195H، الساعد .185H، الفخذ .24H،
  // الساق .235H. الوقفة الجانبية للقتال: الرجل الخلفية مثنية، الصدر مائل قليلًا.
  Object.assign(SM.poses, {
    guard:    { T: -86, H: -84, uaL: 52, faL: -30, uaR: 44, faR: -38, thL: 98, shL: 92, thR: 72, shR: 94 },
    guardLow: { T: -87, H: -86, uaL: 76, faL: 14, uaR: 70, faR: 8, thL: 96, shL: 92, thR: 80, shR: 93 },
    blockHi:  { T: -92, H: -78, uaL: 26, faL: -78, uaR: 18, faR: -86, thL: 97, shL: 92, thR: 74, shR: 95 },
    cock:     { T: -80, H: -86, uaL: 50, faL: -34, uaR: 126, faR: 156, thL: 100, shL: 93, thR: 70, shR: 92 },
    lunge:    { T: -72, H: -62, uaL: 62, faL: -14, uaR: 0, faR: 0, thL: 106, shL: 86, thR: 52, shR: 84 },
    recoilHit:{ T: -114, H: -138, uaL: -16, faL: -54, uaR: -8, faR: -46, thL: 104, shL: 96, thR: 66, shR: 80 },
    stumbleF: { T: -70, H: -54, uaL: 122, faL: 152, uaR: 114, faR: 144, thL: 70, shL: 112, thR: 112, shR: 96 },
    duck:     { T: -58, H: -46, uaL: 60, faL: -24, uaR: 52, faR: -30, thL: 104, shL: 76, thR: 58, shR: 80 },
    kneeUp:   { T: -92, H: -88, uaL: 46, faL: -26, uaR: 74, faR: 22, thL: 96, shL: 92, thR: 16, shR: 104 },
    kickBase: { T: -102, H: -96, uaL: 10, faL: -58, uaR: 88, faR: 42, thL: 96, shL: 92, thR: 0, shR: 0 },
    taunt:    { T: -89, H: -84, uaL: 104, faL: 96, uaR: 30, faR: -54, thL: 96, shL: 92, thR: 84, shR: 90 },
    proud:    { T: -94, H: -96, uaL: 118, faL: 60, uaR: 40, faR: 128, thL: 96, shL: 92, thR: 86, shR: 88 },
  });

  const P = SM.Figure.prototype;

  // حلّ الساق: نفس مثلث حلّ الذراع، لكن الرُكبة تُختار أعلى نقطة (رفسة لا خطوة).
  P.solveLeg = function (tx, ty, side, base) {
    base = this._pose(base || "stand");
    const L1 = this.L.th, L2 = this.L.shin;
    const t = this._toLocal(tx, ty);
    const dx = t.x, dy = t.y;
    const dd = clamp(Math.hypot(dx, dy), Math.abs(L1 - L2) + 1, L1 + L2 - 1);
    const b = Math.atan2(dy, dx);
    const a1 = Math.acos(clamp((L1 * L1 + dd * dd - L2 * L2) / (2 * L1 * dd), -1, 1));
    let best = null;
    for (const sgn of [1, -1]) {
      const th = b + sgn * a1, kx = L1 * Math.cos(th), ky = L1 * Math.sin(th);
      const sh = Math.atan2(dd * Math.sin(b) - ky, dd * Math.cos(b) - kx);
      if (!best || ky < best.ky) best = { th, sh, ky };
    }
    const out = Object.assign({}, base);
    out[side === "L" ? "thL" : "thR"] = best.th / R;
    out[side === "L" ? "shL" : "shR"] = best.sh / R;
    return out;
  };

  // ------------------------------------------------------------------ حركات
  P.stance = function (t, d) {
    d = d == null ? 0.3 : d;
    this.pose("guard", t, d, "back.out(1.5)");
    return t + d;
  };

  // لكمة: سحب سريع ← اندفاع ← القبضة على الهدف (حلّ ذراع) ← ثبات ٤٠مللي ← رجوع.
  P.punch = function (tx, ty, t, o) {
    o = o || {};
    const arm = o.arm || "R";
    const wind = o.wind == null ? 0.14 : o.wind;
    const hit = o.hit == null ? 0.075 : o.hit;
    const hold = o.hold == null ? 0.06 : o.hold;
    this.pose("cock", t - wind, wind, "power2.in");
    const solved = this.solveArm(tx, ty, arm, this._pose("lunge"));
    this.pose(solved, t, hit, "power4.out");
    this.emote(o.face || "angry", t);
    if (hold) this.pose(solved, t + hit, 0, "none");
    this.pose("guard", t + hit + hold, 0.2, "sine.out");
    return t + hit;
  };

  // رفسة: ركبة مرفوعة ← فرد الساق حتى الهدف (حلّ ساق) ← ثبات ← رجوع.
  P.kickFoot = function (tx, ty, t, o) {
    o = o || {};
    const side = o.side || "R";
    const wind = o.wind == null ? 0.2 : o.wind;
    const hit = o.hit == null ? 0.085 : o.hit;
    const hold = o.hold == null ? 0.08 : o.hold;
    this.pose("kneeUp", t - wind, wind, "power2.in");
    const solved = this.solveLeg(tx, ty, side, this._pose("kickBase"));
    this.pose(solved, t, hit, "power4.out");
    this.emote(o.face || "angry", t);
    if (hold) this.pose(solved, t + hit, 0, "none");
    this.pose("guard", t + hit + hold, 0.24, "sine.out");
    return t + hit;
  };

  // تلقّي الضربة: الرأس يسبق الجسم للخلف، اليدان تتأخران للأمام، ثم خطوة ترنّح.
  P.hurt = function (t, dir, o) {
    o = o || {};
    dir = dir == null ? -1 : (dir > 0 ? 1 : -1);
    const back = (o.back == null ? 86 : o.back) * this.sc.u;
    this.emote("surprised", t);
    this.pose("recoilHit", t, 0.07, "power4.out");
    this.lookAt(this.x - dir * 400, this.hipY - 120, t + 0.02, 0.08);
    // انزلاق للخلف: الجسم يتحرك والقدمان تثبتان لحظة ثم تلحقان
    this.moveTo(this.x + back * dir, t + 0.03, o.d == null ? 0.34 : o.d, "power2.out");
    this.pose("stumbleF", t + 0.24, 0.26, "power2.out");
    if (o.down) {
      this.pose("stumble", t + 0.5, 0.3, "power2.in");
      this.pose("lie", t + 0.78, 0.42, "power3.in");
      this.emote("sad", t + 0.9);
      return t + 1.3;
    }
    this.pose("guardLow", t + 0.62, 0.4, "sine.out");
    this.emote("worried", t + 0.62);
    return t + 0.9;
  };

  // صدّ: الساعدان أمام الوجه، ثم دفع للخلف خطوة واحدة.
  P.blockHit = function (t, o) {
    o = o || {};
    const dir = o.dir == null ? -1 : o.dir;
    const back = (o.back == null ? 62 : o.back) * this.sc.u;
    this.pose("blockHi", t, 0.08, "power3.out");
    this.emote("worried", t);
    this.moveTo(this.x + back * dir, t + 0.1, 0.3, "power2.out");
    this.pose("guard", t + 0.42, 0.26, "sine.out");
    return t + 0.7;
  };

  // ------------------------------------------------------------------ نقاط دلالية
  // الهدف يُسمّى بالعضو لا بالإحداثيات: f.punchAt(b, hit, { at: "chin" })
  // كل نقطة تُحسب من الوضع الحالي للجسم، فتصيب الشخصية كيفما كانت واقفة.
  P.landmark = function (name, pose) {
    const p = this._pose(pose || this.p);
    const L = this.L, T = p.T * R, headR = L.head;
    const hc = { x: (L.torso + headR) * Math.cos(T), y: (L.torso + headR) * Math.sin(T) };
    const onHead = (deg, k) => ({
      x: hc.x + headR * k * Math.cos(T + deg * R),
      y: hc.y + headR * k * Math.sin(T + deg * R),
    });
    const along = k => ({ x: L.torso * k * Math.cos(T), y: L.torso * k * Math.sin(T) });
    let l;
    switch (name) {
      case "eye":      l = onHead(70, 0.55); break;
      case "mouth":    l = onHead(82, 0.86); break;
      case "chin":     l = onHead(112, 0.92); break;
      case "forehead": l = onHead(4, 0.96); break;
      case "head":     l = hc; break;
      case "neck":     l = along(1); break;
      case "chest":    l = along(0.62); break;
      case "belly":    l = along(0.38); break;
      case "hip":      l = { x: 0, y: 0 }; break;
      case "knee":     l = { x: L.th * Math.cos(p.thR * R), y: L.th * Math.sin(p.thR * R) }; break;
      case "ground":   return { x: this.x + this.legLen * 0.5 * this.facing, y: this.g };
      default: throw new Error("landmark غير معروف: " + name);
    }
    return this._toWorld(l.x, l.y);
  };

  // هدف قد يكون شخصية أو نقطة
  P._target = function (target, at) {
    if (!target) return null;
    if (typeof target.landmark === "function") return target.landmark(at || "chin");
    if (typeof target === "string") return this.landmark(target);
    return target;
  };

  // موضع القدم في العالم من الوضع الحالي (للفحص الآلي: هل القدم تطفو؟)
  P.footPos = function (side, pose) {
    const p = this._pose(pose || this.p);
    const th = (side === "L" ? p.thL : p.thR) * R, sh = (side === "L" ? p.shL : p.shR) * R;
    return this._toWorld(
      this.L.th * Math.cos(th) + this.L.shin * Math.cos(sh),
      this.L.th * Math.sin(th) + this.L.shin * Math.sin(sh),
    );
  };

  // لوحة قياس: كل ما يحتاجه الفحص الآلي، أرقام فقط
  P.probe = function () {
    const out = { x: this.x, hipY: this.hipY, g: this.g, facing: this.facing };
    for (const k of ["head", "chin", "chest", "hip", "neck"]) {
      const q = this.landmark(k);
      out[k] = [q.x, q.y];
    }
    for (const side of ["L", "R"]) {
      const q = this.footPos(side);
      out["foot" + side] = [q.x, q.y];
    }
    return out;
  };

  // سجل الشخصيات، عشان الفحص يقدر يوصل لها
  const _fig = SM.Scene.prototype.figure;
  SM.Scene.prototype.figure = function (o) {
    const f = _fig.call(this, o);
    (SM.cast = SM.cast || []).push(f);
    return f;
  };

  // لكمة على عضو مسمّى
  P.punchAt = function (target, t, o) {
    o = o || {};
    const pt = this._target(target, o.at);
    return this.punch(pt.x, pt.y, t, o);
  };

  // رفسة على عضو مسمّى
  P.kickAt = function (target, t, o) {
    o = o || {};
    const pt = this._target(target, o.at);
    return this.kickFoot(pt.x, pt.y, t, o);
  };

  P.chestPos = function (p) { return this.landmark("chest", p); };

  P.duck = function (t, d) {
    d = d == null ? 0.22 : d;
    this.pose("duck", t, d, "power2.out");
    this.emote("worried", t);
    return t + d;
  };

  // كلام: هزّ رأس خفيف + فم يفتح ويغلق، مع الحفاظ على وضع الجسم (guard مثلًا).
  P.speak = function (t0, t1, base, o) {
    o = o || {};
    const p = this._pose(base || "guard");
    const amp = o.amp == null ? 6 : o.amp;
    const step = o.step == null ? 0.14 : o.step;
    let t = t0, i = 0;
    while (t < t1 - 0.1) {
      this.pose(p, t, step * 0.8, "sine.inOut", { H: p.H + (i % 2 ? amp : -amp * 0.35) });
      t += step; i++;
    }
    this.pose(p, t1, 0.14, "sine.inOut");
    if (this.faceEls) {
      const shapes = o.mouths || ["neutral", "surprised", "angry", "surprised"];
      let m = t0;
      let k = 0;
      while (m < t1 - 0.02) {
        this.sc.tl.set(this.faceEls.m, { attr: { d: this._mouth(shapes[k % shapes.length]) } }, this.sc.T(m));
        m += 0.095; k++;
      }
      this.sc.tl.set(this.faceEls.m, { attr: { d: this._mouth(o.rest || "neutral") } }, this.sc.T(t1));
    }
    return t1;
  };

  // ------------------------------------------------------------------ مؤثرات
  const FX = SM.FX && SM.FX.prototype;
  if (!FX) return;

  FX.hitSpark = function (x, y, t, o) {
    o = o || {};
    const sc = this.sc, u = sc.u, g = SM.el("g", {}, this._layer(o));
    const n = o.n || 9, r0 = (o.r || 26) * u, len = (o.len || 46) * u;
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2 + (o.spin || 0.25);
      const ln = SM.el("line", {
        x1: x + Math.cos(a) * r0, y1: y + Math.sin(a) * r0,
        x2: x + Math.cos(a) * (r0 + len * 0.35), y2: y + Math.sin(a) * (r0 + len * 0.35),
        stroke: sc._col(o.color || "ink"), "stroke-width": (o.w || 7) * u, "stroke-linecap": "round",
      }, g);
      gsap.set(ln, { opacity: 0 });                 // مخفي حتى لحظته
      sc.tl.to(ln, { opacity: 0.95, duration: 0.02 }, this._T(t));
      sc.tl.to(ln, {
        attr: { x2: x + Math.cos(a) * (r0 + len), y2: y + Math.sin(a) * (r0 + len) },
        opacity: 0, duration: 0.17, ease: "power3.out",
      }, this._T(t + 0.02));
    }
    return t + 0.2;
  };

  FX.punchTrail = function (x1, y1, x2, y2, t, o) {
    o = o || {};
    const sc = this.sc, u = sc.u, n = o.n || 3;
    for (let i = 0; i < n; i++) {
      const k = i * 0.22;
      const p = SM.el("path", {
        d: `M${SM.lerp(x1, x2, k)},${SM.lerp(y1, y2, k)} L${x2},${y2}`,
        fill: "none", stroke: sc._col(o.color || "ink"),
        "stroke-width": (8 - i * 2.2) * u, "stroke-linecap": "round",
      }, this._layer(o));
      gsap.set(p, { opacity: 0 });
      sc.tl.to(p, { opacity: 0.7 - i * 0.16, duration: 0.04 }, this._T(t));
      sc.tl.to(p, { opacity: 0, duration: 0.13 }, this._T(t + 0.05));
    }
    return t + 0.22;
  };

  FX.speedLines = function (t, d, o) {
    o = o || {};
    const sc = this.sc, u = sc.u, g = SM.el("g", {}, this._layer(o));
    const n = o.n || 14;
    for (let i = 0; i < n; i++) {
      const y = (0.16 + this.rnd() * 0.62) * sc.H;
      const len = (140 + this.rnd() * 260) * u;
      const x0 = this.rnd() * sc.W;
      const ln = SM.el("line", {
        x1: x0, y1: y, x2: x0 + len, y2: y,
        stroke: sc._col(o.color || "muted"), "stroke-width": (2 + this.rnd() * 2) * u,
        "stroke-linecap": "round", opacity: 0,
      }, g);
      sc.tl.to(ln, { opacity: 0.45 + this.rnd() * 0.35, duration: 0.08, ease: "none" }, this._T(t + this.rnd() * d * 0.6));
      sc.tl.to(ln, { opacity: 0, x: -120 * u, duration: 0.18, ease: "none" }, this._T(t + d * 0.7));
    }
    return t + d;
  };

  // شخصيات هذا العمل: خط حبر واحد + لون واحد، بلا كتل مصمتة.
  Object.assign(SM.characters, {
    hamed:  { face: "dots", wrist: "#B3272D" },
    noura:  { hat: "cap", hatColor: "#B3272D", shirt: "#E8B21C", shirtW: 2.9, armW: 1.8,
              shorts: "ink", shortW: 2.0, clothOutline: true, hair: "ponytail", face: "dots" },
    shaker: { glasses: true, shirt: "#3E7C74", shirtW: 2.8, armW: 1.7, clothOutline: true, hair: "flat", face: "dots" },
  });

  SM.fight = true;
})(typeof window !== "undefined" ? window : globalThis);
