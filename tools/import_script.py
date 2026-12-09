#!/usr/bin/env python3
"""تحويل ملف السكريبت الشامل (Master Shooting Script) إلى ملفات مشاهد بالسكيما.

الاستخدام:
    python3 tools/import_script.py --script /downloads/500_1_001_100.md \
        --from 1 --to 46 --out scenes/

ما يفعله:
  - يقرأ بلوكات المشاهد (رقم، مدة، تايم كود، ستايل، خلفية، كاميرا، صوت، حوار).
  - يحوّل نص الكاميرا إلى حركة من قائمة السكيما، ويكتب النص الأصلي في notes.
  - يستخرج الحوار (راوي/شخصية) ويقدّر توقيته من عدد الكلمات عند 140 كلمة/دقيقة.
  - يستنتج الطبقات والمؤثرات من الكلمات المذكورة في السكريبت.
  - يوسم كل حقل مستنتج في derivation.inferred حتى لا يُقرأ كأنه منقول حرفيًا.
  - يفكّ بلوك اللقطات (بلوك واحد فيه 20 لقطة) إلى ملف مستقل لكل لقطة، ويعلّم
    كل ملف منها بـderivation.source = summarized وneeds_directing = true،
    حتى تظهر الفجوة في السكيما بدل أن تُغطى.

المدد والتايم كود من السكريبت تُقرأ كما هي. أي استنتاج مكتوب صراحة في الملف الناتج.
"""

from __future__ import annotations

import argparse
import json
import os
import re

FPS = 30
WPM = 140
SCRIPT_FILE = "500_1_001_100"

HEADER = re.compile(
    r"^\* \*\*مشهد (?P<n>\d{3})(?: – مشهد (?P<n2>\d{3}))? \| المدة: (?P<dur>[\d.]+) "
    r"(?P<unit>ثوانٍ|ثانية|دقائق|دقيقة) \(`(?P<tc1>[\d:]+) - (?P<tc2>[\d:]+)`\) \| "
    r"ستايل \((?P<style>[A-C])\)(?P<rest>.*)\*\*\s*$"
)
FIELD = re.compile(r"^\s{2}\* \*\*(?P<label>[^*]+?):?\*\*:?\s*(?P<value>.*)$")
SHOT = re.compile(r"^\s{4}\* \*\*مشهد (?P<n>\d{3})(?: – (?P<n2>\d{3}))?:\*\*\s*(?P<value>.*)$")

LABELS = {
    "الخلفية والتفاصيل البصرية": "visual",
    "الحركة والكاميرا": "camera",
    "الصوت والموسيقى": "audio",
    "الحوار / السرد": "dialogue",
}

CAMERA_RULES = [
    (("whip pan", "whip"), "whip_pan", None),
    (("ground-level", "مستوى الأرض", "منخفضة جداً", "منخفضة جدا"), "ground_level_tracking", None),
    (("tilt up", "صاعدة", "تصعد"), "tilt_up", None),
    (("aerial", "جوية", "تحليق", "جوي"), "aerial_wide", None),
    (("push-in", "push in", "slow push", "تقريب", "zoom", "اقتراب"), "push_in", None),
    (("handheld", "مهتزة", "اهتزاز"), "handheld_float", None),
    (("orbit", "تدور", "دوران", "مستعرضة", "استعراض", "تتبع"), "parallax_slide",
     "دوران/تتبع في السكريبت: يُنفَّذ كإزاحة parallax على طبقات المشهد بسرعات مختلفة"),
    (("dutch", "مائلة"), "dutch_angle", None),
    (("ارتداد", "للخلف", "pull"), "push_in", "ارتداد للخلف: تكبير عكسي (١٫٢ → ١٫٠)"),
    (("ثبات", "ثابتة", "static"), "static", None),
]

EFFECT_RULES = [
    ("dust", ("غبار", "تراب متطاير", "أتربة", "أتربه")),
    ("smoke", ("دخان", "سحب سوداء", "ضباب", "بخار")),
    ("sparks", ("شرار", "جمر", "نار", "لهب", "حريق", "متوهجة")),
    ("rain", ("مطر", "أمطار")),
    ("snow", ("ثلج", "ثلجية", "عاصفة ثلجية")),
    ("heat_shimmer", ("اهتزاز حراري",)),
    ("volumetric_light", ("أشعة", "شعاع", "ضوء الشمعة", "شمعة", "الشمس", "قمر", "مشعل", "أضواء")),
    ("cloth_flutter", ("ستارة", "عباءة", "عباءته", "ثوب", "قماش", "راية", "رايات", "أعلام")),
    ("speed_lines", ("speed lines", "خطوط سرعة")),
    ("impact_frame", ("التحام", "تصادم", "ارتطام", "وميض")),
]

