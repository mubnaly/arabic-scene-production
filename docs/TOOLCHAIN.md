# TOOLCHAIN.md: الأدوات المعتمدة وسلسلة الصوت

كل أداة في الريبو ده مكتوبة هنا بأربعة أشياء: إيه هي، أمر تثبيتها المجرَّب، امتى تُستخدم، وامتى لا. والخامس الأهم: **السبب في وجودها**. الأداة اللي حد يشيلها لأنه مش عارفها بتضيّع شغل اتعمل مرة.

**قاعدة الإضافة:** أي أداة جديدة تُضاف هنا في نفس الجدول قبل ما تُستخدم في مشهد. الأداة اللي مش في الملف ده مش معتمدة، ولو استُخدمت في مشهد يُكتب في تقرير المشهد إنها كانت خارج القائمة.

**قاعدة الأرقام** هي نفسها في [NUMBERS.md](../NUMBERS.md): كل رقم هنا معلَّم **مقيس** (اتقاس فعلاً في التشغيل المذكور في القسم ٦)، أو **من مرجع** (مع رابطه)، أو **تقديري**.

---

## ٠. الجدول السريع

| الأداة | بتعمل إيه | التثبيت | تكلفة | محتاجة نت وقت التشغيل |
|--------|-----------|---------|-------|------------------------|
| **openverse** | مصدر صوت وصورة بترخيص CC0 بمحرك بحث وAPI | مفيش تثبيت، API + سكربت في الريبو | مجاني | آه |
| **real-sfx** | يلاقي لحظات الحركة في الفيديو ويحط تسجيلات حقيقية على الفريم الصح | نسخ مجلد السكيل | مجاني (سكربتاته MIT) | لأ |
| **earshot** | يسمع الصوت ويوصفه بالأرقام (realness / sync / loudness / timeline)، وبيولّد أصوات | `pip install` | مجاني (MIT) | لأ في الأساسيات، آه في `listen` |
| **HyperFrames** | HTML ← MP4 بـheadless Chrome + FFmpeg، ومنافس لـRemotion | `npx hyperframes` | مجاني (Apache-2.0)، وفيه خطة Pro مدفوعة | آه أول مرة |

---

## ١. السلسلة الثابتة: أي فيديو يعدي على تلات مراحل

القرار اللي استقر عليه الشغل: الصوت مش "حاجة تتضاف في الآخر"، هو مرحلة بتعدي على تلات بوابات بالترتيب. أي مرحلة تتقفز، المشهد ما يتسلّمش.

```
١. مصدر مرخّص     openverse: تسجيل حقيقي بترخيص CC0، والترخيص يتأكد من صفحة المصدر
٢. على الفريم     real-sfx: يحدد اللحظة اللي محتاجة صوت، ويحط المؤثر عليها، ويسيب الموسيقى والصوت الأصلي
٣. تحقق بالأرقام  earshot + ffmpeg: حقيقي ولا متولّد، متزامن ولا لأ، اللاودنس والذروة
```

### المرحلة ١: مصدر مرخّص

```bash
# بحث صوت CC0
python3 tools/openverse_cc0.py search audio "wooden door slam" --limit 5 --json > work/results.json

# تنزيل الملف اللي عايزه (بيكتب manifest.json فيه sha256 والترخيص والمنشئ)
python3 tools/openverse_cc0.py download --from work/results.json --pick 1 --out sfx/

# تحقق بعدين: كل ملف موجود، والـsha256 مطابق، والترخيص cc0
python3 tools/openverse_cc0.py audit sfx/
```

### المرحلة ٢: الصوت على الفريم الصح

**قاعدة التوقيت: الـcues تُقاس من الفريمات، مش تُحسب من الحساب.** في مشهد مقيس، دورة الحركة كانت بتتفاوت بين ١٫٠٤٢ و١٫٠٨٤ ثانية، والحساب النظري زحّ الصوت ٤٠–٦٠ مللي في التبادلات المتأخرة. خُد لحظات الاصطدام من الـsheet أو من فرق الفريمات، مش من معادلة.

```bash
# ملاحظة: --out بياخد اسم فولدر مش اسم ملف. الفولدر بيتعمل جواه moments.json و frames/
python3 scripts/find_moments.py render.mp4 --out work/moments --fine

python3 scripts/suggest_cues.py work/moments/moments.json --out work/cues.json --ui uisfx

python3 scripts/mix.py work/cues.json --out render_sfx.mp4 --target-lufs -14 --stems
```

### المرحلة ٣: التحقق بالأرقام

