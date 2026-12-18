# -*- coding: utf-8 -*-
# Copyright (c) 2026 lukaszpochwatkoPJATK
# SPDX-License-Identifier: GPL-3.0-only
"""Generuje wszystkie dźwięki projektu syntezą (bez nagrań i cudzych próbek).

Uruchomienie (zwykły Python 3 z numpy i scipy, nie Vizard):
    python narzedzia/generuj_dzwieki.py
Wynik: assets/dzwieki/*.wav (mono, 22 050 Hz, 16 bit). Ziarno losowe jest stałe,
więc każde uruchomienie daje te same pliki.

Dźwięki:
- ambient_noc.wav      pętla 24 s: szum wiatru w trawie + świerszcze,
- ambient_dzien.wav    pętla 24 s: szum wiatru + rzadkie, ciche ptasie trele,
- wyciaganie.wav       1,2 s: cichy, narastający ton przy „wyciąganiu” myśli,
- rzut.wav             0,9 s: miękki świst rzutu,
- rozplyniecie.wav     3 s: łagodny, dzwonkowy pogłos rozpływania się kuli.
"""
import os
import wave

import numpy as np
from scipy import signal

RATE = 22050
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'dzwieki')
rng = np.random.default_rng(1107)


def t_axis(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def band(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], btype='band', fs=RATE, output='sos')
    return signal.sosfilt(sos, x)


def low(x, f, order=2):
    sos = signal.butter(order, f, btype='low', fs=RATE, output='sos')
    return signal.sosfilt(sos, x)


def loopable(x, fade=1.5):
    """Pętla bez trzasku: koniec przenikany z początkiem."""
    n = int(fade * RATE)
    head, body = x[:n], x[n:].copy()
    k = np.linspace(0, 1, n)
    body[-n:] = body[-n:] * (1 - k) + head * k
    return body


def normalize(x, peak):
    return x / (np.max(np.abs(x)) + 1e-9) * peak


def save(name, x):
    os.makedirs(OUT, exist_ok=True)
    data = (np.clip(x, -1, 1) * 32767).astype('<i2')
    with wave.open(os.path.join(OUT, name), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data.tobytes())
    print('zapisano', name, '%.1f s' % (len(x) / RATE))


def wind(seconds):
    t = t_axis(seconds)
    n = rng.standard_normal(len(t))
    w = low(n, 500) * 0.6 + band(n, 600, 1400) * 0.12
    gust = 0.55 + 0.30 * np.sin(2 * np.pi * 0.045 * t) + 0.15 * np.sin(2 * np.pi * 0.11 * t + 1.3)
    return w * gust


def crickets(seconds):
    t = t_axis(seconds)
    out = np.zeros(len(t))
    for pitch, period, level in ((4300, 0.95, 1.0), (4700, 1.27, 0.6), (3900, 1.71, 0.45)):
        start = rng.uniform(0, period)
        while start < seconds - 0.2:
            for p in range(3):  # jedno „cyk” = trzy krótkie impulsy
                s = int((start + p * 0.032) * RATE)
                ln = int(0.016 * RATE)
                if s + ln >= len(t):
                    break
                tt = np.arange(ln) / RATE
                out[s:s + ln] += level * np.sin(2 * np.pi * pitch * tt) * np.hanning(ln)
            start += period * rng.uniform(0.85, 1.15)
    return out


def birds(seconds):
    t = t_axis(seconds)
    out = np.zeros(len(t))
    at = rng.uniform(1, 4)
    while at < seconds - 1.5:
        for k in range(rng.integers(2, 5)):
            s = int((at + k * 0.14) * RATE)
            ln = int(0.09 * RATE)
            tt = np.arange(ln) / RATE
            f0 = rng.uniform(2600, 3400)
            f = f0 + 900 * np.sin(np.pi * tt / tt[-1])
            out[s:s + ln] += np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.hanning(ln)
        at += rng.uniform(3.5, 7.0)
    return out


def ambient_night():
    x = normalize(wind(25.5), 0.30) + normalize(crickets(25.5), 0.05)
    return normalize(loopable(x), 0.32)


def ambient_day():
    x = normalize(wind(25.5), 0.30) + normalize(birds(25.5), 0.04)
    return normalize(loopable(x), 0.32)


def gather():
    t = t_axis(1.2)
    f = 196 + 70 * (t / t[-1]) ** 1.5
    ph = 2 * np.pi * np.cumsum(f) / RATE
    x = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)
    env = np.minimum(1, t / 0.9) ** 2 * np.minimum(1, (1.2 - t) / 0.08)
    return normalize(x * env, 0.22)


def throw():
    t = t_axis(0.9)
    n = rng.standard_normal(len(t))
    # świst: szum z pasmem przesuwanym w górę, segmentami
    out = np.zeros(len(t))
    seg = len(t) // 12
    for i in range(12):
        f = 350 + 1500 * (i / 11) ** 1.3
        s = slice(i * seg, (i + 1) * seg if i < 11 else len(t))
        out[s] = band(n, f * 0.7, f * 1.3)[s]
    env = np.minimum(1, t / 0.12) * np.exp(-np.maximum(0, t - 0.12) * 4.5)
    return normalize(low(out * env, 3000), 0.30)


def dissolve():
    t = t_axis(3.0)
    out = np.zeros(len(t))
    for i, f in enumerate((1046.5, 1318.5, 1568.0, 1760.0, 2093.0)):
        d = 0.09 * i
        tt = np.maximum(0, t - d)
        env = (t >= d) * np.minimum(1, tt / 0.02) * np.exp(-tt * 1.6)
        out += np.sin(2 * np.pi * f * tt) * env * (0.8 - 0.1 * i)
    breath = band(rng.standard_normal(len(t)), 900, 3000) * np.exp(-t * 2.0) * np.minimum(1, t / 0.15)
    out += normalize(breath, 0.25)
    return normalize(out, 0.28)


if __name__ == '__main__':
    save('ambient_noc.wav', ambient_night())
    save('ambient_dzien.wav', ambient_day())
    save('wyciaganie.wav', gather())
    save('rzut.wav', throw())
    save('rozplyniecie.wav', dissolve())
