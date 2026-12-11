# 9 — The narrator voice

This document settles who reads the narration, and records the numbers behind the choice. Every figure was measured on one 143-word passage (7 consecutive lines from `scenes/*.json`, field `audio.narration.lines[].text`) unless marked estimated.

---

## 1. The decision

| Item | Value |
|---|---|
| Engine | `piper-tts` 1.3.x (python `PiperVoice` API) |
| Voice | `ar_JO-clartts-medium` (male, MSA) |
| License | CC BY 4.0 — commercial use with attribution |
| Rate | 22050 Hz mono |
| G2P | espeak-ng (`ar` voice) |
| Pacing | `V5_recommended`: per-line `length_scale` + directed pauses, `noise_scale` 0.667, `noise_w` 0.70 |
| Pitch | two semitones down: `rubberband=pitch=0.890899:formant=preserved` |
| Loudness | -16 LUFS integrated, -1.3 dBTP ceiling |

The approved command:

```
python3 tools/make_narration.py script.txt out.mp3
```

The script's defaults are the values above; no flags are needed.

---

## 2. Why this voice alone

| Path | Male MSA | Commercial license | Verdict |
|---|---|---|---|
| Piper `ar_JO-clartts-medium` | yes | CC BY 4.0 | **adopted** |
| Piper `ar_JO-SA_dii-high` | yes | CC BY-NC-SA 4.0 | rejected: non-commercial |
| Piper `ar_JO-kareem` | yes | none stated | rejected: license unknown |
| Nabra-82M (Kokoro finetune) | no, female `af_msa` | Apache-2.0 | rejected: female voice |
| Edge TTS (ar-EG/ar-SA) | yes | terms grant no content license | rejected: no production license |
| Chatterbox Multilingual | yes + cloning | MIT (code and weights) | deferred: needs 4 GB+ RAM, will not run on our machines |

`ar_JO-clartts-medium` is the only path that combines a male voice, MSA, a clean commercial license, and local execution.

---

## 3. A hard requirement: fully diacritized text

espeak-ng drops every short vowel that is not written. Measured example: بلا تشكيل «بلخ» comes out as `blχ`, consonants jammed together. Diacritization is not an enhancement, it is a runtime requirement.

What was tried:

- **mishkal** (rules only): corrupted proper names. Rejected.
- **camel-tools CALIMA** (`disambig-mle-calima-msa-r13`): much better on names, but inserts wrong case endings on verbs.
- **Manual correction**: 12 words in a 143-word passage. This is the current path.

Proof that tuning never touches pronunciation: the phoneme stream hash `054d8c6dff52` is identical across every version (P1–P8 and D1–D5). Every knob (speed, pauses, variation, pitch) moves rhythm and timbre only, not a single phoneme. Pronunciation changes with the text alone.

---

## 4. The approved pacing

`V5_recommended` is the line-directed shape (V3) with moderate prosody variation, and the speed scale multiplied by 0.93 to land near 120 wpm.

| Measure | Value |
|---|---|
| Duration | 91.9 s for 143 words |
| Speed | 115 wpm |
| Pause count | 23 |
| Pause total | 17.02 s |

`docs/05-arabic-text.md` names a 120–150 wpm band. That band is marked estimated there, and we sit five words under it. The trade is stated, not hidden: dramatic pauses slow the read, and a historical narrator needs them. To hold the band literally, raise the overall `length_scale` to 0.97.

---

## 5. Why two semitones down

praat/parselmouth 0.4.7 on the P8 output and on two downward shifts: (A) rubberband with formants preserved, (B) asetrate+atempo, which drags formants.

| Version | F0 median | F0 p5 | F0 p95 | F2 | jitter | shimmer |
|---|---|---|---|---|---|---|
| original (P8) | 109.1 | 93.7 | 139.8 | 1598.5 | 2.31% | 10.76% |
| **A -2 (adopted)** | **97.5** | **83.8** | **125.2** | **1484.4** | **2.40%** | **13.61%** |
| A -3 | 92.0 | — | — | 1461.5 | — | 14.31% |
| A -4 | 86.9 | — | — | 1459.1 | — | 15.52% |
| B -2 | 97.2 | — | — | 1437.0 | — | 11.26% |
| B -3 | 91.7 | — | — | 1381.3 | — | 11.53% |
| B -4 | 86.6 | — | — | 1334.6 | — | 11.72% |

