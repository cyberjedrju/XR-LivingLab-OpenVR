# -*- coding: utf-8 -*-
# Copyright (c) 2026 s36221-arch
# SPDX-License-Identifier: GPL-3.0-only
# Project: Vaporwave Drive (working title / tytul roboczy)
"""Generate the project's own sounds / Generuje wlasne dzwieki projektu.

Run once with any Python 3 (standard library only); writes stereo 16-bit
44.1 kHz WAV files to ../assets/audio. Everything is synthesized here (FM
bells, band-limited saws, filtered noise, small reverb), so there are no
samples, recordings or third-party material. Generated files: CC BY-SA 4.0,
s36221-arch (2026).

Uruchom raz dowolnym Pythonem 3: python tools/make_sounds.py
Mozna podac nazwy, np. python make_sounds.py turbo hum_1 (tylko te pliki).
Wszystko jest syntetyzowane tutaj, bez sampli i nagran. Wygenerowane pliki:
CC BY-SA 4.0, s36221-arch (2026).

Key / tonacja: the music is in D minor; pickups use F major pentatonic from
F4, which fits it / muzyka w d-moll, zebrania w pentatonice F-dur od F4.

Layers of a pickup / Warstwy dzwieku zebrania:
  thump    short low sine drop, gives weight / niskie uderzenie
  body     tuned low sine under the thump / strojony niski ton pod uderzeniem
  tick     a few ms of bright noise, marks the moment / klik ataku
  arpeggio three warm FM bells going up / trzy dzwonki w gore
  whoosh   quiet rising noise, the car speeds up / cichy szum przyspieszenia
  sparkle  tiny notes when the sparks reach the combo counter (left side)
           / drobne nutki, gdy iskry dolatuja do licznika combo (po lewej)
  room     small stereo reverb / maly poglos

Files / Pliki:
  pickup_1..8     crystal pickup, rising pitch / zebranie krysztalu, coraz wyzej
  milestone_1..3  every 5th combo, wide chord / co piate combo, szeroki akord
  orb_1..8        small orbs, a rising run / kulki, wznoszacy sie bieg
  combo_lost      tape-stop chord / akord zatrzymanej tasmy
  turbo           nitro burst: impact, rising chord, long whoosh
                  / start turbo: uderzenie, wznoszacy akord, dlugi swist
  smash           smashing a car in turbo: boom, crunch, glass
                  / rozbite auto w turbo: huk, zgrzyt, szklo
  crash           collision outside turbo, dull and heavy
                  / zderzenie poza turbo, gluche i ciezkie
  near            close pass, air whoosh with a Doppler drop
                  / bliski przejazd, swist powietrza z efektem Dopplera
  dolphin_in      the dolphin appears: sonar ping, synth swell, chirps
                  / pojawia sie delfin: ping sonaru, narastajacy syntezator, swiergot
  dolphin_charge  warning right before a shot: rising whine and clicks
                  / ostrzezenie przed strzalem: narastajacy gwizd i klikniecia
  dolphin_shot    the dolphin fires: falling sonic laser with a ping
                  / delfin strzela: opadajacy laser dzwiekowy z pingiem
  hazard_land     a shot hits the road: thump and electric crackle
                  / pocisk uderza w droge: uderzenie i trzask elektryczny
  zapped          the player is hit: glitchy buzz, thump, falling tone
                  / gracz trafiony: cyfrowy zgrzyt, uderzenie, opadajacy ton
  laser_pickup    gold laser crystal: charging rise and bright chord
                  / zloty krysztal lasera: ladowanie i jasny akord
  laser_fire      the car fires its laser: rising zap and whoosh
                  / auto strzela laserem: wznoszacy zap i swist
  dolphin_hurt    first hit on the dolphin: impact and a pained chirp
                  / pierwsze trafienie delfina: uderzenie i bolesny pisk
  dolphin_down    the dolphin is shot down: explosion, F major chord, falling chirp
                  / delfin zestrzelony: wybuch, akord F-dur, opadajacy gwizd
  dolphin_gone    the dolphin escapes: receding laugh-like chirps
                  / delfin odplywa: oddalajacy sie, smiejacy swiergot
  hum_1..3        seamless 2.0 s engine loops for cruise, fast and turbo
                  / petle silnika 2,0 s bez szwu: jazda, szybko, turbo
Music is made by make_music.py / muzyke robi make_music.py.
"""
import array
import math
import os
import random
import sys
import wave

RATE = 44100
PEAK = 0.32             # moderate level / umiarkowana glosnosc
PEAK_LOST = 0.2         # losing the combo is quieter / utrata combo jest cichsza
PEAK_ORB = 0.13         # several per second, so quiet / kilka na sekunde, wiec cicho
PEAK_HUM = 0.14         # continuous engine loop, low / ciagla petla silnika, cicho
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'audio')

ROOT = 349.23           # Hz (F4), well below the harsh range / bez piskow
PICKUP_STEPS = [0, 2, 4, 7, 9, 12, 14, 16]      # major pentatonic / pentatonika
ARPEGGIO = [(0.0, 0, .8), (.045, 7, .8), (.09, 12, 1.0)]    # start s, semitones, gain
SPARKLES = [.50, .535, .57, .605, .64, .675]    # s, landing times in main.py
PENTATONIC = [0, 2, 4, 7, 9]
ORB_NOTES = (12, 14, 16, 19, 21, 24, 26, 28)    # F5 .. A6, a rising run / bieg w gore
TAU = 2 * math.pi

# Engine loops / petle silnika: integer Hz, so every oscillator ends a whole
# number of cycles in HUM_SECONDS / calkowite Hz, wiec petla nie ma szwu.
HUM_SECONDS = 2.0
HUM_BASE = (73, 110, 147)       # about D2, A2, D3 (fits D minor / pasuje do d-moll)
HUM_BLADES = (6, 9, 13)         # turbine whirr, Hz / furkot turbiny
HUM_WIND = (420, 760, 1250)     # wind band centre, Hz / srodek pasma wiatru
HUM_WIND_GAIN = (.35, .5, .7)


