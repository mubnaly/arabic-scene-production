#!/usr/bin/env python3
"""sfx_chain.py - one command: cues in, a sound-designed film plus a measured report out.

The three tools in the fixed video-sound layer, wired together:
  openverse (licence-checked source)  ->  real-sfx (place the sound on the frame)  ->  earshot (measure it)

    python3 sfx_chain.py --video film.mp4 --cues cues.json --out out/film

cues.json is a list; every entry names the moment and the sound in words:

    [
      {"t": 1.10, "sound": "cloth swoosh",  "role": "whoosh", "gain_db": 0},
      {"t": 1.20, "sound": "stick dragged", "role": "foley",  "slice": [4.3, 0.45]},
      {"t": 1.36, "sound": "dull thud",     "role": "hit",    "gain_db": -3, "highpass": 60},
      {"t": 0.00, "sound": "desert wind",   "role": "ambience", "loop_to": 3.0, "gain_db": -4}
    ]

`t` is the frame where the thing happens. `sound` is searched in the local library first; if the
library has nothing for it, it is searched on Openverse (CC0 only), downloaded into the library, and
the library is re-indexed. Anything not CC0 is refused.

What it writes into --out (a folder, created):
  <name>_sfx.mp4            the film with the new audio (video stream copied, untouched)
  <name>_sfx_track.wav      the SFX stem on its own
  report.md                 every measurement, in the order earshot gives it
  credits.csv               licence + creator + source_url for every recording used
  sheet.png                 frames + spectrogram + events + sync markers (earshot sheet)
  cues_used.json            the exact cue sheet real-sfx rendered (reproducible)
  cue_report.md             real-sfx's own per-cue table

Environment (set these if the tools live elsewhere):
  SFX_REAL_DIR   real-sfx skill folder      (default /tmp/sfxlab/skills/skills/real-sfx)
  SFX_PY         python with numpy/soundfile (default /tmp/sfxlab/venv/bin/python)
  EARSHOT_BIN    earshot executable         (default /tmp/sfxlab/venv/bin/earshot)
  SFX_LIB        sound library folder       (default /downloads/sfxlab_lib)

Install once (no payment, no API key):
  git clone https://github.com/Clipwing/skills && git clone https://github.com/Leonxlnx/earshot
  python3 -m venv venv && venv/bin/pip install numpy scipy soundfile soxr "transformers>=4.40" librosa matplotlib
  venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cpu
  venv/bin/pip install -e ./earshot[measure,images,listen]
"""

import argparse
import csv
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import openverse_cc0 as ov  # noqa: E402  (the helper next to this file)

REAL = os.environ.get("SFX_REAL_DIR", "/tmp/sfxlab/skills/skills/real-sfx")
PY = os.environ.get("SFX_PY", "/tmp/sfxlab/venv/bin/python")
EARSHOT = os.environ.get("EARSHOT_BIN", "/tmp/sfxlab/venv/bin/earshot")
LIB = os.environ.get("SFX_LIB", "/downloads/sfxlab_lib")


def die(msg):
    raise SystemExit(f"sfx_chain: {msg}")


def check_tools():
    for p, what in ((REAL, "real-sfx folder"), (PY, "python"), (EARSHOT, "earshot")):
        if not os.path.exists(p):
            die(f"{what} not found at {p} (set SFX_REAL_DIR / SFX_PY / EARSHOT_BIN, see the header)")
    if not os.path.isdir(LIB):
        os.makedirs(LIB, exist_ok=True)


def run(cmd, what, cwd=None, timeout=900):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        die(f"{what} failed ({p.returncode}):\n{(p.stderr or p.stdout).strip()[:1500]}")
    return p.stdout + p.stderr


# ---------------------------------------------------------------- library
def query_variants(sound):
    """search.py matches a substring of the folder/name, so "desert wind" never matches
    desert-wind-loop: try the phrase, the hyphenated phrase, then the words alone (longest first)."""
    s = str(sound).strip()
    words = [w for w in re.split(r"[^0-9A-Za-z]+", s) if len(w) > 2]
    out = [s, s.replace(" ", "-")]
    out += sorted(words, key=len, reverse=True)
    if len(words) > 1:
        out.append("|".join(words))
    seen, keep = set(), []
    for q in out:
        if q and q.lower() not in seen:
            seen.add(q.lower())
            keep.append(q)
    return keep


def search_library(sound, role, limit=6):
    """the first query variant that returns a hit wins; a role match is preferred but not required"""
    for q in query_variants(sound):
        cmd = [PY, os.path.join(REAL, "scripts", "search.py"), "--query", q, "--limit", str(limit), "--json"]
        if role:
            cmd[4:4] = ["--role", role]
        p = subprocess.run(cmd, cwd=REAL, capture_output=True, text=True)
        if p.returncode != 0 or not p.stdout.strip():
            continue
        try:
            hits = json.loads(p.stdout)
        except json.JSONDecodeError:
            continue
        if isinstance(hits, list) and hits:
            if role:
                same = [h for h in hits if h.get("role") == role]
                if same:
                    return same
            return hits
    return []


