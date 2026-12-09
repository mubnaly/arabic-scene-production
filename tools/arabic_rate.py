#!/usr/bin/env python3
"""حساب سرعة الراوي العربي والفريمات لكل كلمة.

الاستخدام:
    # من نص ومدة معروفة (ثوانٍ) → كلمة/دقيقة وفريم/كلمة
    python3 tools/arabic_rate.py --file script.txt --duration 866 --fps 30

    # من سرعة مفترضة → مدة النص وعدد الفريمات
    python3 tools/arabic_rate.py --file script.txt --wpm 140 --fps 30

    # عدد كلمات نص قصير فقط
    python3 tools/arabic_rate.py --file line.txt
"""

from __future__ import annotations

import argparse
import re
import sys

PUNCT = "،؛:؟!.,;?…«»\"'()[]"


def words(text: str) -> list[str]:
    return [w.strip(PUNCT) for w in text.split() if w.strip(PUNCT)]


def pauses(text: str, fps: int) -> dict[str, int]:
    """عدد كل علامة وقف، وزمن الوقف المقترح بالفريم (تقديري، راجع docs/05)."""
    per_mark = {"،": (6, 10), "؛": (12, 18), ".": (20, 30), ":": (10, 15), "؟": (20, 30), "…": (24, 36)}
    out = {}
    for mark, (lo, hi) in per_mark.items():
        count = text.count(mark)
        if count:
            out[mark] = count
            print(f"   «{mark}» × {count}  →  وقف {lo}–{hi} فريم لكل واحدة")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="سرعة الراوي العربي")
    ap.add_argument("--file", required=True, help="ملف نصي UTF-8")
    ap.add_argument("--duration", type=float, help="مدة التسجيل بالثواني")
    ap.add_argument("--wpm", type=float, help="سرعة الراوي بالكلمات/دقيقة")
    ap.add_argument("--fps", type=int, default=30)
    args = ap.parse_args()

    text = open(args.file, encoding="utf-8").read()
    ws = words(text)
    n = len(ws)
    print(f"عدد الكلمات: {n}")

    if args.duration:
        wpm = n / args.duration * 60
        print(f"المدة: {args.duration:.1f} ثانية ({round(args.duration * args.fps)} فريم عند {args.fps} fps)")
        print(f"السرعة المقيسة: {wpm:.1f} كلمة/دقيقة")
        print(f"الفريمات لكل كلمة: {args.fps * 60 / wpm:.1f}")
    elif args.wpm:
        seconds = n / args.wpm * 60
        print(f"عند {args.wpm:.0f} كلمة/دقيقة:")
        print(f"   المدة المتوقعة: {seconds:.1f} ثانية ({round(seconds * args.fps)} فريم)")
        print(f"   الفريمات لكل كلمة: {args.fps * 60 / args.wpm:.1f}")
    else:
        print("مرّر --duration أو --wpm للحصول على الحساب الزمني.")

    print("علامات الوقف في النص (اقتراح تقديري):")
    pauses(text, args.fps)
    return 0


if __name__ == "__main__":
    sys.exit(main())
