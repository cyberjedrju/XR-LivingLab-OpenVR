# -*- coding: utf-8 -*-
# Copyright (c) 2026 cc222
# SPDX-License-Identifier: GPL-3.0-only
# Project: Lot uwagi (Flight of Attention)
#
# Na podstawie przykładu „Liście na strumieniu – alfa 0.1”
# (examples/leaves_on_stream, XR Living Lab IP PAN, GPL-3.0).
# Zmodyfikowano 2026-12-10: proceduralne obrazy, ćwiczenie „Powrót do kotwicy”.
# Zmodyfikowano 2026-12-11: lot szybowcem sterowanym wzrokiem nad nieskończoną
# krainą z szumu Perlina: biomy, miasta z wieżowcami, wsie, mosty, wyspy
# w chmurach; teren w stylu low-poly jako element artystyczny; szklany kokpit;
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
import random
import time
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

HORIZON = (.80, .86, .90)    # kolor nieba przy horyzoncie i mgły
ZENITH = (.42, .62, .86)
SUN = (-.42, .80, -.43)     # kierunek DO słońca (znormalizowany niżej)
_l = math.sqrt(sum(c * c for c in SUN)); SUN = tuple(c / _l for c in SUN)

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
    s = .58 + .52 * lam
    return tuple(min(1.0, c * s) for c in color)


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
        viz.clearcolor(*HORIZON)
        viz.MainScene.fogColor(HORIZON)
        viz.MainScene.fog(450, 1650)     # mgła liniowa: start, koniec
        viz.MainWindow.clip(.2, 6000)
        self.build_sky()
        self.build_water()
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

    def build_sky(self):
        batch = MeshBatch()
        r, slices, stacks = 1000.0, 24, 16
        def elev(s):
            return (math.pi / 2) * (s / float(stacks)) ** 1.6     # gęściej przy horyzoncie
        def point(s, k):
            phi = elev(s)
            th = math.tau * k / slices
            return (r * math.cos(phi) * math.cos(th), r * math.sin(phi), r * math.cos(phi) * math.sin(th))
        def color(s):
            return mix(HORIZON, ZENITH, smoothstep(0.0, .55, elev(s) / (math.pi / 2)) ** .8)
        for s in range(stacks):
            for k in range(slices):
                a, b = point(s, k), point(s, k + 1)
                c, d = point(s + 1, k + 1), point(s + 1, k)
                batch.tri(a, b, c, color(s), color(s), color(s + 1))
                batch.tri(a, c, d, color(s), color(s + 1), color(s + 1))
        for k in range(slices):
            a, b = point(0, k), point(0, k + 1)
            batch.tri(a, b, (b[0], -r, b[2]), HORIZON)
            batch.tri(a, (b[0], -r, b[2]), (a[0], -r, a[2]), HORIZON)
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
                          (-s, WATER_LEVEL, s), (.26, .50, .62))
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
        self.stream(budget=1e9)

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
        i, j = key
        N, st = CHUNK_CELLS, GRID
        ch = Chunk(i, j)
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
        node = batch.build()
        node.setParent(ch.root)
        yield
        rng = random.Random((SEED * 1000003 + i * 92821 + j * 68917) & 0xffffffff)
        batch = MeshBatch()
        self.build_structures(ch, rng, batch)
        node = batch.build()
        if node is not None:
            node.setParent(ch.root)
        self.chunks[key] = ch

    # --- zabudowa i formy ---

    def build_structures(self, ch, rng, batch):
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
        r = rng.random()
        if land_ok and flat < 22 and dom in ('meadow', 'savanna', 'sakura') and r < .07:
            self.build_city(ch, rng, batch, cx, cz, dom)
            ch.features.append(('city', cx, cz))
        elif land_ok and flat < 35 and r < .25:
            self.build_village(ch, rng, batch, cx, cz, dom)
            ch.features.append(('village', cx, cz))
        self.build_bridge(ch, rng, batch)
        if dom == 'desert' and mtn < .5 and rng.random() < .45:
            self.build_mesas(ch, rng, batch)
        if rng.random() < .025:
            self.build_sky_island(ch, rng, batch, max(ch.H.values()))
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

    def build_mesas(self, ch, rng, batch):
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

    def build_sky_island(self, ch, rng, batch, ground_max):
        x = ch.x0 + CHUNK_SIZE / 2
        z = ch.z0 + CHUNK_SIZE / 2
        base = max(ground_max, 0) + 90
        R = rng.uniform(22, 34)
        batch.shaded_cone((x, base, z), R, -R * 1.3, (.50, .42, .34), 9)
        for k in range(4):
            a = rng.uniform(0, math.tau)
            batch.shaded_cone((x + R * .45 * math.cos(a), base, z + R * .45 * math.sin(a)),
                              R * rng.uniform(.3, .45), -R * rng.uniform(.5, .8), (.44, .37, .30), 6)
        for k in range(12):
            a0, a1 = k * math.tau / 12, (k + 1) * math.tau / 12
            batch.shaded_tri((x, base + .3, z), (x + R * math.cos(a0), base, z + R * math.sin(a0)),
                             (x + R * math.cos(a1), base, z + R * math.sin(a1)), (.50, .64, .36))
        for k in range(7):
            a, r = rng.uniform(0, math.tau), rng.uniform(0, R * .8)
            self.tree_broadleaf(batch, x + r * math.cos(a), base, z + r * math.sin(a), rng.uniform(6, 9),
                                (.34, .52, .24))
        ch.obstacles.append((x - R, x + R, z - R, z + R, base + 10))

    def build_cloud(self, ch, rng, batch):
        x = ch.x0 + rng.uniform(0, CHUNK_SIZE)
        z = ch.z0 + rng.uniform(0, CHUNK_SIZE)
        y = rng.uniform(330, 390)
        for k in range(rng.randint(4, 7)):
            r = rng.uniform(14, 30)
            batch.blob((x + rng.uniform(-35, 35), y + rng.uniform(-3, 4), z + rng.uniform(-25, 25)),
                       r * 1.4, r * .55, r, (1, 1, 1), (.80, .84, .90), slices=7, stacks=4, lit=False)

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
        node = batch.build()
        if node is None:
            node = viz.addGroup()
        node.setParent(ch.root)
        ch.detail = node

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
        self.hint = viz.addText3D('ENTER/A: start   SPACJA/spust: lot / zawis\n'
                                  'P/B: pauza   R: reset   H: napisy   V: winieta   ESC: wyjście')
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
        self.current_biome, self.biome_candidate, self.biome_timer = None, None, 0.0
        self.biome_msg_until = -1.0
        self.last_message = None
        self.refresh()

    def primary(self):
        # ENTER / A: start sesji.
        if not self.running:
            self.running, self.paused = True, False
            self.elapsed = 0.0
        self.refresh()

    def toggle_flight(self):
        # SPACJA / spust: zaczyna lot, kolejne naciśnięcie – zawis.
        if not self.running:
            self.primary()
        if self.can_fly():
            self.flying = not self.flying
            self.refresh()

    def reset(self):
        self.flying = False
        self.running, self.paused = False, False
        self.elapsed = 0.0
        self.glider.reset()
        self.refresh()

    def pause(self):
        if self.running and self.elapsed < SESSION_SECONDS:
            self.paused = not self.paused
            self.flying = False
            self.refresh()

    def toggle_text(self):
        self.show_text = not self.show_text
        for node in [self.text, self.hint]:
            node.visible(self.show_text)

    def can_fly(self):
        return self.running and not self.paused and self.elapsed < SESSION_SECONDS

    def refresh(self):
        # Ćwiczenie inspirowane „Blisko–daleko” (katalog CBT/MBCT, nr 3):
        # elastyczne przenoszenie uwagi między planami krajobrazu.
        f = self.elapsed / max(1, SESSION_SECONDS)
        g = self.glider
        if not self.running:
            message = 'Lot uwagi\nNieskończona kraina pod Tobą.\nENTER lub A – start.'
        elif self.paused:
            message = 'Pauza. Szybowiec wisi w miejscu.\nMożesz przerwać w dowolnym momencie.\nP lub B – wróć do lotu.'
        elif f >= 1:
            message = 'Na dziś wystarczy.\nSzybowiec zawisł w powietrzu.\nZauważ kontakt stóp z podłożem.'
        elif g.fade is not None or g.clock < g.returned_until:
            message = 'Wracasz do ostatniego spokojnego miejsca.\nNic się nie stało.\nMożesz lecieć dalej.'
        elif g.correcting:
            message = 'Szybowiec łagodnie się wznosi\nnad przeszkodą.\nNic nie musisz robić.'
        elif self.elapsed < self.biome_msg_until:
            message = 'Nowa kraina: %s.\nZauważ jej kolory i kształty.' % self.current_biome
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
        if not self.can_fly():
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
        if self.glider.fade is not None or not self.can_fly():
            self.flying = False
        self.land.stream()
        self.track_biome(dt)
        if not self.paused:
            if self.running:
                self.elapsed = min(SESSION_SECONDS, self.elapsed + dt)
        self.glider.update(dt, self.flying and self.can_fly())
        self.refresh()


display = start_display()
land = Landscape()
glider = Glider(display, land)
experience = Experience(land, glider)
buttons = ControllerButtons(display, [
    ('CONTROLLER_A_BUTTON', experience.primary),
    ('CONTROLLER_B_BUTTON', experience.pause),
    ('CONTROLLER_TRIGGER_BUTTON', experience.toggle_flight),
])

vizact.onkeydown(viz.KEY_RETURN, experience.primary)
vizact.onkeydown(' ', experience.toggle_flight)
vizact.onkeydown('p', experience.pause)
vizact.onkeydown('r', experience.reset)
vizact.onkeydown('h', experience.toggle_text)
vizact.onkeydown('v', glider.toggle_vignette)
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