```bash
# قياسات موضوعية بدون موديلات
earshot measure render_sfx.mp4

# وصف الصوت بالأحداث والتزامن (يحتاج listen extra)
earshot timeline render_sfx.mp4

# صمت ميت داخل مشهد فيه صوت (البوابة ٣ في AGENT.md)
ffmpeg -hide_banner -nostats -i render_sfx.mp4 -af silencedetect=n=-50dB:d=0.3 -f null -

# اللاودنس والذروة الحقيقية (البوابة ٧ في AGENT.md)
ffmpeg -hide_banner -nostats -i render_sfx.mp4 -af ebur128=peak=true -f null -
```

**النتيجة المقيسة على مشهد ٣ ثواني (1080p، 24fps):** ست مؤثرات CC0، والتزامن ٤/٤ cues عندهم onset خلال ٤٠ مللي ثانية (الوسيط ١٨ms، الصدفة ٣٢٪)، و`p_real` 0.97 للمزيج النهائي و0.96 لتراك المؤثرات، والـloudness **−20.1 LUFS** بذروة حقيقية **−1.8 dBTP**. التفاصيل في جدول القسم ٦.

**−14 هدف الفيلم المدمج، مش لكل مشهد.** يوتيوب بيطبّع على حوالين −14، فالفيلم ككل بيتسلّم −14 والمشاهد بتتوازن نسبة لبعضها، ومشهد SFX-فقط على −17 لـ−20 سليم. متحاولش توصّل مشهد لوحده لـ−14 بالـlimiting.

**ملاحظة على الـ−14 LUFS:** مشهد ٣ ثواني مش بيوصلها. الماستر محكوم بالـtrue peak والـcrest عالي، وكل ما ترفع البيد الصوت بيطلع أهدى. الهدف ده محتاج مشهد أطول أو بيد صوتي ثابت، ومتعتبرش الفرق ده فشل في المكس.

### الأمر الواحد: `tools/sfx_chain.py`

بيربط المراحل التلاتة في أمر واحد: بيدوّر في المكتبة، ولو الصوت مش موجود بيروح openverse (CC0 بس) وينزّله ويفهرسه، يحط بـreal-sfx، ويقيس بـearshot.

```bash
export SFX_REAL_DIR="$HOME/skills/real-sfx"      # مجلد سكيل real-sfx
export SFX_PY="$HOME/venv/bin/python"            # python فيه numpy/soundfile
export EARSHOT_BIN="$HOME/venv/bin/earshot"      # earshot
export SFX_LIB="$HOME/sfx-library"               # المكتبة (نفسها المسجلة في real-sfx)

python3 tools/sfx_chain.py --video film.mp4 --cues cues.json --out out/film --name film
```

شكل `cues.json`: قائمة، كل عنصر فيه `t` (الثانية اللي بيحصل فيها الحدث) و`sound` (اسم الصوت بالكلام) و`role` (`whoosh` / `hit` / `foley` / `ambience`)، وأي إعدادات إضافية زي `gain_db` و`loop_to` و`pitch`.

اللي بيكتبه في `--out`: `<name>_sfx.mp4` (الفيديو بمساره الأصلي والصوت الجديد)، `<name>_sfx_track.wav` (تراك المؤثرات لوحده)، `report.md` (كل القياسات)، `credits.csv` (الترخيص والمنشئ ورابط المصدر لكل تسجيل)، `sheet.png`، و`cues_used.json` (الكيوهات اللي اتحطت بالظبط، عشان تتكرر).

**حاجات لازم تعرفها:**

- الافتراضيات مش بتشاور على `/tmp` خلاص: السكربتات بتقرا `SFX_STACK_HOME` (الافتراضي `~/.local/share/sfx-stack`)، و`tools/setup_audio_stack.sh` هو اللي بيجهّز المكان ده من الصفر (تثبيت مجرَّب: ٧٩ ثانية). لو عايز مكان تاني، اضبط `SFX_STACK_HOME` قبل التثبيت وقبل التشغيل.
- `SFX_LIB` لازم يكون **نفس** المكتبة المسجلة في real-sfx (`python3 scripts/setup.py init --library main="$SFX_LIB" --index`). لو اتنين مختلفين، التنزيل بيحصل في مكان والبحث بيدوّر في مكان تاني، وبترجع بـ«nothing found» والملف موجود على الديسك.
- اسم الصوت بيتطابق مع أسماء ملفات المكتبة. لو التسجيل اللي اتنزّل اسمه مش فيه كلمة الـcue، السكربت بياخد الملف اللي نزّله للتو بدل ما يقول مش موجود. (اتصلحت بعد ما التجربة وقعت فيها)
- `tools/bed.py` بيدفع الصوت ناحية −14 ببيد ثابت، بس مش بيوصلها على المكتبة الحالية. تفاصيله في القسم ٧.

