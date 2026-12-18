# -*- coding: utf-8 -*-
# Copyright (c) 2026 lenar13
# SPDX-License-Identifier: GPL-3.0-only
# Project: Chmury myśli / Clouds of Thought
"""Generuje własne dźwięki projektu do ../assets (tylko biblioteka standardowa).

Uruchom zwykłym Pythonem 3 lub w Vizardzie: python generuj_dzwieki.py
wiatr.wav   – 30 s szumu wiatru z łagodnymi porywami, zapętlający się bez przerwy
dzwonek.wav – 2,5 s miękkiego dzwonka (E5) przy wypuszczeniu chmury
Wynikowe pliki: CC BY-SA 4.0, autor lenar13 (zob. pl/LICENCJE_ZASOBOW.md).
"""
import math
import os
import random
import struct
import wave

RATE = 22050
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')


def save(name, samples):
    os.makedirs(OUT, exist_ok=True)
    peak = max(abs(v) for v in samples) or 1.0
    with wave.open(os.path.join(OUT, name), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b''.join(struct.pack('<h', int(v / peak * 0.55 * 32767))
                               for v in samples))


def wind(seconds=30.0, fade=2.0):
    rng = random.Random(1821)
    n, f = int(seconds * RATE), int(fade * RATE)
    brown, low, out = 0.0, 0.0, []
    for i in range(n + f):
        brown = 0.997 * brown + rng.uniform(-1, 1) * 0.06      # szum brązowy
        low += 0.08 * (brown - low)                            # filtr dolnoprzepustowy
        t = (i % n) / RATE                                     # okresowe porywy -> pętla
        gust = (0.55 + 0.25 * math.sin(math.tau * t * 2 / seconds)
                + 0.15 * math.sin(math.tau * t * 5 / seconds + 1.1)
                + 0.05 * math.sin(math.tau * t * 11 / seconds + 2.3))
        out.append(low * gust)
    for i in range(f):                                         # przenikanie końca w początek
        a = i / f
        out[i] = out[i] * a + out[n + i] * (1 - a)
    return out[:n]


def chime(seconds=2.5):
    out = []
    for i in range(int(seconds * RATE)):
        t = i / RATE
        attack = min(1.0, t / 0.012)
        v = 0.0
        for mult, amp, decay in ((1.0, 1.0, 1.6), (2.0, 0.35, 2.4),
                                 (2.76, 0.18, 3.2), (5.4, 0.05, 5.0)):
            v += amp * math.exp(-t * decay) * math.sin(math.tau * 659.25 * mult * t)
        out.append(v * attack)
    return out


if __name__ == '__main__':
    save('wiatr.wav', wind())
    save('dzwonek.wav', chime())
    print('Zapisano dźwięki w', os.path.abspath(OUT))
