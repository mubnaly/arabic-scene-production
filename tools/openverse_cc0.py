#!/usr/bin/env python3
"""بحث وتحميل صوت أو صورة بترخيص CC0 فقط من Openverse، مع سجل إثبات للترخيص.

السبب: Openverse لا يتحقق من ترخيص كل ملف، فالفلتر هنا صريح على CC0 ويرفض أي
نتيجة ترخيصها غير ذلك. والتحميل بيكتب manifest.json فيه sha256 والترخيص والمنشئ
ورابط المصدر، و`audit` بيعيد التحقق بعدين ويطلّع credits.csv.

الأوامر:
    python3 tools/openverse_cc0.py search audio "door slam" --limit 5
    python3 tools/openverse_cc0.py search image "desert night" --limit 3 --json > results.json
    python3 tools/openverse_cc0.py download --from results.json --pick 1 --out sfx/
    python3 tools/openverse_cc0.py audit sfx/

ملاحظة على الجودة: ملفات Freesound اللي بترجع معاينات mp3 عالية الجودة، مش الـWAV
الأصلي (الأصل بيتطلب مفتاح API من Freesound). كفاية لمؤثر تحت الصورة، ومش كفاية
لماسترا. الأصل على `source_url`.
"""

import argparse
import csv
import hashlib
import json
import pathlib
import re
import sys
import urllib.parse
import urllib.request

API = "https://api.openverse.org/v1/{endpoint}/"
# مسار الـAPI: audio مفرد و images جمع (متحقق منه بالفعل)
ENDPOINTS = {"audio": "audio", "image": "images"}
KINDS = tuple(ENDPOINTS)
USER_AGENT = "arabic-scene-production/1.0"


def _get_json(url, timeout=60):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def search(kind, query, limit, timeout=30):
    """يرجع (النتائج المفلترة, العدد الكلي المعلن)."""
    params = {"q": query, "license": "cc0", "page_size": str(limit)}
    url = API.format(endpoint=ENDPOINTS[kind]) + "?" + urllib.parse.urlencode(params)
    payload = _get_json(url, timeout=timeout)

    kept = []
    for item in payload.get("results", []):
        licence = (item.get("license") or "").lower()
        if licence != "cc0":
            print(f"مرفوض: {item.get('title')} ترخيصه {licence or 'غير معروف'}", file=sys.stderr)
            continue
        kept.append(
            {
                "title": item.get("title"),
                "license": licence,
                "license_version": item.get("license_version"),
                "creator": item.get("creator"),
                "provider": item.get("provider"),
                "duration_ms": item.get("duration") if kind == "audio" else None,
                "width": item.get("width"),
                "height": item.get("height"),
                "file_url": item.get("url"),
                "source_page": item.get("foreign_landing_url"),
            }
        )
    return kept, payload.get("result_count", 0)


def _load_manifest(folder):
    path = folder / "manifest.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"items": []}


