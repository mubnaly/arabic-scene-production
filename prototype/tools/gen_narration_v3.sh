#!/usr/bin/env bash
# Arabic narration on CPU with Microsoft Edge TTS (free, no key), then ffmpeg.
# v3: the same line with the case endings and the shadda dropped (Edge TTS
# ignores them and sometimes lengthens the syllable), plus a separate hard-word
# test file so the user can judge the letters Egyptian TTS usually fumbles.
set -euo pipefail
cd "$(dirname "$0")/.."
TEXT="$(python3 -c 'import json;print(json.load(open("scene_v3.json"))["narration"]["text"])')"
"$HOME/.local/bin/edge-tts" --voice ar-EG-ShakirNeural --text "$TEXT" --write-media audio/narration_v3_raw.mp3
ffmpeg -y -loglevel error -i audio/narration_v3_raw.mp3 \
  -af "highpass=f=70,lowpass=f=9000,equalizer=f=110:t=q:w=1.2:g=3,\
acompressor=threshold=-18dB:ratio=3:attack=8:release=180,\
aecho=0.85:0.5:90|150:0.18|0.10,loudnorm=I=-16:TP=-1.5:LRA=11" \
  -ar 44100 -ac 2 audio/narration_v3.wav
TEST="التل. المعركة. فجر. ينتظر. رجل وحده. ظل. ضباب. قوس. غبار. حجر. عشب. صهيل."
"$HOME/.local/bin/edge-tts" --voice ar-EG-ShakirNeural --text "$TEST" --write-media audio/pronunciation_test_v3.mp3
echo -n "narration_v3.wav duration: "
ffprobe -v error -show_entries format=duration -of csv=p=0 audio/narration_v3.wav
echo -n "pronunciation_test_v3.mp3 duration: "
ffprobe -v error -show_entries format=duration -of csv=p=0 audio/pronunciation_test_v3.mp3
