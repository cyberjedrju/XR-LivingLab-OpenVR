# -*- coding: utf-8 -*-
# Copyright (c) 2026 Maksymilian Wójcicki (s35353-Butcher)
# SPDX-License-Identifier: GPL-3.0-only
# Project: Wyspa nad ocenami / Island Above Judgements
#
# Based on / Na podstawie: XR Living Lab IP PAN – template/main.py (start_display,
# ControllerButtons, BIOPAC footer) and examples/leaves_on_stream (mesh helpers),
# GPL-3.0. Modified 2026-12-17: own scene, artwork, opinion sequence, sounds and markers.
# Zmodyfikowano 2026-12-17: własna scena, obraz, sekwencja opinii, dźwięki i markery.
"""Wyspa nad ocenami — wersja beta 0.2 / WorldViz Vizard 8.3.1 / Windows.

Galeria na unoszącej się wyspie + ćwiczenie MBCT „Dzieło pozostaje,
oceny się zmieniają” (decentracja). Jeden niezmienny, wieloznaczny obraz;
obok niego kolejno pojawiają się trzy różne opinie. Uczestnik może każdą
świadomie „puścić” (O / spust) albo poczekać, aż sama odpłynie.

Przebieg (~5 min): 1/3 Wprowadzenie (0–45 s) -> 2/3 Ćwiczenie (45–255 s)
-> 3/3 Zakończenie (255–300 s).

Uruchom F5 w Vizardzie i wybierz Desktop lub VR. Scena i obraz są generowane
w kodzie; jedyne pliki zewnętrzne to własne dźwięki w ./sounds (opcjonalne).

ENTER/A: start   O/spust: puść opinię   N: następna opinia (prowadzący)
P: pauza   SPACJA: marker testowy   E/B: koniec   R: od początku
M: dźwięk   H: napisy   HOME: widok   ESC: wyjście
Strzałki: rozglądanie (desktop). VR: tylko ruch głowy, bez sztucznego ruchu.

Prototyp badawczy, nie zwalidowana interwencja kliniczna.
Nie zapisuje żadnych danych uczestnika.
"""
import math
import os
import random
import time

import viz
import vizact
import vizinput


# ---------------------------------------------------------------------------
# Shared startup pattern / Wspolny schemat uruchomienia (WorldViz Vizard 8.3.1)
# (z template/main.py, XR Living Lab IP PAN, GPL-3.0)
# ---------------------------------------------------------------------------
def start_display():
    choice = vizinput.choose('Display mode / Tryb wyswietlania',
                             ['Desktop / Monitor', 'VR / Gogle (OpenXR)'])
    viz.setMultiSample(4)
    viz.setOption('viz.default_key.quit', 0)
    viz.go()
    hmd = None
    if choice == 1:
        try:
            import openxr
            openxr.config.AssignDefaultInputActions = True
            client = openxr.getClient()
            if client is None:
                raise RuntimeError('No OpenXR runtime / Brak runtime OpenXR')
            for space in (openxr.REFERENCE_SPACE_STAGE, openxr.REFERENCE_SPACE_LOCAL_FLOOR):
                if client.isReferenceSpaceSupported(space):
                    client.setReferenceSpace(space)
                    break
            else:
                raise RuntimeError('Floor tracking unavailable / Brak sledzenia podlogi')
            hmd = openxr.HMD(window=viz.MainWindow)
            head = hmd.getSensor()
            if head is None:
                raise RuntimeError('No head sensor / Brak sensora glowy')
            hmd.setMonoMirror(True)
            viz.mouse.setOverride(viz.ON)
            link = viz.link(head, viz.MainView)
            print('VR / Gogle: OpenXR')
            return ('VR', openxr, client, hmd, link)
        except Exception as exc:
            if hmd is not None:
                try:
                    hmd.remove()
                except Exception:
                    pass
            print('VR failed; desktop fallback / Blad VR; tryb desktop:', exc)
    viz.mouse.setOverride(viz.ON)
    viz.MainView.setPosition([0, 1.55, 0])
    try:
        viz.fov(60)  # szersze pole widzenia na monitorze: obraz + karty opinii
    except Exception as exc:
        print('fov not set / nie ustawiono fov:', exc)
    print('Desktop / Monitor')
    return ('DESKTOP', None, None, None, None)


class ControllerButtons:
    # Rising edges only; ignore held buttons on focus regain.
    # Tylko nowe nacisniecia; ignoruj przytrzymanie po odzyskaniu fokusu.
    def __init__(self, display, bindings):
        self.mode, self.xr, self.client, self.hmd, self.link = display
        self.bindings = bindings
        self.previous = None
        self.warned = False

    def update(self):
        if self.mode != 'VR':
            return
        try:
            if self.client.getSessionState() != self.xr.SESSION_STATE_FOCUSED:
                self.previous = None
                return
            right = self.xr.getRightHand()
            if right is None:
                self.previous = None
                return
            current = [bool(right.getInputState(getattr(self.xr, name)))
                       for name, callback in self.bindings]
        except Exception as exc:
            self.previous = None
            if not self.warned:
                print('Controller unavailable; use keyboard / Kontroler niedostepny; uzyj klawiatury:', exc)
                self.warned = True
            return
        previous = self.previous
        self.previous = current
        if previous is not None:
            for i, pressed in enumerate(current):
                if pressed and not previous[i]:
                    self.bindings[i][1]()


# ---------------------------------------------------------------------------
# Configuration / Konfiguracja
# ---------------------------------------------------------------------------
MARKER_MODE = 'OFF'       # 'OFF', 'TTL', 'NDT'
TTL_PORT = None           # Verified LPT I/O address / Sprawdzony adres LPT
TTL_PULSE_SECONDS = 0.2   # Pulse width / Szerokosc impulsu
TTL_GAP_SECONDS = 0.05    # Zero interval / Przerwa w stanie 0
SESSION_SECONDS = 300     # ok. 5 min
QUICK_TEST = False        # True: wszystkie czasy x0.3 (szybki test, np. limit 5 min w Vizard Free).
                          # Przed oddaniem ustaw False.
