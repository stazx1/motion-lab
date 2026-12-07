// لوحة الشخصيات · الثلاثة بحجم كبير في وقفات مختلفة، لمراجعة الرسم بالعين.
// يُبنى بـ: python3 tools/stick_build.py audio/dlg_sheet hf/stick/scene_cast.js hf/stick/cast.html cast
const film = SM.film();

const CAST = [
  { id: "hamed",  name: "حامد",  poses: ["stand", "guard", "punch"] },
  { id: "noura",  name: "نورة",  poses: ["stand", "guard", "punch"] },
  { id: "shaker", name: "شاكر",  poses: ["stand", "shrug", "scared"] },
];

film.scene("cast", sc => {
  sc.rect(sc.cx, sc.cy, sc.W, sc.H, { r: 0, fill: "soft", stroke: false, layer: "world" });

  const cw = sc.W / CAST.length;
  const G = Math.round(sc.H * 0.86);

  CAST.forEach((c, i) => {
    const x0 = i * cw;
    sc.rect(x0 + cw / 2, sc.H / 2, cw - 10, sc.H - 20, { r: 0, fill: "paper", stroke: false, layer: "world" });
    sc.rect(x0 + cw / 2, G, cw - 10, 3, { r: 0, fill: "muted", stroke: false, layer: "world" });

    c.poses.forEach((pose, k) => {
      const x = x0 + cw * (0.2 + k * 0.3);
      const f = sc.figure({ x: x, y: G, size: 330 - k * 30, pose: pose, character: c.id });
      f.blinks(0, 4);
      if (pose === "punch") {
        const pt = { x: x + 150, y: G - 300 };
        f.pose(f.solveArm(pt.x, pt.y, "R", f._pose("lunge")), 0, 0);
      }
      if (pose === "scared") f.emote("surprised", 0);
      if (pose === "shrug") f.emote("confused", 0);
    });

    const nm = SM.div("", sc.ui, {
      position: "absolute", left: (x0 + 18) + "px", top: "18px",
      fontFamily: "TajawalB, sans-serif", fontSize: "40px", color: "#1F1B16", direction: "rtl",
    });
    nm.textContent = c.name;
  });
});
