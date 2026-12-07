// MALFUFA · مشهد قتال شخصيات العصا — سكربت المشهد.
//
// التوقيت من audio/dlg_*/timing.json (window.SM_TIMING)، والأحداث القوية من
// window.SM_BEATS، فما في رقم مكرّر بين الصوت والحركة.
//
// قاعدة الحركة هنا: كل لكمة ورفسة تنتهي على الهدف بالحلّ العكسي (ذراع/ساق)،
// لا زوايا محفوظة — فالضربة تلمس الوجه أو الصدر فعلًا على أي مسافة.
const film = SM.film();

const CAST = {
  A: { x: 780, character: "classic", face: "dots", color: "#1F1B16" },
  B: { x: 1260, character: "zeke" },
  C: { x: 2060, character: "grad" },
};

const SIZE = 470;
const TROPHY_X = 470;

film.scene("fight", sc => {
  const T = window.SM_TIMING || [];
  const Bt = window.SM_BEATS || {};
  const L = i => (T[i] ? T[i] : { start: 0, dur: 1 });
  const END = Number(sc.section.getAttribute("data-duration")) || 10;
  const u = sc.u;
  const G = Math.round(sc.H * 0.76);

  // ---------------------------------------------------------------- المسرح
  sc.ground({ y: G });
  sc.rect(sc.cx, G - 700, sc.W * 1.8, 1400, { r: 0, fill: "soft", stroke: false, layer: "world" });
  sc.rect(sc.cx, G + 30, sc.W * 1.8, 60, { r: 0, fill: "paper", stroke: false, layer: "world" });
  sc.rect(sc.cx, G + 4, sc.W * 1.8, 8, { r: 0, fill: "ink", stroke: false, layer: "world", width: 0 });

  // ظلال أرضية تتحرك مع أصحابها
  const shadow = (x, rx) => {
    const s = sc.path(`M${-rx},0 a${rx},14 0 1,0 ${rx * 2},0 a${rx},14 0 1,0 ${-rx * 2},0`,
      { fill: "soft", color: "soft", width: 0, draw: false, layer: "world" });
    s.moveTo(x, G + 10, 0);
    return s;
  };
  const shA = shadow(CAST.A.x, 62), shB = shadow(CAST.B.x, 62), shC = shadow(CAST.C.x, 62);
  shC.hide();

  // المنصة + الكأس (موضوع الخلاف) — على يسار المشهد، بعيدًا عن خط اللكمات
  const pedW = 132, pedH = 62;
  sc.rect(TROPHY_X, G - pedH / 2, pedW, pedH, { r: 6, fill: "paper", width: 5 });
  const cup = sc.prop("trophy", { x: TROPHY_X, y: G - pedH - 46, size: 92, accent: "a3" });
  cup.bob(0, END, 7, 1.6);

  // ---------------------------------------------------------------- الشخصيات
  const mk = o => sc.figure(Object.assign({ size: SIZE }, o));
  const a = mk(Object.assign({ facing: 1, pose: "guard" }, CAST.A));
  const b = mk(Object.assign({ facing: -1, pose: "armsCross" }, CAST.B));
  const c = mk(Object.assign({ facing: -1, pose: "handsHips", hidden: true }, CAST.C));
  [a, b].forEach(f => f.blinks(0, END));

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

  ar("اختبار المحرك · حوار وقتال", { top: "58px", fontSize: "30px", color: "#8A8171", letterSpacing: "1.5px" }, 0.1);

  // ---------------------------------------------------------------- الترجمة
  const NAME = { A: "حامد", B: "نورة", C: "شاكر" };
  const WAVE = { anger: "يغضب", mock: "يستهزئ", surprise: "يتعجّب", sad: "يحزن", determined: "يصمّم" };
  const META = window.SM_META || {};

  const cap = (i, t0, t1) => {
    const m = META[i] || {};
    const box = SM.div("", sc.ui, {
      position: "absolute", left: "50%", bottom: "52px", transform: "translateX(-50%)",
      padding: "15px 36px", borderRadius: "16px",
      background: "rgba(24,22,19,0.88)", border: "2px solid rgba(233,216,166,0.5)",
      display: "flex", alignItems: "baseline", gap: "20px", direction: "rtl",
      opacity: "0", pointerEvents: "none", whiteSpace: "nowrap",
    });
    const who = SM.div("", box, { fontFamily: "TajawalXB, sans-serif", fontSize: "30px", color: "#E9D8A6" });
    who.textContent = (NAME[m.who] || "") + " ·" + (WAVE[m.emo] || "");
    const line = SM.div("", box, { fontFamily: "TajawalB, sans-serif", fontSize: "54px", color: "#FBF6EA", lineHeight: "1.2" });
    line.textContent = m.text || "";
    sc.tl.set(box, { opacity: 1 }, sc.T(t0 - 0.06));
    sc.tl.set(box, { opacity: 0 }, sc.T(t1 + 0.22));
    return box;
  };

  const spoken = i => { const ln = L(i); return [ln.start, ln.start + ln.dur]; };

  // ---------------------------------------------------------------- الكاميرا
  sc.camera.focus(980, G - 330, 1.05, 0.1, 1.6, "sine.inOut");

  // ================================================================ ١ · التحذير
  {
    const [t0, t1] = spoken(0);
    a.stance(0, 0.4);
    // يشير للكأس خلفه بيده البعيدة، ثم يرجع للحراسة
    a.point(TROPHY_X, G - 250, t0 + 0.06, 0.34, "L");
    a.speak(t0 + 0.02, t1, "guard", { amp: 7 });
    a.lookAt(b.headPos().x, b.headPos().y, t0 + 0.3, 0.3);
    cap(0, t0, t1);

    b.pose("armsCross", 0, 0.3);
    b.emote("smug", t0 + 0.1);
    b.blinks(0, END);
    b.speak(t0 + 0.5, t1 + 0.15, "armsCross", { amp: 3, mouths: ["smug"] });
  }

  // ================================================================ ٢ · الاستهزاء
  {
    const [t0, t1] = spoken(1);
    b.pose("taunt", t0 - 0.06, 0.22, "back.out(2)");
    b.emote("mock", t0);
    b.walkTo(1180, t0 - 0.12, { d: 0.44 });
    shB.moveTo(1180, G + 10, t0 - 0.12, 0.44);
    b.speak(t0, t1, "taunt", { amp: 8 });
    cap(1, t0, t1);

    // حامد يشدّ حراسته ويتقدم خطوة
    a.emote("angry", t0 + 0.2);
    a.pose("guard", t1 - 0.2, 0.24);
    a.pose("crouch", t1 + 0.08, 0.16, "power2.out");
    a.moveTo(920, t1 + 0.1, 0.26, "power2.inOut");
    shA.moveTo(920, G + 10, t1 + 0.1, 0.26);
  }

  // ================================================================ ٣ · الاشتباك
  {
    const [t0, t1] = spoken(2);
    const hit = Bt.punch1 != null ? Bt.punch1 : t0 + 0.78;
    // يجري داخلًا وهو يهدّد
    a.pose("runA", t0 - 0.02, 0.14);
    a.runTo(1075, t0 + 0.02, { d: 0.42 });
    shA.moveTo(1075, G + 10, t0 + 0.02, 0.42);
    // الكلام يتوقف قبل الضربة بشقّ ثانية حتى تُقرأ الحركة
    a.speak(t0, Math.min(t1, hit - 0.3), "guard", { amp: 9, mouths: ["angry", "worried", "angry"] });
    cap(2, t0, t1);
    sc.fx.speedLines(t0 + 0.05, 0.34, { color: "muted", n: 9 });
    b.pose("guard", hit - 0.16, 0.18, "power2.out");
    b.emote("worried", hit - 0.14);

    const hb = b.headPos();
    const contact = { x: hb.x + 30 * b.facing, y: hb.y + 16 };
    a.punch(contact.x, contact.y, hit, { wind: 0.13 });
    const ha = a.handPos();
    sc.fx.punchTrail(ha.x - 40, ha.y + 26, contact.x, contact.y, hit - 0.05, { color: "ink" });
    sc.fx.hitSpark(contact.x, contact.y, hit, { n: 10, r: 20, len: 52 });
    sc.fx.impact(contact.x, contact.y, hit, { r: 44, color: "a3" });
    sc.fx.flash(hit, { opacity: 0.5, d: 0.16 });
    sc.camera.shake(hit, 0.26, 13);
    b.blockHit(hit - 0.005, { dir: 1, back: 74 });
    shB.moveTo(b.x, G + 10, hit + 0.1, 0.3);
  }

  // ================================================================ ٤ · الوسيط
  {
    const [t0, t1] = spoken(3);
    const inT = Bt.enterC != null ? Bt.enterC : t0 - 0.3;
    c.pop(inT);
    shC.fadeIn(inT, 0.3);
    shC.moveTo(2060, G + 10, 0);
    c.runTo(1660, inT + 0.04, { d: 0.5 });
    shC.moveTo(1660, G + 10, inT + 0.04, 0.5);
    c.emote("surprised", inT + 0.1);
    c.pose("surprise", t0 + 0.1, 0.16, "back.out(2)");
    sc.fx.emphasis(c.headPos().x, c.headPos().y - 24, t0 + 0.16, { color: "a1" });
    const cut = Math.min(t1, (Bt.punch2 != null ? Bt.punch2 : t1) - 0.08);
    c.speak(t0 + 0.14, cut, "guard", { amp: 9, mouths: ["worried", "surprised"] });
    cap(3, t0, t1);
    // يخفض يديه بينهم
    c.pose("shrug", t0 + 0.85, 0.3, "back.out(1.6)");
  }

  // ================================================================ ٥ · الرفسة
  {
    const hit2 = Bt.punch2 != null ? Bt.punch2 : L(4).start - 0.95;
    // نورة تدخل ثم ترفس صدره
    b.pose("runA", hit2 - 0.62, 0.12);
    b.runTo(1245, hit2 - 0.6, { d: 0.4 });
    shB.moveTo(1245, G + 10, hit2 - 0.6, 0.4);

    const chest = a.chestPos ? a.chestPos() : { x: a.x + 10, y: a.hipY - 130 };
    b.kickFoot(chest.x + 26 * a.facing, chest.y + 6, hit2, { wind: 0.2 });
    sc.fx.hitSpark(chest.x + 10, chest.y, hit2, { n: 11, r: 22, len: 62, color: "a1" });
    sc.fx.impact(chest.x + 10, chest.y, hit2, { r: 52, color: "a1" });
    sc.fx.flash(hit2, { opacity: 0.62, d: 0.2 });
    sc.camera.shake(hit2, 0.34, 20);

    a.hurt(hit2 + 0.04, -1, { back: 120 });
    shA.moveTo(a.x, G + 10, hit2 + 0.05, 0.34);
    a.emote("surprised", hit2 + 0.04);

    // شاكر يرتد خوفًا
    c.pose("scared", hit2 - 0.02, 0.12, "power3.out");
    c.emote("surprised", hit2);
    c.moveTo(1700, hit2 + 0.02, 0.3);
    shC.moveTo(1700, G + 10, hit2 + 0.02, 0.3);
    const cz = L(3);
    c.speak(hit2 + 0.42, cz.start + cz.dur, "guard", { amp: 8, mouths: ["worried", "surprised"] });
  }

  // ================================================================ ٦ · التفاخر
  {
    const [t0, t1] = spoken(4);
    b.pose("proud", t0 - 0.14, 0.24, "back.out(2)");
    b.emote("smug", t0);
    b.pose("proud", t0, 0.2);
    b.speak(t0, t1, "proud", { amp: 7, mouths: ["smug", "mock"] });
    cap(4, t0, t1);

    // حامد ينهض ببطء من الترنّح
    a.pose("stumble", t0 - 0.5, 0.3);
    a.pose("crouch", t0 - 0.05, 0.3);
    a.pose("guardLow", t0 + 0.42, 0.36, "sine.out");
    a.emote("worried", t0 + 0.2);
    a.blinks(t0 - 0.4, END, 2.2);
    // شاكر يمسك رأسه
    c.pose("facepalm", t1 - 0.55, 0.3);
    c.emote("sad", t1 - 0.5);
  }

  // ================================================================ ٧ · الاعتراف
  {
    const [t0, t1] = spoken(5);
    // يمشي ناحية الكأس وهو يتكلم، والكأس ما أحد لمسها
    a.pose("sad", t0 - 0.05, 0.4);
    a.emote("sad", t0);
    a.walkTo(720, t0, { d: 1.1 });
    shA.moveTo(720, G + 10, t0, 1.1);
    a.speak(t0 + 0.1, t1, "guardLow", { amp: 5, mouths: ["sad"] });
    cap(5, t0, t1);

    b.pose("guardLow", t1 - 0.9, 0.5, "sine.out");
    b.emote("worried", t1 - 0.85);
    b.lookAt(G + 200, G + 200, t1 - 0.5, 0.5);
    c.pose("shrug", t1 - 0.7, 0.4, "back.out(1.6)");
    c.emote("confused", t1 - 0.7);
  }

  // ================================================================ ٨ · الخاتمة
  {
    const t = Math.max(L(5).start + L(5).dur + 0.15, END - 1.25);
    sc.camera.reset(t, 1.1);
    ar("ما أحد لمسها.", { top: "150px", fontSize: "44px", color: "#8A8171" }, t + 0.15, END - 0.04);
    // الكأس وحدها تلمع
    sc.fx.sparkle(cup.x, cup.y - 10, t + 0.3, { n: 3 });
  }
});
