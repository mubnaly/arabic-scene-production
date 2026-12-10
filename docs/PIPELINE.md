# خط إنتاج المشهد المتحرك: من صور Muse إلى MP4

هذا الملف يوثّق الطريقة التي أنتجنا بها مشهدًا أنمي تاريخيًا مدته ١٠ ثوانٍ، من أول صورة لحد الملف النهائي، بالأدوات والأرقام والبرومبتات الحقيقية.

المشهد المرجعي: محارب واقف على تل صخري وقت الغروب، بيبص على جيش بعيد في السهل، الكاميرا تقرب ببطء، والسماء بسحب.

الملف بيفرّق في كل خطوة بين **منجز** (اتعمل وشغّل واتشاف بعينه) و**خطة** (متكتبش كإنجاز).

---

## الخريطة

```
٤ صور أصول من Muse  →  تحضير الطبقات بـPython  →  ريج + HTML بـGivemotion  →  ffmpeg
   (المرحلة ١)              (المرحلة ٢)                  (المرحلة ٣)         (المرحلة ٤)
```

| المرحلة | الأداة | المخرج | الحالة |
|---------|-------|--------|--------|
| ١. الصور | Muse (ميتا) على muse.ai | ٦ أصول WebP | منجز |
| ٢. التحضير | Python: Pillow + numpy + scipy | طبقات PNG بخلفية شفافة | منجز |
| ٣. الحركة | scene.json ← build.py ← HTML | صفحة HTML متحركة | منجز |
| ٤. الرندر | Givemotion (Chrome headless) + ffmpeg | MP4 ١٩٢٠×١٠٨٠ / ٢٤fps / H.264+AAC | منجز |

---

## المرحلة ٠: فحص البيئة قبل أي قرار

الأرقام دي مقيسة على الجهاز اللي أنتج المشهد، مش مفترضة:

| البند | القيمة |
|-------|--------|
| النظام | Ubuntu 22.04.5، x86_64 |
| المعالج | Intel Xeon 6975P-C، **نواة واحدة** ظاهرة للحاوية |
| الرام | 1.9 جيجا، **مفيش swap** |
| GPU | مفيش (لا CUDA ولا أي device) |
| Node | 22.23.5 (npm 10.9.9) |
| ffmpeg | 8.1.3 (libx264 / libx265 / libvpx-vp9 / prores_ks / aac) |
| Chrome | 157.0.8103.78، وللرندر givemotion chrome-headless-shell 160.0.8195.19 |
| Python | 3.10.12، Pillow 12.3.0 مبني بـRAQM 0.10.5 + fribidi 1.0.8 + HarfBuzz 14.2.1 |
| numpy / scipy | 2.2.6 / 1.15.3 |
| خطوط عربية | ٦١ خط، منهم Noto Naskh Arabic و Noto Kufi Arabic و Noto Sans Arabic |
| مش موجود | Inkscape، rsvg-convert، espeak، GPU encoder |

اللي بيترتب على ده:

- نواة واحدة معناها رندر متسلسل. ١٠٨٠p بأربع طبقات عمق طلع **٢.٢ إلى ٢.٥ فريم في الثانية**، أي حوالي ١١٠ ثانية لكل ١٠ ثواني فيديو نهائي. عشان كده التعديل بيتعمل بـ`still` (فريم واحد، حوالي ٩ ثواني) مش برندر كامل.
- ١.٩ جيجا رام بلا swap معناها عامل Chrome واحد، وتقليل عدد الطبقات كاملة الفريم.
- Pillow المبني بـRAQM معناه إن العربي يتسطّر صح على الجهاز ده لو حبيت تحرق نص في الصورة، بدل ما تسيبه لموديل صور.

---

## المرحلة ١: الصور على Muse

### ١.١ الأداة والحساب

Muse agent بتاع ميتا على **muse.ai** (مش شركة استضافة الفيديو القديمة اللي بنفس الاسم). البديل الرسمي meta.ai أو تطبيق Meta AI.

الحالة اللي اشتغلنا عليها:

- الحساب موجود ومتسجل دخول بالفعل على المتصفح، فمفيش إنشاء حساب ولا كود تحقق.
- توليد الصور على الخطة الحالية **مجاني**، ومفيش شاشة دفع ولا طلب بيانات كارت في الجولات الأربع.
- توليد الفيديو **مقفول لمصر** بقيد منطقة دايم (تفاصيله في قسم الأخطاء).

### ١.٢ الدرس الأهم في المشروع كله: المرجع قبل البرومبت