def index_library():
    return run([PY, os.path.join(REAL, "scripts", "build_index.py")], "build_index", cwd=REAL)


def fetch_from_openverse(sound, role, out_dir, min_dur=None, max_dur=None):
    """CC0 only; the helper refuses anything else. Returns the files written."""
    kind = "audio"
    items, total, dropped = ov.search(sound, kind, 12, 1, None, min_dur, max_dur)
    if not items:
        return 0
    # prefer recordings whose length suits the role
    if role in ("whoosh", "hit"):
        items.sort(key=lambda i: (i.get("duration") or 0))
    dest = os.path.join(LIB, re.sub(r"[^a-z0-9]+", "-", sound.lower()).strip("-") or "sound")
    written, _man = ov.get(items[:2], dest, None, quiet=True)
    return written


PITCH_CYCLE = (0, -1, 1, -2, 2)


def resolve(cues, log):
    """Give every cue a library file. Missing sounds go to Openverse, then the index is rebuilt.
    Cues that ask for the same sound take different recordings in turn; once the candidates run out the
    same file is reused with a small pitch offset, so nine swings do not sound like one swing nine times."""
    resolved, fetched = [], 0
    used = {}
    for c in cues:
        sound, role = c.get("sound") or c.get("label"), c.get("role")
        if not sound:
            die(f"cue without a sound name: {c}")
        hits = search_library(sound, role)
        if not hits:
            log(f"  '{sound}' not in the library -> openverse (cc0 only)")
            written = fetch_from_openverse(sound, role, LIB,
                                           c.get("min_dur"), c.get("max_dur"))
            if written:
                fetched += len(written)
                index_library()
                hits = search_library(sound, role)
                if not hits:
                    # the recording is downloaded but its file name does not contain the cue's
                    # words ("dull thud" -> 01-Fruit-Impact-3.mp3), so search cannot find it again:
                    # use the files we just wrote instead of declaring the sound missing
                    hits = [{"path": p, "role": role} for p in written]
        if not hits:
            die(f"nothing found for '{sound}' (role {role}) in the library or on Openverse as CC0")
        n = used.get(sound, 0)
        best = hits[n % len(hits)]
        used[sound] = n + 1
        c2 = dict(c)
        c2["file"] = best["path"]
        if n and len(hits) == 1 and "pitch" not in c2:
            c2["pitch"] = PITCH_CYCLE[n % len(PITCH_CYCLE)]
        c2.pop("sound", None)
        resolved.append(c2)
        log(f"  {c['t']:>6.2f}s  {str(sound)[:34]:34s} -> {os.path.basename(best['path'])}")
    return resolved, fetched


# ---------------------------------------------------------------- steps
def mix(video, cues, out_dir, stem):
    sheet = os.path.join(out_dir, "cues_used.json")
    json.dump({"video": os.path.abspath(video), "keep_audio": "auto", "cues": cues}, open(sheet, "w"), indent=2)
    mp4 = os.path.join(out_dir, f"{stem}_sfx.mp4")
    out = run([PY, os.path.join(REAL, "scripts", "mix.py"), sheet, "--out", mp4], "mix.py", cwd=REAL)
    return mp4, sheet, out


def earshot(cmd, *args, timeout=600):
    return run([EARSHOT, "--threads", os.environ.get("EARSHOT_THREADS", "2"), cmd, *args], f"earshot {cmd}",
               timeout=timeout)