INSTRUMENTS = {"عود": "عود", "ناي": "ناي", "قانون": "قانون", "دف": "دف",
               "طبول": "طبول حرب", "أوركسترالية": "أوركسترا", "أوركسترال": "أوركسترا"}

SLUG_WORDS = [
    ("library", ("مكتبة",)), ("hand", ("يد المؤرخ", "قلم قصب")), ("face", ("وجه",)),
    ("map", ("خريطة",)), ("battle", ("معركة", "المعركة", "التحام")), ("army", ("جيش",)),
    ("cavalry", ("فرسان", "الخيول", "جواده")), ("sword", ("سيف",)), ("snow", ("ثلجية",)),
    ("gate", ("بوابة", "باب")), ("throne", ("عرش", "قاعة الاستقبال")), ("dust", ("غبار",)),
    ("crowd", ("الناس", "حشد")), ("night", ("ليل", "ليلية")),
]

INTROSPECTIVE = ("غرفة", "مكتبة", "قاعة", "خيمة", "مسجد", "مجلس", "سرداب")


def parse_script(text: str) -> list[dict]:
    blocks, cur = [], None
    for raw in text.split("\n"):
        m = HEADER.match(raw)
        if m:
            if cur:
                blocks.append(cur)
            unit = m.group("unit")
            dur = float(m.group("dur")) * (60 if unit.startswith("دق") else 1)
            cur = {
                "number": int(m.group("n")),
                "number_to": int(m.group("n2")) if m.group("n2") else None,
                "duration_s": dur,
                "tc_start": m.group("tc1"),
                "tc_end": m.group("tc2"),
                "style": m.group("style"),
                "note": m.group("rest").strip(" -–"),
                "visual": "", "camera": "", "audio": "", "dialogue": "",
                "shots": [],
            }
            continue
        if cur is None:
            continue
        s = SHOT.match(raw)
        if s:
            cur["shots"].append({
                "number": int(s.group("n")),
                "number_to": int(s.group("n2")) if s.group("n2") else None,
                "text": s.group("value").strip(),
            })
            continue
        f = FIELD.match(raw)
        if f:
            key = LABELS.get(f.group("label").strip())
            if key:
                cur[key] = (cur[key] + " " + f.group("value").strip()).strip()
    if cur:
        blocks.append(cur)
    return blocks


def tc_to_seconds(tc: str) -> int:
    m, s = tc.split(":")
    return int(m) * 60 + int(s)


def map_camera(camera_text: str) -> tuple[str, str | None]:
    low = camera_text.lower()
    for keys, move, note in CAMERA_RULES:
        if any(k in low for k in keys):
            return move, note
    return "static", "لم يُذكر في السكريبت حركة صريحة: اعتُبرت ثابتة"


def map_effects(text: str) -> list[str]:
    out = []
    for name, keys in EFFECT_RULES:
        if any(k in text for k in keys):
            out.append(name)
    return out


def slug(number: int, visual: str, camera_move: str, style: str) -> str:
    for word, keys in SLUG_WORDS:
        if any(k in visual for k in keys):
            return f"{number:03d}-{word}"
    return f"{number:03d}-{camera_move}-{style.lower()}"


def shorten(text: str, limit: int = 46) -> str:
    """أول جملة من النص، مقصوصة عند آخر مسافة."""
    head = re.split(r"[؛.،]", text.strip())[0].strip()
    if len(head) <= limit:
        return head
    cut = head[:limit].rsplit(" ", 1)[0]
    return cut + "…"


