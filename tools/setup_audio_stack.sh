#!/usr/bin/env bash
# setup_audio_stack.sh - install the fixed video-sound layer from nothing.
#
#   bash tools/setup_audio_stack.sh [--prefix DIR] [--no-models] [--ffmpeg-check-only]
#
# What it installs, and where (nothing goes to /tmp):
#   $PREFIX/venv          python with earshot + its deps, pinned by requirements-audio.txt
#   $PREFIX/src/earshot   earshot at a pinned commit (the measuring tool)
#   $PREFIX/src/skills    Clipwing/skills at a pinned commit; real-sfx is skills/skills/real-sfx
#   $PREFIX/library       the sound library real-sfx indexes (CC0 recordings live here)
#   $PREFIX/stack.env     the four variables the chain reads; `source` it in any new shell
#
# PREFIX defaults to $HOME/.local/share/sfx-stack. It is resumable: run it again and it
# skips what is already there.
#
# Requires: git, curl, python3 >= 3.10 with venv, ffmpeg + ffprobe on PATH.
# No API key, no account, no payment.
set -euo pipefail

PREFIX="${SFX_STACK_HOME:-$HOME/.local/share/sfx-stack}"
FETCH_MODELS=1
CHECK_ONLY=0
REAL_SFX_PIN="edbefcbc3474869e6cc1e8a7ca583b0efd0dab7e"
EARSHOT_PIN="7a7f7c5c70d4a763a1eca4b3666af7c77e313f97"

while [ $# -gt 0 ]; do
  case "$1" in
    --prefix) PREFIX="$2"; shift 2 ;;
    --no-models) FETCH_MODELS=0; shift ;;
    --ffmpeg-check-only) CHECK_ONLY=1; shift ;;
    -h|--help) sed -n '2,20p' "$0"; exit 0 ;;
    *) echo "setup_audio_stack: unknown option $1" >&2; exit 2 ;;
  esac
done

say() { printf '\n\033[1m== %s\033[0m\n' "$*"; }
ok()  { printf '   ok   %s\n' "$*"; }
bad() { printf '   FAIL %s\n' "$*"; }

need() {
  command -v "$1" >/dev/null 2>&1 || { bad "$1 is not on PATH"; return 1; }
  ok "$1 -> $(command -v "$1")"
}

say "1/7 tools"
missing=0
for t in git curl python3 ffmpeg ffprobe; do need "$t" || missing=1; done
if [ "$missing" = 1 ]; then
  cat >&2 <<'MSG'

Missing a tool. On Debian/Ubuntu:
  sudo apt-get install -y git curl python3 python3-venv ffmpeg
ffmpeg from the distro is enough for placement and mixing. The optional frame sheets
(real-sfx look.py / sheet.py) need a build WITH drawtext; a static build from
https://github.com/BtbN/FFmpeg-Builds/releases has it, plus rubberband.
MSG
  exit 1
fi

PYV=$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])')
if python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)'; then
  ok "python $PYV"
else
  bad "python $PYV is too old; earshot needs 3.10+"; exit 1
fi

# ffmpeg features the stack actually uses
for f in loudnorm acompressor sidechaincompress amix; do
  if ffmpeg -hide_banner -filters 2>/dev/null | grep -qE "^ *[TSC.]+ +$f "; then
    ok "ffmpeg filter $f"
  else
    bad "ffmpeg filter $f missing (mixing needs it)"
  fi
done
if ffmpeg -hide_banner -filters 2>/dev/null | grep -qE "^ *[TSC.]+ +drawtext "; then
  ok "ffmpeg filter drawtext (frame sheets)"
else
  printf '   warn drawtext missing: placement and mixing still work, sheet.png/look.py will not\n'
fi
if ffmpeg -hide_banner -filters 2>/dev/null | grep -qE "^ *[TSC.]+ +rubberband "; then
  ok "ffmpeg filter rubberband"
else
  printf '   warn rubberband missing: real-sfx pitch shifts fall back to asetrate+atempo (fine)\n'
fi

[ "$CHECK_ONLY" = 1 ] && { say "check only, nothing installed"; exit 0; }