الجولة الأولى اتبعتت ببرومبت ستايل مكتوب بالإنجليزي، وطلعت الصور الخلفية **شبه فوتوغرافية**: سما سحاب حقيقي، وجبال بصورة فوتوغرافية، مفيش خطوط حبر ولا كتل cel. المحارب وحده اللي طلع أنمي.

اللي غيّر النتيجة إننا بعتنا صورة المحارب كمرجع ستايل وطلبنا حرفيًا:

```
Use the warrior image you just made as the style reference and match its linework literally:
same ink contour weight, same flat cel masses with one hard shadow tone, same palette.
```

النتيجة: نفس الطبقات بقت كتل cel مسطحة بحدود حبر. يعني **الوصف النصي للستايل مش كافي، الصورة المرجعية هي اللي بتحدد**.

### ١.٣ الجولة الأولى: ستة أصول في رسالة واحدة

الرسالة اللي اتبعتت بالحرف:

```
I need six separate production images for ONE 10-second anime shot that will be composited as
parallax layers. Make each one a SEPARATE image, one per asset, not a single composite, and no
text or watermark in any of them.

Use this exact style line, unchanged, in every single image:
STYLE: historical seinen anime film still, earthy muted palette (ochre, olive, dusty brown, slate
blue), hard-edged shadows, crisp ink linework, cinematic lighting, flat cel shading with subtle
painted texture, not glossy render, not 3D, not photorealistic, no bloom, no lens flare.

Shared light across all six: low sun from the right, dusk. Same palette everywhere so the layers
match.

1. SKY PLATE, 16:9 - [STYLE]. Wide dusk sky filling the whole frame, layered clouds catching warm
ochre light low on the right, gradient up into slate blue. Sky only: no land, no figures, no
objects on the horizon.
2. MOUNTAIN RANGE, 16:9 - [STYLE]. A distant mountain range running across the frame, jagged
peaks, hazy atmospheric perspective, lighter and cooler than the foreground. Bottom third kept
simple so it can sit behind other layers. No figures.
3. OPEN PLAIN WITH DISTANT ARMY, 16:9 - [STYLE]. A wide dry open plain with low dry grass, and a
distant army in the middle distance as tiny dark silhouettes with a few banners and a haze of
dust on the horizon. No foreground objects, no main character, no detailed sky.
4. ROCKY HILLTOP, 16:9 - [STYLE]. A rocky hilltop in the near foreground, cracked stone edge and
dry grass tufts along the crest, seen from just behind the crest. Empty air above the crest so it
can be layered over the sky. No figures.
5. THE WARRIOR, vertical full body - [STYLE]. One historical warrior standing still, full body head
to feet, seen from behind at a three-quarter back angle, face not visible, long dark robe and
layered tunic blowing in the wind, long hair moving in the wind, weathered cloth and leather, a
simple sword at the hip. Isolated on a plain flat mid-grey background with only a soft contact
shadow, no scenery, whole figure inside the frame with a little margin.
6. FOREGROUND DEBRIS, 16:9 - [STYLE]. Foreground elements only: dry grass blades, pebbles and
swirls of dust in the near foreground. Isolated on a flat transparent background if you can export
transparency; if not, a plain flat single-colour background. No scenery, no horizon, no characters.

Generate all six, one at a time. Keep the linework and palette consistent between them.
```

النتيجة: المحارب طلع أنمي seinen حقيقي (من ضهره، وشه مستخبي، عباية وشعر بيتحركوا، خطوط حبر). الخلفيات الأربع طلعت **فوتوغرافية أو رسم ناعم**، مش أنمي.

### ١.٤ الجولة التانية: إعادة الخلفيات بمرجع المحارب

```
Honest feedback before we go further: layer 5 (the warrior) is the only one that actually reads as
anime. Layers 1 to 4 came back as photorealistic or painterly digital paintings - the sky and the
mountains look like photographs, with no ink linework and no cel shading. They will not cut
together with the warrior.

Please redo layers 1 to 4, using the warrior image you just made as the style reference: same ink
linework, same flat cel shading, same muted earthy palette, same dusk light.

For each one, aim for a 2D anime background painting, the kind used in a 1990s/2000s seinen TV
anime: visible ink linework on the shapes, flat cel-shaded masses with one hard shadow tone,
simplified forms, painted texture only as a light grain over flat colour. No photographic cloud
detail, no depth of field, no 3D render, no glossy highlights.

1. SKY PLATE, 16:9 - dusk sky only, layered clouds as flat cel shapes with ink edges, ochre light
low on the right grading to slate blue. No land, no figures.
2. MOUNTAIN RANGE, 16:9 - distant mountain range as flat cel silhouettes with ink linework on the
ridges, hazy and cooler than the foreground, simple lower band. No figures.
3. OPEN PLAIN WITH DISTANT ARMY, 16:9 - wide dry plain as flat cel bands of dry grass, and the
distant army as tiny ink silhouettes with a few banners and a dust haze on the horizon. No
foreground objects, no main character.
4. ROCKY HILLTOP, 16:9 - rocky hilltop crest as flat cel shapes with ink linework on the stone
edges, dry grass tufts along the crest, empty air above the crest. No figures.

Same six-image set otherwise, one image per layer, separate images.
```

