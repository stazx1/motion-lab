// MALFUFA · مشهد قتال شخصيات العصا — سكربت المشهد.
// التوقيت يأتي من audio/dlg_*/timing.json ويُحقن في الصفحة كـ window.SM_TIMING.
// كل حركة مربوطة بزمن السطر الصوتي بالضبط: T[i].start + T[i].dur.
const film = SM.film();

const CAST = {
  A: { x: 620, character: "classic", color: "#1B1B1B" },
  B: { x: 1300, character: "zeke" },
  C: { x: 1740, character: "grad" },
};

film.scene("fight", sc => {
  const T = window.SM_TIMING || [];
  const L = i => (T[i] ? T[i] : { start: 0, dur: 1 });
  const END = Number(sc.section.getAttribute("data-duration")) || 10;

  // ---------------------------------------------------------------- المشهد
  sc.ground({ y: Math.round(sc.H * 0.82) });
  const G = sc.groundY;

  // جدار خلفي + بقعة ضوء دافئة
  sc.rect(sc.cx, G - 470, sc.W * 1.5, 940, { r: 0, fill: "soft", stroke: false, layer: "world" });
  sc.rect(sc.cx, G - 6, sc.W * 1.5, 12, { r: 0, fill: "ink", stroke: false, layer: "world", width: 0 });

  // المنصة + الكأس (موضوع الخلاف)
  const PED = { x: sc.cx, y: G - 60 };
  sc.rect(PED.x, G - 34, 150, 68, { r: 8, fill: "paper", width: 5 });
  const cup = sc.prop("trophy", { x: PED.x, y: G - 108, size: 96, accent: "a3" });
  cup.bob(0, END, 6, 1.6);

  // ---------------------------------------------------------------- الشخصيات
  const a = sc.figure(Object.assign({ facing: 1, pose: "handsHips" }, CAST.A));
  const b = sc.figure(Object.assign({ facing: -1, pose: "armsCross" }, CAST.B));
  const c = sc.figure(Object.assign({ facing: -1, pose: "handsHips", hidden: true }, CAST.C));

  [a, b].forEach(f => f.blinks(0, END));
  c.blinks(0, END);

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

  // ---------------------------------------------------------------- العنوان
  ar("اختبار المحرك · حوار وقتال", { top: "74px", fontSize: "34px", color: "#7A7266", letterSpacing: "1px" }, 0.1);

  // ---------------------------------------------------------------- الترجمة
  const NAME = { A: "حامد", B: "نورة", C: "شاكر" };
  const B = window.SM_BEATS || {};
  const WAVE = { anger: "يغضب", mock: "يستهزئ", surprise: "يتعجّب", sad: "يحزن", determined: "يصمّم" };
  const META = window.SM_META || {};

  const cap = (i, t0, t1) => {
    const ln = L(i), m = META[i] || {};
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
    sc.tl.set(box, { opacity: 1 }, sc.T(ln.start - 0.06));
    sc.tl.set(box, { opacity: 0 }, sc.T(ln.start + ln.dur + 0.24));
    return box;
  };

  const spoken = i => { const ln = L(i); return [ln.start, ln.start + ln.dur]; };

  // ---------------------------------------------------------------- ١ · التهديد
  {
    const [t0, t1] = spoken(0);
    a.pose("point", t0 - 0.35, 0.3);
    a.emote("angry", t0 - 0.1);
    a.point(b.headPos().x, b.headPos().y, t0 - 0.2, 0.3);
    a.talk(t0, t1);
    cap(0, t0, t1);
  }

  // ---------------------------------------------------------------- ٢ · الاستهزاء
  {
    const [t0, t1] = spoken(1);
    b.pose("shrug", t0 - 0.25, 0.28);
    b.emote("smug", t0 - 0.1);
    b.talk(t0, t1);
    cap(1, t0, t1);
    b.walkTo(1120, t0 + 0.35, { d: 0.55 });
  }

  // ---------------------------------------------------------------- ٣ · الاشتباك
  {
    const [t0, t1] = spoken(2);
    a.emote("angry", t0 - 0.05);
    a.pose("windup", t0 - 0.2, 0.22);
    a.runTo(840, t0 + 0.05, { d: 0.5 });
    a.talk(t0, t1);
    cap(2, t0, t1);

    // اللكمة
    const hit = B.punch1 != null ? B.punch1 : t0 + 0.78;
    a.pose("release", hit - 0.16, 0.14, "power3.out");
    a.emote("angry", hit);
    sc.camera.shake(hit, 0.34, 16);
    const hp = b.headPos();
    sc.fx.impact(hp.x - 60, hp.y + 40, hit, { r: 74 });
    sc.fx.burst(hp.x - 60, hp.y + 40, hit + 0.04, { n: 9, r: 70, len: 46 });
    // نورة تتفادى وترجع
    b.pose("scared", hit - 0.02, 0.12);
    b.jumpTo(1290, G, hit + 0.02, { d: 0.44, h: 90 });
    b.emote("surprised", hit + 0.1);
  }

  // ---------------------------------------------------------------- ٤ · الوسيط
  {
    const [t0, t1] = spoken(3);
    c.pop(B.enterC != null ? B.enterC : t0 - 0.3);
    c.emote("surprised", t0 - 0.2);
    c.runTo(1500, t0 - 0.15, { d: 0.55 });
    c.pose("surprise", t0 + 0.1, 0.2);
    sc.fx.emphasis(c.headPos().x, c.headPos().y - 20, t0 + 0.15, { color: "a1" });
    c.talk(t0 + 0.15, t1);
    cap(3, t0, t1);
  }

  // ---------------------------------------------------------------- ٥ · الرد
  {
    // لكمة معاكسة من نورة قبل سطرها
    const hit2 = B.punch2 != null ? B.punch2 : L(4).start - 0.95;
    b.pose("windup", hit2 - 0.28, 0.2);
    b.runTo(1050, hit2 - 0.22, { d: 0.4 });
    b.pose("release", hit2 - 0.1, 0.13, "power3.out");
    sc.camera.shake(hit2, 0.3, 13);
    const ha = a.headPos();
    sc.fx.impact(ha.x + 60, ha.y + 40, hit2, { r: 66 });
    a.pose("stumble", hit2, 0.24);
    a.emote("surprised", hit2 + 0.05);
    a.moveTo(720, hit2 + 0.05, 0.4, "power2.out");

    const [t0, t1] = spoken(4);
    b.pose("handsHips", t1 - 0.2, 0.3);
    b.emote("smug", t0);
    b.talk(t0, t1);
    cap(4, t0, t1);
  }

  // ---------------------------------------------------------------- ٦ · الاستسلام
  {
    const [t0, t1] = spoken(5);
    a.pose("sad", t0 - 0.15, 0.5);
    a.emote("sad", t0);
    a.talk(t0, t1);
    cap(5, t0, t1);
    b.emote("worried", t1 - 0.35);
    b.pose("sad", t1 - 0.2, 0.45);
    c.pose("shrug", t1 - 0.1, 0.35);
    c.emote("confused", t1 - 0.1);
  }

  // ---------------------------------------------------------------- ٧ · الخاتمة
  {
    const t = Math.max(L(5).start + L(5).dur, END - 1.5);
    sc.camera.reset(t, 1.1);
    // الكأس يبقى في مكانه: لا أحد لمسه
    ar("ما أحد لمسها.", { top: "176px", fontSize: "46px", color: "#7A7266" }, t + 0.15, END - 0.05);
  }

  sc.camera.focus(sc.cx, G - 250, 1.12, 0.1, 1.2, "sine.inOut");
});
