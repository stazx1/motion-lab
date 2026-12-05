# motion-lab — استوديو حركة (Motion Graphics) على الأندرويد

محرّك أنيميشن برمجي يبني فيديوهات من وصف نصي/كود: نصوص حركية، شعارات،
انتقالات، وأشكال — ويصدّر MP4 / WebM / GIF.

## الحزمة (كل شي محلي على الجهاز)

| قطعة | الدور |
|---|---|
| `mgl.py` | المحرّك: Sprites، Canvas، easing، تدرّجات، bloom، vignette، grain، انتقالات، Timeline |
| `reel2.py` | مثال كامل: 3 مشاهد + انتقالات مدتها 8.15 ثانية |
| `fonts/` | IBM Plex Sans Arabic، Tajawal، Almarai، Noto Kufi، Space Grotesk، Inter |
| Pillow 13 + numpy | الرسم والتجميع (Pillow مثبّت مع **raqm** → تشكيل عربي صحيح) |
| ffmpeg 9.1 | الترميز (libx264 / libvpx-vp9 / gif palette) |

## التشغيل

```bash
cd motion-lab
python3 reel2.py --preview    # 9 إطارات للمعاينة السريعة (ثوانٍ)
python3 reel2.py              # رندر كامل -> out/reel2.mp4
```

## كيف تُبنى المشاهد

```python
from mgl import Timeline, Scene, Fonts, text_sprite, ramp, rgba

F = Fonts("fonts")
font = F("IBMPlexSansArabic-Bold.ttf", 110)

def draw(img, t):                      # t = الزمن المحلي للحركة
    k = ramp(t, 0.2, 1.1, "expo")       # 0..1 بمنحنى CSS cubic-bezier
    text_sprite("مرحبا", font, rgba("#F4F8FB")).draw(
        img, 540, 700 + 50 * (1 - k),  # يطلع من تحت
        alpha=k,                       # يظهر
        blur=12 * (1 - k))             # يوضح تدريجياً

tl = Timeline(1080, 1080, fps=30)
tl.add(Scene(3.0, draw, transition="fade", trans_dur=0.6))
tl.export("out/clip.mp4")              # + bloom/vignette/grain تلقائياً
```

`ramp(t, t0, t1, ease)` هي قلب الحركة: كل شي يتحرك بنفس منطق
keyframes + easing.

## منحنيات الحركة (EASE)

`linear · in · out · inout · out5 · expo · expoio · back · elastic · smooth · snap · soft · dramatic · spring`

هذي هي «الحس الفني»: `back/elastic` للشعارات، `expo` للنصوص،
`smooth` للحركة الهادئة.

## الانتقالات

`fade` · `wipe_lr` · `wipe_rl` · `wipe_up` · `wipe_down` · `circle`

## المؤثرات

- `bloom()` — إضاءة سينمائية على المناطق الفاتحة
- `vignette()` — تغميق الأطراف
- `grain()` — حبيبات فيلم
- `Sprite.draw(..., blur=, rot=, scale=, alpha=)` — كل عنصر قابل للتحريك

## نصائح إنتاجية

1. عاين بـ`--preview` قبل الرندر الكامل.
2. كل نص/شكل يُرسم مرة واحدة ويُخزَّن (`@cached`) — الحركة بعدها مجرد تحويل.
3. Resplashes والـglow تُرسم بحجم صغير وتُمدّ (أسرع 9×).
4. الصور المركّبة تُقصّ على مساحة العنصر فقط (أسرع من دمج الإطار كامل).

## تصدير

```python
tl.export("out/reel.mp4")
mgl.to_webm("out/reel.mp4", "out/reel.webm")   # VP9
mgl.to_gif("out/reel.mp4", "out/reel.gif")     # 720px, palette
```

## قيود الجهاز

- لا يوجد headless Chrome ⇒ Remotion/Motion Canvas غير possible هنا.
- توافقية المنصة: لا يوجد wheel لـPillow/numpy على Android → تُثبَّت من `pkg`.
- تشغيل Binaries من مجلد التطبيق يحتاج `linker64` (مضبوط داخل `mgl.run`).