SEED = 35353              # Zmiana seed = inny uklad otoczenia (obraz jest staly)
EYE_HEIGHT = 1.55
SOUND = True              # tlo (wiatr) i cichy dzwonek przy opinii; M wycisza
AMBIENT_VOLUME = .35
CHIME_VOLUME = .25

# Plan sesji (s). Trzy etapy: WPROWADZENIE -> CWICZENIE -> ZAKONCZENIE.
INTRO_END = 45            # 0-45 s: wprowadzenie
OPINION_TIMES = [75, 120, 165]   # pojawienie sie opinii 1-3
CLEAR_TIME = 210          # pozostale opinie odplywaja; patrzenie na sam obraz
CLOSING_START = 255       # 255-300 s: zakonczenie
OPINION_HOLD = 35.0       # opinia odplywa sama po tym czasie, jesli uczestnik jej nie pusci
RELEASE_FEEDBACK = 6.0    # jak dlugo widac komunikat po puszczeniu opinii
FADE_IN = 2.5
FADE_OUT = 5.0

if QUICK_TEST:
    _k = .3
    SESSION_SECONDS *= _k
    INTRO_END *= _k
    OPINION_TIMES = [t * _k for t in OPINION_TIMES]
    CLEAR_TIME *= _k
    CLOSING_START *= _k
    OPINION_HOLD *= _k
    RELEASE_FEEDBACK *= _k

# Trzy wiarygodne, odmienne opinie o tym samym obrazie (bez "dobrej" odpowiedzi).
OPINIONS = [
    ('Opinia 1',
     'To wschód słońca nad morzem.\nCiepłe kolory, spokojny obraz.\nDobrze się na niego patrzy.'),
    ('Opinia 2',
     'Dla mnie to zamknięte oko.\nCiemna pionowa plama przytłacza.\nObraz jest niepokojący.'),
    ('Opinia 3',
     'Przypadkowe plamy i łuki.\nTechnicznie poprawne,\nale nic nowego nie mówi.'),
]

# Sciezki wzgledne do katalogu skryptu / relative paths to the script folder
try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()

display = start_display()
mode = display[0]


# ---------------------------------------------------------------------------
# Desktop look / Rozgladanie na monitorze (bez przemieszczania)
# ---------------------------------------------------------------------------
yaw = pitch = 0.0


def look():
    global yaw, pitch
    if mode != 'DESKTOP':
        return
    dt = min(viz.getFrameElapsed(), .1)
    yaw += 45 * dt * (int(viz.key.isDown(viz.KEY_RIGHT)) - int(viz.key.isDown(viz.KEY_LEFT)))
    pitch += 32 * dt * (int(viz.key.isDown(viz.KEY_DOWN)) - int(viz.key.isDown(viz.KEY_UP)))
    pitch = max(-60, min(60, pitch))
    viz.MainView.setEuler([yaw, pitch, 0])


def home():
    global yaw, pitch
    if mode == 'DESKTOP':
        yaw = pitch = 0.0
        viz.MainView.setPosition([0, EYE_HEIGHT, 0])
        viz.MainView.setEuler([0, 0, 0])


# ---------------------------------------------------------------------------
# Geometry helpers / Pomocnicze funkcje geometrii
# (mesh/quad wzorowane na examples/leaves_on_stream, GPL-3.0)
# Kolor jest plaski (bez oswietlenia), a cieniowanie liczymy sami: trojkaty
# grupujemy w kilka odcieni wg kata do "slonca". Dziala tak samo w VR i desktop.
# ---------------------------------------------------------------------------
SUN = (0.45, 0.80, -0.40)
_sl = math.sqrt(sum(c * c for c in SUN))
SUN = tuple(c / _sl for c in SUN)


def mesh(triangles, color, alpha=1.0):
    viz.startLayer(viz.TRIANGLES)
    for tri in triangles:
        for point in tri:
            viz.vertex(point)
    node = viz.endLayer()
    node.color(color)
    node.disable(viz.LIGHTING)
    node.disable(viz.CULL_FACE)
    if alpha < 1.0:
        node.alpha(alpha)
    return node


def quad(a, b, c, d, color, alpha=1.0):
    return mesh([(a, b, c), (a, c, d)], color, alpha)


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def shaded(triangles, color, center, levels=5, ambient=.58):
    """Kilka meshy w odcieniach jednego koloru = proste, stale cieniowanie."""
    buckets = [[] for _ in range(levels)]
    for tri in triangles:
        n = _cross(_sub(tri[1], tri[0]), _sub(tri[2], tri[0]))
        length = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) or 1.0
        n = (n[0] / length, n[1] / length, n[2] / length)
        mid = [(tri[0][i] + tri[1][i] + tri[2][i]) / 3.0 for i in range(3)]
        out = _sub(mid, center)
        if n[0] * out[0] + n[1] * out[1] + n[2] * out[2] < 0:
            n = (-n[0], -n[1], -n[2])
        lit = .5 + .5 * (n[0] * SUN[0] + n[1] * SUN[1] + n[2] * SUN[2])  # half-Lambert
        buckets[min(levels - 1, int(lit * levels))].append(tri)
    nodes = []
    for i, tris in enumerate(buckets):
        if tris:
            k = ambient + (1 - ambient) * (i + .5) / levels
            nodes.append(mesh(tris, (color[0] * k, color[1] * k, color[2] * k)))
    return nodes


def box_tris(position, size):
    x, y, z = [s * .5 for s in size]
    px, py, pz = position
    p = [(px - x, py - y, pz - z), (px + x, py - y, pz - z), (px + x, py + y, pz - z), (px - x, py + y, pz - z),
         (px - x, py - y, pz + z), (px + x, py - y, pz + z), (px + x, py + y, pz + z), (px - x, py + y, pz + z)]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)]
    tris = []
    for a, b, c, d in faces:
        tris.extend([(p[a], p[b], p[c]), (p[a], p[c], p[d])])
    return tris


