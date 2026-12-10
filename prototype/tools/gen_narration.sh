#!/usr/bin/env bash
# Arabic narration on CPU: piper (ar_JO-kareem-medium) then ffmpeg for the deep,
# cinematic voice. No cloud TTS, no API key.
set -euo pipefail
cd "$(dirname "$0")/.."
MODEL_DIR="${PIPER_MODEL_DIR:-/tmp/piper}"
TEXT="$(python3 -c 'import json;print(json.load(open("scene.json"))["narration"]["text"])')"

printf '%s' "$TEXT" | "$HOME/.local/bin/piper" -m "$MODEL_DIR/ar_JO-kareem-medium.onnx" -f audio/narration_raw.wav

ffmpeg -y -loglevel error -i audio/narration_raw.wav \
  -af "asetrate=22050*0.90,aresample=44100,atempo=1.1111,\
highpass=f=70,lowpass=f=7200,\
equalizer=f=110:t=q:w=1.2:g=3.5,equalizer=f=2800:t=q:w=1.6:g=1.5,\
acompressor=threshold=-18dB:ratio=3:attack=8:release=180,\
aecho=0.85:0.5:80|140:0.22|0.12,loudnorm=I=-16:TP=-1.5:LRA=11" \
  -ar 44100 -ac 2 audio/narration.wav

echo -n "narration.wav duration: "
ffprobe -v error -show_entries format=duration -of csv=p=0 audio/narration.wav
