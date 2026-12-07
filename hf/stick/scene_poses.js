// ورقة الأوضاع · كل وضعية مرسومة في خليّة، ومعها هدف (✔) للضربات المحلولة:
// إن لمست القبضة أو القدم الهدف، فالحلّ العكسي (IK) صحيح.
// يُبنى بـ: python3 tools/stick_build.py audio/dlg_sheet hf/stick/scene_poses.js hf/stick/poses.html sheet
const film = SM.film();

const CELLS = [
  { n: "guard" },
  { n: "blockHi" },
  { n: "cock" },
  { n: "punch", solve: "arm", dx: 92, dy: -46 },
  { n: "kneeUp" },
  { n: "kick", solve: "leg", dx: 104, dy: -88 },
  { n: "recoilHit" },
  { n: "stumbleF" },
  { n: "duck" },
  { n: "proud" },
  { n: "taunt" },
  { n: "crouch" },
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

  CELLS.forEach((cell, i) => {
    const c = i % COLS, r = Math.floor(i / COLS);
    const x = c * cw + cw / 2, gy = r * ch + ch - 56;
    const f = sc.figure({ x: x, y: gy, size: 250, pose: cell.n === "punch" ? "guard" : (cell.n === "kick" ? "guard" : cell.n), character: i % 2 ? "zeke" : "classic" });

    if (cell.solve === "arm") {
      const tx = x + cell.dx, ty = f.hipY + cell.dy;
      f.pose(f.solveArm(tx, ty, "R", f._pose("lunge")), 0, 0);
      sc.path(`M${tx - 11},${ty} L${tx + 11},${ty} M${tx},${ty - 11} L${tx},${ty + 11}`,
        { color: "a1", width: 2, draw: false, layer: "world" });
    }
    if (cell.solve === "leg") {
      const tx = x + cell.dx, ty = f.hipY + cell.dy;
      f.pose(f.solveLeg(tx, ty, "R", f._pose("kickBase")), 0, 0);
      sc.path(`M${tx - 11},${ty} L${tx + 11},${ty} M${tx},${ty - 11} L${tx},${ty + 11}`,
        { color: "a1", width: 2, draw: false, layer: "world" });
    }

    const el = SM.div("", sc.ui, {
      position: "absolute", left: (x - cw / 2 + 12) + "px", top: (r * ch + 8) + "px",
      fontFamily: "Inter, sans-serif", fontSize: "18px", color: "#8A8171",
      letterSpacing: "1px", textTransform: "uppercase", pointerEvents: "none",
    });
    el.textContent = cell.n;
  });
});