def shaded_box(position, size, color):
    return shaded(box_tris(position, size), color, position)


def ellipsoid_tris(center, radii, slices=10, stacks=6, rng=None, jitter=0.0):
    cx, cy, cz = center
    rows = []
    for j in range(stacks + 1):
        phi = math.pi * j / stacks - math.pi / 2
        row = []
        for i in range(slices):
            th = 2 * math.pi * i / slices
            k = 1.0 + (rng.uniform(-jitter, jitter) if rng and 0 < j < stacks else 0.0)
            row.append((cx + radii[0] * k * math.cos(phi) * math.cos(th),
                        cy + radii[1] * math.sin(phi),
                        cz + radii[2] * k * math.cos(phi) * math.sin(th)))
        rows.append(row)
    tris = []
    for j in range(stacks):
        for i in range(slices):
            a, b = rows[j][i], rows[j][(i + 1) % slices]
            c, d = rows[j + 1][(i + 1) % slices], rows[j + 1][i]
            tris.extend([(a, b, c), (a, c, d)])
    return tris


def cone_tris(base, radius, height, sides=9):
    bx, by, bz = base
    tris = []
    for i in range(sides):
        a, b = 2 * math.pi * i / sides, 2 * math.pi * (i + 1) / sides
        tris.append(((bx + radius * math.cos(a), by, bz + radius * math.sin(a)),
                     (bx, by + height, bz),
                     (bx + radius * math.cos(b), by, bz + radius * math.sin(b))))
    return tris


# ---------------------------------------------------------------------------
# Scene / Scena: niebo, morze chmur, wyspy, drzewa, rzezby
# ---------------------------------------------------------------------------
def sky_dome(radius=400.0):
    viz.clearcolor(.78, .84, .93)
    zenith, horizon, below = (.47, .62, .86), (.95, .89, .86), (.84, .87, .93)
    slices, rings = 24, 14
    for r in range(rings):
        e0 = -30 + r * (120.0 / rings)
        e1 = e0 + 120.0 / rings
        t = (e0 + e1) / 2.0
        if t >= 0:
            f = min(1.0, (t / 90.0) ** .6)
            col = tuple(horizon[i] + (zenith[i] - horizon[i]) * f for i in range(3))
        else:
            f = min(1.0, -t / 30.0)
            col = tuple(horizon[i] + (below[i] - horizon[i]) * f for i in range(3))
        tris = []
        for s in range(slices):
            a0, a1 = 2 * math.pi * s / slices, 2 * math.pi * (s + 1) / slices
            pts = []
            for e, a in ((e0, a0), (e0, a1), (e1, a1), (e1, a0)):
                er = math.radians(e)
                pts.append((radius * math.cos(er) * math.cos(a), radius * math.sin(er),
                            radius * math.cos(er) * math.sin(a)))
            tris.extend([(pts[0], pts[1], pts[2]), (pts[0], pts[2], pts[3])])
        mesh(tris, col)


def floating_island(center, radius, depth, rng, grass=(.47, .62, .38), rock=(.50, .44, .40)):
    cx, cy, cz = center
    n = 26
    rim = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = radius * rng.uniform(.88, 1.06)
        rim.append((cx + r * math.cos(a), cy, cz + r * math.sin(a), a, r))
    top = [((cx, cy, cz), (rim[i][0], cy, rim[i][2]), (rim[(i + 1) % n][0], cy, rim[(i + 1) % n][2]))
           for i in range(n)]
    mesh(top, grass)
    # Brzeg ziemi i skalny "korzen" wyspy.
    soil_y = cy - .28
    mid_y = cy - depth * .35
    tip = (cx + rng.uniform(-.2, .2) * radius, cy - depth, cz + rng.uniform(-.2, .2) * radius)
    ring_soil, ring_mid = [], []
    for x, y, z, a, r in rim:
        ring_soil.append((x, soil_y, z))
        rm = r * rng.uniform(.62, .80)
        ring_mid.append((cx + rm * math.cos(a), mid_y + rng.uniform(-.3, .3), cz + rm * math.sin(a)))
    soil, stone = [], []
    for i in range(n):
        j = (i + 1) % n
        a, b = (rim[i][0], cy, rim[i][2]), (rim[j][0], cy, rim[j][2])
        soil.extend([(a, b, ring_soil[j]), (a, ring_soil[j], ring_soil[i])])
        stone.extend([(ring_soil[i], ring_soil[j], ring_mid[j]), (ring_soil[i], ring_mid[j], ring_mid[i]),
                      (ring_mid[i], ring_mid[j], tip)])
    shaded(soil, (.42, .33, .24), (cx, cy - .14, cz))
    shaded(stone, rock, (cx, mid_y, cz))


def tree(position, height, rng):
    x, y, z = position
    shaded_box((x, y + height * .25, z), (.16, height * .5, .16), (.36, .29, .22))
    shade = rng.uniform(-.04, .04)
    for layer in range(3):
        r = height * (.30 - layer * .06)
        shaded(cone_tris((x, y + height * (.30 + layer * .17), z), r, height * .42),
               (.25 + shade, .45 + layer * .04 + shade, .32), (x, y + height * .5, z))


def sculpture(position, rng):
    """Mala rzezba-instalacja: stos geometrycznych bryl w czystych kolorach."""
    x, y, z = position
    palette = [(.86, .47, .33), (.93, .77, .40), (.36, .52, .74), (.85, .83, .78), (.55, .36, .52)]
    shaded_box((x, y + .25, z), (.7, .5, .7), (.78, .76, .72))
    h = y + .5
    for k in range(rng.randint(2, 4)):
        s = rng.uniform(.3, .65)
        h += s * .5
        col = rng.choice(palette)
        if k % 2:
            shaded(ellipsoid_tris((x, h, z), (s * .6, s * .5, s * .6), 10, 6), col, (x, h, z))
        else:
            shaded_box((x + rng.uniform(-.1, .1), h, z + rng.uniform(-.1, .1)), (s, s, s), col)
        h += s * .5


