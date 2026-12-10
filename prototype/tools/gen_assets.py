#!/usr/bin/env python3
"""Procedural background layers for the sunset-hill scene (PIL/numpy, CPU only).

Every layer is a separate transparent PNG at 2400x1350 so the camera can pan
inside a 1920x1080 frame. Layers are flat-shaded with hard edges plus rim light,
the way an anime background plate is painted, not photographic.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import random, math, os

W, H = 2400, 1350
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- palette
SKY_STOPS = [
    (0.00, (26, 24, 44)),    # top: deep violet dusk
    (0.22, (58, 40, 66)),
    (0.42, (118, 62, 74)),
    (0.58, (186, 96, 74)),
    (0.68, (231, 145, 84)),
    (0.74, (247, 189, 112)), # horizon glow
    (0.78, (240, 176, 126)),
    (1.00, (150, 96, 86)),
]

def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))

def sky_gradient():
    img = np.zeros((H, W, 3), np.float32)
    ys = np.linspace(0, 1, H)
    for y in range(H):
        t = ys[y]
        for i in range(len(SKY_STOPS) - 1):
            t0, c0 = SKY_STOPS[i]
            t1, c1 = SKY_STOPS[i + 1]
            if t0 <= t <= t1:
                k = (t - t0) / max(1e-6, (t1 - t0))
                img[y, :, :] = lerp(c0, c1, k)
                break
    # vertical banding noise (very subtle painterly variation)
    rng = np.random.default_rng(7)
    band = rng.normal(0, 1.6, (H, 1, 1))
    img = np.clip(img + band, 0, 255)
    return Image.fromarray(img.astype(np.uint8), "RGB")

def radial_glow(size, center, radius, color, strength):
    """Soft additive glow, returns RGB float array."""
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - center[0]) ** 2 + ((yy - center[1]) * 1.25) ** 2)
    a = np.clip(1 - d / radius, 0, 1) ** 2.2 * strength
    out = np.zeros((h, w, 3), np.float32)
    for i in range(3):
        out[:, :, i] = a * color[i]
    return out

def add_glow(img, center, radius, color, strength):
    arr = np.asarray(img).astype(np.float32)
    g = radial_glow((img.width, img.height), center, radius, color, strength)
    arr = np.clip(arr + g, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGB")

# ---------------------------------------------------------------- ridges
def ridge_profile(x0, x1, base_y, amp, seed, octaves=4, roughness=0.28):
    """Fractal ridge line as an array of y values from x0..x1."""
    rng = np.random.default_rng(seed)
    n = x1 - x0
    xs = np.arange(n, dtype=np.float32)
    y = np.zeros(n, np.float32)
    a = amp
    f = 1.0 / 1500.0
    for o in range(octaves):
        phase = rng.uniform(0, 2 * math.pi, 3)
        y += a * (0.7 * np.sin(xs * f * (o + 1) + phase[0])
                  + 0.3 * np.sin(xs * f * (o + 1) * 2.7 + phase[1]))
        a *= roughness
        f *= 2.3
    # smooth away the sawtooth, then sharpen into mountain-like peaks
    k = np.ones(15) / 15.0
    y = np.convolve(y, k, mode="same")
    y = np.abs(y) * -1.0
    return base_y + y

def mountain_layer(name, base_y, amp, seed, body, rim, rim_alpha=110, blur=1.4, rim_dir=1):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    prof = ridge_profile(0, W, base_y, amp, seed)
    pts = [(x, float(prof[x])) for x in range(0, W, 3)]
    poly = pts + [(W, H), (0, H)]
    d.polygon(poly, fill=body + (255,))
    # rim light: trace the crest, thicker where it faces the sun
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        slope = (y1 - y0) / max(1e-6, (x1 - x0))
        face = max(0.0, -slope) if rim_dir > 0 else max(0.0, slope)
        k = min(1.0, face * 2.2)
        if k < 0.06:
            continue
        d.line([(x0, y0), (x1, y1)], fill=rim + (int(rim_alpha * k),), width=3)
    img = img.filter(ImageFilter.GaussianBlur(blur))
    img.save(os.path.join(OUT, name))
    return img

# ---------------------------------------------------------------- clouds
def cloud_cluster(draw, cx, cy, w, h, puffs, rng, base, light, shade, alpha=255, flat_base=True):
    """Flat anime cloud: shaded body + lit top, drawn as overlapping ellipses."""
    for i in range(puffs):
        t = i / max(1, puffs - 1)
        px = cx + rng.uniform(-w * 0.42, w * 0.42) * (0.4 + t)
        py = cy - rng.uniform(0, h * 0.55)
        pw = rng.uniform(w * 0.18, w * 0.4)
        ph = rng.uniform(h * 0.35, h * 0.85)
        draw.ellipse([px - pw, py - ph, px + pw, py + ph], fill=base + (alpha,))
    if flat_base:
        draw.rectangle([cx - w * 0.5, cy, cx + w * 0.5, cy + h * 0.16], fill=base + (alpha,))
    # sun-lit underside (the light comes from the horizon below the cloud)
    for i in range(puffs):
        px = cx + rng.uniform(-w * 0.44, w * 0.44)
        py = cy - rng.uniform(0, h * 0.12)
        pw = rng.uniform(w * 0.1, w * 0.24)
        ph = rng.uniform(h * 0.08, h * 0.2)
        draw.ellipse([px - pw, py - ph, px + pw, py + ph], fill=light + (int(alpha * 0.5),))
    # shadowed tops
    for i in range(puffs):
        px = cx + rng.uniform(-w * 0.4, w * 0.4)
        py = cy - rng.uniform(h * 0.45, h * 0.85)
        pw = rng.uniform(w * 0.14, w * 0.3)
        ph = rng.uniform(h * 0.14, h * 0.3)
        draw.ellipse([px - pw, py - ph, px + pw, py + ph], fill=shade + (int(alpha * 0.55),))

def clouds(name, seed, cy_range, count, w_range, h_range, base, light, shade, alpha=235, blur=2.0):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = random.Random(seed)
    for i in range(count):
        cx = rng.uniform(-200, W + 200)
        cy = rng.uniform(*cy_range)
        if cx > 1560 and cy > 560:      # leave the sun and its glow clear
            cy = cy - 420
        w = rng.uniform(*w_range)
        h = rng.uniform(*h_range)
        cloud_cluster(d, cx, cy, w, h, rng.randint(7, 13), rng, base, light, shade, alpha)
    img = img.filter(ImageFilter.GaussianBlur(blur))
    img.save(os.path.join(OUT, name))
    return img

def cirrus(name, seed, y0, y1, count):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = random.Random(seed)
    for i in range(count):
        cx = rng.uniform(-100, W + 100)
        cy = rng.uniform(y0, y1)
        L = rng.uniform(260, 780)
        th = rng.uniform(4, 16)
        tilt = rng.uniform(-0.05, 0.05)
        col = (250, 190, 150, rng.randint(26, 62))
        d.polygon([(cx, cy), (cx + L, cy + L * tilt), (cx + L, cy + L * tilt + th), (cx, cy + th)], fill=col)
    img = img.filter(ImageFilter.GaussianBlur(6))
    img.save(os.path.join(OUT, name))
    return img

# ---------------------------------------------------------------- army
def army_layer(name, y_ground):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = random.Random(21)
    body = (38, 26, 30, 255)
    # plain: soft ground band from horizon to bottom
    d.rectangle([0, y_ground, W, H], fill=(96, 58, 54, 255))
    # ground shading bands
    for i in range(26):
        yy = y_ground + i * ((H - y_ground) / 26.0)
        a = 255
        c = lerp((104, 64, 58), (58, 34, 34), i / 25.0)
        d.rectangle([0, yy, W, yy + (H - y_ground) / 26.0 + 1], fill=c + (a,))
    # scrub line on the horizon so the plain does not read as a flat edge
    for i in range(900):
        x = rng.uniform(0, W)
        h = rng.uniform(3, 9)
        d.line([(x, y_ground - h), (x + rng.uniform(-3, 3), y_ground + 1)], fill=(70, 46, 44, 210), width=2)
    # soldiers: loose clusters, each figure drawn (head, body, legs, spear)
    blocks = [(1290, 1610), (1750, 2020), (2120, 2400)]
    for (bx0, bx1) in blocks:
        x = bx0
        while x < bx1:
            depth = rng.random()                       # 0 = front rank, 1 = back
            h = 13 + depth * 9 + rng.uniform(-2, 3)    # taller in front
            yy = y_ground + 4 + depth * 26 + rng.uniform(-2, 2)
            w = h * 0.20
            # spear
            d.line([(x, yy - h * 1.45), (x + rng.uniform(-1.5, 1.5), yy + h * 0.35)],
                   fill=body, width=2 if h > 17 else 1)
            # legs
            d.line([(x - w * 0.35, yy), (x - w * 0.5, yy + h * 0.42)], fill=body, width=2)
            d.line([(x + w * 0.35, yy), (x + w * 0.55, yy + h * 0.42)], fill=body, width=2)
            # torso
            d.polygon([(x - w, yy - h * 0.62), (x + w, yy - h * 0.62),
                       (x + w * 0.8, yy + h * 0.08), (x - w * 0.8, yy + h * 0.08)], fill=body)
            # head
            d.ellipse([x - w * 0.62, yy - h * 0.95, x + w * 0.62, yy - h * 0.60], fill=body)
            if rng.random() < 0.05:                    # a banner here and there
                d.line([(x + 2, yy - h * 2.5), (x + 2, yy)], fill=body, width=2)
                d.polygon([(x + 2, yy - h * 2.5), (x + 2 + 13, yy - h * 2.1),
                           (x + 2, yy - h * 1.7)], fill=(104, 36, 34, 255))
            x += rng.uniform(17, 27) * (0.75 + depth * 0.4)
    # dust haze over the army
    haze = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(haze)
    for i in range(16):
        hx = rng.uniform(1100, W + 100)
        hy = y_ground + rng.uniform(-10, 90)
        hw = rng.uniform(140, 420)
        hd.ellipse([hx - hw, hy - 26, hx + hw, hy + 30], fill=(226, 160, 120, 40))
    haze = haze.filter(ImageFilter.GaussianBlur(18))
    img = Image.alpha_composite(img, haze)
    img.save(os.path.join(OUT, name))
    return img

# ---------------------------------------------------------------- hill
def hill_layer(name, peak_x, peak_y):
    """The rocky hill the warrior stands on: one smooth crest, flat-shaded rock facets."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = random.Random(5)

    def crest_y(x):
        if x <= peak_x:
            k = (peak_x - x) / peak_x
            y = peak_y + 150 * (k ** 1.7)
        else:
            k = (x - peak_x) / max(1.0, (W - peak_x))
            y = peak_y + 430 * (k ** 1.25)
        return y + math.sin(x * 0.006) * 9 + math.sin(x * 0.017) * 4

    crest = [(x, crest_y(x)) for x in range(0, W, 4)]
    d.polygon(crest + [(W, H), (0, H)], fill=(30, 22, 26, 255))
    for i in range(90):
        x = rng.uniform(0, W)
        ytop = crest_y(x)
        y = rng.uniform(ytop + 14, min(H, ytop + 280))
        sz = rng.uniform(40, 150)
        c = rng.choice([(26, 19, 22), (34, 25, 28), (29, 21, 24), (24, 18, 21)])
        d.polygon([(x, y), (x + sz, y + rng.uniform(-12, 16)), (x + sz * 0.55, y + sz * 0.42)],
                  fill=c + (255,))
    for i in range(len(crest) - 1):
        x0, y0 = crest[i]
        x1, y1 = crest[i + 1]
        slope = (y1 - y0) / max(1e-6, (x1 - x0))
        k = max(0.0, -slope)
        if k < 0.04:
            continue
        d.line([(x0, y0), (x1, y1)], fill=(244, 164, 100, int(min(170, 60 + k * 190))), width=4)
    img = img.filter(ImageFilter.GaussianBlur(0.7))
    img.save(os.path.join(OUT, name))
    return img

