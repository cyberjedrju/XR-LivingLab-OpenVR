# -*- coding: utf-8 -*-
# Copyright (c) 2026 s36221-arch
# SPDX-License-Identifier: GPL-3.0-only
# Project: Vaporwave Drive (working title / tytul roboczy)
"""Generate the project's own music / Generuje wlasna muzyke projektu.

Run once with any Python 3 (standard library only): python tools/make_music.py
Writes four loops of exactly the same length to ../assets/audio. main.py
starts them together and only changes their volume. Every note and every drum
is written and synthesized here: no samples, no recordings, no quotes from
other songs. Generated files: CC BY-SA 4.0, s36221-arch (2026).

Hard outrun, 150 BPM, D minor, 16 bars = 25.6 s / 16 taktow, d-moll:
  Dm Dm Bb Bb F F C C | Gm Gm Bb C Dm Dm Bb C
  music_base   kick, rolling octave bass, closed hats, pumping pad
               stopa, toczacy sie bas oktawowy, hi-hat, pompujace tlo
  music_drive  gated snare and clap, open hats, echo arpeggio, tom fills, crash
               werbel z bramkowanym poglosem, klask, arpeggio z echem, przejscia
  music_turbo  lead melody (phrase A and answer B), fast hats, ride, rolls, risers
               melodia (fraza A i odpowiedz B), szybkie hi-haty, werble, szum
  music_boss   danger layer for the dolphin attack: reese bass, sonar, toms
               warstwa zagrozenia (atak delfina): bas reese, sonar, tomy
"""
import math
import random
import time

from make_sounds import RATE, TAU, room, thump, write

BPM = 150
STEP = 4410             # samples per 16th note at 44100 Hz: 60 / 150 / 4 s
BAR = 16                # 16th notes per bar / szesnastki w takcie
BARS = 16
LENGTH = STEP * BAR * BARS      # 1 128 960 samples, the same in every layer
PEAKS = dict(music_base=.22, music_drive=.17, music_turbo=.17, music_boss=.17)
SATURATION = dict(music_base=1.6, music_drive=2.6, music_turbo=1.9, music_boss=1.7)

A4 = 440.0
NAMES = dict(C=-9, D=-7, E=-5, F=-4, G=-2, A=0, B=2)
PROGRESSION = 'Dm Dm Bb Bb F F C C Gm Gm Bb C Dm Dm Bb C'.split()
# Every layer follows the same chords / wszystkie warstwy graja te same akordy:
#        bass root, pad (root + triad), arpeggio, boss ostinato (root, fifth, octave)
CHORDS = {
    'Dm': ('D2', ('D3', 'D4', 'F4', 'A4'), ('D4', 'A4', 'D5', 'F5'), ('D5', 'A5', 'D6')),
    'Bb': ('Bb1', ('Bb2', 'D4', 'F4', 'Bb4'), ('Bb3', 'F4', 'Bb4', 'D5'), ('Bb4', 'F5', 'Bb5')),
    'F': ('F2', ('F3', 'C4', 'F4', 'A4'), ('F4', 'A4', 'C5', 'F5'), ('C5', 'F5', 'C6')),
    'C': ('C2', ('C3', 'C4', 'E4', 'G4'), ('C4', 'G4', 'C5', 'E5'), ('C5', 'G5', 'C6')),
    'Gm': ('G1', ('G2', 'D4', 'G4', 'Bb4'), ('D4', 'G4', 'Bb4', 'D5'), ('D5', 'G5', 'D6')),
}

BASS_ROLL = (0, 0, 12, 0)           # semitones in every beat / polnuty w kazdej cwiercnucie
BASS_TURN = (0, 7, 12, 19)          # last beat before a new chord / przed nowym akordem
BASS_GAIN = (.78, 1.0, .95, .88)
HAT_GAIN = (.10, .16, .26, .16)
ARP = (0, 1, 2, 3, 2, 1, 2, 3, 0, 1, 2, 3, 2, 3, 2, 1)
ARP_ACCENT = (0, 3, 6, 8, 11, 14)  # 3 + 3 + 2 feel / akcenty 3 + 3 + 2
DRIVE_FILL = ((10, 'H', .45, -.45), (11, 'H', .5, -.35), (13, 'M', .55, 0.0),
              (13.5, 'M', .5, .1), (14, 'L', .6, .35), (15, 'L', .68, .45))
