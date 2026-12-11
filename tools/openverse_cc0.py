#!/usr/bin/env python3
"""بحث في Openverse عن صوت أو صورة بترخيص CC0 فقط.

السبب: Openverse لا يتحقق من ترخيص كل ملف، فالفلتر هنا صريح على CC0 ويرفض أي
نتيجة ترخيصها غير ذلك. الترخيص النهائي يُراجع على صفحة المصدر قبل الاستخدام.

الاستخدام:
    python3 tools/openverse_cc0.py audio "door slam" --limit 5
    python3 tools/openverse_cc0.py image "desert night" --limit 5 --json
"""

import argparse
import json
import sys
import urllib.parse
import urllib.request

API = "https://api.openverse.org/v1/{endpoint}/"
# مسار الـAPI: audio مفرد و images جمع (متحقق منه بالفعل)
ENDPOINTS = {"audio": "audio", "image": "images"}
KINDS = tuple(ENDPOINTS)


def search(kind, query, limit, timeout=30):
    """يرجع (النتائج المفلترة, العدد الكلي المعلن) أو يرفع استثناء."""
    params = {"q": query, "license": "cc0", "page_size": str(limit)}
    url = API.format(endpoint=ENDPOINTS[kind]) + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(
        url, headers={"User-Agent": "arabic-scene-production/1.0"}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.load(response)

    kept = []
    for item in payload.get("results", []):
        licence = (item.get("license") or "").lower()
        if licence != "cc0":
            continue
        kept.append(
            {
                "title": item.get("title"),
                "license": licence,
                "license_version": item.get("license_version"),
                "provider": item.get("provider"),
                "duration_ms": item.get("duration") if kind == "audio" else None,
                "width": item.get("width"),
                "height": item.get("height"),
                "file_url": item.get("url"),
                "source_page": item.get("foreign_landing_url"),
            }
        )
    return kept, payload.get("result_count", 0)


def main(argv=None):
    parser = argparse.ArgumentParser(description="بحث CC0 فقط في Openverse")
    parser.add_argument("kind", choices=KINDS, help="audio أو image")
    parser.add_argument("query", help="كلمات البحث")
    parser.add_argument("--limit", type=int, default=5, help="أقصى عدد نتائج (١–٢٠)")
    parser.add_argument("--json", action="store_true", help="إخراج JSON")
    args = parser.parse_args(argv)

    limit = max(1, min(20, args.limit))
    try:
        results, total = search(args.kind, args.query, limit)
    except Exception as error:  # شبكة أو 429
        print(f"openverse: {error}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps({"total": total, "results": results}, ensure_ascii=False, indent=2))
        return 0

    print(f"{len(results)} من {total} نتيجة، كلها CC0:")
    for item in results:
        extra = ""
        if item["duration_ms"] is not None:
            extra = f" {item['duration_ms'] / 1000:.1f}s"
        elif item["width"]:
            extra = f" {item['width']}x{item['height']}"
        print(f"- {item['title']} [{item['provider']}]{extra}")
        print(f"  ملف: {item['file_url']}")
        print(f"  المصدر: {item['source_page']}")
    print("\nراجع الترخيص على صفحة المصدر قبل الاستخدام.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
