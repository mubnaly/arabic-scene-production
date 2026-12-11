#!/usr/bin/env python3
"""bed.py - drive a sparse SFX film to its loudness target, or say plainly that it cannot be done.

A 3-second scene of a few real sounds has a high peak-to-loudness ratio: the mixer normalises to
-14 LUFS, hits the true-peak ceiling first, and lands at -20. More gain on one sound does not help
(it raises the peak, and the master gain drops by as much). What does help is a steady bed under the
whole film: it fills the gaps, lowers the crest factor, and lets the normaliser reach the target.

    python3 bed.py --video film.mp4 --cues cues.json --out out/film [--target -14] [--tol 0.5]

It renders through real-sfx (`bed.py` adds the bed cue, `mix.py` mixes) and measures with earshot
(`measure`). It walks the bed level up from real-sfx's own default (-54 dBFS) and stops at the first
level that lands within tolerance of the target. If no level inside the allowed range gets there, it
says so, prints the table it measured, and leaves the loudest bed it tried in place ONLY with
--force; otherwise the film stays at the level it can honestly reach.

Rules it will not break:
  * the bed is a real recording from the library, never synthesized (real-sfx bed.py refuses otherwise)
  * the bed level never goes above --max-bed-dbfs (default -30): past that a listener hears a hum, not a room
  * a film shorter than --min-seconds (default 8) is reported as too short for the bed to fix

Writes into --out: <name>_sfx.mp4, report.md, bed_tries.json, and the usual real-sfx stems.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time

STACK = os.environ.get("SFX_STACK_HOME", os.path.expanduser("~/.local/share/sfx-stack"))
REAL = os.environ.get("SFX_REAL_DIR", os.path.join(STACK, "src/skills/skills/real-sfx"))
PY = os.environ.get("SFX_PY", os.path.join(STACK, "venv/bin/python"))
EARSHOT = os.environ.get("EARSHOT_BIN", os.path.join(STACK, "venv/bin/earshot"))
CEILING_DB = os.environ.get("SFX_CEILING_DB", "-1.5")


def die(msg):
    raise SystemExit(f"bed: {msg}")


def run(cmd, what, cwd=None, timeout=900):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        die(f"{what} failed ({p.returncode}):\n{(p.stderr or p.stdout).strip()[:1200]}")
    return p.stdout + p.stderr


def duration_of(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    try:
        return float(p.stdout.strip())
    except ValueError:
        die(f"cannot read the duration of {path}")


def lufs_of(path):
    out = run([EARSHOT, "measure", path], "earshot measure")
    m = re.search(r"(-?\d+\.\d+)\s*LUFS", out)
    if not m:
        die(f"earshot measure printed no LUFS:\n{out[:500]}")
    tp = re.search(r"true peak (-?\d+\.\d+) dBTP", out)
    return float(m.group(1)), (float(tp.group(1)) if tp else None)


def render(video, sheet, out_dir, stem, ceiling_db=None):
    mp4 = os.path.join(out_dir, f"{stem}_sfx.mp4")
    cmd = [PY, os.path.join(REAL, "scripts", "mix.py"), sheet, "--out", mp4]
    if ceiling_db or CEILING_DB:
        cmd += ["--ceiling-db", str(ceiling_db or CEILING_DB)]
    out = run(cmd, "mix.py", cwd=REAL)
    return mp4, out


def main(argv=None):
    ap = argparse.ArgumentParser(description="steady bed + loudness target, or an honest no")
    ap.add_argument("--video", required=True)
    ap.add_argument("--cues", required=True, help="real-sfx cue sheet (or the chain's cues_used.json)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--name")
    ap.add_argument("--target", type=float, default=-14.0)
    ap.add_argument("--tol", type=float, default=0.5)
    ap.add_argument("--start-dbfs", type=float, default=-54.0)
    ap.add_argument("--max-bed-dbfs", type=float, default=-30.0)
    ap.add_argument("--min-seconds", type=float, default=8.0)
    ap.add_argument("--bed-id", help="a specific library id for the bed (real-sfx bed.py --id)")
    ap.add_argument("--bed-query", help="words of the recording to use for the bed (real-sfx bed.py --query)")
    ap.add_argument("--tone-any", action="store_true", help="let real-sfx take a brighter bed (bed.py --tone any)")
    ap.add_argument("--force", action="store_true", help="keep the loudest bed tried even if it misses the target")
    ap.add_argument("--ceiling-db", default=None, help=f"true-peak ceiling for mix.py (default {CEILING_DB})")
    a = ap.parse_args(argv)

    for p, what in ((REAL, "real-sfx folder"), (PY, "python"), (EARSHOT, "earshot")):
        if not os.path.exists(p):
            die(f"{what} not found at {p}\n"
                f"  run: bash tools/setup_audio_stack.sh   then: source {STACK}/stack.env")
    out_dir = os.path.abspath(a.out)
    os.makedirs(out_dir, exist_ok=True)
    stem = a.name or os.path.splitext(os.path.basename(a.video))[0]
    dur = duration_of(a.video)

    base_sheet = os.path.join(out_dir, "cues_bed.json")
    shutil.copyfile(a.cues, base_sheet)
    sheet = json.load(open(base_sheet))
    if isinstance(sheet, dict):
        sheet.setdefault("video", os.path.abspath(a.video))
        json.dump(sheet, open(base_sheet, "w"), indent=2)

    print(f"film {dur:.2f}s, target {a.target} LUFS +/-{a.tol}", flush=True)
    if dur < a.min_seconds:
        print(f"note: a {dur:.1f}s film is under the {a.min_seconds:.0f}s this driver trusts; a bed may not "
              f"reach the target. Trying anyway - the table below is the answer.", flush=True)

    # 1. what the film does with no bed at all
    no_bed = os.path.join(out_dir, "cues_nobed.json")
    shutil.copyfile(a.cues, no_bed)
    mp4, out = render(a.video, no_bed, out_dir, stem, a.ceiling_db)
    l0, tp0 = lufs_of(mp4)
    tries = [{"bed_dbfs": None, "lufs": l0, "true_peak": tp0}]
    print(f"  no bed: {l0:.1f} LUFS (true peak {tp0})", flush=True)

    best = None
    level = a.start_dbfs
    # 2. walk the bed up until the target is met or the ceiling of what is allowed is reached
    for step in range(9):
        sheet_path = os.path.join(out_dir, "cues_bed.json")
        shutil.copyfile(a.cues, sheet_path)
        cmd = [PY, os.path.join(REAL, "scripts", "bed.py"), sheet_path, "--level", str(level)]
        if a.bed_id:
            cmd += ["--id", str(a.bed_id)]
        if a.bed_query:
            cmd += ["--query", a.bed_query]
        if a.tone_any:
            cmd += ["--tone", "any"]
        try:
            run(cmd, "bed.py", cwd=REAL)
        except SystemExit as e:
            print(f"  bed.py refused: {e}", flush=True)
            break
        mp4, out = render(a.video, sheet_path, out_dir, stem, a.ceiling_db)
        lufs, tp = lufs_of(mp4)
        tries.append({"bed_dbfs": level, "lufs": lufs, "true_peak": tp})
        print(f"  bed {level:>6.1f} dBFS -> {lufs:.1f} LUFS (true peak {tp})", flush=True)
        best = {"bed_dbfs": level, "lufs": lufs, "true_peak": tp}
        if abs(lufs - a.target) <= a.tol:
            break
        # a bed lifts loudness roughly 1:1 in dB while it is not yet the loudest thing;
        # move by what is missing, in steps of at most 8 dB, and never past the ceiling
        gap = a.target - lufs
        step_db = max(-8.0, min(8.0, gap))
        nxt = level + step_db
        if nxt <= level and lufs < a.target:
            nxt = level + 2.0          # no progress: keep pushing a little
        if nxt > a.max_bed_dbfs:
            if level >= a.max_bed_dbfs:
                break
            nxt = a.max_bed_dbfs
        level = round(nxt, 1)

    hit = best and abs(best["lufs"] - a.target) <= a.tol
    # 3. leave the best result in place, or the honest one
    if not hit and not a.force:
        mp4, out = render(a.video, no_bed, out_dir, stem, a.ceiling_db)
        lufs, tp = lufs_of(mp4)
        if best:
            verdict = (f"not reached: no bed level up to {a.max_bed_dbfs:g} dBFS got this film to "
                       f"{a.target:g} LUFS. Best seen {best['lufs']:.1f} LUFS at bed {best['bed_dbfs']:g} dBFS; "
                       f"shipped the film without a bed at {lufs:.1f} LUFS.")
        else:
            verdict = (f"no bed was added at all: real-sfx found no recording in the library that fits "
                       f"(steady, dark, not throbbing). The film ships at {lufs:.1f} LUFS with no bed. "
                       f"Fix: add a steady room-tone / low-wind recording to the library, or pass --bed-id.")
        print(verdict, flush=True)
    elif best:
        verdict = (f"{'reached' if hit else 'missed (--force)'}: {best['lufs']:.1f} LUFS at bed "
                   f"{best['bed_dbfs']:g} dBFS (true peak {best['true_peak']}).")
        print(verdict, flush=True)
    else:
        verdict = "no bed was added (--force with nothing to force)."
        print(verdict, flush=True)

    json.dump({"video": a.video, "duration_s": round(dur, 2), "target": a.target, "tol": a.tol,
               "tries": tries, "chosen": best, "hit": bool(hit), "verdict": verdict,
               "max_bed_dbfs": a.max_bed_dbfs},
              open(os.path.join(out_dir, "bed_tries.json"), "w"), indent=2)

    lines = [f"# bed / loudness report - {os.path.basename(mp4)}", "",
             f"film {dur:.2f}s, target {a.target:g} LUFS +/-{a.tol:g}", "",
             "| bed level (dBFS, median 250 ms) | integrated LUFS | true peak |", "|---|---|---|"]
    for t in tries:
        lvl = "no bed" if t["bed_dbfs"] is None else f"{t['bed_dbfs']:g}"
        lines.append(f"| {lvl} | {t['lufs']:.1f} | {t['true_peak']} |")
    lines += ["", f"**{verdict}**", "",
              "A bed is a real recording, chosen by real-sfx for steadiness (nothing that throbs).",
              "Listen with and without it before shipping: the scripts cannot hear that a bed is not in the way."]
    open(os.path.join(out_dir, "report.md"), "w").write("\n".join(lines))
    print(f"\n-> {mp4}\nreport: {os.path.join(out_dir, 'report.md')}", flush=True)
    return 0 if hit or a.force else 2


if __name__ == "__main__":
    sys.exit(main())
