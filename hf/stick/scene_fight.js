// MALFUFA · مشهد قتال شخصيات العصا — سكربت المشهد.
// التوقيت من audio/dlg_*/timing.json (window.SM_TIMING)، والأحداث القوية من
// window.SM_BEATS — كلها مشتقة من الصوت، فلا رقم مكرّر في ملفين.
const film = SM.film();

const CAST = {
  A: { x: 660, character: "classic", color: "#1B1B1B" },
  B: { x: 1240, character: "zeke" },
  C: { x: 1700, character: "grad" },
};

film.scene("fight", sc => {
  const T = window.SM_TIMING || [];
  const Bt = window.SM_BEATS || {};
  const L = i => (T[i] ? T[i] : { start: 0, dur: 1 });
  const END = Number(sc.section.getAttribute("data-duration")) || 10;
  const u = sc.u;
  const SIZE = 420;

  // ---------------------------------------------------------------- المسرح
  sc.ground({ y: Math.round(sc.H * 0.74) });
  const G = sc.groundY;

  sc.rect(sc.cx, G - 620, sc.W * 1.7, 1240, { r: 0, fill: "soft", stroke: false, layer: "world" });
  sc.rect(sc.cx, G + 22, sc.W * 1.7, 44, { r: 0, fill: "paper", stroke: false, layer: "world" });
  sc.rect(sc.cx, G + 2, sc.W * 1.7, 9, { r: 0, fill: "ink", stroke: false, layer: "world", width: 0 });

  // ظل أرضي: يُحرَّك مع نفس انتقالات الشخصيات
  const shadow = (x, rx) => {
    const s = sc.path(`M${-rx},0 a${rx},15 0 1,0 ${rx * 2},0 a${rx},15 0 1,0 ${-rx * 2},0`,
      { fill: "soft", color: "soft", width: 0, draw: false, layer: "world" });
    s.moveTo(x, G + 6, 0);
    return s;
  };
  const shA = shadow(CAST.A.x, 74), shB = shadow(CAST.B.x, 74), shC = shadow(CAST.C.x, 74);

  // المنصة + الكأس (موضوع الخلاف)
  sc.rect(sc.cx + 20, G - 36, 168, 72, { r: 8, fill: "paper", width: 5 });
  const cup = sc.prop("trophy", { x: sc.cx + 20, y: G - 116, size: 104, accent: "a3" });
  cup.bob(0, END, 7, 1.6);

  // ---------------------------------------------------------------- الشخصيات
  const mk = (o) => sc.figure(Object.assign({ size: SIZE }, o));
  const a = mk(Object.assign({ facing: 1, pose: "guard" }, CAST.A));
  const b = mk(Object.assign({ facing: -1, pose: "armsCross" }, CAST.B));
  const c = mk(Object.assign({ facing: -1, pose: "handsHips", hidden: true }, CAST.C));
  [a, b, c].forEach(f => f.blinks(0, END));

  // ---------------------------------------------------------------- نص عربي (DOM لا SVG)
  const ar = (str, css, t0, t1) => {
    const d = SM.div("", sc.ui, Object.assign({
      position: "absolute", left: "50%", transform: "translateX(-50%)",
      direction: "rtl", textAlign: "center", opacity: "0", pointerEvents: "none",
      fontFamily: "TajawalB, sans-serif",
    }, css));
    d.textContent = str;
    if (t0 != null) sc.tl.set(d, { opacity: 1 }, sc.T(t0));
    if (t1 != null) sc.tl.set(d, { opacity: 0 }, sc.T(t1));
    return d;
  };

  ar("اختبار المحرك · حوار وقتال", { top: "64px", fontSize: "32px", color: "#8A8171", letterSpacing: "1.5px" }, 0.1);

  // ---------------------------------------------------------------- الترجمة
  const NAME = { A: "حامد", B: "نورة", C: "شاكر" };
  const WAVE = { anger: "يغضب", mock: "يستهزئ", surprise: "يتعجّب", sad: "يحزن", determined: "يصمّم" };
  const META = window.SM_META || {};

  const cap = (i, t0, t1) => {
    const m = META[i] || {};
    const box = SM.div("", sc.ui, {
      position: "absolute", left: "50%", bottom: "56px", transform: "translateX(-50%)",
      padding: "16px 38px", borderRadius: "16px",
      background: "rgba(24,22,19,0.88)", border: "2px solid rgba(233,216,166,0.5)",
      display: "flex", alignItems: "baseline", gap: "20px", direction: "rtl",
      opacity: "0", pointerEvents: "none", whiteSpace: "nowrap",
    });
    const who = SM.div("", box, { fontFamily: "TajawalXB, sans-serif", fontSize: "32px", color: "#E9D8A6" });
    who.textContent = (NAME[m.who] || "") + " ·" + (WAVE[m.emo] || "");
    const line = SM.div("", box, { fontFamily: "TajawalB, sans-serif", fontSize: "56px", color: "#FBF6EA", lineHeight: "1.2" });
    line.textContent = m.text || "";
    sc.tl.set(box, { opacity: 1 }, sc.T(t0 - 0.06));
    sc.tl.set(box, { opacity: 0 }, sc.T(t1 + 0.24));
    return box;
  };

  const spoken = i => { const ln = L(i); return [ln.start, ln.start + ln.dur]; };

  // ---------------------------------------------------------------- الكاميرا
  sc.camera.focus(960, G - 300, 1.16, 0.1, 1.4, "sine.inOut");

  // ---------------------------------------------------------------- ١ · التهديد
  {
    const [t0, t1] = spoken(0);
    a.guard(0);
    a.point(b.headPos().x, b.headPos().y - 20, t0 - 0.3, 0.3);
    a.talk(t0, t1);
    a.emote("angry", t0);
    cap(0, t0, t1);
    b.pose("armsCross", t0 - 0.2, 0.4);
    b.emote("smug", t0);
  }

  // ---------------------------------------------------------------- ٢ · الاستهزاء
  {
    const [t0, t1] = spoken(1);
    b.pose("taunt", t0 - 0.22, 0.24);
    b.emote("mock", t0);
    b.talk(t0, t1);
    cap(1, t0, t1);
    b.walkTo(1100, t0 + 0.4, { d: 0.5 });
    shB.moveTo(1100, G + 6, t0 + 0.4, 0.5);
  }

  // ---------------------------------------------------------------- ٣ · الاشتباك
  {
    const [t0, t1] = spoken(2);
    a.emote("angry", t0 - 0.05);
    a.pose("windup", t0 - 0.18, 0.2);
    a.runTo(880, t0 + 0.08, { d: 0.46 });
    shA.moveTo(880, G + 6, t0 + 0.08, 0.46);
    a.talk(t0, t1);
    cap(2, t0, t1);
    sc.fx.speedLines(t0 + 0.12, 0.4, { color: "muted", n: 10 });

    // —— اللكمة الأولى: نورة تصدّها
    const hit = Bt.punch1 != null ? Bt.punch1 : t0 + 0.78;
    a.pose("release", hit - 0.15, 0.13, "power3.out");
    a.emote("angry", hit);
    const ha = a.handPos();
    const hb = b.headPos();
    sc.fx.punchTrail(ha.x, ha.y, hb.x - 80, hb.y + 40, hit - 0.07, { color: "ink" });
    b.block(hit - 0.02);
    sc.camera.shake(hit, 0.30, 15);
    sc.fx.impact(hb.x - 74, hb.y + 34, hit, { r: 76 });
    sc.fx.burst(hb.x - 74, hb.y + 34, hit + 0.04, { n: 9, r: 70, len: 48 });
    b.moveTo(1230, hit + 0.05, 0.34, "power2.out");
    shB.moveTo(1230, G + 6, hit + 0.05, 0.34);
    a.pose("guard", hit + 0.24, 0.28);
  }

  // ---------------------------------------------------------------- ٤ · الوسيط
  {
    const [t0, t1] = spoken(3);
    c.pop(Bt.enterC != null ? Bt.enterC : t0 - 0.3);
    c.emote("surprised", t0 - 0.2);
    c.runTo(1500, t0 - 0.1, { d: 0.5 });
    shC.moveTo(1500, G + 6, t0 - 0.1, 0.5);
    c.pose("shrug", t0 + 0.14, 0.2);
    sc.fx.emphasis(c.headPos().x, c.headPos().y - 30, t0 + 0.2, { color: "a1" });
    c.talk(t0 + 0.2, t1);
    cap(3, t0, t1);
  }

  // ---------------------------------------------------------------- ٥ · الرفسة المعاكسة
  {
    const hit2 = Bt.punch2 != null ? Bt.punch2 : L(4).start - 0.95;
    b.pose("guard", hit2 - 0.6, 0.2);
    b.runTo(1060, hit2 - 0.44, { d: 0.34 });
    shB.moveTo(1060, G + 6, hit2 - 0.44, 0.34);
    b.kick(a.x, null, hit2, { wind: 0.22, out: 0.14, hold: 0.16 });
    sc.camera.shake(hit2, 0.34, 18);
    const ha = a.headPos();
    sc.fx.impact(ha.x + 30, ha.y + 130, hit2 + 0.06, { r: 84, color: "a1" });
    sc.fx.burst(a.x + 10, G - 160, hit2 + 0.07, { n: 10, r: 84, len: 58, color: "a1" });
    a.hitReact(hit2 + 0.06, -1);
    a.moveTo(700, hit2 + 0.12, 0.42, "power2.out");
    shA.moveTo(700, G + 6, hit2 + 0.12, 0.42);

    const [t0, t1] = spoken(4);
    b.pose("taunt", t0 - 0.25, 0.3);
    b.emote("smug", t0);
    b.talk(t0, t1);
    cap(4, t0, t1);
  }

  // ---------------------------------------------------------------- ٦ · الاستسلام
  {
    const [t0, t1] = spoken(5);
    a.pose("sad", t0 - 0.1, 0.5);
    a.emote("sad", t0);
    a.talk(t0, t1);
    cap(5, t0, t1);
    b.emote("worried", t1 - 0.4);
    b.pose("guardLow", t1 - 0.25, 0.45);
    c.pose("shrug", t1 - 0.15, 0.35);
    c.emote("confused", t1 - 0.15);
  }

  // ---------------------------------------------------------------- ٧ · الخاتمة
  {
    const t = Math.max(L(5).start + L(5).dur, END - 1.4);
    sc.camera.reset(t, 1.2);
    ar("ما أحد لمسها.", { top: "150px", fontSize: "44px", color: "#8A8171" }, t + 0.2, END - 0.05);
  }
});
