#!/usr/bin/env python3
"""Episode narrator render: diacritized text -> Piper -> pitch deepen -> -16 LUFS.

Usage:
  python3 make_narration.py script.txt out.mp3 --settings piper_narrator_settings.json \
      --version V5_recommended --semitones -2

Requires: piper-tts (python API), ffmpeg with rubberband (system /usr/bin/ffmpeg),
and a FULLY DIACRITIZED input text (espeak G2P drops short vowels without harakat).
"""
import argparse, json, os, subprocess, sys, tempfile
import numpy as np, wave
from piper_tts import PiperVoice
from piper_tts.config import SynthesisConfig

FF = "/usr/bin/ffmpeg"  # must be a build with the rubberband filter

def synth(text, version, model, cfg, out_wav):
    voice = PiperVoice.load(model, config_path=cfg)
    ls = version.get("length_scale", 1.0)
    ns = version.get("noise_scale", 0.5)
    nw = version.get("noise_w", 0.333)
    per_ls = version.get("per_segment_length_scale")
    pauses = version.get("pause_after_s")
    segs = [s.strip() for s in text.split("\n") if s.strip()]
    if not segs:
        sys.exit("empty input")
    if per_ls and len(per_ls) != len(segs):
        print("warning: per-segment list length != segment count; using flat length_scale", file=sys.stderr)
        per_ls = None
    chunks = []
    sr = None
    for i, seg in enumerate(segs):
        sc = SynthesisConfig(length_scale=(per_ls[i] if per_ls else ls), noise_scale=ns,
                             noise_w_scale=nw, normalize_audio=True, volume=1.0, sentence_silence=0.0)
        pcm = b""
        for ch in voice.synthesize(seg, syn_config=sc):
            sr = ch.sample_rate
            pcm += ch.audio_int16_bytes
        chunks.append(np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0)
        pause = pauses[i] if (pauses and i < len(pauses)) else 0.45
        chunks.append(np.zeros(int(sr * pause), dtype=np.float32))
    y = np.concatenate(chunks)
    y = y / max(float(np.max(np.abs(y))), 1e-9) * 0.89
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((y * 32767).astype("<i2").tobytes())
    return sr

def deepen(src, dst, semitones):
    if semitones == 0:
        subprocess.run([FF, "-y", "-v", "error", "-i", src, dst], check=True); return
    f = 2 ** (-semitones / 12)
    subprocess.run([FF, "-y", "-v", "error", "-i", src, "-af",
                    f"rubberband=pitch={f:.6f}:formant=preserved", dst], check=True)

def ebur(path):
    o = subprocess.run([FF, "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    I = float([l for l in o.splitlines() if l.strip().startswith("I:")][-1].split()[1])
    TP = float([l for l in o.splitlines() if l.strip().startswith("Peak:")][-1].split()[1])
    return I, TP

def loudnorm_16(src, dst, target=-16.0):
    """Gain + limiter to hit the integrated target on the delivered mp3.

    ffmpeg loudnorm is unusable on Piper output: linear mode refuses and the
    dynamic pass overshoots. Piper output is also peaky (peaks near 0 dBFS at
    ~-22 LUFS), so plain gain clips. Recipe: work on a 24 kHz mono wav and
    iterate volume + alimiter until the wav sits at target+0.4 LU, because the
    192k mp3 encode costs about 0.4 LU. Measured result: -16.1 LUFS / -1.3 dBTP.
    """
    wav_target = target + 0.4
    with tempfile.TemporaryDirectory() as d:
        cur = os.path.join(d, "n0.wav")
        subprocess.run([FF, "-y", "-v", "error", "-i", src, "-ar", "24000", "-ac", "1", cur], check=True)
        for i in range(6):
            I, TP = ebur(cur)
            gain = wav_target - I
            if abs(gain) < 0.05:
                break
            nxt = os.path.join(d, f"n{i+1}.wav")
            subprocess.run([FF, "-y", "-v", "error", "-i", cur, "-af",
                            f"volume={gain:.2f}dB,alimiter=limit=0.89:attack=5:release=50:level=false",
                            "-ar", "24000", "-ac", "1", nxt], check=True)
            cur = nxt
        subprocess.run([FF, "-y", "-v", "error", "-i", cur, "-c:a", "libmp3lame",
                        "-b:a", "192k", dst], check=True)
    return ebur(dst)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("text"); ap.add_argument("out")
    ap.add_argument("--settings", default="piper_narrator_settings.json")
    ap.add_argument("--version", default="V5_recommended", help="timing profile from the settings file")
    ap.add_argument("--model", default="/tmp/piper/ar_JO-clartts-medium.onnx")
    ap.add_argument("--semitones", type=float, default=-2,
                    help="default -2 = the approved channel setting (see docs/09-narration-voice.md)")
    a = ap.parse_args()
    st = json.load(open(a.settings, encoding="utf-8"))
    ver = st["versions"][a.version]
    text = open(a.text, encoding="utf-8").read()
    with tempfile.TemporaryDirectory() as d:
        raw = os.path.join(d, "raw.wav"); deep = os.path.join(d, "deep.wav")
        synth(text, ver, a.model, a.model + ".json", raw)
        deepen(raw, deep, a.semitones)
        loudnorm_16(deep, a.out)
    print("wrote", a.out)
