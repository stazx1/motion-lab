#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MALFUFA · الصوت النهائي لمشهد الشخصيات.

يجمع:
  - الحوار على توقيته بالضبط (من timing.json)
  - مؤثرات اللكم والهواء (مركّبة رقميًا، بلا ملفات خارجية)
  - نبرة غرفة خفيفة تمنع الإحساس بالفراغ

  python3 tools/stick_audio.py audio/dlg_edge hf/stick/beats.json audio/stick_mix.wav
"""
import json
import math
import os
import sys
import wave

import numpy as np

SR = 48000


def read(path):
    with wave.open(path) as w:
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32768.0
    if sr != SR and len(x) > 1:
        n = int(round(len(x) * SR / sr))
        x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)
    return x


def env(n, a=0.004, d=0.06):
    """هجوم/انحدار بسيط بالثواني."""
    t = np.arange(n) / SR
    atk = np.clip(t / max(a, 1e-6), 0, 1)
    rel = np.clip((n / SR - t) / max(d, 1e-6), 0, 1)
    return atk * rel


def punch(rng):
    """لكمة: طرقة منخفضة + ضربة نويز قصيرة."""
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    thump = np.sin(2 * np.pi * (92 * np.exp(-9 * t) + 44) * t) * np.exp(-16 * t)
    click = rng.standard_normal(n) * np.exp(-110 * t) * 0.55
    body = rng.standard_normal(n) * np.exp(-26 * t) * 0.22
    return (thump * 0.95 + click + body) * env(n, 0.001, 0.04)


def whoosh(rng):
    """هواء قبل اللكمة: نويز بمرشّح متحرك (يُحاكى بتراكب نغمات)."""
    n = int(0.26 * SR)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    # مرشّح تمرير نطاقي رخيص: طرح متوسط متحرك
    k = 24
    kern = np.ones(k) / k
    smooth = np.convolve(noise, kern, mode="same")
    band = noise - smooth
    f = 500 + 2600 * (t / t[-1]) ** 2
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25
    return (band * 0.7 + tone) * env(n, 0.05, 0.09) * 0.55


def room_tone(n, rng):
    """نبرة غرفة منخفضة جدًا تحت كل شيء."""
    x = rng.standard_normal(n) * 0.006
    k = 400
    kern = np.ones(k) / k
    return np.convolve(x, kern, mode="same")


def place(track, x, at):
    i = int(round(at * SR))
    end = min(len(track), i + len(x))
    if end > i:
        track[i:end] += x[: end - i]


def main():
    audio_dir = sys.argv[1] if len(sys.argv) > 1 else "audio/dlg_edge"
    beats_path = sys.argv[2] if len(sys.argv) > 2 else "hf/stick/beats.json"
    out = sys.argv[3] if len(sys.argv) > 3 else "audio/stick_mix.wav"

    meta = json.load(open(os.path.join(audio_dir, "timing.json"), encoding="utf-8"))
    beats = json.load(open(beats_path, encoding="utf-8"))
    total = float(beats.get("total") or meta["total"]) + 0.25
    n = int(total * SR)

    rng = np.random.default_rng(7)          # حتمي: نفس البايتات كل مرة
    track = room_tone(n, rng) * 0.5

    # ---------------------------------------------------------- الحوار
    placed = 0
    for ln in meta["lines"]:
        p = os.path.join(audio_dir, "l%d.wav" % ln["line"])
        if not os.path.exists(p):
            print("  تحذير: %s غير موجود — يُتجاهل" % p)
            continue
        x = read(p)
        # كل شخصية لها مستوى ثابت: ميكس صوت بسيط
        gain = {"A": 1.00, "B": 0.94, "C": 0.90, "D": 0.96, "N": 1.00}.get(ln["who"], 0.95)
        place(track, x * gain, ln["start"])
        placed += 1
        print("  l%-2d %-2s %6.3f  %.2fs" % (ln["line"], ln["who"], ln["start"], len(x) / SR))

    # ---------------------------------------------------------- المؤثرات
    for name in ("punch1", "punch2"):
        at = beats.get(name)
        if at is None:
            continue
        place(track, whoosh(rng), at - 0.20)
        place(track, punch(rng) * 0.85, at + 0.012)
        print("  %s  %.3f  (لكمة + هواء)" % (name, at))

    # ---------------------------------------------------------- الماستر
    # حماية الذروة + تطبيع إلى −1.5 dBFS
    peak = float(np.max(np.abs(track))) + 1e-9
    track = np.tanh(track * (1.15 / max(peak, 0.9))) * 0.84
    peak = float(np.max(np.abs(track))) + 1e-9
    track *= 10 ** (-1.5 / 20) / peak

    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.clip(track * 32767.0, -32768, 32767).astype("<i2").tobytes())

    print("\n%s  %.2fs  %.0f كيلو  (%d سطر · %d مؤثر)"
          % (out, len(track) / SR, os.path.getsize(out) / 1024, placed,
             sum(1 for k in ("punch1", "punch2") if k in beats)))


if __name__ == "__main__":
    main()
