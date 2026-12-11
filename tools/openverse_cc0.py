#!/usr/bin/env python3
"""openverse_cc0.py - CC0-only search and download against the Openverse API (api.openverse.org).

Why this exists: Openverse indexes ~800M openly-licensed images and audio, but it does NOT verify the
licence of each individual file (its own docs say so). Anything that pulls media for a real project has
to filter the licence itself and keep a record. This script only ever accepts license == "cc0", writes a
manifest.json next to every download (source URL, provider, creator, licence, sha256) and can audit a
folder afterwards.

No API key, no account, no cost. Standard library only (Python 3.9+).

Usage
  python3 openverse_cc0.py search --q "footsteps sand" --kind audio --n 8
  python3 openverse_cc0.py search --q "desert dusk" --kind image --n 5 --json
  python3 openverse_cc0.py get --q "footsteps sand" --kind audio --pick 2 --out lib/steps --as step
  python3 openverse_cc0.py get --id 51bcda21-8c54-4019-a500-b4032c7030ef --out lib/wood --as staff
  python3 openverse_cc0.py audit lib/            # every manifest must be cc0 and every file must match its sha256
  python3 openverse_cc0.py audit lib/ --csv lib/credits.csv

Options that matter
  --kind audio|image     audio = recordings (mp3 preview of the source file), image = stills
  --min-dur / --max-dur  seconds, audio only
  --provider NAME        e.g. freesound, jamendo, flickr
  --no-preview-warn      silence the mp3-preview note

What you actually get
  Openverse hands out a PREVIEW of audio (usually an mp3 re-encode of the original, hq ~128-192 kbps,
  full length for Freesound). The untouched WAV usually sits behind the provider's own API and a key.
  For sound design the preview is usable; if a project needs the master, follow `source_url` by hand.
"""

import argparse
import csv
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.openverse.org/v1"
UA = "openverse-cc0-helper/1.0 (+https://api.openverse.org)"
ONLY_LICENSE = "cc0"          # hard rule: nothing else is ever accepted
FIELDS = ("id", "title", "creator", "license", "license_version", "provider", "source",
          "foreign_landing_url", "url", "duration", "filesize", "filetype", "width", "height")