ROLL = [(8 + k, .18 + .04 * k) for k in range(4)] + [(12 + k * .5, .34 + .036 * k) for k in range(8)]
# Boss: step, length in 16ths, semitones / krok, dlugosc, polnuty
REESE = ((0, 2, 0), (3, 2, 0), (6, 1, 12), (8, 2, 0), (11, 2, 0), (14, 2, 12))
REESE_FILL = ((0, 2, 0), (3, 2, 0), (6, 1, 12), (8, 1, 0), (10, 1, 12), (11, 1, 0),
              (12, 1, 12), (13, 1, 0), (14, 1, 12), (15, 1, 7))
OSTINATO = (2, 0, 1, 2, 0, 1, 2, 1, 2, 0, 1, 2, 0, 1, 2, 1)
BOSS_TOMS = ('F..L..M.F..L..M.', 'F..L..M.F..L.HMH', 'F..L..M.F..L..M.', 'F..L..M.HHMMLLFF')

# Lead melody, one bar per line, 16th notes: note, '-' hold, '.' rest.
# Melodia, jeden takt w linii, szesnastki: nuta, '-' trzymaj, '.' pauza.
MELODY = [
    # phrase A / fraza A
    'D5 - - F5   - - A5 -    C6 - - -    A5 - G5 -',        # Dm
    'A5 - - -    - - . .     F5 - E5 -   D5 - - .',         # Dm
    'D5 - - F5   - - Bb5 -   D6 - - -    C6 - Bb5 -',       # Bb
    'A5 - - -    - - . .     F5 - G5 -   A5 - - .',         # Bb
    'C6 - - A5   - - F5 -    A5 - - -    C6 - D6 -',        # F
    'C6 - - -    - - . .     A5 - G5 -   F5 - - .',         # F
    'E5 - - G5   - - C6 -    E6 - - -    D6 - C6 -',        # C
    'D6 - - -    - - . .     C6 - A5 -   G5 - - .',         # C
    # phrase B, the answer / fraza B, odpowiedz
    'G5 - Bb5 -  D6 - - -    - - C6 -    Bb5 - - -',        # Gm
    'A5 - Bb5 -  G5 - - -    - - - -     F5 - G5 -',        # Gm
    'F5 - Bb5 -  D6 - - -    - - C6 -    Bb5 - D6 -',       # Bb
    'E6 - - -    - - D6 -    C6 - - -    G5 - - -',         # C
    'A5 - D6 -   F6 - - -    - - E6 -    D6 - - -',         # Dm
    'C6 - D6 -   A5 - - -    - - - -     F5 - A5 -',        # Dm
    'Bb5 - D6 -  F6 - - -    - - D6 -    C6 - Bb5 -',       # Bb
    'C6 - - -    - - . .     G5 - F5 -   E5 - - .',         # C
]


def freq(name):
    """'Bb4' -> Hz."""
    flat = 1 if 'b' in name[1:] else 0
    return A4 * 2 ** ((NAMES[name[0]] - flat + 12 * (int(name[-1]) - 4)) / 12.0)


def parse(line):
    """One bar of MELODY -> [(step, length, note)]."""
    tokens = line.split()
    assert len(tokens) == BAR, line
    notes = []
    for i, token in enumerate(tokens):
        if token in ('-', '.'):
            continue
        length = 1
        while i + length < BAR and tokens[i + length] == '-':
            length += 1
        notes.append((i, length, token))
    return notes


def spans():
    """Bars with the same chord joined / takty z tym samym akordem razem."""
    out, start = [], 0
    for bar in range(1, BARS + 1):
        if bar == BARS or PROGRESSION[bar] != PROGRESSION[start]:
            out.append((start, bar - start, PROGRESSION[start]))
            start = bar
    return out


def remember(fn):
    """Identical notes are synthesized once / identyczne nuty liczone raz."""
    store = {}

    def wrapper(*args, **kwargs):
        key = args + tuple(sorted(kwargs.items()))
        if key not in store:
            store[key] = fn(*args, **kwargs)
        return store[key]
    return wrapper