class Clouds(object):
    def __init__(self, rng):
        self.items = []
        for i in range(16):
            ang = rng.uniform(0, 360)
            dist = rng.uniform(22, 55)
            y = rng.uniform(-7, 9)
            nodes = []
            for k in range(rng.randint(3, 5)):
                c = (rng.uniform(-3, 3), rng.uniform(-.4, .5), rng.uniform(-1.5, 1.5))
                rx = rng.uniform(1.6, 3.2)
                tris = ellipsoid_tris(c, (rx, rx * .42, rx * .7), 10, 5, rng, .08)
                nodes.extend(shaded(tris, (.99, .98, .97), (0, -.3, 0), 4, .80))
            group = viz.addGroup()
            for node in nodes:
                node.setParent(group)
            self.items.append(dict(group=group, ang=ang, dist=dist, y=y,
                                   speed=rng.uniform(.25, .55) * rng.choice([-1, 1]),
                                   bob=rng.uniform(0, 6.28)))
        # Morze chmur ponizej wysp.
        tris = []
        for i in range(40):
            a = rng.uniform(0, 2 * math.pi)
            d = rng.uniform(18, 120)
            r = rng.uniform(8, 18)
            tris.extend(ellipsoid_tris((d * math.cos(a), -16, d * math.sin(a)), (r, r * .25, r * .8), 10, 4))
        shaded(tris, (.95, .95, .97), (0, -20, 0), 4, .82)
        self.time = 0.0
        self.update(0)

    def update(self, dt):
        # Bardzo wolny dryf (< 1 stopien/s): tlo zyje, ale nie wymusza ruchu widza.
        self.time += dt
        for c in self.items:
            c['ang'] += c['speed'] * dt
            a = math.radians(c['ang'])
            c['group'].setPosition([c['dist'] * math.sin(a), c['y'] + .25 * math.sin(.2 * self.time + c['bob']),
                                    c['dist'] * math.cos(a)])
            c['group'].setEuler([c['ang'], 0, 0])


# ---------------------------------------------------------------------------
# Artwork / Dzielo: "Horyzont albo oko" — wieloznaczna abstrakcja (wlasna praca)
# Obraz jest staly przez cala sesje: to "kotwica", a zmieniaja sie tylko oceny.
# ---------------------------------------------------------------------------
PAINT_CENTER = (0.0, 1.62, 4.0)
PAINT_W, PAINT_H = 2.4, 1.7


def _p(u, v, layer):
    cx, cy, cz = PAINT_CENTER
    return (cx + u, cy + v, cz - .004 - layer * .0025)


def paint_poly(points_uv, color, layer, alpha=1.0):
    c = (sum(p[0] for p in points_uv) / len(points_uv), sum(p[1] for p in points_uv) / len(points_uv))
    tris = []
    for i in range(len(points_uv)):
        a, b = points_uv[i], points_uv[(i + 1) % len(points_uv)]
        tris.append((_p(c[0], c[1], layer), _p(a[0], a[1], layer), _p(b[0], b[1], layer)))
    return mesh(tris, color, alpha)


def paint_ellipse(cu, cv, ru, rv, color, layer, alpha=1.0, n=36):
    return paint_poly([(cu + ru * math.cos(2 * math.pi * i / n), cv + rv * math.sin(2 * math.pi * i / n))
                       for i in range(n)], color, layer, alpha)


def paint_arc(cu, cv, r, a0, a1, width, color, layer, alpha=1.0, n=28):
    tris = []
    for i in range(n):
        t0 = math.radians(a0 + (a1 - a0) * i / n)
        t1 = math.radians(a0 + (a1 - a0) * (i + 1) / n)
        w0 = width * math.sin(math.pi * i / n) + .004
        w1 = width * math.sin(math.pi * (i + 1) / n) + .004
        p = [(cu + (r - w0) * math.cos(t0), cv + (r - w0) * math.sin(t0)),
             (cu + (r + w0) * math.cos(t0), cv + (r + w0) * math.sin(t0)),
             (cu + (r + w1) * math.cos(t1), cv + (r + w1) * math.sin(t1)),
             (cu + (r - w1) * math.cos(t1), cv + (r - w1) * math.sin(t1))]
        q = [_p(x, y, layer) for x, y in p]
        tris.extend([(q[0], q[1], q[2]), (q[0], q[2], q[3])])
    return mesh(tris, color, alpha)