def midground_layer(name, y_top):
    """Dry scrub and low stones between the plain and the hill (parallax 0.9)."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = random.Random(31)
    for i in range(150):
        x = rng.uniform(-50, W + 50)
        y = rng.uniform(y_top, y_top + 230)
        s_ = rng.uniform(5, 16)
        for k in range(rng.randint(4, 8)):
            d.line([(x, y), (x + rng.uniform(-s_, s_), y - rng.uniform(s_ * 0.5, s_ * 1.6))],
                   fill=(38, 27, 28, 255), width=2)
    for i in range(18):
        x = rng.uniform(0, W)
        y = rng.uniform(y_top + 60, y_top + 250)
        w = rng.uniform(14, 34)
        h = rng.uniform(6, 13)
        d.ellipse([x - w, y - h, x + w, y + h], fill=(34, 24, 26, 255))
        d.arc([x - w, y - h, x + w, y + h], 205, 330, fill=(188, 118, 78, 110), width=2)
    img = img.filter(ImageFilter.GaussianBlur(1.0))
    img.save(os.path.join(OUT, name))
    return img

def fg_rocks(name):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = random.Random(11)
    for i in range(9):
        cx = rng.uniform(-100, W + 100)
        cy = H + rng.uniform(-40, 120)
        w = rng.uniform(160, 420)
        h = rng.uniform(70, 190)
        pts = [(cx + math.cos(a) * w * rng.uniform(0.7, 1.1), cy + math.sin(a) * h * rng.uniform(0.7, 1.1))
               for a in np.linspace(math.pi, 2 * math.pi, 9)]
        d.polygon(pts, fill=(14, 10, 13, 255))
        d.line(pts + [pts[0]], fill=(196, 122, 78, 60), width=3)
    img = img.filter(ImageFilter.GaussianBlur(2.5))
    img.save(os.path.join(OUT, name))
    return img

def haze_band(name, y, height, color, alpha):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i in range(60):
        yy = y + (i / 59.0) * height
        a = int(alpha * (1 - abs(i / 59.0 - 0.35) / 0.9))
        d.rectangle([0, yy, W, yy + height / 59.0 + 1], fill=color + (max(0, a),))
    img = img.filter(ImageFilter.GaussianBlur(12))
    img.save(os.path.join(OUT, name))
    return img

if __name__ == "__main__":
    HORIZON = 760
    sky = sky_gradient()
    sky = add_glow(sky, (1860, 720), 1500, (255, 150, 70), 0.55)   # broad sunset glow
    sky = add_glow(sky, (1860, 735), 420, (255, 210, 150), 0.85)   # sun core halo
    # sun disc
    d = ImageDraw.Draw(sky)
    d.ellipse([1860 - 62, 735 - 62, 1860 + 62, 735 + 62], fill=(255, 232, 186))
    # film grain and the warm light wash are baked in here: a full-frame
    # feTurbulence + mix-blend-mode layer cost ~3 s per frame on this CPU.
    arr = np.asarray(sky).astype(np.float32)
    g = np.random.default_rng(23).normal(0, 2.4, (H, W, 1))
    arr = np.clip(arr + g, 0, 255)
    sky = Image.fromarray(arr.astype(np.uint8), "RGB")
    sky.save(os.path.join(OUT, "sky.png"))
    print("sky.png")

    cirrus("clouds_high.png", 3, 120, 520, 26)
    print("clouds_high.png")
    # fold the cirrus into the sky plate: 0.24 vs 0.30 parallax is invisible
    sky2 = Image.alpha_composite(sky.convert("RGBA"), Image.open(os.path.join(OUT, "clouds_high.png")).convert("RGBA"))
    sky2.convert("RGB").save(os.path.join(OUT, "sky.png"))
    print("sky+clouds_high merged")
    clouds("clouds_mid.png", 8, (300, 700), 9, (420, 900), (90, 190),
           base=(150, 96, 106), light=(250, 176, 132), shade=(96, 58, 78), alpha=225, blur=3.2)
    print("clouds_mid.png")

    mountain_layer("mtn_far.png", 640, 150, 12, body=(126, 84, 92), rim=(255, 186, 132), rim_alpha=62, blur=3.2)
    mountain_layer("mtn_mid.png", 720, 120, 33, body=(74, 48, 60), rim=(240, 160, 108), rim_alpha=85, blur=1.8)
    print("mtn_far/mid")

    army_layer("plain_army.png", 800)
    print("plain_army.png")
    haze_band("haze_band.png", 690, 190, (246, 170, 120), 120)
    print("haze_band.png")
    midground_layer("midground.png", 900)
    print("midground.png")
    hill_layer("hill.png", 1580, 940)
    print("hill.png")
    fg_rocks("fg_rocks.png")
    print("fg_rocks.png")
