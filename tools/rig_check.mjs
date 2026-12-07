// MALFUFA · فحص الريغ: يمشي على الخط الزمني ويقيس، بدل ما نراجع كل فريم بالعين.
//
//   node tools/rig_check.mjs hf/stick/fight.html [خطوة الثواني = 0.1]
//
// يطبع تقريرًا لكل ثانية، ويفشل (exit 1) فقط على خطأ حقيقي:
//   NaN في أي إحداثي، أو شخصية خارج الكادر.
// الانزلاق وتطفية القدم تُطبع كتحذير مع أسوأ اللحظات.
import { chromium } from "playwright";
import path from "node:path";

const file = process.argv[2] || "hf/stick/fight.html";
const step = Number(process.argv[3] || 0.1);

const browser = await chromium.launch({ args: ["--allow-file-access-from-files"] });
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
page.on("pageerror", (e) => console.log("  [pageerror]", e.message));

await page.goto("file://" + path.resolve(file), { waitUntil: "load" });
await page.waitForFunction(() => window.__timelines && Object.keys(window.__timelines).length > 0, { timeout: 30000 });
await page.waitForTimeout(500);

const key = await page.evaluate(() => Object.keys(window.__timelines)[0]);
const dur = await page.evaluate(() => +document.querySelector("[data-composition-id]").getAttribute("data-duration") || 10);
const W = await page.evaluate(() => +document.querySelector("[data-composition-id]").getAttribute("data-width") || 1920);

const errors = [];
let figs = 0;
const warnings = [];

for (let t = 0; t <= dur + 1e-6; t += step) {
  const rows = await page.evaluate(
    ([k, time]) => {
      const tl = window.__timelines[k];
      tl.pause();
      tl.seek(time, false);
      const cast = (window.SM && window.SM.cast) || [];
      return cast.map((f) => ({ i: cast.indexOf(f), ...f.probe() }));
    },
    [key, +t.toFixed(3)],
  );

  figs = Math.max(figs, rows.length);
  for (const r of rows) {
    const flat = [];
    for (const v of [r.x, r.hipY, r.g, r.facing, ...r.head, ...r.chin, ...r.chest, ...r.footL, ...r.footR]) flat.push(v);
    if (flat.some((v) => !Number.isFinite(v))) {
      errors.push(`t=${t.toFixed(2)} شخصية ${r.i}: قيمة غير رقمية (NaN/Infinity)`);
      continue;
    }
    if (r.x < -140 || r.x > W + 140) {
      errors.push(`t=${t.toFixed(2)} شخصية ${r.i}: خارج الكادر (x=${Math.round(r.x)})`);
    }
    for (const side of ["L", "R"]) {
      const off = r["foot" + side][1] - r.g;
      if (Math.abs(off) > 16) {
        warnings.push({ t: +t.toFixed(2), i: r.i, side, off: Math.round(off) });
      }
    }
  }
}

// تجميع التحذيرات: أسوأ ٦ لحظات
const worst = warnings
  .slice()
  .sort((a, b) => Math.abs(b.off) - Math.abs(a.off))
  .slice(0, 6)
  .map((w) => `t=${w.t.toFixed(2)} شخصية ${w.i} قدم ${w.side}: ${w.off > 0 ? "تحت الأرض" : "تطفو"} ${Math.abs(w.off)}px`);

console.log(`\nفحص ${path.basename(file)} · مدة ${dur}s · خطوة ${step}s · ${Math.round(dur / step) + 1} عيّنة`);
console.log(`  شخصيات: ${figs}   أخطاء: ${errors.length}   تحذيرات قدم: ${warnings.length}`);

if (worst.length) {
  console.log("  أسوأ لحظات القدم:");
  worst.forEach((w) => console.log("    -", w));
}
if (errors.length) {
  console.log("  أخطاء:");
  errors.slice(0, 12).forEach((e) => console.log("    -", e));
}

if (!figs) { console.log('  خطأ: لا توجد شخصيات مسجّلة — الفحص لم يقس شيئًا'); }

await browser.close();
process.exit(errors.length || !figs ? 1 : 0);
