# -*- coding: utf-8 -*-
# Copyright (c) 2026 Antoni Kucharczyk
# SPDX-License-Identifier: GPL-3.0-only
# Project: Zanurzenie / Descent
# Generator dzwiekow z assets/sounds (wynik: CC0 1.0). Uruchomienie poza Vizardem:
#   python generuj_dzwieki.py ../assets/sounds
# Wymaga: numpy, scipy.
"""Synteza dzwiekow otoczenia dla projektu Zanurzenie (wlasna praca, numpy/scipy).
Usage: python3 make_sounds.py <output_dir>"""
import sys, os
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

SR = 44100
rng = np.random.default_rng(7)
out = sys.argv[1]
os.makedirs(out, exist_ok=True)

def lp(x, hz, order=2):
    return sosfilt(butter(order, hz, 'low', fs=SR, output='sos'), x)

def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], 'band', fs=SR, output='sos'), x)

def brown(n):
    w = rng.standard_normal(n)
    b = np.cumsum(w)
    b -= lp(b, 8)                     # usun dryf
    return b / (np.abs(b).max() + 1e-9)

def loopify(x, fade_s=2.0):
    """Przenikanie konca w poczatek - petla bez klikniec."""
    f = int(fade_s * SR)
    head, tail = x[:f].copy(), x[-f:].copy()
    ramp = np.linspace(0, 1, f)
    x = x[:-f].copy()
    x[:f] = head * ramp + tail * (1 - ramp)
    return x

def save(name, x, peak=0.8):
    x = x / (np.abs(x).max() + 1e-9) * peak
    wavfile.write(os.path.join(out, name), SR, (x * 32767).astype(np.int16))
    print(name, '%.1f s' % (len(x) / SR))

t = lambda s: np.arange(int(s * SR)) / SR

# 1. Powierzchnia: lagodne fale (szum filtrowany + wolna obwiednia)
n = t(26)
noise = brown(len(n)) * 0.6 + lp(rng.standard_normal(len(n)), 900) * 0.4
env = 0.55 + 0.45 * (0.5 + 0.5 * np.sin(2 * np.pi * n / 6.5)) ** 2 * (0.7 + 0.3 * np.sin(2 * np.pi * n / 13))
wash = bp(rng.standard_normal(len(n)), 400, 2500) * (0.5 + 0.5 * np.sin(2 * np.pi * n / 6.5 + 1.2)) ** 6 * 0.25
save('ocean_surface.wav', loopify(lp(noise, 1400) * env + wash), 0.7)

# 2. Glebia: niski, spokojny pomruk
n = t(32)
drone = (np.sin(2 * np.pi * 55 * n) * 0.5 + np.sin(2 * np.pi * 55.4 * n) * 0.35
         + np.sin(2 * np.pi * 82.5 * n) * 0.18 + np.sin(2 * np.pi * 110.3 * n) * 0.06)
drone *= 0.8 + 0.2 * np.sin(2 * np.pi * n / 8)
rumble = lp(brown(len(n)), 160) * 0.9
save('deep_drone.wav', loopify(lp(drone * 0.6 + rumble, 400)), 0.7)

# 3. Zanurzenie: syk balastu + babelki
n = t(4.5)
hiss = bp(rng.standard_normal(len(n)), 300, 3000) * np.exp(-n * 1.1) * np.clip(n * 6, 0, 1) * 0.35
bubbles = np.zeros(len(n))
for i in range(70):
    start = rng.uniform(0, 3.4)
    dur = rng.uniform(.03, .09)
    f0 = rng.uniform(350, 1100)
    s = int(start * SR)
    m = int(dur * SR)
    tt = np.arange(m) / SR
    freq = f0 * (1 + 2.5 * tt / dur)           # lekki wzrost tonu
    phase = 2 * np.pi * np.cumsum(freq) / SR
    b = np.sin(phase) * np.exp(-tt / (dur * .35)) * rng.uniform(.2, .6)
    bubbles[s:s + m] += b[:len(bubbles[s:s + m])]
bubbles *= np.exp(-n * 0.5)
save('dive.wav', lp(hiss + bubbles * 0.6, 5000), 0.6)

# 4. Sonar: bardzo miekki, odlegly dzwiek z echem
n = t(5)
ping = np.sin(2 * np.pi * 980 * n) * np.exp(-n * 2.2) * np.clip(n / .03, 0, 1)
echo = np.zeros(len(n))
for d, a in ((.55, .35), (1.15, .18), (1.9, .08)):
    k = int(d * SR)
    echo[k:] += ping[:len(n) - k] * a
save('sonar.wav', lp(ping + echo, 2500), 0.45)

# 5. Oddech: miekki szum "wdech" (4 s) i "wydech" (6 s) - prowadzenie oddechu
for name, dur, rise in (('breath_in.wav', 4.0, True), ('breath_out.wav', 6.0, False)):
    n = t(dur)
    x = bp(rng.standard_normal(len(n)), 250, 1600)
    shape = np.sin(np.pi * n / dur) ** 1.5
    tone = np.sin(2 * np.pi * (196 if rise else 147) * n) * 0.15 * shape
    save(name, x * shape * 0.5 + tone, 0.35)