النتيجة: الأربع خلفيات بقوا كتل cel مسطحة، بس الخطوط لسه ناعمة مقارنة بالمحارب.

### ١.٥ الجولة التالتة: خطوط حبر أقسى + ديبرس معزول

```
Second pass, backgrounds only, and this time I need the ink linework much harder.

Use the warrior image you generated (layer 5) as the style reference and match its linework
literally: same ink contour weight, same flat cel masses with one hard shadow tone, same palette.
The last set was flat but too soft - the cloud edges and the ridge lines had no ink contour at all,
so it still read as soft painting.

For every plate: every shape gets a visible ink contour on its silhouette edge, flat cel fill
inside, one hard shadow tone, no soft airbrush blending, no gradient haze inside a shape. Haze only
as a flat band.

1. SKY PLATE, 16:9 - dusk sky only. Each cloud mass a flat cel shape with a clear ink contour, ochre
light low on the right, flat slate blue upper band. No land, no figures.
2. MOUNTAIN RANGE, 16:9 - distant range as flat cel silhouettes, ink contour along every ridge,
cooler and lighter than the foreground, one flat haze band. No figures.
3. OPEN PLAIN WITH DISTANT ARMY, 16:9 - plain as flat cel bands with an ink contour on the horizon
line, the army as tiny ink silhouettes with banners and one flat dust band. No foreground objects,
no main character.
4. ROCKY HILLTOP, 16:9 - rocky crest as flat cel shapes with hard ink contours on the stone edges
(the way you did the rocks in the last one, keep that), dry grass tufts along the crest, empty air
above. No figures.

6. FOREGROUND DEBRIS, 16:9 - different approach this time. Give me isolated individual elements laid
out separately on plain white, no ground plane, no perspective, no horizon: three or four clumps of
dry grass, a few loose pebbles and small stones, and one dust swirl, all drawn with the same ink
linework as the warrior. They will be masked out one by one, so keep them apart from each other.

Optional, only if it costs you nothing: a second version of the warrior, same pose and same framing,
but with cleaner, thinner ink lines on the robe folds.

One image per layer, separate images.
```

النتيجة: السما والتل أحسن خطوط، الجبال زادت فيها شجر وصخر في المقدمة (فمش صالحة كطبقة بعيدة)، الديبرس طلعت عناصر معزولة على أبيض زي ما اتطلب.

### ١.٦ الاختيار النهائي

الستة اللي دخلوا التركيب:

| الأصل | الجولة | السبب |
|-------|-------|-------|
| السما | ٣ | كتل cel بحدود حبر واضحة، أحسن سما في التلات جولات |
| الجبال | ٢ | جبال الجولة ٣ فيها شجر وصخر في المقدمة، فمش طبقة بعيدة |
| السهل بالجيش | ٣ | الجيش كتلة غامقة بأعلام على أفق اليمين |
| التل | ٣ | أقوى خطوط حبر في المجموعة |
| المحارب | ٣ (نسخة أنضف) | نفس الوضع، خطوط أنضف على العباية |
| الديبرس | ٣ | عناصر معزولة على أبيض بدون أرضية ولا منظور |

الخلط بين جولات مقصود، ومسجّل هنا عشان مفيش حد يفترض إن الستة من جولة واحدة.

### ١.٧ سحب الملفات من Muse

Muse بيعرض الصورة من blob جوّه الصفحة، مش رابط تحميل مباشر. الطريقة اللي اشتغلت:

1. اقرأ أبعاد الصورة من الصفحة للتأكد إنها الأصل (٢٠٤٨×١١٥٢، والمحارب ١١٥٢×٢٠٤٨).
2. جوّه الصفحة: حوّل الـblob لـbase64 (صورة ٤٦٢ كيلو بايت بقت ٦١٦٬٩٤٤ حرف).
3. اسحب الـbase64 على دفعات ٦٠٬٠٠٠ حرف عبر حلقة في باش (١١ دورة للصورة الواحدة)، واكتبهم في ملف.
4. فك الترميز مرة واحدة في الآخر، وتحقق بالحجم والنوع.

