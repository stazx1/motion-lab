// ورقة الأوضاع · كل وضعية من المحرّك مرسومة في خليّة، للمراجعة بالعين قبل أي مشهد.
// يُبنى بـ: python3 tools/stick_build.py audio/dlg_sheet hf/stick/scene_poses.js hf/stick/poses.html sheet
const film = SM.film();

const POSES = [
  "guard", "guardLow", "block", "kickWind", "kickOut", "recoil",
  "taunt", "windup", "release", "stumble", "lie", "crouch",
];

film.scene("sheet", sc => {
  const COLS = 6, ROWS = 2;
  const cw = sc.W / COLS, ch = sc.H / ROWS;

  sc.rect(sc.cx, sc.cy, sc.W, sc.H, { r: 0, fill: "soft", stroke: false, layer: "world" });
  for (let r = 0; r < ROWS; r++) {
    for (let c = 0; c < COLS; c++) {
      const x = c * cw, y = r * ch;
      sc.rect(x + cw / 2, y + ch / 2, cw - 6, ch - 6, { r: 0, fill: "paper", stroke: false, layer: "world" });
      sc.rect(x + cw / 2, y + ch - 56, cw - 6, 2, { r: 0, fill: "muted", stroke: false, layer: "world" });
    }
  }

  POSES.forEach((name, i) => {
    const c = i % COLS, r = Math.floor(i / COLS);
    const x = c * cw + cw / 2, gy = r * ch + ch - 56;
    const f = sc.figure({ x: x, y: gy, size: 250, pose: name, character: i % 2 ? "zeke" : "classic" });
    const el = SM.div("", sc.ui, {
      position: "absolute", left: (x - cw / 2 + 12) + "px", top: (r * ch + 8) + "px",
      fontFamily: "Inter, sans-serif", fontSize: "18px", color: "#8A8171",
      letterSpacing: "1px", textTransform: "uppercase", pointerEvents: "none",
    });
    el.textContent = i === 0 ? (name + "  x" + f.x + " y" + Math.round(f.y) + " " + (f.el.style.transform || "-")) : name;
  });
});