def hz(semitones):
    return ROOT * 2 ** (semitones / 12.0)


class Track(object):
    """Stereo buffer / Bufor stereo."""

    def __init__(self, seconds):
        self.n = int(RATE * seconds)
        self.left = [0.0] * self.n
        self.right = [0.0] * self.n

    def add(self, samples, start=0.0, gain=1.0, pan=0.0, pan_to=None):
        # Equal-power panning, pan -1 left .. 1 right; pan_to moves it.
        offset = int(RATE * start)
        count = min(len(samples), self.n - offset)
        if pan_to is None:
            a = (pan + 1.0) * math.pi / 4
            gl, gr = gain * math.cos(a), gain * math.sin(a)
            for i in range(count):
                self.left[offset + i] += samples[i] * gl
                self.right[offset + i] += samples[i] * gr
            return
        span = float(max(1, len(samples) - 1))
        for i in range(count):
            a = (pan + (pan_to - pan) * i / span + 1.0) * math.pi / 4
            self.left[offset + i] += samples[i] * gain * math.cos(a)
            self.right[offset + i] += samples[i] * gain * math.sin(a)


# --- building blocks / klocki --------------------------------------------

def bell(freq, seconds, decay, bright=1.6, detune=0.0):
    """Warm FM bell: the overtones die away faster than the note."""
    f = freq * 2 ** (detune / 1200.0)
    out = []
    for i in range(int(RATE * seconds)):
        t = i / float(RATE)
        index = bright * math.exp(-t / (decay * .35))
        value = math.sin(TAU * f * t + index * math.sin(TAU * 2 * f * t))
        out.append(value * math.exp(-t / decay) * min(1.0, t / .003))
    return out


def thump(high, low, decay):
    out, phase = [], 0.0
    for i in range(int(RATE * decay * 5)):
        t = i / float(RATE)
        phase += TAU * (low + (high - low) * math.exp(-t / .025)) / RATE
        out.append(math.sin(phase) * math.exp(-t / decay) * min(1.0, t / .002))
    return out


def tick(rng, seconds=.012):
    out, last = [], 0.0
    for i in range(int(RATE * seconds)):
        value = rng.uniform(-1, 1)
        out.append((value - last) * .5 * math.exp(-i / (RATE * .0025)))
        last = value
    return out


def whoosh(rng, seconds, low, high):
    """Noise through a rising band-pass filter (state variable filter)."""
    out, lp, bp, n = [], 0.0, 0.0, int(RATE * seconds)
    for i in range(n):
        t = i / float(n)
        f = 2 * math.sin(math.pi * low * (high / low) ** t / RATE)
        lp += f * bp
        bp += f * (rng.uniform(-1, 1) - lp - .5 * bp)
        out.append(bp * math.sin(math.pi * t ** .7) ** 2)
    return out


def noise_burst(rng, seconds, high, low, decay):
    """Low-passed noise that gets darker: an explosion / wybuch."""
    out, a, b = [], 0.0, 0.0
    for i in range(int(RATE * seconds)):
        t = i / float(RATE)
        g = 1.0 - math.exp(-TAU * (low + (high - low) * math.exp(-t / (decay * .5))) / RATE)
        a += g * (rng.uniform(-1, 1) - a)
        b += g * (a - b)
        out.append(b * math.exp(-t / decay) * min(1.0, t / .002))
    return out


def unit(samples):
    """Scale to peak 1, so layer gains mean something / normalizacja warstwy."""
    top = max(abs(v) for v in samples) or 1.0
    return [v / top for v in samples]


def contour(points, seconds, smooth=True):
    """Per-sample curve through (time s, value) points, interpolated in log
    scale (exponential glides); smooth=True eases each segment.
    Krzywa (czas, wartosc) probka po probce, interpolacja logarytmiczna."""
    n, out, j, last = int(RATE * seconds), [], 0, len(points) - 2
    for i in range(n):
        t = i / float(RATE)
        while j < last and t >= points[j + 1][0]:
            j += 1
        (t0, v0), (t1, v1) = points[j], points[j + 1]
        x = min(1.0, max(0.0, (t - t0) / (t1 - t0))) if t1 > t0 else 1.0
        if smooth:
            x = x * x * (3 - 2 * x)
        out.append(v0 * (v1 / v0) ** x)
    return out


def wobble(freqs, rate, depth, rate_to=None):
    """Vibrato, optionally speeding up / wibrato, moze przyspieszac."""
    phase, n, out = 0.0, float(len(freqs)), []
    for i, f in enumerate(freqs):
        phase += (rate if rate_to is None else rate + (rate_to - rate) * i / n) / RATE
        out.append(f * (1.0 + depth * math.sin(TAU * phase)))
    return out


def tone(freqs, fm=0.0, ratio=1.0, harm=0.0, fm_decay=None):
    """Sine that follows a pitch curve; optional FM and 2nd harmonic.
    Sinus podazajacy za krzywa wysokosci; opcjonalnie FM i 2. harmoniczna."""
    out, p, m = [], 0.0, 0.0
    for i, f in enumerate(freqs):
        p += f / RATE
        m += ratio * f / RATE
        if p >= 1.0:
            p -= 1.0
        if m >= 1.0:
            m -= math.floor(m)
        index = fm * math.exp(-i / (RATE * fm_decay)) if fm_decay else fm
        value = math.sin(TAU * p + index * math.sin(TAU * m))
        if harm:
            value += harm * math.sin(2 * TAU * p)
        out.append(value)
    return out


def shape(samples, attack=.005, decay=None, release=.02, curve=1.0):
    """Envelope: attack, optional exponential decay, linear release.
    Obwiednia: narastanie, opcjonalne zanikanie, wyciszenie na koncu."""
    n = len(samples)
    a, r = max(1.0, RATE * attack), max(1.0, RATE * release)
    out = []
    for i, v in enumerate(samples):
        e = min(1.0, i / a) ** curve * min(1.0, (n - i) / r)
        if decay:
            e *= math.exp(-i / (RATE * decay))
        out.append(v * e)
    return out


