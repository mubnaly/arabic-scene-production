# ENVIRONMENT_REPORT — Phase 0 audit

Measured on the machine that produced this prototype (not assumed).

| Item | Value |
|---|---|
| OS | Ubuntu 22.04.5 LTS, kernel 7.3.4, x86_64 |
| CPU | Intel Xeon 6975P-C, **1 vCPU** visible to the container |
| RAM | 1.9 GB total, **no swap** |
| GPU | none (no NVIDIA device, no CUDA) |
| Disk free | 497 GB |
| Node | v22.23.5 (npm 10.9.9, npx present) |
| FFmpeg | 8.1.3-instinct, encoders libx264 / libx265 / libvpx-vp9 / prores_ks / aac |
| Chrome | Google Chrome 157.0.8103.78 (`/usr/bin/google-chrome`) |
| Chrome (render) | givemotion chrome-headless-shell 160.0.8195.19, installed by `givemotion install` |
| Python | 3.10.12, Pillow 12.3.0 built with **RAQM 0.10.5 + fribidi 1.0.8 + HarfBuzz 14.2.1** |
| NumPy / SciPy | 2.2.6 / 1.15.3 |
| Arabic fonts | 61 faces, incl. Noto Naskh Arabic, Noto Kufi Arabic, Noto Sans Arabic |
| TTS | piper-tts 1.9.0 (pip, CPU/ONNX), voice `ar_JO-kareem-medium` (63 MB) |
| Image tools | ImageMagick (`magick`), sox. No Inkscape, no rsvg-convert, no espeak. |

## What this means for CPU settings

* One core means renders are serial: 1080p at **2.2–2.5 fps** with 4 depth planes. Plan
  ~110 s per 10 s of finished 1080p24 footage. Iterate with `still` (one frame, ~9 s)
  and `--frames 0-24` speed tests, not with full renders.
* 1.9 GB RAM with no swap: one Chrome worker (`--workers 1`), and avoid many large
  full-frame layers. Nine full-frame PNG layers cost 0.4 fps; four baked planes cost 2.3 fps.
* No GPU: x264 software encoding only. `--hardware` is a no-op here (doctor reports
  "encoder software (x264)").
* No espeak/flite/festival: local Arabic speech needs piper (ONNX, CPU) — installed and used.
* No Inkscape/rsvg: SVG assets are authored by hand and rendered by Chrome itself;
  raster plates are drawn with Pillow/numpy.
