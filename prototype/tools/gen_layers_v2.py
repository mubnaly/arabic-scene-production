#!/usr/bin/env python3
"""Turn the generated plates into depth layers with real alpha.

Input : assets/gen/*.jpg  (Pollinations "flux", 1015x580 max on the free tier)
Output: assets/gen/layers/*.png  at 2400x1350 world size (character at 900x1400)

The generated images come back as opaque JPEGs with a small logo in the corner,
so this step does the work a compositor would do by hand: erase the logo, cut the
sky off the mountain plate along its real ridge line, ramp the top edge of the
plain and the foreground grass, and key the white background out of the warrior.
"""
import os
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, "..", "assets", "gen")
OUT = os.path.join(GEN, "layers")
os.makedirs(OUT, exist_ok=True)

WW, WH = 2400, 1350


def load(name):
    return Image.open(os.path.join(GEN, name + ".jpg")).convert("RGB")


def erase_logo(img):
    """Pollinations stamps a logo bottom-right; copy a clean patch over it."""
    a = np.asarray(img).copy()
    h, w, _ = a.shape
    x0, y0 = int(w * 0.855), int(h * 0.925)
    bw, bh = w - x0, h - y0
    src = a[y0:y0 + bh, max(0, x0 - bw):x0]
    if src.shape[:2] == a[y0:y0 + bh, x0:x0 + bw].shape[:2]:
        a[y0:y0 + bh, x0:x0 + bw] = src
    return Image.fromarray(a)


def fit(img, w, h, crop_top=0.0, crop_bottom=0.0):
    """Crop a vertical band, then scale to exactly w x h."""
    iw, ih = img.size
    y0 = int(ih * crop_top)
    y1 = int(ih * (1 - crop_bottom))
    band = img.crop((0, y0, iw, y1))
    scale = max(w / band.width, h / band.height)
    nw, nh = int(round(band.width * scale)), int(round(band.height * scale))
    band = band.resize((nw, nh), Image.LANCZOS)
    left = (nw - w) // 2
    top = (nh - h) // 2
    return band.crop((left, top, left + w, top + h))


def top_ramp(alpha, px):
    """Fade the top edge to transparent over px rows."""
    h, w = alpha.shape
    ramp = np.clip(np.arange(h, dtype=np.float32) / max(1, px), 0, 1)[:, None]
    return alpha * ramp


def ridge_mask(img, blur=15):
    """Alpha for a mountain plate: keep everything below the real ridge line."""
    g = np.asarray(img.convert("L")).astype(np.float32)
    g = ndimage.gaussian_filter(g, 1.0)
    gy = np.abs(ndimage.sobel(g, axis=0))
    thr = gy.max(axis=0, keepdims=True) * 0.22
    hit = gy > thr
    ridge = np.where(hit.any(axis=0), hit.argmax(axis=0), 0).astype(np.float32)
    ridge = ndimage.median_filter(ridge, size=blur)
    ridge = ndimage.uniform_filter1d(ridge, size=blur)
    h, w = g.shape
    yy = np.arange(h)[:, None]
    ridge = ndimage.median_filter(ndimage.median_filter(ridge, size=41), size=61)      # kill single-column dips
    ridge = np.maximum(ridge, h * 0.13)                # no skyline at the very top
    alpha = (yy >= ridge[None, :] - 3).astype(np.float32)
    return ndimage.gaussian_filter(alpha, 1.0)


def key_white(img, lo=22, hi=55):
    """Alpha for a subject shot on a plain white background."""
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    dist = 255.0 - a.min(axis=2)
    alpha = np.clip((dist - lo) / (hi - lo), 0, 1)
    mask = alpha > 0.45
    mask = ndimage.binary_closing(mask, np.ones((7, 7)))
    mask = ndimage.binary_opening(mask, np.ones((3, 3)))
    lab, n = ndimage.label(mask)
    if n > 1:
        sizes = ndimage.sum(mask, lab, range(1, n + 1))
        mask = lab == (int(np.argmax(sizes)) + 1)
    mask = ndimage.binary_fill_holes(mask)
    mask = ndimage.binary_erosion(mask, np.ones((3, 3)), iterations=3)
    soft = ndimage.gaussian_filter(mask.astype(np.float32), 1.2)
    alpha = np.clip(soft, 0, 1)
    return alpha


def save(img, alpha, name):
    rgba = img.convert("RGBA")
    if alpha is not None:
        a = Image.fromarray((np.clip(alpha, 0, 1) * 255).astype(np.uint8), "L")
        rgba.putalpha(a)
    rgba.save(os.path.join(OUT, name))
    print("wrote", name, rgba.size)