def tremolo(samples, rate, rate_to, depth):
    phase, n, out = 0.0, float(len(samples)), []
    for i, v in enumerate(samples):
        phase += (rate + (rate_to - rate) * i / n) / RATE
        out.append(v * (1.0 - depth * (.5 + .5 * math.sin(TAU * phase))))
    return out


def saws(freqs, cents, seed):
    """Detuned band-limited (PolyBLEP) saws on one pitch curve.
    Rozstrojone pily bez aliasingu (PolyBLEP) na jednej krzywej wysokosci."""
    rng = random.Random(seed)
    n, k = len(freqs), 1.0 / len(cents)
    out = [0.0] * n
    for c in cents:
        ratio, phase = 2 ** (c / 1200.0), rng.random()
        for i in range(n):
            dt = freqs[i] * ratio / RATE
            phase += dt
            if phase >= 1.0:
                phase -= 1.0
            v = 2.0 * phase - 1.0
            if phase < dt:
                x = phase / dt
                v -= x + x - x * x - 1.0
            elif phase > 1.0 - dt:
                x = (phase - 1.0) / dt
                v -= x * x + x + x + 1.0
            out[i] += v * k
    return out


def svf(samples, cutoff, damp=1.0, band=False):
    """State variable filter; cutoff is a number or a per-sample list.
    Filtr zmiennych stanu; czestotliwosc stala albo lista na probke."""
    lp, bp, out = 0.0, 0.0, []
    table = isinstance(cutoff, list)
    f = 0.0 if table else 2 * math.sin(math.pi * min(cutoff, 7000.0) / RATE)
    for i, x in enumerate(samples):
        if table:
            f = 2 * math.sin(math.pi * min(cutoff[i], 7000.0) / RATE)
        lp += f * bp
        bp += f * (x - lp - damp * bp)
        out.append(bp if band else lp)
    return out


def soften(samples, cutoff):
    """Two gentle one-pole low-passes / lagodny filtr dolnoprzepustowy."""
    g = 1.0 - math.exp(-TAU * cutoff / RATE)
    a, b, out = 0.0, 0.0, []
    for x in samples:
        a += g * (x - a)
        b += g * (a - b)
        out.append(b)
    return out


def band_noise(rng, centers, damp=.6):
    return svf([rng.uniform(-1, 1) for _ in centers], list(centers), damp, True)


def grain(rng, seconds, center, decay, damp=.4):
    """Short ringing noise grain, a piece of metal crunch / ziarno zgrzytu."""
    n = int(RATE * seconds)
    sig = svf([rng.uniform(-1, 1) for _ in range(n)], center, damp, True)
    return [v * math.exp(-i / (RATE * decay)) * min(1.0, i / 44.0) for i, v in enumerate(sig)]


def pad(notes, seconds, cutoffs, cents, seed, glide=None):
    """Supersaw chord through a moving low-pass / akord pil z filtrem."""
    n = int(RATE * seconds)
    mix = [0.0] * n
    for k, note in enumerate(notes):
        f = hz(note)
        freqs = [f * g for g in glide] if glide else [f] * n
        for i, v in enumerate(saws(freqs, cents, seed + k)):
            mix[i] += v
    return svf(mix, cutoffs, 1.1)


def stutter(rng, n, duty=.7, floor=.1):
    """Random on/off gate with soft edges / losowa bramka bez trzaskow."""
    out, g, on, left = [], 0.0, True, 0
    for _ in range(n):
        if left <= 0:
            on = rng.random() < duty
            left = int(RATE * rng.uniform(.018, .05))
        left -= 1
        g += ((1.0 if on else floor) - g) * .03
        out.append(g)
    return out


def crush(samples, rng, bits=4, holds=(1, 2, 3, 5, 8, 12), segment=.025):
    """Sample-and-hold plus bit crush, hold length jumps around.
    Probkowanie z podtrzymaniem i redukcja bitow, dlugosc skacze losowo."""
    step, seg = 2.0 / 2 ** bits, int(RATE * segment)
    out, held, left, hold = [], 0.0, 0, 1
    for i, x in enumerate(samples):
        if i % seg == 0:
            hold = rng.choice(holds)
        if left <= 0:
            held, left = round(x / step) * step, hold
        left -= 1
        out.append(held)
    return out


def crackle(rng, seconds, density, density_to, center):
    """Sparse ringing sparks, fewer and fewer / rzadkie iskry."""
    n = int(RATE * seconds)
    pulses = []
    for i in range(n):
        rate = density * (density_to / float(density)) ** (i / float(n))
        pulses.append(rng.uniform(-1, 1) if rng.random() < rate / RATE else 0.0)
    return svf(pulses, center, .3, True)


def arc(rng, seconds, freq, decay):
    """Buzzing electric arc, randomly gated / brzeczacy luk elektryczny."""
    n = int(RATE * seconds)
    buzz = saws([freq] * n, (-7, 7), rng.randint(0, 999))
    gate = stutter(rng, n, .6, .02)
    out = [v * g * math.exp(-i / (RATE * decay)) for i, (v, g) in enumerate(zip(buzz, gate))]
    return soften(out, 2400)


def chirp(points, seconds, vibrato=(0.0, 0.0), fm=.28, harm=.06):
    """Dolphin whistle: a fast pitch sweep with a soft synth edge.
    Gwizd delfina: szybki przebieg wysokosci z lekko syntetyczna barwa."""
    freqs = contour(points, seconds)
    if vibrato[1]:
        freqs = wobble(freqs, vibrato[0], vibrato[1])
    return shape(tone(freqs, fm, 1.0, harm), .012, None, .04)