def norm(samples, peak=1.0):
    top = max(abs(v) for v in samples) or 1.0
    return [v * peak / top for v in samples]


def svf(samples, cutoff, q=.707, mode='low'):
    """Stable state variable filter / stabilny filtr: low, band or high."""
    g = math.tan(math.pi * min(cutoff, RATE * .45) / RATE)
    k = 1.0 / q
    a1 = 1.0 / (1.0 + g * (g + k))
    a2, a3 = g * a1, g * g * a1
    ic1 = ic2 = 0.0
    out = []
    for x in samples:
        v3 = x - ic2
        v1 = a1 * ic1 + a2 * v3
        v2 = ic2 + a2 * ic1 + a3 * v3
        ic1, ic2 = 2.0 * v1 - ic1, 2.0 * v2 - ic2
        if mode == 'low':
            out.append(v2)
        elif mode == 'band':
            out.append(v1)
        else:
            out.append(x - k * v1 - v2)
    return out


class Loop(object):
    """Circular stereo buffer: tails wrap around, so the loop has no seam.
    Bufor kolowy: wybrzmienia przechodza na poczatek, petla nie ma szwu."""

    def __init__(self):
        self.left, self.right = [0.0] * LENGTH, [0.0] * LENGTH

    def add(self, samples, step, gain=1.0, pan=0.0):
        angle = (pan + 1.0) * math.pi / 4
        gl, gr = gain * math.cos(angle), gain * math.sin(angle)
        at, done, n = int(round(step * STEP)) % LENGTH, 0, len(samples)
        left, right = self.left, self.right
        while done < n:
            run = min(n - done, LENGTH - at)
            for i in range(run):
                v = samples[done + i]
                left[at + i] += v * gl
                right[at + i] += v * gr
            done, at = done + run, 0

    def duck(self, depth, recover=.6):
        # Sidechain: quieter right after every kick / pompowanie po kazdej stopie.
        beat, attack = STEP * 4, int(RATE * .004)
        curve = []
        for i in range(beat):
            if i < attack:
                curve.append(1.0 - depth * i / float(attack))
            else:
                x = min(1.0, (i - attack) / (beat * recover))
                curve.append(1.0 - depth * (1.0 - x) ** 2)
        for side in (self.left, self.right):
            for start in range(0, LENGTH, beat):
                for i, c in enumerate(curve):
                    side[start + i] *= c

    def reverb(self, wet, target=None):
        target = self if target is None else target
        for side, out, spread in ((self.left, target.left, 0), (self.right, target.right, 23)):
            tail = room(side[-RATE:] + side, spread)[RATE:]     # pre-roll keeps it seamless
            for i, v in enumerate(tail):
                out[i] += wet * v

    def mix(self, other, gain=1.0):
        for mine, theirs in ((self.left, other.left), (self.right, other.right)):
            for i, v in enumerate(theirs):
                mine[i] += v * gain

    def level(self):
        peak = max(max(abs(v) for v in side) for side in (self.left, self.right))
        rms = math.sqrt(sum(v * v for v in self.left) / LENGTH)
        return peak, rms

    def save(self, name):
        # Gentle tanh saturation, then write() scales to the peak.
        top = max(max(abs(v) for v in side) for side in (self.left, self.right)) or 1.0
        k = SATURATION[name] / top
        sides = [[math.tanh(k * v) for v in side] for side in (self.left, self.right)]
        write(name + '.wav', sides, PEAKS[name])


def report(label, loop, gain=1.0):
    peak, rms = loop.level()
    print('  %-10s peak %.2f  rms %.3f' % (label, peak * gain, rms * gain))


# --- instruments / instrumenty ---------------------------------------------

