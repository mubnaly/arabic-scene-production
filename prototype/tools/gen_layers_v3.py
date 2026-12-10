#!/usr/bin/env python3
"""Muse stills -> depth layers with alpha (v3).

Inputs : assets/muse/*.png  (2048x1152 backgrounds, 1152x2048 warrior, debris on white)
Outputs: assets/muse/layers/*.png at 2400x1350 world size

What it does, per plate:
  sky         full frame, grain baked in
  mountains   alpha cut along the detected skyline (sky inside the plate removed)
  plain_army  cropped below its own horizon, ramped top edge (the little army stays)
  hilltop     bottom band only, ramped, used as the foreground the warrior stands on
  warrior     keyed off the flat grey backdrop, head cut as a soft sprite
  debris      keyed off white
Then one shared grade (slightly less saturation, warm, grain) so ink-sharp character
and painterly backgrounds sit together.
"""
import os, glob
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "assets", "muse")
OUT = os.path.join(SRC, "layers")
os.makedirs(OUT, exist_ok=True)
WW, WH = 2400, 1350


def find(pattern):
    hits = sorted(glob.glob(os.path.join(SRC, pattern)))
    if not hits:
        raise SystemExit("missing " + pattern)
    return Image.open(hits[0]).convert("RGB")


def fit(img, w, h, crop_top=0.0, crop_bottom=0.0):
    iw, ih = img.size
    y0, y1 = int(ih * crop_top), int(ih * (1 - crop_bottom))
    band = img.crop((0, y0, iw, y1))
    s = max(w / band.width, h / band.height)
    band = band.resize((int(band.width * s), int(band.height * s)), Image.LANCZOS)
    l, t = (band.width - w) // 2, (band.height - h) // 2
    return band.crop((l, t, l + w, t + h))


def fit_width(img, w, crop_top=0.0, crop_bottom=0.0):
    """scale by width only, so nothing is cropped off the sides"""
    iw, ih = img.size
    y0, y1 = int(ih * crop_top), int(ih * (1 - crop_bottom))
    band = img.crop((0, y0, iw, y1))
    s = w / band.width
    return band.resize((w, max(1, int(band.height * s))), Image.LANCZOS)


def grade(img, sat=0.88, mul=(1.03, 0.98, 0.95), grain=2.2, seed=5):
    a = np.asarray(img).astype(np.float32)
    g = a.mean(axis=2, keepdims=True)
    a = g + (a - g) * sat
    for i in range(3):
        a[:, :, i] *= mul[i]
    a += np.random.default_rng(seed).normal(0, grain, a.shape[:2] + (1,))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def horizon_row(img):
    g = np.asarray(img.convert("L")).astype(np.float32)
    g = ndimage.gaussian_filter(g, 1.2)
    row = np.abs(np.diff(g, axis=0)).mean(axis=1)
    row = ndimage.uniform_filter1d(row, 15)
    return int(np.argmax(row))


def skyline_alpha(img, band=(0.08, 0.62), win=22, min_frac=0.30):
    """alpha where the plate steps from bright sky down into the dark mountain mass.
    Per column we pick the row with the biggest drop in mean brightness over a
    +/-win window inside `band`, so dark clouds above the ridge cannot win."""
    g = np.asarray(img.convert("L")).astype(np.float32)
    g = ndimage.gaussian_filter(g, 1.2)
    h, w = g.shape
    y0, y1 = int(h * band[0]), int(h * band[1])
    k = np.ones(win, np.float32) / win
    above = ndimage.convolve1d(g, k, axis=0, mode="nearest")
    shifted = ndimage.shift(above, (win, 0), order=1, mode="nearest")
    score = above - shifted                      # brightness drop when crossing y
    sub = score[y0:y1]
    ridge = sub.argmax(axis=0).astype(np.float32) + y0
    conf = sub.max(axis=0)
    ridge = ndimage.median_filter(ridge, 41)
    ridge = ndimage.uniform_filter1d(ridge, 81)
    ridge = np.maximum(ridge, h * min_frac)
    yy = np.arange(h)[:, None]
    alpha = np.clip((yy - (ridge[None, :] - 8)) / 18.0, 0, 1).astype(np.float32)
    print("   ridge %.2f-%.2f of plate height, mean drop %.1f" % (ridge.min() / h, ridge.max() / h, conf.mean()))
    return ndimage.gaussian_filter(alpha, 3.0)