def ping(freq, decay):
    """Sonar ping: clean sine, tiny pitch drop, long ring / ping sonaru."""
    n = int(RATE * decay * 5)
    freqs = [freq * (1.0 + .03 * math.exp(-i / (RATE * .012))) for i in range(n)]
    return shape(tone(freqs, .6, 2.0, 0.0, .03), .002, decay, .01)


def click_train(rng, seconds, rate, rate_to, center=1400.0):
    """Echolocation clicks speeding up into a buzz / przyspieszajace klikniecia."""
    n = int(RATE * seconds)
    out = [0.0] * n
    click = [math.sin(TAU * center * i / RATE) * math.exp(-i / (RATE * .0012))
             for i in range(int(RATE * .007))]
    t = 0.0
    while t < seconds:
        x = t / seconds
        start, g = int(t * RATE), (.4 + .6 * x) * rng.uniform(.75, 1.0)
        for i, v in enumerate(click[:n - start]):
            out[start + i] += v * g
        t += 1.0 / (rate * (rate_to / float(rate)) ** x)
    return out


def echoes(track, samples, start, gain, delay, repeats, feedback, pan=.6):
    """Ping-pong echoes, each one darker / echo odbijane miedzy kanalami."""
    sig = samples
    for k in range(repeats + 1):
        side = 0.0 if k == 0 else (pan if k % 2 else -pan)
        track.add(sig, start + k * delay, gain * feedback ** k, side)
        sig = soften(sig, 2600)


def comb(samples, delay, feedback, damp):
    buf, out, store, p = [0.0] * delay, [], 0.0, 0
    for x in samples:
        y = buf[p]
        store = y * (1 - damp) + store * damp
        buf[p] = x + store * feedback
        p = (p + 1) % delay
        out.append(y)
    return out


def allpass(samples, delay, gain=.5):
    buf, out, p = [0.0] * delay, [], 0
    for x in samples:
        y = buf[p]
        buf[p] = x + y * gain
        out.append(y - x * gain)
        p = (p + 1) % delay
    return out


def room(samples, spread):
    total = [0.0] * len(samples)
    for delay in (1116, 1277, 1422, 1557):
        for i, v in enumerate(comb(samples, delay + spread, .74, .35)):
            total[i] += v * .25
    return allpass(allpass(total, 556 + spread), 225 + spread)


def hall(samples, spread):
    """Bigger, longer reverb for the sky / wiekszy poglos dla nieba."""
    total = [0.0] * len(samples)
    for delay in (1116, 1188, 1277, 1356, 1422, 1491):
        for i, v in enumerate(comb(samples, delay + spread, .84, .3)):
            total[i] += v / 6.0
    return allpass(allpass(allpass(total, 556 + spread), 441 + spread), 225 + spread)


def finish(track, wet, fade, space=room, level=None):
    """Reverb, gentle saturation and fade-out / poglos, nasycenie, wyciszenie.
    level scales the dry mix first, so the saturation stays mild."""
    if level:
        top = max(max(abs(v) for v in track.left), max(abs(v) for v in track.right)) or 1.0
        track.left = [v * level / top for v in track.left]
        track.right = [v * level / top for v in track.right]
    sides = []
    for dry, spread in ((track.left, 0), (track.right, 23)):
        tail = space(dry, spread)
        mixed = [math.tanh(1.2 * (d + wet * w)) for d, w in zip(dry, tail)]
        n, f = len(mixed), int(RATE * fade)
        for i in range(f):
            mixed[n - f + i] *= (1.0 - i / float(f)) ** 2
        sides.append(mixed)
    return sides


def write(name, sides, peak=PEAK):
    top = max(max(abs(v) for v in side) for side in sides) or 1.0
    data = array.array('h')
    for l, r in zip(*sides):
        data.append(int(l / top * peak * 32767))
        data.append(int(r / top * peak * 32767))
    if sys.byteorder == 'big':
        data.byteswap()
    path = os.path.join(OUT_DIR, name)
    out = wave.open(path, 'wb')
    try:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(data.tobytes())
    finally:
        out.close()
    print('wrote', os.path.normpath(path), '%.2f s' % (len(sides[0]) / float(RATE)))


# --- rewards / nagrody -----------------------------------------------------

def pickup(level):
    rng = random.Random(level)
    step = PICKUP_STEPS[level - 1]
    track = Track(1.05)
    track.add(thump(150, 62, .075), 0.0, .75)
    # Tuned body two octaves down: weight in the key / niski ton w tonacji.
    track.add(shape(tone([hz(step - 24)] * int(RATE * .4)), .002, .07, .02), 0.0, .3)
    track.add(tick(rng), 0.0, .4)
    for start, up, gain in ARPEGGIO:
        for cents, pan in ((-6, -.45), (6, .45)):
            track.add(bell(hz(step + up), .6, .17, 2.4, cents), start, .34 * gain, pan)
        track.add(bell(hz(min(step + up + 12, 32)), .4, .10, .9), start + .012, .13 * gain, -.5 + 8 * start)
    # Soft octave and fifth below make it a chord, not a beep / akord zamiast pisku.
    track.add(bell(hz(step - 12), .8, .3, .6), 0.0, .22, -.2)
    track.add(bell(hz(step - 5), .8, .3, .6), 0.0, .16, .2)
    track.add(whoosh(rng, .42, 350, 2600), .02, .20 + .02 * level)
    for i, at in enumerate(SPARKLES):
        note = PENTATONIC[(i * 2 + level) % 5] + 24 + (12 if i > 3 else 0)
        track.add(bell(hz(min(note, 36)), .18, .05, .5), at, .15, -.6)
    return finish(track, .5, .25)


