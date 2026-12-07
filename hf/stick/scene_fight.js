// MALFUFA · مشهد قتال شخصيات العصا — سكربت المشهد.
// التوقيت يأتي من audio/dlg_*/timing.json ويُحقن في الصفحة كـ window.SM_TIMING.
// كل حركة مربوطة بزمن السطر الصوتي بالضبط، والأحداث القوية من window.SM_BEATS.
const film = SM.film();

const CAST = {
  A: { x: 620, character: "classic", color: "#1B1B1B" },
  B: { x: 1300, character: "zeke" },
  C: { x: 1760, character: "grad" },
};

film.scene("fight", sc => {
  const T = window.SM_TIMING || [];
  const B = window.SM_BEATS || {};
  const L = i => (T[i] ? T[i] : { start: 0, dur: 1 });
  const END = Number(sc.section.getAttribute("data-duration")) || 10;
  const u = sc.u;

  // ---------------------------------------------------------------- المسرح
  sc.ground({ y: Math.round(sc.H * 0.82) });
  const G = sc.groundY;

  sc.rect(sc.cx, G - 470, sc.W * 1.6, 940, { r: 0, fill: "soft", stroke: false, layer: "world" });
  sc.rect(sc.cx, G - 4, sc.W * 1.6, 9, { r: 0, fill: "ink", stroke: false, layer: "world", width: 0 });

  // المنصة + الكأس (موضوع الخلاف)
  sc.rect(sc.cx, G - 34, 150, 68, { r: 8, fill: "paper", width: 5 });
  const cup = sc.prop("trophy", { x: sc.cx, y: G - 108, size: 96, accent: "a3" });
  cup.bob(0, END, 6, 1.6);

  // ---------------------------------------------------------------- الشخصيات
  const a = sc.figure(Object.assign({ facing: 1, pose: "guard" }, CAST.A));
  const b = sc.figure(Object.assign({ facing: -1, pose: "armsCross" }, CAST.B));
  const c = sc.figure(Object.assign({ facing: -1, pose: "handsHips", hidden: true }, CAST.C));
  [a, b, c].forEach(f => f.blinks(0, END));

  // ---------------------------------------------------------------- نص عربي (DOM لا SVG)
  // SVG text لا يضمن تشكيل العربية في كروم بلا خط عربي: كل نص عربي هنا DOM.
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

  ar("اختبار المحرك · حوار وقتال", { top: "74px", fontSize: "34px", color: "#7A7266", letterSpacing: "1px" }, 0.1);

  // ---------------------------------------------------------------- الترجمة
  const NAME = { A: "حامد", B: "نورة", C: "شاكر" };
  const WAVE = { anger: "يغضب", mock: "يستهزئ", surprise: "يتعجّب", sad: "يحزن", determined: "يصمّم" };
  const META = window.SM_META || {};

  const cap = (i, t0, t1) => {
    const m = META[i] || {};
    const box = SM.div("", sc.ui, {
      position: "absolute", left: "50%", bottom: "78px", transform: "translateX(-50%)",
      maxWidth: "1500px", padding: "18px 40px", borderRadius: "18px",
      background: "rgba(22,22,22,0.86)", border: "2px solid rgba(233,216,166,0.55)",
      display: "flex", alignItems: "baseline", gap: "22px", direction: "rtl",
      opacity: "0", pointerEvents: "none",
    });
    const who = SM.div("", box, { fontFamily: "TajawalXB, sans-serif", fontSize: "34px", color: "#E9D8A6", whiteSpace: "nowrap" });
    who.textContent = (NAME[m.who] || "") + " · " + (WAVE[m.emo] || "");
    const line = SM.div("", box, { fontFamily: "TajawalB, sans-serif", fontSize: "58px", color: "#FBF6EA", lineHeight: "1.25" });
    line.textContent = m.text || "";
    sc.tl.set(box, { opacity: 1 }, sc.T(t0 - 0.06));
    sc.tl.set(box, { opacity: 0 }, sc.T(t1 + 0.24));
    return box;
  };

  const spoken = i => { const ln = L(i); return [ln.start, ln.start + ln.dur]; };

  // ---------------------------------------------------------------- الكاميرا
  sc.camera.focus(960, G - 300, 1.06, 0.1, 1.3, "sine.inOut");

  // ---------------------------------------------------------------- ١ · التهديد
  {
    const [t0, t1] = spoken(0);
    a.guard(0);
    a.point(b.headPos().x, b.headPos().y, t0 - 0.25, 0.3);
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
    b.walkTo(1120, t0 + 0.4, { d: 0.5 });
  }

  // ---------------------------------------------------------------- ٣ · الاشتباك
  {
    const [t0, t1] = spoken(2);
    a.emote("angry", t0 - 0.05);
    a.pose("windup", t0 - 0.18, 0.2);
    a.runTo(846, t0 + 0.08, { d: 0.48 });
    a.talk(t0, t1);
    cap(2, t0, t1);
    sc.fx.speedLines(t0 + 0.1, 0.45, { color: "muted", n: 10 });

    // —— اللكمة الأولى: نورة تصدّها
    const hit = B.punch1 != null ? B.punch1 : t0 + 0.78;
    a.pose("release", hit - 0.15, 0.13, "power3.out");
    a.emote("angry", hit);
    const ha = a.handPos ? a.handPos() : { x: a.x + 90, y: G - 330 };
    const hb = b.headPos();
    sc.fx.punchTrail(ha.x, ha.y, hb.x - 70, hb.y + 30, hit - 0.06, { color: "ink" });
    b.block(hit - 0.02);
    sc.camera.shake(hit, 0.30, 14);
    sc.fx.impact(hb.x - 66, hb.y + 26, hit, { r: 68 });
    sc.fx.burst(hb.x - 66, hb.y + 26, hit + 0.04, { n: 8, r: 64, len: 44 });
    b.moveTo(1250, hit + 0.05, 0.34, "power2.out");
    a.pose("guard", hit + 0.24, 0.28);
  }

  // ---------------------------------------------------------------- ٤ · الوسيط
  {
    const [t0, t1] = spoken(3);
    c.pop(B.enterC != null ? B.enterC : t0 - 0.3);
    c.emote("surprised", t0 - 0.2);
    c.runTo(1520, t0 - 0.1, { d: 0.52 });
    c.pose("surprise", t0 + 0.12, 0.18);
    sc.fx.emphasis(c.headPos().x, c.headPos().y - 20, t0 + 0.18, { color: "a1" });
    c.talk(t0 + 0.18, t1);
    cap(3, t0, t1);
  }

  // ---------------------------------------------------------------- ٥ · الرفسة المعاكسة
  {
    const hit2 = B.punch2 != null ? B.punch2 : L(4).start - 0.95;
    b.pose("guard", hit2 - 0.55, 0.2);
    b.runTo(1046, hit2 - 0.42, { d: 0.32 });
    b.kick(a.x, null, hit2, { wind: 0.22, out: 0.14, hold: 0.14 });
    sc.camera.shake(hit2, 0.34, 18);
    const ha = a.headPos();
    sc.fx.impact(ha.x + 40, ha.y + 150, hit2 + 0.05, { r: 78, color: "a1" });
    sc.fx.burst(a.x + 20, G - 150, hit2 + 0.06, { n: 10, r: 80, len: 54, color: "a1" });
    a.hitReact(hit2 + 0.05, -1);
    a.moveTo(690, hit2 + 0.1, 0.42, "power2.out");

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
    ar("ما أحد لمسها.", { top: "176px", fontSize: "46px", color: "#7A7266" }, t + 0.2, END - 0.05);
  }
});