say "2/7 prefix $PREFIX"
mkdir -p "$PREFIX"/{src,library,work}
ok "$PREFIX"

say "3/7 python venv"
if [ -x "$PREFIX/venv/bin/python" ]; then
  ok "venv already there ($("$PREFIX/venv/bin/python" -V 2>&1))"
else
  python3 -m venv "$PREFIX/venv"
  ok "created $PREFIX/venv"
fi
VENV="$PREFIX/venv/bin"

say "4/7 pinned requirements"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REQ="$HERE/requirements-audio.txt"
[ -f "$REQ" ] || { bad "requirements-audio.txt not next to this script"; exit 1; }
"$VENV/pip" install -q --upgrade pip
"$VENV/pip" install -q -r "$REQ"
ok "numpy $("$VENV/python" -c 'import numpy;print(numpy.__version__)') | " \
   "torch $("$VENV/python" -c 'import torch;print(torch.__version__)') | " \
   "librosa $("$VENV/python" -c 'import librosa;print(librosa.__version__)')"

say "5/7 earshot @ ${EARSHOT_PIN:0:8}"
if [ -d "$PREFIX/src/earshot/.git" ]; then
  git -C "$PREFIX/src/earshot" fetch -q origin && git -C "$PREFIX/src/earshot" checkout -q "$EARSHOT_PIN"
else
  git clone -q https://github.com/Leonxlnx/earshot.git "$PREFIX/src/earshot"
  git -C "$PREFIX/src/earshot" checkout -q "$EARSHOT_PIN"
fi
"$VENV/pip" install -q --no-deps -e "$PREFIX/src/earshot"
ok "earshot $("$VENV/earshot" --version 2>/dev/null || echo installed)"

say "6/7 real-sfx @ ${REAL_SFX_PIN:0:8}"
if [ -d "$PREFIX/src/skills/.git" ]; then
  git -C "$PREFIX/src/skills" fetch -q origin && git -C "$PREFIX/src/skills" checkout -q "$REAL_SFX_PIN"
else
  git clone -q https://github.com/Clipwing/skills.git "$PREFIX/src/skills"
  git -C "$PREFIX/src/skills" checkout -q "$REAL_SFX_PIN"
fi
REAL="$PREFIX/src/skills/skills/real-sfx"
[ -f "$REAL/scripts/mix.py" ] || { bad "real-sfx not found at $REAL"; exit 1; }
"$VENV/python" "$REAL/scripts/setup.py" init --library main="$PREFIX/library" --index >/dev/null
ok "real-sfx indexed ($(ls "$PREFIX/library" 2>/dev/null | wc -l) top-level entries in the library)"

say "7/7 environment file"
cat > "$PREFIX/stack.env" <<EOF
# generated by setup_audio_stack.sh - source this in any new shell
export SFX_STACK_HOME="$PREFIX"
export SFX_REAL_DIR="$REAL"
export SFX_PY="$VENV/python"
export EARSHOT_BIN="$VENV/earshot"
export SFX_LIB="$PREFIX/library"
export PATH="\$SFX_STACK_HOME/venv/bin:\$PATH"
EOF
ok "$PREFIX/stack.env"

if [ "$FETCH_MODELS" = 1 ]; then
  say "models (once, ~1.1 GB: CLAP 776 MB + AST 346 MB)"
  if "$VENV/earshot" doctor --fetch >/dev/null 2>&1; then
    ok "listening models cached in $("$VENV/python" -c 'import earshot.config as c; print(c.home())' 2>/dev/null || echo "$PREFIX")"
  else
    printf '   warn model prefetch failed; they download on first use instead\n'
  fi
fi

say "done"
cat <<EOF
Source it:        source "$PREFIX/stack.env"
Check it:         "\$EARSHOT_BIN" doctor
First sound:      python3 tools/openverse_cc0.py search audio "wooden tap" --limit 5 --json > results.json
                  python3 tools/openverse_cc0.py download --from results.json --pick 1 --out "\$SFX_LIB/wood"
Run the chain:    python3 tools/sfx_chain.py --video film.mp4 --cues cues.json --out out/film
Loudness pass:    python3 tools/bed.py --video film.mp4 --cues out/film/cues_used.json --out out/film_bed
EOF
