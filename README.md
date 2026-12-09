# دليل إنتاج المشاهد العربية

مرجع عملي لبناء مشاهد فيديو تاريخية بالعربي: كاميرا، انتقالات، مؤثرات، صوت وموسيقى، ونص عربي يُسطَّر بمحرك خطوط لا بموديل صور.

مبني على الإنتاج الفعلي لسلسلة **ملحمة محمود الغزنوي** (قناة يوتيوب تاريخية، أنمي/موشن-كوميك بالعربي، ٥٠٠ مشهد مكتوبة بالثانية في ملف الإخراج الشامل `500_1_001_100`).

الريبو ليس مكتبة برومبتات، ولا شرحًا نظريًا للسينما. كل قسم فيه: الرقم، وطريقة التنفيذ على صورة ثابتة أو طبقات، والغلطة الشائعة، وفي أي حالة لا تستخدمه.

---

## ابدأ من هنا

**إذا كنت موديلًا مكلَّفًا ببناء مشهد:** اقرأ [AGENT.md](AGENT.md) أولًا. فيه ترتيب القراءة، والممنوعات المطلقة، وسجل الرفض (أخطاء رُفضت فعليًا بالاقتباس والتصحيح)، وبوابة القبول القابلة للقياس، والمخرجات المطلوبة.

**إذا كنت تُرسل طلبًا:** [INPUT.md](INPUT.md) يقول شكل الطلب وما يتحوّل إليه، وما يُسأل عنه ولا يُخمَّن.

---

## تغطية المشاهد

ملف الإخراج يوصف المشاهد **٠٠١–٠٤٦** بالتفصيل (خلفية، كاميرا، صوت، حوار لكل مشهد)، و**٠٤٧–١٠٠** في سطر ملخص واحد لا يكفي لبناء مشهد. لذلك ملفات المشاهد في `scenes/` تغطي ٠٠١–٠٤٦ فقط، وما بعدها يحتاج تفصيلًا من صاحب المشروع قبل أي تنفيذ.

وداخل ٠٠١–٠٤٦: بلوك ٠٢٦–٠٤٥ عشرون لقطة في سطر لكل لقطة، و٠٣٣–٠٤٥ منها في سطر واحد مشترك. كل لقطة من البلوك لها ملف مستقل معلَّم `summarized` و`needs_directing`، والفجوة ظاهرة لا مغطاة.

---

## القاعدة الأولى

**لا موديل صور يكتب عربي.** أي حرف عربي يظهر على الشاشة يُسطَّر بمحرك خطوط (HarfBuzz/libraqm) ويُركَّب كطبقة مستقلة فوق الصورة. سبب ذلك في [القسم العربي](docs/05-arabic-text.md)، والخلاصة: موديلات الصور تنتج حروفًا مقلوبة أو مقطّعة أو بترتيب معكوس، وتكرار التوليد لا يصلحه.

---

## الأقسام

| # | القسم | الملف | ماذا تجد فيه |
|---|-------|-------|--------------|
| ١ | لغة الكاميرا | [docs/01-camera-language.md](docs/01-camera-language.md) | تسع حركات: المعنى، الاستخدام، السرعة، المدة، التنفيذ على طبقات |
| ٢ | الانتقالات | [docs/02-transitions.md](docs/02-transitions.md) | سبع انتقالات: المدة بالفريم، الغلطة الشائعة |
| ٣ | المؤثرات | [docs/03-effects.md](docs/03-effects.md) | غبار، دخان، شرار، مطر، تلج، اهتزاز حراري، أعمدة ضوء، قماش، impact frames، speed lines، عمق ميداني |
| ٤ | الصوت والموسيقى | [docs/04-audio-and-music.md](docs/04-audio-and-music.md) | مستويات، ducking، room tone، فولي، الآلات، أهداف اللاودنس |
| ٥ | القسم العربي | [docs/05-arabic-text.md](docs/05-arabic-text.md) | التسطير، الخطوط، RTL، التشكيل، كسر السطور، سرعة القراءة، الوقف، الأرقام، الألقاب |
| ٦ | سكيما المشهد | [docs/06-scene-schema.md](docs/06-scene-schema.md) | ملف JSON لكل مشهد + [JSON Schema](schema/scene.schema.json) + [محمل بايثون](tools/load_scene.py) |
| ٧ | خط الإنتاج | [docs/07-pipeline.md](docs/07-pipeline.md) | المراحل الفعلية، بوابة الفحص، ولماذا هذا أفضل من توليد فيديو كامل |
| ٨ | مثال كامل | [docs/08-example-scene-017.md](docs/08-example-scene-017.md) | مشهد ١٧ (ساحة التدريب) من السطر في السكريبت إلى JSON جاهز للتنفيذ |

