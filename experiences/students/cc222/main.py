# -*- coding: utf-8 -*-
# Copyright (c) 2026 cc222
# SPDX-License-Identifier: GPL-3.0-only
# Project: Lot uwagi (Flight of Attention)
#
# Na podstawie przykładu „Liście na strumieniu – alfa 0.1”
# (examples/leaves_on_stream, XR Living Lab IP PAN, GPL-3.0).
# Zmodyfikowano 2026-12-10: proceduralne obrazy, ćwiczenie „Powrót do kotwicy”.
# Zmodyfikowano 2026-12-11: lot szybowcem sterowanym wzrokiem nad nieskończoną
# krainą z szumu Perlina: biomy, miasta z wieżowcami, wsie, mosty; teren
# w stylu low-poly i land art (wzory w zbożu, ryty naskalne, piasek zen, wzory
# w śniegu, kamienne kręgi, labirynty, tulipany) jako element artystyczny;
# pory dnia, szum wiatru; szklany kokpit;
# lot włączany i wyłączany SPACJĄ; ćwiczenie inspirowane „Blisko–daleko” (nr 3).
"""Lot uwagi — wersja robocza 0.3 / WorldViz Vizard 8 / Windows.

Uruchom F5 w Vizardzie. Nie wymaga modeli, tekstur ani bibliotek zewnętrznych.

Szybowiec leci tam, gdzie patrzysz. SPACJA (lub spust) włącza lot, kolejne
naciśnięcie łagodnie zatrzymuje szybowiec w powietrzu. Kraina nie ma końca:
teren powstaje wokół szybowca w trakcie lotu. Nie da się rozbić: przy
przeszkodzie szybowiec zwalnia i łagodnie się wznosi.

Desktop: ENTER start; SPACJA lot / zawis; P pauza; R nowa sesja; H napisy;
V winieta komfortu; klik w okno + mysz (prawy przycisk/TAB oddaje kursor)
lub strzałki: rozglądanie; HOME: widok na wprost; ESC: wyjście.
Quest 3 (OpenXR, PC VR): A start, spust lot / zawis, B pauza; rozglądanie
głową. Zalecana pozycja siedząca. Każde uruchomienie to inny świat
(stały świat: FIXED_SEED).

Nie zapisuje danych użytkownika. Prototyp, nie zwalidowana interwencja.
"""
import math
import os
import random
import struct
import tempfile
import time
import wave
import viz
import vizact
import vizinput


def start_display():
    choice = vizinput.choose('Display mode / Tryb wyswietlania',
                             ['Desktop / Monitor', 'VR / Gogle (OpenXR)'])
    viz.setMultiSample(4)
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
            # Węzeł nawigacji: szybowiec przesuwa ten węzeł, głowa jest śledzona
            # względem niego. Węzeł się NIE obraca, więc obraz nigdy nie skręca
            # bez ruchu głowy uczestnika.
            nav = viz.addGroup()
            link = viz.link(nav, viz.MainView)
            link.preMultLinkable(head)
            print('VR / Gogle: OpenXR')
            return ('VR', openxr, client, hmd, nav)
        except Exception as exc:
            if hmd is not None:
                try:
                    hmd.remove()
                except Exception:
                    pass
            print('VR failed; desktop fallback / Blad VR; tryb desktop:', exc)
    viz.mouse.setOverride(viz.ON)
    viz.MainWindow.fov(70)
    print('Desktop / Monitor')
    return ('DESKTOP', None, None, None, None)


class ControllerButtons:
    """Nowe naciśnięcia (bindings) i stan przytrzymania (held) prawego kontrolera."""

    def __init__(self, display, bindings, held_names=()):
        self.mode, self.xr, self.client = display[0], display[1], display[2]
        self.bindings = bindings
        self.names = [name for name, callback in bindings] + list(held_names)
        self.state = {}
        self.previous = None
        self.warned = False

    def held(self, name):
        return self.state.get(name, False)

    def update(self):
        if self.mode != 'VR':
            return
        try:
            if self.client.getSessionState() != self.xr.SESSION_STATE_FOCUSED:
                self.previous, self.state = None, {}
                return
            right = self.xr.getRightHand()
            if right is None:
                self.previous, self.state = None, {}
                return
            self.state = dict((name, bool(right.getInputState(getattr(self.xr, name))))
                              for name in self.names)
        except Exception as exc:
            self.previous, self.state = None, {}
            if not self.warned:
                print('Controller unavailable; use keyboard / Kontroler niedostepny; uzyj klawiatury:', exc)
                self.warned = True
            return
        current = [self.state[name] for name, callback in self.bindings]
        previous = self.previous
        self.previous = current
        if previous is not None:
            for i, pressed in enumerate(current):
                if pressed and not previous[i]:
                    self.bindings[i][1]()


# PARAMETRY: metry, sekundy, stopnie.
# Każde uruchomienie losuje nowy świat. Aby powtórzyć ten sam świat (np. w badaniu),
# wpisz liczbę wypisaną w konsoli: FIXED_SEED = 123456.
FIXED_SEED = None
SEED = FIXED_SEED if FIXED_SEED is not None else random.SystemRandom().randrange(1, 1000000)
# Ile „ludzkiej ręki” w krajobrazie (wybór suwakiem przed startem).
ART_LEVELS = [
    'Sam teren',
    'Wsie i mosty',
    'Land art: kamienie, ryty, wzory w zbożu',
    'Miasta z wieżowcami',
    'Ogrody: labirynty, pola tulipanów',
]
DEFAULT_ART_LEVEL = 3
SESSION_SECONDS = 300.0
CRUISE_SPEED = 9.0          # m/s – celowo wolno (szybowiec, nie myśliwiec)
ACCELERATION = 1.8          # m/s² – łagodny start
DECELERATION = 3.0          # m/s² – łagodne zatrzymanie po puszczeniu przycisku
MAX_TURN_RATE = 22.0        # °/s – jak szybko szybowiec skręca za wzrokiem
MAX_CLIMB_ANGLE = 18.0      # ° – ograniczenie wznoszenia i opadania
PITCH_DEAD_ZONE = 10.0      # ° – lekkie spojrzenie w dół/górę nie zmienia wysokości
CLEARANCE = 18.0            # m – minimalna wysokość nad terenem, drzewami i dachami
OBSTACLE_MARGIN = 10.0      # m – poziomy margines wokół przeszkód
CORRECTION_CLIMB = 5.0      # m/s – łagodne wznoszenie przy przeszkodzie
MAX_ALTITUDE = 200.0
START_HEADING = 0.0         # na północ (+z)
EYE_HEIGHT = 1.2            # wysokość oczu w kokpicie (desktop)
MOUSE_SENSITIVITY = 0.15
VIGNETTE_MAX = 0.6          # maks. krycie winiety komfortu

WIND_VOLUME = 1.0           # głośność szumu wiatru (0 – bez dźwięku)

# Pory dnia: słońce (kierunek DO słońca), niebo, barwa światła, mgła, woda, chmury.
# Start (kurs 0°) patrzy na +z, więc niskie słońce stoi przed szybowcem.
TIMES_OF_DAY = [
    dict(name='Dzień', sun=(-.42, .80, -.43), horizon=(.80, .86, .90), zenith=(.42, .62, .86),
         light=(1.0, 1.0, 1.0), ambient=.58, direct=.52, fog=(450, 1650), water=(.26, .50, .62),
         cloud=((1, 1, 1), (.80, .84, .90)), sun_color=(1.0, .98, .90), glow=(.96, .94, .86), glow_k=.30),
    dict(name='Złota godzina', sun=(-.45, .30, .84), horizon=(.97, .82, .62), zenith=(.46, .60, .83),
         light=(1.10, .95, .78), ambient=.60, direct=.55, fog=(420, 1600), water=(.32, .48, .56),
         cloud=((1, .93, .82), (.86, .76, .74)), sun_color=(1.0, .92, .66), glow=(1.0, .82, .56), glow_k=.60),
    dict(name='Zachód słońca', sun=(-.30, .11, .95), horizon=(.98, .64, .46), zenith=(.34, .40, .66),
         light=(1.14, .84, .70), ambient=.64, direct=.50, fog=(380, 1500), water=(.30, .36, .50),
         cloud=((1, .80, .66), (.64, .52, .64)), sun_color=(1.0, .80, .50), glow=(1.0, .60, .40), glow_k=.75),
    dict(name='Mglisty poranek', sun=(.62, .36, .70), horizon=(.87, .87, .88), zenith=(.66, .74, .83),
         light=(.98, .98, 1.0), ambient=.68, direct=.42, fog=(170, 1000), water=(.42, .54, .60),
         cloud=((1, 1, 1), (.88, .90, .93)), sun_color=(1.0, .97, .90), glow=(.97, .95, .90), glow_k=.40),
]
DEFAULT_TIME_OF_DAY = None  # None – losowa pora przy każdym uruchomieniu; albo numer 0–3


def apply_time_of_day(index):
    """Ustawia globalne barwy i słońce (używa ich wypalone oświetlenie)."""
    global TOD, SUN, HORIZON, ZENITH, LIGHT, AMBIENT, DIRECT
    TOD = TIMES_OF_DAY[index]
    l = math.sqrt(sum(c * c for c in TOD['sun']))
    SUN = tuple(c / l for c in TOD['sun'])
    HORIZON, ZENITH = TOD['horizon'], TOD['zenith']
    LIGHT, AMBIENT, DIRECT = TOD['light'], TOD['ambient'], TOD['direct']


TOD_INDEX = (DEFAULT_TIME_OF_DAY if DEFAULT_TIME_OF_DAY is not None
             else random.SystemRandom().randrange(len(TIMES_OF_DAY)))
apply_time_of_day(TOD_INDEX)

# Świat nieskończony: fragmenty 256 × 256 m po 16 × 16 komórek (16 m).
CHUNK_SIZE = 256.0
CHUNK_CELLS = 16
VIEW_CHUNKS = 6             # promień widocznego terenu (w fragmentach)
DETAIL_CHUNKS = 3           # promień, w którym rosną drzewa
GEN_BUDGET = 0.004          # s na klatkę na budowę nowych fragmentów
WATER_LEVEL = 0.0


# ---------- Proste bryły ----------

def mesh(triangles, color):
    viz.startLayer(viz.TRIANGLES)
    for tri in triangles:
        for point in tri:
            viz.vertex(point)
    node = viz.endLayer()
    node.color(color)
    node.disable(viz.LIGHTING)
    node.disable(viz.CULL_FACE)
    return node


def quad(a, b, c, d, color):
    return mesh([(a, b, c), (a, c, d)], color)