def _get(url, tries=4):
    last = None
    for i in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                last = e
                time.sleep(1.5 * (i + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError) as e:
            last = e
            time.sleep(1.5 * (i + 1))
    raise SystemExit(f"openverse: giving up after {tries} tries: {last}")


def search(q, kind="audio", n=10, page=1, provider=None, min_dur=None, max_dur=None):
    """Return only CC0 results. Everything else is dropped before it can be used."""
    params = {"q": q, "license": ONLY_LICENSE, "page_size": min(50, max(1, n)), "page": page}
    if provider:
        params["source"] = provider
    if kind == "audio":
        if min_dur is not None:
            params["duration"] = f"gte:{int(min_dur * 1000)}"
        if max_dur is not None:
            params["duration"] = (params.get("duration", "") + "," if "duration" in params else "") + \
                                 f"lte:{int(max_dur * 1000)}"
    url = f"{API}/{kind}/?" + urllib.parse.urlencode(params)
    data = _get(url)
    kept, dropped = [], 0
    for item in data.get("results") or []:
        if (item.get("license") or "").lower() != ONLY_LICENSE:
            dropped += 1
            continue
        kept.append(item)
    return kept, data.get("result_count", 0), dropped


def _row(item):
    return {k: item.get(k) for k in FIELDS}


def _fmt(item):
    dur = item.get("duration")
    d = f"{dur / 1000:6.1f}s" if dur else "     -  "
    who = (item.get("creator") or "?")[:22]
    return f"{item.get('license')}/{item.get('license_version')} {d} {str(item.get('provider'))[:12]:12s} {who:22s} {str(item.get('title'))[:60]}"


def _download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r, open(dest, "wb") as f:
        data = r.read()
        f.write(data)
    return data


def _ext(item, url):
    guess = (item.get("filetype") or "").lower()
    if guess in ("mp3", "wav", "ogg", "flac", "m4a", "aiff", "aif"):
        return "." + guess
    path = urllib.parse.urlparse(url).path
    ext = os.path.splitext(path)[1].lower()
    return ext if ext else (".jpg" if item.get("width") else ".bin")


def get(items, out, as_name, quiet=False):
    os.makedirs(out, exist_ok=True)
    man_path = os.path.join(out, "manifest.json")
    manifest = {"openverse_api": API, "license_filter": ONLY_LICENSE,
                "note": "Openverse does not verify per-file licences. This manifest is the record: "
                        "check each source_url before publishing.",
                "items": []}
    if os.path.exists(man_path):
        try:
            manifest.update(json.load(open(man_path)))
        except Exception:
            pass
    written = []
    for i, item in enumerate(items, 1):
        if (item.get("license") or "").lower() != ONLY_LICENSE:
            print(f"  REFUSED {item.get('title')!r}: licence {item.get('license')} is not cc0", file=sys.stderr)
            continue
        url = item.get("url")
        if not url:
            print(f"  SKIP {item.get('title')!r}: no downloadable url", file=sys.stderr)
            continue
        base = as_name or item.get("title") or f"item{i}"
        base = "".join(c if (c.isalnum() or c in "-_") else "-" for c in str(base))[:60].strip("-") or f"item{i}"
        dest = os.path.join(out, f"{base}{_ext(item, url)}")
        k = 2
        while os.path.exists(dest):
            dest = os.path.join(out, f"{base}-{k}{_ext(item, url)}")
            k += 1
        try:
            blob = _download(url, dest)
        except Exception as e:
            print(f"  FAILED {item.get('title')!r}: {e}", file=sys.stderr)
            continue
        entry = {"file": os.path.basename(dest), "sha256": hashlib.sha256(blob).hexdigest(),
                 "bytes": len(blob), **_row(item),
                 "source_url": item.get("foreign_landing_url") or url,
                 "download_url": url,
                 "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        manifest["items"].append(entry)
        written.append(entry)
        if not quiet:
            print(f"  saved {os.path.basename(dest)}  ({len(blob) / 1024:.0f} KB)  {_fmt(item)}")
    json.dump(manifest, open(man_path, "w"), indent=2)
    return written, man_path


def audit(folder, csv_out=None):
    bad, rows = [], []
    for root, _dirs, files in os.walk(folder):
        if "manifest.json" not in files:
            continue
        man = json.load(open(os.path.join(root, "manifest.json")))
        for e in man.get("items", []):
            path = os.path.join(root, e.get("file", ""))
            ok = os.path.exists(path)
            digest = None
            if ok:
                digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
                ok = digest == e.get("sha256")
            lic_ok = (e.get("license") or "").lower() == ONLY_LICENSE
            if not (ok and lic_ok):
                bad.append((path, "licence" if not lic_ok else "file/sha256"))
            rows.append({"file": path, "license": e.get("license"), "license_version": e.get("license_version"),
                         "creator": e.get("creator"), "provider": e.get("provider"),
                         "title": e.get("title"), "source_url": e.get("source_url"), "ok": ok and lic_ok})
    print(f"audit: {len(rows)} manifest entries, {len(bad)} problem(s)")
    for p, why in bad:
        print(f"  PROBLEM {p}: {why}")
    if csv_out and rows:
        with open(csv_out, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print(f"credits -> {csv_out}")
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="CC0-only Openverse search/download with a licence manifest.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("search", help="find CC0 audio or images")
    s.add_argument("kind_pos", nargs="?", choices=["audio", "image"], help="audio|image (positional form)")
    s.add_argument("q_pos", nargs="?", help="the query (positional form)")
    s.add_argument("--q")
    s.add_argument("--kind", choices=["audio", "image"])
    s.add_argument("--n", "--limit", dest="n", type=int, default=10)
    s.add_argument("--page", type=int, default=1)
    s.add_argument("--provider")
    s.add_argument("--min-dur", type=float)
    s.add_argument("--max-dur", type=float)
    s.add_argument("--json", action="store_true")

    g = sub.add_parser("get", help="download CC0 results into a folder with manifest.json")
    g.add_argument("--q")
    g.add_argument("--id", help="Openverse result id")
    g.add_argument("--kind", default="audio", choices=["audio", "image"])
    g.add_argument("--pick", default="1", help="1-based index, comma list, or 'all' (search mode)")
    g.add_argument("--n", "--limit", dest="n", type=int, default=10)
    g.add_argument("--provider")
    g.add_argument("--min-dur", type=float)
    g.add_argument("--max-dur", type=float)
    g.add_argument("--out", required=True)
    g.add_argument("--as", dest="as_name", help="file name stem for a single download")
    g.add_argument("--json", action="store_true")

    d = sub.add_parser("download", help="download from a saved search result (download --from results.json)")
    d.add_argument("--from", dest="from_file", required=True, help="a results JSON written by `search --json`")
    d.add_argument("--pick", default="1", help="1-based index, comma list, or 'all'")
    d.add_argument("--out", required=True)
    d.add_argument("--as", dest="as_name")
    d.add_argument("--json", action="store_true")

    a = sub.add_parser("audit", help="re-check licences and sha256 of everything downloaded")
    a.add_argument("folder")
    a.add_argument("--csv")

    args = ap.parse_args(argv)

    if args.cmd == "search":
        args.kind = args.kind or args.kind_pos or "audio"
        args.q = args.q or args.q_pos
        if not args.q:
            raise SystemExit("openverse: give a query, e.g. search audio \"wind\"")
        items, total, dropped = search(args.q, args.kind, args.n, args.page, args.provider,
                                       args.min_dur, args.max_dur)
        if args.json:
            print(json.dumps({"query": args.q, "kind": args.kind, "total_cc0": total,
                              "dropped_non_cc0": dropped,
                              "results": [{**_row(i), "url": i.get("url"),
                                           "source_url": i.get("foreign_landing_url")}
                                          for i in items]}, indent=2))
        else:
            print(f"{total} CC0 {args.kind} results for {args.q!r}"
                  + (f" ({dropped} non-CC0 dropped client-side)" if dropped else ""))
            for i, item in enumerate(items, 1):
                print(f"{i:2d}. {_fmt(item)}")
                print(f"    {item.get('foreign_landing_url') or ''}")
        return 0

    if args.cmd == "get":
        if args.id:
            item = _get(f"{API}/{args.kind}/{urllib.parse.quote(args.id)}/")
            if (item.get("license") or "").lower() != ONLY_LICENSE:
                raise SystemExit(f"openverse: result {args.id} is {item.get('license')}, not cc0 - refused")
            items = [item]
        else:
            if not args.q:
                raise SystemExit("openverse: give --q or --id")
            items, total, _d = search(args.q, args.kind, max(args.n, 20), 1, args.provider,
                                      args.min_dur, args.max_dur)
            if not items:
                raise SystemExit(f"openverse: no CC0 results for {args.q!r}")
            if args.pick == "all":
                items = items[:args.n]
            else:
                idx = [int(x) for x in str(args.pick).replace(" ", "").split(",") if x]
                items = [items[i - 1] for i in idx if 0 < i <= len(items)]
        written, man = get(items, args.out, args.as_name)
        print(f"{len(written)} file(s) -> {args.out}  manifest: {man}")
        if args.json:
            print(json.dumps(written, indent=2))
        return 0

    if args.cmd == "download":
        blob = json.load(open(args.from_file))
        results = blob.get("results") if isinstance(blob, dict) else blob
        if not results:
            raise SystemExit(f"openverse: {args.from_file} has no results")
        if args.pick == "all":
            items = results
        else:
            idx = [int(x) for x in str(args.pick).replace(" ", "").split(",") if x]
            items = [results[i - 1] for i in idx if 0 < i <= len(results)]
        if not items:
            raise SystemExit("openverse: --pick is out of range")
        written, man = get(items, args.out, args.as_name)
        print(f"{len(written)} file(s) -> {args.out}  manifest: {man}")
        if args.json:
            print(json.dumps(written, indent=2))
        return 0

    if args.cmd == "audit":
        return audit(args.folder, args.csv)


if __name__ == "__main__":
    sys.exit(main())
