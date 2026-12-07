#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ورقة الأوضاع · تُرسم كل وضعية في المحرّك مرة واحدة على شبكة واحدة،
حتى تُراجع العين شكلها قبل بناء أي مشهد عليها.

  python3 tools/pose_sheet.py hf/stick/poses.html

الخرج: HTML بلا صوت، مدة قصيرة، يُرندر لقطة واحدة في CI.
"""
import json
import os
import sys

POSES = [
    ("guard", "حراسة"),
    ("guardLow", "حراسة منخفضة"),
    ("block", "صدّ"),
    ("kickWind", "كركم الرفسة"),
    ("kickOut", "فرد الرفسة"),
    ("recoil", "ارتداد الضربة"),
    ("taunt", "استفزاز"),
    ("windup", "سحب اللكمة"),
    ("release", "إطلاق اللكمة"),
    ("stumble", "ترنّح"),
    ("lie", "سقوط"),
    ("crouch", "انخفاض"),
]

HEAD = """<!doctype html>
<html lang="en" dir="ltr">
<head>
<meta charset="utf-8" />
<title>pose sheet</title>
<link rel="stylesheet" href="./sm.css" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.13.0/dist/gsap.min.js"></script>
<script>
window.SM_FILM = %(film)s;
window.SM_TIMING = [];
window.SM_META = {};
window.SM_BEATS = {};
</script>
<script src="./sm-core.js"></script>
<script src="./sm-rig.js"></script>
<script src="./sm-props.js"></script>
<script src="./sm-fx.js"></script>
<script src="./sm-type.js"></script>
<script src="./sm-titles.js"></script>
<script src="./sm-world.js"></script>
<script src="./sm-fight.js"></script>
<style>
@font-face{ font-family:'TajawalB';  src:url('../fonts/Tajawal-Bold.ttf');      font-display:block; }
@font-face{ font-family:'Inter'; src:url('./fonts/inter-latin-600-normal.woff2'); font-display:block; }
html,body{ margin:0; padding:0; background:#F4EEE2; overflow:hidden; }
#root{ position:relative; overflow:hidden; }
</style>
</head>
<body>
<div id="root" data-composition-id="poses" data-start="0"
     data-width="1920" data-height="1080" data-duration="2"
     style="width:1920px;height:1080px">
  <section id="sheet" class="clip" data-start="0" data-duration="2"
           data-track-index="1" data-label="sheet"></section>
</div>
<script>
const film = SM.film();
film.scene("sheet", sc => {
  const poseList = %(poses)s;
  const COLS = 6, ROWS = 2;
  const cw = sc.W / COLS, ch = sc.H / ROWS;

  sc.rect(sc.cx, sc.cy, sc.W, sc.H, { r: 0, fill: "soft", stroke: false, layer: "world" });
  for (let r = 0; r < ROWS; r++)
    for (let c = 0; c < COLS; c++) {
      const x = c * cw, y = r * ch;
      sc.rect(x + cw / 2, y + ch / 2, cw - 8, ch - 8, { r: 0, fill: "paper", stroke: false, layer: "world" });
      const gy = y + ch - 58;
      sc.rect(x + cw / 2, gy, cw - 8, 3, { r: 0, fill: "muted", stroke: false, layer: "world" });
    }

  poseList.forEach(([name, arabic, i]) => {
    const c = i %% COLS, r = Math.floor(i / COLS);
    const x = c * cw + cw / 2, gy = r * ch + ch - 58;
    const f = sc.figure({ x, y: gy, size: 250, pose: name, character: i %% 2 ? "zeke" : "classic" });
    if (name === "release") f.reach(x + 150, gy - 330, 0, 0, "R");
    if (name === "kickOut") f.reach(x + 165, gy - 250, 0, 0, "R");
    const t = SM.div("", sc.ui, {
      position: "absolute", left: (x - cw / 2 + 14) + "px", top: (r * ch + 10) + "px",
      fontFamily: "Inter, sans-serif", fontSize: "19px", color: "#7A7266",
      letterSpacing: "1px", textTransform: "uppercase",
    });
    t.textContent = i === 0
      ? name + "  x=" + f.x + " y=" + f.y + " hip=" + Math.round(f.hipY) + " tf=" + (f.el.style.transform || "-")
      : name;
  });
});
</script>
<script>
window.__timelines = window.__timelines || {};
if (window.SM && SM.current) {
  SM.current.finish();
  window.__timelines[SM.current.id] = SM.current.tl;
  console.log("timeline listo:", SM.current.id);
}
</script>
</body>
</html>
"""

THEME = {
    "extends": "paper", "bg": "#F4EEE2", "paper": "#FBF6EA", "ink": "#201C17",
    "muted": "#7A7266", "soft": "#E8DFCC",
    "accents": ["#C8453C", "#2E6E8E", "#D99A2B"],
}


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "hf/stick/poses.html"
    film = {"title": "pose sheet", "format": "16:9", "theme": THEME,
            "clips": [{"id": "sheet", "label": "sheet", "vo": "", "voStart": 0, "voDuration": 0}]}
    poses = json.dumps([[n, a] for n, a in POSES], ensure_ascii=False)
    html = HEAD % {"film": json.dumps(film, ensure_ascii=False), "poses": poses}
    # %% -> % (النص فيه CSS نسب مئوية لا تنسيق بايثون)
    html = html.replace("%%", "%")
    open(out, "w", encoding="utf-8").write(html)
    print("%s  %d وضعية  %.1f كيلو" % (out, len(POSES), os.path.getsize(out) / 1024))


if __name__ == "__main__":
    main()
