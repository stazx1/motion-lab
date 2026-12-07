#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MALFUFA · مكوّن Scene من سيناريو حواري.

يقرأ timing.json (ناتج tools/dialogue.py) + سكربت المشهد، ويطلع HTML واحد
قابل للرندر في HyperFrames: مقطع فيه شخصيات تتحرك وتتقاتل وتتكلم على
توقيت الصوت بالضبط.

  python3 tools/stick_build.py audio/dlg_edge hf/stick/scene_fight.js hf/stick/fight.html

الخرج: HTML فيه window.__timelines["stick"] — نفس عقد build.yml.
يُكتب دائمًا داخل hf/stick/ لأن مسارات المحرّك والخطوط نسبية له.
"""
import json
import os
import sys

HEAD = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=%(W)d,height=%(H)d" />
<title>%(title)s</title>
<link rel="stylesheet" href="./sm.css" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.13.0/dist/gsap.min.js"></script>
<script>
/* ---- بيانات الفيلم: تُعرَّف قبل بناء المشهد ---- */
window.SM_FILM = %(film)s;
window.SM_TIMING = %(timing)s;
window.SM_META = %(meta)s;
window.SM_BEATS = %(beats)s;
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
@font-face{ font-family:'TajawalXB'; src:url('../fonts/Tajawal-ExtraBold.ttf'); font-display:block; }
html,body{ margin:0; padding:0; background:#F4EEE2; overflow:hidden; }
#root{ position:relative; overflow:hidden; }
</style>
</head>
<body>
<div id="root" data-composition-id="%(comp)s" data-start="0"
     data-width="%(W)d" data-height="%(H)d" data-duration="%(dur)s"
     style="width:%(W)dpx;height:%(H)dpx">
%(sections)s
</div>
<script>
%(scene)s
</script>
<script>
/* عقد HyperFrames: خط زمني واحد على window.__timelines[id] */
window.__timelines = window.__timelines || {};
if (window.SM && SM.current) {
  SM.current.finish();
  window.__timelines[SM.current.id] = SM.current.tl;
  console.log("timeline listo:", SM.current.id, SM.current.duration + "s");
}
</script>
</body>
</html>
"""

THEME = {
    "extends": "paper",
    "bg": "#F4EEE2",
    "paper": "#FBF6EA",
    "ink": "#201C17",
    "muted": "#7A7266",
    "soft": "#E8DFCC",
    "accents": ["#C8453C", "#2E6E8E", "#D99A2B"],
}


def build(audio_dir, scene_path, out_path, comp="stick", title="MALFUFA · مشهد شخصيات", sid="fight"):
    meta = json.load(open(os.path.join(audio_dir, "timing.json"), encoding="utf-8"))
    lines = meta["lines"]

    last = max(ln["start"] + ln["dur"] for ln in lines)
    total = round(last + 0.7, 3)

    W, H = 1920, 1080
    sections = ('    <section id="%s" class="clip" data-start="0" data-duration="%s" '
                'data-track-index="1" data-label="%s"></section>' % (sid, total, sid))

    film = {
        "title": title,
        "format": "16:9",
        "theme": THEME,
        "clips": [{"id": sid, "label": sid, "vo": "", "voStart": 0, "voDuration": 0}],
    }

    timing = [{"start": ln["start"], "dur": ln["dur"]} for ln in lines]
    lmeta = {i: {"who": ln["who"], "emo": ln["emo"], "text": ln["text"]}
             for i, ln in enumerate(lines)}

    # ------------------------------------------------------------ beats
    # الأحداث الحركية مشتقّة من توقيت الصوت، وتُكتب في مكان واحد:
    # المشهد يقرأها من SM_BEATS والصوت يقرأها من beats.json. لا رقم مكرّر.
    beats = {
        # اللكمة الأولى: داخل السطر الثالث
        "punch1": round(lines[2]["start"] + 0.78, 3),
        # اللكمة المعاكسة: قبل السطر الخامس
        "punch2": round(lines[4]["start"] - 0.95, 3),
        # دخول الوسيط: مع السطر الرابع
        "enterC": round(lines[3]["start"] - 0.30, 3),
    }
    beats["total"] = total
    json.dump(beats, open(os.path.join(os.path.dirname(out_path) or ".", "beats.json"), "w"),
              ensure_ascii=False, indent=1)

    scene_src = open(scene_path, encoding="utf-8").read().replace("</script", "<\\/script")

    html = HEAD % {
        "W": W, "H": H, "title": title, "comp": comp, "dur": total,
        "film": json.dumps(film, ensure_ascii=False),
        "timing": json.dumps(timing, ensure_ascii=False),
        "meta": json.dumps(lmeta, ensure_ascii=False),
        "beats": json.dumps(beats, ensure_ascii=False),
        "sections": sections,
        "scene": scene_src,
    }
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    open(out_path, "w", encoding="utf-8").write(html)

    print("%s  %d سطر  مدة %.2fs  %.1f كيلو" % (out_path, len(lines), total,
                                                os.path.getsize(out_path) / 1024))
    for i, ln in enumerate(lines):
        print("  %d  %-2s %-10s %6.3f → %6.3f  %s"
              % (i, ln["who"], ln["emo"], ln["start"], ln["start"] + ln["dur"], ln["text"]))


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 3:
        sys.exit(__doc__)
    build(*a[:3], sid=(a[3] if len(a) > 3 else "fight"))