الطريقة دي مضمونة لأنها مش بتعتمد على مجلد تنزيل المتصفح، ومش بتعمل أي مشاركة عامة للصورة.

### ١.٨ قيود Muse اللي لازم تتحسب

- **توليد الفيديو مقفول لمصر** بقيد منطقة دايم. طلبنا كليب ١٠ ثواني من صورة المحارب، والرد كان إن الفيديو مش متاح للحساب في البلد دي، وإن ده قيد مستمر مش عطل. العرض البديل كان فريمات بزووم متزايد، وده مرفوض لأنه نفس الشيء اللي اترفض في أول نسخة (زووم على صورة).
- **مفيش تصدير شفافية.** الديبرس رجع على أبيض، فاتعمل له ماسك في المرحلة ٢.
- **الرسالة الواحدة رجّعت ٤ صور.** الستة اتبعتوا على رسالتين.
- المخرج WebP، والكبير ٢٠٤٨×١١٥٢.

---

## المرحلة ٢: تحضير الطبقات

الأصول مش جاهزة للتركيب زي ما هي: كل صورة فيها سما جوّها، والديبرس على أبيض، والمحارب على رمادي مسطح. الخطوة دي بتحوّل الست صور لطبقات RGBA على نفس نظام إحداثيات واحد.

### ٢.١ لوحة العمل

كل الطبقات بتتقص على لوحة **٢٤٠٠×١٣٥٠** بإزاحة **(-240, -135)**، يعني الفريم ١٩٢٠×١٠٨٠ بيتحرك جوّه اللوحة من غير ما تبان حواف. ده شرط أي حركة كاميرا أو parallax.

### ٢.٢ قاعدة الطبقة اللي مش سما

ده مصدر العيب اللي ظهر فعلًا في v3، ومكتوب هنا عشان ميتكررش:

**أي طبقة ليست طبقة السما ومحتواها فيه سما لازم تتفصل بماسك، مش بقص هندسي.** القص على خط القمة بيسيب بلوك سما كامل فوق الجبال، وقص السهل عند أفقه بيسيب شريط فاتح عبر الفريم بيقرأ كأنه بحيرة.

البديل اللي اشتغل: ماسك ألفا من اللون والسطوع. السما في الصور دي أفتح وأقل تشبع من الأرض:

| المنطقة | V (أقصى قناة) | S (التشبع) |
|---------|---------------|-------------|
| سما صورة الجبال (أعلى ١٠٪) | ١١٧ | ٠.٢٣ |
| وسط صورة الجبال (٣٥-٤٥٪) | ١٣١ | ٠.١٢ |
| أرض (أسفل ٢٠٪) | ٦٠ | ٠.٢٤ |
| سما صورة السهل (أعلى ١٠٪) | ١٢٢ | ٠.٠٤ |
| أرض صورة السهل (أسفل ٢٠٪) | ٥٦ | ٠.٣٨ |

الفرق في السطوع هو الفاصل الأساسي، والتشبع بيساعد. لكن في صورة الجبال الضباب البعيد **أفتح من السما وأقل تشبع**، فاللون لوحده مش كافي، وبيتضم ليه موضع مكاني: السما فوق خط القمة، والأرض هي الجزء المتصل بأسفل الفريم. أي بقعة فاتحة مش متصلة بالأرض بتترمي.

### ٢.٣ إعداد كل أصل

| الأصل | اللي بيتعمل عليه |
|-------|------------------|
| السما | تستخدم كاملة، ما عدا شريط الأرض في أسفل الصورة |
| الجبال | سما الصورة بتتشال: لكل عمود، الصف اللي فيه أكبر هبوط في السطوع جوّه النطاق العلوي بيتاخد كخط قمة، مع median + box smoothing، وبعدها ramp ناعم ٢٦ بكسل |
| السهل بالجيش | يتقص عند أفقه هو (مفيش سما منه)، ويتكبّر ١.٣١× ويتزحزح ٩٥٠ بكسل شمال عشان الجيش يدخل الكادر، والألفا ramp طويل مع حارس سطوع يحفظ الجيش صلب |
| التل | يتعكس أفقيًا (القمة تروح شمال والأفق المفتوح يفضل يمين ناحية الجيش)، يستخدم كشريط سفلي ٣٣٪ من الفريم، ويتقفل على المحارب بـparallax 1.0، والهايلايت الكريمي المحروق بيتخفض ٤٥٪ |
| المحارب | يتفصل عن الرمادي المسطح: لون الزوايا كمرجع، distance ramp، أكبر connected component، erosion ٢ بكسل، وتنضيف لون عند الحافة. تظليم ٢.٤٪ + rim light دافي ناحية الشمس. الراس سبرايت منفصل ٢٤٪ من الطول بـramp ناعم جدًا |
| الديبرس | يتفصل عن الأبيض بـ`largest=False` (الشيت فيه ١١ عنصر منفصل)، الحجارة بس، نسختين صغيرتين على الحد السفلي |

