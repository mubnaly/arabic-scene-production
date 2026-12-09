# ٦ — سكيما المشهد

كل مشهد يُوصف بملف JSON واحد. الملف هو **العقد** بين الكتابة والتنفيذ: ماذا نرى، بأي كاميرا، بأي طبقات، بأي مؤثرات، بأي صوت، وفي أي فريم.

- السكيما: [`schema/scene.schema.json`](../schema/scene.schema.json) (JSON Schema draft 2020‑12)
- مثال كامل: [`scenes/017-training-yard.json`](../scenes/017-training-yard.json)
- المحمل: [`tools/load_scene.py`](../tools/load_scene.py)

## لماذا الفريم لا الثانية

كل الأزمنة **بالفريم** من بداية المشهد. السبب: الثانية العشرية تُنتج كسورًا (٠٫٤٦٧ ثانية × ٣٠ = ١٤٫٠١ فريم)، والتقريب يراكم انزياحًا يظهر في مزامنة الصوت. الفريم عدد صحيح، ولا يخطئ.

## البنية

```json
{
  "schema_version": "1.0",
  "scene":   { "number": 17, "id": "017-training-yard", "title": "ساحة التدريب",
               "duration_s": 8.0, "fps": 30, "resolution": {"width": 1920, "height": 1080},
               "aspect": "16:9", "style": "B", "script_ref": {"file": "500_1_001_100", "scene": 17, "line": "…"} },
  "camera":  { "move": "composite", "secondary_moves": ["handheld_float", "impact_shake"],
               "intensity": "medium", "params": { "shake_start_frame": 90, "shake_frames": 6 } },
  "layers":  [ { "id": "ground", "kind": "plate", "source": "plates/017_ground_tiled.png",
                 "depth": 0.35, "blend": "normal", "opacity": 1.0, "motion": "parallax" } ],
  "effects": [ { "id": "impact", "type": "impact_frame", "start_frame": 90, "end_frame": 92, "params": {} } ],
  "text":    { "layer_id": null, "lines": [] },
  "audio":   { "narration": {...}, "music": {...}, "sfx": [...], "loudness": {...} },
  "beats":   [ { "id": "b4", "start_frame": 90, "end_frame": 96, "action": "لحظة الاصطدام" } ],
  "qc":      { "acceptance": ["…"], "checks": [ { "name": "…", "status": "pending" } ] }
}
```

## الحقول

### `scene`
| الحقل | النوع | ملاحظة |
|-------|------|--------|
| `number` | عدد صحيح | رقم المشهد في السكريبت |
| `id` | نص | `^[0-9]{3}-[a-z0-9-]+$` — الرقم أولًا ليسهل الترتيب |
| `title` | نص | عنوان عربي قصير |
| `script_ref` | كائن | ملف السكريبت ورقم المشهد والسطر الأصلي حرفيًا |
| `duration_s` | عدد | ≤ ٦٠ ثانية؛ يجب أن يعطي عددًا صحيحًا من الفريمات |
| `fps` | ٢٤/٢٥/٣٠/٦٠ | ٣٠ هو الافتراضي في إنتاجنا |
| `resolution` | كائن | العرض والارتفاع |
| `aspect` | `16:9` / `9:16` / `1:1` / `4:5` | |
| `style` | `A` / `B` | قالب الأسلوب من دستور الإخراج |

### `camera`
`move` من قائمة [لغة الكاميرا](01-camera-language.md) فقط. `composite` تعني حركة أساسية + حركات ثانوية في `secondary_moves`. كل المعاملات الرقمية في `params` بحرية، لكن **اكتب كل رقم تستخدمه**: سرعة، سعة، فريم بداية الاهتزاز، معامل التلاشي.

### `layers`
| الحقل | القيم | ملاحظة |
|-------|-------|--------|
| `id` | `^[a-z0-9_]+$` | فريد داخل المشهد |
| `kind` | plate / subject / rig / particle / light / text / grade / grain | |
| `source` | مسار أو `procedural:*` | ما يُرسم أو يُحمَّل |
| `depth` | ٠–١ | ٠ = أبعد، ١ = أقرب. يستخدمه parallax والـblur العمقي |
| `blend` | normal / add / screen / multiply / overlay | |
| `opacity` | ٠–١ | |
| `motion` | static / parallax / rig / flutter / displace | |
| `blur_px` | عدد | blur ثابت للطبقة، يُطبَّق قبل التركيب |

