# الأصول: مواصفات كل صورة، وبرومبتها، واللي لازم يتعمل عليها

ستة أصول بس بتكوّن المشهد. كل واحد فيهم مطلوب بمواصفة مختلفة، وكلهم لازم يخرجوا بنفس الإضاءة ونفس البالِت.

المصدر: Muse (ميتا) على muse.ai، الحساب مجاني، صفر فلوس في كل الجولات.

---

## ١. جدول سريع

| # | الأصل | الأبعاد | الاتجاه | الجولة المعتمدة | الماسك المطلوب |
|---|-------|---------|---------|-----------------|----------------|
| ١ | سما غروب بسحب | ٢٠٤٨×١١٥٢ | أفقي 16:9 | ٣ | قص شريط الأرض السفلي بس |
| ٢ | سلسلة جبال | ٢٠٤٨×١١٥٢ | أفقي 16:9 | ٢ | إزالة سما الصورة على خط القمة |
| ٣ | سهل مفتوح بجيش بعيد | ٢٠٤٨×١١٥٢ | أفقي 16:9 | ٣ | قص عند الأفق + ماسك للشريط الفاتح |
| ٤ | تل صخري | ٢٠٤٨×١١٥٢ | أفقي 16:9 | ٣ | قص الشريط السفلي + خفض الهايلايت |
| ٥ | المحارب | ١١٥٢×٢٠٤٨ | رأسي | ١ (ونسخة ٣ شبهها) | فصل عن الرمادي المسطح + سبرايت راس |
| ٦ | ديبرس (عناصر أمامية) | ٢٠٤٨×١١٥٢ | أفقي 16:9 | ٣ | فصل عن الأبيض، عنصر عنصر |

المقاسات دي هي اللي Muse رجّعها فعلًا، مش مطلوبة في البرومبت. المطلوب في البرومبت هو النسبة (16:9 أو full body رأسي).

---

## ٢. الأصل ١: السما

**المواصفة:** سما غروب بسحب بس، مفيش أرض ومفيش عناصر على الأفق. كل كتلة سحاب شكل cel مسطح بحد حبر ظاهر، والإضاءة الدافية تحت على اليمين، وفوق باند أزرق رمادي مسطح.

**البرومبت المعتمد** (من الجولة ٣، ومعاه سطر الستايل المشترك):

```
STYLE: historical seinen anime film still, earthy muted palette (ochre, olive, dusty brown, slate
blue), hard-edged shadows, crisp ink linework, cinematic lighting, flat cel shading with subtle
painted texture, not glossy render, not 3D, not photorealistic, no bloom, no lens flare.

Use the warrior image you generated (layer 5) as the style reference and match its linework
literally: same ink contour weight, same flat cel masses with one hard shadow tone, same palette.
The last set was flat but too soft - the cloud edges and the ridge lines had no ink contour at all,
so it still read as soft painting.

1. SKY PLATE, 16:9 - dusk sky only. Each cloud mass a flat cel shape with a clear ink contour, ochre
light low on the right, flat slate blue upper band. No land, no figures.
```

**بعد التوليد:**
- قص شريط الأرض اللي في آخر الصورة.
- استخدمها كاملة على لوحة ٢٤٠٠×١٣٥٠.
- مفيش ماسك مطلوب غير ده.

**اللي بيحصل لو اتخطيت خطوة المرجع:** الجولة الأولى من نفس البرومبت (بلا مرجع) طلعت سما سحاب فوتوغرافي، مفيهاش خط حبر واحد.

---

## ٣. الأصل ٢: الجبال

**المواصفة:** سلسلة بعيدة، قمم مسننة، أفتح وأبرد من المقدمة، باند ضباب مسطح واحد. مفيش أي عنصر في المقدمة.

**البرومبت المعتمد** (جولة ٢، وهي اللي دخلت التركيب):

```
Please redo layers 1 to 4, using the warrior image you just made as the style reference: same ink
linework, same flat cel shading, same muted earthy palette, same dusk light.

2. MOUNTAIN RANGE, 16:9 - distant mountain range as flat cel silhouettes with ink linework on the
ridges, hazy and cooler than the foreground, simple lower band. No figures.
```

