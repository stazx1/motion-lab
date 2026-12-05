// MALFUFA · stills de control: abre la composicion en Chrome, salta al segundo
// pedido y saca un PNG. Sirve para revisar el diseno antes de renderizar 30s.
//
//   node tools/stills.mjs 2 8 13 20 25.5 29
//
import { chromium } from "playwright";
import path from "node:path";
import fs from "node:fs/promises";

const file = process.argv[2]?.endsWith(".html") ? process.argv[2] : "hf/film.html";
const times = (process.argv.slice(2).filter((a) => !a.endsWith(".html")).length
  ? process.argv.slice(2).filter((a) => !a.endsWith(".html"))
  : ["2", "5", "8", "13", "16", "20", "24.5", "26", "29"]).map(Number);

const outDir = "preview";
await fs.mkdir(outDir, { recursive: true });

const browser = await chromium.launch({ args: ["--force-color-profile=srgb", "--allow-file-access-from-files"] });
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });

page.on("console", (m) => {
  if (m.type() === "error") console.log("  [page error]", m.text());
});
page.on("pageerror", (e) => console.log("  [pageerror]", e.message));

await page.goto("file://" + path.resolve(file), { waitUntil: "load" });
await page.waitForFunction(() => window.__timelines && Object.keys(window.__timelines).length > 0, { timeout: 30000 });
await page.evaluate(() => document.fonts.ready.then(() => true));
await page.waitForTimeout(800);

const key = await page.evaluate(() => Object.keys(window.__timelines)[0]);
console.log("timeline:", key);

for (const t of times) {
  await page.evaluate(
    ([k, time]) => {
      const tl = window.__timelines[k];
      tl.pause();
      tl.seek(time, false);
    },
    [key, t],
  );
  await page.waitForTimeout(320);
  const f = `${outDir}/still_${String(t).replace(".", "_")}s.png`;
  await page.screenshot({ path: f });
  console.log("  ->", f);
}

await browser.close();