At -2, F2 stays within -7.1% and shimmer rises only 2.85 points: same vocal tract, deeper voice. At -3 we reach the last usable version. At -4 the voice breaks.

---

## 6. Why -4 is the break point

Two independent failures, either one enough to reject it:

1. **With asetrate** the formants travel with the pitch: F2 drops 16.5%, so the listener hears a bigger head and an imitated size. That is the audible "metallic", not a figure of speech.
2. **With rubberband** the formants stay put (F2 -8.7%), but shimmer jumps 4.76 points above the original and the voice turns rough and grainy.

So the ceiling sits between -3 and -4, and we stay at -2 to keep a full degree of margin before it.

---

## 7. The ffmpeg pass runs after generation and does not touch pronunciation

Three stages, each working on the previous one:

1. **Piper** writes the wav. Pronunciation is settled here and never changes afterwards.
2. **rubberband** lowers the pitch with formants preserved: a time-domain operation on the waveform, unrelated to phonemes.
3. **volume + alimiter** set the level, then mp3 encoding.

Practical consequence: you can re-run the pitch or level stage a thousand times without re-checking pronunciation. Any fix to a name or a historical term belongs in the text (diacritics), not in the audio chain. Looking for a pronunciation fix inside ffmpeg is looking in the wrong place.

---

## 8. Loudness: the recipe that works

**Relation to the film target:** the narrator is delivered as a stem at -16 LUFS; the film is assembled later at -14 integrated (YouTube normalisation), and music is counted in the final mix, not in the narrator stem.

ffmpeg `loudnorm` is unusable on Piper output: linear mode refuses, the dynamic pass overshoots (-16.7 on wav, -16.5 on mp3). Piper output is also peaky: peaks near 0 dBFS at about -22 LUFS, so plain gain clips.

The recipe inside `make_narration.py`:

1. Convert to 24 kHz mono wav.
2. Iterate `volume=<delta>dB,alimiter=limit=0.89:attack=5:release=50:level=false`, measuring with `ebur128=peak=true`, until delta is under 0.05 dB.
3. The wav target is -15.6 LUFS, because mp3 encoding costs about 0.4 LU.
4. Encode 192 kbps.

Measured on the two final references:

| File | LUFS | dBTP |
|---|---|---|
| `P8_recommended_-16LUFS.mp3` | -16.1 | -1.2 |
| `D2_A_minus2st_RECOMMENDED_-16LUFS.mp3` | -16.1 | -1.3 |

---

## 9. Status of the numbers

- **Measured**: F0/F2/jitter/shimmer (praat), duration/speed/pauses (ffmpeg silencedetect), loudness and peak (ebur128), phoneme hash (md5), pitch factor.
- **Estimated**: the 120–150 wpm band in `docs/05-arabic-text.md`.
- **Not measured**: the listening judgment of "deeper" and "metallic". The numbers above are a proxy; the ear decides.

---

## 10. Model pin and credits

| Item | Value |
|---|---|
| Repository | `rhasspy/piper-voices` |
| Path | `ar/ar_JO/clartts/medium/ar_JO-clartts-medium.onnx` |
| Revision | `b955d4c0b44d917ff51af8cd5710545f874ccc54` |
| Weights sha256 | `51b34b7b88800a6c76ec6e7ea9a6f968b7c8a76803ca7cf4410b0fc801bc8a09` (63,221,984 bytes) |
| License | CC BY 4.0 |

Every figure in this document was measured on the file matching this hash exactly. If the model or the revision changes, these numbers do not carry over and must be measured again.

Attribution required by CC BY 4.0:

- Voices: Piper voices — https://huggingface.co/rhasspy/piper-voices (model card at `ar/ar_JO/clartts/medium/MODEL_CARD`)
- Dataset: ClArTTS — https://huggingface.co/datasets/MBZUAI/ClArTTS

Any commercial use must credit both. For a video channel, the credit belongs in the description or on the project page.
