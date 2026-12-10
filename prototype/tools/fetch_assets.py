#!/usr/bin/env python3
"""Fetch generated art plates from Pollinations (free tier: 1 image / 45 s per IP).

Each run fetches as many missing plates as fit in the time budget, then stops;
re-run to continue. Files are never overwritten, so a rerun is a resume.
"""
import json, os, sys, time, urllib.parse, urllib.request

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "gen")
os.makedirs(OUT, exist_ok=True)

JOBS = [
    dict(name="sky", prompt=(
        "anime background painting, vast dramatic sunset sky, huge layered cumulus clouds "
        "glowing orange violet and gold, sun near the horizon, no ground, no land, no characters, "
        "painterly, cinematic, high detail"), w=1344, h=768, seed=101),
    dict(name="mountains", prompt=(
        "silhouette of a distant mountain range at dusk, flat dark violet shape, isolated on a "
        "plain pure white background, no sky, no ground, no clouds, clean crisp edges, vector-like"), w=1344, h=768, seed=202),
    dict(name="plain_army", prompt=(
        "wide anime background painting of a dusty plain at sunset, a distant army formation of "
        "tiny soldiers with spears and red banners along the horizon, warm dust haze, no sky, "
        "no characters in front, painterly, cinematic"), w=1344, h=768, seed=303),
    dict(name="warrior", prompt=(
        "full body anime warrior, historical lamellar armor, long flowing dark cloak, three quarter "
        "view facing right, detailed seinen anime line art, cel shaded, dramatic lighting, standing "
        "pose, isolated on a plain pure white background, no shadow, no text"), w=832, h=1216, seed=404),
    dict(name="foreground", prompt=(
        "dry grass tufts and small rocks foreground silhouette, sunset backlight, isolated on a "
        "plain pure white background, anime style, clean crisp edges, no text"), w=1344, h=768, seed=505),
]

PACE = 48.0


def fetch(job):
    q = urllib.parse.quote(job["prompt"])
    url = ("https://image.pollinations.ai/prompt/%s?width=%d&height=%d&seed=%d&nologo=true&model=flux"
           % (q, job["w"], job["h"], job["seed"]))
    req = urllib.request.Request(url, headers={"User-Agent": "instinct-studio/0.1"})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
        ctype = r.headers.get("content-type", "")
    if not ctype.startswith("image/") or len(data) < 8000:
        raise RuntimeError("not an image: %s %s" % (ctype, data[:200]))
    path = os.path.join(OUT, job["name"] + ".jpg")
    open(path, "wb").write(data)
    return path, len(data)


def main():
    budget = float(sys.argv[1]) if len(sys.argv) > 1 else 100.0
    t0 = time.time()
    done = []
    for job in JOBS:
        path = os.path.join(OUT, job["name"] + ".jpg")
        if os.path.exists(path) and os.path.getsize(path) > 8000:
            continue
        if time.time() - t0 > budget:
            break
        for attempt in range(2):
            try:
                p, n = fetch(job)
                done.append((job["name"], n))
                print("OK   %-12s %7d bytes" % (job["name"], n), flush=True)
                break
            except Exception as e:
                print("FAIL %-12s %s" % (job["name"], str(e)[:160]), flush=True)
                time.sleep(PACE)
        # pace to the free-tier limit
        if time.time() - t0 + PACE <= budget:
            time.sleep(PACE)
    left = [j["name"] for j in JOBS
            if not (os.path.exists(os.path.join(OUT, j["name"] + ".jpg"))
                    and os.path.getsize(os.path.join(OUT, j["name"] + ".jpg")) > 8000)]
    print("fetched:", [d[0] for d in done], "still missing:", left, flush=True)


if __name__ == "__main__":
    main()