**اللي اتأكد هنا:** المرحلتين ١ و٢ (البحث في المكتبة، السحب من openverse، الفهرسة، والمكس) اتعادوا على مقطع ٣ ثواني بكيوهين: اتنزّل صوتين من openverse، واتعمل MP4 + تراك المؤثرات، والـloudness −20.6 LUFS بذروة −1.8 dBTP. المرحلتين ٣ و٤ (`earshot timeline/realness/sheet`) محتاجين `listen` extra، واتأكدوا في التشغيل الكامل على المشهد العشري (٢٨ cue في ٦٨ ثانية).

---

## ٢. openverse

**إيه هي:** محرك بحث لميديا مرخصة بشكل مفتوح، تابع لمشروع WordPress وخلفه Creative Commons. بيجمع صور وصوت من مستودعات عامة، وفيه API مجاني. الصوت فيه تسجيلات حقيقية من Freesound وغيرها.

**التثبيت:** مفيش. الـAPI بيتكلم HTTPS، والسكربت المساعد في الريبو: [tools/openverse_cc0.py](../tools/openverse_cc0.py).

**الأمر:**

```bash
# بحث (بيفلتر CC0 على السيرفر وعلى العميل)
python3 tools/openverse_cc0.py search audio "wind" --limit 3
python3 tools/openverse_cc0.py search image "desert" --limit 3 --json > results.json

# تحميل نتيجة واحدة وكتابة سجل الترخيص جانبها
python3 tools/openverse_cc0.py download --from results.json --pick 1 --out sfx/

# إعادة التحقق وكتابة credits.csv
python3 tools/openverse_cc0.py audit sfx/
```

`download` بيكتب `manifest.json` فيه لكل ملف: `sha256` و`license` و`creator` و`provider` و`source_url`. و`audit` بيعيد حساب الـsha256 ويتأكد إن الترخيص لسه cc0، ويكتب `credits.csv` اللي بيتحط في credits أي فيديو بيستخدم الأصوات دي. (متحقق: ملف سليم رجع `ok`، وملف اتغير بايت واحد رجع `sha256 مختلف` وخرج بكود ١)

**تفاصيل لازم تعرفها قبل ما تستخدمها:**