def box(position, size, color):
    x, y, z = [s * .5 for s in size]
    p = [(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
         (-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    faces = [(0,1,2,3),(4,7,6,5),(0,4,5,1),
             (3,2,6,7),(0,3,7,4),(1,5,6,2)]
    triangles = []
    for a,b,c,d in faces:
        triangles.extend([(p[a],p[b],p[c]), (p[a],p[c],p[d])])
    node = mesh(triangles, color)
    node.setPosition(position)
    return node


def rect(x0, y0, x1, y1, z, color):
    # Prostokąt w płaszczyźnie obrazu (x–y), z < 0 = bliżej widza.
    return quad((x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z), color)


def disc(cx, cy, r, z, color, segments=20):
    triangles = []
    for i in range(segments):
        a, b = i * math.tau / segments, (i+1) * math.tau / segments
        triangles.append(((cx,cy,z),
                          (cx+r*math.cos(a),cy+r*math.sin(a),z),
                          (cx+r*math.cos(b),cy+r*math.sin(b),z)))
    return mesh(triangles, color)


def annulus(r0, r1, z, color, segments=48):
    triangles = []
    for i in range(segments):
        a, b = i * math.tau / segments, (i+1) * math.tau / segments
        p0 = (r0*math.cos(a), r0*math.sin(a), z)
        p1 = (r1*math.cos(a), r1*math.sin(a), z)
        p2 = (r1*math.cos(b), r1*math.sin(b), z)
        p3 = (r0*math.cos(b), r0*math.sin(b), z)
        triangles.extend([(p0, p1, p2), (p0, p2, p3)])
    return mesh(triangles, color)


# ---------- Szum i narzędzia ----------

def clamp01(t):
    return 0.0 if t < 0 else 1.0 if t > 1 else t


def smoothstep(e0, e1, x):
    t = clamp01((x - e0) / (e1 - e0))
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def shade(color, normal):
    """Wypalone oświetlenie: światło otoczenia + słońce (Lambert)."""
    lam = max(0.0, normal[0]*SUN[0] + normal[1]*SUN[1] + normal[2]*SUN[2])
    s = AMBIENT + DIRECT * lam
    return (min(1.0, color[0] * s * LIGHT[0]), min(1.0, color[1] * s * LIGHT[1]),
            min(1.0, color[2] * s * LIGHT[2]))


def face_normal(a, b, c):
    ux, uy, uz = b[0]-a[0], b[1]-a[1], b[2]-a[2]
    vx, vy, vz = c[0]-a[0], c[1]-a[1], c[2]-a[2]
    nx, ny, nz = uy*vz - uz*vy, uz*vx - ux*vz, ux*vy - uy*vx
    n = math.sqrt(nx*nx + ny*ny + nz*nz) or 1.0
    if ny < 0:                       # zawsze „na zewnątrz/w górę”
        nx, ny, nz = -nx, -ny, -nz
    return (nx/n, ny/n, nz/n)


class Perlin(object):
    """Klasyczny szum gradientowy 2D (Perlin), deterministyczny dla SEED."""

    def __init__(self, seed):
        rng = random.Random(seed)
        p = list(range(256))
        rng.shuffle(p)
        self.p = p + p
        self.g = []
        for i in range(256):
            a = rng.uniform(0, math.tau)
            self.g.append((math.cos(a), math.sin(a)))

    def __call__(self, x, y):
        xi, yi = math.floor(x), math.floor(y)
        xf, yf = x - xi, y - yi
        xi, yi = int(xi) & 255, int(yi) & 255
        p, g = self.p, self.g
        u = xf * xf * xf * (xf * (xf * 6 - 15) + 10)
        v = yf * yf * yf * (yf * (yf * 6 - 15) + 10)
        a, b = p[xi] + yi, p[xi + 1] + yi
        g00, g10, g01, g11 = g[p[a]], g[p[b]], g[p[a + 1]], g[p[b + 1]]
        n00 = g00[0] * xf + g00[1] * yf
        n10 = g10[0] * (xf - 1) + g10[1] * yf
        n01 = g01[0] * xf + g01[1] * (yf - 1)
        n11 = g11[0] * (xf - 1) + g11[1] * (yf - 1)
        nx0 = n00 + (n10 - n00) * u
        nx1 = n01 + (n11 - n01) * u
        return nx0 + (nx1 - nx0) * v


def fbm(noise, x, z, octaves):
    total, amp, freq = 0.0, 1.0, 1.0
    for i in range(octaves):
        total += amp * noise(x * freq, z * freq)
        freq *= 2.03
        amp *= .5
    return total


def ridged(noise, x, z, octaves):
    total, amp, freq, norm = 0.0, 1.0, 1.0, 0.0
    for i in range(octaves):
        r = 1 - abs(noise(x * freq, z * freq)) * 1.4
        total += amp * r * r
        norm += amp
        freq *= 2.1
        amp *= .5
    return clamp01((total / norm - .25) / .75)


class MeshBatch(object):
    """Zbiera trójkąty z kolorami wierzchołków i buduje z nich jeden węzeł.
    Mniej węzłów = szybsze rysowanie tysięcy drzew i budynków."""

    def __init__(self):
        self.data = []

    def tri(self, a, b, c, ca, cb=None, cc=None):
        self.data.append((a, b, c, ca, cb or ca, cc or ca))

    def shaded_tri(self, a, b, c, color):
        col = shade(color, face_normal(a, b, c))
        self.data.append((a, b, c, col, col, col))

    def shaded_box(self, center, size, color, top_color=None):
        cx, cy, cz = center
        x, y, z = size[0] / 2.0, size[1] / 2.0, size[2] / 2.0
        p = [(cx-x,cy-y,cz-z),(cx+x,cy-y,cz-z),(cx+x,cy+y,cz-z),(cx-x,cy+y,cz-z),
             (cx-x,cy-y,cz+z),(cx+x,cy-y,cz+z),(cx+x,cy+y,cz+z),(cx-x,cy+y,cz+z)]
        faces = [((0,1,2,3),(0,0,-1)), ((4,7,6,5),(0,0,1)), ((3,2,6,7),(0,1,0)),
                 ((0,3,7,4),(-1,0,0)), ((1,5,6,2),(1,0,0))]   # bez spodu
        for (a, b, c, d), n in faces:
            base = top_color if (n[1] > 0 and top_color) else color
            col = shade(base, n)
            self.data.append((p[a], p[b], p[c], col, col, col))
            self.data.append((p[a], p[c], p[d], col, col, col))

    def beam(self, p0, p1, thick, color):
        """Cienka belka (lina, kabel) między dwoma dowolnymi punktami."""
        dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        l = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
        d = (dx / l, dy / l, dz / l)
        up = (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0)
        a = (d[1] * up[2] - d[2] * up[1], d[2] * up[0] - d[0] * up[2], d[0] * up[1] - d[1] * up[0])
        al = math.sqrt(sum(c * c for c in a)) or 1.0
        a = tuple(c / al * thick for c in a)
        b = (d[1] * a[2] - d[2] * a[1], d[2] * a[0] - d[0] * a[2], d[0] * a[1] - d[1] * a[0])
        for u, v in ((a, b), (b, tuple(-c for c in a)), (tuple(-c for c in a), tuple(-c for c in b)), (tuple(-c for c in b), a)):
            q0 = tuple(p0[k] + u[k] for k in range(3)); q1 = tuple(p1[k] + u[k] for k in range(3))
            q2 = tuple(p1[k] + v[k] for k in range(3)); q3 = tuple(p0[k] + v[k] for k in range(3))
            self.shaded_tri(q0, q1, q2, color); self.shaded_tri(q0, q2, q3, color)

    def shaded_cone(self, base, radius, height, color, segments=6, offset=0.0):
        bx, by, bz = base
        apex = (bx, by + height, bz)
        for i in range(segments):
            a0 = offset + i * math.tau / segments
            a1 = offset + (i + 1) * math.tau / segments
            p0 = (bx + radius * math.cos(a0), by, bz + radius * math.sin(a0))
            p1 = (bx + radius * math.cos(a1), by, bz + radius * math.sin(a1))
            self.shaded_tri(p0, apex, p1, color)

    def blob(self, center, rx, ry, rz, top, bottom, slices=7, stacks=4, lit=True):
        """Niskopoligonowa elipsoida (korona drzewa, chmura)."""
        cx, cy, cz = center
        rings = []
        for s in range(stacks + 1):
            phi = math.pi * s / stacks
            ring = []
            for k in range(slices):
                th = math.tau * k / slices
                ring.append((cx + rx * math.sin(phi) * math.cos(th),
                             cy + ry * math.cos(phi),
                             cz + rz * math.sin(phi) * math.sin(th)))
            rings.append(ring)
        for s in range(stacks):
            t = (s + .5) / stacks
            base = mix(top, bottom, t)
            for k in range(slices):
                a, b = rings[s][k], rings[s][(k + 1) % slices]
                c, d = rings[s + 1][(k + 1) % slices], rings[s + 1][k]
                if lit:
                    self.shaded_tri(a, b, c, base)
                    self.shaded_tri(a, c, d, base)
                else:
                    self.tri(a, b, c, base)
                    self.tri(a, c, d, base)

    def build(self):
        if not self.data:
            return None
        viz.startLayer(viz.TRIANGLES)
        for a, b, c, ca, cb, cc in self.data:
            viz.vertexColor(ca); viz.vertex(a)
            viz.vertexColor(cb); viz.vertex(b)
            viz.vertexColor(cc); viz.vertex(c)
        node = viz.endLayer()
        node.disable(viz.LIGHTING)
        node.disable(viz.CULL_FACE)
        self.data = []
        return node

    bulk = False                   # True: budowa „od razu” (start), bez dzielenia

    def build_iter(self, parent, part=1500, setup=None):
        """Buduje węzły partiami po `part` trójkątów, oddając klatkę między nimi
        (duży las lub miasto nie zatrzymuje obrazu)."""
        data, self.data = self.data, []
        if MeshBatch.bulk:
            part = max(1, len(data))
        for k in range(0, len(data), part):
            viz.startLayer(viz.TRIANGLES)
            for a, b, c, ca, cb, cc in data[k:k + part]:
                viz.vertexColor(ca); viz.vertex(a)
                viz.vertexColor(cb); viz.vertex(b)
                viz.vertexColor(cc); viz.vertex(c)
            node = viz.endLayer()
            node.disable(viz.LIGHTING)
            node.disable(viz.CULL_FACE)
            if setup:
                setup(node)
            node.setParent(parent)
            yield


# ---------- Świat nieskończony: klimat i biomy ----------

BIOME_NAMES = {
    'meadow': 'Łąki i pola', 'autumn': 'Las jesienny', 'sakura': 'Kwitnący sad',
    'taiga': 'Tajga', 'tundra': 'Tundra', 'savanna': 'Sawanna', 'desert': 'Pustynia',
    'mountains': 'Góry', 'sea': 'Morze i wyspy',
}
# Kolory gruntu (malarska, lekko pastelowa paleta).
GROUND = {
    'meadow': (.47, .62, .30), 'autumn': (.62, .52, .30), 'sakura': (.56, .70, .40),
    'taiga': (.28, .43, .29), 'tundra': (.86, .89, .92), 'savanna': (.80, .70, .40),
    'desert': (.92, .76, .52),
}
GRID = CHUNK_SIZE / CHUNK_CELLS     # odstęp wierzchołków terenu (m)
CLIMATE_STEP = 64.0                 # klimat liczony rzadziej i interpolowany


def biome_weights(t, m, s):
    cold = smoothstep(-.10, -.30, t)
    hot = smoothstep(.10, .28, t)
    temp = (1 - cold) * (1 - hot)
    dry = smoothstep(-.02, -.20, m)
    tundra = cold * smoothstep(-.30, -.45, t)
    wet = smoothstep(.06, .24, m)
    autumn = temp * wet * smoothstep(-.02, -.14, s)
    sakura = temp * wet * smoothstep(.02, .14, s)
    return {'meadow': max(0.0, temp - autumn - sakura), 'autumn': autumn, 'sakura': sakura,
            'taiga': cold - tundra, 'tundra': tundra,
            'savanna': hot * (1 - dry), 'desert': hot * dry}


def add_gable(batch, x, z, w, d, top, roof, wall):
    """Dach dwuspadowy wzdłuż dłuższej osi; zwraca wysokość kalenicy."""
    rh = .45 * min(w, d)
    if w >= d:
        a, b, c, e = (x - w/2, top, z - d/2), (x + w/2, top, z - d/2), (x + w/2, top, z + d/2), (x - w/2, top, z + d/2)
        r0, r1 = (x - w/2, top + rh, z), (x + w/2, top + rh, z)
    else:
        a, b, c, e = (x - w/2, top, z - d/2), (x - w/2, top, z + d/2), (x + w/2, top, z + d/2), (x + w/2, top, z - d/2)
        r0, r1 = (x, top + rh, z - d/2), (x, top + rh, z + d/2)
    batch.shaded_tri(a, b, r1, roof); batch.shaded_tri(a, r1, r0, roof)
    batch.shaded_tri(e, c, r1, roof); batch.shaded_tri(e, r1, r0, roof)
    batch.shaded_tri(a, e, r0, wall); batch.shaded_tri(b, c, r1, wall)
    return top + rh


class Chunk(object):
    def __init__(self, i, j):
        self.i, self.j = i, j
        self.x0, self.z0 = i * CHUNK_SIZE, j * CHUNK_SIZE
        self.root = viz.addGroup()
        self.detail = None
        self.obstacles = []
        self.features = []          # do testów: 'city', 'village', 'bridge'…
        self.clear_zones = []       # (x, z, r): tu nie rosną drzewa (land art)
        self.H = {}
        self.ny = {}


class Landscape(object):
    """Nieskończona kraina z szumu Perlina. Wokół szybowca utrzymywany jest
    pierścień fragmentów terenu (256 × 256 m); nowe powstają po kawałku w każdej
    klatce (budżet czasu), dalekie są usuwane. Biomy wynikają z map klimatu:
    temperatury, wilgotności, „kontynentalności” i górzystości."""

    def __init__(self):
        t0 = time.perf_counter()
        self.noise = Perlin(SEED)
        self.hcache, self.ccache = {}, {}
        self.chunks = {}
        self.job = None
        self.art_level = DEFAULT_ART_LEVEL
        self.tod = TOD_INDEX
        viz.MainWindow.clip(.2, 6000)
        self.apply_atmosphere()
        self.start_pos = self.find_start()
        viz.MainView.setPosition([self.start_pos[0], self.start_pos[1], self.start_pos[2]])
        self.load_all_now()
        print('Kraina startowa zbudowana w %.1f s (%d fragmentów)' % (time.perf_counter() - t0, len(self.chunks)))

    # --- pola szumu ---

    def climate_raw(self, x, z):
        n = self.noise
        return (fbm(n, x / 2600.0 + 17.3, z / 2600.0 - 4.1, 3),     # kontynentalność
                fbm(n, x / 3200.0 - 51.7, z / 3200.0 + 23.9, 3),    # temperatura
                fbm(n, x / 2400.0 + 88.1, z / 2400.0 + 61.3, 3),    # wilgotność
                fbm(n, x / 1700.0 - 12.9, z / 1700.0 + 44.4, 3),    # wariant (sad/jesień)
                fbm(n, x / 1900.0 - 33.3, z / 1900.0 + 71.7, 3))    # górzystość

    def climate(self, x, z):
        fx, fz = x / CLIMATE_STEP, z / CLIMATE_STEP
        i, j = int(math.floor(fx)), int(math.floor(fz))
        u, v = fx - i, fz - j
        cc = self.ccache
        q = []
        for key in ((i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1)):
            val = cc.get(key)
            if val is None:
                if len(cc) > 60000:
                    cc.clear()
                val = cc[key] = self.climate_raw(key[0] * CLIMATE_STEP, key[1] * CLIMATE_STEP)
            q.append(val)
        return tuple(q[0][k] + (q[1][k] - q[0][k]) * u + (q[2][k] - q[0][k]) * v
                     + (q[0][k] - q[1][k] - q[2][k] + q[3][k]) * u * v for k in range(5))

    def height_raw(self, x, z):
        n = self.noise
        c, t, m, s, k = self.climate(x, z)
        land = 18 + 55 * fbm(n, x / 650.0, z / 650.0, 5) + 8 * fbm(n, x / 130.0 + 31.7, z / 130.0 - 12.3, 2)
        mtn = smoothstep(.10, .38, k)
        if mtn > 0:
            land += mtn * (60 + 320 * ridged(n, x / 720.0 + 5.1, z / 720.0 + 9.7, 5))
        des = smoothstep(.10, .28, t) * smoothstep(-.02, -.20, m)
        if des > 0:
            dunes = 1 - abs(n(x / 170.0 + 3.3, z / 95.0 - 7.7)) * 1.4
            dune_h = 12 + 18 * max(0.0, dunes) ** 2 + 10 * fbm(n, x / 500.0, z / 500.0, 2)
            land += (dune_h - land) * des * (1 - mtn)
        h = -45 + (land + 45) * smoothstep(-.28, -.04, c)
        r = abs(fbm(n, x / 1500.0 + 50.5, z / 1500.0 - 80.5, 3))
        if r < .07:
            f = smoothstep(.07, .012, r) * smoothstep(-.1, .1, c) * (1 - .75 * mtn)
            h += (-5 - h) * f
        return h

    def river_value(self, x, z):
        return fbm(self.noise, x / 1500.0 + 50.5, z / 1500.0 - 80.5, 3)

    def grid_height(self, gi, gj):
        key = (gi, gj)
        h = self.hcache.get(key)
        if h is None:
            if len(self.hcache) > 300000:
                self.hcache.clear()
            h = self.hcache[key] = self.height_raw(gi * GRID, gj * GRID)
        return h

    def terrain_h(self, x, z):
        fx, fz = x / GRID, z / GRID
        i, j = int(math.floor(fx)), int(math.floor(fz))
        u, v = fx - i, fz - j
        a = self.grid_height(i, j); b = self.grid_height(i + 1, j)
        c = self.grid_height(i, j + 1); d = self.grid_height(i + 1, j + 1)
        return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v

    def snowline(self, t, v):
        return 250 - 170 * smoothstep(-.05, -.35, t) + 40 * v

    def biome_name(self, x, z):
        h = self.terrain_h(x, z)
        if h < 0:
            return BIOME_NAMES['sea']
        c, t, m, s, k = self.climate(x, z)
        if smoothstep(.10, .38, k) > .5 and h > 120:
            return BIOME_NAMES['mountains']
        w = biome_weights(t, m, s)
        return BIOME_NAMES[max(w, key=w.get)]

    def ground_color(self, x, z, h, ny, clim):
        c, t, m, s, k = clim
        v = self.noise(x / 60.0 + 3.3, z / 60.0 + 7.7)
        w = biome_weights(t, m, s)
        col = [0.0, 0.0, 0.0]
        for name, wt in w.items():
            g = GROUND[name]
            for i in range(3):
                col[i] += g[i] * wt
        col = tuple(ci * (1 + .10 * v) for ci in col)
        if w['meadow'] > .55 and ny > .975 and 4 < h < 90:
            # Szachownica pól uprawnych (obrócona siatka, losowe uprawy).
            ca, sa = math.cos(.35), math.sin(.35)
            u, q = (x * ca + z * sa) / 85.0, (-x * sa + z * ca) / 62.0
            cell = (int(math.floor(u)) * 73856093) ^ (int(math.floor(q)) * 19349663) ^ SEED
            crops = [(.84, .74, .40), (.72, .68, .36), (.52, .64, .28), (.66, .52, .34),
                     (.78, .80, .46), (.58, .70, .34)]
            if cell % 9 < len(crops):
                col = mix(col, crops[cell % 9], .85 * w['meadow'])
        hot = w['desert'] + w['savanna']
        cold = w['taiga'] + w['tundra']
        sand = mix(mix((.86, .78, .58), (.94, .80, .56), hot), (.66, .66, .64), cold)
        if h < 1.0:
            return mix((.20, .33, .38), sand, smoothstep(-14, 1.0, h))
        col = mix(sand, col, smoothstep(1.0, 4.5, h))
        rock = mix((.55, .52, .48), (.72, .48, .34), hot)
        col = mix(col, rock, smoothstep(.84, .64, ny))
        snow = smoothstep(-25, 15, h - self.snowline(t, v)) * smoothstep(.55, .8, ny)
        return mix(col, (.95, .96, .98), snow)

    # --- niebo i woda ---

    def apply_atmosphere(self):
        # Niebo, mgła i woda w barwach bieżącej pory dnia.
        viz.clearcolor(*HORIZON)
        viz.MainScene.fogColor(HORIZON)
        viz.MainScene.fog(*TOD['fog'])  # mgła liniowa: start, koniec
        if getattr(self, 'sky', None) is not None:
            self.sky.remove()
            self.water.remove()
        self.build_sky()
        self.build_water()

    def build_sky(self):
        batch = MeshBatch()
        r, slices, stacks = 1000.0, 24, 16
        def elev(s):
            return (math.pi / 2) * (s / float(stacks)) ** 1.6     # gęściej przy horyzoncie
        def point(s, k):
            phi = elev(s)
            th = math.tau * k / slices
            return (r * math.cos(phi) * math.cos(th), r * math.sin(phi), r * math.cos(phi) * math.sin(th))
        def color(p):
            # Gradient od horyzontu do zenitu + poświata wokół słońca.
            d = (p[0] / r, p[1] / r, p[2] / r)
            base = mix(HORIZON, ZENITH, smoothstep(0.0, .55, math.asin(max(-1.0, min(1.0, d[1]))) / (math.pi / 2)) ** .8)
            g = max(0.0, d[0] * SUN[0] + d[1] * SUN[1] + d[2] * SUN[2]) ** 5 * TOD['glow_k']
            return mix(base, TOD['glow'], min(1.0, g))
        for s in range(stacks):
            for k in range(slices):
                a, b = point(s, k), point(s, k + 1)
                c, d = point(s + 1, k + 1), point(s + 1, k)
                batch.tri(a, b, c, color(a), color(b), color(c))
                batch.tri(a, c, d, color(a), color(c), color(d))
        # Tarcza słońca (rysowana po kopule, więc zawsze na niebie).
        sx, sy, sz = (c * 900 for c in SUN)
        ux, uy, uz = (-SUN[2], 0.0, SUN[0])
        ul = math.hypot(ux, uz) or 1.0
        ux, uz = ux / ul, uz / ul
        vx, vy, vz = (SUN[1] * uz - SUN[2] * uy, SUN[2] * ux - SUN[0] * uz, SUN[0] * uy - SUN[1] * ux)
        rad, n = 34.0, 20
        ring = [(sx + rad * (math.cos(t) * ux + math.sin(t) * vx), sy + rad * (math.cos(t) * uy + math.sin(t) * vy),
                 sz + rad * (math.cos(t) * uz + math.sin(t) * vz)) for t in [math.tau * q / n for q in range(n)]]
        for q in range(n):
            batch.tri((sx, sy, sz), ring[q], ring[(q + 1) % n], TOD['sun_color'])
        for k in range(slices):
            a, b = point(0, k), point(0, k + 1)
            batch.tri(a, b, (b[0], -r, b[2]), color(a), color(b), HORIZON)
            batch.tri(a, (b[0], -r, b[2]), (a[0], -r, a[2]), color(a), HORIZON, HORIZON)
        self.sky = batch.build()
        self.sky.disable(viz.DEPTH_TEST)
        self.sky.drawOrder(-100)
        try:
            self.sky.disable(viz.FOG)
        except Exception:
            pass

    def build_water(self):
        s = 4000.0
        self.water = quad((-s, WATER_LEVEL, -s), (s, WATER_LEVEL, -s), (s, WATER_LEVEL, s),
                          (-s, WATER_LEVEL, s), TOD['water'])
        self.water.alpha(.80)

    def follow_camera(self):
        x, y, z = viz.MainView.getPosition()
        self.sky.setPosition([x, y, z])
        self.water.setPosition([x, 0, z])

    def find_start(self):
        # Start nad łąką z dala od gór i morza (spirala po rzadkiej siatce).
        for r in range(0, 60):
            for k in range(max(1, 8 * r)):
                a = math.tau * k / max(1, 8 * r)
                x, z = r * 160.0 * math.cos(a), r * 160.0 * math.sin(a)
                c, t, m, s, mk = self.climate(x, z)
                w = biome_weights(t, m, s)
                h = self.terrain_h(x, z)
                if w['meadow'] > .7 and c > .1 and mk < .0 and 8 < h < 70:
                    return [x, h + 70, z]
        return [0.0, 120.0, 0.0]

    # --- strumieniowanie fragmentów ---

    def load_all_now(self):
        MeshBatch.bulk = True
        try:
            self.stream(budget=1e9)
        finally:
            MeshBatch.bulk = False

    def rebuild(self, level, tod=None):
        # Nowy poziom sztuki lub pora dnia: ten sam teren (to samo ziarno).
        self.art_level = level
        if tod is not None and tod != self.tod:
            self.tod = tod
            apply_time_of_day(tod)
            self.apply_atmosphere()
            self.follow_camera()
        for ch in self.chunks.values():
            ch.root.remove()
        self.chunks.clear()
        self.drop_job()
        self.load_all_now()

    def drop_job(self):
        # Przerwany fragment w budowie nie może zostać na scenie.
        if self.job is not None:
            self.job.close()
            self.job = None

    def stream(self, budget=GEN_BUDGET):
        vx, vy, vz = viz.MainView.getPosition()
        ci, cj = int(math.floor(vx / CHUNK_SIZE)), int(math.floor(vz / CHUNK_SIZE))
        removed = 0                       # najwyżej 2 usunięcia na klatkę (płynność)
        for key, ch in list(self.chunks.items()):
            if removed >= 2 and budget < 1:
                break
            d = math.hypot(key[0] - ci, key[1] - cj)
            if d > VIEW_CHUNKS + 1.5:
                ch.root.remove()
                del self.chunks[key]
                removed += 1
            elif ch.detail is not None and d > DETAIL_CHUNKS + 1.5:
                ch.detail.remove()
                ch.detail = None
                removed += 1
        deadline = time.perf_counter() + budget
        while time.perf_counter() < deadline:
            if self.job is None:
                self.job = self.next_job(ci, cj)
                if self.job is None:
                    return
            try:
                next(self.job)
            except StopIteration:
                self.job = None

    def next_job(self, ci, cj):
        best, best_d, kind = None, 1e9, None
        R = VIEW_CHUNKS
        for di in range(-R, R + 1):
            for dj in range(-R, R + 1):
                d = math.hypot(di, dj)
                if d > R + .5 or d >= best_d:
                    continue
                key = (ci + di, cj + dj)
                ch = self.chunks.get(key)
                if ch is None:
                    best, best_d, kind = key, d, 'chunk'
                elif ch.detail is None and d <= DETAIL_CHUNKS + .5:
                    best, best_d, kind = key, d, 'detail'
        if best is None:
            return None
        if kind == 'chunk':
            return self.gen_chunk(best)
        return self.gen_detail(self.chunks[best])

    def gen_chunk(self, key):
        ch = Chunk(*key)
        try:
            yield from self._gen_chunk(key, ch)
        except GeneratorExit:
            ch.root.remove()
            raise

    def _gen_chunk(self, key, ch):
        i, j = key
        N, st = CHUNK_CELLS, GRID
        H = ch.H
        gi0, gj0 = i * N, j * N
        for a in range(-1, N + 2):
            for b in range(-1, N + 2):
                H[a, b] = self.grid_height(gi0 + a, gj0 + b)
            yield
        base = {}
        for a in range(N + 1):
            for b in range(N + 1):
                dx = (H[a + 1, b] - H[a - 1, b]) / (2 * st)
                dz = (H[a, b + 1] - H[a, b - 1]) / (2 * st)
                l = math.sqrt(dx * dx + 1 + dz * dz)
                ch.ny[a, b] = 1 / l
                x, z = ch.x0 + a * st, ch.z0 + b * st
                base[a, b] = self.ground_color(x, z, H[a, b], 1 / l, self.climate(x, z))
            yield
        # Teren w stylu low-poly: każda ścianka ma własny, płaski kolor.
        batch = MeshBatch()
        for a in range(N):
            if a % 4 == 3:
                yield
            for b in range(N):
                p = {}
                for da, db in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    p[da, db] = (ch.x0 + (a + da) * st, H[a + da, b + db], ch.z0 + (b + db) * st)
                if (a + b + i + j) % 2:
                    tris = (((0, 0), (1, 0), (1, 1)), ((0, 0), (1, 1), (0, 1)))
                else:
                    tris = (((0, 0), (1, 0), (0, 1)), ((1, 0), (1, 1), (0, 1)))
                for t3 in tris:
                    cols = [base[a + q[0], b + q[1]] for q in t3]
                    col = tuple((cols[0][k] + cols[1][k] + cols[2][k]) / 3.0 for k in range(3))
                    pa, pb, pc = (p[q] for q in t3)
                    jitter = 1 + .035 * (((a * 7 + b * 13 + i * 31 + j * 17 + len(t3)) % 5) - 2) / 2.0
                    batch.shaded_tri(pa, pb, pc, tuple(min(1.0, x_ * jitter) for x_ in col))
        yield from batch.build_iter(ch.root, part=800)
        rng = random.Random((SEED * 1000003 + i * 92821 + j * 68917) & 0xffffffff)
        batch, decals = MeshBatch(), MeshBatch()
        yield from self.build_structures(ch, rng, batch, decals)
        yield from batch.build_iter(ch.root)
        # wzory leżą na terenie bez migotania
        yield from decals.build_iter(ch.root, setup=lambda n: n.zoffset(-2, -4))
        self.chunks[key] = ch

    # --- zabudowa i formy ---

    def build_structures(self, ch, rng, batch, decals):
        S = CHUNK_SIZE
        cx, cz = ch.x0 + S / 2, ch.z0 + S / 2
        clim = self.climate(cx, cz)
        c, t, m, s, k = clim
        w = biome_weights(t, m, s)
        dom = max(w, key=w.get)
        mtn = smoothstep(.10, .38, k)
        q = CHUNK_CELLS // 4
        hs = [ch.H[a, b] for a in range(q, 3 * q + 1) for b in range(q, 3 * q + 1)]
        flat, low = max(hs) - min(hs), min(hs)
        land_ok = low > 3 and mtn < .3
        lvl = self.art_level
        r = rng.random()
        city = land_ok and flat < 22 and dom in ('meadow', 'savanna', 'sakura') and r < .07
        if city and lvl >= 3:
            self.build_city(ch, rng, batch, cx, cz, dom)
            ch.features.append(('city', cx, cz))
            yield
        elif land_ok and flat < 35 and r < .25 and lvl >= 1:
            self.build_village(ch, rng, batch, cx, cz, dom)
            ch.features.append(('village', cx, cz))
            yield
        if lvl >= 1:
            self.build_bridge(ch, rng, batch)
            yield
        if dom == 'desert' and mtn < .5 and rng.random() < .45:
            self.build_mesas(ch, rng, batch, decals)
            yield
        if lvl >= 2:
            yield from self.build_land_art(ch, rng, batch, decals, dom, flat, low)
        if rng.random() < .35:
            self.build_cloud(ch, rng, batch)

    def house_base(self, x, z, w, d):
        hs = [self.terrain_h(x + sx * w / 2, z + sz * d / 2) for sx in (-1, 1) for sz in (-1, 1)]
        return min(hs), max(hs)

    def build_city(self, ch, rng, batch, cx, cz, dom):
        # Śródmieście z wieżowcami, niższa zabudowa na obrzeżach.
        glass = [(.55, .68, .78), (.62, .70, .74), (.45, .56, .66), (.70, .76, .80), (.80, .74, .62)]
        stone = [(.86, .82, .74), (.78, .74, .70), (.70, .72, .76), (.88, .80, .66)]
        n, pitch = 7, 30.0
        span = (n - 1) * pitch / 2
        for a in range(n):
            for b in range(n):
                x = cx - span + a * pitch + rng.uniform(-2, 2)
                z = cz - span + b * pitch + rng.uniform(-2, 2)
                w, d = rng.uniform(14, 21), rng.uniform(14, 21)
                lo, hi = self.house_base(x, z, w, d)
                if lo < 3:
                    continue
                core = max(0.0, 1 - math.hypot(a - (n - 1) / 2.0, b - (n - 1) / 2.0) / (n * .55))
                h = 12 + 150 * core ** 1.6 * rng.uniform(.5, 1.0)
                base = lo - 2
                if h > 60:
                    # Wieżowiec: trzon, uskoki, pasy okien, iglica.
                    col = rng.choice(glass)
                    y, ww, dd = base, w, d
                    tiers = rng.randint(2, 4)
                    for tier in range(tiers):
                        th = (hi - base + h) / tiers * (1.15 if tier == 0 else .95)
                        batch.shaded_box((x, y + th / 2, z), (ww, th, dd), col)
                        for band in range(int(th // 7)):
                            yb = y + 4 + band * 7
                            batch.shaded_box((x, yb, z), (ww + .3, .7, dd + .3), mix(col, (.2, .25, .3), .45))
                        y += th
                        ww, dd = ww * .78, dd * .78
                    batch.shaded_box((x, y + 9, z), (.8, 18, .8), (.75, .75, .78))
                    top = y + 18
                else:
                    col = rng.choice(stone)
                    top = hi + h
                    batch.shaded_box((x, (base + top) / 2, z), (w, top - base, d), col)
                    batch.shaded_box((x, top + .4, z), (w + .5, .8, d + .5), mix(col, (0, 0, 0), .3))
                ch.obstacles.append((x - w / 2, x + w / 2, z - d / 2, z + d / 2, top + 1))

    def build_village(self, ch, rng, batch, cx, cz, dom):
        if dom in ('desert', 'savanna'):
            walls, roofs, flat_roof = [(.88, .74, .54), (.84, .66, .48), (.92, .82, .66)], None, True
        elif dom in ('taiga', 'tundra'):
            walls, roofs, flat_roof = [(.46, .33, .23), (.54, .38, .26), (.40, .30, .22)], [(.88, .90, .92), (.30, .28, .27)], False
        else:
            walls = [(.92, .88, .80), (.88, .80, .66), (.80, .84, .86), (.94, .84, .72), (.86, .74, .70)]
            roofs, flat_roof = [(.70, .34, .24), (.62, .30, .24), (.74, .44, .30), (.42, .40, .42)], False
        cells = [(gx, gz) for gx in range(-4, 5) for gz in range(-4, 5) if math.hypot(gx, gz) < 4.3]
        rng.shuffle(cells)
        for gx, gz in cells[:rng.randint(8, 20)]:
            x, z = cx + gx * 17 + rng.uniform(-3, 3), cz + gz * 17 + rng.uniform(-3, 3)
            w, d = rng.uniform(7, 12), rng.uniform(6, 10)
            lo, hi = self.house_base(x, z, w, d)
            if lo < 3 or hi - lo > 6:
                continue
            wall = rng.choice(walls)
            top = hi + rng.uniform(4, 7)
            batch.shaded_box((x, (lo - 1 + top) / 2, z), (w, top - lo + 1, d), wall)
            if flat_roof:
                batch.shaded_box((x, top + .3, z), (w + .3, .6, d + .3), mix(wall, (0, 0, 0), .15))
                top += .6
            else:
                top = add_gable(batch, x, z, w, d, top, rng.choice(roofs), wall)
            ch.obstacles.append((x - w / 2, x + w / 2, z - d / 2, z + d / 2, top))
        if not flat_roof and rng.random() < .5:
            lo, hi = self.house_base(cx, cz, 6, 6)
            if lo > 3:
                batch.shaded_box((cx, (lo + hi + 24) / 2, cz), (6, hi - lo + 24, 6), rng.choice(walls))
                batch.shaded_cone((cx, hi + 24, cz), 4.6, 12, rng.choice(roofs), 4, math.pi / 4)
                ch.obstacles.append((cx - 3, cx + 3, cz - 3, cz + 3, hi + 36))

    def build_bridge(self, ch, rng, batch):
        # Most tam, gdzie rzeka przecina fragment, a po obu stronach jest ląd.
        S = CHUNK_SIZE
        best = None
        for a in range(2, CHUNK_CELLS - 1, 2):
            for b in range(2, CHUNK_CELLS - 1, 2):
                h = ch.H[a, b]
                if h < -1:
                    x, z = ch.x0 + a * GRID, ch.z0 + b * GRID
                    rv = abs(self.river_value(x, z))
                    if rv < .02 and (best is None or rv < best[0]):
                        best = (rv, x, z)
        if best is None or rng.random() > .6:
            return
        rv, x, z = best
        e = 4.0
        gx = (abs(self.river_value(x + e, z)) - abs(self.river_value(x - e, z))) / (2 * e)
        gz = (abs(self.river_value(x, z + e)) - abs(self.river_value(x, z - e))) / (2 * e)
        gl = math.hypot(gx, gz)
        if gl < 1e-9:
            return
        ux, uz = gx / gl, gz / gl                   # w poprzek rzeki
        ends = []
        for sign in (1, -1):
            for step in range(3, 60):
                d = step * 3.0
                px, pz = x + sign * ux * d, z + sign * uz * d
                if self.terrain_h(px, pz) > 2.5:
                    ends.append((px, pz, self.terrain_h(px, pz), d))
                    break
            else:
                return
        (x1, z1, h1, d1), (x2, z2, h2, d2) = ends
        span = d1 + d2
        if span < 25 or span > 170:
            return
        deck = max(h1, h2, 6.0) + 3
        yaw = math.degrees(math.atan2(x2 - x1, z2 - z1))
        mx, mz = (x1 + x2) / 2, (z1 + z2) / 2
        L = span + 12
        g = MeshBatch()
        stone, steel = (.78, .74, .68), (.82, .34, .26)
        g.shaded_box((0, deck, 0), (9, 1.4, L), stone)
        for side in (-1, 1):
            g.shaded_box((side * 4.3, deck + 1.2, 0), (.4, 1.2, L), stone)
        piers = max(1, int(span // 45))
        for k in range(1, piers + 1):
            pz = -span / 2 + span * k / (piers + 1)
            g.shaded_box((0, (deck - 12) / 2, pz), (6, deck + 12, 3), stone)
        if span > 70:
            # Most wiszący: dwa pylony i liny.
            for pz in (-span / 2 + 10, span / 2 - 10):
                for side in (-1, 1):
                    g.shaded_box((side * 4.6, deck + 15, pz), (1.2, 30, 1.2), steel)
            for side in (-1, 1):
                prev = None
                for k in range(13):
                    zz = -span / 2 + 10 + (span - 20) * k / 12.0
                    yy = deck + 4 + 26 * (2 * k / 12.0 - 1) ** 2
                    if prev:
                        g.beam((side * 4.6, prev[1], prev[0]), (side * 4.6, yy, zz), .25, steel)
                    if yy - deck > 1:
                        g.beam((side * 4.6, deck, zz), (side * 4.6, yy, zz), .08, steel)
                    prev = (zz, yy)
        else:
            # Most łukowy.
            prev = None
            for k in range(11):
                zz = -span / 2 + span * k / 10.0
                yy = deck - 1 - 10 * (1 - (2 * k / 10.0 - 1) ** 2)
                if prev:
                    for side in (-2.5, 0, 2.5):
                        g.beam((side, prev[1], prev[0]), (side, yy, zz), .6, stone)
                prev = (zz, yy)
        ch.features.append(('bridge', mx, mz, yaw))
        ca, sa = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for p0, p1, p2, c0, c1, c2 in g.data:
            pts = []
            for px, py, pz in (p0, p1, p2):
                pts.append((mx + px * ca + pz * sa, py, mz - px * sa + pz * ca))
            batch.data.append((pts[0], pts[1], pts[2], c0, c1, c2))
        for k in range(5):
            tt = -L / 2 + L * (k + .5) / 5
            px, pz = mx + tt * sa, mz + tt * ca
            top = deck + (32 if span > 70 else 3)
            ch.obstacles.append((px - 8, px + 8, pz - 8, pz + 8, top))

    def build_mesas(self, ch, rng, batch, decals):
        for k in range(rng.randint(1, 4)):
            x = ch.x0 + rng.uniform(30, CHUNK_SIZE - 30)
            z = ch.z0 + rng.uniform(30, CHUNK_SIZE - 30)
            g = self.terrain_h(x, z)
            if g < 3:
                continue
            r, h = rng.uniform(10, 22), rng.uniform(25, 60)
            y = g - 4
            for tier, (f, c) in enumerate([(1.0, (.80, .52, .36)), (.86, (.88, .62, .44)), (.74, (.76, .48, .34))]):
                th = (h + 4) / 3
                batch.shaded_box((x, y + th / 2, z), (2 * r * f, th, 2 * r * f * rng.uniform(.7, 1.1)), c)
                y += th
            ch.obstacles.append((x - r, x + r, z - r, z + r, y))
            if rng.random() < .6 and self.art_level >= 2:
                self.zen_rings(ch, decals, x, z, r * 1.1)
                ch.features.append(('zen', x, z))

    def build_cloud(self, ch, rng, batch):
        x = ch.x0 + rng.uniform(0, CHUNK_SIZE)
        z = ch.z0 + rng.uniform(0, CHUNK_SIZE)
        y = rng.uniform(330, 390)
        for k in range(rng.randint(4, 7)):
            r = rng.uniform(14, 30)
            batch.blob((x + rng.uniform(-35, 35), y + rng.uniform(-3, 4), z + rng.uniform(-25, 25)),
                       r * 1.4, r * .55, r, TOD['cloud'][0], TOD['cloud'][1], slices=7, stacks=4, lit=False)

    # --- land art: wzory wpisane w krajobraz ---

    def mesh_h(self, x, z):
        """Wysokość dokładnie na trójkątach siatki terenu (zgodna z rysowanym terenem)."""
        fx, fz = x / GRID, z / GRID
        gi, gj = int(math.floor(fx)), int(math.floor(fz))
        u, v = fx - gi, fz - gj
        i, j = gi // CHUNK_CELLS, gj // CHUNK_CELLS
        h00, h10 = self.grid_height(gi, gj), self.grid_height(gi + 1, gj)
        h01, h11 = self.grid_height(gi, gj + 1), self.grid_height(gi + 1, gj + 1)
        if (gi + gj + i + j) % 2:
            if u >= v:
                return h00 + (h10 - h00) * u + (h11 - h10) * v
            return h00 + (h11 - h01) * u + (h01 - h00) * v
        if u + v <= 1:
            return h00 + (h10 - h00) * u + (h01 - h00) * v
        return h11 + (h01 - h11) * (1 - u) + (h10 - h11) * (1 - v)

    def normal_at(self, x, z, e=4.0):
        dx = (self.terrain_h(x + e, z) - self.terrain_h(x - e, z)) / (2 * e)
        dz = (self.terrain_h(x, z + e) - self.terrain_h(x, z - e)) / (2 * e)
        l = math.sqrt(dx * dx + 1 + dz * dz)
        return (-dx / l, 1 / l, -dz / l)

    def base_color(self, x, z):
        h = self.terrain_h(x, z)
        return self.ground_color(x, z, h, self.normal_at(x, z)[1], self.climate(x, z))

    def decal_point(self, x, z, lift=.3):
        return (x, self.mesh_h(x, z) + lift, z)

    def decal_line(self, batch, pts, width, color):
        """Pas o danej szerokości ułożony na terenie wzdłuż łamanej (x, z)."""
        dense = []
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            n = max(1, int(math.hypot(x1 - x0, z1 - z0) / 4.0))
            for k in range(n):
                dense.append((x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n))
        dense.append(pts[-1])
        prev = None
        for k, (x, z) in enumerate(dense):
            a, b = dense[max(0, k - 1)], dense[min(len(dense) - 1, k + 1)]
            dx, dz = b[0] - a[0], b[1] - a[1]
            l = math.hypot(dx, dz) or 1.0
            nx, nz = -dz / l * width / 2, dx / l * width / 2
            L, R = self.decal_point(x + nx, z + nz), self.decal_point(x - nx, z - nz)
            col = shade(color, self.normal_at(x, z))
            if prev:
                batch.tri(prev[0], prev[1], R, prev[2], prev[2], col)
                batch.tri(prev[0], R, L, prev[2], col, col)
            prev = (L, R, col)

    def decal_ring(self, batch, cx, cz, r, width, color, a0=0.0, a1=math.tau):
        n = max(12, int(abs(a1 - a0) * r / 4.0))
        pts = [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cz + r * math.sin(a0 + (a1 - a0) * k / n))
               for k in range(n + 1)]
        self.decal_line(batch, pts, width, color)

    def decal_disk(self, batch, cx, cz, r, color):
        rings, segs = max(1, int(r / 5.0)), max(12, int(math.tau * r / 5.0))
        grid = [[self.decal_point(cx, cz)]]
        cols = [[shade(color, self.normal_at(cx, cz))]]
        for k in range(1, rings + 1):
            rr = r * k / rings
            row, crow = [], []
            for s in range(segs):
                a = math.tau * s / segs
                x, z = cx + rr * math.cos(a), cz + rr * math.sin(a)
                row.append(self.decal_point(x, z))
                crow.append(shade(color, self.normal_at(x, z)))
            grid.append(row); cols.append(crow)
        for s in range(segs):
            t = (s + 1) % segs
            batch.tri(grid[0][0], grid[1][s], grid[1][t], cols[0][0], cols[1][s], cols[1][t])
            for k in range(1, rings):
                a, b, c, d = grid[k][s], grid[k][t], grid[k + 1][t], grid[k + 1][s]
                ca, cb, cc, cd = cols[k][s], cols[k][t], cols[k + 1][t], cols[k + 1][s]
                batch.tri(a, b, c, ca, cb, cc)
                batch.tri(a, c, d, ca, cc, cd)

    def spiral_points(self, cx, cz, r0, r1, turns, a0=0.0, step=4.0):
        pts, a, total = [], 0.0, turns * math.tau
        while a <= total:
            r = r0 + (r1 - r0) * a / total
            pts.append((cx + r * math.cos(a + a0), cz + r * math.sin(a + a0)))
            a += step / max(r, 2.0)
        return pts

    def flat_spot(self, ch, rng, margin, max_slope_ny, h_lo, h_hi, tries=12):
        """Losowe miejsce we fragmencie: płaskie, w zakresie wysokości, bez zabudowy."""
        for k in range(tries):
            x = ch.x0 + rng.uniform(margin, CHUNK_SIZE - margin)
            z = ch.z0 + rng.uniform(margin, CHUNK_SIZE - margin)
            h = self.terrain_h(x, z)
            if not (h_lo < h < h_hi):
                continue
            ok = True
            for dx, dz in ((0, 0), (margin * .7, 0), (-margin * .7, 0), (0, margin * .7), (0, -margin * .7)):
                if self.normal_at(x + dx, z + dz)[1] < max_slope_ny or self.terrain_h(x + dx, z + dz) < h_lo:
                    ok = False
                    break
            if ok and not any(x0 - margin <= x <= x1 + margin and z0 - margin <= z <= z1 + margin
                              for x0, x1, z0, z1, top in ch.obstacles):
                return x, z
        return None

    def crop_circle(self, ch, rng, decals, x, z):
        # Wzór w zbożu: położone (jaśniejsze) kłosy tworzą geometryczny rysunek.
        base = self.base_color(x, z)
        laid = mix(base, (.96, .90, .62), .55)
        dark = mix(base, (.30, .34, .16), .35)
        R = rng.uniform(35, 60)
        style = rng.choice(['pierscienie', 'spirala', 'triskelion', 'kwiat'])
        if style == 'pierscienie':
            self.decal_disk(decals, x, z, R * .18, laid)
            self.decal_ring(decals, x, z, R * .38, R * .06, laid)
            self.decal_ring(decals, x, z, R * .62, R * .03, laid)
            self.decal_ring(decals, x, z, R, R * .05, laid)
            n = rng.randint(3, 6)
            a0 = rng.uniform(0, math.tau)
            for k in range(n):
                a = a0 + math.tau * k / n
                sx, sz = x + R * 1.25 * math.cos(a), z + R * 1.25 * math.sin(a)
                self.decal_line(decals, [(x + R * math.cos(a), z + R * math.sin(a)), (sx, sz)], R * .03, laid)
                self.decal_disk(decals, sx, sz, R * .1, laid)
        elif style == 'spirala':
            n = 14
            for k in range(n):
                t = k / float(n - 1)
                a = t * 3.2 * math.pi
                d = R * .15 + R * .95 * t
                self.decal_disk(decals, x + d * math.cos(a), z + d * math.sin(a), R * (.17 - .12 * t), laid)
        elif style == 'triskelion':
            self.decal_disk(decals, x, z, R * .1, laid)
            for k in range(3):
                self.decal_line(decals, self.spiral_points(x, z, R * .1, R, 1.1, k * math.tau / 3), R * .07, laid)
            self.decal_ring(decals, x, z, R * 1.1, R * .03, dark)
        else:
            # „Kwiat życia”: siedem przenikających się okręgów.
            r = R * .45
            self.decal_ring(decals, x, z, r, R * .03, laid)
            for k in range(6):
                a = math.tau * k / 6
                self.decal_ring(decals, x + r * math.cos(a), z + r * math.sin(a), r, R * .03, laid)
            self.decal_ring(decals, x, z, 2 * r, R * .05, laid)
        ch.clear_zones.append((x, z, R * 1.4))

    def hay_bales(self, ch, rng, batch, x, z):
        # Okrągłe bele siana ułożone w spiralę (lub krąg) na skoszonej łące.
        if rng.random() < .5:
            pts = self.spiral_points(x, z, 6, rng.uniform(30, 45), rng.uniform(2.0, 3.0), rng.uniform(0, math.tau), 5.5)
        else:
            R = rng.uniform(18, 30)
            pts = [(x + R * math.cos(a), z + R * math.sin(a)) for a in
                   [math.tau * k / int(R * 1.2) for k in range(int(R * 1.2))]]
        hay, end = (.86, .74, .42), (.93, .84, .56)
        for k, (bx, bz) in enumerate(pts):
            nxt = pts[min(k + 1, len(pts) - 1)]
            yaw = math.atan2(nxt[0] - bx, nxt[1] - bz)
            ux, uz = math.cos(yaw), -math.sin(yaw)               # oś beli w poprzek linii
            wx, wz = uz, -ux
            g = self.mesh_h(bx, bz)
            r, hl = .75, .6
            def rim(a, sgn):
                return (bx + sgn * ux * hl + wx * r * math.cos(a), g + r + r * math.sin(a),
                        bz + sgn * uz * hl + wz * r * math.cos(a))
            c1, c2 = (bx + ux * hl, g + r, bz + uz * hl), (bx - ux * hl, g + r, bz - uz * hl)
            for s in range(8):
                a0, a1 = math.tau * s / 8, math.tau * (s + 1) / 8
                q0, q1, q2, q3 = rim(a0, 1), rim(a1, 1), rim(a1, -1), rim(a0, -1)
                batch.shaded_tri(q0, q1, q2, hay); batch.shaded_tri(q0, q2, q3, hay)
                batch.shaded_tri(c1, q0, q1, end); batch.shaded_tri(c2, q3, q2, end)
        ch.clear_zones.append((x, z, 50))

    def petroglyphs(self, ch, rng, decals):
        # Ryty naskalne na stromym zboczu: spirale, słońca, zygzaki, postacie.
        spots = []
        for a in range(2, CHUNK_CELLS - 1, 2):
            for b in range(2, CHUNK_CELLS - 1, 2):
                if ch.ny.get((a, b), 1) < .72 and ch.H[a, b] > 40:
                    spots.append((ch.x0 + a * GRID, ch.z0 + b * GRID))
        if not spots:
            return
        rng.shuffle(spots)
        for x, z in spots[:rng.randint(1, 3)]:
            base = self.base_color(x, z)
            groove = mix(base, (.18, .13, .10), .55)
            S = rng.uniform(10, 22)
            motif = rng.choice(['spirala', 'slonce', 'zygzak', 'postac', 'kregi'])
            ch.features.append(('petro', x, z))
            if motif == 'spirala':
                self.decal_line(decals, self.spiral_points(x, z, 1.0, S, 3.0, rng.uniform(0, 6), 2.0), S * .07, groove)
            elif motif == 'slonce':
                self.decal_ring(decals, x, z, S * .45, S * .08, groove)
                for k in range(12):
                    a = math.tau * k / 12
                    self.decal_line(decals, [(x + S * .6 * math.cos(a), z + S * .6 * math.sin(a)),
                                             (x + S * math.cos(a), z + S * math.sin(a))], S * .06, groove)
            elif motif == 'zygzak':
                for row in range(3):
                    pts = [(x - S + k * S / 4, z - S * .5 + row * S * .5 + (S * .18 if k % 2 else -S * .18)) for k in range(9)]
                    self.decal_line(decals, pts, S * .06, groove)
            elif motif == 'postac':
                # Prosta postać z łukiem i zwierzę – motywy znane z ryt naskalnych.
                self.decal_ring(decals, x, z + S * .8, S * .15, S * .06, groove)
                self.decal_line(decals, [(x, z + S * .65), (x, z - S * .1)], S * .07, groove)
                self.decal_line(decals, [(x - S * .4, z + S * .1), (x, z + S * .45), (x + S * .4, z + S * .1)], S * .06, groove)
                self.decal_line(decals, [(x - S * .3, z - S * .7), (x, z - S * .1), (x + S * .3, z - S * .7)], S * .06, groove)
                ax = x + S * 1.4
                self.decal_line(decals, [(ax - S * .6, z), (ax + S * .5, z), (ax + S * .7, z + S * .3)], S * .07, groove)
                for lx in (ax - S * .5, ax - S * .3, ax + S * .25, ax + S * .45):
                    self.decal_line(decals, [(lx, z), (lx, z - S * .5)], S * .05, groove)
                self.decal_line(decals, [(ax + S * .6, z + S * .3), (ax + S * .5, z + S * .7), (ax + S * .3, z + S * .9)], S * .04, groove)
            else:
                for k in range(4):
                    self.decal_ring(decals, x, z, S * (.25 + .25 * k), S * .06, groove)
                self.decal_disk(decals, x, z, S * .1, groove)

    def zen_rings(self, ch, decals, x, z, r):
        # Grabiony piasek wokół ostańca – jak w ogrodzie zen.
        base = self.base_color(x + r + 6, z)
        light, dark = mix(base, (1, .95, .82), .35), mix(base, (.55, .40, .28), .25)
        for k in range(7):
            self.decal_ring(decals, x, z, r + 4 + k * 3.2, 1.3, light if k % 2 else dark)

    def snow_art(self, ch, rng, decals, x, z):
        # Wzór wydeptany w śniegu: płatek śniegu i heksagony.
        line = (.70, .77, .86)
        R = rng.uniform(30, 55)
        rot = rng.uniform(0, math.tau)
        for ring in (.35, .7):
            pts = [(x + R * ring * math.cos(rot + math.tau * k / 6), z + R * ring * math.sin(rot + math.tau * k / 6)) for k in range(7)]
            self.decal_line(decals, pts, 1.6, line)
        for k in range(6):
            a = rot + math.tau * k / 6
            ca, sa = math.cos(a), math.sin(a)
            self.decal_line(decals, [(x, z), (x + R * ca, z + R * sa)], 1.8, line)
            for t, l in ((.45, .28), (.7, .2), (.88, .12)):
                px, pz = x + R * t * ca, z + R * t * sa
                for sgn in (-1, 1):
                    b = a + sgn * math.pi / 3
                    self.decal_line(decals, [(px, pz), (px + R * l * math.cos(b), pz + R * l * math.sin(b))], 1.4, line)
        ch.clear_zones.append((x, z, R * 1.1))

    def stone_spiral(self, ch, rng, batch, x, z):
        # Spirala z kamieni ułożona na plaży.
        R = rng.uniform(14, 22)
        ch.clear_zones.append((x, z, R + 4))
        for k, (sx, sz) in enumerate(self.spiral_points(x, z, 2, R, 2.5, rng.uniform(0, 6), 2.2)):
            g = self.mesh_h(sx, sz)
            s = rng.uniform(.5, .9)
            c = rng.choice([(.62, .62, .60), (.52, .50, .48), (.72, .70, .66)])
            batch.shaded_box((sx, g + s * .3, sz), (s * 1.3, s * .7, s), c)

    def stone_circle(self, ch, rng, batch, x, z):
        # Krąg z pionowych głazów na wzgórzu.
        R, n = rng.uniform(10, 16), rng.randint(12, 18)
        c = (.60, .58, .54)
        for k in range(n):
            a = math.tau * k / n
            sx, sz = x + R * math.cos(a), z + R * math.sin(a)
            g = self.mesh_h(sx, sz)
            h = rng.uniform(3.5, 5.5)
            batch.shaded_box((sx, g + h / 2 - .5, sz), (rng.uniform(1.2, 1.8), h, rng.uniform(.8, 1.1)), mix(c, (.4, .4, .38), rng.random() * .5))
        g = self.mesh_h(x, z)
        batch.shaded_box((x, g + .5, z), (2.5, 1.2, 1.5), (.55, .53, .50))
        ch.clear_zones.append((x, z, R + 4))
        ch.obstacles.append((x - R - 1, x + R + 1, z - R - 1, z + R + 1, self.terrain_h(x, z) + 6))

    def cairns(self, ch, rng, batch):
        # Kopczyki z balansujących kamieni na grzbietach gór.
        for k in range(rng.randint(2, 5)):
            x = ch.x0 + rng.uniform(10, CHUNK_SIZE - 10)
            z = ch.z0 + rng.uniform(10, CHUNK_SIZE - 10)
            g = self.mesh_h(x, z)
            if g < 30:
                continue
            y, s = g - .3, rng.uniform(1.6, 2.4)
            for level in range(rng.randint(4, 7)):
                th = s * .45
                batch.shaded_box((x + rng.uniform(-.15, .15) * s, y + th / 2, z + rng.uniform(-.15, .15) * s),
                                 (s * 1.6, th, s * 1.2), mix((.58, .56, .52), (.42, .40, .38), rng.random()))
                y += th
                s *= .8

    def hedge_maze(self, ch, rng, batch, decals, x, z):
        # Labirynt z żywopłotu (losowy, generowany przeszukiwaniem w głąb).
        n, cell = rng.choice([9, 11, 13]), 4.0
        half = n * cell / 2
        rot = rng.uniform(0, math.pi / 2)
        ca, sa = math.cos(rot), math.sin(rot)
        def P(u, v):
            return (x + u * ca - v * sa, z + u * sa + v * ca)
        walls = set()
        for i in range(n + 1):
            for j in range(n):
                walls.add(('v', i, j))
                walls.add(('h', j, i))
        seen, stack = {(0, 0)}, [(0, 0)]
        while stack:
            i, j = stack[-1]
            nbrs = [(di, dj) for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1))
                    if 0 <= i + di < n and 0 <= j + dj < n and (i + di, j + dj) not in seen]
            if not nbrs:
                stack.pop()
                continue
            di, dj = rng.choice(nbrs)
            if di:
                walls.discard(('v', max(i, i + di), j))
            else:
                walls.discard(('h', i, max(j, j + dj)))
            seen.add((i + di, j + dj))
            stack.append((i + di, j + dj))
        walls.discard(('v', 0, n // 2)); walls.discard(('v', n, n // 2))   # wejście i wyjście
        self.decal_disk(decals, x, z, half * 1.35, mix(self.base_color(x, z), (.84, .80, .66), .6))
        hedge = (.20, .38, .19)
        for kind, a, b in walls:
            if kind == 'v':
                p0, p1 = P(-half + a * cell, -half + b * cell), P(-half + a * cell, -half + (b + 1) * cell)
            else:
                p0, p1 = P(-half + a * cell, -half + b * cell), P(-half + (a + 1) * cell, -half + b * cell)
            mx, mz = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
            g = min(self.mesh_h(*p0), self.mesh_h(*p1))
            batch.beam((p0[0], g + 1.0, p0[1]), (p1[0], g + 1.0, p1[1]), .75, mix(hedge, (.3, .5, .25), rng.random() * .3))
        ch.clear_zones.append((x, z, half * 1.5))

    def tulip_field(self, ch, rng, decals, x, z):
        # Pola tulipanów w kolorowych pasach.
        colors = [(.86, .16, .18), (.98, .82, .18), (.95, .50, .68), (.97, .96, .92),
                  (.56, .26, .62), (.98, .52, .16)]
        rng.shuffle(colors)
        L, W, sw = rng.uniform(70, 110), rng.uniform(40, 70), 5.0
        rot = rng.uniform(0, math.pi)
        ca, sa = math.cos(rot), math.sin(rot)
        k = 0
        v = -W / 2
        while v < W / 2:
            p0 = (x - L / 2 * ca - v * sa, z - L / 2 * sa + v * ca)
            p1 = (x + L / 2 * ca - v * sa, z + L / 2 * sa + v * ca)
            self.decal_line(decals, [p0, p1], sw - .8, colors[k % len(colors)])
            v += sw
            k += 1
        ch.clear_zones.append((x, z, math.hypot(L, W) / 2 + 5))

    def sand_drawing(self, ch, rng, decals, x, z):
        # Geometryczny rysunek na mokrym piasku plaży.
        wet = mix(self.base_color(x, z), (.45, .40, .32), .4)
        R = rng.uniform(12, 20)
        for k in (1, .66, .33):
            self.decal_ring(decals, x, z, R * k, 1.0, wet)
        n = rng.choice([6, 8, 12])
        for k in range(n):
            a = math.tau * k / n
            self.decal_ring(decals, x + R * .66 * math.cos(a), z + R * .66 * math.sin(a), R * .34, .8, wet)
        ch.clear_zones.append((x, z, R + 3))

    def build_land_art(self, ch, rng, batch, decals, dom, flat, low):
        S = CHUNK_SIZE
        mtn = smoothstep(.10, .38, self.climate(ch.x0 + S / 2, ch.z0 + S / 2)[4])
        yield
        if dom == 'meadow' and rng.random() < .22:
            spot = self.flat_spot(ch, rng, 60, .97, 4, 90)
            if spot:
                self.crop_circle(ch, rng, decals, *spot)
                ch.features.append(('crop', spot[0], spot[1]))
        yield
        if dom in ('meadow', 'savanna', 'autumn') and rng.random() < .14:
            spot = self.flat_spot(ch, rng, 50, .96, 4, 90)
            if spot:
                self.hay_bales(ch, rng, batch, *spot)
                ch.features.append(('hay', spot[0], spot[1]))
        yield
        if mtn > .3 and rng.random() < .45:
            self.petroglyphs(ch, rng, decals)
        yield
        if mtn > .3 and rng.random() < .35:
            self.cairns(ch, rng, batch)
        yield
        if dom == 'tundra' and rng.random() < .3:
            spot = self.flat_spot(ch, rng, 55, .96, 3, 200)
            if spot:
                self.snow_art(ch, rng, decals, *spot)
                ch.features.append(('snow', spot[0], spot[1]))
        yield
        if dom in ('savanna', 'meadow', 'tundra', 'taiga') and rng.random() < .07:
            spot = self.flat_spot(ch, rng, 25, .93, 6, 160)
            if spot:
                self.stone_circle(ch, rng, batch, *spot)
                ch.features.append(('stones', spot[0], spot[1]))
        yield
        if self.art_level < 4:
            if rng.random() < .25:
                spot = self.flat_spot(ch, rng, 25, .95, 1.2, 3.5)
                if spot:
                    self.stone_spiral(ch, rng, batch, *spot)
                    ch.features.append(('spiral', spot[0], spot[1]))
            return
        yield
        if dom in ('meadow', 'autumn', 'sakura') and rng.random() < .08:
            spot = self.flat_spot(ch, rng, 45, .97, 4, 90)
            if spot:
                self.hedge_maze(ch, rng, batch, decals, *spot)
                ch.features.append(('maze', spot[0], spot[1]))
        yield
        if dom in ('meadow', 'sakura') and rng.random() < .15:
            spot = self.flat_spot(ch, rng, 65, .97, 4, 70)
            if spot:
                self.tulip_field(ch, rng, decals, *spot)
                ch.features.append(('tulips', spot[0], spot[1]))
        yield
        if rng.random() < .15:
            spot = self.flat_spot(ch, rng, 25, .95, 1.2, 3.5)
            if spot:
                self.sand_drawing(ch, rng, decals, *spot)
                ch.features.append(('sanddraw', spot[0], spot[1]))
        yield
        if rng.random() < .25:
            spot = self.flat_spot(ch, rng, 25, .95, 1.2, 3.5)
            if spot:
                self.stone_spiral(ch, rng, batch, *spot)
                ch.features.append(('spiral', spot[0], spot[1]))

    # --- roślinność ---

    def tree_spruce(self, batch, x, g, z, size, c, snowy=False, off=0.0):
        batch.shaded_cone((x, g - .5, z), .34 * size, .62 * size, c, 5, off)
        top = mix(c, (.95, .96, .98), .75) if snowy else mix(c, (.3, .45, .3), .15)
        batch.shaded_cone((x, g + .38 * size, z), .24 * size, .62 * size, top, 5, off + .6)

    def tree_broadleaf(self, batch, x, g, z, size, c):
        batch.blob((x, g + .55 * size, z), .36 * size, .38 * size, .36 * size,
                   c, mix(c, (0, 0, 0), .35), slices=6, stacks=3)

    def tree_acacia(self, batch, x, g, z, size, c):
        batch.shaded_box((x, g + .3 * size, z), (.5, .6 * size, .5), (.40, .30, .22))
        batch.blob((x, g + .65 * size, z), .55 * size, .12 * size, .5 * size,
                   c, mix(c, (0, 0, 0), .4), slices=7, stacks=2)

    def tree_cactus(self, batch, x, g, z, size, rng):
        c = (.38, .58, .34)
        h = size * .7
        batch.shaded_box((x, g + h / 2, z), (1.1, h, 1.1), c)
        for side in (-1, 1):
            if rng.random() < .7:
                ay = g + h * rng.uniform(.35, .6)
                batch.shaded_box((x + side * 1.3, ay, z), (1.6, .8, .8), c)
                batch.shaded_box((x + side * 1.9, ay + 1.5, z), (.8, 3, .8), c)

    def tree_palm(self, batch, x, g, z, size, rng):
        lean = rng.uniform(-1.5, 1.5)
        h = size * 1.1
        batch.shaded_box((x + lean / 2, g + h / 2, z), (.6, h, .6), (.55, .42, .28))
        tx, ty = x + lean, g + h
        for k in range(6):
            a = k * math.tau / 6 + rng.uniform(0, .4)
            ex, ez = tx + 4.5 * math.cos(a), z + 4.5 * math.sin(a)
            px, pz = -math.sin(a) * .9, math.cos(a) * .9
            batch.shaded_tri((tx + px, ty, z + pz), (tx - px, ty, z - pz), (ex, ty - 2.2, ez), (.32, .56, .26))

    def gen_detail(self, ch):
        rng = random.Random((SEED * 7919 + ch.i * 15485863 + ch.j * 32452843) & 0xffffffff)
        batch = MeshBatch()
        step, count = 9.0, 0
        n = int(CHUNK_SIZE / step)
        noise = self.noise
        autumn_cols = [(.86, .46, .18), (.80, .28, .16), (.93, .70, .22), (.66, .50, .20), (.44, .54, .22)]
        sakura_cols = [(.97, .74, .85), (.93, .62, .77), (.99, .90, .94), (.95, .80, .88)]
        for gx in range(n):
            yield                         # co rząd kandydatów – oddaj klatkę
            for gz in range(n):
                if gz == n // 2:
                    yield
                x = ch.x0 + gx * step + rng.uniform(0, step)
                z = ch.z0 + gz * step + rng.uniform(0, step)
                pick = rng.random()
                a, b = int((x - ch.x0) / GRID), int((z - ch.z0) / GRID)
                if ch.ny.get((a, b), 0) < .8:
                    continue
                g = self.terrain_h(x, z)
                if g < 2.5:
                    continue
                if any(x0 - 4 <= x <= x1 + 4 and z0 - 4 <= z <= z1 + 4 for x0, x1, z0, z1, top in ch.obstacles):
                    continue
                if any((x - zx) ** 2 + (z - zz) ** 2 < zr * zr for zx, zz, zr in ch.clear_zones):
                    continue
                c, t, m, s, k = self.climate(x, z)
                v = noise(x / 60.0 + 3.3, z / 60.0 + 7.7)
                snow = self.snowline(t, v)
                alt = smoothstep(snow - 10, snow - 90, g)
                if alt <= 0:
                    continue
                w = biome_weights(t, m, s)
                fn = fbm(noise, x / 280.0 + 40.3, z / 280.0 - 25.1, 2)
                dens = {'meadow': .65 if fn > .05 else .015, 'autumn': .75 if fn > -.1 else .12,
                        'sakura': .28, 'taiga': .8 if fn > -.15 else .18, 'tundra': .05,
                        'savanna': .05, 'desert': .006 if g > 6 else .25}
                p = sum(w[name] * dens[name] for name in w) * alt
                if pick > p:
                    continue
                r = rng.random() * p
                for name in w:
                    r -= w[name] * dens[name] * alt
                    if r <= 0:
                        break
                size = rng.uniform(7, 12)
                if name == 'taiga' or (name == 'meadow' and g > 90):
                    self.tree_spruce(batch, x, g, z, size, (.14 + rng.uniform(0, .05), .29 + rng.uniform(0, .06), .19), off=rng.random())
                elif name == 'tundra':
                    self.tree_spruce(batch, x, g, z, size * .8, (.18, .30, .22), snowy=True, off=rng.random())
                elif name == 'autumn':
                    self.tree_broadleaf(batch, x, g, z, size, rng.choice(autumn_cols))
                elif name == 'sakura':
                    self.tree_broadleaf(batch, x, g, z, size * .85, rng.choice(sakura_cols))
                elif name == 'savanna':
                    self.tree_acacia(batch, x, g, z, size, (.46 + rng.uniform(0, .08), .54, .24))
                elif name == 'desert':
                    if g < 6:
                        self.tree_palm(batch, x, g, z, size, rng)
                    else:
                        self.tree_cactus(batch, x, g, z, size, rng)
                else:
                    self.tree_broadleaf(batch, x, g, z, size, (.28 + rng.uniform(0, .12), .46 + rng.uniform(0, .08), .21))
                count += 1
        group = viz.addGroup()
        group.setParent(ch.root)
        try:
            yield from batch.build_iter(group)
        except GeneratorExit:
            group.remove()
            raise
        ch.detail = group

    # --- łagodne omijanie przeszkód ---

    def ground(self, x, z):
        return max(self.terrain_h(x, z), WATER_LEVEL)

    def nearby_obstacles(self, x, z):
        ci, cj = int(math.floor(x / CHUNK_SIZE)), int(math.floor(z / CHUNK_SIZE))
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                ch = self.chunks.get((ci + di, cj + dj))
                if ch is not None:
                    for o in ch.obstacles:
                        yield o

    def required_altitude(self, x, z):
        need = self.ground(x, z) + CLEARANCE
        m = OBSTACLE_MARGIN
        for x0, x1, z0, z1, top in self.nearby_obstacles(x, z):
            if x0 - m <= x <= x1 + m and z0 - m <= z <= z1 + m:
                need = max(need, top + CLEARANCE)
        return need

    def is_hard_collision(self, x, y, z):
        if y < self.ground(x, z) + 2:
            return True
        for x0, x1, z0, z1, top in self.nearby_obstacles(x, z):
            if x0 <= x <= x1 and z0 <= z <= z1 and y < top + 1:
                return True
        return False


# ---------- Szybowiec ----------

def build_cockpit():
    """Kokpit szybowca. Środek podłogi siedziska w (0,0,0), przód w +z.
    Szklana owiewka i podłoga: widać krainę także pod sobą. Cienka rama
    i skrzydła zostają jako nieruchomy punkt odniesienia (komfort w VR)."""
    root = viz.addGroup()
    frame, wing = (.92, .92, .90), (.96, .96, .94)
    w, y = .42, .62
    # Obręcz kokpitu: cienkie listwy na wysokości łokci.
    for side in (-1, 1):
        box([side * w, y, .05], [.04, .05, 1.7], frame).setParent(root)
    box([0, y, -.8], [2 * w, .05, .04], frame).setParent(root)
    # Smukły nos zbiegający się do przodu – tylko krawędzie.
    tip = (0, .5, 2.6)
    for side in (-1, 1):
        a = (side * w, y, .9)
        mesh([(a, (a[0], a[1] - .05, a[2]), tip)], frame).setParent(root)
    box([0, .5, 2.6], [.12, .12, .12], (.78, .30, .26)).setParent(root)
    # Szkło: lekko przyciemniona, przezroczysta „wanna”.
    glass = MeshBatch()
    g = (.55, .70, .78)
    pts = [(-w, y, -.8), (w, y, -.8), (w, y, .9), (-w, y, .9)]
    low = [(-w * .8, .05, -.7), (w * .8, .05, -.7), (w * .8, .05, .8), (-w * .8, .05, .8)]
    for i in range(4):
        j = (i + 1) % 4
        glass.tri(pts[i], pts[j], low[j], g); glass.tri(pts[i], low[j], low[i], g)
    glass.tri(low[0], low[1], low[2], g); glass.tri(low[0], low[2], low[3], g)
    for side in (-1, 1):
        glass.tri((side * w, y, .9), (side * w * .8, .05, .8), tip, g)
    glass.tri((-w * .8, .05, .8), (w * .8, .05, .8), tip, g)
    shell = glass.build()
    shell.setParent(root)
    shell.alpha(.14)
    # Skrzydła widoczne po bokach – stały punkt odniesienia.
    for side in (-1, 1):
        box([side * 6.0, .55, .25], [11.0, .06, .8], wing).setParent(root)
        box([side * 11.2, .7, .1], [.5, .3, .45], (.78, .30, .26)).setParent(root)
    return root


class Glider(object):
    def __init__(self, display, land):
        self.display = display
        self.mode = display[0]
        self.nav = display[4]
        self.land = land
        self.yaw, self.pitch = START_HEADING, 6.0
        self.mouse_captured = False
        self.cockpit = build_cockpit()
        self.vignette_on = (self.mode == 'VR')
        self.build_overlays()
        self.reset()

    def build_overlays(self):
        # Winieta komfortu i zasłona przejścia – przyczepione do widoku.
        self.overlay = viz.addGroup()
        viz.link(viz.MainView, self.overlay)
        self.rings = []
        bands = [(.30, .34), (.34, .38), (.38, .42), (.42, .46), (.46, .50), (.50, 3.0)]
        for i, (r0, r1) in enumerate(bands):
            node = annulus(r0, r1, .45, (.08, .09, .11))
            node.setParent(self.overlay)
            node.disable(viz.DEPTH_TEST)
            node.drawOrder(1000 + i)
            node.alpha(0)
            self.rings.append((node, (i + 1) / float(len(bands))))
        self.veil = annulus(0.0, 3.0, .40, (.10, .12, .15))
        self.veil.setParent(self.overlay)
        self.veil.disable(viz.DEPTH_TEST)
        self.veil.drawOrder(1100)
        self.veil.alpha(0)
        self.vignette = 0.0

    def reset(self):
        self.pos = list(self.land.start_pos)
        self.pos[1] = max(self.pos[1], self.land.required_altitude(self.pos[0], self.pos[2]) + 25)
        self.heading = START_HEADING
        self.speed = 0.0
        self.turn = 0.0
        self.safe_pos = list(self.pos)
        self.safe_timer = 0.0
        self.correcting = False
        self.fade = None            # None | ('out', t) | ('in', t)
        self.returned_until = -1.0
        self.clock = 0.0
        self.veil.alpha(0)
        self.home()
        self.apply_transform()
        self.land.load_all_now()

    def home(self):
        if self.mode == 'DESKTOP':
            self.yaw, self.pitch = self.heading, 6.0
            self.apply_view_angles()

    # --- rozglądanie (desktop) ---

    def capture_mouse(self):
        if self.mode == 'DESKTOP' and not self.mouse_captured:
            self.mouse_captured = True
            viz.mouse.setVisible(viz.OFF)
            viz.mouse.setTrap(viz.ON)

    def release_mouse(self):
        if self.mouse_captured:
            self.mouse_captured = False
            viz.mouse.setTrap(viz.OFF)
            viz.mouse.setVisible(viz.ON)

    def toggle_mouse(self):
        if self.mouse_captured:
            self.release_mouse()
        else:
            self.capture_mouse()

    def on_mouse_move(self, e):
        if self.mode != 'DESKTOP' or not self.mouse_captured:
            return
        self.yaw += e.dx * MOUSE_SENSITIVITY
        self.pitch -= e.dy * MOUSE_SENSITIVITY
        self.apply_view_angles()

    def apply_view_angles(self):
        self.yaw = (self.yaw + 180) % 360 - 180
        self.pitch = max(-60, min(70, self.pitch))
        viz.MainView.setEuler([self.yaw, self.pitch, 0])

    def toggle_vignette(self):
        self.vignette_on = not self.vignette_on

    # --- lot ---

    def gaze(self):
        fx, fy, fz = viz.MainView.getMatrix().getForward()
        yaw = math.degrees(math.atan2(fx, fz))
        up = math.degrees(math.asin(max(-1.0, min(1.0, fy))))
        return yaw, up

    def update(self, dt, wants_to_fly):
        self.clock += dt
        if self.mode == 'DESKTOP':
            right = viz.key.isDown(viz.KEY_RIGHT)
            left = viz.key.isDown(viz.KEY_LEFT)
            down = viz.key.isDown(viz.KEY_DOWN)
            up = viz.key.isDown(viz.KEY_UP)
            if right or left or down or up:
                self.yaw += 45 * dt * (int(right) - int(left))
                self.pitch += 35 * dt * (int(down) - int(up))
                self.apply_view_angles()

        if self.fade is not None:
            self.update_fade(dt)
            wants_to_fly = False

        target = CRUISE_SPEED if wants_to_fly else 0.0
        if self.speed < target:
            self.speed = min(target, self.speed + ACCELERATION * dt)
        else:
            self.speed = max(target, self.speed - DECELERATION * dt)
        fraction = self.speed / CRUISE_SPEED

        # Kierunek: szybowiec płynnie obraca się w stronę spojrzenia.
        gaze_yaw, gaze_up = self.gaze()
        diff = (gaze_yaw - self.heading + 180) % 360 - 180
        self.turn = max(-MAX_TURN_RATE, min(MAX_TURN_RATE, diff * 1.2)) * fraction
        self.heading = (self.heading + self.turn * dt + 180) % 360 - 180
        tilt = max(0.0, abs(gaze_up) - PITCH_DEAD_ZONE) * (1 if gaze_up > 0 else -1)
        climb = math.radians(max(-MAX_CLIMB_ANGLE, min(MAX_CLIMB_ANGLE, tilt)))
        h = math.radians(self.heading)
        dx, dz = math.sin(h), math.cos(h)
        horizontal = self.speed * math.cos(climb)
        vertical = self.speed * math.sin(climb)

        # Łagodne omijanie: patrzymy przed siebie i wcześniej się wznosimy.
        x, y, z = self.pos
        need = self.land.required_altitude(x, z)
        for dist in (10.0, 25.0, 40.0 + self.speed * 3):
            need = max(need, self.land.required_altitude(x + dx * dist, z + dz * dist))
        deficit = need - y
        self.correcting = deficit > 1.0 and self.speed > .5
        if deficit > 0:
            vertical = max(vertical, min(CORRECTION_CLIMB, .8 * deficit + .5) * max(fraction, .3))
            horizontal *= max(0.0, min(1.0, 1 - deficit / 15.0))
        if y > max(MAX_ALTITUDE, need + 5):
            vertical = min(vertical, 0.0)

        nx, nz = x + dx * horizontal * dt, z + dz * horizontal * dt
        ny = y + vertical * dt
        self.pos = [nx, ny, nz]

        if self.fade is None and self.land.is_hard_collision(nx, ny, nz):
            # Awaryjnie (nie powinno się zdarzyć): zamiast rozbicia łagodne
            # wygaszenie i powrót do ostatniego bezpiecznego miejsca.
            self.fade = ('out', 0.0)
        elif not self.correcting:
            self.safe_timer += dt
            if self.safe_timer > 2.0:
                self.safe_timer = 0.0
                self.safe_pos = list(self.pos)

        self.apply_transform()
        self.update_vignette(dt)

    def update_fade(self, dt):
        phase, t = self.fade
        t += dt
        if phase == 'out':
            self.veil.alpha(min(1.0, t / .8))
            if t >= .8:
                self.pos = list(self.safe_pos)
                self.speed = 0.0
                self.returned_until = self.clock + 5
                self.fade = ('in', 0.0)
                return
        else:
            self.veil.alpha(max(0.0, 1 - t / 1.2))
            if t >= 1.2:
                self.fade = None
                return
        self.fade = (phase, t)

    def update_vignette(self, dt):
        target = 0.0
        if self.vignette_on:
            target = min(VIGNETTE_MAX, .35 * self.speed / CRUISE_SPEED
                         + .45 * abs(self.turn) / MAX_TURN_RATE)
        self.vignette += (target - self.vignette) * min(1.0, dt * 3)
        for node, f in self.rings:
            node.alpha(self.vignette * f)
            node.visible(self.vignette > .01)

    def apply_transform(self):
        self.cockpit.setPosition(self.pos)
        self.cockpit.setEuler([self.heading, 0, 0])
        if self.mode == 'VR':
            self.nav.setPosition(self.pos)
        else:
            viz.MainView.setPosition([self.pos[0], self.pos[1] + EYE_HEIGHT, self.pos[2]])
        self.land.follow_camera()



# ---------- Przebieg ćwiczenia ----------

def make_wind_wav(path, seconds=12.0, rate=22050):
    """Szum wiatru generowany w kodzie (brak zewnętrznych plików): filtrowany szum
    z wolnymi porywami; koniec płynnie przechodzi w początek, więc pętla jest bez szwu."""
    rng = random.Random(7)
    n, fade = int(seconds * rate), int(1.5 * rate)
    total = n + fade
    out = [0.0] * total
    lo = lo2 = 0.0
    for k in range(total):
        w = rng.uniform(-1, 1)
        lo += (w - lo) * .045                   # niskie „buczenie” powietrza
        lo2 += (w - lo2) * .18                  # wyższy, szeleszczący składnik
        t = (k % n) / float(rate)
        gust = .62 + .22 * math.sin(math.tau * t * 2 / seconds) + .16 * math.sin(math.tau * t * 5 / seconds + 1.3)
        out[k] = (lo * 3.2 + (lo2 - lo) * .55) * gust
    for k in range(fade):                       # przenikanie końca w początek
        a = k / float(fade)
        out[k] = out[k] * a + out[n + k] * (1 - a)
    peak = max(abs(v) for v in out[:n]) or 1.0
    frames = b''.join(struct.pack('<h', int(32767 * .9 * v / peak)) for v in out[:n])
    with wave.open(path, 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(frames)


class Wind(object):
    """Cichy szum wiatru: głośniejszy przy locie, cichy w zawisie (bez nagłych zmian)."""

    def __init__(self):
        self.audio, self.on, self.level = None, WIND_VOLUME > 0, 0.0
        if not self.on:
            return
        try:
            path = os.path.join(tempfile.gettempdir(), 'lot_uwagi_wiatr_v1.wav')
            if not os.path.exists(path):
                make_wind_wav(path)
            self.audio = viz.addAudio(path)
            self.audio.loop(viz.ON)
            self.audio.volume(0)
            self.audio.play()
        except Exception as exc:
            print('Brak dźwięku wiatru:', exc)
            self.audio = None

    def toggle(self):
        self.on = not self.on

    def update(self, dt, speed, active):
        if self.audio is None:
            return
        target = 0.0
        if self.on and active:
            target = WIND_VOLUME * (.10 + .40 * min(1.0, speed / CRUISE_SPEED))
        self.level += (target - self.level) * min(1.0, dt * 1.5)
        self.audio.volume(self.level)
        self.audio.setRate(.92 + .16 * min(1.0, speed / CRUISE_SPEED))


class Experience(object):
    def __init__(self, land, glider):
        self.land, self.glider = land, glider
        self.running, self.paused = False, False
        self.elapsed = 0.0
        self.show_text = True
        # Tablica przyrządów w kokpicie (działa na monitorze i w VR).
        self.panel = viz.addGroup()
        self.panel.setParent(glider.cockpit)
        self.panel.setPosition([0, .80, .80])
        self.panel.setEuler([0, 35, 0])
        board = box([0, 0, .02], [.86, .28, .02], (.10, .11, .13))
        board.setParent(self.panel)
        board.alpha(.62)
        self.flying = False
        self.status = viz.addText3D('')
        self.status.setParent(self.panel)
        self.status.alignment(viz.ALIGN_RIGHT_CENTER)
        self.status.setPosition([.40, .115, -.005])
        self.status.setScale([.013] * 3)
        self.status.disable(viz.LIGHTING)
        self.text = viz.addText3D('')
        self.text.setParent(self.panel)
        self.text.alignment(viz.ALIGN_CENTER_CENTER)
        self.text.setPosition([.07, .035, -.005])
        self.text.setScale([.0235] * 3)
        self.text.color(.96, .93, .84)
        self.text.disable(viz.LIGHTING)
        self.hint = viz.addText3D('ENTER/A start   SPACJA/spust lot/zawis   przed startem: [ ]/B ludzka ręka, T/grip pora dnia\n'
                                  'P/B pauza   R reset   H napisy   V winieta   M dźwięk   ESC wyjście')
        self.hint.setParent(self.panel)
        self.hint.alignment(viz.ALIGN_CENTER_CENTER)
        self.hint.setPosition([0, -.105, -.005])
        self.hint.setScale([.0125] * 3)
        self.hint.color(.70, .70, .68)
        self.hint.disable(viz.LIGHTING)
        # Nazwa krainy (biomu), nad którą leci szybowiec.
        self.biome = viz.addText3D('')
        self.biome.setParent(self.panel)
        self.biome.alignment(viz.ALIGN_LEFT_CENTER)
        self.biome.setPosition([-.40, .115, -.005])
        self.biome.setScale([.013] * 3)
        self.biome.color(.95, .82, .55)
        self.biome.disable(viz.LIGHTING)
        # Suwak „ile ludzkiej ręki” – widoczny przed startem.
        self.level = land.art_level
        self.slider = viz.addGroup()
        self.slider.setParent(self.panel)
        self.slider.setPosition([0, -.062, -.004])
        track = box([0, 0, 0], [.44, .006, .004], (.55, .55, .52))
        track.setParent(self.slider)
        n = len(ART_LEVELS)
        self.slider_x = [-.22 + .44 * k / (n - 1) for k in range(n)]
        for x in self.slider_x:
            tick = box([x, 0, 0], [.006, .022, .004], (.70, .70, .66))
            tick.setParent(self.slider)
        self.knob = box([0, 0, -.002], [.022, .03, .006], (.95, .78, .40))
        self.knob.setParent(self.slider)
        self.slider_label = viz.addText3D('')
        self.slider_label.setParent(self.slider)
        self.slider_label.alignment(viz.ALIGN_CENTER_CENTER)
        self.slider_label.setPosition([0, .026, -.002])
        self.slider_label.setScale([.015] * 3)
        self.slider_label.color(.95, .82, .55)
        self.slider_label.disable(viz.LIGHTING)
        self.tod = land.tod
        self.starting = None               # None | 'out' | 'build' | 'in' – przebudowa krainy
        self.load_t, self.load_frames = 0.0, 0
        self.fly_after = False
        self.free = False                  # lot swobodny po zakończeniu sesji
        self.wind = Wind()
        self.loading = viz.addText3D('Buduję krainę…')
        self.loading.setParent(glider.overlay)
        self.loading.alignment(viz.ALIGN_CENTER_CENTER)
        self.loading.setPosition([0, 0, .38])
        self.loading.setScale([.018] * 3)
        self.loading.color(.92, .90, .84)
        self.loading.disable(viz.LIGHTING)
        self.loading.disable(viz.DEPTH_TEST)
        self.loading.drawOrder(1200)
        self.loading.visible(False)
        self.update_slider()
        self.current_biome, self.biome_candidate, self.biome_timer = None, None, 0.0
        self.biome_msg_until = -1.0
        self.last_message = None
        self.refresh()

    def update_slider(self):
        self.knob.setPosition([self.slider_x[self.level], 0, -.002])
        self.slider_label.message('Ludzka ręka: %d – %s        Pora dnia: %s' % (
            self.level, ART_LEVELS[self.level], TIMES_OF_DAY[self.tod]['name']))
        self.slider.visible(not self.running and not self.starting)

    def set_level(self, level):
        if self.running or self.starting:
            return
        self.level = max(0, min(len(ART_LEVELS) - 1, level))
        self.update_slider()

    def level_step(self, d):
        self.set_level(self.level + d)

    def tod_cycle(self):
        # T / grip przed startem: kolejna pora dnia.
        if self.running or self.starting:
            return
        self.tod = (self.tod + 1) % len(TIMES_OF_DAY)
        self.update_slider()

    def level_cycle(self):
        # Kontroler (B przed startem): kolejny poziom, po ostatnim – od zera.
        self.set_level((self.level + 1) % len(ART_LEVELS))

    def primary(self):
        # ENTER / A: start sesji (po ewentualnej przebudowie krainy).
        if self.running or self.starting:
            return
        if self.level != self.land.art_level or self.tod != self.land.tod:
            # Łagodne wygaszenie, przebudowa pod zasłoną, rozjaśnienie.
            self.starting, self.load_t = 'out', 0.0
            self.update_slider()
            self.refresh()
            return
        self.begin()

    def begin(self):
        self.running, self.paused, self.free = True, False, False
        self.elapsed = 0.0
        self.update_slider()
        self.refresh()

    def toggle_flight(self):
        # SPACJA / spust: zaczyna lot, kolejne naciśnięcie – zawis.
        if not self.running:
            self.primary()
            if not self.running:           # trwa przebudowa – lot ruszy po niej
                self.fly_after = True
                return
        if self.running and not self.paused and self.elapsed >= SESSION_SECONDS and not self.free:
            self.free = True               # po sesji: lot swobodny bez limitu
            self.flying = False
        if self.can_fly():
            self.flying = not self.flying
            self.refresh()

    def reset(self):
        if self.starting:
            return
        self.flying, self.free = False, False
        self.running, self.paused = False, False
        self.elapsed = 0.0
        self.glider.reset()
        self.update_slider()
        self.refresh()

    def b_button(self):
        if self.running:
            self.pause()
        else:
            self.level_cycle()

    def pause(self):
        if self.running and (self.elapsed < SESSION_SECONDS or self.free):
            self.paused = not self.paused
            self.flying = False
            self.refresh()

    def toggle_text(self):
        self.show_text = not self.show_text
        for node in [self.text, self.hint]:
            node.visible(self.show_text)

    def can_fly(self):
        return self.running and not self.paused and (self.elapsed < SESSION_SECONDS or self.free)

    def refresh(self):
        # Ćwiczenie inspirowane „Blisko–daleko” (katalog CBT/MBCT, nr 3):
        # elastyczne przenoszenie uwagi między planami krajobrazu.
        f = self.elapsed / max(1, SESSION_SECONDS)
        g = self.glider
        if self.starting:
            message = 'Buduję krainę…\nChwila cierpliwości.'
        elif not self.running:
            message = 'Lot uwagi\nIle ludzkiej ręki w krajobrazie?\nENTER lub A – start.'
        elif self.paused:
            message = 'Pauza. Szybowiec wisi w miejscu.\nMożesz przerwać w dowolnym momencie.\nP lub B – wróć do lotu.'
        elif f >= 1 and not self.free:
            message = 'Na dziś wystarczy. Zauważ kontakt stóp z podłożem.\nSPACJA lub spust – leć dalej bez limitu czasu.\nESC – wyjście.'
        elif g.fade is not None or g.clock < g.returned_until:
            message = 'Wracasz do ostatniego spokojnego miejsca.\nNic się nie stało.\nMożesz lecieć dalej.'
        elif g.correcting:
            message = 'Szybowiec łagodnie się wznosi\nnad przeszkodą.\nNic nie musisz robić.'
        elif self.elapsed < self.biome_msg_until:
            message = 'Nowa kraina: %s.\nZauważ jej kolory i kształty.' % self.current_biome
        elif self.free:
            message = 'Lot swobodny – bez limitu czasu.\nP – pauza, ESC – wyjście.'
        elif f < .10:
            message = 'Naciśnij SPACJĘ lub spust, aby lecieć.\nSzybowiec leci tam, gdzie patrzysz.\nPonowne naciśnięcie – zawiśnie.'
        elif f < .28:
            message = 'Zauważ coś blisko – tuż pod sobą.\nKolor, kształt, fakturę.'
        elif f < .44:
            message = 'Przenieś uwagę dalej.\nZauważ coś w średniej odległości.'
        elif f < .60:
            message = 'Spójrz na najdalszy punkt horyzontu.\nPozwól oczom odpocząć w oddali.'
        elif f < .76:
            message = 'Obejmij uwagą cały krajobraz naraz:\nto, co blisko, i to, co daleko.'
        elif f < .92:
            message = 'Gdy uwaga odpłynie, łagodnie wróć\ndo tego, co widzisz. Bez oceniania.'
        else:
            message = 'Za chwilę zakończymy.\nZawiśnij, jeśli chcesz.\nZauważ dźwięki w swoim pokoju.'
        if message != self.last_message:
            self.text.message(message)
            self.last_message = message
        if not self.running:
            status, color = 'Świat nr %d' % SEED, (.75, .75, .72)
        elif not self.can_fly():
            status, color = '', (.7, .7, .7)
        elif self.flying:
            status, color = 'LOT >', (.65, .90, .65)
        else:
            status, color = 'ZAWIS ||', (.85, .85, .80)
        if status != getattr(self, 'last_status', None):
            self.status.message(status)
            self.status.color(*color)
            self.last_status = status

    def track_biome(self, dt):
        # Nazwa krainy zmienia się dopiero po 2 s nad nowym biomem.
        name = self.land.biome_name(self.glider.pos[0], self.glider.pos[2])
        if name == self.current_biome:
            self.biome_candidate, self.biome_timer = None, 0.0
            return
        if name != self.biome_candidate:
            self.biome_candidate, self.biome_timer = name, 0.0
        self.biome_timer += dt
        if self.biome_timer > 2.0 or self.current_biome is None:
            first = self.current_biome is None
            self.current_biome = name
            self.biome.message(name)
            if self.running and not first:
                self.biome_msg_until = self.elapsed + 6

    def update(self, dt):
        if self.starting:
            self.update_loading(dt)
            return
        if self.glider.fade is not None or not self.can_fly():
            self.flying = False
        self.land.stream()
        self.track_biome(dt)
        if not self.paused:
            if self.running:
                self.elapsed = min(SESSION_SECONDS, self.elapsed + dt)
        self.glider.update(dt, self.flying and self.can_fly())
        self.wind.update(dt, self.glider.speed, not self.paused)
        self.refresh()

    def update_loading(self, dt):
        veil = self.glider.veil
        self.load_t += dt
        if self.starting == 'out':
            veil.alpha(min(1.0, self.load_t / .5))
            if self.load_t >= .5:
                self.loading.visible(True)
                self.starting, self.load_frames = 'build', 2   # niech napis się narysuje
        elif self.starting == 'build':
            self.load_frames -= 1
            if self.load_frames <= 0:
                self.land.rebuild(self.level, self.tod)
                self.loading.visible(False)
                self.begin()
                self.starting, self.load_t = 'in', 0.0
        else:
            veil.alpha(max(0.0, 1 - self.load_t / .8))
            if self.load_t >= .8:
                self.starting = None
                self.flying, self.fly_after = self.fly_after, False
                self.update_slider()
        self.refresh()


display = start_display()
land = Landscape()
glider = Glider(display, land)
experience = Experience(land, glider)
buttons = ControllerButtons(display, [
    ('CONTROLLER_A_BUTTON', experience.primary),
    ('CONTROLLER_B_BUTTON', experience.b_button),
    ('CONTROLLER_TRIGGER_BUTTON', experience.toggle_flight),
    ('CONTROLLER_SQUEEZE_BUTTON', experience.tod_cycle),
])

vizact.onkeydown(viz.KEY_RETURN, experience.primary)
vizact.onkeydown(' ', experience.toggle_flight)
vizact.onkeydown('p', experience.pause)
vizact.onkeydown('[', experience.level_step, -1)
vizact.onkeydown(']', experience.level_step, 1)
for _k in range(len(ART_LEVELS)):
    vizact.onkeydown(str(_k), experience.set_level, _k)
vizact.onkeydown('r', experience.reset)
vizact.onkeydown('h', experience.toggle_text)
vizact.onkeydown('v', glider.toggle_vignette)
vizact.onkeydown('t', experience.tod_cycle)
vizact.onkeydown('m', experience.wind.toggle)
vizact.onkeydown(viz.KEY_HOME, glider.home)
vizact.onmousedown(viz.MOUSEBUTTON_LEFT, glider.capture_mouse)
vizact.onmousedown(viz.MOUSEBUTTON_RIGHT, glider.release_mouse)
vizact.onkeydown(viz.KEY_TAB, glider.toggle_mouse)
viz.callback(viz.MOUSE_MOVE_EVENT, glider.on_mouse_move)


def update():
    # Ograniczenie dt zapobiega skokom po zatrzymaniu okna.
    dt = min(max(viz.getFrameElapsed(), 0.0), .1)
    buttons.update()
    experience.update(dt)


vizact.onupdate(0, update)
print('Lot uwagi | wersja robocza 0.3 | ' + glider.mode + ' | SEED = %d' % SEED)
print('ENTER start | SPACJA lot/zawis | P pauza | R reset | H napisy | V winieta | HOME widok')
