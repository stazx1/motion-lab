#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MALFUFA · audicion de voces arabes gratuitas (Edge TTS = mismos modelos que Azure).

  python3 tools/audition.py

Genera una frase identica en cada voz, para comparar de oido antes de elegir.
Salida: audio/audition/v1..v7.wav (48k mono) listos para concatenar.
"""
import asyncio
import os

import edge_tts

OUT = "audio/audition"
TEXT = "وراء كل لفّة... حكاية ذوق، وصبر، وتفاصيل ما تنشاف... لكن تنذاق."

# (archivo, voz, etiqueta)
VOICES = [
    ("v1", "ar-AE-FatimaNeural", "الخليجي الإماراتي · فاطمة"),
    ("v2", "ar-KW-NouraNeural", "الكويتي · نورة"),
    ("v3", "ar-QA-AmalNeural", "القطري · أمل"),
    ("v4", "ar-SA-ZariyahNeural", "السعودي · زارية — المستخدم حاليًا"),
    ("v5", "ar-JO-SanaNeural", "الأردني · سناء"),
    ("v6", "ar-SY-AmanyNeural", "السوري · أماني"),
    ("v7", "ar-EG-SalmaNeural", "المصري · سلمى"),
]


async def one(name, voice, rate, pitch):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".wav")
    c = edge_tts.Communicate(TEXT, voice, rate=rate, pitch=pitch)
    await c.save(path)
    return path


async def main():
    print("frase:", TEXT, "\n")
    for name, voice, label in VOICES:
        p = await one(name, voice, "-2%", "+0Hz")
        print("%-4s %-24s %-38s %6.2fs" % (name, voice, label, os.path.getsize(p) / 96000))
    # la voz actual, sin el truco de tono, para comparar de verdad
    p = await one("v8", "ar-SA-ZariyahNeural", "+3%", "-4Hz")
    print("%-4s %-24s %-38s %6.2fs" % ("v8", "ar-SA-Zariyah (como en el spot)", "rate+3 pitch-4", os.path.getsize(p) / 96000))


if __name__ == "__main__":
    asyncio.run(main())