def milestone(size):
    """Every 5th combo: a wide rising major-ninth chord / szeroki akord."""
    rng = random.Random(100 + size)
    # Chord tones in F major, so they fit the music / akordy w tonacji muzyki.
    chord = ((0, 4, 7, 11, 14, 19, 24), (5, 9, 12, 16, 19, 24, 26), (7, 11, 14, 19, 21, 24, 28))[size - 1]
    base = chord[0]
    track = Track(1.75)
    track.add(thump(190, 48, .12), 0.0, .95)
    track.add(shape(tone([hz(base - 24)] * int(RATE * .8)), .002, .15, .05), 0.0, .35)
    track.add(tick(rng), 0.0, .25)
    for i, note in enumerate(chord):
        for cents, pan in ((-7, -.7), (7, .7)):
            track.add(bell(hz(note), 1.0, .30, 2.4, cents), .042 * i, .24, pan)
    for note, pan in ((base - 12, 0.0), (chord[2] - 12, -.4), (chord[1], .4), (chord[3], 0.0)):
        track.add(bell(hz(note), 1.5, .6, .5), 0.0, .17, pan)
    track.add(whoosh(rng, .7, 250, 3200), .02, .36)
    for i in range(10):
        note = PENTATONIC[(i + size) % 5] + (24 if i < 5 else 36)
        track.add(bell(hz(min(note, 38)), .2, .06, .5), .50 + .035 * i, .14, -.6 + .05 * i)
    return finish(track, .6, .5)


def combo_lost():
    """Tape stop: a soft chord slows down / zatrzymana tasma."""
    seconds, n = .75, int(RATE * .75)
    track = Track(.95)
    for up, pan in ((0, -.3), (3, .3), (7, 0.0), (10, .2)):
        phase, low, out = 0.0, 0.0, []
        for i in range(n):
            t = i / float(n)
            phase += hz(up) * (1.0 - .72 * t ** 1.4) / RATE
            # Triangle wave through a closing low-pass / trojkat i filtr dolnoprzepustowy.
            value = 4 * abs(phase % 1.0 - .5) - 1
            low += (value - low) * (.30 * (1 - t) ** 2 + .02)
            out.append(low * min(1.0, i / (RATE * .008)) * (1 - t) ** 1.2)
        track.add(out, 0.0, .3, pan)
    return finish(track, .35, .2)


def orb(index):
    """Tiny pluck; eight in a row climb the pentatonic / osiem w gore."""
    track = Track(.22)
    note = ORB_NOTES[index - 1]
    # Upper layer stays below ~2.7 kHz / gorna warstwa bez piskow.
    upper = note + 12 if note + 12 <= 33 else note + 7
    track.add(bell(hz(note), .2, .05, 1.1), 0.0, .5, -.25 + .1 * index)
    track.add(bell(hz(upper), .12, .025, .6), 0.0, .2, .2)
    return finish(track, .15, .06)


def turbo():
    """Nitro burst: impact, spool-up, bright F major chord, long whoosh.
    Start turbo: uderzenie, rozkrecanie, jasny akord F-dur, dlugi swist."""
    rng = random.Random(77)
    track = Track(2.0)
    track.add(thump(210, 38, .22), 0.0, 1.0)
    track.add(thump(120, 44, .4), 0.0, .25)
    track.add(unit(noise_burst(rng, .9, 5000, 300, .22)), 0.0, .5)
    track.add(tick(rng, .015), 0.0, .5)
    # Spool-up: saws glide F2 -> F4 and the filter opens / pily w gore.
    secs = .6
    glide = contour([(0, hz(-24)), (.45, hz(0)), (secs, hz(0))], secs, False)
    riser = svf(saws(glide, (-14, -5, 5, 14), 3), contour([(0, 500), (.45, 4500), (secs, 3000)], secs, False), 1.0)
    track.add(shape(unit(riser), .01, None, .18), 0.0, .32, -.35, .35)
    # Bright chord, filter opens then settles / akord, filtr otwiera sie.
    secs = 1.9
    cut = contour([(0, 500), (.1, 700), (.5, 5200), (1.2, 2600), (secs, 900)], secs)
    for cents, pan, seed in (((-12, -4, 5), -.6, 10), ((-6, 3, 12), .6, 20)):
        chord = pad((-12, -5, 0, 4, 7), secs, cut, cents, seed)
        track.add(shape(unit(chord), .06, None, .5), .08, .36, pan)
    for i, note in enumerate((-12, -5, 0, 4, 7, 12, 16, 19, 24, 28)):
        for cents, pan in ((-9, -.8), (9, .8)):
            track.add(bell(hz(note), 1.2, .38, 2.8, cents), .035 * i, .14, pan)
    track.add(unit(whoosh(rng, 1.6, 220, 5200)), .04, .48, -.5)
    track.add(unit(whoosh(rng, 1.6, 260, 4600)), .07, .48, .5)
    return finish(track, .55, .55, room, 1.0)


def smash():
    """A car breaks into pieces: boom, crunch, falling glass / rozbite auto."""
    rng = random.Random(88)
    track = Track(1.3)
    track.add(thump(230, 36, .17), 0.0, 1.0)
    track.add(thump(140, 50, .08), .045, .45)
    track.add(unit(noise_burst(rng, .7, 6500, 250, .14)), 0.0, .6)
    track.add(tick(rng, .02), 0.0, .6)
    for i in range(12):
        at = .005 + .2 * rng.random() ** 1.4
        crunch = grain(rng, .06, rng.uniform(450, 2400), rng.uniform(.008, .022), .35)
        track.add(unit(crunch), at, .28 * (1.0 - 2.5 * at), rng.uniform(-.7, .7))
    for i in range(16):
        at = .05 + .6 * rng.random() ** 1.5
        track.add(bell(hz(rng.choice((24, 26, 28, 31, 33, 36))), .2, .045, 1.8),
                  at, .14 * (1.0 - at), rng.uniform(-.9, .9))
    for note, pan in ((0, -.4), (7, .4), (12, 0.0)):
        track.add(bell(hz(note), .9, .25, 2.2), .02, .24, pan)
    return finish(track, .5, .4, room, 1.0)


# --- hits and passes / uderzenia i mijanie ------------------------------------

