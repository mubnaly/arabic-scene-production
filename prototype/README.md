# prototype — scene_001_hill_sunset

Phase 1 of the studio: a 10-second historical-anime scene rendered on CPU only, from
layered 2D assets, through HTML/CSS/JS, encoded by FFmpeg. The result is a real MP4,
not an HTML preview.

```
prototype/
├── scene.json          the scene as data (timings, camera, layers, effects, audio)
├── build.py            scene.json -> scene.html (+ bakes the depth planes)
├── scene.html          the givemotion composition (generated, open it in a browser)
├── assets/
│   ├── sky.png clouds_mid.png mtn_far.png haze_band.png mtn_mid.png
│   ├── plain_army.png midground.png hill.png fg_rocks.png   <- painted plates
│   ├── warrior.svg                                          <- the character
│   └── baked/plane_{far,mid,near,fore}.png                  <- build output
├── audio/
│   ├── music.wav wind.wav rumble.wav   (procedural, numpy/scipy)
│   └── narration.wav + narration_raw.wav (piper + ffmpeg)
├── render/scene_001_v1.mp4             the deliverable
├── screenshots/                        frames taken out of the MP4 + contact sheet
├── render.log                          every render attempt, including the failed one
├── ENVIRONMENT_REPORT.md               Phase 0 audit of this machine
└── tools/
    ├── gen_assets.py     draws the 9 background plates with Pillow/numpy
    ├── gen_audio.py      synthesises score, wind and army rumble
    └── gen_narration.sh  piper Arabic TTS + the ffmpeg voice chain
```

## Rebuild it

```bash
python3 tools/gen_assets.py          # painted plates (~2 s)
python3 tools/gen_audio.py           # music, wind, rumble (~1 s)
bash    tools/gen_narration.sh       # Arabic voice (needs piper + the ar_JO voice)
python3 build.py                     # bake planes + write scene.html
givemotion render scene.html -o render/scene_001_v1.mp4 --quality high
```

`scene.html` is generated. Change `scene.json` (camera path, parallax, head-turn
timing, dust count, audio levels) and re-run `build.py`; nothing is hard-coded twice.

## The scene

Wide sunset landscape: the camera pushes from scale 1.0 to 1.45 toward the warrior
standing on the rocky hill, with per-plane parallax (sky 0.28, ranges 0.52, plain
0.80, hill 1.02). His cloak and hair are SVG paths rebuilt every frame from a wind
function; he breathes, turns his head toward the army on the plain between 4.9 s and
6.3 s, and his pupils follow. Dust drifts through the frame on a canvas. A deep Arabic
line is spoken at 1.8 s, the music and wind sit under it, a distant rumble arrives on
the head turn, and the frame fades to black from 8.65 s.

Everything is a pure function of time (`gm.onFrame(t)`), so the same page always
produces the same frames: rerenderable, frame-exact, no random seeds at render time.

---

# The eight answers the brief asks for

### 1. What worked
* **Givemotion as the renderer.** MIT, zero runtime dependencies, `doctor` found Chrome
  and ffmpeg on its own, and `render` produced a valid MP4 on the first try. Verified
  before use: repo `givemotion/givemotion`, commit `6e0a75b`, LICENSE = MIT, npm 0.1.8.
* **The data-driven scene.** `scene.json` → `build.py` → `scene.html`; changing camera,
  parallax or the head-turn window is a JSON edit.
* **Layered 2D cutout animation on CPU.** 9 painted plates, 4 depth planes, an SVG
  character whose cloak and hair are rebuilt per frame, canvas dust.
* **Arabic on CPU, two independent shaping paths.** On-screen line rendered by Chrome
  (HarfBuzz shaping, Noto Naskh Arabic) and correctly connected and RTL; Pillow on this
  machine is built with RAQM 0.10.5 + fribidi + HarfBuzz for baked-in graphics.
* **Local Arabic TTS with no API key.** piper `ar_JO-kareem-medium`, 6.36 s of speech
  synthesised in 1.0 s, then deepened with ffmpeg (pitch down ~10%, EQ, compression,
  short reverb, loudnorm).
* **Procedural audio.** Score, wind and army rumble synthesised with numpy/scipy: no
  sample library, no licence to track, and the hits land on the visual beats.
* **Reproducibility.** 240/240 frames, 2.3 fps, no cache reuse, and every frame is a
  function of time.

### 2. What did not work
* **First full render: 0.30 fps** (≈700 s ETA) with 10 full-frame layers plus a
  full-frame `feTurbulence` grain layer and a screen-blend glow. Killed at 15% and
  recorded in `render.log` §1. Cause: CPU compositing of many full-frame layers and
  two blend modes, plus full Chrome's screenshot fallback instead of the headless shell.
* **`givemotion check` never returned** within 45 s on this page; `still` and `render`
  work fine. Not investigated further; noted as a tool issue rather than a scene issue.
