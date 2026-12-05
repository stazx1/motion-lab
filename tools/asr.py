#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MALFUFA · control de calidad de la voz: transcribe lo generado y lo compara
con el guion. Sirve para detectar alucinaciones/balbuceo del TTS sin escucharlo.

  python3 tools/asr.py
"""
import difflib
import glob
import os

from faster_whisper import WhisperModel

ESPERADO = {
    "l1": "مو كل شيء صغير يعني إن حكايته بسيطة",
    "l2": "وراء كل لفة حكاية ذوق وصبر وتفاصيل ما تنشاف لكن تنذاق",
    "l3": "لين تجي اللحظة اللي تخليك تنسى كل شيء حولك",
    "l4": "هنا الطعم مو مجرد طعم هنا تبدأ حكاية ملفوفة",
    "l5": "ملفوفة كل لفة لها حكاية",
}


def norm(t):
    keep = "".join(c for c in t if "\u0600" <= c <= "\u06ff" or c == " ")
    return " ".join(keep.split())


def main():
    model = WhisperModel("small", device="cpu", compute_type="int8")
    total = []
    vo_dir = os.environ.get("VO_DIR", "audio/vo")
    for p in sorted(glob.glob(os.path.join(vo_dir, "l*.wav"))):
        key = os.path.basename(p)[:2]
        segs, _ = model.transcribe(p, language="ar", beam_size=5)
        text = " ".join(s.text.strip() for s in segs)
        got, exp = norm(text), norm(ESPERADO.get(key, ""))
        ratio = difflib.SequenceMatcher(None, got, exp).ratio()
        print(f"{key}  sim={ratio*100:5.1f}%")
        print(f"    guion : {exp}")
        print(f"    oido  : {got}")
        total.append(ratio)
    print("\nmedia %.1f%%" % (100 * sum(total) / max(len(total), 1)))
    if min(total) < 0.55:
        print("AVISO: alguna frase no coincide con el guion")


if __name__ == "__main__":
    main()
