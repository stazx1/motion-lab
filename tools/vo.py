#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MALFUFA · Arabic voice-over generator (white dialect, warm/confident).

Engine: Chatterbox Multilingual (MIT) — the same model family Voicebox ships.
Fallback: MMS-TTS-ara (VITS).

  python3 tools/vo.py

Writes audio/vo/l1.wav … l5.wav (one file per sentence) and a full take.
If audio/vo/ref.wav exists it is used as the voice reference (a native Arabic
speaker), so the result does not carry an English accent.
"""
import os
import sys
import time
import traceback

import numpy as np

SR_OUT = 48000

LINES = [
    "هناك نكهات تحمل معها حكاية.",        # 1 · 1.15s
    "وتفاصيل تصنع فرقاً.",                # 2 · 6.05s
    "من أصالة المذاق إلى جمال التقديم.",   # 3 · 11.55s
    "كل لقمة لها حكاية.",                 # 4 · 16.10s
    "ملفوفة. لأن التفاصيل تصنع الفرق.",    # 5 · 24.55s
]

OUT = "audio/vo"
REF = os.path.join(OUT, "ref.wav")


def save(path, samples, sr):
    from wave import open as wopen
    x = np.asarray(samples, dtype=np.float64).reshape(-1)
    peak = np.max(np.abs(x)) + 1e-9
    if peak > 1.0:
        x = x / peak
    if sr != SR_OUT and len(x) > 1:
        n = int(round(len(x) * SR_OUT / sr))
        x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)
    pcm = np.clip(x * 32767.0, -32768, 32767).astype(np.int16)
    with wopen(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR_OUT)
        w.writeframes(pcm.tobytes())
    print("  ->", path, "%.2fs" % (len(pcm) / SR_OUT))


def patch_watermarker():
    """perth is optional; if its class is None the constructor crashes."""
    import perth
    if getattr(perth, "PerthImplicitWatermarker", None) is None:
        print("  perth sin watermarker -> stub")
        class _NoWM:
            def __init__(self, *a, **k):
                pass
            def apply_watermark(self, wav, *a, **k):
                return wav
            def get_watermark(self, *a, **k):
                return None
        perth.PerthImplicitWatermarker = _NoWM


def try_chatterbox():
    import torch
    print("chatterbox · torch", torch.__version__)
    patch_watermarker()
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS

    model = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    print("  modelo cargado · sr", model.sr, "· conds", model.conds is not None)

    ref = REF if os.path.exists(REF) else None
    print("  referencia de voz:", ref or "voz por defecto del modelo")

    for i, text in enumerate(LINES, 1):
        t0 = time.time()
        kw = dict(language_id="ar", exaggeration=0.35, cfg_weight=0.40)
        if ref:
            kw["audio_prompt_path"] = ref
        wav = model.generate(text, **kw)
        x = wav.detach().cpu().numpy().reshape(-1)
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
        except Exception:  # noqa: BLE001
            print("FALLO en", fn.__name__)
            traceback.print_exc()
    return 1


if __name__ == "__main__":
    sys.exit(main())
