"""الصوت: يحوّل حوار القصة إلى كلام عربي بمدة حقيقية مقاسة، ثم يخطط المكساج.

edge-tts يعطي أحداث WordBoundary بإزاحات دقيقة، فنعرف نهاية الكلام بلا فكّ
ترميز MP3. المدة المقاسة هي التي تحدد طول اللقطة والكابشن — فالصوت يقود الحركة،
لا العكس.

    python3 -m anim voice stories/x.json      # يطبع أمر ffmpeg للمكساج
"""
import asyncio
import hashlib
import json
import os

CACHE = "/data/data/com.opencode.android/cache/tmp/opencode/anim-voice"
DEFAULT_VOICE = "ar-SA-HamedNeural"

# كل شخصية يمكن أن يكون لها صوت مستقل في القصة: "voice": "ar-SA-ZariyahNeural"
BY_LOOK = {
    "hamed": "ar-SA-HamedNeural",
    "noura": "ar-SA-ZariyahNeural",
    "shaker": "ar-SA-HamedNeural",
}


def _key(text, voice):
    return hashlib.sha1(f"{voice}|{text}".encode("utf-8")).hexdigest()[:16]


def _path(text, voice):
    os.makedirs(CACHE, exist_ok=True)
    return os.path.join(CACHE, _key(text, voice) + ".mp3")


async def _synth(text, voice, path):
    import edge_tts
    com = edge_tts.Communicate(text, voice)
    dur = 0.0
    with open(path, "wb") as fh:
        async for chunk in com.stream():
            if chunk["type"] == "audio":
                fh.write(chunk["data"])
            elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                dur = max(dur, (chunk["offset"] + chunk["duration"]) / 1e7)
    return dur


def synth(text, voice=DEFAULT_VOICE):
    """يرجّع (الملف، المدة بالثواني) — مع تخزين مؤقت للمدة."""
    p = _path(text, voice)
    side = p + ".json"
    if os.path.exists(p) and os.path.exists(side):
        return p, json.load(open(side, encoding="utf-8"))["dur"]
    dur = asyncio.run(_synth(text, voice, p))
    if dur <= 0:
        raise RuntimeError(f"تعذّر قياس مدة: {text!r}")
    json.dump({"dur": dur, "text": text, "voice": voice},
              open(side, "w", encoding="utf-8"), ensure_ascii=False)
    return p, dur


def voice_for(fig_spec, look):
    return fig_spec.get("voice") or BY_LOOK.get(look, DEFAULT_VOICE)


def prepass(story):
    """يقيس كل سطر قبل بناء الخط الزمني. يرجّع {فهرس البيت: (ملف، مدة)}."""
    out = {}
    for i, b in enumerate(story.get("beats", [])):
        if b.get("do", "line") != "line" or not b.get("say"):
            continue
        who = b.get("who")
        spec = story.get("cast", {}).get(who, {})
        v = voice_for(spec, spec.get("look", who))
        out[i] = synth(b["say"], v) + (v,)
    return out


def apply_durations(story, prep):
    """يحقن المدة المقاسة في الأبيات، فتصير الحركة تابعة للصوت."""
    for i, b in enumerate(story.get("beats", [])):
        if i in prep:
            b["dur"] = prep[i][1] + 0.16      # نَفَس قصير بعد السطر
    return story


def mix_plan(show, out_wav, gap_files=()):
    """يبني أمر ffmpeg الذي يضع كل سطر في موضعه على مسار صامت بطول العرض.

    يُنفَّذ من الشل: بايثون هنا لا يستطيع تشغيل ffmpeg مباشرة.
    """
    lines = [ln for ln in show.lines if ln["file"]]
    total = max(show.duration + 0.35, 0.5)
    if not lines:
        return None
    parts = ["ffmpeg -y -loglevel error",
             f"-f lavfi -t {total:.3f} -i anullsrc=r=24000:cl=mono"]
    for i, ln in enumerate(lines, 1):
        parts.append(f'-i "{ln["file"]}"')
    chain = []
    for i, ln in enumerate(lines):
        ms = int(round(ln["t0"] * 1000))
        chain.append(f"[{i + 1}:a]adelay={ms}|{ms},volume=1.0[a{i}]")
    mix = "[0:a]" + "".join(f"[a{i}]" for i in range(len(lines)))
    chain.append(f"{mix}amix=inputs={len(lines) + 1}:normalize=0:dropout_transition=0[a]")
    parts.append("-filter_complex '" + ";".join(chain) + "'"
                 f' -map "[a]" -c:a pcm_s16le -ar 24000 -ac 1 "{out_wav}"')
    return " ".join(parts)