| الحاجة | التفصيل |
|--------|---------|
| مسارات الـAPI | `https://api.openverse.org/v1/audio/` و`https://api.openverse.org/v1/images/`. لاحظ: `audio` مفرد و`images` جمع. الواحد بياخد 404. (مقيس) |
| فلتر الترخيص | باراميتر `license=cc0`. السكربت بيرفض أي نتيجة ترخيصها مش CC0 حتى لو الـAPI رجّعها. |
| الترخيص مش متحقق | openverse نفسه بيقول: «Openverse does not verify licensing information for individual works». يعني الفلتر على الـAPI مش ضمان. **راجع صفحة المصدر لكل ملف قبل الاستخدام.** (من مرجع: <https://openverse.org/about>) |
| الـrate limit مجهول على المجهول | الهيدرز الفعلية بترجّع `100/min` burst و`1000/day` sustained للاستخدام بدون تسجيل. (مقيس من الهيدرز، ١١ ديسمبر ٢٠٢٦) |
| العدد المعلن مقصوص | `result_count` رجع `240` لكل استعلام عريض اتجرب، و`0` لاستعلام ملهوش نتايج. يعني ٢٤٠ سقف معلن مش عدد حقيقي. (مقيس) |
| الصوت معاينة مش أصل | كل ملفات Freesound بتيجي من `cdn.freesound.org/previews/...mp3`، مش الـWAV الأصلي. مناسب لمؤثر خفيف تحت الصورة، مش مناسب لصوت بطل في المقدمة. (مقيس) والأصل الـWAV بيتطلب مفتاح API من Freesound، يعني الماستر يتجاب من `source_url` بإيدك. |

**امتى تستخدمها:** أول ما تحتاج تسجيل حقيقي مش عندك في المكتبة: خطوات، أبواب، رياح، معدن، حشد.

**امتى متستخدمهاش:** كمكتبة موسيقى (مش كده)، ولا لما الصوت هو أهم حاجة في المشهد (وقتها الأصل من Freesound نفسه أو تسجيل عندك). ومتستخدمهاش من غير مراجعة صفحة المصدر.

---

## ٣. real-sfx (Clipwing)

**إيه هي:** سكيل لـClaude Code بياخد فيديو، يلاقي اللحظات اللي محتاجة صوت، يختار تسجيل حقيقي من مكتبتك، ويحطه على الفريم بالظبط، ويسيب الصوت والموسيقى في حالهم. بيرجع MP4 جديد + تراك المؤثرات لوحده + تقرير بكل صوت راح فين. **سكربتاته MIT**، ومعه ٧٨ صوت واجهة CC0 بس ([README السكيل](https://github.com/Clipwing/skills/tree/main/skills/real-sfx)).

**التثبيت:** مش محتاج Claude Code لتشغيل السكربتات. نزّل الريبو، وكل الأوامر من جوّه مجلد السكيل:

```bash
git clone https://github.com/Clipwing/skills.git clipwing-skills
cd clipwing-skills/skills/real-sfx
python3 scripts/setup.py check
```

`check` بيرجع حالة كل أداة ومكتبة. اللي اتقاس عندنا: ffmpeg 8.1.3 وffprobe وnode 22.23.5 وnpm 10.9.9 وpython 3.10.12 كلهم `ok`، و`uisfx ok`، و`index MISSING` قبل بناء الفهرس. (مقيس)

**بناء مكتبة من أصوات openverse:**

```bash
python3 scripts/setup.py init --library main="<مجلد الأصوات>" --uisfx --index
python3 scripts/setup.py check
```

**الأوامر اللي بتستخدمها فعلاً:**

| الأمر | بيعمل إيه | ملاحظة |
|-------|-----------|--------|
| `find_moments.py video --out <فولدر> [--fine] [--max] [--fps] [--scene] [--roi] [--from] [--to]` | يلاقي لحظات الحركة والقطع | **`--out` اسم فولدر**، بيتعمل جواه `moments.json` و`frames/`. تمريره كاسم ملف بيكسر الخطوة اللي بعده. (مقيس) |
| `suggest_cues.py moments.json --out cues.json [--ui uisfx] [--density] [--min-gap] [--beats]` | يحوّل اللحظات لكيوهات بأصوات من المكتبة | |
| `build_index.py` | يرتب المكتبة بـroles: whoosh / hit / foley / ambience | بعد إضافة أي أصوات جديدة، قبل المكس |
| `mix.py cues.json --out out.mp4 [--target-lufs] [--stems] [--duck] [--voice-safe] [--plan]` | محرك التركيب: يحط المؤثر على الفريم بـanchor (peak/arrive/start)، مستوى لكل role، يصلّح mono anti-phase، بيعمل loudnorm، وبيرجّع MP4 + SFX stem لوحده + resolved JSON | `--plan` يوري الخطة قبل التنفيذ |

**اللي اتقاس:** فيديو صناعي (testsrc وtestsrc2) رجّع **صفر لحظات**. الأداة عايزة تصوير حقيقي فيه حركة، مش نمط متحرك. (مقيس)

**امتى تستخدمها:** أي مشهد فيه حركة أو تصادم أو باب بيتقفل، ومحتاج الصوت يقع على الفريم الصح مش على الثانية التقريبية.

**امتى متستخدمهاش:** لو مكتبتك فاضية (٧٨ صوت واجهة بس مش مكتبة مؤثرات)، أو لو الصورة ثابتة مفيش فيها لحظات، أو لو المشهد فيه كلام وعايز تتحكم في الـducking بنفسك.

---

## ٤. earshot (Leonxlnx)

**إيه هي:** أداة بتدّي الـagent ودان. بتولّد أصوات من كتالوج (٩٢٢ تصميم)، وبتسمع أي ملف صوت موجود وتوصفه: إيه ده، بيشبه الوصف ده قد إيه، حقيقي ولا متولّد بالكود، وإيه أحداث التراك والفروق الزمنية واللاودنس. CLI وPython وMCP server. **MIT**، Python 3.10+، CPU بس.

**التثبيت (الأساسي، بيولّد ويقيس قياسات بسيطة):**

```bash
python3 -m venv .venv
.venv/bin/pip install "earshot @ git+https://github.com/Leonxlnx/earshot"
.venv/bin/earshot --help
```

التركيب ده اتقاس: **14.6 ثانية**. (مقيس)

**الإضافات (extras) وأسماؤها مش تخمين:**

```bash
# القياسات الموضوعية: librosa
.venv/bin/pip install "librosa>=0.10"

# السماع بالموديلات: realness / timeline / sheet / critique / match
.venv/bin/pip install "earshot[listen] @ git+https://github.com/Leonxlnx/earshot"
```

من غير الإضافة، الأمر بيقول لك بالنص إيه الناقص:

```
earshot measure: error: earshot measure needs librosa, which the base install of earshot leaves out
earshot realness: error: earshot realness needs torch, transformers, librosa ... (the listen extra)
```

**الأوامر المهمة:**

| الأمر | بيعمل إيه | محتاج listen؟ |
|-------|-----------|----------------|
| `earshot make "<وصف>" -o out.wav` | يولّد صوت من الكتالوج بالكود | لأ |
| `earshot realness file` | رقم `p_real`: حقيقي/منتج مقابل متولّد بالكود | آه |
| `earshot timeline file --cues` | أحداث + فروق التزامن + لاودنس | آه |
| `earshot measure file` | LUFS وtrue peak وnoise floor والنطاقات | لأ (librosa) |
| `earshot describe file` | وسوم بكلمات مع z-score لكل وسم | آه |
| `earshot sheet file` | صورة PNG معلَّمة: فريمات + سبكتروجرام + أحداث + تزامن | آه |
| `earshot match / rank / find / compare / ab` | مطابقة وصف، ترتيب ملفات، أحسن لحظة في تسجيل طويل، مقارنة | آه |
| `earshot mcp` | MCP server (stdio) للـagents | حسب الأمر |
| `earshot doctor` | فحص التثبيت والموديلات وإعدادات الـCPU | لأ |

**الموديلات:** أول أمر سماع بينزّل موديلين من HuggingFace مرة واحدة: CLAP حوالي **776 ميجا** وAST حوالي **346 ميجا**. (`earshot doctor --fetch` بينزّلهم قبل الشغل، وبيرفض التنزيل لو فيه فلاج أوفلاين.)

**اللي اتقاس:** `earshot make "a heavy wooden door slam" -o door.wav` رجّع `boom/door (0.29 s, peak at 0.12 s, -17 LUFS, clean)` وقال صريح إن كلمة "heavy" مش متبوعة لأن الصوت مش بيتحكم في قسوته. (مقيس)

**حد مهم: `realness` إدراكي مش إثبات مصدر.** في التشغيل الكامل، ملف `friction-sand` وهو تسجيل CC0 حقيقي من Freesound اتقرأ `p_real=0.04` واتوصف «likely code-synthesized»، لأن الأداة بتسمعه زي filtered noise. يعني الرقم ده بيوصف شكل الصوت مش أصله. **شغّله على كل ملف مصدر لوحده قبل ما تدخله المكتبة، ومتاخدش رقم المزيج كإثبات إن المزيج كله تسجيلات.** (مقيس)

**حد كمان: تصنيف الأقسام مش موثوق.** earshot وصف مشهد قتال مفيهوش موسيقى بأنه «minimal electronic music». التصنيف الوصفي يتقرأ كاحتمال، والأرقام (onset / realness / LUFS) هي اللي يُعتمد عليها. (مقيس)

**امتى تستخدمها:** كبوابة تحقق قبل التسليم: هل الصوت ده تسجيل حقيقي ولا متولّد، هل واقع على الفريم، اللاودنس والذروة فين. وكذلك لما تحتاج صوت مش موجود في أي مكتبة، فتولّده وتعلّم في التقرير إنه متولّد.

**امتى متستخدمهاش:** مش بديل عن التسجيل الحقيقي لما التسجيل موجود. ولو الـ`make` هو المصدر الأساسي للصوت في مشهد واقعي، ده يخالف روح السلسلة (مصدر حقيقي الأول). ومتاخدش `p_real` كحكم على المصدر: تسجيل حقيقي ممكن يتقرأ متولّد لو شكله زي noise. وعلى جهاز صغير، `listen` بينزّل torch وموديلات بحجم حوالي ١٫١ جيجا، فشغّل `earshot doctor` الأول.

---

## ٥. HyperFrames (HeyGen)

**إيه هي:** أداة بتاخد تركيبة HTML وترندرها MP4 عن طريق headless Chrome وFFmpeg. منافس مباشر لـRemotion اللي شغالين بيه، بس من غير React. النسخة `0.10.33`، ترخيص **Apache-2.0**، الريبو: <https://github.com/heygen-com/hyperframes>. (النسخة والترخيص مقيسين من `npm view`)

**التثبيت والتشغيل (كل الأوامر دي اتجربت):**

```bash
# ١. النسخة (بدون تثبيت دائم، npx بيجيبها)
npx -y hyperframes@0.10.33 --version        # -> 0.10.33

# ٢. مشروع جديد
npx -y hyperframes@0.10.33 init my-project --non-interactive --example blank

# ٣. جوّه المشروع: فحص ثم رندر
cd my-project
npm run check      # -> Check passed, 0 errors
npm run render     # -> renders/<name>_<date>.mp4
```

**اللي اتقاس:** مشروع `blank` مدته ١٠ ثواني اترندر في **16.5 ثانية**، والناتج **29 كيلوبايت** (فيديو أسود فاضي، فالحجم مش مؤشر على حاجة، والوقت مش مؤشر على مشهد حقيقي). (مقيس)

`init` بيعمل جوه المشروع `AGENTS.md` و`CLAUDE.md` و`hyperframes.json` و`index.html` و`meta.json` و`package.json`، والـ`package.json` بيثبّت النسخة في سكربتاته. (مقيس)

**تحذير الرندر:** أول رندر طلع بمسار أبطأ اسمه screenshot capture وقال:

> Screenshot capture (slower): BeginFrame did not run. Needs chrome-headless-shell and no --resolution upscale.

يعني الرندر شغال، بس فيه مسار أسرع بيتفعّل لو البيئة فيها `chrome-headless-shell`. متعتبرش التحذير ده فشل، بس متقارنش وقته بوقت رندر تاني أخد المسار السريع. وعلى ماكينة من غير GPU، التحذير ده معناه إن التركيبات التقيلة ممكن تتعلق.

### ٥.١ المقارنة المقيسة مع Remotion

المقارنة اتعملت على نفس الماكينة، مشهد ١٠ ثواني 1080p بمعدل 24 إطار في الثانية (٢٤٠ فريم):

| المقياس | HyperFrames 0.10.33 | Remotion (مشهد المحارب) |
|---------|---------------------|--------------------------|
| وقت الفريم | **٠٫٣ ثانية** | **٢٫١ ثانية** |
| وقت المشهد | ٧٢ ثانية لـ٢٤٠ فريم | يقاس بنفس الطريقة |
| الثبات (determinism) | نفس الـmd5 في تشغيلين، و٢٤٠/٢٤٠ فريم متطابقة بـ`framemd5` | ٢٤/٢٤ فريم |

(مقيس، تشغيل مقارنة على نفس الماكينة)

**الخلاصة العملية:**

- **Remotion يفضل** لشغل 3D وWebGL، وللمشاريع القائمة اللي شغالة عليه.
- **HyperFrames يفضل** للحاجات الجديدة المسطحة: تايبوجرافي، موشن جرافيك، ومشاهد الوضعيات (pose scenes).
- **عيب حقيقي في HyperFrames:** مفيش component model. كل عنصر `<img>` يتكتب في الـHTML بإيدك، وكل عنصر متوقّت يتعلن بـ`data-start` و`data-duration`. وقواعد الـlint بتمنع حاجات مش بديهية: ممنوع CSS transform على عنصر GSAP بيحركه، وممنوع `autoAlpha` على `.clip`.
- **ميزة عملية فيه:** `check` و`snapshot` بيدّوا حكم فوري قبل الرندر. الـcontact sheet لقط باج فعلي (فريم أسود لحظة تبديل الوضعية) قبل الرندر، مش بعده.

**امتى تستخدمها:** كرندر بديل لتركيبة HTML مسطحة، وللحاجات الجديدة من نوع تايبوجرافي وموشن جرافيك ومشاهد وضعيات.

**امتى متستخدمهاش:** في شغل 3D أو WebGL (ده مكان Remotion)، ومتستبدلش بيها خط الإنتاج الحالي في نص مشهد شغال. ومتعتبرهاش بديل عن تحضير الطبقات أو عن محرك الخطوط العربي، اللي بيفضل مسؤول عن كل حرف على الشاشة ([docs/05-arabic-text.md](05-arabic-text.md)).

**السكيلز اللي بتتثبت معاه:**

```bash
npx -y skills add heygen-com/hyperframes --agent '*' -y
```

بيتثبتوا في `./.agents/skills/` وبيبقوا متاحين لـClaude Code وCodex وغيرهم. اللي اتثبت: `hyperframes` و`hyperframes-cli` و`hyperframes-registry` و`media-use` و`reverse-any-video` و`style-sampling` و`remotion-to-hyperframes` و`figma` و`slideshow`. (مقيس)

**reverse-any-video:** الأمر بيفتح مشروع HyperFrames من فيديو موجود ويتحقق منه فريم بفريم.

```bash
npx -y hyperframes@0.10.33 auth status     # -> Not signed in to HeyGen
npx -y hyperframes@0.10.33 reverse start in.mp4 --dir proj
```

اللي اتقاس: `reverse start` بيرجّع بيانات الفيديو (probe: الأبعاد، الـfps، عدد الفريمات، مدة الصورة) وبعدين بيوقف على `signed_in: false` و`plan: null` ويطلب تسجيل دخول HeyGen. ونص السكيل نفسه بيقول: «Reverse is a HyperFrames Pro feature». يعني **`reverse-any-video` محجوب على خطة Pro المدفوعة**، وأول أمر بيشتغل وبيقف عند الحساب. (الأمر مقيس؛ الحجب من نص السكيل)

**القاعدة عندنا: مفيش دفع ولا خطة Pro.** يعني `reverse-any-video` تتجرب مرة، ولو وقفت على حساب مدفوع، تتوقف وتتكتب في التقرير إنها محجوبة، مش تدفع.

**امتى تستخدمها:** كرندر بديل لتركيبة HTML، ولتجربة `reverse-any-video` على مرجع بصري.

**امتى متستخدمهاش:** متستبدلش بيها خط الإنتاج الحالي في نص مشهد شغال. ومتعتبرهاش بديل عن تحضير الطبقات أو عن محرك الخطوط العربي، اللي بيفضل مسؤول عن كل حرف على الشاشة ([docs/05-arabic-text.md](05-arabic-text.md)).

---

## ٦. سجل التحقق

كل حاجة هنا اتجربت فعلاً في **١١ ديسمبر ٢٠٢٦** على Linux، Node 22.23.5، npm 10.9.9، ffmpeg 8.1.3، Python 3.10.12.

| الأداة | الأمر | النتيجة |
|-------|------|---------|
| openverse | `openverse_cc0.py audio "door slam" --limit 3` | ٣ نتايج كلها CC0 من Freesound، بمسارات `previews/*.mp3` |
| openverse | `openverse_cc0.py image "desert night" --limit 2` | نتيجتين CC0، مسار `images` جمع (المفرد بيرجع 404) |
| openverse | `curl -D -` على `/v1/audio/` | هيدرز: `100/min` burst، `1000/day` sustained |
| real-sfx | `scripts/setup.py check` | ffmpeg/ffprobe/node/npm/python كلهم ok، `uisfx ok`، `index MISSING` |
| real-sfx | `find_moments.py` على testsrc وtestsrc2 | **٠ لحظات**. محتاج تصوير حقيقي |
| real-sfx | `suggest_cues.py` على ملف لحظات فاضي | ٠ كيوهات، ومكتوب في التقرير إن أول ثانيتين فيهم صوت |
| earshot | `pip install "earshot @ git+..."` | 14.6 ثانية، و`earshot --help` بيشتغل |
| earshot | `earshot make "a heavy wooden door slam"` | `boom/door (0.29 s, -17 LUFS, clean)` |
| earshot | `earshot measure` بدون extras | بيرفض ويقول محتاج `librosa>=0.10` |
| earshot | `earshot realness` بدون extras | بيرفض ويقول محتاج torch وtransformers وlibrosa |
| openverse + real-sfx | سلسلة كاملة على مشهد ٣ ثواني (1080p/24fps) | ٦ مؤثرات CC0، كلها recordings حقيقية، والـMP4 الناتج مطابق للأصل بايت ببايت (stream copy، نفس md5)، الصوت بس اللي اتضاف |
| real-sfx | `mix.py` على ٤ كيوهات | التزامن: ٤/٤ onset خلال ٤٠ms (الوسيط ١٨ms، الصدفة ٣٢٪). الفروق: +17 / +31 / +4 / −19ms |
| earshot | `realness` على الـMP4 النهائي وعلى SFX stem | p_real 0.97 للمزيج، 0.96 للتراك |
| earshot | `measure` | −20.1 LUFS، true peak −1.8 dBTP |
| earshot | `describe` على المزيج | fast whoosh (z+3.4)، cloth whipping (z+3.1)، stick swung fast (z+3.0) |
| earshot | أول أمر سماع | نزّل CLAP 776MB وAST 346MB مرة واحدة |
| earshot | `realness` على ملف `friction-sand` (CC0 حقيقي) | p_real=0.04 «likely code-synthesized»: الأداة بتغلط في المصدر |
| openverse | helper: `search` ثم `download` ثم `audit` | manifest فيه sha256 وlicense وcreator وsource_url، و`audit` رجع `ok`، وبعد تغيير بايت واحد رجع `sha256 مختلف` وخرج بكود ١ |
| openverse | الموديول عن طريق الاستيراد (نفس توقيع `sfx_chain`): `search` / `get` / `audit` | ٥ نتايج CC0، تنزيل وكتب manifest، و`audit` على شجرة مكتبات بـ٠ مشاكل |
| sfx_chain | المرحلتين ١–٢ على مقطع ٣ ثواني بكيوهين | نزّل صوتين CC0 من openverse، فهرستهم، وطلع MP4 + تراك مؤثرات: −20.6 LUFS، −1.8 dBTP |
| sfx_chain | cue اسمه مش في اسم الملف (`stick clack`) | بعد التصليح: استخدم الملف اللي نزّله وكمّل المكس، بدل «nothing found» والملف موجود |
| bed.py | على نفس المقطع (٣ ثواني) | رفض بإجابة صريحة: مفيش room tone ثابت في المكتبة، والفيلم اتسلّم على −19.7 LUFS |
| السلسلة كاملة | مشهد ١٠ ثواني 1080p/24fps، ٢٨ حدث | ٢٧ cue متزامن: **٨٥٪ onset خلال ٤٠ms** (الصدفة ٢٠٪)، ١٠٠٪ خلال ١٠٠ms، الوسيط **١٤ms**. الكثافة 2.8 حدث/ثانية |
| earshot | `realness` على المشهد العشري | p_real **0.95** في ٣ نوافذ، مفيش نافذة مائلة للتوليد |
| earshot | `measure` على المشهد العشري | **−17.6 LUFS**، true peak **−1.5 dBTP**، LRA **1.8 LU** |
| earshot | `timeline` أقوى الأحداث | 0:00.22 خطوة +38dB، 0:04.52 whoosh +33dB، 0:02.41 +29dB |
| earshot | `timeline` تصنيف الأقسام | وصف مشهد قتال مفيهوش موسيقى بـ«minimal electronic music»: التصنيف مش موثوق |
| HyperFrames | `npx hyperframes@0.10.33 --version` | 0.10.33 |
| HyperFrames | `init ... --example blank` + `npm run check` | المشروع اتعمل، والفحص `0 errors` |
| HyperFrames | `npm run render` | ١٠ ثواني في 16.5 ثانية، بتحذير مسار screenshot capture |
| HyperFrames | `skills add heygen-com/hyperframes --agent '*' -y` | ٩ سكيلز في `./.agents/skills/` |
| HyperFrames | `reverse start` على فيديو تجريبي | رجّع probe الفيديو، ووقف على `signed_in: false`، والسكيل بيقول إنه ميزة Pro |
| HyperFrames ضد Remotion | مشهد ١٠ ثواني 1080p/24fps على نفس الماكينة | HyperFrames ٠٫٣ ث/فريم (٧٢ ثانية للمشهد)، Remotion ٢٫١ ث/فريم |
| HyperFrames ضد Remotion | رندرين لنفس المدخلات | HyperFrames نفس الـmd5 و٢٤٠/٢٤٠ فريم، Remotion ٢٤/٢٤ فريم |
| ffmpeg | `ebur128=peak=true` و`silencedetect` | بيشتغلوا على wav وmp4 |

---

## ٧. اللي لسه مش متحقق منه

مكتوب هنا صريح، عشان اللي بعدي ما يبنيش على حاجة مش متأكد منها.

1. **`earshot[listen]` على جهاز صغير:** الإضافة بتنزّل torch والموديلات (حوالي ١٫١ جيجا أول مرة)، والتحليل اشتغل عندنا على CPU واحد، بس مش مقيس على جهاز بذاكرة أقل من ٢ جيجا. شغّل `earshot doctor` الأول، و`earshot doctor --fetch` لو عايز تنزّل الموديلات قبل الشغل.
2. **`npx skills add` غير تفاعلي:** الأمر اشتغل بـ`--agent '*' -y` في فولدر فاضي. من غير الفلاجين دول بيطلب TTY.
3. **الأصل الـWAV من Freesound:** مش متحقق عندنا (بيتطلب مفتاح API). كل اللي اتحمّل واتقاس هو معاينات mp3 عالية الجودة.
4. **هدف −14 LUFS:** `tools/bed.py` موجود ومشتخدم. الـroom tone الثابت بقى في المكتبة (`room-tone-small`، CC0، ٤٦ ثانية، في `ambience/`، مفهرس، وreal-sfx بيقبله كمرشح بيد) — يعني الرفض القديم بتاع real-sfx («no steady dark recording of role ambience in the library fits») كان فجوة في المكتبة واتقفلت. اللي لسه صح: مشهد SFX-فقط مش بيوصل −14، لأن الماستر محكوم بالـtrue peak والـcrest عالي، وكل ما ترفع البيد الصوت بيطلع أهدى. ده طبيعة المشهد مش عيب في bed.py، و−14 هدف الفيلم المدمج مش كل مشهد (شوف قسم اللاودنس فوق). المشاهد بتتسلّم على اللاودنس اللي تقدر عليه (−17.6 في المشهد العشري، و−20.6 في تجربة ٣ ثواني) والـreport بيقول كده صريح.