def build_artwork():
    rng = random.Random(7)  # staly seed: obraz zawsze ten sam
    hw, hh = PAINT_W / 2, PAINT_H / 2
    # Tlo: pionowy gradient od gleboko fioletowego do ochry.
    top, mid, low = (.17, .19, .34), (.62, .42, .44), (.86, .62, .36)
    bands = 18
    for i in range(bands):
        v0 = -hh + PAINT_H * i / bands
        v1 = v0 + PAINT_H / bands
        f = (i + .5) / bands  # 0 = dol (ochra), 1 = gora (fiolet)
        col = tuple((low[k] + (mid[k] - low[k]) * f * 2) if f < .5 else (mid[k] + (top[k] - mid[k]) * (f - .5) * 2)
                    for k in range(3))
        paint_poly([(-hw, v0), (hw, v0), (hw, v1 + .002), (-hw, v1 + .002)], col, 0)
    # Pas "horyzontu" / "powieki".
    paint_poly([(-hw, -.16), (hw, -.10), (hw, .02), (-hw, -.03)], (.90, .80, .66), 1, .85)
    # Duza elipsa: slonce? oko?
    paint_ellipse(.18, -.06, .52, .30, (.95, .72, .38), 2)
    paint_ellipse(.18, -.06, .34, .20, (.98, .86, .58), 3)
    paint_ellipse(.21, -.05, .14, .14, (.20, .16, .25), 4)
    paint_ellipse(.25, -.01, .035, .035, (.97, .95, .90), 5)
    # Luki: fale? rzesy? brwi?
    for k, (r, col, w) in enumerate([(.62, (.88, .84, .76), .020), (.74, (.55, .36, .44), .015),
                                     (.86, (.92, .66, .48), .012)]):
        paint_arc(.18, -.20, r, 28, 152, w, col, 6 + k)
    paint_arc(.18, .10, .55, 205, 335, .018, (.30, .24, .36), 9)
    # Ciemna pionowa forma: drzwi? postac? cien?
    paint_poly([(-.86, -hh + .05), (-.55, -hh + .05), (-.52, .30), (-.70, .42), (-.88, .28)],
               (.12, .13, .20), 10, .92)
    paint_poly([(-.80, -.25), (-.61, -.25), (-.60, .18), (-.79, .20)], (.32, .26, .38), 11, .8)
    # Drobne plamy farby - slad gestu malarskiego.
    pal = [(.95, .85, .62), (.80, .46, .38), (.36, .42, .64), (.96, .93, .86), (.62, .30, .40), (.88, .66, .30)]
    for i in range(70):
        cu, cv = rng.uniform(-hw + .06, hw - .06), rng.uniform(-hh + .06, hh - .06)
        s = rng.uniform(.012, .05)
        ang = rng.uniform(0, math.pi)
        stretch = rng.uniform(1.0, 3.2)
        pts = []
        for j in range(9):
            a = 2 * math.pi * j / 9
            lx, ly = s * stretch * math.cos(a), s * .55 * math.sin(a) * rng.uniform(.8, 1.2)
            pts.append((cu + lx * math.cos(ang) - ly * math.sin(ang), cv + lx * math.sin(ang) + ly * math.cos(ang)))
        paint_poly(pts, rng.choice(pal), 12 + (i % 3), rng.uniform(.55, .95))
    # Rama i kamienna stela.
    cx, cy, cz = PAINT_CENTER
    fw = .07
    frame = (.60, .48, .30)
    shaded_box((cx, cy + hh + fw / 2, cz + .02), (PAINT_W + 2 * fw, fw, .08), frame)
    shaded_box((cx, cy - hh - fw / 2, cz + .02), (PAINT_W + 2 * fw, fw, .08), frame)
    shaded_box((cx - hw - fw / 2, cy, cz + .02), (fw, PAINT_H, .08), frame)
    shaded_box((cx + hw + fw / 2, cy, cz + .02), (fw, PAINT_H, .08), frame)
    shaded_box((cx, 1.45, cz + .22), (PAINT_W + .9, 2.9, .3), (.80, .77, .72))
    shaded_box((cx, .06, cz + .22), (PAINT_W + 1.4, .12, .9), (.70, .67, .63))


def build_scene():
    rng = random.Random(SEED)
    sky_dome()
    # Wyspa uczestnika (podloga y=0), obraz stoi na niej na wprost.
    floating_island((0, -.02, 1.6), 5.6, 6.5, rng)
    for x, z in [(-3.4, 3.6), (3.6, 4.2), (-3.9, -1.0), (2.8, -2.4)]:
        tree((x, -.02, z), rng.uniform(2.4, 3.3), rng)
    for i in range(14):
        a = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(1.6, 4.8)
        s = rng.uniform(.08, .22)
        x, z = d * math.cos(a), 1.6 + d * math.sin(a)
        if abs(x) < 1.0 and 0.0 < z < 4.6:   # nie zastawiaj widoku na obraz
            continue
        shaded(ellipsoid_tris((x, -.02 + s * .3, z), (s * 1.4, s * .7, s), 7, 4, rng, .15),
               (.62, .60, .57), (x, 0, z))
    # Dalsze wyspy - "galeria" wsrod chmur.
    others = [(-14, -2.0, 18, 3.5, True), (12, 1.0, 22, 4.0, True), (-24, 3.0, 5, 3.0, False),
              (22, -3.0, 7, 2.6, True), (-7, 6.0, 34, 5.0, False), (6, -6.0, 13, 2.2, False),
              (2, 4.0, -22, 4.2, True), (-18, -1.0, -14, 3.0, False), (17, 2.5, -15, 3.4, False)]
    for x, y, z, r, art in others:
        floating_island((x, y, z), r, r * 1.6, rng)
        for k in range(rng.randint(1, 3)):
            a, d = rng.uniform(0, 2 * math.pi), rng.uniform(.3, .65) * r
            tree((x + d * math.cos(a), y, z + d * math.sin(a)), rng.uniform(1.8, 3.0), rng)
        if art:
            sculpture((x, y, z), rng)
    build_artwork()
    return Clouds(rng)


scene_clouds = build_scene()


# ---------------------------------------------------------------------------
# Sound / Dzwiek (wlasne pliki WAV w ./sounds, wygenerowane skryptem generuj_dzwieki.py)
# ---------------------------------------------------------------------------
def load_sound(name, volume, loop=False):
    if not SOUND:
        return None
    path = os.path.join(HERE, 'sounds', name)
    try:
        if not os.path.exists(path):
            raise IOError('missing ' + path)
        snd = viz.addAudio(path)
        snd.volume(volume)
        if loop:
            snd.loop(viz.ON)
        return snd
    except Exception as exc:
        print('Sound unavailable / Brak dzwieku:', name, exc)
        return None


def sound_call(snd, action):
    if snd is None:
        return
    try:
        getattr(snd, action)()
    except Exception as exc:
        print('Sound error / Blad dzwieku:', action, exc)