def sky_alpha(img, v_lo=88, v_hi=118, s_lo=0.18, s_hi=0.42, feather=3.0):
    """alpha = the land, from colour: sky in these plates is bright and nearly
    grey, the ground is darker and more saturated. Anything not connected to the
    bottom of the frame is dropped, so a bright rock cannot survive as sky."""
    a = np.asarray(img).astype(np.float32)
    V = a.max(axis=2)
    mn = a.min(axis=2)
    S = (V - mn) / np.maximum(V, 1.0)
    bright = np.clip((V - v_lo) / (v_hi - v_lo), 0, 1)
    flat = np.clip((s_hi - S) / (s_hi - s_lo), 0, 1)
    sky = bright * flat
    land = (sky < 0.45).astype(np.float32)
    land = ndimage.binary_closing(land, np.ones((7, 7)))
    land = ndimage.binary_opening(land, np.ones((5, 5)))
    lab, n = ndimage.label(land)
    if n:
        keep = np.unique(lab[-4:, :])
        keep = keep[keep > 0]
        land = np.isin(lab, keep)
    land = ndimage.binary_fill_holes(land)
    land = ndimage.binary_erosion(land, np.ones((3, 3)), iterations=2)
    print("   sky mask: land %.2f, sky rows kept %.2f" % (land.mean(), 1 - land.mean()))
    return ndimage.gaussian_filter(land.astype(np.float32), feather)


def key_bg(img, lo, hi, erode=2, feather=1.2, largest=True):
    """alpha from distance to the flat backdrop colour (corner median)"""
    a = np.asarray(img).astype(np.float32)
    h, w, _ = a.shape
    corners = np.concatenate([a[:20, :20].reshape(-1, 3), a[:20, -20:].reshape(-1, 3),
                              a[-20:, :20].reshape(-1, 3), a[-20:, -20:].reshape(-1, 3)])
    bg = np.median(corners, axis=0)
    dist = np.sqrt(((a - bg) ** 2).sum(axis=2))
    alpha = np.clip((dist - lo) / max(1e-6, (hi - lo)), 0, 1)
    mask = alpha > 0.5
    mask = ndimage.binary_closing(mask, np.ones((5, 5)))
    mask = ndimage.binary_opening(mask, np.ones((3, 3)))
    lab, n = ndimage.label(mask)
    if largest and n > 1:
        sizes = ndimage.sum(mask, lab, range(1, n + 1))
        mask = lab == (int(np.argmax(sizes)) + 1)
    mask = ndimage.binary_fill_holes(mask)
    if erode:
        mask = ndimage.binary_erosion(mask, np.ones((3, 3)), iterations=erode)
    return np.clip(ndimage.gaussian_filter(mask.astype(np.float32), feather), 0, 1), bg


def decontaminate(img, alpha, reach=10):
    a3 = np.asarray(img).astype(np.float32)
    inner = ndimage.binary_erosion(alpha > 0.6, np.ones((3, 3)), iterations=4)
    num = np.dstack([ndimage.uniform_filter(a3[:, :, c] * inner, size=reach) for c in range(3)])
    den = ndimage.uniform_filter(inner.astype(np.float32), size=reach)[:, :, None]
    col = np.where(den > 1e-3, num / np.maximum(den, 1e-3), a3)
    edge = (alpha < 0.9)[:, :, None]
    return Image.fromarray(np.clip(np.where(edge, col * 0.6 + a3 * 0.4, a3), 0, 255).astype(np.uint8))


def save(img, alpha, name):
    rgba = img.convert("RGBA")
    if alpha is not None:
        rgba.putalpha(Image.fromarray((np.clip(alpha, 0, 1) * 255).astype(np.uint8), "L"))
    rgba.save(os.path.join(OUT, name))
    print("wrote", name, rgba.size)


def rim_light(fig, alpha, warm=(255, 168, 96), amount=0.42, px=7):
    a3 = np.asarray(fig).astype(np.float32) * 1.07
    edge = np.clip(alpha - ndimage.gaussian_filter(alpha, px), 0, 1)
    edge = np.clip(edge * 6.0, 0, 1)
    # sun sits right of frame: only the right-facing rim catches it
    xs = np.linspace(0, 1, alpha.shape[1])[None, :]
    edge = edge * np.clip((xs - 0.15) / 0.85, 0, 1)
    out = a3 + edge[:, :, None] * np.array(warm, np.float32)[None, None, :] * amount
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), alpha