### ٢.٤ توحيد الأسلوب

المحارب خطوطه حبر حاد، والخلفيات أنعم. عشان يقعدوا مع بعض:

- الخلفيات: تشبع **٠.٨٨** + multiply دافي + حبيبات ناعمة.
- المحارب: تظليم خفيف + rim light دافي على ناحية الشمس.
- التل: خفض الهايلايتس المحروقة ٤٥٪.

النتيجة إنهم قعدوا مع بعض، لكن الخلفيات لسه أنعم من خط المحارب. ده فرق حقيقي مش مخفي.

---

## المرحلة ٣: الحركة والبناء

### ٣.١ البيانات قبل الكود

المشهد كله ملف JSON: طبقات وأعماق، مسار كاميرا، شخصية ولفة راس، جزيئات، صوت، تعتيم. الكود بيقرأ الملف ويولّد صفحة HTML. يعني تعديل حركة = تعديل رقم في JSON وإعادة بناء، مش تعديل HTML بإيدك.

الحقول الأساسية في ملف المشهد:

```json
{
  "resolution": [1920, 1080],
  "fps": 24,
  "duration": 10.0,
  "world": { "width": 2400, "height": 1350, "offset": [-240, -135] },
  "camera": {
    "handheld": 1.7,
    "anchor": [1150, 820],
    "keyframes": [
      { "t": 0.0,  "scale": 1.0,  "x": 0,   "y": 0 },
      { "t": 10.0, "scale": 1.08, "x": -24, "y": -12 }
    ]
  },
  "layers": [
    { "id": "sky",       "src": "assets/muse/layers/layer_sky.png",       "parallax": 0.26 },
    { "id": "mountains", "src": "assets/muse/layers/layer_mountains.png", "parallax": 0.46 },
    { "id": "plain",     "src": "assets/muse/layers/layer_plain.png",     "parallax": 0.72 },
    { "id": "hill",      "src": "assets/muse/layers/layer_hill.png",      "parallax": 1.0 },
    { "id": "debris",    "src": "assets/muse/layers/layer_debris.png",    "parallax": 1.30 }
  ],
  "characters": [
    {
      "character_id": "warrior_001",
      "type": "png",
      "src": "assets/muse/layers/warrior.png",
      "head_src": "assets/muse/layers/warrior_head.png",
      "head_fraction": 0.24,
      "anchor": [900, 1010],
      "height": 480,
      "viewbox": [478, 1000],
      "feet_y_in_viewbox": 1000,
      "head_turn": { "start": 4.3, "end": 6.6, "from_deg": -2.0, "to_deg": 3.4 }
    }
  ],
  "narration": { "text": "على هذا التل، وقف رجل وحده، ينتظر فجر المعركة.", "start": 2.2, "end": 7.6, "caption": true },
  "audio": {
    "music":     { "src": "audio/music.wav",  "volume": 0.30, "fade_in": 1.6, "fade_out": 2.4, "duck": 0.30 },
    "ambience":  { "src": "audio/wind.wav",   "volume": 0.32, "fade_in": 0.8, "fade_out": 1.6 },
    "sfx":       [ { "src": "audio/rumble.wav", "start": 4.6, "volume": 0.42, "fade_in": 0.5, "fade_out": 1.4 } ],
    "narration": { "src": "audio/narration_v3.wav", "start": 2.2, "volume": 1.0 }
  },
  "effects": {
    "dust": { "count": 38, "near": 12, "speed_px_s": 30, "opacity": 0.26 },
    "fade_in": { "start": 0.0, "end": 0.45 },
    "fade_to_black": { "start": 8.6, "end": 10.0 }
  }
}
```

التفاصيل الكاملة للريج والحركة في [MOTION.md](MOTION.md).

### ٣.٢ الصوت