def _save_manifest(folder, manifest):
    (folder / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def download(results_path, pick, out_dir, timeout=120):
    """ينزّل نتيجة واحدة من ملف نتائج `search --json` ويسجّلها في manifest.json."""
    data = json.loads(pathlib.Path(results_path).read_text(encoding="utf-8"))
    results = data.get("results", data if isinstance(data, list) else [])
    if not 1 <= pick <= len(results):
        raise SystemExit(f"pick لازم يكون بين ١ و{len(results)}")
    item = results[pick - 1]

    if (item.get("license") or "").lower() != "cc0":
        raise SystemExit(f"مرفوض: ترخيص {item.get('title')} هو {item.get('license')} مش cc0")

    folder = pathlib.Path(out_dir)
    folder.mkdir(parents=True, exist_ok=True)
    suffix = pathlib.Path(urllib.parse.urlparse(item["file_url"]).path).suffix or ".bin"
    slug = re.sub(r"[^\w\-]+", "-", (item.get("title") or "file"))[:40].strip("-")
    name = f"{pick:02d}-{slug}{suffix}"
    target = folder / name

    request = urllib.request.Request(item["file_url"], headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = response.read()
    target.write_bytes(payload)

    entry = {
        "file": target.name,
        "title": item.get("title"),
        "creator": item.get("creator"),
        "provider": item.get("provider"),
        "license": item.get("license"),
        "license_version": item.get("license_version"),
        "source_url": item.get("source_page"),
        "file_url": item.get("file_url"),
        "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }
    manifest = _load_manifest(folder)
    manifest["items"] = [i for i in manifest["items"] if i.get("file") != entry["file"]]
    manifest["items"].append(entry)
    _save_manifest(folder, manifest)
    return entry


def audit(folder):
    """يعيد التحقق من كل ملف: موجود، الـsha256 مطابق، والترخيص cc0. ويكتب credits.csv."""
    folder = pathlib.Path(folder)
    manifest = _load_manifest(folder)
    if not manifest["items"]:
        raise SystemExit(f"مفيش manifest.json فيه عناصر في {folder}")

    rows, problems = [], 0
    for entry in manifest["items"]:
        path = folder / entry["file"]
        issues = []
        if not path.exists():
            issues.append("الملف مش موجود")
        else:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != entry.get("sha256"):
                issues.append("sha256 مختلف")
        if not str(entry.get("license") or "").lower().startswith("cc0"):
            issues.append(f"ترخيص مش cc0: {entry.get('license')}")
        if not entry.get("source_url"):
            issues.append("مفيش رابط مصدر")
        problems += bool(issues)
        rows.append((entry, issues))

    with (folder / "credits.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["file", "title", "creator", "provider", "license", "license_version", "source_url"])
        for entry, _ in rows:
            writer.writerow(
                [
                    entry.get("file"),
                    entry.get("title"),
                    entry.get("creator"),
                    entry.get("provider"),
                    entry.get("license"),
                    entry.get("license_version"),
                    entry.get("source_url"),
                ]
            )
    return rows, problems


def main(argv=None):
    parser = argparse.ArgumentParser(description="بحث وتحميل CC0 من Openverse مع سجل ترخيص")
    sub = parser.add_subparsers(dest="command", required=True)

    p_search = sub.add_parser("search", help="بحث بفلتر CC0")
    p_search.add_argument("kind", choices=KINDS)
    p_search.add_argument("query")
    p_search.add_argument("--limit", type=int, default=5, help="أقصى عدد نتائج (١–٢٠)")
    p_search.add_argument("--json", action="store_true")

    p_down = sub.add_parser("download", help="تنزيل نتيجة وتسجيلها في manifest.json")
    p_down.add_argument("--from", dest="from_path", required=True, help="ملف نتائج search --json")
    p_down.add_argument("--pick", type=int, required=True, help="رقم النتيجة (يبدأ من ١)")
    p_down.add_argument("--out", required=True, help="فولدر التحميل")

    p_audit = sub.add_parser("audit", help="إعادة التحقق وكتابة credits.csv")
    p_audit.add_argument("folder")

    args = parser.parse_args(argv)

    if args.command == "search":
        limit = max(1, min(20, args.limit))
        try:
            results, total = search(args.kind, args.query, limit)
        except Exception as error:  # شبكة أو 429
            print(f"openverse: {error}", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps({"total": total, "results": results}, ensure_ascii=False, indent=2))
            return 0
        print(f"{len(results)} نتيجة CC0 (الـAPI بيعلن {total}، والعدد بيقف عند ٢٤٠ في الاستعلامات العريضة):")
        for index, item in enumerate(results, 1):
            extra = ""
            if item["duration_ms"] is not None:
                extra = f" {item['duration_ms'] / 1000:.1f}s"
            elif item["width"]:
                extra = f" {item['width']}x{item['height']}"
            print(f"{index}. {item['title']} [{item['provider']}]{extra}")
            print(f"   ملف: {item['file_url']}")
            print(f"   المصدر: {item['source_page']}")
        print("\nراجع الترخيص على صفحة المصدر قبل الاستخدام. للتحميل: download --from <ملف> --pick <رقم>")
        return 0

    if args.command == "download":
        try:
            entry = download(args.from_path, args.pick, args.out)
        except SystemExit:
            raise
        except Exception as error:
            print(f"openverse: {error}", file=sys.stderr)
            return 1
        print(f"اتحمّل: {pathlib.Path(args.out) / entry['file']}")
        print(f"sha256: {entry['sha256']}")
        print(f"الترخيص: {entry['license']} {entry.get('license_version') or ''} | {entry.get('creator') or 'منشئ غير مذكور'}")
        print("اتسجل في manifest.json. للتحقق بعدين: audit <الفولدر>")
        return 0

    rows, problems = audit(args.folder)
    for entry, issues in rows:
        state = "ok" if not issues else "مشكلة: " + "، ".join(issues)
        print(f"- {entry.get('file')}: {state}")
    print(f"\n{len(rows)} ملف، {problems} فيهم مشاكل. credits.csv اتكتب جانب الـmanifest.")
    return 0 if problems == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