@remember
def synth(f, seconds, detune=(-7, 7), cut=(3000.0, 400.0, .08), q=.8, attack=.003,
          release=.01, pulse=0.0, vibrato=0.0, glide=0.0, grit=0.0):
    """Band-limited saws (or pulses) through a resonant low-pass with an envelope.
    Pily (lub prostokaty) bez aliasingu przez rezonansowy filtr z obwiednia."""
    n = int(RATE * seconds)
    count = len(detune)
    ratios = [2 ** (c / 1200.0) for c in detune]
    phases = [(j * .37) % 1.0 for j in range(count)]
    high, low, fall = cut
    k = 1.0 / q
    ic1 = ic2 = 0.0
    a1 = a2 = a3 = 0.0
    dts = [0.0] * count
    rel = max(1.0, RATE * release)
    att = max(1.0, RATE * attack)
    shape = math.tanh(grit) if grit else 1.0
    out = []
    for i in range(n):
        if i % 32 == 0:
            t = i / float(RATE)
            fc = low + (high - low) * math.exp(-t / fall)
            g = math.tan(math.pi * min(fc, 18000.0) / RATE)
            a1 = 1.0 / (1.0 + g * (g + k))
            a2, a3 = g * a1, g * g * a1
            pitch = f
            if glide:
                pitch *= (glide / f) ** math.exp(-t / .028)
            if vibrato:
                depth = min(1.0, max(0.0, (t - .16) / .2))
                pitch *= 2 ** (vibrato * depth * math.sin(TAU * 5.6 * t) / 1200.0)
            dts = [pitch * r / RATE for r in ratios]
        value = 0.0
        for j in range(count):
            dt = dts[j]
            p = phases[j] + dt
            if p >= 1.0:
                p -= 1.0
            phases[j] = p
            s = p + p - 1.0
            if p < dt:
                x = p / dt
                s -= x + x - x * x - 1.0
            elif p > 1.0 - dt:
                x = (p - 1.0) / dt
                s -= x * x + x + x + 1.0
            if pulse:
                p2 = p + pulse
                if p2 >= 1.0:
                    p2 -= 1.0
                s2 = p2 + p2 - 1.0
                if p2 < dt:
                    x = p2 / dt
                    s2 -= x + x - x * x - 1.0
                elif p2 > 1.0 - dt:
                    x = (p2 - 1.0) / dt
                    s2 -= x * x + x + x + 1.0
                s = .5 * (s - s2)
            value += s
        v3 = value / count - ic2
        v1 = a1 * ic1 + a2 * v3
        v2 = ic2 + a2 * ic1 + a3 * v3
        ic1, ic2 = 2.0 * v1 - ic1, 2.0 * v2 - ic2
        y = math.tanh(grit * v2) / shape if grit else v2
        out.append(y * min(1.0, i / att, (n - i) / rel))
    return out


@remember
def sine_note(f, seconds):
    n = int(RATE * seconds)
    return [math.sin(TAU * f * i / RATE) * min(1.0, i / 90.0, (n - i) / 300.0) for i in range(n)]


def bass_note(f):
    return synth(f, .094, detune=(-7, 7), cut=(3000.0, 300.0, .04), q=1.4, attack=.0015, release=.01)


def pad_note(f, seconds):
    return synth(f, seconds, detune=(-12, 0, 11), cut=(2500.0, 1300.0, 1.6), q=.75, attack=.12, release=.25)


def arp_note(f):
    return synth(f, .13, detune=(-5, 5), cut=(5600.0, 700.0, .05), q=1.3, attack=.002, release=.02)


def lead_note(f, seconds, glide):
    return synth(f, seconds, detune=(-16, -7, 0, 7, 16), cut=(7500.0, 3500.0, .25), q=.9,
                 attack=.005, release=.05, vibrato=12.0, glide=glide)


def lead_low(f, seconds):
    return synth(f, seconds, detune=(-4, 4), cut=(3000.0, 1200.0, .2), q=.8, attack=.005,
                 release=.05, pulse=.5)


def reese_note(f, seconds):
    return synth(f, seconds, detune=(-17, 3, 19), cut=(1900.0, 520.0, .09), q=1.6, attack=.002,
                 release=.02, grit=2.2)


def ostinato_note(f, accent):
    return synth(f, .07, detune=(-6, 6), cut=(5200.0 if accent else 3400.0, 900.0, .03), q=2.2,
                 attack=.001, release=.012, pulse=.25)


