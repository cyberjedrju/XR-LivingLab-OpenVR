# Generates the project's own sounds (procedural) / Generuje własne dźwięki projektu.
# Copyright (c) 2026 Maksymilian Wójcicki (s35353-Butcher)
# SPDX-License-Identifier: GPL-3.0-only
# Project: Wyspa nad ocenami – własne dźwięki: python generuj_dzwieki.py <katalog_wyjściowy>
import numpy as np, wave, sys, os
SR = 22050
rng = np.random.default_rng(35353)
def save(path, x):
    x = np.clip(x, -1, 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype('<i2').tobytes())
def lowpass(x, a):
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):
        acc += a * (x[i] - acc); y[i] = acc
    return y
out = sys.argv[1]
# Ambient: soft wind + quiet pad, 30 s seamless loop
L, F = 30 * SR, 3 * SR
n = L + F
t = np.arange(n) / SR
noise = rng.standard_normal(n)
wind = lowpass(lowpass(noise, .02), .03)
wind /= np.abs(wind).max()
gust = .55 + .45 * np.sin(2 * np.pi * t / 10.0 + 1.0) * np.sin(2 * np.pi * t / 15.0)
wind *= gust
pad = sum(a * np.sin(2 * np.pi * f * t + p) for f, a, p in [(110, .5, 0), (164.81, .35, 1), (220, .3, 2), (277.18, .18, .5)])
pad *= .6 + .4 * np.sin(2 * np.pi * t / 7.5)  # 30/4 s -> loops cleanly
pad /= np.abs(pad).max()
x = .55 * wind + .30 * pad
fade = np.linspace(0, 1, F)
loop = x[:L].copy()
loop[:F] = x[:F] * fade + x[L:L + F] * (1 - fade)
loop *= .5 / np.abs(loop).max()
save(os.path.join(out, 'ambient_wiatr.wav'), loop)
# Chime: soft bell, 2.5 s
t = np.arange(int(2.5 * SR)) / SR
env = np.exp(-t * 2.2) * np.minimum(1, t / .015)
bell = (np.sin(2 * np.pi * 660 * t) + .45 * np.sin(2 * np.pi * 990 * t) + .2 * np.sin(2 * np.pi * 1650 * t)) * env
bell *= .35 / np.abs(bell).max()
save(os.path.join(out, 'dzwonek.wav'), bell)
