# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-only
# Project: Cicha pracownia
"""Generuje syntetyczne dźwięki doświadczenia (zamienniki nagrań i misę).

Wystarcza biblioteka standardowa, więc działa także w Pythonie Vizarda:
    "C:\\Program Files\\WorldViz\\Vizard8\\bin\\python.exe" tools/generate_sounds.py
    python3 tools/generate_sounds.py misa                # tylko wybrane pliki
Pliki trafiają do katalogu sounds/. Wynik jest powtarzalny (stały seed).

Cztery kotwice dźwiękowe (mono, pętle zaczynające i kończące się ciszą):
    pedzel.wav   pociągnięcia pędzla po płótnie
    olowek.wav   ołówek na papierze
    woda.wav     pędzel płukany w słoiku z wodą
    paleta.wav   szpachelka mieszająca farbę na palecie
To ZAMIENNIKI: w projekcie te cztery pliki są nagraniami (CC0) przygotowanymi
przez tools/prepare_recordings.py. Skrypt nie nadpisuje ich bez wyraźnego
życzenia – uruchomiony bez argumentów tworzy tylko brakujące pliki, a zamiennik
powstaje dopiero po podaniu nazwy:  generate_sounds.py pedzel  (nadpisuje nagranie!).

Zdarzenia (zostają syntetyczne):
    misa.wav     miękki ton misy: początek i koniec ćwiczenia
"""
import array
import math
import os
import random
import sys
import wave

RATE = 44100
SEED = 11
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'sounds')
TAU = 2 * math.pi
LOOP_S = 24.0


# ---------------------------------------------------------------------------
# Narzędzia
# ---------------------------------------------------------------------------
def white(n, rng):
    r = rng.random
    return [r() * 2.0 - 1.0 for _ in range(n)]


def biquad(x, kind, freq, q=.707):
    """Filtr drugiego rzędu (RBJ): 'lp', 'hp' albo 'bp' (szczyt 0 dB)."""
    w0 = TAU * freq / RATE
    cs, alpha = math.cos(w0), math.sin(w0) / (2 * q)
    if kind == 'lp':
        b0, b1, b2 = (1 - cs) / 2, 1 - cs, (1 - cs) / 2
    elif kind == 'hp':
        b0, b1, b2 = (1 + cs) / 2, -(1 + cs), (1 + cs) / 2
    else:
        b0, b1, b2 = alpha, 0.0, -alpha
    a0 = 1 + alpha
    b0, b1, b2, a1, a2 = b0 / a0, b1 / a0, b2 / a0, -2 * cs / a0, (1 - alpha) / a0
    y = [0.0] * len(x)
    x1 = x2 = y1 = y2 = 0.0
    for i, v in enumerate(x):
        o = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, v, y1, o
        y[i] = o
    return y


def to_peak(x, peak):
    m = max(abs(v) for v in x) or 1e-9
    return [v * peak / m for v in x]


def slow(n, rng, freq):
    """Wolny, losowy przebieg 0..1 (wygładzony szum) – "ziarno" ruchu ręki."""
    y = biquad(white(n, rng), 'lp', freq)
    m = max(abs(v) for v in y) or 1e-9
    return [.5 + .5 * v / m for v in y]


def gesture(env, start, dur, amp, attack=.25, release=.3, power=.8):
    """Dodaj do obwiedni jeden gest: narastanie, trwanie, wybrzmienie."""
    i0, n = int(start * RATE), int(dur * RATE)
    na, nr = max(1, int(n * attack)), max(1, int(n * release))
    for i in range(n):
        if i0 + i >= len(env):
            break
        if i < na:
            k = math.sin(.5 * math.pi * i / na)
        elif i > n - nr:
            k = math.sin(.5 * math.pi * (n - i) / nr)
        else:
            k = 1.0
        env[i0 + i] = max(env[i0 + i], amp * k ** power)


def ping(out, start, freq, decay, amp, sweep=1.0):
    """Krótki, gasnący ton (kropla, stuk o szkło, stuk o drewno)."""
    i0, n = int(start * RATE), int(decay * 6 * RATE)
    phase = 0.0
    for i in range(n):
        if i0 + i >= len(out):
            break
        t = i / RATE
        f = freq * (1.0 + (sweep - 1.0) * min(1.0, t / (decay * 3)))
        phase += TAU * f / RATE
        a = amp * math.exp(-t / decay) * min(1.0, i / (.002 * RATE))
        out[i0 + i] += a * math.sin(phase)