@remember
def kick():
    """Punchy kick with sub weight / mocna stopa z subbasem."""
    rng = random.Random(7)
    n = int(RATE * .36)
    out, phase, last = [], 0.0, 0.0
    shape = math.tanh(2.0)
    for i in range(n):
        t = i / float(RATE)
        f = 47.0 + 170.0 * math.exp(-t / .03) + 260.0 * math.exp(-t / .003)
        phase += TAU * f / RATE
        amp = 1.0 if t < .025 else math.exp(-(t - .025) / .12)
        body = math.tanh(2.0 * math.sin(phase)) / shape * amp
        x = rng.uniform(-1.0, 1.0)
        click = (x - last) * math.exp(-t / .0015)
        last = x
        out.append((.88 * body + .3 * click) * min(1.0, (n - i) / 1200.0))
    return norm(out)


@remember
def metal(seed, seconds, decay, cutoff, grain):
    """Six square waves and noise, high-passed: hats, ride, crash.
    Szesc prostokatow i szum przez filtr gornoprzepustowy: blachy."""
    rng = random.Random(seed)
    n = int(RATE * seconds)
    steps = [f / RATE for f in (205.3, 304.4, 369.6, 522.7, 540.0, 800.0)]
    phases = [rng.random() for _ in steps]
    raw = []
    for i in range(n):
        s = 0.0
        for j, dt in enumerate(steps):
            p = phases[j] + dt
            if p >= 1.0:
                p -= 1.0
            phases[j] = p
            s += 1.0 if p < .5 else -1.0
        raw.append(s / 6.0 * (1.0 - grain) + grain * rng.uniform(-1.0, 1.0))
    high = svf(svf(raw, cutoff, .9, 'high'), cutoff * .9, .7, 'high')
    return norm([v * math.exp(-i / (RATE * decay)) * min(1.0, i / 20.0, (n - i) / 300.0)
                 for i, v in enumerate(high)])


@remember
def ride(seed):
    wash = metal(seed, .8, .35, 5200.0, .35)
    bell = [(math.sin(TAU * 3150.0 * i / RATE) + .6 * math.sin(TAU * 4720.0 * i / RATE))
            * math.exp(-i / (RATE * .22)) * min(1.0, i / 30.0) for i in range(len(wash))]
    return norm([w + .35 * b * min(1.0, (len(wash) - i) / 300.0) for i, (w, b) in enumerate(zip(wash, bell))])


def snare_body(rng, seconds):
    """Tone and noise of a snare / ton i szum werbla."""
    n = int(RATE * seconds)
    noise = svf([rng.uniform(-1.0, 1.0) for _ in range(n)], 1100.0, .7, 'high')
    out, phase = [], 0.0
    for i in range(n):
        t = i / float(RATE)
        phase += TAU * (178.0 + 80.0 * math.exp(-t / .012)) / RATE
        tone = math.sin(phase) * math.exp(-t / .05) + .3 * math.sin(TAU * 331.0 * t) * math.exp(-t / .03)
        out.append(.8 * tone + .9 * noise[i] * math.exp(-t / .075))
    return out


@remember
def gated_snare(seed, spread):
    """Big snare with a gated room, the eighties sound / werbel z bramkowanym poglosem."""
    rng = random.Random(seed)
    dry = snare_body(rng, .12)
    n = int(RATE * .34)
    dry += [0.0] * (n - len(dry))
    wet = norm(room(dry, spread), .85 * max(abs(v) for v in dry))
    hold, close = int(RATE * .22), int(RATE * .026)
    out = []
    for i in range(n):
        gate = 1.0 if i < hold else max(0.0, 1.0 - (i - hold) / float(close))
        out.append(dry[i] + 1.1 * wet[i] * gate)
    return norm(out)


@remember
def roll_snare(seed):
    rng = random.Random(seed)
    body = snare_body(rng, .1)
    return norm([v * min(1.0, (len(body) - i) / 400.0) for i, v in enumerate(body)])