def grade(img, mul=(1.0, 1.0, 1.0), add=(0, 0, 0)):
    a = np.asarray(img).astype(np.float32)
    for i in range(3):
        a[:, :, i] = a[:, :, i] * mul[i] + add[i]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


if __name__ == "__main__":
    # 1. sky: the far plate, full frame
    sky = fit(erase_logo(load("sky")), WW, WH)
    save(sky, None, "layer_sky.png")

    # 2. mountains: real ridge line cut out, graded warm to sit in the sunset
    mtn = fit(erase_logo(load("mountains")), WW, WH)
    mtn = grade(mtn, mul=(1.12, 0.92, 0.86))
    m = ridge_mask(mtn)
    save(mtn, m, "layer_mountains.png")

    # 3. plain (with the army on it): keep the ground band, ramp its top edge
    band_h = int(WH * 0.46)
    plain = fit(erase_logo(load("plain_army")), WW, band_h, crop_top=0.52)
    plain = grade(plain, mul=(1.02, 0.97, 0.95))
    canvas = Image.new("RGBA", (WW, WH), (0, 0, 0, 0))
    canvas.paste(plain.convert("RGBA"), (0, WH - band_h))
    ca = np.zeros((WH, WW), np.float32)
    ca[WH - band_h:, :] = top_ramp(np.ones((band_h, WW), np.float32), int(band_h * 0.35))
    save(canvas.convert("RGB"), ca, "layer_plain.png")

    # 4. foreground grass: bottom strip only, ramped
    fg = fit(erase_logo(load("foreground")), WW, int(WH * 0.42), crop_top=0.55)
    fg = grade(fg, mul=(0.92, 0.86, 0.84))
    a = top_ramp(np.ones((fg.height, WW), np.float32), int(fg.height * 0.45))
    canvas = Image.new("RGBA", (WW, WH), (0, 0, 0, 0))
    canvas.paste(fg.convert("RGBA"), (0, WH - fg.height))
    ca = np.zeros((WH, WW), np.float32)
    ca[WH - fg.height:, :] = a
    save(canvas.convert("RGB"), ca, "layer_foreground.png")

    # 5. warrior: white key, then a separate head sprite for the head turn
    w = erase_logo(load("warrior"))
    alpha = key_white(w)
    ys, xs = np.where(alpha > 0.5)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    pad = 8
    box = (max(0, x0 - pad), max(0, y0 - pad), min(w.width, x1 + pad), min(w.height, y1 + pad))
    box = (box[0], box[1], box[2], box[3] - int((box[3] - box[1]) * 0.085))
    fig = w.crop(box)
    fig_a = alpha[box[1]:box[3], box[0]:box[2]]
    # colour decontamination: edge pixels still carry white from the backdrop, so
    # pull each pixel toward the average colour of the interior just inside it.
    a3 = np.asarray(fig).astype(np.float32)
    inner = ndimage.binary_erosion(fig_a > 0.5, np.ones((3, 3)), iterations=4)
    blur = np.dstack([ndimage.uniform_filter(a3[:, :, c] * inner, size=9) for c in range(3)])
    wsum = ndimage.uniform_filter(inner.astype(np.float32), size=9)[:, :, None]
    inner_col = np.where(wsum > 1e-3, blur / np.maximum(wsum, 1e-3), a3)
    edge = (fig_a < 0.92)[:, :, None]
    a3 = np.where(edge, inner_col * 0.55 + a3 * 0.45, a3)
    fig = Image.fromarray(np.clip(a3, 0, 255).astype(np.uint8))
    # warm grade so the cutout sits in the sunset light
    fig = grade(fig, mul=(1.06, 0.93, 0.88))
    # scale to 900 px tall, keep aspect
    s = 900 / fig.height
    fig = fig.resize((int(fig.width * s), 900), Image.LANCZOS)
    fig_a = np.asarray(Image.fromarray((fig_a * 255).astype(np.uint8)).resize(fig.size, Image.LANCZOS)).astype(np.float32) / 255.0
    save(fig, fig_a, "warrior.png")

    # head sprite: top 26% of the figure, soft ramp at the cut
    hh = int(fig.height * 0.26)
    head = fig.crop((0, 0, fig.width, hh))
    ha = fig_a[:hh, :].copy()
    ramp = np.clip(np.arange(hh, dtype=np.float32) / (hh * 0.35), 0, 1)[:, None]
    ramp = np.clip((ramp - 0.45) / 0.55, 0, 1)
    ha = ha * ramp
    save(head, ha, "warrior_head.png")
    print("figure", fig.size, "head", head.size, "feet at y=%d" % fig.height)