**بعد التوليد:**
- سما الصورة تتشال بماسك ألفا، مش بقص هندسي.
- الطريقة: لكل عمود، الصف اللي فيه أكبر هبوط في السطوع جوّه النطاق العلوي هو خط القمة، مع median + box smoothing، وبعدها ramp ناعم ٢٦ بكسل. السحب الغامقة فوق القمة مش بتتسرب.
- في صورة الجبال تحديدًا الضباب البعيد أفتح من السما، فاللون لوحده مش كافي: بيتضاف شرط مكاني إن الأرض هي الجزء المتصل بأسفل الفريم.

**تحذير مسجّل:** جبال الجولة ٣ فيها شجر وصخر في المقدمة، فمش صالحة كطبقة بعيدة. اتاخدت جبال الجولة ٢.

---

## ٤. الأصل ٣: السهل بالجيش

**المواصفة:** سهل جاف واسع، عشب قصير، وجيش بعيد في المسافة الوسطى كسيلويت غامق صغير بأعلام قليلة وضباب تراب على الأفق. مفيش عناصر مقدمة ومفيش شخصية رئيسية.

**البرومبت المعتمد** (جولة ٣):

```
3. OPEN PLAIN WITH DISTANT ARMY, 16:9 - plain as flat cel bands with an ink contour on the horizon
line, the army as tiny ink silhouettes with banners and one flat dust band. No foreground objects,
no main character.
```

**بعد التوليد:**
- يتقص عند أفقه هو، فمفيش سما من الصورة دي خالص.
- يتكبّر ١.٣١× ويتزحزح ٩٥٠ بكسل شمال، عشان الجيش ما يفضلش ملزوق في حافة الصورة.
- الألفا ramp طويل مع حارس سطوع بيحفظ الجيش صلب وهو بيذوب في الجبال.
- الثمن: التكبير بيخلي خامة السهل أنعم من باقي الطبقات. مقبول ومعلن.

**ملاحظة مهمة:** الجيش في الصورة الأصلية على أقصى اليمين (x من ٠.٨٣ لـ٠.٩٥، y ٠.٦٩). من غير إعادة تأطير بيستخبى ورا شريط التل. أي حد بيستخدم الأصل ده لازم يتحقق إن الجيش لسه في الكادر.

---

## ٥. الأصل ٤: التل

**المواصفة:** قمة تل صخري في المقدمة القريبة، حافة حجر متشقق، خصلات عشب جاف على القمة، والكاميرا من خلف القمة بالظبط. هواء فاضي فوق القمة عشان تتركب فوق السما.

**البرومبت المعتمد** (جولة ٣):

```
4. ROCKY HILLTOP, 16:9 - rocky crest as flat cel shapes with hard ink contours on the stone edges
(the way you did the rocks in the last one, keep that), dry grass tufts along the crest, empty air
above. No figures.
```

**بعد التوليد:**
- يتعكس أفقيًا: القمة تروح شمال، والأفق المفتوح يفضل يمين ناحية الجيش.
- يستخدم كشريط سفلي ٣٣٪ من الفريم، الأرض اللي المحارب واقف عليها.
- يتقفل على المحارب بـparallax 1.0، فمفيش انزلاق بين رجليه والصخر.
- الهايلايتس الكريمي المحروقة تتخفض ٤٥٪، عشان البقعة الفاتحة تحت رجليه ما تقرأش كبقعة بيضاء.

---

## ٦. الأصل ٥: المحارب

**المواصفة:** جسم كامل من الراس للقدمين، واقف، من ضهره بزاوية تلات أرباع، الوش مش ظاهر، عباية طويلة وتونيك طبقات بيتحركوا مع الريح، شعر طويل في الهوا، قماش وجلد مستهلكين، سيف بسيط على الوسط. معزول على خلفية رمادية مسطحة بظل تلامس ناعم بس، من غير أي مشهد، والجسم كله جوّه الفريم بهامش صغير.

**البرومبت المعتمد** (جولة ١، وهو اللي دخل التركيب لأن نسخة الجولة ٣ كانت شبهه):

```
5. THE WARRIOR, vertical full body - [STYLE]. One historical warrior standing still, full body head
to feet, seen from behind at a three-quarter back angle, face not visible, long dark robe and
layered tunic blowing in the wind, long hair moving in the wind, weathered cloth and leather, a
simple sword at the hip. Isolated on a plain flat mid-grey background with only a soft contact
shadow, no scenery, whole figure inside the frame with a little margin.
```

