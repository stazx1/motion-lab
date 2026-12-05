#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MALFUFA · Arabic voice-over generator (white dialect, warm/confident).

Same engine family Voicebox uses: Chatterbox Multilingual (MIT), lang id "ar".
Falls back to MMS-TTS-ara (VITS) if Chatterbox cannot install/run.

  python3 tools/vo.py

Writes audio/vo/l1.wav … l5.wav (one file per sentence, so the edit can be timed)
and audio/vo/vo_full.wav (sentences concatenated with the exact gaps of the spot).
"""
import os
import sys
import time

import numpy as np

SR_OUT = 48000

# one line per beat of the 30s cut (each synthesized separately for timing)
LINES = [
    "هناك نكهات تحمل معها حكاية.",       # 1 · 1.15s
    "وتفاصيل تصنع فرقاً.",               # 2 · 6.05s
    "من أصالة المذاق إلى جمال التقديم.",  # 3 · 11.55s
    "كل لقمة لها حكاية.",                # 4 · 16.10s
    "ملفوفة. لأن التفاصيل تصنع الفرق.",   # 5 · 24.55s
]

OUT = "audio/vo"


def save(path, samples, sr):
    """write 16-bit mono wav, resampled to SR_OUT by linear interpolation"""
    x = np.asarray(samples, dtype=np.float64).reshape(-1)
    peak = np.max(np.abs(x)) + 1e-9
    if peak > 1.0:
        x = x / peak
    if sr != SR_OUT and len(x) > 1:
        n = int(round(len(x) * SR_OUT / sr))
        xi = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)
        x = xi
    import wave
    pcm = np.clip(x * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR_OUT)
        w.writeframes(pcm.tobytes())
    print("  ->", path, "%.2fs" % (len(pcm) / SR_OUT))


def try_chatterbox():
    import torch
    print("chatterbox · torch", torch.__version__)
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    import torchaudio as ta

    model = None
    for kw in ({"t3_model": "v3"}, {}):
        try:
            model = ChatterboxMultilingualTTS.from_pretrained(device="cpu", **kw)
            print("  cargado con", kw or "default checkpoint")
            break
        except Exception as e:  # noqa: BLE001
            print("  no se pudo cargar con", kw, "->", repr(e)[:160])
    if model is None:
        raise RuntimeError("chatterbox no arranco")

    for i, text in enumerate(LINES, 1):
        t0 = time.time()
        kwargs = dict(language_id="ar")
        # lower exaggeration + low cfg = calm, deliberate, "confident narrator"
        try:
            wav = model.generate(text, exaggeration=0.35, cfg_weight=0.40, **kwargs)
        except TypeError:
            wav = model.generate(text, **kwargs)
        x = wav.detach().cpu().numpy().reshape(-1) if hasattr(wav, "detach") else np.asarray(wav).reshape(-1)
        print("  l%d  %.1fs audio en %.1fs" % (i, len(x) / model.sr, time.time() - t0))
        save("%s/l%d.wav" % (OUT, i), x, model.sr)


def try_mms():
    print("fallback · facebook/mms-tts-ara")
    import torch
    from transformers import VitsModel, AutoTokenizer

    tok = AutoTokenizer.from_pretrained("facebook/mms-tts-ara")
    mdl = VitsModel.from_pretrained("facebook/mms-tts-ara")
    mdl.eval()
    sr = mdl.config.sampling_rate
    for i, text in enumerate(LINES, 1):
        with torch.no_grad():
            ids = tok(text, return_tensors="pt").input_ids
            wav = mdl(ids).waveform[0].numpy()
        print("  l%d %.1fs" % (i, len(wav) / sr))
        save("%s/l%d.wav" % (OUT, i), wav, sr)


def main():
    os.makedirs(OUT, exist_ok=True)
    for fn in (try_chatterbox, try_mms):
        try:
            fn()
            return 0
        except Exception as e:  # noqa: BLE001
            print("FALLO en", fn.__name__, "->", repr(e)[:300])
    return 1


if __name__ == "__main__":
    sys.exit(main())