ملفات مساعدة:

- [NUMBERS.md](NUMBERS.md) — سجل كل رقم في الريبو: من أين جاء، وهل هو مقيس أم محسوب أم تقديري.
- [scenes/README.md](scenes/README.md) — المشاهد ٠٠١–٠٤٦ مربوطة بالسكيما، مع جدول الحركات وما هو منقول وما هو مستنتج.
- [docs/en/GLOSSARY.md](docs/en/GLOSSARY.md) — المصطلحات بالإنجليزي مقابل العربي (الكاميرا والمؤثرات والصوت).

---

## كيف تُقرأ

1. اقرأ [القسم العربي](docs/05-arabic-text.md) أولًا. هو الفرق الحقيقي بين هذا الريبو وأي دليل سينمائي مترجم.
2. اقرأ [لغة الكاميرا](docs/01-camera-language.md) و[الانتقالات](docs/02-transitions.md) قبل أي مشهد.
3. عند التنفيذ: خُذ [السكيما](docs/06-scene-schema.md) وانسخ [مشهد ١٧](scenes/017-training-yard.json) كقالب.
4. [خط الإنتاج](docs/07-pipeline.md) يشرح ترتيب المراحل وبوابة الفحص التي تُقبل بها اللقطة.

---

## بنية المستودع

```
README.md
NUMBERS.md                     سجل الأرقام ومصادرها
docs/
  01-camera-language.md
  02-transitions.md
  03-effects.md
  04-audio-and-music.md
  05-arabic-text.md
  06-scene-schema.md
  07-pipeline.md
  08-example-scene-017.md
  en/GLOSSARY.md
schema/scene.schema.json       JSON Schema (draft 2020-12)
scenes/017-training-yard.json  مشهد ١٧ كاملًا
scenes/001…046                 بقية المشاهد مربوطة بالسكيما
tools/load_scene.py            تحميل وتحقق وحساب الفريمات
tools/import_script.py         توليد ملفات المشاهد من ملف السكريبت
tools/arabic_rate.py           حساب فريمات الكلمة من سرعة الراوي
```

## المتطلبات

- بايثون ٣٫٩+ لسكربتات `tools/` (`jsonschema` مستحسن، والسكربت يعمل بدونه بفحص مدمج).
- للتنفيذ الفعلي: ffmpeg، وNode/Python للرسم على Canvas أو PIL/numpy.
- لتسطير العربية: `uharfbuzz` + `freetype-py`، أو `libraqm` عبر Pillow.

## حالة المستودع

نسخة أولى (ديسمبر ٢٠٢٦). الأرقام المرقومة بـ«تقديري» في [NUMBERS.md](NUMBERS.md) مأخوذة من عُرف صناعة وتحسب عمليًا، وليست قياسات مخبرية. كل رقم مقيس أو محسوب مذكور بمصدره.

---

## English

A practical, Arabic-first production guide for hand-built historical anime scenes: camera language, transitions, procedural effects, sound and music, and Arabic typography rendered as a shaped text layer instead of generated pixels. Numbers are tracked with provenance in [NUMBERS.md](NUMBERS.md). Documentation is in Arabic; [docs/en/GLOSSARY.md](docs/en/GLOSSARY.md) maps the terminology.
