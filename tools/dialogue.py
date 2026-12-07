#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MALFUFA · motor de diálogo para escenas stickman.

Un guion de escenas con personajes, líneas y emoción -> audios por línea
+ timing.json que la escena usa para sincronizar bocas, golpes y cortes.

  python3 tools/dialogue.py --probe              # qué voces árabes hay y si tienen estilos
  python3 tools/dialogue.py --provider edge      # genera el guion demo
  python3 tools/dialogue.py --provider azure     # requiere AZURE_SPEECH_KEY / _REGION
  python3 tools/dialogue.py --script mi.json --out audio/mi

Por qué la emoción NO usa mstts:express-as: la tabla oficial de Azure marca ❌
en la columna de estilos para todas las voces árabes. La actuación sale de
prosody (rate/pitch/volume), <break> y el reparto de voces.
"""
import argparse
import asyncio
import json
import os
import sys
import urllib.request

SR = 48000

# ------------------------------------------------------------------ reparto
# Cada personaje = una voz distinta + una base de prosodia propia.
# Con 31 voces árabes disponibles el reparto es el 80% de la caracterización.
CAST = {
    "A": {"voice": "ar-SA-HamedNeural",   "base_rate": 0,  "base_pitch": 0,  "label": "حامد · سعودي"},
    "B": {"voice": "ar-KW-NouraNeural",   "base_rate": 2,  "base_pitch": 2,  "label": "نورة · كويتية"},
    "C": {"voice": "ar-EG-ShakirNeural",  "base_rate": -3, "base_pitch": -2, "label": "شاكر · مصري"},
    "D": {"voice": "ar-AE-FatimaNeural",  "base_rate": 0,  "base_pitch": 1,  "label": "فاطمة · إماراتية"},
    "N": {"voice": "ar-SA-ZariyahNeural", "base_rate": -2, "base_pitch": 0,  "label": "زارية · راوية"},
}

# ------------------------------------------------------------------ emociones
# rate/pitch en % y Hz (edge) o como prosody (azure). pause = silencio tras la línea.
EMO = {
    "neutral":    {"rate": 0,   "pitch": 0,  "pause": 160},
    "anger":      {"rate": 7,   "pitch": -3, "pause": 120},
    "mock":       {"rate": -3,  "pitch": 5,  "pause": 220},
    "surprise":   {"rate": 9,   "pitch": 7,  "pause": 180},
    "sad":        {"rate": -9,  "pitch": -4, "pause": 380},
    "determined": {"rate": 3,   "pitch": -2, "pause": 200},
    "whisper":    {"rate": -7,  "pitch": -2, "pause": 240},
    "excited":    {"rate": 11,  "pitch": 6,  "pause": 140},
}

# guion demo: pelea de stickmen, dialecto blanco, seis líneas
DEMO = {
    "title": "pelea",
    "lines": [
        {"who": "A", "emo": "determined", "text": "لا تلمسها."},
        {"who": "B", "emo": "mock",       "text": "ولا وش؟"},
        {"who": "A", "emo": "anger",      "text": "قلت لك اتركها."},
        {"who": "C", "emo": "surprise",   "text": "يا ولد، هدّوا."},
        {"who": "B", "emo": "anger",      "text": "أنت اللي بديت."},
        {"who": "A", "emo": "sad",        "text": "ما كان لازم توصل لهنا."},
    ],
}


# ------------------------------------------------------------------ azure
def azure_key():
    k, r = os.environ.get("AZURE_SPEECH_KEY"), os.environ.get("AZURE_SPEECH_REGION")
    if not k or not r:
        sys.exit("falta AZURE_SPEECH_KEY y AZURE_SPEECH_REGION")
    return k, r


def probe():
    """Lista las voces árabes y su StyleList. Sin esto no se puede afirmar
    qué voz soporta estilo: la doc resume y el listado es la verdad."""
    k, r = azure_key()
    url = "https://%s.tts.speech.microsoft.com/cognitiveservices/voices/list" % r
    req = urllib.request.Request(url, headers={"Ocp-Apim-Subscription-Key": k})
    with urllib.request.urlopen(req, timeout=60) as f:
        voices = json.load(f)
    ar = [v for v in voices if v["Locale"].startswith("ar")]
    os.makedirs("audio", exist_ok=True)
    json.dump(voices, open("audio/azure_voices.json", "w"), ensure_ascii=False)
    print("%d voces árabes de %d totales" % (len(ar), len(voices)))
    for v in sorted(ar, key=lambda x: x["ShortName"]):
        st = v.get("StyleList") or []
        print("  %-26s %-7s %-10s %s" % (v["ShortName"], v["Gender"], v["Locale"],
                                         ("ESTILOS: " + ",".join(st)) if st else "—"))
    con = [v for v in ar if v.get("StyleList")]
    print("\ncon estilos: %d" % len(con))


def ssml(text, voice, emo, base_rate, base_pitch):
    e = EMO[emo]
    rate = base_rate + e["rate"]
    pitch = base_pitch + e["pitch"]
    body = text.replace("...", '<break time="380ms"/>').replace("،", '،<break time="180ms"/>')
    return (
        '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
        'xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="ar-SA">'
        '<voice name="%s"><prosody rate="%+d%%" pitch="%+d%%">%s</prosody></voice></speak>'
        % (voice, rate, pitch, body)
    )


def gen_azure(script, out):
    k, r = azure_key()
    os.makedirs(out, exist_ok=True)
    url = "https://%s.tts.speech.microsoft.com/cognitiveservices/v1" % r
    for i, ln in enumerate(script["lines"], 1):
        c = CAST[ln["who"]]
        hdr = {"Ocp-Apim-Subscription-Key": k, "Content-Type": "application/ssml+xml",
               "X-Microsoft-OutputFormat": "riff-48khz-16bit-mono-pcm", "User-Agent": "malfufa"}
        data = ssml(ln["text"], c["voice"], ln["emo"], c["base_rate"], c["base_pitch"]).encode()
        req = urllib.request.Request(url, data=data, headers=hdr, method="POST")
        with urllib.request.urlopen(req, timeout=90) as f:
            open(os.path.join(out, "l%d.wav" % i), "wb").write(f.read())
        print("  l%d %-2s %-11s %s" % (i, ln["who"], ln["emo"], ln["text"][:38]))


# ------------------------------------------------------------------ edge
async def gen_edge(script, out):
    import edge_tts
    os.makedirs(os.path.join(out, "_raw"), exist_ok=True)
    for i, ln in enumerate(script["lines"], 1):
        c = CAST[ln["who"]]
        e = EMO[ln["emo"]]
        rate = "%+d%%" % (c["base_rate"] + e["rate"])
        pitch = "%+dHz" % (c["base_pitch"] + e["pitch"])
        await edge_tts.Communicate(ln["text"], c["voice"], rate=rate, pitch=pitch).save(
            os.path.join(out, "_raw", "l%d.mp3" % i))
        print("  l%d %-2s %-11s %s" % (i, ln["who"], ln["emo"], ln["text"][:38]))
    sh = ["#!/bin/sh", "set -e"]
    for i in range(1, len(script["lines"]) + 1):
        sh.append('ffmpeg -y -loglevel error -i "%s/_raw/l%d.mp3" -ar 48000 -ac 1 '
                  '-af silenceremove=start_periods=1:start_threshold=-50dB,areverse,'
                  'silenceremove=start_periods=1:start_threshold=-50dB,areverse '
                  '"%s/l%d.wav"' % (out, i, out, i))
    open(os.path.join(out, "convert.sh"), "w").write("\n".join(sh) + "\n")
    print("\nsh %s/convert.sh" % out)


# ------------------------------------------------------------------ timing
def timing(script, out):
    """timing.json: la escena lo lee para mover la boca, el golpe y el corte."""
    import wave
    t, rows = 0.0, []
    for i, ln in enumerate(script["lines"], 1):
        p = os.path.join(out, "l%d.wav" % i)
        if not os.path.exists(p):
            continue
        with wave.open(p) as w:
            d = w.getnframes() / w.getframerate()
        rows.append({"line": i, "who": ln["who"], "emo": ln["emo"], "text": ln["text"],
                     "start": round(t, 3), "dur": round(d, 3)})
        t += d + EMO[ln["emo"]]["pause"] / 1000.0
    json.dump({"cast": CAST, "emo": EMO, "total": round(t, 3), "lines": rows},
              open(os.path.join(out, "timing.json"), "w"), ensure_ascii=False, indent=1)
    print("\ntotal %.2fs · %d líneas -> %s/timing.json" % (t, len(rows), out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default="edge", choices=["edge", "azure"])
    ap.add_argument("--script", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--timing", action="store_true")
    a = ap.parse_args()

    if a.probe:
        probe()
        return
    script = json.load(open(a.script)) if a.script else DEMO
    out = a.out or "audio/dlg_%s" % a.provider
    if a.timing:
        timing(script, out)
        return
    print("guion: %s · %d líneas -> %s" % (script.get("title", "?"), len(script["lines"]), out))
    if a.provider == "azure":
        gen_azure(script, out)
    else:
        asyncio.run(gen_edge(script, out))


if __name__ == "__main__":
    main()