# ---------------------------------------------------------------------------
# Opinion cards / Karty opinii - pojawiaja sie i odplywaja jak chmury
# ---------------------------------------------------------------------------
class OpinionCard(object):
    W, H = 1.55, .62

    def __init__(self, title, body, position):
        x, y, z = position
        w, h = self.W / 2, self.H / 2
        self.group = viz.addGroup()
        self.plate = quad((-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0), (.97, .96, .95))
        self.edge = quad((-w - .02, -h - .02, .004), (w + .02, -h - .02, .004),
                         (w + .02, h + .02, .004), (-w - .02, h + .02, .004), (.70, .74, .84))
        self.title = viz.addText3D(title)
        self.title.alignment(viz.ALIGN_CENTER_CENTER)
        self.title.setPosition([0, h - .10, -.01])
        self.title.setScale([.055, .055, .055])
        self.title.color(.45, .50, .64)
        self.body = viz.addText3D(body)
        self.body.alignment(viz.ALIGN_CENTER_CENTER)
        self.body.setPosition([0, -.06, -.01])
        self.body.setScale([.062, .062, .062])
        self.body.color(.20, .22, .30)
        self.parts = [self.plate, self.edge, self.title, self.body]
        for node in self.parts:
            node.disable(viz.LIGHTING)
            node.setParent(self.group)
        self.base = [x, y, z]
        self.group.setPosition(self.base)
        self.group.setEuler([math.degrees(math.atan2(x, z)), 0, 0])  # przodem do widza
        self.state, self.t = 'HIDDEN', 0.0
        self.group.visible(False)

    def visible_now(self):
        return self.state in ('IN', 'HOLD')

    def set_alpha(self, a):
        for node in self.parts:
            node.alpha(max(0.0, min(1.0, a)))

    def show(self):
        if self.state == 'HIDDEN':
            self.state, self.t = 'IN', 0.0
            self.group.visible(True)
            self.set_alpha(0)
            return True
        return False

    def drift_away(self):
        if self.visible_now():
            self.state, self.t = 'OUT', 0.0
            return True
        return False

    def hide_now(self):
        self.state, self.t = 'HIDDEN', 0.0
        self.group.visible(False)
        self.group.setPosition(self.base)

    def update(self, dt):
        if self.state == 'HIDDEN':
            return
        self.t += dt
        x, y, z = self.base
        bob = .03 * math.sin(self.t * .6)
        if self.state == 'IN':
            self.set_alpha(self.t / FADE_IN)
            self.group.setPosition([x, y + bob, z])
            if self.t >= FADE_IN:
                self.state, self.t = 'HOLD', 0.0
        elif self.state == 'HOLD':
            self.set_alpha(1)
            self.group.setPosition([x, y + bob, z])
            if self.t >= OPINION_HOLD:
                self.drift_away()
        elif self.state == 'OUT':
            f = min(1.0, self.t / FADE_OUT)
            self.set_alpha(1 - f)
            side = 1 if x >= 0 else -1
            self.group.setPosition([x + side * .9 * f, y + .6 * f + bob, z + .5 * f])
            if f >= 1:
                self.hide_now()


# ---------------------------------------------------------------------------
# Experience / Przebieg: WPROWADZENIE -> CWICZENIE -> ZAKONCZENIE
# ---------------------------------------------------------------------------
HINT = ('ENTER/A start   O/spust: puść opinię   P: pauza   E/B: koniec   '
        'R: od początku   M: dźwięk   H: napisy   ESC: wyjście')


