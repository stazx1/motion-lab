/**
 * MALFUFA · Forma → turntable del rollo de dolma.
 *
 *   node tools/forma_frames.mjs [--out frames] [--frames 72] [--size 1080]
 *
 * Salida:
 *   frames/roll_000.png … roll_071.png   (72 vistas, 5° cada una, 1080×1080)
 *   frames/roll_top.png                  (vista superior del plato)
 *
 * Forma rasteriza RGB sin alfa; tools/matte.py recorta el fondo.
 */
import { renderPng } from "forma-3d";
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const args = process.argv.slice(2);
const arg = (n, d) => {
  const i = args.indexOf(n);
  return i >= 0 ? args[i + 1] : d;
};

const OUT = arg("--out", "frames");
const N = Number(arg("--frames", 72));
const SIZE = Number(arg("--size", 1080));

const S = 0.92;   // lado del triangulo
const H = 0.30;   // altura (hinchado)

/* ---------------- geometria ---------------- */
// triangulo con lados curvados hacia afuera (hoja), esquinas redondeadas
function tri(scale, n = 54) {
  const c = [[0, S * 0.62], [-S * 0.55, -S * 0.34], [S * 0.55, -S * 0.34]];
  const pts = [];
  for (let e = 0; e < 3; e++) {
    const a = c[e], b = c[(e + 1) % 3];
    for (let i = 0; i < n / 3; i++) {
      const t = i / (n / 3);
      let x = a[0] + (b[0] - a[0]) * t;
      let y = a[1] + (b[1] - a[1]) * t;
      const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
      x += (x - mx) * 0.06 * Math.sin(t * Math.PI);
      y += (y - my) * 0.06 * Math.sin(t * Math.PI);
      pts.push([+(x * scale).toFixed(4), +(y * scale).toFixed(4)]);
    }
  }
  return "[" + pts.map((p) => `(${p[0]},${p[1]})`).join(",") + "]";
}

const P1 = tri(0.86), P2 = tri(1.0), P3 = tri(0.74);

// definicion base del parcel (sin rotacion)
const PARCEL = `
p1 = ${P1}
p2 = ${P2}
p3 = ${P3}
parcel0 = loft([(0.00, p1), (${(H * 0.55).toFixed(2)}, p2), (${H.toFixed(2)}, p3)]) | subsurf(levels=2) | mat("leaf", color=(0.276,0.384,0.118), roughness=0.38)
`;

const parcel = (deg) => `${PARCEL}
parcel = parcel0 | rot(0,0,${deg.toFixed(2)})
`;

/* ---------------- escena del plato ---------------- */
function plateScene() {
  const ring = [];
  const n = 9;
  for (let i = 0; i < n; i++) {
    const a = (360 / n) * i;
    const rad = 0.78;
    const x = Math.cos((a * Math.PI) / 180) * rad;
    const y = Math.sin((a * Math.PI) / 180) * rad;
    ring.push(`parcel0 | rot(0,0,${(a + 90).toFixed(1)}) | move(${x.toFixed(3)},${y.toFixed(3)},0.14)`);
  }
  ring.push(`parcel0 | rot(0,0,12) | move(0,0,0.40)`);
  return `${PARCEL}
${ring.map((r, i) => `p${i} = ${r}`).join("\n")}
plate = ${ring.map((_, i) => `p${i}`).join(" | add(")})
`;
}

/* ---------------- render ---------------- */
mkdirSync(OUT, { recursive: true });
const t0 = Date.now();
const clock = () => ((Date.now() - t0) / 1000).toFixed(0) + "s";

for (let i = 0; i < N; i++) {
  const deg = (360 / N) * i;
  const png = await renderPng(parcel(deg), SIZE, { view: "iso", part: "parcel", strict: false });
  writeFileSync(join(OUT, `roll_${String(i).padStart(3, "0")}.png`), png);
  if (i % 8 === 0 || i === N - 1) console.log(`roll ${i + 1}/${N} · ${clock()}`);
}

const top = await renderPng(plateScene(), SIZE, { view: "top", part: "plate", strict: false });
writeFileSync(join(OUT, "roll_top.png"), top);

console.log(`listo · ${N} vistas + roll_top.png · ${clock()}`);
