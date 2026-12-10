#!/usr/bin/env bash
# Arabic narration on CPU with Microsoft Edge TTS (free, no key), then ffmpeg.
set -euo pipefail
cd "$(dirname "$0")/.."
TEXT="$(python3 -c 'import json;print(json.load(open("scene_v2.json"))["narration"]["text"])')"
"$HOME/.local/bin/edge-tts" --voice ar-EG-ShakirNeural --text "$TEXT" --write-media audio/narration_v2_raw.mp3
ffmpeg -y -loglevel error -i audio/narration_v2_raw.mp3 \
  -af "highpass=f=70,lowpass=f=9000,equalizer=f=110:t=q:w=1.2:g=3,\
acompressor=threshold=-18dB:ratio=3:attack=8:release=180,\
aecho=0.85:0.5:90|150:0.18|0.10,loudnorm=I=-16:TP=-1.5:LRA=11" \
  -ar 44100 -ac 2 audio/narration_v2.wav
echo -n "narration_v2.wav duration: "
ffprobe -v error -show_entries format=duration -of csv=p=0 audio/narration_v2.wav