def split_beats(visual: str, camera: str, frames: int, fps: int) -> list[dict]:
    text = (visual + " " + camera).strip()
    parts = [p.strip() for p in re.split(r"[؛.]", text) if len(p.strip()) > 12][:3]
    if not parts:
        parts = [text[:120] or "لقطة واحدة"]
    total_chars = sum(len(p) for p in parts)
    beats, cursor = [], 0
    for i, part in enumerate(parts, 1):
        span = max(int(round(frames * len(part) / total_chars)), 30)
        end = frames if i == len(parts) else min(cursor + span, frames)
        beats.append({"id": f"b{i}", "start_frame": cursor, "end_frame": end,
                      "action": part[:180]})
        cursor = end
    return beats


def narration_and_dialogue(block: dict, fps: int) -> tuple[list, list, list]:
    text = block["dialogue"]
    warnings = []
    narration, dialogue = [], []
    if not text or "(صمت" in text or "(موسيقى" in text:
        return narration, dialogue, warnings

    frames = int(round(block["duration_s"] * fps))
    start_hint = 0
    m = re.search(r"في الثانية (\d+):(\d+)", text)
    if m:
        absolute = int(m.group(1)) * 60 + int(m.group(2))
        start_hint = max(0, absolute - tc_to_seconds(block["tc_start"])) * fps

    quotes = re.findall(r'"([^"]{8,})"', text) or re.findall(r"«([^»]{8,})»", text)
    speaker = ""
    sm = re.match(r"\s*\*\*(.+?)(?::\*\*|\*\*)", text)
    if sm:
        speaker = sm.group(1).strip()

    for q in quotes:
        words = len(q.split())
        need = int(round(words / WPM * 60 * fps))
        start = min(start_hint, max(frames - 1, 0))
        end = start + need
        overflow = end > frames
        if overflow:
            warnings.append(
                f"مشهد {block['number']:03d}: التعليق يحتاج {need} فريم والمتبقي {frames - start} فريم"
            )
            end = frames
        entry = {"text": q, "start_frame": start, "end_frame": max(end, start + 1),
                 "required_frames": need}
        if overflow:
            entry["notes"] = f"يتجاوز مدة المشهد: يحتاج {need} فريم، المتاح {frames - start}"
        if "الراوي" in speaker:
            narration.append(entry)
        else:
            entry["character"] = re.sub(r"\(.*?\)", "", speaker).strip() or "شخصية"
            dialogue.append(entry)
    return narration, dialogue, warnings


