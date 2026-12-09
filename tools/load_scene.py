#!/usr/bin/env python3
"""تحميل ملف مشهد والتحقق منه وحساب الفريمات.

الاستخدام:
    python3 tools/load_scene.py scenes/017-training-yard.json
    python3 tools/load_scene.py scenes/*.json --json

يتحقق من السكيما (jsonschema إن وُجد)، ثم يفحص الاتساق الزمني:
الفريمات، القطعات، حدود المؤثرات، مدة ظهور النص، وسرعة التعليق الصوتي.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_PATH = os.path.join(HERE, "..", "schema", "scene.schema.json")

MIN_TEXT_DWELL_S = 1.5      # أقل مدة تُقرأ فيها سطر على الشاشة
NARRATION_WPM_RANGE = (100, 200)


def validate_schema(data: dict, schema: dict) -> list[str]:
    """تحقق من السكيما. يعيد قائمة أخطاء (فارغة = سليم)."""
    try:
        import jsonschema
    except ImportError:
        return _minimal_check(data)
    validator = jsonschema.Draft202012Validator(schema)
    return [
        f"{'/'.join(str(p) for p in err.absolute_path) or '<root>'}: {err.message}"
        for err in sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path))
    ]


def _minimal_check(data: dict) -> list[str]:
    """فحص بديل لو jsonschema غير مثبت: الحقول الإلزامية الأساسية فقط."""
    errors = []
    for key in ("schema_version", "scene", "camera", "layers", "audio"):
        if key not in data:
            errors.append(f"<root>: الحقل الإلزامي مفقود: {key}")
    scene = data.get("scene", {})
    for key in ("number", "id", "title", "duration_s", "fps", "resolution", "aspect", "style"):
        if key not in scene:
            errors.append(f"scene: الحقل الإلزامي مفقود: {key}")
    return errors


def consistency(data: dict) -> tuple[dict, list[str]]:
    """حسابات وفواصل زمنية. يعيد (ملخص، تحذيرات)."""
    warn: list[str] = []
    scene = data["scene"]
    fps = scene["fps"]
    frames = round(scene["duration_s"] * fps)
    if abs(scene["duration_s"] * fps - frames) > 1e-6:
        warn.append(
            f"المدة {scene['duration_s']} ثانية لا تعطي عددًا صحيحًا من الفريمات عند {fps} fps"
        )

    beats = data.get("beats") or []
    for i, beat in enumerate(beats):
        if beat["end_frame"] <= beat["start_frame"]:
            warn.append(f"القطعة {beat['id']}: نهاية <= بداية")
        if beat["end_frame"] > frames:
            warn.append(f"القطعة {beat['id']}: تتجاوز مدة المشهد ({frames} فريم)")
        if i and beat["start_frame"] != beats[i - 1]["end_frame"]:
            kind = "فراغ" if beat["start_frame"] > beats[i - 1]["end_frame"] else "تراكب"
            warn.append(f"القطعة {beat['id']}: {kind} زمني مع القطعة السابقة")

    for eff in data.get("effects") or []:
        if eff["end_frame"] <= eff["start_frame"]:
            warn.append(f"المؤثر {eff['id']}: نهاية <= بداية")
        if eff["end_frame"] > frames:
            warn.append(f"المؤثر {eff['id']}: يتجاوز مدة المشهد")

    for sfx in data["audio"].get("sfx") or []:
        if sfx["frame"] > frames:
            warn.append(f"المؤثر الصوتي {sfx['id']}: الفريم {sfx['frame']} خارج المشهد")

    text = data.get("text") or {}
    for line in text.get("lines") or []:
        dwell = (line["end_frame"] - line["start_frame"]) / fps
        if dwell < MIN_TEXT_DWELL_S:
            warn.append(
                f"سطر النص «{line['text'][:24]}»: يظهر {dwell:.2f} ثانية فقط "
                f"(الحد الأدنى المقترح {MIN_TEXT_DWELL_S} ثانية)"
            )
        if line["end_frame"] > frames:
            warn.append(f"سطر النص «{line['text'][:24]}»: يتجاوز مدة المشهد")
        if line.get("justify") == "kashida":
            warn.append(f"سطر النص «{line['text'][:24]}»: كشيدة — لا تُستخدم إلا في عنوان قصير بلا تشكيل")

    narration = data["audio"]["narration"]
    implied_wpm = None
    for line in narration.get("lines") or []:
        words = len(line["text"].split())
        seconds = (line["end_frame"] - line["start_frame"]) / fps
        if seconds <= 0 or words == 0:
            warn.append("سطر تعليق بطول صفري أو بلا كلمات")
            continue
        need = line.get("required_frames")
        if need and need > (line["end_frame"] - line["start_frame"]):
            warn.append(
                f"سطر التعليق «{line['text'][:24]}»: يحتاج {need} فريم عند {narration.get('wpm', '?')} كلمة/دقيقة، "
                f"والمتاح {line['end_frame'] - line['start_frame']} فريم — المشهد مضغوط"
            )
        implied_wpm = words / seconds * 60
        if not NARRATION_WPM_RANGE[0] <= implied_wpm <= NARRATION_WPM_RANGE[1]:
            warn.append(
                f"سطر التعليق «{line['text'][:24]}»: سرعة محسوبة {implied_wpm:.0f} كلمة/دقيقة، "
                f"خارج المدى العملي {NARRATION_WPM_RANGE[0]}–{NARRATION_WPM_RANGE[1]}"
            )

    loudness = data["audio"]["loudness"]
    if loudness["true_peak_dbtp"] > -1:
        warn.append("سقف الذروة أعلى من ‎-1 dBTP")

    wpm = narration.get("wpm")
    summary = {
        "id": scene["id"],
        "number": scene["number"],
        "title": scene["title"],
        "frames": frames,
        "fps": fps,
        "resolution": f"{scene['resolution']['width']}x{scene['resolution']['height']}",
        "layers": len(data.get("layers") or []),
        "effects": len(data.get("effects") or []),
        "beats": len(beats),
        "text_lines": len(text.get("lines") or []),
        "narration_lines": len(narration.get("lines") or []),
        "wpm_declared": wpm,
        "frames_per_word": round(fps * 60 / wpm, 1) if wpm else None,
        "wpm_implied": round(implied_wpm, 1) if implied_wpm else None,
        "target_lufs": loudness["target_lufs"],
    }
    return summary, warn


def load(path: str) -> tuple[dict, list[str], list[str]]:
    schema = json.load(open(SCHEMA_PATH, encoding="utf-8"))
    data = json.load(open(path, encoding="utf-8"))
    errors = validate_schema(data, schema)
    if errors:
        return data, errors, []
    summary, warn = consistency(data)
    return summary, [], warn


def main() -> int:
    ap = argparse.ArgumentParser(description="تحميل والتحقق من ملف مشهد")
    ap.add_argument("paths", nargs="+", help="مسار ملف JSON أو نمط glob")
    ap.add_argument("--json", action="store_true", help="إخراج JSON")
    args = ap.parse_args()

    files: list[str] = []
    for pattern in args.paths:
        files.extend(sorted(glob.glob(pattern)) or [pattern])

    report, failed = [], False
    for path in files:
        try:
            summary, errors, warn = load(path)
        except (OSError, json.JSONDecodeError) as exc:
            report.append({"file": path, "errors": [str(exc)], "warnings": []})
            failed = True
            continue
        if errors:
            failed = True
            report.append({"file": path, "errors": errors, "warnings": []})
        else:
            report.append({"file": path, "scene": summary, "errors": [], "warnings": warn})

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for item in report:
            print(f"\n== {item['file']}")
            if item.get("scene"):
                s = item["scene"]
                print(
                    f"   مشهد {s['number']}: {s['title']} — {s['frames']} فريم عند {s['fps']} fps، "
                    f"{s['resolution']}، {s['layers']} طبقة، {s['effects']} مؤثر، {s['beats']} قطعة"
                )
                if s["wpm_declared"]:
                    print(
                        f"   سرعة الراوي: {s['wpm_declared']} كلمة/دقيقة "
                        f"= {s['frames_per_word']} فريم/كلمة"
                    )
            for err in item["errors"]:
                print(f"   خطأ: {err}")
            for w in item["warnings"]:
                print(f"   تنبيه: {w}")
            if not item["errors"] and not item["warnings"]:
                print("   سليم: لا أخطاء ولا تنبيهات")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