class Experience(object):
    CARD_POSITIONS = [(2.05, 2.0, 3.2), (-2.05, 1.8, 3.2), (2.0, 1.15, 3.1)]

    def __init__(self):
        self.cards = [OpinionCard(t, b, p) for (t, b), p in zip(OPINIONS, self.CARD_POSITIONS)]
        self.board = quad((-1.45, -.33, 0), (1.45, -.33, 0), (1.45, .33, 0), (-1.45, .33, 0), (.16, .19, .28))
        self.board.setPosition([0, .42, 3.05])  # gorna krawedz ponizej obrazu
        self.board.alpha(.88)
        self.header = self._text([0, .67, 3.03], .05, (.98, .80, .55))
        self.text = self._text([0, .44, 3.03], .056, (.96, .94, .86))
        self.hint = self._text([0, .16, 3.03], .028, (.72, .76, .84))
        self.hint.message(HINT)
        self.show_text = True
        self.last = None
        self.ambient = load_sound('ambient_wiatr.wav', AMBIENT_VOLUME, loop=True)
        self.chime = load_sound('dzwonek.wav', CHIME_VOLUME)
        self.muted = False
        sound_call(self.ambient, 'play')
        self.reset()

    def _text(self, pos, scale, color):
        node = viz.addText3D('')
        node.alignment(viz.ALIGN_CENTER_CENTER)
        node.setPosition(pos)
        node.setScale([scale, scale, scale])
        node.color(*color)
        node.disable(viz.LIGHTING)
        return node

    # --- stan / state -------------------------------------------------------
    def reset(self):
        self.running = self.finished = self.paused = False
        self.elapsed = 0.0
        self.stage = 'IDLE'
        self.shown = 0
        self.cleared = False
        self.feedback_until = -1.0
        for card in self.cards:
            card.hide_now()
        self.refresh()

    def start(self):
        self.reset()
        self.running = True
        self.stage = 'INTRO'
        self.refresh()

    def finish(self):
        self.running, self.paused, self.finished = False, False, True
        self.stage = 'DONE'
        for card in self.cards:
            card.drift_away()
        self.refresh()

    def toggle_pause(self):
        if not self.running:
            return
        self.paused = not self.paused
        marker(6 if self.paused else 7, 'PAUSE' if self.paused else 'RESUME')
        self.refresh()

    # --- opinie / opinions ----------------------------------------------------
    def show_next(self):
        """Pokazuje kolejna opinie (wg planu albo klawisz N dla prowadzacego)."""
        if not self.running or self.paused or self.cleared or self.shown >= len(self.cards):
            return
        for card in self.cards[:self.shown]:
            card.drift_away()
        if self.cards[self.shown].show():
            sound_call(self.chime, 'play')
            marker(10 + self.shown, 'OPINION_%d' % (self.shown + 1))
            self.shown += 1

    def release(self):
        """Uczestnik swiadomie 'puszcza' widoczna opinie (O / spust)."""
        if not self.running or self.paused:
            return
        for i in reversed(range(self.shown)):
            if self.cards[i].drift_away():
                marker(13 + i, 'OPINION_%d_RELEASED' % (i + 1))
                self.feedback_until = self.elapsed + RELEASE_FEEDBACK
                return

    def clear_opinions(self):
        if not self.cleared:
            self.cleared = True
            for card in self.cards:
                card.drift_away()
            marker(20, 'OPINIONS_CLEARED')

    # --- widok / view -----------------------------------------------------
    def toggle_text(self):
        self.show_text = not self.show_text
        for node in (self.board, self.header, self.text, self.hint):
            node.visible(self.show_text)

    def toggle_sound(self):
        self.muted = not self.muted
        sound_call(self.ambient, 'pause' if self.muted else 'play')

    def message(self):
        e = self.elapsed
        if self.stage == 'IDLE':
            return ('Wyspa nad ocenami',
                    'Krótkie ćwiczenie z obrazem, ok. 5 minut.\nMożesz siedzieć lub stać – nie trzeba nigdzie chodzić.\n'
                    'ENTER lub A – zacznij.')
        if self.stage == 'DONE':
            return ('Koniec',
                    'Dziękuję za udział.\nObraz przez cały czas był taki sam.\nENTER/A – jeszcze raz,   ESC – wyjście.')
        if self.paused:
            return ('Pauza',
                    'Ćwiczenie jest wstrzymane.\nP – wróć do ćwiczenia.\nE lub B – zakończ,   R – od początku.')
        if self.stage == 'INTRO':
            head = '1/3 · Wprowadzenie'
            if e < INTRO_END / 3:
                return head, ('Witaj na wyspie ponad chmurami.\nNie musisz nigdzie iść – wystarczy patrzeć.\n'
                              'W każdej chwili możesz przerwać: E lub B.')
            if e < INTRO_END * 2 / 3:
                return head, ('Przed Tobą jeden obraz. Do końca się nie zmieni.\nObok pojawią się cudze opinie o nim.\n'
                              'Gdy zechcesz, puść opinię: O lub spust.')
            return head, ('Rozejrzyj się spokojnie: niebo, chmury, wyspy.\nOddychaj tak, jak jest Ci wygodnie.\n'
                          'Za chwilę zaczniemy.')
        if self.stage == 'EXERCISE':
            head = '2/3 · Ćwiczenie'
            if e < self.feedback_until:
                return head, 'Opinia odpływa.\nObraz zostaje taki sam.\nWróć uwagą do jego kolorów i kształtów.'
            if self.cleared:
                return head, ('Opinie odpłynęły.\nPopatrz na sam obraz, bez cudzych słów.\n'
                              'Co widzisz teraz? „Nie wiem” też jest w porządku.')
            if self.shown == 0:
                return head, ('Popatrz na obraz.\nZnajdź jeden szczegół: kolor, linię albo plamę.\n'
                              'Nie musisz go oceniać ani rozumieć.')
            if any(c.visible_now() for c in self.cards):
                return head, ('Obok pojawiła się opinia. Przeczytaj ją spokojnie.\nZauważ, co robi z Twoim patrzeniem.\n'
                              'Możesz ją puścić (O / spust) albo poczekać, aż odpłynie.')
            return head, ('Opinia odpłynęła, obraz został.\nWróć do patrzenia na niego.\n'
                          'Może przyjść kolejna myśl – to w porządku.')
        head = '3/3 · Zakończenie'
        if e < CLOSING_START + (SESSION_SECONDS - CLOSING_START) / 2:
            return head, ('Twoje własne oceny też przychodzą i odchodzą.\nNie musisz się z nimi zgadzać ani z nimi walczyć.\n'
                          'Możesz je zauważyć i wrócić do tego, co widzisz.')
        return head, ('Za chwilę koniec.\nZauważ swoje ciało i miejsce, w którym jesteś.\n'
                      'Możesz zdjąć gogle we własnym tempie.')

    def refresh(self):
        msg = self.message()
        if msg != self.last:
            self.header.message(msg[0])
            self.text.message(msg[1])
            self.last = msg

    def update(self, dt):
        if self.paused:
            self.refresh()
            return
        for card in self.cards:
            card.update(dt)
        if self.running:
            self.elapsed = min(SESSION_SECONDS, self.elapsed + dt)
            e = self.elapsed
            if self.stage == 'INTRO' and e >= INTRO_END:
                self.stage = 'EXERCISE'
                marker(30, 'EXERCISE_START')
            if self.stage == 'EXERCISE':
                while self.shown < len(OPINION_TIMES) and e >= OPINION_TIMES[self.shown] and not self.cleared:
                    before = self.shown
                    self.show_next()
                    if self.shown == before:
                        break
                if e >= CLEAR_TIME:
                    self.clear_opinions()
                if e >= CLOSING_START:
                    self.clear_opinions()
                    self.stage = 'CLOSING'
                    marker(40, 'CLOSING_START')
        self.refresh()



# ---------------------------------------------------------------------------
# BIOPAC FOOTER / STOPKA BIOPAC (z template/main.py, GPL-3.0; dodano markery 6-40)
# NDT: WorldViz biopacndt. TTL: physical parallel port via vizparallel.
# ---------------------------------------------------------------------------
from collections import deque

server = None
ttl = None
marker_failed = False
ttl_queue = deque()
ttl_state = 'IDLE'
ttl_deadline = 0.0


