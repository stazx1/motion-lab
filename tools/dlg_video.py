#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MALFUFA · demo visual del diálogo stickman.

Lee audio/dlg_<prov>/timing.json + l*.wav, arma una pista con las pausas
y una tarjeta por línea (personaje · emoción · texto).

  python3 tools/dlg_video.py audio/dlg_edge
"""
import json
import os
import sys
import wave

import numpy as np
from PIL import ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cards import GOLD, GOLD_DIM, H, W, backdrop, text  # noqa: E402

SR = 48000
FONT = "fonts/Tajawal-Bold.ttf"
FONT_XB = "fonts/Tajawal-ExtraBold.ttf"

EMO_AR = {"neutral": "محايد", "anger": "غضب", "mock": "استهزاء", "surprise": "مفاجأة",
          "sad": "حزن", "determined": "إصرار", "whisper": "همس", "excited": "حماس"}


def card(line, meta):
    img = backdrop()
    d = ImageDraw.Draw(img)
    f_hdr = ImageFont.truetype(FONT, 38)
    f_who = ImageFont.truetype(FONT_XB, 118)
    f_emo = ImageFont.truetype(FONT, 54)
    f_txt = ImageFont.truetype(FONT, 68)
    c = meta["cast"][line["who"]]

    text(d, (W // 2, 128), "ملفوفة · حوار شخصيات", f_hdr, GOLD_DIM)
    d.line([(W // 2 - 200, 176), (W // 2 + 200, 176)], fill=(*GOLD_DIM, 80), width=2)
    text(d, (W // 2, 300), c["label"], f_who, GOLD)
    text(d, (W // 2, 400), EMO_AR.get(line["emo"], line["emo"]), f_emo, (206, 190, 158))
    text(d, (W // 2, 570), "«%s»" % line["text"], f_txt, (240, 232, 210))
    d.line([(W // 2 - 120, 940), (W // 2 + 120, 940)], fill=(*GOLD_DIM, 70), width=2)
    text(d, (W // 2, 995), "malfufa.com", f_hdr, GOLD_DIM)
    return img


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "audio/dlg_edge"
    meta = json.load(open(os.path.join(out, "timing.json")))
    cards = os.path.join(out, "cards")
    os.makedirs(cards, exist_ok=True)

    track, t = [], 0.0
    for ln in meta["lines"]:
        with wave.open(os.path.join(out, "l%d.wav" % ln["line"])) as w:
            x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32768.0
        track.append(x)
        pause = meta["emo"][ln["emo"]]["pause"] / 1000.0
        track.append(np.zeros(int(SR * pause)))
        img = card(ln, meta)
        img.save(os.path.join(cards, "d%02d.png" % ln["line"]))
        t += len(x) / SR + pause

    a = np.concatenate(track)
    peak = float(np.max(np.abs(a))) + 1e-9
    if peak > 0.85:
        a = a * (0.85 / peak)
    wav = os.path.join(out, "dialogue.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.clip(a * 32767.0, -32768, 32767).astype(np.int16).tobytes())

    lines = []
    for ln in meta["lines"]:
        lines.append("file '%s'" % os.path.abspath(os.path.join(cards, "d%02d.png" % ln["line"])))
        lines.append("duration %.3f" % (ln["dur"] + meta["emo"][ln["emo"]]["pause"] / 1000.0))
    lines.append(lines[-2])
    open(os.path.join(out, "list.txt"), "w").write("\n".join(lines) + "\n")

    print("pista %.2fs · %s" % (t, wav))
    print("ffmpeg -y -f concat -safe 0 -i %s/list.txt -i %s -vf fps=30,format=yuv420p "
          "-c:v libx264 -preset veryfast -crf 20 -c:a aac -b:a 192k -shortest out/dlg.mp4"
          % (out, wav))


if __name__ == "__main__":
    main()