* **First art pass was rejected on inspection**: sawtooth mountain crests, an army that
  read as a wall of dark blocks, boulders that looked like black eggs, a hill with a
  kink in its crest. Fixed by rewriting the ridge profile, the army (individual soldiers
  with legs, spears, staggered depths) and the hill crest (analytic curve). All three
  passes are in the git history.
* **Sword read as a white plank** in the first frames; the steel gradient and the
  highlight overlay were toned down.
* **Not attempted**: lip sync, character turnarounds, multi-shot cutting — Phase 2+.

### 3. Which tools were actually used
givemotion 0.1.8 (repo clone, commit 6e0a75b) · Google Chrome 157 for authoring stills ·
givemotion chrome-headless-shell 160.0.8195.19 for the render · FFmpeg 8.1.3 (x264 +
aac, and the narration chain) · Pillow 12.3 + numpy 2.2 for the plates · scipy 1.15 for
the audio DSP · piper-tts 1.9.0 with `ar_JO-kareem-medium` · Node 22 · git.
No GPU, no paid API, no cloud image service, no image-generation model.

### 4. Was CPU rendering successful
Yes. 1920×1080, 24 fps, 240 frames, H.264 + AAC, 10.000 s, 6.65 MB, 5.3 Mbps, true peak
−1.8 dBFS. ffprobe confirms the streams; frames were pulled back out of the MP4 itself
and inspected (`screenshots/mp4_*.png`, `screenshots/mp4_contact_sheet.png`).

### 5. How long rendering took
* Full render: **107.1 s** for 240 frames (2.3 fps), on 1 vCPU.
* First attempt at 0.35 fps would have been ~11–12 minutes; the fixes made it 7× faster.
* Assets 1.7 s, audio 0.9 s, narration 1.2 s, build 1.3 s.
* One frame for review (`still`): ~9 s including browser start.

### 6. What visual quality was achieved
A readable cinematic wide-to-medium push: layered sunset sky with a visible sun, three
mountain planes with warm rim light, a plain with a formed army, a dark hill in the
foreground with rim-lit crest, a backlit warrior whose cloak and hair move, drifting
dust, a correctly shaped Arabic line, and a fade to black. It is **stylised flat-shaded
cutout art, not hand-drawn anime**: faces have no rendering, the army is suggested rather
than detailed, the hill reads as a silhouette, and there is no motion blur. It proves the
pipeline; it is not yet channel quality.

### 7. What should be improved
* Character: a real turnaround (front/side/three-quarter), a face with eye, brow and
  mouth states, a shoulder-and-elbow rig instead of one rigid arm block.
* Motion: animation on twos (12 poses/s held to 24 fps) for the cloak, and secondary
  motion on the sword; the current cloak wave is one sine layer and reads soft.
* Camera: motion blur on the push (`--motion-blur auto`), a wider push and a small
  parallax overshoot so the move has more authority.
* Art: cloud shapes with sharper cel edges, a proper dust haze at the army's feet, and
  rock texture that reads at 1080p instead of dark triangles.
* Sound: a second TTS voice comparison (Nabra, Piper low quality, VoiceTut for Egyptian),
  and word-timed captions from `givemotion words` once a real transcript exists.
* Speed: `--frames` chunks in parallel is pointless on 1 core; the real win is fewer,
  smaller moving layers, and pre-rendering the character's cloak as a sprite sheet.

### 8. What can be reused for the next scene
* `build.py` + the `scene.json` schema (camera keyframes, planes, effects, audio, fades)
  — new scene = new JSON, not new code.
* The whole asset generator pattern (`tools/gen_assets.py`): sky/ridge/cloud/army/hill
  functions are parameterised, so a desert, a city or a battlefield plate set is a
  palette + a few seeds away.
* The plane-baking step (10 plates → 4 planes) — this is what makes CPU rendering
  affordable and should be the default.
* `warrior.svg` as a rig template: cloak/hair path arrays + head group + rim gradients.
* `tools/gen_audio.py` (pad/wind/rumble synthesis with reverb) and
  `tools/gen_narration.sh` (the voice chain) for every future scene.
* The Arabic caption block and its font stack, already proven to shape correctly.

---

## Licences and provenance

| Component | Licence / status |
|---|---|
| givemotion | MIT (LICENSE in the repo, "Copyright (c) 2026 Leonardo Grigorio and givemotion contributors"), commit 6e0a75b |
| FFmpeg | LGPL/GPL build as shipped on this machine |
| Noto Naskh / Kufi / Sans Arabic | SIL Open Font License, already installed |
| All PNG plates, `warrior.svg`, music, wind, rumble | original, generated by the scripts in `tools/` for this project |
| narration voice model `ar_JO-kareem-medium` | downloaded from `rhasspy/piper-voices`; the model card carries the licence — **verify it before monetising** |
| piper-tts 1.9.0 (pip) | **GPL-3.0** (`OHF-voice/piper1-gpl`). It is a build-time tool here, not linked into the video, but if the studio is distributed as a product this needs a decision: older MIT piper, or a different TTS |

Nothing in this scene is traced, copied or downloaded from an existing anime, and no
historical quotation was invented: the narration line is written for the scene, not
attributed to anyone.
