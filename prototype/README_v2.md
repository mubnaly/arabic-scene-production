# prototype v2 — generated art, five depth planes

v1 (`scene.json` / `build.py` / `scene_001_v1.mp4`) is untouched. v2 is the
answer to "that is a picture that got zoomed, not anime": the art now comes from
a real image model, the scene is cut into depth planes, and the character is a
painted figure instead of an SVG silhouette.

## Where the art came from

**Pollinations Classic API, `model=flux`** — free, no signup, no key.

Limits, read from the project's APIDOCS.md and confirmed by the responses:

| | |
|---|---|
| Pacing | one image at a time, **at least 45 s apart per IP** |
| Beyond the limit | HTTP 402 with `{"code":"FREE_LIMIT"}` |
| Max size | **768 × 768 pixels of area**, aspect kept (16:9 comes back 1015 × 580) |
| Format | always JPEG, small Pollinations logo in the corner |
| Paid | "pay as you go with pollen" through enter.pollinations.ai; no public per-image price was published on the pages I could reach |

Five generations, one per layer (`assets/gen/*.jpg`):

1. `sky` — sunset sky with layered clouds, no ground.
2. `mountains` — snow peaks (the prompt asked for a flat silhouette on white; the
   model returned a full landscape, so the sky is cut away geometrically).
3. `plain_army` — dusty plain at sunset (the army I asked for did not appear).
4. `warrior` — full-body warrior in lamellar armour with a cloak, on white.
5. `foreground` — grass field at sunset (returned as a full scene, used as the
   bottom band).

## What `tools/gen_layers_v2.py` does

A compositor, not a filter: it erases the corner logo, finds the mountain skyline
as the first strong vertical edge per column (median-filtered, clamped so a cloud
edge cannot become the skyline), places the plain and the grass as bottom bands
with a ramped top edge, and keys the warrior off white — 3 px erosion, colour
decontamination pulled from the interior, 1.2 px feather, warm grade so the
cutout sits in the sunset. The head is also cut as a separate 26 %-tall sprite
with a soft ramp, which is what lets it turn.

## Depth planes in `scene_v2.json`

| plane | file | parallax |
|---|---|---|
| sky | `layer_sky.png` | 0.26 (also drifts on its own) |
| mountains | `layer_mountains.png` | 0.48 |
| plain + haze | `layer_plain.png` | 0.74 |
| warrior | `warrior.png` + `warrior_head.png` | 1.00 |
| foreground grass | `layer_foreground.png` | 1.24 |

Camera: scale 1.00 → 1.42 with a pan toward the figure and a little handheld
wobble. The character breathes (1.6 px + 0.4 % scaleY), casts a contact shadow,
and turns its head from −6° to +5° between 4.6 s and 6.2 s.

## Honest comparison with Vinland Saga

Closer than v1 by a wide margin, and still not animation:

* Real painted background art with depth separation: yes.
* A character with line work, armour detail, cloth folds and a sword: yes.
* **The cloak does not flow** — it is baked into one image. v1 animated its cloak;
  v2 traded that for a better-looking character.
* Motion is still camera + breathing + a head turn. No walk, no cloth sim, no
  frame-by-frame drawing, no lip sync.
* The army the brief asks for is missing: the model did not draw one and there was
  no free generation left in this round to add it as a separate element.
* A small step remains in the mountain skyline where the cut was reconstructed.

## Rebuild

```bash
python3 tools/fetch_assets.py 100     # resumes: fetches missing plates, 45 s apart
python3 tools/gen_layers_v2.py        # plates -> alpha layers
bash    tools/gen_narration_v2.sh     # edge-tts + ffmpeg
python3 build_v2.py                   # scene_v2.json -> scene_v2.html
givemotion render scene_v2.html -o render/scene_001_v2.mp4 --quality high
```