def crash():
    """Collision outside turbo: dull, heavy, no bright notes / gluche zderzenie."""
    rng = random.Random(99)
    track = Track(.9)
    track.add(thump(150, 34, .15), 0.0, 1.0)
    track.add(thump(105, 36, .09), .075, .5, -.2)
    # Short knock so small speakers hear it too / stuk slyszalny tez w malych glosnikach.
    track.add(thump(320, 110, .04), 0.0, .35)
    track.add(unit(noise_burst(rng, .6, 2400, 150, .12)), 0.0, .75)
    track.add(unit(noise_burst(rng, .8, 700, 70, .28)), .01, .35)
    for i in range(7):
        at = .004 + .12 * rng.random()
        crunch = grain(rng, .05, rng.uniform(220, 750), rng.uniform(.01, .02), .5)
        track.add(unit(crunch), at, .3, rng.uniform(-.5, .5))
    return [soften(side, 2200) for side in finish(track, .3, .3, room, .9)]


def near():
    """Air rushing past with a Doppler pitch drop / swist z efektem Dopplera."""
    rng = random.Random(55)
    seconds, closest = .55, .16
    speed, side, sound = 70.0, 2.5, 343.0       # m/s, m, m/s
    n = int(RATE * seconds)
    shift, level = [], []
    for i in range(n):
        x = speed * (i / float(RATE) - closest)
        dist = math.sqrt(x * x + side * side)
        shift.append(1.0 / (1.0 + speed * x / dist / sound))
        level.append((side / dist) ** .8 * min(1.0, i / (RATE * .03)))
    track = Track(seconds)
    for center, damp, pan in ((1100, .7, -.45), (1400, .8, .45)):
        air = band_noise(rng, [center * s ** 1.5 for s in shift], damp)
        track.add(unit([a * g for a, g in zip(air, level)]), 0.0, .8, pan)
    body = tone([hz(-8) * s for s in shift], .7, 1.0)
    track.add(unit([b * g for b, g in zip(body, level)]), 0.0, .28)
    track.add(bell(hz(19), .3, .08, .8), closest - .02, .16)
    track.add(bell(hz(24), .3, .08, .8), closest + .04, .12)
    return finish(track, .3, .12, room, .85)


# --- dolphin / delfin -----------------------------------------------------------

def dolphin_in():
    """Sonar ping, rising D minor swell and chirps / ping, narastanie, swiergot."""
    rng = random.Random(201)
    track = Track(2.0)
    echoes(track, ping(hz(21), .3), 0.0, .5, .27, 3, .5)
    track.add(thump(120, 40, .12), 0.0, .45)
    secs = 1.85
    glide = contour([(0, 2 ** (-2 / 12.0)), (1.1, 1.0), (secs, 1.0)], secs)
    cut = contour([(0, 250), (1.15, 3200), (secs, 1200)], secs)
    for cents, pan, seed in (((-11, -3, 6), -.65, 30), ((-6, 2, 11), .65, 40)):
        swell = pad((-15, -8, -3, 0, 4), secs, cut, cents, seed, glide)
        track.add(shape(unit(swell), 1.15, None, .5, 2.0), .1, .42, pan)
    track.add(shape(tone([hz(-27)] * int(RATE * 1.8)), .6, None, .5), .1, .25)
    track.add(unit(whoosh(rng, 1.2, 200, 2400)), .1, .12)
    track.add(chirp([(0, 900), (.16, 2100)], .19), .55, .32, -.5)
    track.add(chirp([(0, 1800), (.1, 1150), (.24, 2300)], .26), .85, .3, .25)
    track.add(chirp([(0, 1250), (.12, 2400), (.3, 1500)], .32, (11.0, .025)), 1.2, .32, .6)
    return finish(track, .85, .45, hall, .85)


def dolphin_charge():
    """Rising whine and clicks before a shot / narastajacy gwizd przed strzalem."""
    rng = random.Random(202)
    secs = .6
    track = Track(secs)
    freqs = wobble(contour([(0, 620), (.42, 1400), (secs, 2050)], secs, False), 6.0, .02, 19.0)
    whine = tone(freqs, .3, 1.0, .05)
    n = float(len(whine))
    whine = [v * (.15 + .85 * (i / n) ** 1.6) * min(1.0, (n - i) / (RATE * .015))
             for i, v in enumerate(whine)]
    track.add(whine, 0.0, .5)
    track.add(unit(click_train(rng, secs, 14, 85, 1400)), 0.0, .28, .2)
    glide = contour([(0, hz(-27)), (secs, hz(-15))], secs, False)
    buzz = svf(saws(glide, (-9, 0, 9), 5), contour([(0, 300), (secs, 2200)], secs, False), .8)
    track.add(shape(unit(buzz), .45, None, .015, 1.5), 0.0, .35)
    return finish(track, .4, .03, hall, .8)


def dolphin_shot():
    """Falling sonic laser with a ping / opadajacy laser dzwiekowy z pingiem."""
    track = Track(.5)
    freqs = [260 + 1950 * math.exp(-i / (RATE * .055)) for i in range(int(RATE * .36))]
    pew = soften(shape(tone(freqs, 1.6, .5, 0.0, .08), .002, .11, .03), 4200)
    track.add(pew, 0.0, .6, -.2)
    track.add(pew, .018, .4, .45)
    track.add(ping(hz(21), .07), 0.0, .3)
    track.add(thump(170, 60, .045), 0.0, .45)
    return finish(track, .6, .1, hall, .85)


def hazard_land():
    """A shot hits the road: thump and electric crackle / uderzenie i iskry."""
    rng = random.Random(204)
    track = Track(.6)
    track.add(thump(135, 40, .09), 0.0, .8)
    track.add(unit(noise_burst(rng, .3, 2800, 200, .05)), 0.0, .45)
    zap = tone(contour([(0, 1600), (.07, 300)], .08, False), 1.2, .5)
    track.add(shape(zap, .002, .03, .01), 0.0, .25)
    track.add(unit(crackle(rng, .5, 1200, 40, 2100)), .005, .55, -.35)
    track.add(unit(crackle(rng, .5, 1100, 35, 1700)), .012, .55, .35)
    track.add(unit(arc(rng, .42, 110, .16)), .01, .35, .1)
    return finish(track, .35, .12, room, .85)