@remember
def clap(seed):
    """Three quick noise bursts and a short tail / trzy szybkie impulsy i ogon."""
    rng = random.Random(seed)
    n = int(RATE * .3)
    band = svf([rng.uniform(-1.0, 1.0) for _ in range(n)], 1350.0, 1.3, 'band')
    out = []
    for i in range(n):
        t = i / float(RATE)
        env = 0.0
        for start in (0.0, .010, .020):
            if t >= start:
                env += math.exp(-(t - start) / .0035)
        if t >= .028:
            env += .8 * math.exp(-(t - .028) / .09)
        out.append(band[i] * env * min(1.0, (n - i) / 400.0))
    return norm(out)


@remember
def tom(f, decay, seed):
    """Pitched drum: falling sine and a stick click / tom: opadajacy ton i uderzenie."""
    body = thump(f * 1.8, f, decay)
    rng = random.Random(seed)
    out, last = [], 0.0
    for i, v in enumerate(body):
        x = rng.uniform(-1.0, 1.0)
        stick = (x - last) * .5 * math.exp(-i / (RATE * .008))
        last = x
        out.append(math.tanh(1.5 * (v + .5 * stick)) * min(1.0, (len(body) - i) / 600.0))
    return norm(out)


@remember
def riser(seed, seconds, low=300.0, high=9000.0):
    """Noise through a rising band-pass, cut at the downbeat / narastajacy szum."""
    rng = random.Random(seed)
    n = int(RATE * seconds)
    k = 1.0 / 2.2
    ic1 = ic2 = 0.0
    a1 = a2 = a3 = 0.0
    out = []
    for i in range(n):
        x = i / float(n)
        if i % 16 == 0:
            g = math.tan(math.pi * low * (high / low) ** (x ** 1.4) / RATE)
            a1 = 1.0 / (1.0 + g * (g + k))
            a2, a3 = g * a1, g * g * a1
        v3 = rng.uniform(-1.0, 1.0) - ic2
        v1 = a1 * ic1 + a2 * v3
        v2 = ic2 + a2 * ic1 + a3 * v3
        ic1, ic2 = 2.0 * v1 - ic1, 2.0 * v2 - ic2
        out.append(v1 * x * x * min(1.0, (n - i) / 150.0))
    return norm(out)


@remember
def ping(f, seconds=1.2):
    """Sonar ping: a short FM blip that rings out / sonar: krotki dzwiek FM."""
    n = int(RATE * seconds)
    out = []
    for i in range(n):
        t = i / float(RATE)
        mod = 1.2 * math.exp(-t / .03) * math.sin(TAU * 2.0 * f * t)
        out.append(math.sin(TAU * f * t + mod) * math.exp(-t / .3) * min(1.0, i / 90.0, (n - i) / 600.0))
    return out


@remember
def siren(low, high, seconds, cycles):
    """Slow two-note wail / powolne wycie syreny miedzy dwiema nutami."""
    n = int(RATE * seconds)
    out, phase = [], 0.0
    for i in range(n):
        t = i / float(RATE)
        f = low * (high / low) ** (.5 - .5 * math.cos(TAU * cycles * t / seconds))
        phase += TAU * f / RATE
        value = math.sin(phase) + .22 * math.sin(3.0 * phase)
        swell = math.sin(math.pi * t / seconds) ** .5
        out.append(value * swell * (1.0 - .15 * (.5 + .5 * math.sin(TAU * 11.0 * t))))
    return norm(out)


@remember
def boom(seed):
    """Low impact / niskie uderzenie."""
    body = thump(120.0, 34.0, .3)
    rng = random.Random(seed)
    rumble = svf([rng.uniform(-1.0, 1.0) for _ in range(len(body))], 220.0, .8, 'low')
    return norm([(b + 1.5 * r * math.exp(-i / (RATE * .15))) * min(1.0, (len(body) - i) / 800.0)
                 for i, (b, r) in enumerate(zip(body, rumble))])


# --- layers / warstwy -------------------------------------------------------