def build(block: dict, fps: int) -> tuple[dict, list[str]]:
    n = block["number"]
    frames = int(round(block["duration_s"] * fps))
    cam_move, cam_note = map_camera(block["camera"])
    effects = map_effects(block["visual"] + " " + block["camera"] + " " + block["audio"]
                          + " " + " ".join(sh["text"] for sh in block["shots"]))
    interior = any(k in block["visual"] for k in INTROSPECTIVE)

    layers = [
        {"id": "bg", "kind": "plate", "source": f"plates/{n:03d}_bg.png",
         "depth": 0.10, "blend": "normal", "opacity": 1.0, "motion": "static"},
        {"id": "mid", "kind": "plate", "source": f"plates/{n:03d}_mid.png",
         "depth": 0.30, "blend": "normal", "opacity": 1.0, "motion": "parallax"},
    ]
    if not interior:
        layers.append({"id": "ground", "kind": "plate", "source": f"plates/{n:03d}_ground.png",
                       "depth": 0.45, "blend": "normal", "opacity": 1.0, "motion": "parallax"})
    layers.append({"id": "subject", "kind": "subject", "source": f"plates/{n:03d}_subject.png",
                   "depth": 0.70, "blend": "normal", "opacity": 1.0, "motion": "rig"})
    if "dust" in effects:
        layers.append({"id": "dust", "kind": "particle", "source": "procedural:dust",
                       "depth": 0.35, "blend": "add", "opacity": 0.35, "motion": "static"})
    if "volumetric_light" in effects:
        layers.append({"id": "light", "kind": "light", "source": "procedural:volumetric_light",
                       "depth": 0.25, "blend": "screen", "opacity": 0.35, "motion": "static"})
    if "cloth_flutter" in effects:
        layers.append({"id": "cloth", "kind": "rig", "source": f"plates/{n:03d}_cloth.png",
                       "depth": 0.72, "blend": "normal", "opacity": 1.0, "motion": "flutter"})
    layers.append({"id": "grade", "kind": "grade",
                   "source": "grade/night_cool.cube" if interior else "grade/warm_dust.cube",
                   "depth": 1.0, "blend": "overlay", "opacity": 0.25, "motion": "static"})
    layers.append({"id": "grain", "kind": "grain", "source": "procedural:grain",
                   "depth": 1.0, "blend": "overlay", "opacity": 0.03, "motion": "static"})

    effect_entries = []
    for name in effects:
        effect_entries.append({
            "id": name, "type": name, "start_frame": 0, "end_frame": frames,
            "params": {},
            "notes": "مستنتج من نص السكريبت؛ المعاملات تُضبط عند التنفيذ حسب docs/03",
        })

    narration, dialogue, warnings = narration_and_dialogue(block, fps)

    music_present = not ("صمت موسيقي تام" in block["audio"] or "لا تزال الموسيقى غائبة" in block["audio"])
    instruments = sorted({v for k, v in INSTRUMENTS.items() if k in block["audio"]})
    sfx = []
    for i, cue in enumerate(re.findall(r"\(([^)]{4,80})\)", block["audio"]), 1):
        if any(ch.isalpha() and ch.isascii() for ch in cue):
            sfx.append({"id": f"sfx_{i}", "cue": cue.strip().strip("`").strip(), "frame": 0,
                        "source": "script"})

    silences = []
    sm = re.search(r"صمت مطبق لمدة (\d+) ثوانٍ", block["audio"])
    if sm:
        silences.append({"start_frame": 0, "end_frame": int(sm.group(1)) * fps,
                         "reason": "صمت مطبق مطلوب في السكريبت"})

    text_lines = []
    for i, title in enumerate(re.findall(r'\*\*"([^"]{4,60})"\*\*', block["visual"]), 1):
        text_lines.append({
            "id": f"title_{i}", "text": title, "start_frame": int(frames * 0.55),
            "end_frame": frames - 6, "font": "Amiri-Regular", "size_px": 96,
            "direction": "rtl", "tashkeel": False, "justify": "spaces", "position": "center",
            "notes": "عنوان على الشاشة مذكور في السكريبت: يُسطَّر بمحرك خطوط، لا يُولَّد بالصورة",
        })

    if block["shots"]:
        total = sum((sh["number_to"] or sh["number"]) - sh["number"] + 1 for sh in block["shots"])
        cursor, beat_list = 0, []
        for sh in block["shots"]:
            count = (sh["number_to"] or sh["number"]) - sh["number"] + 1
            span = int(round(frames * count / total))
            end = min(cursor + span, frames)
            label = f"مشهد {sh['number']:03d}"
            if sh["number_to"]:
                label += f" – {sh['number_to']:03d}"
            beat_list.append({"id": f"b{sh['number']:03d}", "start_frame": cursor,
                              "end_frame": end, "action": f"{label}: {sh['text']}"})
            cursor = end
        if beat_list:
            beat_list[-1]["end_frame"] = frames

    scene = {
        "schema_version": "1.0",
        "scene": {
            "number": n,
            "id": slug(n, block["visual"], cam_move, block["style"]),
            "title": (block["note"].split("(")[0].strip() or shorten(block["visual"])) or f"مشهد {n:03d}",
            "script_ref": {"file": SCRIPT_FILE, "scene": n,
                           "line": (block["visual"].strip() or " | ".join(
                               sh["text"] for sh in block["shots"]))},
            "duration_s": block["duration_s"], "fps": fps,
            "resolution": {"width": 1920, "height": 1080},
            "aspect": "16:9", "style": block["style"],
            "style_notes": block["note"] or None,
        },
        "camera": {
            "move": cam_move, "start_frame": 0, "end_frame": frames,
            "intensity": "medium",
            "params": {"script_timecode": f"{block['tc_start']} - {block['tc_end']}"},
            "notes": "نص السكريبت: " + block["camera"].strip()
                     + (f" | {cam_note}" if cam_note else ""),
        },
        "layers": layers,
        "effects": effect_entries,
        "text": {"layer_id": "text" if text_lines else None, "lines": text_lines,
                 "notes": "لا نص على الشاشة" if not text_lines else "نص من السكريبت"},
        "audio": {
            "narration": {"present": bool(narration), "wpm": WPM, "lines": narration},
            "dialogue": dialogue,
            "music": {"present": music_present, "instruments": instruments,
                      "level_lufs": -28 if music_present else None,
                      "silences": silences,
                      "notes": block["audio"].strip()[:300]},
            "sfx": sfx,
            "loudness": {"target_lufs": -14, "true_peak_dbtp": -1.0,
                         "notes": "هدف البرنامج الكامل (يوتيوب). المشهد الفردي يُقاس أقل عند غياب الراوي."},
        },
        "beats": beat_list if block["shots"] else split_beats(block["visual"], block["camera"], frames, fps),
        "derivation": {
            "source": "script_parse", "script_file": SCRIPT_FILE,
            "camera_mapping": f"{block['camera'].strip()[:80]} → {cam_move}",
            "inferred": ["layers", "effects", "beats", "narration_timing", "sfx", "slug", "title"],
        },
        "qc": {
            "acceptance": ["مطابق لوصف السكريبت في الخلفية والحركة",
                           "مدة الفريمات مطابقة للسكريبت",
                           "الصوت كما ورد في السكريبت (بلا موسيقى إن نصّ على صمت)"],
            "checks": [{"name": f"المدة {frames} فريم عند {fps}", "status": "pending"},
                       {"name": "لا فريمات متطابقة متتالية", "status": "pending"},
                       {"name": "الذروة الحقيقية ≤ ‎-1 dBTP", "status": "pending"}],
        },
    }
    if block.get("summarized"):
        scene["scene"]["id"] = block["slug"]
        scene["scene"]["title"] = block["title"]
        scene["scene"]["script_ref"].update({
            "block_from": block["block_from"],
            "block_to": block["block_to"],
            "block_note": block["block_note"],
        })
        scene["camera"].update({
            "move": "unassigned",
            "intensity": "unassigned",
            "needs_directing": True,
            "notes": (
                "السكريبت يعطي هذه اللقطة سطرًا واحدًا داخل بلوك "
                f"{block['block_from']:03d}–{block['block_to']:03d}، ولا يحدد لها كاميرا "
                "ولا سرعة ولا مدة مستقلة. الحركة تحتاج قرارًا إخراجيًا قبل التنفيذ."
            ),
        })
        scene["camera"]["params"] = {
            "script_timecode": block["shot_timecode"],
            "duration_source": "محسوبة: 180 ثانية ÷ 20 لقطة = 9 ثوانٍ (والسكريبت يقول 8–9 لكل لقطة)",
        }
        scene["audio"]["music"]["notes"] = (
            "الموسيقى غير محددة لكل لقطة داخل البلوك. الافتراض التشغيلي: موسيقى معركة "
            "متصلة على امتداد البلوك، والتفصيل يُقرَّر عند التنفيذ."
        )
        scene["derivation"] = {
            "source": "summarized",
            "script_file": SCRIPT_FILE,
            "needs_directing": True,
            "note": (
                "وصف السكريبت لهذه اللقطة سطر واحد مجمّع داخل بلوك قتالي من 20 لقطة "
                f"({block['block_from']:03d}–{block['block_to']:03d}, 180 ثانية). "
                "لا كاميرا ولا صوت ولا توقيت لكل لقطة في المصدر. "
                "المدة والتايم كود محسوبان بالتوزيع المتساوي، وكل ما زاد على السطر "
                "منقول من قوالب السكيما لا من السكريبت. الفجوة مقصودة أن تظهر، لا أن تُغطى."
            ),
            "camera_mapping": "غير محدد في السكريبت → unassigned",
            "inferred": ["duration", "shot_timecode", "camera", "camera_intensity",
                         "layers", "effects", "beats", "music_level", "sfx", "slug", "title"],
        }
        scene["qc"]["checks"].insert(0, {
            "name": "قرار إخراجي لكل لقطة (كاميرا/مدة/صوت)",
            "status": "pending",
            "note": "مشهد مجمّع: لا يُنفَّذ قبل تحديد الكاميرا والمدة والصوت",
        })

    overflow = [e for e in (narration + dialogue)
                if "يتجاوز مدة المشهد" in (e.get("notes") or "")]
    if overflow:
        scene["qc"]["blocking"] = "narration_overflow"
        scene["qc"]["blocking_note"] = (
            "نص التعليق يحتاج فريمات أكثر من مدة المشهد عند ١٤٠ كلمة/دقيقة "
            f"(يحتاج {overflow[0]['required_frames']} فريم، والمتاح {frames}). "
            "لم يُقصّ النص ولم تُمدّ المدة: القرار لصاحب المشروع، إمّا تقصير النص أو زيادة مدة المشهد."
        )
    # تنظيف الحقول الفارغة
    scene["scene"] = {k: v for k, v in scene["scene"].items() if v is not None}
    scene["audio"]["music"] = {k: v for k, v in scene["audio"]["music"].items() if v is not None}
    return scene, warnings


