#!/usr/bin/env python3
"""openverse_cc0.py - بحث وتحميل صوت أو صورة بترخيص CC0 فقط، مع سجل إثبات للترخيص.

السبب: Openverse لا يتحقق من ترخيص كل ملف، فالفلتر هنا صريح على CC0 على السيرفر وعلى
العميل، وأي نتيجة ترخيصها غير ذلك تُرفض وتُعدّ في `dropped`. والتحميل بيكتب
`manifest.json` فيه sha256 والترخيص والمنشئ ورابط المصدر، و`audit` بيعيد التحقق بعدين
ويكتب `credits.csv`.

بيستخدمه `sfx_chain.py` (الأمر الواحد) عن طريق الاستيراد:

    import openverse_cc0 as ov
    items, total, dropped = ov.search("desert wind", "audio", 12)
    written, manifest = ov.get(items[:2], "/lib/desert-wind", quiet=True)
    ov.audit("/lib", "/out/credits.csv")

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
MANIFEST_NAME = "manifest.json"


def _get_json(url, timeout=60):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def search(query, kind="audio", limit=5, page=1, license="cc0", min_dur=None, max_dur=None, timeout=30):
    """يرجع (items, total, dropped).

    items: كل نتيجة ترخيصها CC0، بالمفاتيح: title, license, license_version, creator,
    provider, duration (ثواني), duration_ms, width, height, file_url, source_page.
    dropped: عدد النتائج اللي الـAPI رجّعها وترخيصها مش CC0 فاترفضت.
    min_dur / max_dur بالثواني، وبيتفلتروا على العميل.
    """
    # الفلتر مايتقفلش أبدًا: license=None من أي مستدعي (زي sfx_chain) بيتفسر cc0
    params = {"q": query, "page": str(max(1, page)), "page_size": str(max(1, min(20, limit))),
              "license": license or "cc0"}
    url = API.format(endpoint=ENDPOINTS[kind]) + "?" + urllib.parse.urlencode(params)
    payload = _get_json(url, timeout=timeout)

    items, dropped = [], 0
    for item in payload.get("results", []):
        licence = (item.get("license") or "").lower()
        if not licence.startswith("cc0"):
            dropped += 1
            continue
        duration_ms = item.get("duration") if kind == "audio" else None
        if min_dur is not None and (duration_ms or 0) / 1000 < min_dur:
            continue
        if max_dur is not None and duration_ms and duration_ms / 1000 > max_dur:
            continue
        items.append(
            {
                "title": item.get("title"),
                "license": licence,
                "license_version": item.get("license_version"),
                "creator": item.get("creator"),
                "provider": item.get("provider"),
                "duration": (duration_ms / 1000) if duration_ms else None,
                "duration_ms": duration_ms,
                "width": item.get("width"),
                "height": item.get("height"),
                "file_url": item.get("url"),
                "source_page": item.get("foreign_landing_url"),
            }
        )
    return items, payload.get("result_count", 0), dropped


def _slug(text, limit=40):
    return re.sub(r"[^\w\-]+", "-", str(text or "file"))[:limit].strip("-") or "file"


def _load_manifest(folder):
    path = pathlib.Path(folder) / MANIFEST_NAME
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"items": []}


def get(items, dest, manifest=None, quiet=False, timeout=120):
    """ينزّل العناصر في `dest` ويكتب manifest.json جانبها. يرجع (المسارات المكتوبة, manifest)."""
    folder = pathlib.Path(dest)
    folder.mkdir(parents=True, exist_ok=True)
    data = _load_manifest(folder) if manifest is None else manifest

    written = []
    for index, item in enumerate(items, 1):
        if not str(item.get("license") or "").lower().startswith("cc0"):
            raise SystemExit(f"مرفوض: ترخيص {item.get('title')} هو {item.get('license')} مش cc0")
        suffix = pathlib.Path(urllib.parse.urlparse(item["file_url"]).path).suffix or ".bin"
        target = folder / f"{index:02d}-{_slug(item.get('title'))}{suffix}"

        request = urllib.request.Request(item["file_url"], headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = response.read()
        target.write_bytes(payload)
        written.append(str(target))
        if not quiet:
            print(f"اتحمّل: {target}")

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
        data["items"] = [i for i in data["items"] if i.get("file") != entry["file"]]
        data["items"].append(entry)

    (folder / MANIFEST_NAME).write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return written, data


def _manifests(folder):
    root = pathlib.Path(folder)
    if (root / MANIFEST_NAME).exists():
        yield root, _load_manifest(root)
    for path in sorted(root.rglob(MANIFEST_NAME)):
        if path.parent != root:
            yield path.parent, json.loads(path.read_text(encoding="utf-8"))


def audit(folder, credits_path=None):
    """يعيد التحقق من كل ملف: موجود، الـsha256 مطابق، والترخيص cc0. ويكتب credits.csv.

    بيقرأ أي manifest.json تحت الفولدر (بما فيها manifests المكتبة اللي كل صوت فيها في
    فولدر لوحده). يرجع (rows, problems) حيث rows = [(entry, issues)].
    """
    folder = pathlib.Path(folder)
    rows, problems = [], 0
    for base, manifest in _manifests(folder):
        for entry in manifest.get("items", []):
            path = base / entry["file"]
            issues = []
            if not path.exists():
                issues.append("الملف مش موجود")
            elif hashlib.sha256(path.read_bytes()).hexdigest() != entry.get("sha256"):
                issues.append("sha256 مختلف")
            if not str(entry.get("license") or "").lower().startswith("cc0"):
                issues.append(f"ترخيص مش cc0: {entry.get('license')}")
            if not entry.get("source_url"):
                issues.append("مفيش رابط مصدر")
            problems += bool(issues)
            rows.append((entry, issues))

    if not rows:
        raise SystemExit(f"مفيش manifest.json فيه عناصر تحت {folder}")

    target = pathlib.Path(credits_path) if credits_path else folder / "credits.csv"
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["file", "title", "creator", "provider", "license", "license_version", "source_url"])
        for entry, _ in rows:
            writer.writerow(
                [entry.get("file"), entry.get("title"), entry.get("creator"), entry.get("provider"),
                 entry.get("license"), entry.get("license_version"), entry.get("source_url")]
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
            items, total, dropped = search(args.query, args.kind, limit)
        except Exception as error:  # شبكة أو 429
            print(f"openverse: {error}", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps({"total": total, "dropped": dropped, "results": items},
                             ensure_ascii=False, indent=2))
            return 0
        print(f"{len(items)} نتيجة CC0 (الـAPI بيعلن {total}، والعدد بيقف عند ٢٤٠ في الاستعلامات العريضة؛ "
              f"{dropped} نتيجة اترفضت لترخيصها):")
        for index, item in enumerate(items, 1):
            extra = ""
            if item["duration"] is not None:
                extra = f" {item['duration']:.1f}s"
            elif item["width"]:
                extra = f" {item['width']}x{item['height']}"
            print(f"{index}. {item['title']} [{item['provider']}]{extra}")
            print(f"   ملف: {item['file_url']}")
            print(f"   المصدر: {item['source_page']}")
        print("\nراجع الترخيص على صفحة المصدر قبل الاستخدام. للتحميل: download --from <ملف> --pick <رقم>")
        return 0

    if args.command == "download":
        try:
            data = json.loads(pathlib.Path(args.from_path).read_text(encoding="utf-8"))
            items = data.get("results", data if isinstance(data, list) else [])
            if not 1 <= args.pick <= len(items):
                raise SystemExit(f"pick لازم يكون بين ١ و{len(items)}")
            written, _manifest = get([items[args.pick - 1]], args.out)
        except SystemExit:
            raise
        except Exception as error:
            print(f"openverse: {error}", file=sys.stderr)
            return 1
        print(f"sha256 وlicense وcreator وsource_url اتسجلوا في {pathlib.Path(args.out) / MANIFEST_NAME}")
        print("للتحقق بعدين: audit <الفولدر>")
        return 0

    rows, problems = audit(args.folder)
    for entry, issues in rows:
        state = "ok" if not issues else "مشكلة: " + "، ".join(issues)
        print(f"- {entry.get('file')}: {state}")
    print(f"\n{len(rows)} ملف، {problems} فيهم مشاكل. credits.csv اتكتب.")
    return 0 if problems == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
