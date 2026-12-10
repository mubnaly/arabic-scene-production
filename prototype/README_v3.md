# prototype v3 — the same shot, rebuilt on the six Muse stills

v1 and v2 are untouched. v3 keeps the rig (depth planes, head turn, voice, dust)
and replaces every pixel of art with the six approved Muse stills.

> v4 = the colour-masked version of the same scene. Same files, same pipeline;
> only the masks, the warrior grade and the narration take changed. Commit
> `9bfdee0`.

## Files

| file | what |
|---|---|
| `render/scene_001_v3.mp4` | the deliverable: 1920x1080, 240 frames, 10.00 s, h264 + aac, 4.5 MB |
| `render/compare_v2_v3.mp4` | v2 on the left, v3 on the right, same audio |
| `scene_v3.json` | the scene description (planes, parallax, camera, character, audio) |
| `build_v3.py` -> `scene_v3.html` | generator + the page the renderer draws |
| `tools/gen_layers_v3.py` | Muse stills -> RGBA depth layers |
| `screenshots/v3_mp4_t*.png` | frames pulled out of the finished MP4 |

## What `tools/gen_layers_v3.py` does

* **sky** — used whole, minus the strip of ground at the very bottom of the plate.
* **mountains** — the plate's own sky is cut away by **colour, not geometry**: a
  per-pixel sky score from brightness and saturation (sky in these plates is bright
  and nearly grey, the ground is darker and more saturated), unioned with the
  geometric ridge cut so bright mist inside the range survives. The first version
  cut on the ridge alone and left a whole sky block above the ridge; this does not.
* **plain + army** — cropped at its own horizon (no sky from this plate), scaled
  1.31x and shifted 950 px left so the distant army lands inside the frame instead
  of hugging the plate's right edge. The bright haze band under the horizon (it
  read as a lake) is attenuated softly by the same brightness/saturation score
  instead of being cut, so the mountains show through it; a darkness guard keeps
  the army solid.
* **hilltop** — mirrored (the rock crest moves to the left, the open horizon stays
  right where the army is), used as the bottom 33 % band the warrior stands on,
  locked to him at parallax 1.0. Blown cream highlights rolled off 45 %.
* **warrior** — keyed off the flat grey backdrop (corner-median colour, distance
  ramp, largest component, 2 px erosion, colour decontamination at the edge), 7 %
  brighter than the plate and a warm rim on the sun side. Head cut as a separate 24 %
  sprite with a very soft ramp so the turn cannot show a cut.
* **debris** — keyed off white (`largest=False`, the sheet is eleven separate
  objects), stones only, two small instances along the bottom edge.

## Depth planes

| plane | parallax |
|---|---|
| sky | 0.26 (drifts on its own) |
| mountains | 0.46 |
| plain + army | 0.72 |
| hilltop (ground) | 1.00 |
| warrior | 1.00 |
| debris stones | 1.30 |

Camera: scale 1.00 -> 1.08, pan (-24, -12), 1.7 px handheld. Deliberately gentle:
the complaint about v1 was that it read as a photo being zoomed, so v3 keeps the
camera almost still and lets the parallax do the depth work.

## Answers to the six points

1. **Head/body seam** — the head sprite is still cut, but at 24 % with a ramp and
   the turn is only -2° -> +3.4° over 4.3-6.6 s. No seam is visible in the frames;
   if it ever does show, the honest fallback is a smaller turn, not a deeper cut.
2. **Sky inside the plates** — mountains cut along the ridge, plain cropped at its
   horizon, hilltop used as a bottom band, sky plate used whole. No plate's sky is
   left visible over the sky plane.
3. **Style mismatch** — backgrounds graded to 0.88 saturation, warm multiply and
   fine grain; the ink-sharp warrior slightly darkened with a warm rim light; the
   hill's blown highlights rolled off. They sit together, though the backgrounds
   are still softer than the figure.
4. **Debris not transparent** — masked off white. Only the stones are used. The
   grass tufts and the dust swirl are left out: at foreground scale the swirl read
   as a milky spiral over the rock.
5. **The distant army** — it is in the plate (x 0.83-0.95, y 0.69) and it does read
   as soldiers with banners, but only after reframing: at the plate's own framing
   it sat on the extreme right and fell behind the hill band. The plain plane is
   therefore magnified 1.31x and shifted so the army sits at the right horizon.
6. **Arabic pronunciation** — Edge TTS refused `ar-EG-ShakirNeural` for the whole
   first half of the session (`ConnectionClosedBeforeAudio`) while
   `ar-EG-SalmaNeural` answered on the same box, so the block was service-side.
   It came back later, and the video now carries a **fresh take** of the line with
   the same voice (`audio/narration_v3.wav`, 5.48 s) plus
   `audio/pronunciation_test_v3.mp3` with the hard words (تل، معركة، ظل، ضباب،
   قوس، غبار، صهيل).

## Honest gaps

* The cloak and hair are painted into the still: no cloth simulation, no walk, no
  wind on the figure beyond a 0.9° skew. The head turn is 5.4° total.
* The plain plane is magnified 1.31x, so its texture is softer than the other
  plates; it reads as distance, but it is not native resolution.
* The plain's far edge is a straight horizontal line across the frame. It reads as
  a misty horizon, and it is still the most "assembled" thing in the shot.
* The army is a dark mass with banners, not individual soldiers; it holds at this
  distance and would not survive a closer shot.
* No face, no lip sync: the character is a back view for the whole 10 s.