def zapped():
    """Player hit: glitchy buzz, thump, falling tone / gracz trafiony."""
    rng = random.Random(205)
    track = Track(.8)
    track.add(thump(140, 36, .12), 0.0, .8)
    secs = .7
    n = int(RATE * secs)
    glide = contour([(0, 220.0), (secs, 104.0)], secs, False)
    raw = [a + .6 * b for a, b in zip(saws(glide, (-8, 8), 7), saws([f * 1.5 for f in glide], (0,), 8))]
    buzz = soften(crush(unit(raw), rng), 2800)
    gate = stutter(rng, n)
    buzz = [v * g * math.exp(-i / (RATE * .28)) * min(1.0, i / 88.0)
            for i, (v, g) in enumerate(zip(buzz, gate))]
    track.add(unit(buzz), 0.0, .55, -.2, .2)
    fall = contour([(0, hz(19)), (.62, hz(-24))], .65, False)
    track.add(shape(tone(wobble(fall, 14.0, .015), .5, 1.0), .004, .3, .1), .02, .45)
    return finish(track, .3, .15, room, .9)


def laser_pickup():
    """Gold crystal: charging rise, then a bright F major chord.
    Zloty krysztal: ladowanie, potem jasny akord F-dur."""
    rng = random.Random(206)
    track = Track(.9)
    track.add(tick(rng), 0.0, .35)
    track.add(thump(160, 60, .06), 0.0, .4)
    secs = .24
    glide = contour([(0, hz(-12)), (secs, hz(12))], secs, False)
    rise = svf(saws(glide, (-8, 8), 9), contour([(0, 600), (secs, 5000)], secs, False), .9)
    track.add(tremolo(shape(unit(rise), .18, None, .03, 1.5), 14.0, 34.0, .5), 0.0, .85)
    track.add(unit(whoosh(rng, .3, 400, 3800)), 0.0, .35)
    at = .2
    track.add(thump(190, 50, .1), at, .8)
    for i, note in enumerate((0, 4, 7, 12, 14, 16)):
        for cents, pan in ((-7, -.6), (7, .6)):
            track.add(bell(hz(note), .65, .22, 2.4, cents), at + .022 * i, .2, pan)
    secs = .6
    cut = contour([(0, 5200), (secs, 700)], secs, False)
    for cents, pan, seed in (((-10, 2), -.5, 50), ((-3, 10), .5, 60)):
        track.add(shape(unit(pad((-12, -5, 0, 4), secs, cut, cents, seed)), .004, .22, .1), at, .3, pan)
    for i, note in enumerate((24, 28, 31)):
        track.add(bell(hz(note), .2, .05, .6), at + .2 + .05 * i, .12, .5 - .4 * i)
    return finish(track, .4, .25, hall, .9)


def laser_fire():
    """The car fires: rising FM zap, saws, whoosh / auto strzela laserem."""
    rng = random.Random(207)
    track = Track(.7)
    track.add(thump(210, 42, .12), 0.0, .75)
    track.add(tick(rng, .015), 0.0, .4)
    secs = .55
    glide = contour([(0, 190.0), (.16, 1500.0), (secs, 1250.0)], secs, False)
    zap = soften(shape(tone(glide, 2.2, 2.0, 0.0, .25), .003, .2, .06), 4500)
    track.add(zap, 0.0, .55, -.15)
    low = svf(saws([f * .5 for f in glide], (-12, 0, 12), 11),
              contour([(0, 900), (.16, 4000), (secs, 1500)], secs, False), .9)
    track.add(shape(unit(low), .003, .22, .06), 0.0, .38, .15)
    track.add(unit(whoosh(rng, .6, 300, 4500)), .02, .42, -.4)
    track.add(unit(whoosh(rng, .6, 360, 4000)), .04, .42, .4)
    return finish(track, .45, .15, hall, .95)


def dolphin_hurt():
    """Impact and a pained, wobbly chirp / uderzenie i bolesny pisk."""
    rng = random.Random(208)
    track = Track(.9)
    track.add(thump(220, 44, .1), 0.0, 1.0)
    track.add(unit(noise_burst(rng, .35, 5500, 300, .07)), 0.0, .55)
    track.add(tick(rng, .015), 0.0, .4)
    clang = shape(tone([hz(12)] * int(RATE * .5), 2.5, 1.41, 0.0, .06), .002, .13, .05)
    track.add(clang, 0.0, .3, .2)
    yelp = chirp([(0, 1300), (.07, 2500), (.26, 1650), (.46, 850)], .48, (9.0, .045))
    track.add(yelp, .05, .55, .15, -.25)
    track.add(chirp([(0, 1750), (.16, 1000)], .18, (12.0, .03)), .5, .3, -.3)
    return finish(track, .7, .3, hall, .9)