def marker_error(exc):
    global marker_failed, ttl_state
    marker_failed = True
    ttl_queue.clear()
    ttl_state = 'IDLE'
    print('MARKER ERROR / BLAD MARKERA:', MARKER_MODE, exc)
    if ttl is not None:
        try:
            ttl.write(0, TTL_PORT)
        except Exception as reset_error:
            print('TTL ZERO FAILED / BLAD ZEROWANIA:', reset_error)


if MARKER_MODE not in ('OFF', 'TTL', 'NDT'):
    raise ValueError('MARKER_MODE must be OFF, TTL or NDT')

try:
    if MARKER_MODE == 'NDT':
        import biopacndt
        server = biopacndt.AcqNdtQuickConnect()
        if server is None:
            raise RuntimeError('No AcqKnowledge server / Brak serwera')
    elif MARKER_MODE == 'TTL':
        if type(TTL_PORT) is not int or TTL_PORT <= 0:
            raise ValueError('Set verified TTL_PORT / Ustaw sprawdzony TTL_PORT')
        if TTL_PULSE_SECONDS <= 0 or TTL_GAP_SECONDS <= 0:
            raise ValueError('TTL times must be positive / Czasy TTL musza byc dodatnie')
        import vizparallel
        ttl = vizparallel
        ttl.write(0, TTL_PORT)
    print('MARKER MODE / TRYB:', MARKER_MODE, '(verify recording / sprawdz zapis)')
except Exception as exc:
    marker_error(exc)


def ttl_tick():
    global ttl_state, ttl_deadline
    if MARKER_MODE != 'TTL' or marker_failed:
        return
    now = time.monotonic()
    try:
        if ttl_state == 'HIGH' and now >= ttl_deadline:
            ttl.write(0, TTL_PORT)
            ttl_state = 'GAP'
            ttl_deadline = time.monotonic() + TTL_GAP_SECONDS
        elif ttl_state == 'GAP' and now >= ttl_deadline:
            ttl_state = 'IDLE'
        if ttl_state == 'IDLE' and ttl_queue:
            code, name = ttl_queue.popleft()
            ttl.write(code, TTL_PORT)
            sent = time.monotonic()
            ttl_state = 'HIGH'
            ttl_deadline = sent + TTL_PULSE_SECONDS
            print('TTL WRITE / ZAPIS', sent, code, name)
    except Exception as exc:
        marker_error(exc)


def marker(code, name):
    if type(code) is not int or not 1 <= code <= 255:
        raise ValueError('Marker code must be 1..255 / Kod musi byc 1..255')
    print('MARKER REQUEST / ZADANIE', time.monotonic(), MARKER_MODE, code, name)
    if MARKER_MODE == 'OFF':
        return
    if marker_failed:
        print('NOT SENT / NIE WYSLANO:', code, name)
        return
    if MARKER_MODE == 'NDT':
        try:
            server.insertGlobalEvent('stimulus', str(code), name)
        except Exception as exc:
            marker_error(exc)
    else:
        ttl_queue.append((code, name))
        if ttl_state == 'IDLE':
            ttl_tick()
        else:
            print('TTL QUEUED / W KOLEJCE:', code, name)


def marker_shutdown():
    if MARKER_MODE == 'TTL' and ttl is not None:
        if ttl_state == 'HIGH' or ttl_queue:
            print('TTL interrupted / Przerwany impuls lub kolejka:', len(ttl_queue))
        ttl_queue.clear()
        try:
            ttl.write(0, TTL_PORT)
        except Exception as exc:
            marker_error(exc)


experience = Experience()
started = None
closing = False


def start():
    global started
    if not closing and started is None:
        started = time.monotonic()
        experience.start()
        marker(1, 'START')


def end():
    global started
    if started is not None:
        started = None
        experience.finish()
        marker(2, 'END')


def abort():
    global started
    if started is not None:
        started = None
        marker(4, 'ABORT')


def reset():
    if closing:
        return
    abort()
    home()
    experience.reset()
    marker(5, 'RESET')


def test_marker():
    if not closing:
        marker(3, 'TEST')


def release_opinion():
    if not closing:
        experience.release()


def next_opinion():
    # Dla prowadzacego / testu: od razu kolejna opinia.
    if not closing:
        experience.show_next()


def pause():
    if not closing:
        experience.toggle_pause()


def update():
    ttl_tick()
    if closing:
        if marker_failed or (ttl_state == 'IDLE' and not ttl_queue):
            viz.quit()
        return
    dt = min(max(viz.getFrameElapsed(), 0.0), .1)
    look()
    buttons.update()
    scene_clouds.update(0.0 if experience.paused else dt)
    experience.update(dt)
    if started is not None and experience.elapsed >= SESSION_SECONDS:
        end()


buttons = ControllerButtons(display, [
    ('CONTROLLER_A_BUTTON', start),
    ('CONTROLLER_TRIGGER_BUTTON', release_opinion),
    ('CONTROLLER_B_BUTTON', end),
])
vizact.onkeydown(viz.KEY_RETURN, start)
vizact.onkeydown('o', release_opinion)
vizact.onkeydown('n', next_opinion)
vizact.onkeydown('p', pause)
vizact.onkeydown(' ', test_marker)
vizact.onkeydown('e', end)
vizact.onkeydown('r', reset)
vizact.onkeydown('h', experience.toggle_text)
vizact.onkeydown('m', experience.toggle_sound)
vizact.onkeydown(viz.KEY_HOME, home)


def request_exit():
    global closing
    if closing:
        return
    closing = True
    abort()


def on_exit():
    if not closing:
        abort()
    marker_shutdown()


vizact.onkeydown(viz.KEY_ESCAPE, request_exit)
viz.callback(viz.EXIT_EVENT, on_exit)
vizact.onupdate(0, update)
print('ENTER/A: START | O/trigger: RELEASE OPINION | N: next opinion | P: pause | SPACE: TEST | '
      'E/B: END | R: RESET | M: sound | H: text | HOME: view | ESC: exit')