def ramp(alpha, px):
    h = alpha.shape[0]
    r = np.clip(np.arange(h, dtype=np.float32) / max(1, px), 0, 1)[:, None]
    return alpha * r


if __name__ == "__main__":
    # --- sky: full frame, the plate's own dark ground strip cropped away
    sky = grade(fit(find("muse-01*"), WW, WH, crop_bottom=0.055), grain=1.6, seed=11)
    save(sky, None, "layer_sky.png")

    # --- mountains: own sky cut along the ridge
    mtn = grade(fit(find("muse-02*"), WW, WH), grain=1.6, seed=12)
    ridge = skyline_alpha(mtn, band=(0.10, 0.68), min_frac=0.24)
    mtn_a = np.maximum(sky_alpha(mtn), ridge * (ridge > 0.5))
    mtn_a = ndimage.gaussian_filter(np.clip(mtn_a, 0, 1), 2.0)
    save(mtn, mtn_a, "layer_mountains.png")

    # --- plain with the army: cropped at its own horizon (no sky from this plate),
    #     shifted left so the army sits inside the frame; the strip left open on
    #     the right is filled with a mirror of the plain's empty left edge
    PLAIN_W = int(WW * 1.31)
    plain = grade(fit_width(find("muse-03*"), PLAIN_W, crop_top=0.66), grain=1.6, seed=13)
    band_h = plain.height
    SHIFT = -950
    canvas = Image.new("RGBA", (WW, WH), (0, 0, 0, 0))
    canvas.paste(plain.convert("RGBA"), (SHIFT, WH - band_h))
    # the band is wider than the frame on the left and stops just short on the
    # right: extend its last column across the small remaining strip
    strip = plain.width + SHIFT
    if strip < WW:
        edge_col = plain.crop((plain.width - 1, 0, plain.width, band_h)).resize(
            (WW - strip, band_h), Image.NEAREST)
        canvas.paste(edge_col.convert("RGBA"), (strip, WH - band_h))
    # soft attenuation of the bright haze band instead of a hard cut: the far
    # ground fades into the mountains, so it stops reading as a lake
    band_rgb = canvas.convert("RGB").crop((0, WH - band_h, WW, WH))
    bb = np.asarray(band_rgb).astype(np.float32)
    V = bb.max(axis=2)
    S = (V - bb.min(axis=2)) / np.maximum(V, 1.0)
    bright = np.clip((V - 96.0) / 46.0, 0, 1)
    flat = np.clip((0.46 - S) / 0.26, 0, 1)
    haze = ndimage.gaussian_filter(bright * flat, 9.0)
    a = np.zeros((WH, WW), np.float32)
    soft = ramp(np.ones((band_h, WW), np.float32), int(band_h * 0.42))
    band_a = soft * (1.0 - 0.92 * haze)
    band_L = np.asarray(band_rgb.convert("L")).astype(np.float32)
    dark = ndimage.gaussian_filter(np.clip((150.0 - band_L) / 70.0, 0, 1), 2.0)
    a[WH - band_h:, :] = np.maximum(band_a, dark)
    save(canvas.convert("RGB"), a, "layer_plain.png")

    # --- hilltop: mirrored so the rock crest is on the left and the right horizon
    #     (where the army is) stays open; used as the ground the warrior stands on
    band_h = int(WH * 0.33)
    hill_src = find("muse-04*").transpose(Image.FLIP_LEFT_RIGHT)
    hill = grade(fit(hill_src, WW, band_h, crop_top=0.50), grain=1.6, seed=14)
    # roll off the blown cream highlights in the rock so the bright patch under the
    # warrior's feet stops reading as a white blob
    ha = np.asarray(hill).astype(np.float32)
    hl = ha.mean(axis=2, keepdims=True)
    over = np.clip((hl - 168.0) / 40.0, 0, 1)
    ha = ha - over * (ha - 168.0) * 0.45
    hill = Image.fromarray(np.clip(ha, 0, 255).astype(np.uint8))
    canvas = Image.new("RGBA", (WW, WH), (0, 0, 0, 0))
    canvas.paste(hill.convert("RGBA"), (0, WH - band_h))
    a = np.zeros((WH, WW), np.float32)
    a[WH - band_h:, :] = ramp(np.ones((band_h, WW), np.float32), int(band_h * 0.10))
    save(canvas.convert("RGB"), a, "layer_hill.png")

    # --- the distant army, lifted out of the plain plate as its own sprite so it
    #     can sit inside the frame instead of hugging the plate's right edge
    pl = find("muse-03*")
    pw, ph = pl.size
    box = (int(pw * 0.80), int(ph * 0.42), pw, int(ph * 0.60))
    ar = pl.crop(box)
    ag = np.asarray(ar.convert("L")).astype(np.float32)
    aa = np.clip((132.0 - ag) / 46.0, 0, 1)
    aa = ndimage.binary_fill_holes(aa > 0.35).astype(np.float32)
    aa = ndimage.gaussian_filter(aa, 1.1)
    ys, xs = np.where(aa > 0.12)
    if len(ys):
        ar = ar.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
        aa = aa[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    save(ar, aa, "army.png")
    print("army", ar.size)

    # --- warrior: flat grey backdrop
    wsrc = find("muse-05*")
    walpha, bg = key_bg(wsrc, 18, 46, erode=2)
    print("warrior backdrop rgb", bg.round(1), "coverage %.3f" % (walpha > 0.5).mean())
    ys, xs = np.where(walpha > 0.5)
    pad = 6
    box = (max(0, xs.min() - pad), max(0, ys.min() - pad),
           min(wsrc.width, xs.max() + pad), min(wsrc.height, ys.max() + pad))
    fig = wsrc.crop(box)
    fa = walpha[box[1]:box[3], box[0]:box[2]]
    fig = decontaminate(fig, fa)
    s = 1000 / fig.height
    fig = fig.resize((int(fig.width * s), 1000), Image.LANCZOS)
    fa = np.asarray(Image.fromarray((fa * 255).astype(np.uint8)).resize(fig.size, Image.LANCZOS)).astype(np.float32) / 255
    fig, fa = rim_light(fig, fa, amount=0.50)
    save(fig, fa, "warrior.png")
    print("figure", fig.size)

    hh = int(fig.height * 0.24)
    head = fig.crop((0, 0, fig.width, hh))
    ha = fa[:hh, :].copy()
    r = np.clip(np.arange(hh, dtype=np.float32) / (hh * 0.45), 0, 1)[:, None]
    ha = ha * np.clip((r - 0.35) / 0.65, 0, 1)
    save(head, ha, "warrior_head.png")
    print("head", head.size)

    # --- debris: isolated elements on white, no ground plane -> a bottom fringe
    dsrc = find("muse-06*")
    dalpha, dbg = key_bg(dsrc, 40, 80, erode=1, feather=1.0, largest=False)
    print("debris backdrop rgb", dbg.round(1), "coverage %.3f" % (dalpha > 0.5).mean())
    d = decontaminate(dsrc, dalpha, reach=7)
    # the sheet carries four grass tufts, six stones and a dust swirl; only the
    # stones are used, as small props on the foreground rock
    h_, w_ = dalpha.shape
    keep = np.zeros_like(dalpha)
    keep[int(h_ * 0.62):int(h_ * 0.94), int(w_ * 0.05):int(w_ * 0.55)] = 1.0
    dalpha = dalpha * keep
    ys, xs = np.where(dalpha > 0.05)
    d = d.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    dalpha = dalpha[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    # one instance at each bottom corner (the right one mirrored) so the props
    # frame the bottom edge instead of floating in the middle of the shot
    th = int(WH * 0.085)
    tw = int(d.width * th / d.height)
    d = d.resize((tw, th), Image.LANCZOS)
    dalpha = np.asarray(Image.fromarray((dalpha * 255).astype(np.uint8)).resize((tw, th), Image.LANCZOS)).astype(np.float32) / 255
    canvas = Image.new("RGBA", (WW, WH), (0, 0, 0, 0))
    a = np.zeros((WH, WW), np.float32)
    for flip, x0 in ((False, 0), (True, WW - tw)):
        piece = d.transpose(Image.FLIP_LEFT_RIGHT) if flip else d
        pa = np.fliplr(dalpha) if flip else dalpha
        canvas.paste(piece.convert("RGBA"), (x0, WH - th))
        a[WH - th:, x0:x0 + tw] = np.maximum(a[WH - th:, x0:x0 + tw], pa)
    save(canvas.convert("RGB"), a, "layer_debris.png")
