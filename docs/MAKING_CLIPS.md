# صناعة مقطع · الدليل العملي

كل مقطع يمرّ بأربع خطوات. لا تكتب HTML بيدك، ولا ترندر على الجهاز.

---

## ٠ · قبل ما تبدأ

| تحتاجه | مكانه |
|---|---|
| شخصيات | `hf/stick/sm-rig.js` (مكتبة) + `sm-fight.js` (شخصيات العمل) |
| أوضاع | `SM.poses` في `sm-rig.js` + أوضاع القتال في `sm-fight.js` |
| توقيت الحوار | `audio/dlg_<اسم>/timing.json` |
| قالب البناء | `tools/stick_build.py` |

---

## ١ · اكتب المشهد

ملف واحد: `hf/stick/scene_<الاسم>.js`

```js
const film = SM.film();

film.scene("myscene", sc => {
  const T = window.SM_TIMING || [];          // توقيت الأسطر
  const Bt = window.SM_BEATS || {};          // لحظات الضرب
  const L = i => (T[i] || { start: 0, dur: 1 });

  sc.ground({ y: G });                       // أرضية
  const a = sc.figure({ x: 780, y: G, size: 470, character: "hamed", pose: "guard" });
  const b = sc.figure({ x: 1205, y: G, size: 470, character: "noura", facing: -1 });

  a.punchAt(b, 2.0, { at: "chin" });         // لكمة تنتهي على الذقن
  b.kickAt(a, 4.2, { at: "chest" });         // رفسة تنتهي على الصدر
  a.speak(L(0).start, L(0).start + L(0).dur, "guard");
  sc.camera.focus(1010, G - 300, 1.18, 0.1, 1.6);
  sc.fx.hitSpark(x, y, 2.0);
});
```

**قواعد لا تُخترق**
- العربي في DOM (`SM.div` + خط Tajawal)، لا SVG نص.
- الهدف بالاسم: `chin / chest / belly / eye / head / knee / ground` — لا إحداثيات محسوبة.
- `punch`/`kick` بعد أي `moveTo` (لأن `moveTo` يحدّث `x` فورًا).
- داخل مدى `speak` لا تضع حركة إلا بعد قطعه.

---

## ٢ · ابنِ

```bash
python3 tools/stick_build.py audio/dlg_edge hf/stick/scene_fight.js hf/stick/fight.html fight
#                              ^ مصدر التوقيت      ^ المشهد              ^ الناتج   ^ معرّف القسم
```
يطبع الأسطر وتوقيتها، ويكتب `hf/stick/beats.json`.

**التوقيت يُشتق لا يُكتب:** `beats.json` يأخذ `punch1/punch2/enterC` من `timing.json`.

---

## ٣ · ارفع وشغّل

```bash
export GH_TOKEN=$(gh auth token)
GH_TOKEN="$GH_TOKEN" python3 -u tools/push_stick.py <ملفات>
```

```bash
# معاينة رخيصة (لقطات فقط، ~٤٥ث)
gh api -X POST repos/stazx1/motion-lab/actions/workflows/preview.yml/dispatches \
  -f ref=main -f 'inputs[composition]=hf/stick/fight.html' -f 'inputs[times]=2.76 4.21'

# رندر كامل (~٢–٣ دقائق)
gh api -X POST repos/stazx1/motion-lab/actions/workflows/stick.yml/dispatches \
  -f ref=main -f 'inputs[composition]=hf/stick/fight.html' \
  -f 'inputs[fps]=30' -f 'inputs[audio]=audio/stick_mix.wav' \
  -f 'inputs[times]=0.9 2.76 4.21 7.2'
```

---

## ٤ · راجع

```bash
gh run download <run_id> -D /tmp/out          # الحاوية: stick-scene
node tools/rig_check.mjs hf/stick/fight.html  # محليًا يحتاج كروميوم؛ في CI يعمل تلقائيًا
```

| يفحص | يفشل الرندر؟ |
|---|---|
| NaN / Infinity | نعم |
| شخصية خارج الكادر | نعم |
| قدم تطفو أو تحت الأرض | تحذير فقط |

الفريمات في `renders/frames/f_<ثانية>.png` بأسماء `inputs.times` بالضبط.

---

## ٥ · سلّم

```bash
cp renders/stick_final.mp4 /sdcard/Download/<اسم>.mp4
termux-open-file /sdcard/Download/<اسم>.mp4     # يوصل كإشعار
```

⚠️ أسماء لاتينية فقط، و`/sdcard/Download` أو `/sdcard/Movies` — الـFileProvider يرفض المسارات العربية.

---

## أين تضيف شيئًا

| تريد | تعدّل |
|---|---|
| وضعية جديدة | `SM.poses` في `sm-rig.js` (أو `sm-fight.js` للقتال) |
| شخصية جديدة | `SM.characters` — قبعة/شعر/نظارة/قميص/سوار |
| عضو هدف جديد | `P.landmark` في `sm-fight.js` |
| مؤثر جديد | `FX` في `sm-fight.js` |
| ضربة/حركة جديدة | `P.<الاسم>` في `sm-fight.js` |
| لحظة في القصة | `timing.json` + `beats.json` |

## الحسابات التي تُغني عن التجربة

- طول الجسم `H`، اليد تصل `0.38H`، الرجل تصل `0.475H`.
- لكمة تصيب: المسافة بين اللاعبَين ≈ `0.38H + 0.1H`.
- رفسة تصيب الصدر: ≈ `0.45H`.
- حجم ٤٧٠ → الذراع ١٧٩px، الرجل ٢٢٣px.

---

## الحلقة السريعة (للتوقف عن انتظار CI)

كل سؤال بصري له أداة أرخص. لا تدفع دقيقتين مقابل سؤال يُجاب في ثانية:

| سؤالك | الأداة | الزمن |
|---|---|---|
| هل الوضعية تُقرأ؟ هل الذراع تصل؟ كم المسافة بين الاثنين؟ هل القدم تطفو؟ | `python3 tools/pose_png.py out.png ...` | **٠٫٣ث** |
| هل الألوان والخط والحبر صح؟ | `preview.yml` (لقطات فقط) | ٤٥ث |
| هل الإيقاع والحركة والكاميرا صح؟ | `stick.yml` (رندر كامل) | ٢–٣ دقائق |

### أداة الوضعيات

```bash
python3 tools/pose_png.py lab.png "guard"                                  # مراجعة وضع
python3 tools/pose_png.py lab.png "lunge punch chin"                       # IK لذقن نفسها
python3 tools/pose_png.py lab.png "lunge punch chin @ guard"               # لكمة على ذقن الخصم
python3 tools/pose_png.py lab.png "kickBase kick chest @ guard"            # رفسة على الصدر
```

تطبع الأرقام التي تكتبها في المشهد:

```
·  lunge punch chin @ guard:  الوركان على 225px = 0.56H
·  lunge punch chin @ guard:  خطأ الإصابة 0.0px
⚠  lunge: القدم R تطفو 21px
```

**قاعدة:** خذ `الوركان على Npx` من الأداة إلى `runTo/walkTo` في المشهد بدل
التجريب. حجم الشخصية ٤٧٠ ⇒ اضرب النسبة × ٤٧٠.
