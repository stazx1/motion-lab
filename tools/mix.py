#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MALFUFA · mezcla final: video mudo + score original + voz en off arabe.

  python3 tools/mix.py out/film.mp4 audio/score.wav audio/vo out/MALFUFA_30s.mp4

- coloca cada frase en su segundo exacto del spot
- ducking suave de la musica bajo la voz (sidechain por envolvente)
- de-esser + high-pass + compresion ligera en la voz
- limiter final y mux a AAC sin re-renderizar el video
"""
import os
import subprocess
import sys
import wave

import numpy as np

SR = 48000
DUR = 30.0
N = int(SR * DUR)

# frase -> segundo de entrada (alineado con hf/film.html)
CUES = [
    ("l1.wav", 1.10),
    ("l2.wav", 5.75),
    ("l3.wav", 13.60),
    ("l4.wav", 18.60),
    ("l5.wav", 24.75),
]


def read_wav(path):
    with wave.open(path, "rb") as w:
        n = w.getnframes()
        ch = w.getnchannels()
        sw = w.getsampwidth()
        sr = w.getframerate()
        raw = w.readframes(n)
    if sw == 2:
        a = np.frombuffer(raw, dtype=np.int16) / 32768.0
    elif sw == 4:
        a = np.frombuffer(raw, dtype=np.int32) / 2147483648.0
    else:
        a = np.frombuffer(raw, dtype=np.uint8).astype(np.float64) / 128.0 - 1.0
    a = a.reshape(-1, ch) if ch > 1 else a.reshape(-1, 1)
    a = a.astype(np.float64)
    if ch == 1:
        a = np.repeat(a, 2, axis=1)
    if sr != SR:
        n2 = int(round(len(a) * SR / sr))
        idx = np.linspace(0, len(a) - 1, n2)
        a = np.stack([np.interp(idx, np.arange(len(a)), a[:, c]) for c in range(a.shape[1])], axis=1)
    return a


def smooth(x, ms):
    k = max(int(SR * ms / 1000.0), 1)
    box = np.ones(k) / k
    return np.convolve(x, box, mode="same")


def env_of(x):
    return smooth(np.abs(x), 45)


def place(dst, sig, t0):
    i0 = int(round(t0 * SR))
    if i0 >= len(dst):
        return
    n = min(len(sig), len(dst) - i0)
    dst[i0:i0 + n] += sig[:n]


def main():
    video = sys.argv[1] if len(sys.argv) > 1 else "out/film.mp4"
    score_path = sys.argv[2] if len(sys.argv) > 2 else "audio/score.wav"
    vo_dir = sys.argv[3] if len(sys.argv) > 3 else "audio/vo"
    out = sys.argv[4] if len(sys.argv) > 4 else "out/MALFUFA_30s.mp4"

    music = read_wav(score_path)
    if len(music) < N:
        music = np.pad(music, ((0, N - len(music)), (0, 0)))
    music = music[:N]

    vo = np.zeros((N, 2))
    report = []
    for name, t0 in CUES:
        p = os.path.join(vo_dir, name)
        if not os.path.exists(p):
            print("FALTA", p)
            continue
        x = read_wav(p)
        # normalize each line to the same perceived level
        rms = np.sqrt(np.mean(x ** 2)) + 1e-9
        x = x * (10 ** (-15.5 / 20.0) / rms)
        x = np.clip(x, -1.0, 1.0)
        place(vo, x, t0)
        report.append((name, t0, t0 + len(x) / SR))

    # ---- voz: high-pass + suavizado de sibilancias + compresion ligera ----
    def hp(x, f0):
        X = np.fft.rfft(x)
        f = np.maximum(np.fft.rfftfreq(len(x), 1 / SR), 1e-6)
        m = 1.0 / (1.0 + (f0 / f) ** 4)
        return np.fft.irfft(X * m, len(x))

    def band(x, lo, hi):
        X = np.fft.rfft(x)
        f = np.maximum(np.fft.rfftfreq(len(x), 1 / SR), 1e-6)
        m = 1.0 / (1.0 + (lo / f) ** 4) * 1.0 / (1.0 + (f / hi) ** 4)
        return np.fft.irfft(X * m, len(x))

    voice = np.zeros_like(vo)
    for c in range(2):
        v = hp(vo[:, c], 95.0)
        sib = band(v, 5200, 11000) * 0.55
        v = v - sib
        e = env_of(v)
        thr = 0.055
        g = np.where(e > thr, (thr + (e - thr) * 0.42) / np.maximum(e, 1e-9), 1.0)
        v = v * smooth(g, 12)
        voice[:, c] = v

    # pequena reverb de sala para que la voz no suene "pegada"
    def reverb(x, wet=0.10, dur=0.55):
        m = int(SR * dur)
        t = np.arange(m) / SR
        ir = np.random.default_rng(3).normal(0, 1, m) * np.exp(-t * 9.0)
        ir = band(ir, 200, 6000)
        ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
        L = 1 << int(np.ceil(np.log2(len(x) + m)))
        y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)[:len(x)]
        return x * (1 - wet) + y * wet * 2.0

    for c in range(2):
        voice[:, c] = reverb(voice[:, c])

    # ---- ducking: la musica baja mientras habla la voz ----
    ve = env_of(voice[:, 0] + voice[:, 1])
    ref = np.percentile(ve[ve > 1e-4], 92) + 1e-9
    ve = np.clip(ve / ref, 0, 1)
    duck = 1.0 - 0.74 * smooth(ve, 300)
    duck = np.clip(duck, 0.22, 1.0)
    music_d = music * duck[:, None]
    music_d *= 0.86

    mix = music_d + voice
    # limiter suave
    peak = np.max(np.abs(mix)) + 1e-9
    if peak > 0.97:
        mix = np.tanh(mix / peak * 1.25) * 0.97
    f = int(SR * 0.30)
    ramp = np.linspace(1, 0, f) ** 1.5
    mix[-f:] *= ramp[:, None]

    tmp = "/data/data/com.opencode.android/cache/tmp/opencode/_mix.wav"
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    pcm = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(tmp, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    print("colocacion de la voz:")
    for name, a, b in report:
        print("  %-7s %5.2f -> %5.2f  (%.2fs)" % (name, a, b, b - a))
    print("ducking: musica entre %.0f%% y 100%%" % (duck.min() * 100))

    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-i", tmp,
           "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
           "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
           "-movflags", "+faststart", "-shortest", out]
    print(" ".join(cmd))
    try:
        subprocess.run(cmd, check=True)
    except PermissionError:
        print("ffmpeg no se puede lanzar desde python; corre el comando de arriba")
    print("OK ->", out, os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    main()