def save(name, samples):
    """Zapisz WAV mono, 16 bitów."""
    n = len(samples)
    mean = sum(samples) / n
    data = array.array('h', bytes(2 * n))
    for i in range(n):
        data[i] = int(max(-1.0, min(1.0, samples[i] - mean)) * 32767)
    if sys.byteorder != 'little':
        data.byteswap()
    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    with wave.open(os.path.join(OUT, name), 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(data.tobytes())
    print('zapisano %-12s %5.1f s' % (name, n / RATE))


# ---------------------------------------------------------------------------
# Cztery kotwice (zamienniki nagrań)
# ---------------------------------------------------------------------------
def pedzel(rng):
    """Długie, miękkie pociągnięcia: szum wąskopasmowy, który "oddycha"."""
    n = int(LOOP_S * RATE)
    env = [0.0] * n
    t = .5
    while t < LOOP_S - 2.2:
        dur = rng.uniform(.8, 1.7)
        gesture(env, t, dur, rng.uniform(.6, 1.0), attack=.3, release=.4)
        t += dur + rng.uniform(.3, .8)
    noise = white(n, rng)
    body = biquad(biquad(noise, 'lp', 2400.0), 'hp', 380.0)
    air = biquad(white(n, rng), 'bp', 5200.0, q=.8)
    grain = slow(n, rng, 38.0)                 # włosie ślizga się nierówno
    out = [env[i] * (.72 + .28 * grain[i]) * (body[i] + .22 * air[i]) for i in range(n)]
    return to_peak(out, .42)


def olowek(rng):
    """Krótkie, szorstkie kreski; co jakiś czas seria szybkiego kreskowania."""
    n = int(LOOP_S * RATE)
    env = [0.0] * n
    t = .4
    while t < LOOP_S - 1.6:
        if rng.random() < .3:                  # kreskowanie
            for _ in range(rng.randint(5, 8)):
                dur = rng.uniform(.10, .16)
                gesture(env, t, dur, rng.uniform(.5, .8), attack=.15, release=.3)
                t += dur + rng.uniform(.04, .08)
            t += rng.uniform(.3, .6)
        else:                                  # kontur
            dur = rng.uniform(.35, .9)
            gesture(env, t, dur, rng.uniform(.6, 1.0), attack=.08, release=.2)
            t += dur + rng.uniform(.2, .55)
    noise = white(n, rng)
    body = biquad(biquad(noise, 'bp', 3300.0, q=.6), 'hp', 1100.0)
    low = biquad(white(n, rng), 'bp', 700.0, q=.9)      # rezonans deski pod papierem
    rough = slow(n, rng, 190.0)                # ziarno papieru
    out = [env[i] * (.35 + .65 * rough[i] * rough[i]) * (body[i] + .30 * low[i])
           for i in range(n)]
    return to_peak(out, .40)


def woda(rng):
    """Zamieszanie pędzlem w słoiku: bąbelki, plusk i cichy stuk o szkło."""
    n = int(LOOP_S * RATE)
    env = [0.0] * n
    out = [0.0] * n
    t = .6
    while t < LOOP_S - 3.8:
        dur = rng.uniform(2.4, 3.3)
        gesture(env, t, dur, rng.uniform(.7, 1.0), attack=.2, release=.35)
        b = t
        while b < t + dur:                     # bąbelki: krótkie, wznoszące się tony
            ping(out, b, rng.uniform(380.0, 1500.0), rng.uniform(.008, .022),
                 rng.uniform(.05, .22), sweep=rng.uniform(1.15, 1.5))
            b += rng.expovariate(16.0)
        for _ in range(rng.randint(1, 2)):     # trzonek dotyka szkła
            tap = t + rng.uniform(.3, dur - .3)
            for freq, amp in ((1870.0, .10), (4310.0, .05), (6900.0, .02)):
                ping(out, tap, freq * rng.uniform(.99, 1.01), .05, amp)
        t += dur + rng.uniform(.9, 1.5)
    wash = biquad(white(n, rng), 'lp', 950.0)
    slosh = slow(n, rng, 3.0)
    out = [out[i] * (.25 + .75 * env[i]) + .16 * env[i] * slosh[i] * wash[i] for i in range(n)]
    return to_peak(out, .40)


def paleta(rng):
    """Szpachelka rozciera gęstą farbę; czasem miękko stuka o drewno."""
    n = int(LOOP_S * RATE)
    env = [0.0] * n
    knocks = [0.0] * n
    t = .5
    while t < LOOP_S - 2.4:
        dur = rng.uniform(.9, 1.7)
        gesture(env, t, dur, rng.uniform(.6, 1.0), attack=.2, release=.3)
        if rng.random() < .45:
            k = t + dur + rng.uniform(.08, .2)
            ping(knocks, k, 172.0, .03, .5)
            ping(knocks, k, 415.0, .018, .25)
        t += dur + rng.uniform(.45, 1.0)
    noise = white(n, rng)
    body = biquad(biquad(noise, 'lp', 1350.0), 'hp', 180.0)
    sticky = slow(n, rng, 11.0)                # farba stawia nierówny opór
    out = [env[i] * (.45 + .55 * sticky[i]) * body[i] for i in range(n)]
    out = to_peak(out, .36)
    return to_peak([out[i] + .5 * knocks[i] for i in range(n)], .40)


# ---------------------------------------------------------------------------
# Zdarzenia
# ---------------------------------------------------------------------------
def misa(rng):
    n = int(5.5 * RATE)
    out = [0.0] * n
    for ratio, amp, decay in ((1.0, 1.0, 1.5), (2.71, .42, .9), (5.15, .16, .5)):
        w = TAU * 196.0 * ratio / RATE
        for i in range(n):
            t = i / RATE
            out[i] += amp * math.exp(-t / decay) * math.sin(w * i) * min(1.0, t / .03)
    return to_peak(out, .5)


ANCHORS = dict(pedzel=pedzel, olowek=olowek, woda=woda, paleta=paleta)
OTHERS = dict(misa=misa)


def main(names):
    explicit = bool(names)
    for index, (name, make) in enumerate(list(ANCHORS.items()) + list(OTHERS.items())):
        if explicit and name not in names:
            continue
        path = os.path.join(OUT, name + '.wav')
        if not explicit and name in ANCHORS and os.path.exists(path):
            print('pomijam    %-12s (plik istnieje – może być nagraniem)' % (name + '.wav'))
            continue
        save(name + '.wav', make(random.Random(SEED + index)))


if __name__ == '__main__':
    main(sys.argv[1:])