**الترتيب في المصفوفة هو ترتيب الرسم** من الخلف للأمام. النص لا يدخل هنا إلا كطبقة أخيرة بعد كل المؤثرات.

### `effects`
`type` من قائمة [المؤثرات](03-effects.md) فقط، ولكل مؤثر `start_frame` و`end_frame` و`params` حر. المؤثر الذي يمتد على المشهد كله يكتب ٠–`frames`، لا يُترك ضمنيًا.

### `text`
لا تُدرج نصًا عربيًا كطبقة صورة. `lines` تحمل النص الخام + الخط + المقاس + الاتجاه + التشكيل + طريقة الضبط. التسطير نفسه يحدث في التنفيذ عبر HarfBuzz/libraqm (انظر [القسم العربي](05-arabic-text.md)). `justify: "kashida"` مسموح تقنيًا لكن المحمل ينبّه عليه لأن الكشيدة لا تُستخدم في نص طويل.

### `audio`
- `narration`: `present` + `wpm` + أسطر (نص، بداية، نهاية، وقفة بعد السطر).
- `music`: `present` + الآلات + المقام + `level_lufs` + `silences` (لحظات السكوت مع سببها).
- `sfx`: كل مؤثر بفريمه ومستواه.
- `loudness`: الهدف المقيس. الذروة الحقيقية لا تزيد على ‎-1 dBTP (المحمل يرفض غير ذلك).

### `beats`
القطع السردية داخل المشهد: من الفريم إلى الفريم، وماذا يحدث. المحمل يتحقق أن القطعات **متجاورة بلا فراغ ولا تراكب** وتغطي المشهد. هذا هو المكان الذي يُكتب فيه «الحركة مع الفعل».

### `qc`
`acceptance`: شروط القبول بالكلمات (مأخوذة من طلب محمد حرفيًا حيث أمكن).
`checks`: فحوص تقنية بحالة `pass` / `fail` / `pending`.

## التحقق

```bash
python3 tools/load_scene.py scenes/017-training-yard.json
```

الناتج:

```
== scenes/017-training-yard.json
   مشهد 17: ساحة التدريب — 240 فريم عند 30 fps، 1920x1080، 14 طبقة، 7 مؤثر، 7 قطعة
   سليم: لا أخطاء ولا تنبيهات
```

ما يفحصه المحمل فوق السكيما:

1. المدة × الـfps = عدد صحيح من الفريمات.
2. القطعات متجاورة، داخل المشهد، وبلا نهاية قبل بداية.
3. المؤثرات داخل مدى المشهد.
4. المؤثرات الصوتية داخل المشهد.
5. كل سطر نص يظهر ١٫٥ ثانية على الأقل (وإلا ينبّه).
6. سرعة التعليق المحسوبة من النص والفريمات داخل ١٠٠–٢٠٠ كلمة/دقيقة.
7. الذروة الحقيقية ≤ ‎-1 dBTP.

## إضافة مشهد جديد

1. انسخ `scenes/017-training-yard.json`.
2. غيّر `number` و`id` و`title` و`script_ref` (السطر من السكريبت حرفيًا).
3. اكتب القطعات أولًا، ثم الكاميرا، ثم الطبقات، ثم المؤثرات، ثم الصوت.
4. شغّل المحمل حتى يصير «سليم».
5. لا تبدأ الرندر قبل أن يمر المحمل.

## بايثون: تحميل مشهد في كود التنفيذ

```python
import json, sys
sys.path.insert(0, "tools")
from load_scene import load

summary, errors, warnings = load("scenes/017-training-yard.json")
if errors:
    raise SystemExit("\n".join(errors))
frames = summary["frames"]          # 240
fps = summary["fps"]                # 30
for beat in json.load(open("scenes/017-training-yard.json"))["beats"]:
    draw_range(beat["start_frame"], beat["end_frame"])   # دالة الرسم عندك
```