def main(argv=None):
    ap = argparse.ArgumentParser(description="cues in -> sourced, placed, measured film out.")
    ap.add_argument("--video", required=True)
    ap.add_argument("--cues", required=True, help="JSON list of {t, sound, role, ...}")
    ap.add_argument("--out", required=True, help="output folder")
    ap.add_argument("--name", help="output file stem (default: the video's stem)")
    ap.add_argument("--no-fetch", action="store_true", help="library only; never call Openverse")
    ap.add_argument("--skip-sheet", action="store_true", help="skip the sheet.png (earshot models needed)")
    ap.add_argument("--json", action="store_true", help="print the summary as JSON")
    a = ap.parse_args(argv)

    check_tools()
    log = lambda s: print(s, flush=True)
    t0 = time.time()
    cues = json.load(open(a.cues))
    if isinstance(cues, dict):
        cues = cues.get("cues") or cues.get("events") or die("cues file has no 'cues' list")
    if not cues:
        die("cues list is empty")
    out_dir = os.path.abspath(a.out)
    os.makedirs(out_dir, exist_ok=True)
    stem = a.name or os.path.splitext(os.path.basename(a.video))[0]

    log(f"1/4 resolving {len(cues)} cue(s)")
    if a.no_fetch:
        resolved = []
        for c in cues:
            hits = search_library(c.get("sound") or c.get("label"), c.get("role"))
            if not hits:
                die(f"'{c.get('sound')}' not in the library and --no-fetch was given")
            c2 = dict(c)
            c2["file"] = hits[0]["path"]
            c2.pop("sound", None)
            resolved.append(c2)
            log(f"  {c['t']:>6.2f}s  {str(c.get('sound'))[:34]:34s} -> {os.path.basename(hits[0]['path'])}")
        fetched = 0
    else:
        resolved, fetched = resolve(cues, log)

    log("2/4 placing with real-sfx (mix.py)")
    mp4, sheet_path, mix_out = mix(a.video, resolved, out_dir, stem)
    loud = next((ln for ln in mix_out.splitlines() if ln.startswith("loudness:")), "")
    log("  " + loud.strip())

    log("3/4 measuring with earshot")
    times = ",".join(f"{c['t']:.2f}" for c in resolved if c.get("role") != "ambience")
    timeline_txt = earshot("timeline", mp4, "--cues", times, "--out",
                           os.path.join(out_dir, "timeline.json"))
    realness_txt = earshot("realness", mp4)
    measure_txt = earshot("measure", mp4)
    try:
        describe_txt = earshot("describe", mp4)
    except SystemExit:
        describe_txt = "(describe unavailable)"
    sheet_txt = ""
    if not a.skip_sheet:
        try:
            earshot("sheet", mp4, "--cues", times, "-o", os.path.join(out_dir, "sheet.png"),
                    "--width", "1500", "--detail", "low")
        except SystemExit as e:
            sheet_txt = f"(sheet failed: {e})"

    log("4/4 credits")
    credits = os.path.join(out_dir, "credits.csv")
    ov.audit(LIB, credits)
    rows = list(csv.DictReader(open(credits))) if os.path.exists(credits) else []
    used = {os.path.basename(c.get("file", "")) for c in resolved}
    used_rows = [r for r in rows if os.path.basename(r["file"]) in used] or rows

    # ------------------------------------------------------------ report
    m = re.search(r"Sync to .*?\n|Sync to [^\n]*?(?=\.\s|$)", timeline_txt, re.S)
    sync_line = m.group(0).strip() if m else ""
    sum_line = timeline_txt.splitlines()[0] if timeline_txt else ""
    real_line = realness_txt.splitlines()[0] if realness_txt else ""
    meas_line = measure_txt.splitlines()[0] if measure_txt else ""
    rep = [f"# {os.path.basename(mp4)} - sound layer report", "",
           f"video: `{a.video}`", f"cues: {len(resolved)}  ({fetched} fetched from Openverse)", "",
           "## 1. Placement (real-sfx mix.py)", "", "```", loud.strip() or "(no loudness line)", "```",
           "", "## 2. Sync (earshot timeline --cues)", "", "```", sum_line, sync_line, "```", "",
           "## 3. Realness (earshot realness)", "", "```", real_line.split(": ", 1)[-1], "```", "",
           "## 4. Loudness and levels (earshot measure)", "", "```", meas_line.split(": ", 1)[-1], "```", "",
           "## 5. What it sounds like (earshot describe)", "", "```",
           "\n".join(describe_txt.splitlines()[:8]) or "(none)", "```", "",
           "## 6. Cues as placed", "", "| t | sound | file | role |", "|---|---|---|---|"]
    for c in resolved:
        rep.append(f"| {c['t']:.2f} | {c.get('label') or ''} | {os.path.basename(c.get('file', ''))} | {c.get('role', '')} |")
    rep += ["", "## 7. Licences", "", "| file | licence | creator | source |", "|---|---|---|---|"]
    for r in used_rows:
        rep.append(f"| {os.path.basename(r['file'])} | {r['license']}/{r['license_version']} | {r['creator']} | {r['source_url']} |")
    rep += ["", "All audio is CC0 (public domain): no attribution is legally required; the table is kept so a",
            "credit can be given anyway and so a licence can be re-checked later.", ""]
    open(os.path.join(out_dir, "report.md"), "w").write("\n".join(rep))

    summary = {"video": a.video, "out": out_dir, "mp4": mp4,
               "cues": len(resolved), "fetched_from_openverse": fetched,
               "loudness_line": loud.strip(), "sync_line": sync_line,
               "realness_line": real_line, "measure_line": meas_line,
               "report": os.path.join(out_dir, "report.md"), "credits": credits,
               "seconds": round(time.time() - t0, 1)}
    print(json.dumps(summary, indent=2) if a.json else
          f"\ndone in {summary['seconds']}s -> {mp4}\nreport: {summary['report']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