SHOT_SLUGS = {26: "clash-frontlines", 27: "archers-break", 28: "faiq-rally",
              29: "drums-signal", 30: "three-riders", 31: "banner-falls",
              32: "rout-dust"}


def fmt_tc(seconds: float) -> str:
    s = int(round(seconds))
    return f"{s // 60:02d}:{s % 60:02d}"


def expand_block(block: dict) -> list[dict]:
    """يفكّ بلوك اللقطات إلى مشهد مستقل لكل لقطة، بلا تغطية للفجوة."""
    shots = block["shots"]
    total = sum((sh["number_to"] or sh["number"]) - sh["number"] + 1 for sh in shots)
    per = block["duration_s"] / total
    base = tc_to_seconds(block["tc_start"])
    out, index = [], 0
    for sh in shots:
        count = (sh["number_to"] or sh["number"]) - sh["number"] + 1
        for k in range(count):
            num = sh["number"] + k
            arabic = re.split(r"\s*\(", sh["text"])[0].strip().rstrip(".")
            if sh["number_to"]:
                title = f"لقطة {num:03d} من بلوك مجمّع {sh['number']:03d}–{sh['number_to']:03d}: {shorten(arabic, 60)}"
                slug_ = f"{num:03d}-block-shot"
            else:
                title = f"مشهد {num:03d}: {shorten(arabic, 60)}"
                slug_ = f"{num:03d}-{SHOT_SLUGS.get(num, 'shot')}"
            out.append({
                "number": num,
                "number_to": None,
                "duration_s": per,
                "tc_start": fmt_tc(base + index * per),
                "tc_end": fmt_tc(base + (index + 1) * per),
                "style": block["style"],
                "note": block["note"],
                "visual": sh["text"],
                "camera": "", "audio": "", "dialogue": "",
                "shots": [],
                "summarized": True,
                "shot": sh,
                "slug": slug_,
                "title": title,
                "block_from": block["number"],
                "block_to": block["number_to"],
                "block_note": block["note"],
                "shot_timecode": f"{fmt_tc(base + index * per)} - {fmt_tc(base + (index + 1) * per)}",
            })
            index += 1
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="استيراد بلوكات السكريبت إلى ملفات مشاهد")
    ap.add_argument("--script", required=True)
    ap.add_argument("--from", dest="first", type=int, default=1)
    ap.add_argument("--to", dest="last", type=int, default=46)
    ap.add_argument("--out", default="scenes")
    ap.add_argument("--fps", type=int, default=FPS)
    ap.add_argument("--skip", type=int, nargs="*", default=[],
                    help="أرقام مشاهد لها ملف مكتوب باليد لا يُستبدل")
    args = ap.parse_args()

    blocks = parse_script(open(args.script, encoding="utf-8").read())
    os.makedirs(args.out, exist_ok=True)
    written, all_warn = 0, []
    for block in blocks:
        if not (args.first <= block["number"] <= args.last):
            continue
        if block["number"] in args.skip:
            print(f"تخطّي {block['number']:03d} (ملف مكتوب باليد)")
            continue
        parts = expand_block(block) if block["number_to"] else [block]
        for part in parts:
            scene, warns = build(part, args.fps)
            path = os.path.join(args.out, scene["scene"]["id"] + ".json")
            json.dump(scene, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            written += 1
            all_warn.extend(warns)
            flag = "مجموع" if part.get("summarized") else part["camera"] or ""
            print(f"{path}\t{part['number']:03d}\t{part['duration_s']}s\t"
                  f"{scene['camera']['move']}\t{len(scene['effects'])} مؤثر\t{flag}")
    print(f"\nكتبت {written} ملفًا")
    for w in all_warn:
        print("تنبيه:", w)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