**بعد التوليد:**
- فصل عن الرمادي المسطح: لون الزوايا كمرجع، distance ramp، أكبر connected component، erosion ٢ بكسل، وتنضيف لون عند الحافة.
- تظليم ٢.٤٪ + rim light دافي ناحية الشمس.
- الراس تتقطع سبرايت منفصل بـ٢٤٪ من الطول، بـramp ناعم جدًا عشان لفة الراس ما تبانش كخط قص.
- ظل تلامس منفصل في الـHTML (مش من الصورة).

**القيد الجوهري:** العباية والشعر مرسومين في الصورة. مش بيتحركوا لوحدهم. التفاصيل والخطة في [MOTION.md](MOTION.md).

---

## ٧. الأصل ٦: الديبرس

**المواصفة:** عناصر منفصلة معزولة على أبيض، بلا مستوى أرضي وبلا منظور وبلا أفق: تلات أو أربع حزم عشب جاف، كام حجر وحصاة، ودوامة تراب واحدة. كل واحد منفصل عن التاني عشان يتقنّع لوحده.

**البرومبت المعتمد** (جولة ٣):

```
6. FOREGROUND DEBRIS, 16:9 - different approach this time. Give me isolated individual elements laid
out separately on plain white, no ground plane, no perspective, no horizon: three or four clumps of
dry grass, a few loose pebbles and small stones, and one dust swirl, all drawn with the same ink
linework as the warrior. They will be masked out one by one, so keep them apart from each other.
```

**بعد التوليد:**
- ماسك من الأبيض بـ`largest=False` (الشيت فيه ١١ عنصر، وأكبر component واحد كان هيضيّع الباقي).
- الحجارة بس اللي اتستخدمت، نسختين صغيرتين على الحد السفلي.
- حزم العشب ودوامة التراب اتسابوا برة: الدوامة على سكيل فورجراوند بقت شبه لولبية لبنية على الصخر.

**القيد:** مفيش تصدير شفافية من Muse، فالبرومبت بيطلب أبيض صريح عشان الماسك يبقى ممكن.

---

## ٨. سطر الستايل المشترك

السطر ده لازم يتحط حرفيًا في كل برومبت، ومن غير أي تغيير في الكلمات بين الصور:

```
STYLE: historical seinen anime film still, earthy muted palette (ochre, olive, dusty brown, slate
blue), hard-edged shadows, crisp ink linework, cinematic lighting, flat cel shading with subtle
painted texture, not glossy render, not 3D, not photorealistic, no bloom, no lens flare.
```

والإضاءة المشتركة: شمس واطية من اليمين، غروب، نفس البالِت في الستة.

---

## ٩. اللي مينفعش يبقى أصل

| المصدر | ليه مرفوض |
|--------|-----------|
| Pollinations / flux (المجاني) | المحارب طلع فارس ٣D فانتازيا، مش أنمي. سقف الموديل نفسه. |
| أي أصل فيه نص عربي | موديلات الصور بتخرج حروف مقلوبة أو مقطوعة. النص العربي طبقة مسطّرة بـHarfBuzz/libraqm. |
| صورة فيها الشخصية مكررة جوّه الخلفية | الطبقة الخلفية لازم تكون نظيفة من غير الشخصية، وإلا الـparallax بيكشف التكرار. |
| أصل واحد مدموج فيه كل حاجة | مفيش أعماق، فمفيش parallax، والنتيجة زووم على صورة، وهو أول رفض في المشروع. |

---

## ١٠. أصول لسه مطلوبة (خطة)

مش متولدة، ومكتوبة هنا كخطة صريحة:

1. **سلسلة ريح للمحارب:** ٤ إلى ٦ صور من نفس البرومبت باختلاف وصف الريح بس (اتجاه وسرعة)، يتقطّع عليهم بـcross-fade. الهدف: العباية والشعر يتحركوا من غير ما نرسمهم. التكلفة: صفر، نفس الريج.
2. **شرائط العباية:** مش أصل جديد، ده تقسيم للأصل الحالي لـ٤ إلى ٦ شرائط رأسية. التفاصيل في [MOTION.md](MOTION.md).
3. **زاوية تانية للمحارب** أو **جيش منفصل** كطبقة لو احتجنا لقطة أقرب. متولدة عند الطلب.