def base():
    out = Loop()
    hit, closed = kick(), metal(11, .07, .016, 7800.0, .5)
    for beat in range(BARS * 4):
        out.add(hit, beat * 4, 1.0)
    for step in range(BARS * BAR):
        out.add(closed, step, HAT_GAIN[step % 4], -.25 if step % 2 else .25)
    report('drums', out)

    bass = Loop()
    for bar, name in enumerate(PROGRESSION):
        root = freq(CHORDS[name][0])
        turn = PROGRESSION[(bar + 1) % BARS] != name
        for step in range(BAR):
            pos = step % 4
            shift = BASS_TURN[pos] if turn and step >= 12 else BASS_ROLL[pos]
            at = bar * BAR + step
            bass.add(bass_note(root * 2 ** (shift / 12.0)), at, BASS_GAIN[pos])
            bass.add(sine_note(root, .094), at, .55 * BASS_GAIN[pos])     # sub / subbas
    bass.duck(.6)
    report('bass', bass, .55)
    out.mix(bass, .55)
    del bass

    pad = Loop()
    for start, length, name in spans():
        seconds = length * BAR * STEP / float(RATE) + .12
        for i, note in enumerate(CHORDS[name][1]):
            pad.add(pad_note(freq(note), seconds), start * BAR, (.5, .42, .42, .42)[i], (0.0, -.55, .1, .6)[i])
    pad.duck(.8)
    pad.reverb(.55)
    report('pad', pad, .3)
    out.mix(pad, .3)
    del pad
    out.save('music_base')


def drive():
    out, send = Loop(), Loop()
    snare_l, snare_r, hand = gated_snare(21, 0), gated_snare(21, 23), clap(22)
    opened = metal(23, .32, .085, 6800.0, .55)
    for bar in range(BARS):
        for beat in (1, 3):
            at = bar * BAR + beat * 4
            out.add(snare_l, at, .56, -1.0)
            out.add(snare_r, at, .56, 1.0)
            out.add(hand, at, .36, .12)
            send.add(hand, at, .3)
        for beat in range(4):
            out.add(opened, bar * BAR + beat * 4 + 2, .3, .3)     # off-beat / na "i"
    toms = dict(H=tom(196.0, .11, 24), M=tom(146.83, .13, 25), L=tom(110.0, .15, 26))
    for bar in range(3, BARS, 4):                                   # every 4th bar / co 4 takty
        for step, name, gain, pan in DRIVE_FILL:
            out.add(toms[name], bar * BAR + step, gain, pan)
            send.add(toms[name], bar * BAR + step, .6 * gain, pan)
    crash_l, crash_r = metal(27, 2.6, .85, 3600.0, .7), metal(28, 2.6, .85, 3600.0, .7)
    for at in (0, 8 * BAR):                                         # bars 1 and 9 / takty 1 i 9
        out.add(crash_l, at, .3, -1.0)
        out.add(crash_r, at, .3, 1.0)
    report('drums', out)

    arp = Loop()
    for bar, name in enumerate(PROGRESSION):
        notes = [arp_note(freq(n)) for n in CHORDS[name][2]]
        for step in range(BAR):
            note, at = notes[ARP[step]], bar * BAR + step
            accent = 1.0 if step in ARP_ACCENT else .68
            side = -.4 if step % 2 else .4
            arp.add(note, at, accent, side)
            arp.add(note, at + 3, .38 * accent, -1.5 * side)      # dotted 8th echo / echo
            arp.add(note, at + 6, .18 * accent, 1.5 * side)
    arp.duck(.5)
    report('arp', arp, .65)
    send.mix(arp, .45)
    out.mix(arp, .65)
    del arp
    send.reverb(.5, out)
    out.save('music_drive')


