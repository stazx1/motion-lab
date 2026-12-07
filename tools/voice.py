#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MALFUFA · generador de voz en off (un comando, tres motores).

  python3 tools/voice.py --provider edge      # gratis, sin cuenta
  python3 tools/voice.py --provider azure     # gratis 500k car/mes, comercial
  python3 tools/voice.py --provider eleven    # 10k/mes, SIN licencia comercial

Salida: audio/<out>/l1.wav … l5.wav (48k mono PCM), listas para tools/mix.py.

Claves (nunca en el codigo, nunca en la URL):
  AZURE_SPEECH_KEY, AZURE_SPEECH_REGION   -> https://portal.azure.com  (F0 gratis)
  ELEVEN_API_KEY                          -> https://elevenlabs.io     (Starter $6)

Nota de licencia: el plan Free de ElevenLabs prohibe el uso comercial. Para un
anuncio de MALFUFA hay que estar en Starter ($6/mes) o mas.
"""
import argparse
import asyncio
import json
import os
import re
import sys
import urllib.request
import wave

import numpy as np

SR = 48000

LINES = [
    "مو كل شيء صغير... يعني إن حكايته بسيطة.",
    "وراء كل لفّة... حكاية ذوق، وصبر، وتفاصيل ما تنشاف... لكن تنذاق.",
    "لين تجي اللحظة... اللي تخليك تنسى كل شيء حولك.",
    "هنا، الطعم مو مجرد طعم... هنا تبدأ حكاية ملفوفة.",
    "ملفوفة... كل لفّة، لها حكاية.",
]

AZURE_VOICE = os.environ.get("AZURE_VOICE", "ar-SA-ZariyahNeural")
ELEVEN_VOICE = os.environ.get("ELEVEN_VOICE", "EXAVITQu4vr4xnSDxMaL")  # Sarah (multilingual v2)
ELEVEN_MODEL = os.environ.get("ELEVEN_MODEL", "eleven_multilingual_v2")


# ------------------------------------------------------------------ utilidades
def save(path, pcm_bytes, sr_in):
    """bytes s16le -> wav 48k mono, normalizado a -3 dBFS"""
    x = np.frombuffer(pcm_bytes, dtype="<i2").astype(np.float64) / 32768.0
    if sr_in != SR and len(x) > 1:
        n = int(round(len(x) * SR / sr_in))
        x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)
    peak = float(np.max(np.abs(x))) + 1e-9
    if peak > 0.70:
        x = x * (0.70 / peak)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.clip(x * 32767.0, -32768, 32767).astype(np.int16).tobytes())


def ssml(text, voice, rate="-2%"):
    """Azure SSML: pausas reales donde el guion tiene puntos suspensivos."""
    body = text.replace("...", '<break time="380ms"/>')
    return (
        '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="ar-SA">'
        '<voice name="%s"><prosody rate="%s" pitch="0%%">%s</prosody></voice></speak>'
        % (voice, rate, body)
    )


def post(url, headers, data, timeout=90):
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


# ------------------------------------------------------------------ pausas
PAUSA = {"...": 380, "،": 200, ".": 300}


def split_line(text):
    """divide la frase en (trozo, pausa_ms) usando la puntuación del guion.
    Es el sustituto gratuito de SSML: pausa exacta donde el guion la pide."""
    out, last = [], 0
    for m in re.finditer(r"\.{3}|،|\.", text):
        seg = text[last:m.start()].strip()
        if seg:
            out.append((seg, PAUSA.get(m.group(), 220)))
        last = m.end()
    tail = text[last:].strip()
    if tail:
        out.append((tail, 0))
    return out or [(text.strip(), 0)]


# ------------------------------------------------------------------ motores
async def gen_edge(out):
    """edge-tts solo entrega MP3 y no acepta SSML: se sintetiza trozo a trozo
    y luego se unen con silencios exactos (--join)."""
    import edge_tts
    import shutil
    raw = os.path.join(out, "_raw")
    shutil.rmtree(raw, ignore_errors=True)
    os.makedirs(raw, exist_ok=True)
    plan = []
    for i, text in enumerate(LINES, 1):
        segs = split_line(text)
        for j, (seg, pause) in enumerate(segs, 1):
            await edge_tts.Communicate(seg, AZURE_VOICE, rate="-2%", pitch="+0Hz").save(
                os.path.join(raw, "s%d_%d.mp3" % (i, j)))
        plan.append({"line": i, "segs": [[j, pause] for j, (_, pause) in enumerate(segs, 1)]})
        print("  l%d  %d trozos  %s" % (i, len(segs), text[:38]))
    json.dump(plan, open(os.path.join(out, "plan.json"), "w"))
    sh = ["#!/bin/sh", "set -e"]
    for i in range(1, 6):
        n = sum(1 for f in os.listdir(raw) if f.startswith("s%d_" % i))
        for j in range(1, n + 1):
            sh.append('ffmpeg -y -loglevel error -i "%s/_raw/s%d_%d.mp3" -ar 48000 -ac 1 '
                      '-af silenceremove=start_periods=1:start_threshold=-50dB,areverse,'
                      'silenceremove=start_periods=1:start_threshold=-50dB,areverse '
                      '"%s/_wav/s%d_%d.wav"' % (out, i, j, out, i, j))
    os.makedirs(os.path.join(out, "_wav"), exist_ok=True)
    p = os.path.join(out, "convert.sh")
    open(p, "w").write("\n".join(sh) + "\n")
    os.chmod(p, 0o755)
    print("\n1) sh %s" % p)
    print("2) python3 tools/voice.py --provider edge --out %s --join" % out)


def join(out):
    plan = json.load(open(os.path.join(out, "plan.json")))
    for item in plan:
        chunks = []
        for j, pause in item["segs"]:
            p = os.path.join(out, "_wav", "s%d_%d.wav" % (item["line"], j))
            with wave.open(p) as w:
                x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32768.0
            chunks.append(x)
            if pause:
                chunks.append(np.zeros(int(SR * pause / 1000.0)))
        x = np.concatenate(chunks)
        peak = float(np.max(np.abs(x))) + 1e-9
        if peak > 0.70:
            x = x * (0.70 / peak)
        with wave.open(os.path.join(out, "l%d.wav" % item["line"]), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes(np.clip(x * 32767.0, -32768, 32767).astype(np.int16).tobytes())
        print("  l%d  %.2fs" % (item["line"], len(x) / SR))


def gen_azure(out):
    key, region = os.environ.get("AZURE_SPEECH_KEY"), os.environ.get("AZURE_SPEECH_REGION")
    if not key or not region:
        sys.exit("falta AZURE_SPEECH_KEY y/o AZURE_SPEECH_REGION")
    os.makedirs(out, exist_ok=True)
    url = "https://%s.tts.speech.microsoft.com/cognitiveservices/v1" % region
    hdr = {
        "Ocp-Apim-Subscription-Key": key,
        "Content-Type": "application/ssml+xml",
        "X-Microsoft-OutputFormat": "riff-48khz-16bit-mono-pcm",
        "User-Agent": "malfufa",
    }
    for i, text in enumerate(LINES, 1):
        raw = post(url, hdr, ssml(text, AZURE_VOICE).encode("utf-8"))
        p = os.path.join(out, "l%d.wav" % i)
        open(p, "wb").write(raw)          # ya es un RIFF 48k mono válido
        print("  l%d  %d bytes  %s" % (i, len(raw), text[:36]))


def gen_eleven(out):
    key = os.environ.get("ELEVEN_API_KEY")
    if not key:
        sys.exit("falta ELEVEN_API_KEY")
    os.makedirs(out, exist_ok=True)
    url = "https://api.elevenlabs.io/v1/text-to-speech/%s?output_format=pcm_44100" % ELEVEN_VOICE
    hdr = {"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/pcm"}
    for i, text in enumerate(LINES, 1):
        body = json.dumps({
            "text": text,
            "model_id": ELEVEN_MODEL,
            "voice_settings": {"stability": 0.42, "similarity_boost": 0.78, "style": 0.32},
        }).encode("utf-8")
        save(os.path.join(out, "l%d.wav" % i), post(url, hdr, body, timeout=120), 44100)
        print("  l%d  %s" % (i, text[:40]))


# ------------------------------------------------------------------ CLI
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default="edge", choices=["edge", "azure", "eleven"])
    ap.add_argument("--out", default=None)
    ap.add_argument("--join", action="store_true")
    a = ap.parse_args()
    out = a.out or "audio/vo_%s" % a.provider
    print("proveedor: %s -> %s" % (a.provider, out))
    if a.join:
        join(out)
        return
    {"edge": lambda: asyncio.run(gen_edge(out)),
     "azure": lambda: gen_azure(out),
     "eleven": lambda: gen_eleven(out)}[a.provider]()

    got = []
    for i in range(1, 6):
        p = os.path.join(out, "l%d.wav" % i)
        if os.path.exists(p):
            with wave.open(p) as w:
                got.append("%.2fs@%d" % (w.getnframes() / w.getframerate(), w.getframerate()))
    print("listo:", " ".join(got) if got else "(sin wav todavía — corre convert.sh)")


if __name__ == "__main__":
    main()
