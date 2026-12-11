# AUDIO_STACK.md: تثبيت طبقة الصوت من الصفر

الطبقة الثابتة (openverse → real-sfx → earshot) كانت بتشتغل على مسارات `/tmp` في الماكينة اللي اتبنت عليها، وده كان بيخليها مش قابلة لإعادة الاستخدام. الملف ده هو التثبيت المجرَّب من clean checkout.

## أمر واحد

```bash
bash tools/setup_audio_stack.sh            # يثبت في ~/.local/share/sfx-stack
source ~/.local/share/sfx-stack/stack.env  # أربع متغيرات: SFX_REAL_DIR / SFX_PY / EARSHOT_BIN / SFX_LIB
```

`--prefix DIR` يغيّر المكان، `--no-models` يمنع تنزيل موديلات السماع (١٫١ جيجا)، `--ffmpeg-check-only` بيفحص الأدوات وبس.

## إيه اللي بيتثبت، وبأي إصدار

| الحاجة | الإصدار المثبَّت | المصدر |
|---|---|---|
| earshot | 1.0.0 @ `7a7f7c5c` | github.com/Leonxlnx/earshot |
| real-sfx | @ `edbefcbc` | github.com/Clipwing/skills |
| numpy / scipy / soundfile / soxr | 2.2.6 / 1.15.3 / 0.14.0 / 1.2.0 | requirements-audio.txt |
| librosa / matplotlib / pillow | 0.11.0 / 3.10.9 / 12.3.0 | requirements-audio.txt |
| torch (CPU) / transformers | 2.14.1+cpu / 5.20.2 | requirements-audio.txt |
| موديلات السماع | CLAP 776MB + AST 346MB، مرة واحدة | HuggingFace |

الإصدارات دي هي اللي اتقاس عليها الشغل، مش "آخر إصدار". أي ترقية تتحط هنا بعد ما تتقاس.

## المطلوب قبل التثبيت

`git`, `curl`, `python3 >= 3.10` مع `venv`, و`ffmpeg` + `ffprobe`.

فلاتر ffmpeg المهمة: `loudnorm`, `acompressor`, `sidechaincompress`, `amix` (المكس)، و`drawtext` (شيتات الفريمات بس). `rubberband` مش لازم: real-sfx بيستخدم `asetrate`+`atempo` للبيتش، والسكربت بيقول لو ناقص.

## قاعدة اللاودنس

**−14 LUFS هدف الفيلم المدمج، مش لكل مشهد.** يوتيوب بيطبّع على حوالين −14، فالفيلم بيتسلم −14 مدمج، والمشاهد بتتوازن نسبة لبعضها مش كل واحد لوحده. مشهد SFX-فقط على −17 لـ−20 سليم طالما الفيلم ككل على −14. متحاولش توصّل مشهد لوحده لـ−14 بـlimiting: الـlimiting بيقتل الضربات، والقياس بيقول إن الفيلم بينزل مش بيطلع.

**الذروة:** `sfx_chain.py` و`bed.py` بيمرروا `--ceiling-db -1.5` لأي ميكس فيه whoosh/hit (مقيس: +0.4 dBTP على فيلم whooshes لما الافتراضي −1.0). المتغير `SFX_CEILING_DB` بيغيّره، والفلاج `--ceiling-db` بيغيّره لمشهد واحد. `mix.py` نفسه (سكيل خارجي مثبّت على commit) لسه افتراضيه −1.0، والغلاف بتاعنا هو اللي بيشدّه.

## المقاس من clean checkout (مش من الماكينة الأصلية)

المجلد `/tmp/cleanroom` اتعمل من الصفر: `git init` فاضي، الـsetup، تراك CC0 واحد (`Swoosh Explosion`, freesound, cc0/1.0) اتنزّل بأمر الـopenverse المسجّل في TOOLCHAIN.md، وفهرسه real-sfx، وبعدين ٩ كيوهات على لحظات الاصطدام المقيسة في مشهد التدريب العشري.

| القياس | القيمة |
|---|---|
| زمن التثبيت الكامل | **٧٩ ثانية** (venv + متطلبات + earshot + real-sfx + موديلات) |
| الـcues | ٩ |
| التزامن | **٨٩٪ onset خلال ٤٠ms** (الصدفة ٢٩٪)، ٨٩٪ خلال ١٠٠ms، وسيط ١٨ms |
| realness | p_real **0.67** — "uncertain" (التراك نفسه processed، والفيلم كله ٩ whooshes) |
| loudness | **−20.5 LUFS**، true peak **+0.4 dBTP**، ١١ عينة مقصوصة |

## حدود معروفة (مقيسة، مش تقديرية)

1. **مشهد SFX-فقط مش بيوصل −14 LUFS، وده مقبول.** الـnormaliser بيتحكم بالـtrue peak، والذروة هي الضربة نفسها. على المشهد العشري: من غير بيد −17.6، ومع بيد ثابت بينزل لـ−23.5 لما البيد يعلى. الرقم ده يتسجل في تقرير المشهد، والفيلم المدمج هو اللي بيتظبط على −14.
2. **`bed.py` محتاج تسجيل room tone ثابت في المكتبة.** مكتبة فيها هوا صحراوي متذبذب بس مش هتتقبل: real-sfx بيرفض بـ"no steady dark recording". `room-tone-small` (46 ثانية، centroid 175Hz، ripple 3.1dB) اتحط في المكتبة واتقبل (id 6).
3. **الذروة كانت بتعدي 0 dBFS على فيلم كله whooshes** (+0.4 dBTP مقاس). اتظبطت: `--ceiling-db -1.5` بقى الافتراضي في الأوامر اللي بتمر على السلسلة، والقياس بعد التغيير −2.2 dBTP.
4. **openverse بيدي preview mp3 مش الماستر.** الطول كامل والجودة عالية، بس لو المشروع محتاج WAV أصلي لازم يروح على `source_url` بإيده.

## المكتبة

`$SFX_LIB` هو نفس المجلد المسجّل في real-sfx (`setup.py init --library main="$SFX_LIB" --index`). لو اتنين مختلفين، التنزيل بيروح مكان والبحث بيدوّر في مكان تاني، وترجع بـ"nothing found" والملف على الديسك.