def turbo():
    out, send = Loop(), Loop()
    tick, wash = metal(31, .04, .009, 9000.0, .45), ride(32)
    for step in range(BARS * BAR):
        pos = step % 4
        out.add(tick, step, (.2, .12, .17, .12)[pos], -.45 if step % 2 else .45)
        if pos in (0, 2):
            out.add(wash, step, .2 if pos == 0 else .14, .3)
            send.add(wash, step, .05)
    hit = roll_snare(33)
    whoosh_l, whoosh_r = riser(34, BAR * STEP / float(RATE)), riser(35, BAR * STEP / float(RATE))
    splash_l, splash_r = metal(36, 2.0, .6, 4200.0, .7), metal(37, 2.0, .6, 4200.0, .7)
    for bar in (7, 15):                                             # into bar 9 and bar 1 / przed 9 i 1
        for k, (step, gain) in enumerate(ROLL):
            out.add(hit, bar * BAR + step, gain, -.3 if k % 2 else .3)
        send.add(hit, bar * BAR + 12, .3)
        out.add(whoosh_l, bar * BAR, .22, -1.0)
        out.add(whoosh_r, bar * BAR, .22, 1.0)
        out.add(splash_l, (bar + 1) * BAR, .14, -1.0)
        out.add(splash_r, (bar + 1) * BAR, .14, 1.0)
    report('drums', out)

    lead = Loop()
    last_f, last_end = 0.0, -1
    for bar, line in enumerate(MELODY):
        for step, length, name in parse(line):
            f, at = freq(name), bar * BAR + step
            seconds = length * STEP / float(RATE) - .012
            note = lead_note(f, seconds, last_f if last_end == at else 0.0)
            lead.add(note, at, .8)
            lead.add(note, at + 3, .26, -.65)                       # dotted 8th echo / echo
            lead.add(note, at + 6, .13, .65)
            lead.add(lead_low(f / 2, seconds), at, .28)
            last_f, last_end = f, at + length
    lead.duck(.3)
    report('lead', lead, .72)
    send.mix(lead, .4)
    out.mix(lead, .72)
    del lead
    send.reverb(.55, out)
    out.save('music_turbo')


def boss():
    out, send = Loop(), Loop()
    bass = Loop()
    for bar, name in enumerate(PROGRESSION):
        root = freq(CHORDS[name][0])
        for step, length, shift in (REESE_FILL if bar % 4 == 3 else REESE):
            note = reese_note(root * 2 ** (shift / 12.0), length * STEP / float(RATE) - .01)
            bass.add(note, bar * BAR + step, 1.0 if step in (0, 8) else .85)
    bass.duck(.45)
    report('reese', bass, .5)
    out.mix(bass, .5)
    del bass

    sonar = Loop()
    for bar, name in enumerate(PROGRESSION):
        tones = [freq(n) for n in CHORDS[name][3]]
        for step in range(BAR):
            index = OSTINATO[step]
            accent = index == 2
            sonar.add(ostinato_note(tones[index], accent), bar * BAR + step,
                      .75 if accent else .5, -.5 if step % 2 else .5)
    blip = ping(freq('D6'))
    for bar in range(0, BARS, 2):                                   # every 2nd bar / co 2 takty
        at = bar * BAR
        sonar.add(blip, at, .8)
        for k, gain in enumerate((.48, .3, .18)):
            sonar.add(blip, at + 3 * (k + 1), gain, -.8 if k % 2 == 0 else .8)
    wail = siren(freq('A5'), freq('D6'), BAR * STEP / float(RATE), 2)
    for bar in (7, 15):
        sonar.add(wail, bar * BAR, .45)
    sonar.duck(.3)
    report('sonar', sonar, .4)
    send.mix(sonar, .35)
    out.mix(sonar, .4)
    del sonar

    kit = Loop()
    toms = dict(F=tom(73.42, .16, 41), L=tom(98.0, .14, 42), M=tom(130.81, .12, 43), H=tom(174.61, .1, 44))
    gains = dict(F=.9, L=.75, M=.65, H=.55)
    pans = dict(F=0.0, L=-.35, M=.3, H=-.15)
    for bar in range(BARS):
        for step, name in enumerate(BOSS_TOMS[bar % 4]):
            if name in toms:
                kit.add(toms[name], bar * BAR + step, .55 * gains[name], pans[name])
                send.add(toms[name], bar * BAR + step, .2 * gains[name], pans[name])
    impact = boom(45)
    for at in (0, 8 * BAR):                                         # bars 1 and 9 / takty 1 i 9
        kit.add(impact, at, .5)
    report('toms', kit)
    out.mix(kit)
    del kit
    send.reverb(.55, out)
    out.save('music_boss')


if __name__ == '__main__':
    for layer in (base, drive, turbo, boss):
        began = time.time()
        print(layer.__name__)
        layer()
        print('  %.0f s' % (time.time() - began))
