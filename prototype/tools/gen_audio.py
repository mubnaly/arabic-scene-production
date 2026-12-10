#!/usr/bin/env python3
"""Procedural score and ambience for scene_001 (numpy/scipy, CPU only, no samples).

music.wav   10 s atmospheric pad, D minor -> B flat major, soft low hits
wind.wav    10 s wind bed (the ambience and the required sound effect)
rumble.wav   4 s distant army rumble, timed to the head turn
"""
import numpy as np
from scipy.signal import butter, lfilter, fftconvolve
import os, wave

SR = 44100
OUT = os.path.join(os.path.dirname(__file__), "..", "audio")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(11)


def save_wav(path, data, sr=SR):
    d = np.clip(data, -1, 1)
    pcm = (d * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def bp(x, lo, hi, order=2):
    b, a = butter(order, [lo / (SR / 2), hi / (SR / 2)], btype="band")
    return lfilter(b, a, x)


def lp(x, f, order=2):
    b, a = butter(order, f / (SR / 2), btype="low")
    return lfilter(b, a, x)


def hp(x, f, order=2):
    b, a = butter(order, f / (SR / 2), btype="high")
    return lfilter(b, a, x)


def reverb(x, seconds=2.4, wet=0.32, seed=3):
    r = np.random.default_rng(seed)
    n = int(SR * seconds)
    ir = r.normal(0, 1, n) * np.exp(-np.linspace(0, 6.5, n))
    ir = lp(ir, 5200)
    ir[:200] = 0
    ir /= np.abs(ir).max()
    wetsig = fftconvolve(x, ir)[:len(x)]
    wetsig /= max(1e-9, np.abs(wetsig).max())
    return (1 - wet) * x + wet * wetsig


def voice(freq, t, detune=0.0, vib=0.0018, vib_rate=4.6):
    f = freq * (1 + detune)
    mod = 1 + vib * np.sin(2 * np.pi * vib_rate * t + detune * 40)
    phase = 2 * np.pi * np.cumsum(f * mod) / SR
    out = np.zeros_like(t)
    for h, amp in [(1, 1.0), (2, 0.42), (3, 0.20), (4, 0.10), (5, 0.05)]:
        out += amp * np.sin(phase * h + h * 0.7)
    return out / 1.9


def env(t, attack, release, total):
    a = np.clip(t / max(1e-6, attack), 0, 1)
    r = np.clip((total - t) / max(1e-6, release), 0, 1)
    return a * r


def music(dur=10.0):
    t = np.arange(int(SR * dur)) / SR
    L = np.zeros_like(t)
    R = np.zeros_like(t)
    chords = [
        (0.0, 5.6, [73.42, 110.00, 146.83, 174.61, 220.00], 0.55),
        (4.6, dur, [58.27, 87.31, 116.54, 174.61, 233.08], 0.52),
    ]
    for (t0, t1, freqs, gain) in chords:
        m = (t >= t0) & (t <= t1)
        tt = t[m] - t0
        e = env(tt, 2.6, 2.4, t1 - t0)
        for i, f in enumerate(freqs):
            v = voice(f, tt, detune=(i - 2) * 0.0009)
            pan = 0.5 + 0.35 * ((i % 3) - 1) / 1.0
            g = gain / (1 + 0.55 * i)
            L[m] += v * e * g * (1.15 - pan)
            R[m] += v * e * g * (0.35 + pan)
    sub = 0.20 * np.sin(2 * np.pi * 36.71 * t) * env(t, 3.0, 2.5, dur)
    L += sub
    R += sub
    sh = 0.045 * np.sin(2 * np.pi * 1174.66 * t + 1.5 * np.sin(2 * np.pi * 0.21 * t))
    sh *= (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 0.13 * t)))
    L += sh * 0.8
    R += sh * 1.2
    for hit_t, amp in [(0.25, 0.42), (4.95, 0.30)]:
        n = int(SR * 1.6)
        tt = np.arange(n) / SR
        body = np.sin(2 * np.pi * (58 - 22 * tt / 1.6) * tt) * np.exp(-tt * 3.4)
        click = lp(rng.normal(0, 1, n), 900) * np.exp(-tt * 22) * 0.5
        h = (body + click) * amp
        s = int(SR * hit_t)
        L[s:s + n] += h
        R[s:s + n] += h * 0.94
    L = reverb(L, 2.6, 0.34, seed=5)
    R = reverb(R, 2.6, 0.34, seed=6)
    L = hp(L, 28); R = hp(R, 28)
    mix = np.stack([L, R], 1)
    mix /= max(1e-9, np.abs(mix).max()) / 0.86
    return mix


def wind(dur=10.0):
    n = int(SR * dur)
    t = np.arange(n) / SR
    base = rng.normal(0, 1, n)
    body = bp(base, 180, 1400) * 0.9 + bp(base, 60, 240) * 0.55
    gust = 0.45 + 0.55 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.085 * t + 1.1)) \
           * (0.65 + 0.35 * np.sin(2 * np.pi * 0.21 * t + 2.4))
    whistle = bp(rng.normal(0, 1, n), 900, 2400) * 0.06 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.13 * t))
    s = (body * gust + whistle) * 0.55
    s *= np.clip((t - 0.0) / 0.9, 0, 1) * np.clip((dur - t) / 1.2, 0, 1)
    s2 = np.roll(s, 313)
    s2 = hp(lp(s2, 2600), 120)
    s = hp(lp(s, 2600), 120)
    mix = np.stack([s, s2 * 0.96], 1)
    mix /= max(1e-9, np.abs(mix).max()) / 0.62
    return mix


def rumble(dur=4.0):
    n = int(SR * dur)
    t = np.arange(n) / SR
    low = lp(rng.normal(0, 1, n), 110) * 1.0
    mid = bp(rng.normal(0, 1, n), 240, 900) * 0.30
    crowd = bp(rng.normal(0, 1, n), 400, 1600) * 0.10
    swell = np.clip(t / 1.1, 0, 1) ** 1.4 * np.clip((dur - t) / 2.0, 0, 1)
    trem = 0.82 + 0.18 * np.sin(2 * np.pi * 3.1 * t)
    s = (low + mid * trem + crowd * trem) * swell
    s = reverb(s, 1.9, 0.22, seed=9)
    mix = np.stack([s, np.roll(s, 211) * 0.95], 1)
    mix /= max(1e-9, np.abs(mix).max()) / 0.55
    return mix


if __name__ == "__main__":
    save_wav(os.path.join(OUT, "music.wav"), music())
    print("music.wav")
    save_wav(os.path.join(OUT, "wind.wav"), wind())
    print("wind.wav")
    save_wav(os.path.join(OUT, "rumble.wav"), rumble())
    print("rumble.wav")
