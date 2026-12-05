#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MALFUFA · 30s cinematic score  (original, synthesized from scratch)

  python3 tools/score.py audio/score.wav

Maqam Nahawand on D (D E F G A Bb C) -> warm, Arab, no microtones (stays in tune).
Parts: sub drone, string pad, oud plucks, ney, frame drum, cymbal shimmer,
whooshes, bass impacts, oil-drop foley, riser, convolution reverb.

Timeline is locked to hf/film.html:
  0.35 reveal | 5.05/6.50/7.95/9.40 match cuts | 11.0 low angle
  14.35 cut | 17.75 -> brand | 18.15 cards | 24.2 logo | 27.5 url | 30.0 end
"""
import os
import sys
import wave

import numpy as np

SR = 48000
DUR = 30.0
N = int(round(SR * DUR))
rng = np.random.default_rng(20261205)

# ---------------------------------------------------------------- helpers

def sec(x):
    return int(round(x * SR))

def empty():
    return np.zeros(N, dtype=np.float64)

def add(bus, sig, t0, pan=0.0, gain=1.0):
    """mix a mono signal into a stereo bus at t0 seconds"""
    i0 = sec(t0)
    if i0 >= N or i0 + len(sig) <= 0:
        return
    if i0 < 0:
        sig = sig[-i0:]
        i0 = 0
    n = min(len(sig), N - i0)
    s = sig[:n] * gain
    # constant-power pan, pan in [-1,1]
    th = (pan + 1.0) * np.pi / 4.0
    bus[0][i0:i0 + n] += s * np.cos(th)
    bus[1][i0:i0 + n] += s * np.sin(th)

def bp(x, lo, hi, order=2.0):
    """zero-phase band-pass via FFT magnitude mask"""
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    f = np.maximum(f, 1e-6)
    m = 1.0 / (1.0 + (lo / f) ** (2 * order))
    m *= 1.0 / (1.0 + (f / hi) ** (2 * order))
    return np.fft.irfft(X * m, n)

def lp(x, hi, order=2.0):
    n = len(x)
    X = np.fft.rfft(x)
    f = np.maximum(np.fft.rfftfreq(n, 1.0 / SR), 1e-6)
    m = 1.0 / (1.0 + (f / hi) ** (2 * order))
    return np.fft.irfft(X * m, n)

def hp(x, lo, order=2.0):
    n = len(x)
    X = np.fft.rfft(x)
    f = np.maximum(np.fft.rfftfreq(n, 1.0 / SR), 1e-6)
    m = 1.0 / (1.0 + (lo / f) ** (2 * order))
    return np.fft.irfft(X * m, n)

def noise(n):
    return rng.normal(0.0, 1.0, n)

# ---------------------------------------------------------------- voices

def pad(freq, dur, att=1.4, rel=1.8, harm=7, bright=1.0):
    n = sec(dur + rel)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for h in range(1, harm + 1):
        f0 = freq * h
        if f0 > 9000:
            continue
        amp = (1.0 / h ** 1.25) * (bright if h <= 3 else bright ** 2)
        for det in (-0.0016, 0.0, 0.0019):
            f = f0 * (1.0 + det)
            ph = rng.random() * 6.283185
            vib = 1.0 + 0.0022 * np.sin(2 * np.pi * 0.21 * t + ph)
            sig += amp * np.sin(2 * np.pi * f * t * vib + ph)
    env = np.ones(n)
    a = max(sec(att), 16)
    r = max(sec(rel), 16)
    env[:a] = np.linspace(0.0, 1.0, a) ** 1.7
    env[-r:] *= np.linspace(1.0, 0.0, r) ** 1.5
    return sig * env / (harm * 3.0)

def pluck(freq, dur=2.4, damp=1.15):
    """oud-like plucked string: inharmonic-ish harmonic stack, fast top decay"""
    n = sec(dur)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for h in range(1, 13):
        f = freq * h * (1.0 + 0.0004 * h * h)
        if f > 14000:
            break
        sig += (1.0 / h ** 1.1) * np.exp(-t * (2.0 + 1.7 * h)) * \
               np.sin(2 * np.pi * f * t + rng.random() * 6.283)
    body = sig * np.exp(-t * 0.9)
    click = bp(noise(n), 1800, 7000) * np.exp(-t * 150) * 0.30
    return body + click

def ney(freq, dur, breath=0.055):
    """breathy end-blown flute"""
    n = sec(dur)
    t = np.arange(n) / SR
    vib = 1.0 + 0.006 * np.sin(2 * np.pi * 4.6 * t) * np.clip(t / 0.6, 0, 1)
    ph = 2 * np.pi * np.cumsum(freq * vib) / SR
    tone = np.sin(ph) + 0.30 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)
    air = bp(noise(n), freq * 0.9, freq * 4.5) * breath * 6.0
    env = np.ones(n)
    a, r = sec(0.45), sec(0.7)
    env[:a] = np.linspace(0, 1, a) ** 1.4
    env[-r:] *= np.linspace(1, 0, r) ** 1.2
    trem = 1.0 + 0.10 * np.sin(2 * np.pi * 5.2 * t)
    return (tone + air) * env * trem

def drum_doum(dur=0.55):
    n = sec(dur)
    t = np.arange(n) / SR
    f = np.geomspace(150, 62, n)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t * 9.0)
    skin = bp(noise(n), 120, 900) * np.exp(-t * 40) * 0.35
    return body + skin

def drum_tak(dur=0.16):
    n = sec(dur)
    t = np.arange(n) / SR
    return bp(noise(n), 1400, 6500) * np.exp(-t * 55) * 0.55 + \
           np.sin(2 * np.pi * 420 * t) * np.exp(-t * 70) * 0.20

def shaker(dur=0.12):
    n = sec(dur)
    t = np.arange(n) / SR
    return bp(noise(n), 5000, 13000) * np.exp(-t * 48) * 0.30

def shimmer(dur=2.6, decay=2.0):
    n = sec(dur)
    t = np.arange(n) / SR
    x = noise(n)
    y = bp(x, 4200, 15000) * np.exp(-t * decay) * 0.55
    y += bp(x, 2300, 7500) * np.exp(-t * decay * 1.5) * 0.35
    return y

def whoosh(dur=0.72):
    n = sec(dur)
    u = np.linspace(0, 1, n)
    x = noise(n)
    a = bp(x, 180, 900)
    b = bp(x, 700, 2800)
    c = bp(x, 2200, 7000)
    y = a * (1 - u) ** 2 + b * (2 * u * (1 - u)) * 1.4 + c * u ** 2
    env = np.hanning(n) ** 1.2
    return y * env

def riser(dur=1.9):
    n = sec(dur)
    u = np.linspace(0, 1, n)
    x = noise(n)
    a = bp(x, 250, 1100)
    b = bp(x, 1100, 5200)
    y = (a * (1 - u) + b * u * 1.2)
    y *= u ** 2.4
    # rising tone underneath
    f = np.geomspace(180, 720, n)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return y + 0.12 * np.sin(ph) * u ** 2

def boom(dur=3.0):
    n = sec(dur)
    t = np.arange(n) / SR
    f = np.geomspace(78, 27, n)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t * 1.5)
    sub = np.sin(2 * np.pi * 31.0 * t) * np.exp(-t * 0.8) * 0.55
    air = bp(noise(n), 90, 1100) * np.exp(-t * 7.0) * 0.45
    return body + sub + air

def oil_drop(f0=1500.0, f1=430.0, dur=0.30):
    n = sec(dur)
    t = np.arange(n) / SR
    u = t / dur
    f = f0 * (f1 / f0) ** u
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.exp(-t * 17.0)
    return (np.sin(ph) * env + bp(noise(n), 900, 6000) * np.exp(-t * 190) * 0.18)

def bell(freq, dur=2.2):
    n = sec(dur)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for r, g in ((1.0, 1.0), (2.01, 0.5), (3.02, 0.28), (4.7, 0.14)):
        y += g * np.sin(2 * np.pi * freq * r * t) * np.exp(-t * (2.0 + r))
    return y

# ---------------------------------------------------------------- harmony

def hz(name):
    base = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
    n = name[0].upper()
    i = 1
    acc = 0
    while i < len(name) and name[i] in '#b':
        acc += 1 if name[i] == '#' else -1
        i += 1
    octv = int(name[i:])
    midi = 12 * (octv + 1) + base[n] + acc
    return 440.0 * 2 ** ((midi - 69) / 12.0)

MUSIC = (empty(), empty())
SFX = (empty(), empty())

# ---- sub drone / low bed ------------------------------------------------
t30 = np.arange(N) / SR
bed_env = np.interp(t30, [0, 2.2, 10.8, 11.3, 17.6, 18.4, 23.4, 24.6, 30.0],
                    [0, 0.85, 1.0, 0.70, 1.0, 0.55, 1.15, 0.95, 0.0])
bed = (np.sin(2 * np.pi * hz('D1') * t30) * 0.55 +
       np.sin(2 * np.pi * hz('D2') * t30 + 1.2) * 0.35 +
       np.sin(2 * np.pi * hz('A2') * t30 + 2.4) * 0.12)
bed *= bed_env * 0.30
add(MUSIC, bed, 0.0, pan=0.0, gain=0.50)

# ---- string pad chord plan ---------------------------------------------
PADS = [
    (0.20, 5.10, ['D2', 'A2', 'D3', 'F3'], 0.20, 2.0),
    (4.55, 3.40, ['D2', 'F3', 'A3', 'D4'], 0.26, 1.4),
    (7.70, 3.60, ['Bb2', 'F3', 'Bb3', 'D4'], 0.28, 1.4),
    (10.60, 4.00, ['D3', 'F3', 'A3', 'D4'], 0.30, 1.1),
    (13.90, 2.60, ['G2', 'D3', 'G3', 'Bb3'], 0.30, 1.1),
    (16.20, 2.10, ['A2', 'C#3', 'E3', 'A3'], 0.34, 0.9),
    (18.00, 3.30, ['Bb2', 'F3', 'A3', 'D4'], 0.26, 1.2),
    (20.70, 3.60, ['F2', 'C3', 'F3', 'A3'], 0.27, 1.2),
    (23.70, 6.20, ['D2', 'A2', 'D3', 'F3', 'A3'], 0.30, 0.7),
]
for t0, d, notes, g, att in PADS:
    for k, nm in enumerate(notes):
        p = -0.55 + 1.10 * (k / max(len(notes) - 1, 1))
        add(MUSIC, pad(hz(nm), d, att=att, harm=6 if hz(nm) > 200 else 7),
            t0, pan=p, gain=g / len(notes))

# ---- ney (lead, 2 phrases) ---------------------------------------------
add(MUSIC, ney(hz('D4'), 2.4), 1.10, pan=0.12, gain=0.16)
add(MUSIC, ney(hz('F4'), 2.0), 2.90, pan=-0.10, gain=0.13)
add(MUSIC, ney(hz('A3'), 1.6), 5.30, pan=0.18, gain=0.10)
add(MUSIC, ney(hz('C4'), 1.5), 11.55, pan=-0.14, gain=0.12)
add(MUSIC, ney(hz('D4'), 2.2), 13.30, pan=0.12, gain=0.13)
add(MUSIC, ney(hz('A4'), 1.5), 15.60, pan=-0.10, gain=0.10)
add(MUSIC, ney(hz('D4'), 2.4), 24.90, pan=0.10, gain=0.15)
add(MUSIC, ney(hz('A4'), 2.0), 27.05, pan=-0.08, gain=0.11)

# ---- oud arpeggios -----------------------------------------------------
grid = 60.0 / 93.0 / 2.0  # 8th notes at 93 bpm ~ .3226s
ARPS = [
    (5.05, 11.00, ['D4', 'F4', 'A4', 'D5', 'A4', 'F4', 'G4', 'F4']),
    (11.00, 18.00, ['D4', 'A3', 'F4', 'A4', 'C5', 'A4', 'F4', 'D4']),
    (18.15, 23.60, ['Bb3', 'D4', 'F4', 'A4', 'D5', 'A4', 'F4', 'D4']),
    (24.25, 29.60, ['D4', 'F4', 'A4', 'D5', 'F5', 'A5', 'F5', 'D5']),
]
for t0, t1, seq in ARPS:
    i = 0
    tt = t0
    while tt < t1 - 0.05:
        nm = seq[i % len(seq)]
        g = 0.105 if 18.1 < tt < 24.2 else 0.125
        if tt > 24.2:
            g = 0.10
        add(MUSIC, pluck(hz(nm), 2.0), tt, pan=(-0.4 if i % 2 else 0.4), gain=g)
        tt += grid
        i += 1

# ---- percussion --------------------------------------------------------
def beat(t0, t1, step, pattern, gain=1.0):
    i = 0
    tt = t0
    while tt < t1 - 0.02:
        p = pattern[i % len(pattern)]
        if p == 'D':
            add(SFX, drum_doum(), tt, pan=0.0, gain=0.42 * gain)
        elif p == 'T':
            add(SFX, drum_tak(), tt, pan=0.22, gain=0.55 * gain)
        elif p == 'k':
            add(SFX, drum_tak(0.12), tt, pan=-0.22, gain=0.30 * gain)
        elif p == 's':
            add(SFX, shaker(), tt, pan=0.35, gain=0.9 * gain)
        tt += step
        i += 1

beat(5.05, 10.95, grid, ['D', '.', 'T', 'T', 'k', '.', 'T', 'k'], 0.85)
beat(11.00, 17.60, grid, ['D', 'k', 'T', 'k', 'D', '.', 'T', 's'], 1.0)
beat(18.60, 23.40, grid * 2, ['s', '.', 's', '.'], 0.45)
beat(22.90, 24.10, grid * 0.5, ['k'], 1.0)
beat(24.20, 30.00, grid, ['D', '.', '.', 'k', '.', 'T', '.', 'k'], 0.55)

# ---- transitions / SFX -------------------------------------------------
add(SFX, boom(3.2), 0.28, pan=0.0, gain=0.55)
for tt in (5.05, 6.50, 7.95, 9.40):
    add(SFX, whoosh(0.70), tt - 0.26, pan=0.10, gain=0.30)
add(SFX, whoosh(0.95), 10.72, pan=-0.15, gain=0.42)
add(SFX, boom(2.2), 10.98, pan=0.0, gain=0.42)
add(SFX, whoosh(0.62), 14.20, pan=0.20, gain=0.34)
add(SFX, whoosh(0.90), 17.52, pan=-0.10, gain=0.40)
add(SFX, shimmer(2.8, 1.7), 17.95, pan=0.0, gain=0.30)
add(SFX, shimmer(2.0, 2.4), 20.40, pan=-0.25, gain=0.20)
add(SFX, riser(2.05), 22.15, pan=0.0, gain=0.34)
add(SFX, boom(3.4), 24.18, pan=0.0, gain=0.85)
add(SFX, shimmer(3.0, 1.5), 24.20, pan=0.0, gain=0.34)
add(SFX, bell(hz('D6'), 2.2), 26.85, pan=0.15, gain=0.13)
add(SFX, bell(hz('A5'), 2.0), 27.45, pan=-0.10, gain=0.11)
add(SFX, shimmer(2.6, 2.0), 28.60, pan=0.0, gain=0.16)

# ---- oil-drop foley ----------------------------------------------------
for tt in (1.55, 2.05, 2.55, 3.15, 3.70, 4.25):
    add(SFX, oil_drop(rng.uniform(1250, 1750), rng.uniform(380, 520)), tt,
        pan=rng.uniform(-0.55, 0.55), gain=0.16)
for tt in (11.45, 11.90, 12.35, 12.90, 13.45, 14.05, 15.10, 15.70, 16.35, 17.05):
    add(SFX, oil_drop(rng.uniform(1150, 1800), rng.uniform(360, 520)), tt,
        pan=rng.uniform(-0.6, 0.6), gain=0.14)

# ---------------------------------------------------------------- reverb
def reverb(x, wet=0.16, dur=1.6, damp=5200):
    n = len(x)
    m = sec(dur)
    t = np.arange(m) / SR
    ir = rng.normal(0, 1, m) * np.exp(-t * (3.2 / dur))
    ir = lp(ir, damp)
    ir[:sec(0.012)] = 0.0
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    L = 1 << int(np.ceil(np.log2(n + m)))
    y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)[:n]
    return x * (1.0 - wet) + y * wet * 2.2

for ch in range(2):
    MUSIC[ch][:] = reverb(MUSIC[ch], wet=0.20, dur=1.8)
    SFX[ch][:] = reverb(SFX[ch], wet=0.13, dur=1.1)

# ---------------------------------------------------------------- master
mixL = MUSIC[0] * 1.00 + SFX[0] * 0.95
mixR = MUSIC[1] * 1.00 + SFX[1] * 0.95

# gentle glue: soft-knee saturation + high-pass + air shelf
def master(x):
    x = hp(x, 26.0, order=2.0)
    x = lp(x, 17000.0, order=1.0)
    x = x / (np.max(np.abs(x)) + 1e-9)
    x = np.tanh(x * 1.55) / np.tanh(1.55)
    return x

mixL, mixR = master(mixL), master(mixR)

# fade the last 0.35s so the file ends clean at exactly 30.000
f = sec(0.35)
ramp = np.linspace(1.0, 0.0, f) ** 1.6
mixL[-f:] *= ramp
mixR[-f:] *= ramp

peak = max(np.max(np.abs(mixL)), np.max(np.abs(mixR))) + 1e-9
gain = 0.89 / peak
mixL *= gain
mixR *= gain

rms = np.sqrt(np.mean((mixL ** 2 + mixR ** 2) / 2.0))
print("peak %.3f  rms %.4f  (%.1f dBFS rms)" % (0.89, rms, 20 * np.log10(rms + 1e-12)))
print("duracion %.4f s  muestras %d" % (N / SR, N))

out = sys.argv[1] if len(sys.argv) > 1 else "audio/score.wav"
os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
pcm = np.empty((N, 2), dtype=np.int16)
pcm[:, 0] = np.clip(mixL * 32767.0, -32768, 32767).astype(np.int16)
pcm[:, 1] = np.clip(mixR * 32767.0, -32768, 32767).astype(np.int16)
with wave.open(out, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("wav:", out, os.path.getsize(out) // 1024, "KB")