**التعليق العربي** بـEdge TTS (مجاني، بلا مفتاح، من سطر أوامر):

```bash
"$HOME/.local/bin/edge-tts" --voice ar-EG-ShakirNeural \
  --text "على هذا التل، وقف رجل وحده، ينتظر فجر المعركة." \
  --write-media audio/narration_v3_raw.mp3
```

وبعدها سلسلة ffmpeg اللي بتخلي الصوت جافّ السطح وصوت راوي:

```bash
ffmpeg -y -loglevel error -i audio/narration_v3_raw.mp3 \
  -af "highpass=f=70,lowpass=f=9000,equalizer=f=110:t=q:w=1.2:g=3,\
acompressor=threshold=-18dB:ratio=3:attack=8:release=180,\
aecho=0.85:0.5:90|150:0.18|0.10,loudnorm=I=-16:TP=-1.5:LRA=11" \
  -ar 44100 -ac 2 audio/narration_v3.wav
```

اللي في السلسلة: قطع تحت ٧٠ هرتز وفوق ٩ كيلو، رفع ٣ ديسيبل عند ١١٠ هرتز (صدر الصوت)، كومبريشن ٣:١، إيكو قصير بيدي مساحة، وأخيرًا loudnorm على ‎-16 LUFS و‎-1.5 dBTP.

لو الصوت رفض يشتغل، البديل **ar-EG-SalmaNeural** على نفس الجهاز شغال (التفاصيل في قسم الأخطاء).

**الموسيقى والريح والهدير** بتتولّد برمجيًا بـnumpy/scipy، من غير أي عينة صوتية: باد متناغم في D minor بيتحول لـB flat major، طبقة ريح من ضجيج أبيض مفلتر، وهدير جيش بعيد بيتولّد بـfftconvolve مع reverb صناعي. كل الأصوات ٤٤١٠٠ هرتز ستيريو.

مستويات المزج في ملف المشهد: موسيقى ٠.٣٠ مع ducking لـ٠.٣٠ وقت الكلام، ريح ٠.٣٢، هدير ٠.٤٢، تعليق ١.٠.

---

## المرحلة ٤: الرندر

### ٤.١ Givemotion

محرك مفتوح المصدر (MIT، Copyright (c) 2026 Leonardo Grigorio ومساهمين) بياخد صفحة HTML/CSS/JS ويطلع فيديو حقيقي. مش موديل توليد فيديو: إحنا بنكتب الصفحة، وهو بيرسمها فريم فريم ويترجمها بـffmpeg.

التحقق اللي اتعمل قبل الدمج:

- الريبو `github.com/givemotion/givemotion` موجود، واللايسنس نصه MIT.
- نسخة npm ٠.١.٨، صفر اعتماديات وقت التشغيل.
- الكوميت اللي اشتغلنا عليه `6e0a75b` بتاريخ ٢٠٢٦-١٢-٠٦.
- `givemotion doctor` عدّى: لقى Chrome، وffmpeg بترميز software x264 (مفيش hardware encoding).

اختبار الدخان قبل أي فن: صفحة ١٩٢٠×١٠٨٠ / ٢٤fps / ٢ ثانية، طلعت MP4 بترميز h264، وffprobe أكد ٤٨ فريم ومدة ٢.٠٠٠ ثانية في ٥.٣ ثانية.

### ٤.٢ أوامر الرندر

```bash
# بناء الصفحة من JSON
python3 build_v3.py

# فحص سريع قبل أي رندر كامل: فريم واحد
node /path/to/givemotion/src/cli.js still scene_v3.html -t 5 -o screenshots/still_t5.png

# الرندر على نصفين، لأن الحد الزمني للأداة بيقتل الرندر الكامل
node /path/to/givemotion/src/cli.js render scene_v3.html -o render/v3_part1.mp4 --frames 0-120
node /path/to/givemotion/src/cli.js render scene_v3.html -o render/v3_part2.mp4 --frames 120-240

# الوصل بلا إعادة ترميز
cd render && printf "file 'v3_part1.mp4'\nfile 'v3_part2.mp4'\n" > v3concat.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i v3concat.txt -c copy scene_001_v3.mp4

# التحقق
ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames \
  -show_entries format=duration,size -of default=nw=1 scene_001_v3.mp4
```

المخرج المتحقق منه: `h264`، ١٩٢٠×١٠٨٠، ٢٤٠ فريم، `aac`، مدة ١٠.٠٢ ثانية، حجم ٤.٥ ميجا.

### ٤.٣ الأداء الحقيقي