def dolphin_down():
    """Explosion, triumphant F major chord, falling chirp.
    Wybuch, triumfalny akord F-dur, opadajacy gwizd."""
    rng = random.Random(209)
    track = Track(2.2)
    track.add(thump(200, 30, .3), 0.0, 1.0)
    track.add(unit(noise_burst(rng, 1.6, 6000, 120, .45)), 0.0, .7)
    track.add(tick(rng, .02), 0.0, .5)
    for at, high, pan in ((.16, 150, -.5), (.34, 130, .5)):
        track.add(thump(high, 34, .14), at, .5, pan)
        track.add(unit(noise_burst(rng, .8, 2800, 150, .2)), at, .3, pan)
    track.add(unit(crackle(rng, 1.2, 250, 8, 2600)), .05, .22, -.2, .4)
    at = .14
    for i, note in enumerate((-12, -5, 0, 4, 7, 12, 16)):
        for cents, pan in ((-8, -.7), (8, .7)):
            track.add(bell(hz(note), 1.4, .45, 2.4, cents), at + .045 * i, .16, pan)
    secs = 1.9
    cut = contour([(0, 600), (.35, 4800), (1.2, 2600), (secs, 900)], secs)
    for cents, pan, seed in (((-12, -4, 5), -.65, 70), ((-6, 3, 12), .65, 80)):
        chord = pad((-24, -12, -5, 0, 4, 7), secs, cut, cents, seed)
        track.add(shape(unit(chord), .03, None, .7), at, .3, pan)
    fall = chirp([(0, 2200), (.15, 2400), (1.0, 520)], 1.05, (7.0, .035))
    track.add(fall, .3, .38, -.1, .6)
    for i in range(8):
        note = PENTATONIC[i % 5] + 24 + (12 if i > 4 else 0)
        track.add(bell(hz(min(note, 36)), .25, .07, .5), .9 + .045 * i, .1, -.6 + .15 * i)
    return finish(track, .6, .6, hall, 1.0)


def dolphin_gone():
    """Laugh-like chirps swimming away, filter closes / delfin odplywa."""
    rng = random.Random(210)
    secs = 1.4
    track = Track(secs)
    for k in range(6):
        b = 1850 * .9 ** k
        track.add(chirp([(0, b), (.045, b * 1.35), (.1, b * .85)], .11), .02 + .125 * k,
                  .36 * .82 ** k, .1 * k)
    track.add(chirp([(0, 1500), (.1, 1700), (.6, 650)], .62, (6.0, .03)), .78, .28, .55)
    track.add(unit(band_noise(rng, contour([(0, 2200), (1.2, 300)], 1.2), .9)), .1, .1, .4, .8)
    cut = contour([(0, 6000), (secs, 450)], secs, False)
    track.left = svf(track.left, cut, 1.4)
    track.right = svf(track.right, cut, 1.4)
    return finish(track, .85, .35, hall, .8)


# --- engine loops / petle silnika -------------------------------------------------

def loop_noise(rng, n, center, damp, band=True):
    """Filtered noise that wraps without a click: the end is crossfaded into
    the start / szum filtrowany, koniec przenikany w poczatek, bez trzasku."""
    fade, warm = int(RATE * .35), 4000
    f = 2 * math.sin(math.pi * center / RATE)
    lp, bp, y = 0.0, 0.0, []
    for _ in range(warm + n + fade):
        lp += f * bp
        bp += f * (rng.uniform(-1, 1) - lp - damp * bp)
        y.append(bp if band else lp)
    y = y[warm:]
    out = y[:n]
    for i in range(fade):
        w = .5 * math.pi * i / fade
        out[i] = y[i] * math.sin(w) + y[n + i] * math.cos(w)
    return out


def hum(level):
    """Electric motor and turbine whine plus wind, loops every 2.0 s.
    Silnik elektryczny, turbina i wiatr; petla co 2,0 s."""
    n = int(RATE * HUM_SECONDS)
    base, blade = HUM_BASE[level - 1], HUM_BLADES[level - 1]
    wind_hz, wind_gain = HUM_WIND[level - 1], HUM_WIND_GAIN[level - 1]
    sides = []
    for side in (0, 1):
        rng = random.Random(300 + 10 * level + side)
        wind = unit(loop_noise(rng, n, wind_hz + 60 * side, .9))
        road = unit(loop_noise(rng, n, 140, 1.2, False))
        # 1-2 Hz beating between the ears, still whole cycles / dudnienie miedzy uszami.
        b, w = base + side, 6 * base + 2 * side
        hi = int(w * 1.5)
        out = []
        for i in range(n):
            t = i / float(RATE)
            body = .3 * math.sin(TAU * b * t) + .15 * math.sin(TAU * 2 * b * t) + .06 * math.sin(TAU * 3 * b * t)
            whirr = 1.0 + .3 * math.sin(TAU * blade * t)
            motor = (.26 * math.sin(TAU * w * t + .6 * math.sin(TAU * b * t)) + .06 * math.sin(TAU * hi * t)) * whirr
            breath = 1.0 + .08 * math.sin(TAU * .5 * t)
            out.append(math.tanh(.8 * ((body + motor) * breath + wind_gain * wind[i] + .3 * road[i])))
        sides.append(out)
    return sides


JOBS = [('pickup_%d' % k, pickup, (k,), PEAK) for k in range(1, len(PICKUP_STEPS) + 1)]
JOBS += [('milestone_%d' % k, milestone, (k,), PEAK) for k in (1, 2, 3)]
JOBS += [('combo_lost', combo_lost, (), PEAK_LOST)]
JOBS += [('orb_%d' % k, orb, (k,), PEAK_ORB) for k in range(1, len(ORB_NOTES) + 1)]
JOBS += [
    ('turbo', turbo, (), PEAK),
    ('smash', smash, (), PEAK),
    ('crash', crash, (), .26),
    ('near', near, (), .2),
    ('dolphin_in', dolphin_in, (), .30),
    ('dolphin_charge', dolphin_charge, (), .2),
    ('dolphin_shot', dolphin_shot, (), .24),
    ('hazard_land', hazard_land, (), .22),
    ('zapped', zapped, (), .28),
    ('laser_pickup', laser_pickup, (), .30),
    ('laser_fire', laser_fire, (), PEAK),
    ('dolphin_hurt', dolphin_hurt, (), .30),
    ('dolphin_down', dolphin_down, (), PEAK),
    ('dolphin_gone', dolphin_gone, (), .22),
]
JOBS += [('hum_%d' % k, hum, (k,), PEAK_HUM) for k in (1, 2, 3)]


if __name__ == '__main__':
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)
    wanted = set(sys.argv[1:])
    for name, make, args, peak in JOBS:
        if not wanted or name in wanted:
            write(name + '.wav', make(*args), peak)