| المرحلة | النتيجة |
|---------|---------|
| اختبار دخان (٤٨ فريم) | ٥.٣ ثانية، حوالي ٩ fps مع الترميز |
| أول رندر كامل (١٠ طبقات + طبقتين blend) | **٠.٣ fps**، أي ١٢ دقيقة، واتقتل عند ٣٥ فريم |
| بعد خبز الحبيبات والتوهج ودمج الطبقات | ٢.٣ fps |
| النسخة النهائية (٥ طبقات) | ٢.٢ fps، **٥٤.٧ ثانية لكل ١٢٠ فريم** |

السبب الحقيقي لبطء أول محاولة: طبقتين كاملتي الفريم بـ`mix-blend-mode` (حبيبات feTurbulence + توهج screen) كانت بتكلف حوالي ٣ ثواني للفريم على نواة واحدة. الحل: الحبيبات والتوهج اتعملوا مرة واحدة في الصور نفسها.

### ٤.٤ التحقق قبل التسليم

1. فريمات مستخرجة **من الـMP4 نفسه**، مش من الـHTML:

```bash
for t in 0.6 3.2 6.4 9.2; do
  ffmpeg -y -loglevel error -ss $t -i render/scene_001_v3.mp4 -frames:v 1 screenshots/v3_mp4_t${t}.png
done
```

2. فحص مستويات الصوت: `ffmpeg -i render/scene_001_v3.mp4 -af volumedetect -f null /dev/null`
3. نسخة مقارنة جنب النسخة القديمة:

```bash
ffmpeg -y -loglevel error -i render/scene_001_v2.mp4 -i render/scene_001_v3.mp4 \
  -filter_complex "[0:v]scale=960:540,setsar=1[a];[1:v]scale=960:540,setsar=1[b];[a][b]hstack=inputs=2[v]" \
  -map "[v]" -map 1:a -c:v libx264 -preset veryfast -crf 22 -c:a aac -b:a 128k -shortest \
  render/compare_v2_v3.mp4
```

4. البص بعينك على الفريمات. كل عيب اتصلح في المشروع ده اتلقط بالعين، مش بالكود: بلوك سما في الجبال، شريط فاتح زي بحيرة، بقعة فاتحة تحت رجل المحارب، محارب مظلم عن الخلفية.

---

## الأوامر كاملة بالترتيب

```bash
# ٠) البيئة
python3 -c "import PIL, numpy, scipy; print(PIL.__version__)"
node --version && ffmpeg -version | head -1

# ١) الصور: Muse، يدوي أو عبر المتصفح. المخرج في assets/muse/

# ٢) الطبقات
python3 tools/gen_layers_v3.py
#   layer_sky.png layer_mountains.png layer_plain.png layer_hill.png
#   layer_debris.png warrior.png warrior_head.png army.png

# ٣) الصوت
python3 tools/gen_audio.py            # music.wav wind.wav rumble.wav
bash    tools/gen_narration_v3.sh     # narration_v3.wav + ملف اختبار النطق

# ٤) البناء والرندر
python3 build_v3.py
node /path/to/givemotion/src/cli.js still scene_v3.html -t 5 -o screenshots/still.png
node /path/to/givemotion/src/cli.js render scene_v3.html -o render/v3_part1.mp4 --frames 0-120
node /path/to/givemotion/src/cli.js render scene_v3.html -o render/v3_part2.mp4 --frames 120-240
cd render && ffmpeg -y -loglevel error -f concat -safe 0 -i v3concat.txt -c copy scene_001_v3.mp4
```

---

## Lessons / أخطاء اتعلمناها

كل رفض أو فشل حصل في المشروع، بسببه وبالتصحيح. مفيش تجربة فاشلة متخفية هنا.

| # | اللي حصل | السبب | التصحيح |
|---|----------|-------|---------|
| ١ | المشهد الأول اترفض: «ده صورة حصلها زووم، مش زي Vinland Saga» | أصول مرسومة SVG/PIL + كاميرا من ١.٠ لـ١.٤٥ = تكبير على لوحة ثابتة | parallax حقيقي على أعماق مختلفة، وكاميرا هادية ١.٠ → ١.٠٨ |
| ٢ | Muse الجولة ١: الخلفيات طلعت شبه فوتوغرافية | وصف ستايل نصي بس، بلا مرجع صورة | ابعته صورة المحارب كمرجع واطلب «match its linework literally» |
| ٣ | Pollinations/flux: المحارب طلع فارس ٣D فانتازيا | سقف الموديل المجاني فانتازيا ٣D مش أنمي | اتساب. القرار: Muse هو مصدر الصور |
| ٤ | piper TTS اترفض من محمد | نطق عربي ضعيف | Edge TTS: `ar-EG-ShakirNeural` |
| ٥ | Edge TTS بيرفض `ar-EG-ShakirNeural` أحيانًا (`ConnectionClosedBeforeAudio`) | المشكلة في الصوت/الخدمة، مش في الـpipeline: نفس الجهاز ونفس اللحظة `ar-EG-SalmaNeural` شغالة | fallback لـ`ar-EG-SalmaNeural`، أو إعادة المحاولة بعد شوية |
| ٦ | توليد فيديو من Muse مرفوض | قيد منطقة دايم لمصر | الصور من Muse، والحركة عندنا |
| ٧ | الديبرس رجع على أبيض | Muse مبيصدّرش شفافية | ماسك من الأبيض + erosion + تنضيف لون عند الحافة |
| ٨ | جبال الجولة ٣ فيها شجر وصخر في المقدمة | البرومبت طلب خطوط أقسى، فالموديل ضاف عناصر مقدمة | جبال الجولة ٢ للطبقة البعيدة |
| ٩ | بلوك سما مستطيل في نص السما الشمال | قص الجبال على خط القمة سايب سما جوّه الطبقة | ماسك ألفا من السطوع/التشبع بدل القص الهندسي |
| ١٠ | شريط فاتح عبر الفريم بين السهل والجبال، بيقرأ كأنه بحيرة | سما السهل المتبقية | تخفيف تدريجي للشريط الفاتح بدل قطع حاد، مع حفظ الجيش بسطوعه |
| ١١ | أول رندر كامل: ٠.٣ fps واتقتل | طبقتين blend كاملتي الفريم (حبيبات + توهج) | خبز الحبيبات والتوهج في الصور، دمج الطبقات، chrome-headless-shell → ٢.٢ fps |
| ١٢ | الرندر الكامل بيتقتل بالحد الزمني | ٢٤٠ فريم × ٢.٢ fps أطول من سقف الأداة | نصفين ٠-١٢٠ و١٢٠-٢٤٠، وبعدها `concat -c copy` |
| ١٣ | الجيش البعيد كان بيتقص عند حافة الصورة | موضعه في اللوحة على أقصى اليمين (x ٠.٨٣ إلى ٠.٩٥) | تكبير السهل ١.٣١× وزحزحة ٩٥٠ بكسل شمال |
| ١٤ | المحارب شكله «ملزوق» وبقعة فاتحة تحت رجليه | مفيش ظل تلامس، والهايلايت الفاتح بيبان بين الرجلين | ظل تلامس أوسع وأغمق + خفض الهايلايتس المحروقة ٤٥٪ |
| ١٥ | المحارب مظلم عن الخلفية | تظليم ٢.٤٪ زيادة | رفع درجة واحدة بلا مبالغة |
| ١٦ | السهل مكبّر ١.٣١× فخامته أنعم من باقي الطبقات | التكبير لحل مشكلة موضع الجيش | مقبول ومعلن، مش مخفي |
| ١٧ | مفيش محاكاة قماش ولا مشي ولا lip sync | العباية والشعر مرسومين في الصورة نفسها | خطة في [MOTION.md](MOTION.md)، مش إنجاز |

---

## اللي هو خطة مش إنجاز

- **إصلاح السما المتسربة في الجبال والسهل (عيب ٩ و١٠ في الجدول فوق):** الإصلاح اتعمل في سكربت الطبقات واتشاف في لقطة مركبة، لكن رندر v4 النهائي ما اتأكدش قبل نهاية الجلسة. النسخة المسلّمة والموثقة هنا هي v3، وفيها العيبين.
- تحريك العباية والشعر: مرسومين في الصورة، فبيتحركوا مع الجسم بس (ميل ٠.٩ درجة + تنفس + لفة راس ٥.٤ درجة). الحل المقترح في [MOTION.md](MOTION.md).
- مفيش مشي، ولا lip sync، ولا محاكاة قماش حقيقية.
- الموديلات المجانية التانية (Pollinations/flux) سقفها فانتازيا ٣D، فمش بديل.
- الكود المرجعي اللي أنتج النسخة النهائية (`scene_v3.json`، `build_v3.py`، `tools/gen_layers_v3.py`) لسه مش في الريبو ده. الملف ده بيوثّق الطريقة والأرقام، مش أرشيف الكود.
