# -*- coding: utf-8 -*-
# Copyright (c) 2026 lukaszpochwatkoPJATK
# SPDX-License-Identifier: GPL-3.0-only
# Project: Gwiaździsta noc za mgłą myśli / Starry Night Behind the Mist of Thoughts
#
# Based on XR Living Lab template/main.py (startup, controller buttons, BIOPAC
# footer) and ideas from examples/leaves_on_stream (procedural mesh helpers,
# session texts). Modified 2026-12: new night-meadow scene, thought orbs,
# mist revealing a public-domain painting. Original copyright and GPL-3.0 notices of
# XR Living Lab, IP PAN remain in force.
"""Gwiaździsta noc za mgłą myśli – beta 0.3 (WorldViz Vizard 8.3.1).

Uczestnik stoi nocą na łące otoczonej lasem. Niebo przed nim to obraz
„Gwiaździsta noc” Vincenta van Gogha (1889, domena publiczna), zasnuty mgłą.
Zauważoną myśl „wyciąga z głowy” jako kulę światła i rzuca w niebo. Kula
rozpływa się w mgle i znika, a rozwiany obłok odsłania fragment obrazu.
Mechanizm: defuzja poznawcza (jak „Liście na strumieniu”) i przekierowanie
uwagi z myśli na dzieło (MBCT, „Jedna minuta z dziełem”, „Powrót do kotwicy”).

Sesja ok. 5 min w trzech etapach:
  1. Wprowadzenie (0–60 s): instrukcja i próbny rzut.
  2. Ćwiczenie (60–240 s): puszczanie myśli, każda odsłania fragment obrazu.
  3. Zakończenie (240–300 s): mgła rozwiewa się sama, detal obrazu jako
     kotwica uwagi, powrót do pokoju; potem swobodne oglądanie i wyjście.

Obraz: assets/gwiazdzista_noc.jpg; własne obrazy: assets/wlasne/ (zob. INSTRUKCJA).
Dźwięki: assets/dzwieki/ (syntezowane, narzedzia/generuj_dzwieki.py).
Lektor (opcjonalny): assets/lektor/<id>.wav, teksty w teksty.py.
Nie zapisuje treści myśli ani danych uczestnika.
Prototyp badawczy, nie zwalidowana interwencja kliniczna.

Desktop: ENTER start | przytrzymaj SPACJĘ: wyciągnij myśl, puść: rzuć |
P pauza | E zakończ teraz | R od nowa | H napisy | strzałki rozglądanie |
HOME widok | T znacznik testowy | ESC wyjście
VR (Quest przez Link): A start (w pauzie: zakończ teraz) | przytrzymaj spust
przy głowie, wykonaj ruch rzutu i puść | B pauza | klawiatura dla operatora.
"""
# Shared startup pattern / Wspolny schemat uruchomienia (WorldViz Vizard 8.3.1).
import viz
import vizact
import vizinput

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
            # Zmiana wzgledem szablonu: najpierw LOCAL_FLOOR, aby obraz byl przed
            # uczestnikiem po starcie lub wysrodkowaniu (przytrzymaj przycisk Meta).
            for space in (openxr.REFERENCE_SPACE_LOCAL_FLOOR, openxr.REFERENCE_SPACE_STAGE):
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
    viz.MainView.setPosition([0,1.55,0])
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


import math
import os
import random
import struct
import time
import vizshape

import teksty  # napisy i skrypt lektora (teksty.py obok main.py)

# ----- KONFIGURACJA / CONFIGURATION -----
MARKER_MODE = 'OFF'     # 'OFF', 'TTL', 'NDT'
TTL_PORT = None         # Verified LPT I/O address / Sprawdzony adres LPT
TTL_PULSE_SECONDS = 0.2 # Pulse width / Szerokosc impulsu
TTL_GAP_SECONDS = 0.05  # Zero interval / Przerwa w stanie 0
SESSION_SECONDS = 300.0 # Cała sesja: ok. 5 min
INTRO_SECONDS = 60.0    # Etap 1 – wprowadzenie (instrukcja + próbny rzut)
CLOSING_SECONDS = 75.0  # Etap 3 – zakończenie (mgła rozwiewa się ok. 10 s, potem minuta uważności z obrazem)
SEED = 1107             # Inny seed = inny układ łąki, lasu i gwiazd tła
EYE_HEIGHT = 1.55
# Obrazy. Domyślny: „Gwiaździsta noc”. Własne obrazy (.jpg/.png) wrzuć do
# assets/wlasne/. Nazwa pliku kończąca się na _dzien (np. pole_dzien.jpg)
# przełącza scenę na dzień, każda inna – na noc. Przy kilku obrazach program
# na starcie pyta, który pokazać. Proporcje są odczytywane z pliku.
PAINTINGS = [
    dict(file='assets/gwiazdzista_noc.jpg', title='„Gwiaździsta noc”',
         author='Vincent van Gogh', year='1889', time_of_day='noc', crop=0.012),
]
OWN_PAINTINGS_DIR = 'assets/wlasne'
PAINTING_RADIUS = 45.0  # Odległość „nieba-obrazu” od uczestnika
PAINTING_SPAN = 120.0   # Szerokość kątowa obrazu (stopnie) dla proporcji ok. 5:4
# Wtopienie obrazu w teren (eksperymentalne): dolna krawędź schodzi pod
# horyzont i przechodzi w kolor terenu zamiast wisieć w powietrzu.
GROUND_BLEND = True
PAINTING_BOTTOM = -1.5 if GROUND_BLEND else 3.0  # Dolna krawędź obrazu (m)
MIST_COLS, MIST_ROWS = 8, 4   # Siatka miejsc odsłanianych przez kolejne myśli
USE_SHADER_MIST = True  # Miękka mgła w shaderze GLSL; False = prostsze obłoki z geometrii
REVEAL_RADIUS = 0.15    # Promień odsłanianego miejsca (część wysokości obrazu); alfa: 0.21
ALL_CLEAR_SECONDS = 4.0 # Czas rozwiania całej pozostałej mgły na końcu
FLIGHT_SECONDS = 3.6    # Czas lotu kuli do mgły
GATHER_SECONDS = 1.2    # Czas „wyciągania” myśli (wzrost kuli)
CLEAR_SECONDS = 3.5     # Czas rozwiewania obłoku po dotarciu kuli
RELEASE_COOLDOWN = 1.0
REVEAL_INTERVAL = 0.3   # Zakończenie: co ile sekund rozwiewa się kolejny obłok (32 obłoki ≈ 10 s)
TRIAL_FEEDBACK_SECONDS = 6.0  # Jak długo widać pochwałę po próbnym rzucie
# Dźwięk i lektor
USE_SOUND = True
SOUND_DIR = 'assets/dzwieki'
AMBIENT_VOLUME = 0.55
EFFECTS_VOLUME = 0.8
PAUSE_VOLUME = 0.35     # Ambient w pauzie (część AMBIENT_VOLUME)
USE_VOICE = True        # Lektor gra tylko, jeśli istnieją pliki assets/lektor/<id>.wav
VOICE_DIR = 'assets/lektor'
VOICE_VOLUME = 1.0
SHOW_HAND = True        # Widoczna dłoń (VR: przy kontrolerze, monitor: prawy dolny róg)
# Korekta obrotu dłoni względem pozycji uchwytu kontrolera [yaw, pitch, roll].
# Domyślnie dłoń wnętrzem do środka ciała, jak przy trzymaniu kontrolera.
# NIESPRAWDZONE w goglach z Vizardem – w razie potrzeby zmień o ±90.
HAND_VR_EULER = [0, 0, -90]
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

# Paleta sceny zależnie od pory dnia obrazu.
PALETTES = {
    'noc': dict(clear=(0.015, 0.025, 0.07), sky_low=(0.10, 0.12, 0.22), sky_high=(0.015, 0.025, 0.07),
                ground_center=(0.05, 0.10, 0.07), ground_edge=(0.02, 0.04, 0.04),
                grass_base=(0.04, 0.09, 0.06), grass_tip=(0.18, 0.30, 0.30),
                trunk=(0.05, 0.04, 0.035), tree_dark=(0.02, 0.05, 0.05), tree_lit=(0.07, 0.12, 0.15),
                mist_low=(0.03, 0.04, 0.11), mist_high=(0.13, 0.15, 0.27), horizon=(0.03, 0.05, 0.07),
                hand=(0.55, 0.60, 0.75), orb=(0.95, 0.85, 0.55),
                stars=True, fireflies=True, ambient='ambient_noc.wav'),
    'dzien': dict(clear=(0.55, 0.70, 0.88), sky_low=(0.82, 0.87, 0.92), sky_high=(0.48, 0.64, 0.86),
                  ground_center=(0.30, 0.45, 0.20), ground_edge=(0.22, 0.34, 0.17),
                  grass_base=(0.20, 0.34, 0.12), grass_tip=(0.52, 0.68, 0.30),
                  trunk=(0.25, 0.18, 0.12), tree_dark=(0.10, 0.22, 0.12), tree_lit=(0.22, 0.38, 0.20),
                  mist_low=(0.76, 0.79, 0.84), mist_high=(0.95, 0.96, 0.97), horizon=(0.30, 0.40, 0.25),
                  hand=(0.85, 0.72, 0.62), orb=(1.0, 0.96, 0.80),
                  stars=False, fireflies=False, ambient='ambient_dzien.wav'),
}


# ----- WYBÓR OBRAZU / PAINTING CHOICE -----
def image_size(path):
    """(szerokość, wysokość) pliku PNG lub JPEG bez dodatkowych bibliotek."""
    try:
        with open(path, 'rb') as f:
            data = f.read()
    except Exception:
        return None
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        return struct.unpack('>II', data[16:24])
    if data[:2] == b'\xff\xd8':
        i = 2
        while i < len(data) - 9:
            if data[i] != 0xFF:
                i += 1
                continue
            m = data[i + 1]
            if m in (0xD8, 0x01, 0xFF) or 0xD0 <= m <= 0xD7:
                i += 1 if m == 0xFF else 2
                continue
            length = struct.unpack('>H', data[i + 2:i + 4])[0]
            if m in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                h, w = struct.unpack('>HH', data[i + 5:i + 9])
                return (w, h)
            i += 2 + length
    return None


def find_paintings():
    found = [dict(p) for p in PAINTINGS if os.path.exists(os.path.join(PROJECT_DIR, p['file']))]
    own = os.path.join(PROJECT_DIR, OWN_PAINTINGS_DIR)
    if os.path.isdir(own):
        for name in sorted(os.listdir(own)):
            stem, ext = os.path.splitext(name)
            if ext.lower() not in ('.jpg', '.jpeg', '.png'):
                continue
            tod = 'dzien' if stem.lower().endswith('_dzien') else 'noc'
            for suffix in ('_dzien', '_noc'):
                if stem.lower().endswith(suffix):
                    stem = stem[:-len(suffix)]
            found.append(dict(file=OWN_PAINTINGS_DIR + '/' + name, title='„%s”' % stem.replace('_', ' '),
                              author='', year='', time_of_day=tod, crop=0.0))
    for p in found:
        size = image_size(os.path.join(PROJECT_DIR, p['file']))
        p['aspect'] = float(size[0]) / size[1] if size and size[1] else 1.25
    return found


def choose_painting():
    found = find_paintings()
    if not found:
        return dict(PAINTINGS[0], aspect=1.25)  # brak pliku: jednolite niebo
    if len(found) == 1:
        return found[0]
    labels = ['%s (%s)' % (p['title'], 'dzień' if p['time_of_day'] == 'dzien' else 'noc') for p in found]
    return found[vizinput.choose('Obraz / Painting', labels)]


PAINTING = choose_painting()
PAINTING_FILE = PAINTING['file']        # ścieżka względna do main.py
# klucz opisu obrazu w teksty.CLOSING (nazwa pliku bez rozszerzenia)
PAINTING_KEY = os.path.splitext(os.path.basename(PAINTING_FILE))[0]
PAINTING_ASPECT = PAINTING['aspect']    # szer./wys. (Gwiaździsta noc: 1879×1500)
PAINTING_CROP = PAINTING.get('crop', 0.0)  # przycięcie jasnej krawędzi skanu
PAINTING_SPAN = PAINTING_SPAN * min(1.0, PAINTING_ASPECT / 1.25)  # obrazy pionowe są węższe
PALETTE = PALETTES.get(PAINTING['time_of_day'], PALETTES['noc'])
ORB_COLOR = PALETTE['orb']


def painting_label():
    p = PAINTING
    label = p['title']
    if p.get('author'):
        label += ' – ' + p['author']
    if p.get('year'):
        label += ' (%s)' % p['year']
    return label


display = start_display()
mode = display[0]
rng = random.Random(SEED)


# ----- POMOCNICZE / HELPERS -----
def try_call(fn, *args):
    try:
        fn(*args)
    except Exception:
        pass


def lerp(a, b, t):
    return [a[i] + (b[i] - a[i]) * t for i in range(3)]


def bezier(p0, p1, p2, u):
    a = lerp(p0, p1, u)
    b = lerp(p1, p2, u)
    return lerp(a, b, u)


def direction(yaw_deg, elev_deg):
    """Wektor jednostkowy: yaw wokół osi Y (0 = +Z), elewacja nad horyzontem."""
    y, e = math.radians(yaw_deg), math.radians(elev_deg)
    return [math.cos(e) * math.sin(y), math.sin(e), math.cos(e) * math.cos(y)]


def view_forward():
    yaw, pitch, roll = viz.MainView.getEuler()
    # W Vizardzie dodatni pitch oznacza patrzenie w dół.
    return direction(yaw, -pitch), yaw, -pitch


def colored_layer(kind, vertices, size=None):
    """vertices: lista (pozycja, kolor). Jeden węzeł = mało wywołań rysowania.
    size: grubość linii lub punktów (opcjonalnie)."""
    viz.startLayer(kind)
    if size is not None:
        try_call(viz.pointSize if kind == viz.POINTS else viz.lineWidth, size)
    for pos, col in vertices:
        viz.vertexColor(col)
        viz.vertex(pos)
    node = viz.endLayer()
    node.disable(viz.LIGHTING)
    node.disable(viz.CULL_FACE)
    return node


def glow_sphere(radius, color, alpha):
    node = vizshape.addSphere(radius=radius, slices=14, stacks=10)
    node.color(color)
    node.disable(viz.LIGHTING)
    node.alpha(alpha)
    return node


# ----- SCENA: NOCNA ŁĄKA / NIGHT MEADOW -----
class NightMeadow(object):
    def __init__(self):
        viz.clearcolor(*PALETTE['clear'])
        self._sky_gradient()
        if PALETTE['stars']:
            self._background_stars()
        self.painting = PaintedSky()
        self._ground_and_grass()
        self._forest()
        self.flies = []
        if PALETTE['fireflies']:
            self._fireflies()
        self.time = 0.0

    def _sky_gradient(self):
        # Pas poświaty nad horyzontem: od granatu do koloru tła.
        tris = []
        n, r = 48, 95.0
        low, high = PALETTE['sky_low'], PALETTE['sky_high']
        for i in range(n):
            a, b = i * math.tau / n, (i + 1) * math.tau / n
            p = [(r * math.sin(a), -2, r * math.cos(a)), (r * math.sin(b), -2, r * math.cos(b)),
                 (r * math.sin(b), 28, r * math.cos(b)), (r * math.sin(a), 28, r * math.cos(a))]
            c = [low, low, high, high]
            tris += [(p[0], c[0]), (p[1], c[1]), (p[2], c[2]),
                     (p[0], c[0]), (p[2], c[2]), (p[3], c[3])]
        colored_layer(viz.TRIANGLES, tris)

    def _background_stars(self):
        # Tło: drobne gwiazdy, gęstsze wzdłuż pasa przypominającego Drogę Mleczną.
        pts = []
        for i in range(900):
            if i % 3 == 0:
                yaw = rng.uniform(0, 360)
                elev = 55 + 25 * math.sin(math.radians(yaw * 2)) + rng.gauss(0, 6)
            else:
                yaw = rng.uniform(0, 360)
                elev = math.degrees(math.asin(rng.uniform(0.05, 1.0)))
            elev = max(4, min(89, elev))
            d = direction(yaw, elev)
            b = rng.uniform(0.35, 0.9)
            tint = rng.choice([(1, 1, 1), (0.85, 0.9, 1), (1, 0.95, 0.85)])
            pts.append(([88 * d[0], 88 * d[1], 88 * d[2]], [b * t for t in tint]))
        colored_layer(viz.POINTS, pts, 2)

    def _ground_and_grass(self):
        tris = []
        n = 64
        center, edge = PALETTE['ground_center'], PALETTE['ground_edge']
        for i in range(n):
            a, b = i * math.tau / n, (i + 1) * math.tau / n
            tris += [((0, 0, 0), center),
                     ((60 * math.sin(a), 0, 60 * math.cos(a)), edge),
                     ((60 * math.sin(b), 0, 60 * math.cos(b)), edge)]
        colored_layer(viz.TRIANGLES, tris)
        # Źdźbła trawy: wąskie trójkąty z jaśniejszym, „księżycowym” czubkiem.
        blades = []
        for i in range(2600):
            r = 0.7 + 16 * math.sqrt(rng.random())
            a = rng.uniform(0, math.tau)
            x, z = r * math.sin(a), r * math.cos(a)
            h = rng.uniform(0.12, 0.42)
            w = rng.uniform(0.012, 0.025)
            lean = rng.uniform(-0.08, 0.08)
            rot = rng.uniform(0, math.pi)
            dx, dz = w * math.cos(rot), w * math.sin(rot)
            gb, gt = PALETTE['grass_base'], PALETTE['grass_tip']
            base = (gb[0], gb[1] + rng.uniform(0, .04), gb[2])
            tip = (gt[0], gt[1] + rng.uniform(0, .08), gt[2])
            blades += [((x - dx, 0.0, z - dz), base), ((x + dx, 0.0, z + dz), base),
                       ((x + lean, h, z + lean * .5), tip)]
        colored_layer(viz.TRIANGLES, blades)
        # Kilka jaśniejszych kwiatów jako punkty koloru na łące.
        flowers = []
        for i in range(160):
            r = 1.2 + 13 * math.sqrt(rng.random())
            a = rng.uniform(0, math.tau)
            col = rng.choice([(0.75, 0.75, 0.95), (0.95, 0.9, 0.7), (0.7, 0.85, 1.0)])
            flowers.append(((r * math.sin(a), rng.uniform(.15, .35), r * math.cos(a)), col))
        colored_layer(viz.POINTS, flowers, 3)

    def _forest(self):
        # Pierścień lasu: sylwetki drzew iglastych otaczające polanę.
        tris = []
        for i in range(150):
            a = rng.uniform(0, math.tau)
            r = rng.uniform(17, 34)
            x, z = r * math.sin(a), r * math.cos(a)
            h = rng.uniform(5.5, 11.0)
            if abs(math.degrees(math.atan2(x, z))) < PAINTING_SPAN * 0.5 + 5:
                h *= 0.45  # niższy las przed obrazem, by go nie zasłaniał
            trunk = PALETTE['trunk']
            w = 0.18
            tris += [((x - w, 0, z), trunk), ((x + w, 0, z), trunk), ((x, h * .4, z), trunk)]
            for layer in range(3):
                base_y = h * (.22 + layer * .22)
                rad = h * (.26 - layer * .06)
                top = base_y + h * .38
                td = PALETTE['tree_dark']
                dark = (td[0] + layer * .006, td[1] + layer * .01, td[2] + layer * .012)
                lit = PALETTE['tree_lit']
                for k in range(8):
                    p, q = k * math.tau / 8, (k + 1) * math.tau / 8
                    tris += [((x + rad * math.cos(p), base_y, z + rad * math.sin(p)), dark),
                             ((x + rad * math.cos(q), base_y, z + rad * math.sin(q)), dark),
                             ((x, top, z), lit)]
        colored_layer(viz.TRIANGLES, tris)

    def _fireflies(self):
        for i in range(22):
            node = glow_sphere(0.018, (0.85, 1.0, 0.55), 0.9)
            cx, cz = rng.uniform(-9, 9), rng.uniform(-9, 9)
            if cx * cx + cz * cz < 4.0:
                cx += 3.0  # nie latają przy twarzy uczestnika
            self.flies.append(dict(node=node, cx=cx, cz=cz,
                                   ph=rng.uniform(0, 6.28), sp=rng.uniform(.08, .2)))

    def update(self, dt):
        self.time += dt
        t = self.time
        for f in self.flies:
            p, s = f['ph'], f['sp']
            f['node'].setPosition([f['cx'] + 1.5 * math.sin(t * s + p),
                                   0.6 + 0.4 * math.sin(t * s * 1.7 + p),
                                   f['cz'] + 1.5 * math.cos(t * s * 0.8 + p)])
            f['node'].alpha(0.35 + 0.55 * max(0.0, math.sin(t * 0.9 + p * 3)))


# ----- DZIEŁO: NIEBO-OBRAZ / ARTWORK: PAINTED SKY -----
MIST_VERT = """
varying vec2 vUv;
void main()
{
    vUv = gl_MultiTexCoord0.xy;
    gl_Position = gl_ModelViewProjectionMatrix * gl_Vertex;
}
"""

# Mgła liczona na powierzchni obrazu: szum fbm, miękkie okrągłe odsłony
# z nieregularną krawędzią, krawędzie obrazu wtopione w nocne niebo.
MIST_FRAG = """
uniform sampler2D paintTex;
uniform vec4 rev0; uniform vec4 rev1; uniform vec4 rev2; uniform vec4 rev3;
uniform vec4 rev4; uniform vec4 rev5; uniform vec4 rev6; uniform vec4 rev7;
uniform float clearAll;
uniform float mistTime;
uniform float revealRadius;
uniform float crop;
uniform float groundBlend;
uniform vec3 skyColor;
uniform vec3 mistLow;
uniform vec3 mistHigh;
uniform vec3 horizonColor;
varying vec2 vUv;
// Hash bez sin(): stabilny także na kartach z mniejszą precyzją sin() dla dużych argumentów.
float h(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float n(vec2 p) {
    vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(h(i), h(i + vec2(1.0, 0.0)), f.x), mix(h(i + vec2(0.0, 1.0)), h(i + vec2(1.0, 1.0)), f.x), f.y);
}
float fbm(vec2 p) {
    float v = 0.0; float a = 0.5;
    for (int i = 0; i < 5; i++) { v += a * n(p); p *= 2.03; a *= 0.5; }
    return v;
}
float hole(vec2 c, float s, vec2 uv, float edge) {
    if (s <= 0.0) return 0.0;
    float d = length((uv - c) * vec2(1.25, 1.0));
    float r = s * revealRadius + (edge - 0.5) * 0.045;
    return 1.0 - smoothstep(r - 0.065, r, d);
}
void main()
{
    vec2 uv = vUv;
    vec3 art = texture2D(paintTex, vec2(crop) + uv * (1.0 - 2.0 * crop)).rgb;
    vec2 q = uv * vec2(1.25, 1.0);
    float m = fbm(q * 3.0 + vec2(mistTime * 0.015, mistTime * 0.006));
    float edge = fbm(q * 9.0 - mistTime * 0.02);
    vec4 R[8];
    R[0] = rev0; R[1] = rev1; R[2] = rev2; R[3] = rev3;
    R[4] = rev4; R[5] = rev5; R[6] = rev6; R[7] = rev7;
    float clr = clearAll;
    for (int j = 0; j < 8; j++) {
        float u = (float(j) + 0.5) / 8.0;
        clr = max(clr, hole(vec2(u, 0.125), R[j].x, uv, edge));
        clr = max(clr, hole(vec2(u, 0.375), R[j].y, uv, edge));
        clr = max(clr, hole(vec2(u, 0.625), R[j].z, uv, edge));
        clr = max(clr, hole(vec2(u, 0.875), R[j].w, uv, edge));
    }
    // Odległość od krawędzi. Przy wtopieniu w teren dolna krawędź się nie liczy:
    // obraz schodzi pod horyzont i przechodzi w kolor terenu, a nie w niebo.
    float side = min(min(uv.x, 1.0 - uv.x) * 1.25, 1.0 - uv.y);
    float b = mix(min(side, uv.y), side, groundBlend);
    art = mix(skyColor, art, smoothstep(0.0, 0.3, b));
    float ground = groundBlend * (1.0 - smoothstep(0.0, 0.09, uv.y + (edge - 0.5) * 0.03));
    art = mix(art, horizonColor, ground * 0.85);
    vec3 mist = mix(mistLow, mistHigh, m) + art * 0.04;
    float fade = smoothstep(0.0, 0.16 + 0.1 * edge, b) * (0.75 + 0.25 * m);
    float wob = fbm(q * 5.0 + 7.0);
    float artEdge = smoothstep(0.0, 0.22, b + (wob - 0.5) * 0.08);
    gl_FragColor = vec4(mix(mist, art, clr), mix(fade, artEdge, clr));
}
"""


class PaintedSky(object):
    """Gwiaździsta noc (V. van Gogh, 1889, domena publiczna) rozpięta na
    łuku nieba przed uczestnikiem. Plik obrazu: assets/gwiazdzista_noc.jpg."""

    def __init__(self):
        self.loaded = False
        path = os.path.join(PROJECT_DIR, PAINTING_FILE)
        width = math.radians(PAINTING_SPAN) * PAINTING_RADIUS
        self.height = width / PAINTING_ASPECT
        self.top = PAINTING_BOTTOM + self.height
        tex = None
        if os.path.exists(path):
            try:
                tex = viz.addTexture(path)
                self.loaded = True
            except Exception as exc:
                print('Painting load failed / Blad wczytania obrazu:', exc)
        else:
            print('Brak pliku obrazu / Missing painting file:', path)
            print('Zobacz pl/INSTRUKCJA.md, sekcja Zasoby / see en/README.md')
        self.use_shader = USE_SHADER_MIST and self.loaded
        self.uniforms = []
        cols, rows = 48, 16
        viz.startLayer(viz.TRIANGLES)
        if not self.loaded:
            viz.vertexColor(*PALETTE['sky_low'])
        for i in range(cols):
            for j in range(rows):
                quad = []
                for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    u, v = (i + di) / float(cols), (j + dj) / float(rows)
                    yaw = math.radians(-PAINTING_SPAN * 0.5 + PAINTING_SPAN * u)
                    quad.append(((PAINTING_RADIUS * math.sin(yaw),
                                  PAINTING_BOTTOM + self.height * v,
                                  PAINTING_RADIUS * math.cos(yaw)), (u, v)))
                for k in (0, 1, 2, 0, 2, 3):
                    pos, uv = quad[k]
                    if self.use_shader:
                        viz.texCoord(uv)  # przycięcie liczy shader
                    else:
                        viz.texCoord([PAINTING_CROP + (1 - 2 * PAINTING_CROP) * c for c in uv])
                    viz.vertex(pos)
        self.node = viz.endLayer()
        self.node.disable(viz.LIGHTING)
        self.node.disable(viz.CULL_FACE)
        if tex is not None:
            self.node.texture(tex)
        if self.use_shader:
            try:
                self.node.enable(viz.BLEND)
                try_call(self.node.drawOrder, 10)  # po gwiazdach tła, by brzegi się z nimi mieszały
                shader = viz.addShader(vert=MIST_VERT, frag=MIST_FRAG)
                self.node.apply(shader)
                self.u_rev = [viz.addUniformFloat('rev%d' % i, [0.0, 0.0, 0.0, 0.0]) for i in range(8)]
                self.u_all = viz.addUniformFloat('clearAll', 0.0)
                self.u_time = viz.addUniformFloat('mistTime', 0.0)
                extra = [viz.addUniformInt('paintTex', 0),
                         viz.addUniformFloat('revealRadius', REVEAL_RADIUS),
                         viz.addUniformFloat('crop', PAINTING_CROP),
                         viz.addUniformFloat('groundBlend', 1.0 if GROUND_BLEND else 0.0),
                         viz.addUniformFloat('skyColor', list(PALETTE['clear'])),
                         viz.addUniformFloat('mistLow', list(PALETTE['mist_low'])),
                         viz.addUniformFloat('mistHigh', list(PALETTE['mist_high'])),
                         viz.addUniformFloat('horizonColor', list(PALETTE['horizon']))]
                for u in self.u_rev + [self.u_all, self.u_time] + extra:
                    self.node.apply(u)
            except Exception as exc:
                print('Shader mist failed; geometry mist / Blad shadera; mgla z geometrii:', exc)
                self.use_shader = False

    def set_mist(self, strengths, clear_all, time_value):
        """strengths: lista MIST_COLS*MIST_ROWS wartości 0..1 (kolumnami)."""
        if not self.use_shader:
            return
        for j in range(8):
            self.u_rev[j].set(list(strengths[j * 4:j * 4 + 4]))
        self.u_all.set(clear_all)
        self.u_time.set(time_value)

    def point(self, u, v, radius=None):
        """Punkt na obrazie: u, v w zakresie 0..1."""
        r = PAINTING_RADIUS if radius is None else radius
        yaw = math.radians(-PAINTING_SPAN * 0.5 + PAINTING_SPAN * u)
        return [r * math.sin(yaw), PAINTING_BOTTOM + self.height * v, r * math.cos(yaw)]


# ----- MYŚLI-KULE I MGŁA / THOUGHT ORBS AND MIST -----
class ThoughtMist(object):
    """Obraz zasłania mgła. Każda rzucona myśl leci do najbliższego obłoku,
    rozpływa się w nim i rozwiewa go – myśl znika, dzieło staje się widoczne."""

    def __init__(self, painting):
        self.painting = painting
        self.on_arrive = None  # wywoływane, gdy kula dociera do mgły (dźwięk rozpłynięcia)
        self.holding = None
        self.flying = []
        self.sparks = []
        for i in range(60):
            s = glow_sphere(0.02, ORB_COLOR, 0.0)
            try_call(s.drawOrder, 22)
            s.visible(False)
            self.sparks.append(dict(node=s, life=0.0))
        self.spark_i = 0
        self.time = 0.0
        self.patches = []
        self.clear_all = 0.0
        r = PAINTING_RADIUS - 1.5
        for i in range(MIST_COLS):
            for j in range(MIST_ROWS):
                cu, cv = (i + 0.5) / MIST_COLS, (j + 0.5) / MIST_ROWS
                if painting.use_shader:
                    self.patches.append(dict(node=None, u=cu, v=cv, alpha=0.97, clearing=False,
                                             cleared=False, phase=0.0))
                    continue
                du, dv = 0.85 / MIST_COLS, 0.85 / MIST_ROWS  # obłoki nachodzą na siebie
                tris = []
                n = 14
                for k in range(n):
                    a, b = k * math.tau / n, (k + 1) * math.tau / n
                    wob_a = 1.0 + 0.18 * math.sin(3 * a + i + j)
                    wob_b = 1.0 + 0.18 * math.sin(3 * b + i + j)
                    center = (painting.point(cu, cv, r), PALETTE['mist_high'])
                    pa = (painting.point(cu + du * wob_a * math.cos(a), cv + dv * wob_a * math.sin(a), r),
                          PALETTE['mist_low'])
                    pb = (painting.point(cu + du * wob_b * math.cos(b), cv + dv * wob_b * math.sin(b), r),
                          PALETTE['mist_low'])
                    tris += [center, pa, pb]
                node = colored_layer(viz.TRIANGLES, tris)
                node.alpha(0.97)
                self.patches.append(dict(node=node, u=cu, v=cv, alpha=0.97,
                                         clearing=False, cleared=False,
                                         phase=rng.uniform(0, 6.28)))

    def reset(self):
        self.cancel_gather()
        for h in self.flying:
            h['core'].remove()
            h['halo'].remove()
        self.flying = []
        for p in self.patches:
            p.update(alpha=0.97, clearing=False, cleared=False)
            if p['node'] is not None:
                p['node'].alpha(0.97)
                p['node'].visible(True)
        self.clear_all = 0.0
        for s in self.sparks:
            s['life'] = 0.0
            s['node'].visible(False)

    def remaining(self):
        return [p for p in self.patches if not p['clearing'] and not p['cleared']]

    def revealed_fraction(self):
        return sum(1 for p in self.patches if p['clearing'] or p['cleared']) / float(len(self.patches))

    def begin_gather(self, pos):
        if self.holding is None:
            core = glow_sphere(0.045, ORB_COLOR, 1.0)
            halo = glow_sphere(0.11, ORB_COLOR, 0.28)
            # rysowane po obrazie (drawOrder 10), inaczej poświata ginie pod nim
            try_call(core.drawOrder, 20)
            try_call(halo.drawOrder, 21)
            for n in (core, halo):
                n.setPosition(pos)
                n.setScale([0.05] * 3)
            self.holding = dict(core=core, halo=halo, held=0.0, pos=list(pos))

    def update_gather(self, pos, dt):
        h = self.holding
        if h is None:
            return
        h['held'] = min(GATHER_SECONDS, h['held'] + dt)
        h['pos'] = list(pos)
        k = h['held'] / GATHER_SECONDS
        s = (0.25 + 0.75 * k) * (1.0 + 0.12 * math.sin(self.time * 7.0))
        for n in (h['core'], h['halo']):
            n.setPosition(pos)
        h['core'].setScale([s] * 3)
        h['halo'].setScale([s * (1.0 + 0.25 * k)] * 3)

    def cancel_gather(self):
        if self.holding:
            self.holding['core'].remove()
            self.holding['halo'].remove()
            self.holding = None

    def throw(self, head, dir_vec):
        """Kula leci do obłoku najbliższego kierunkowi rzutu."""
        h = self.holding
        if h is None:
            return False
        self.holding = None
        horiz = math.hypot(dir_vec[0], dir_vec[2])
        yaw = math.degrees(math.atan2(dir_vec[0], dir_vec[2]))
        elev = math.degrees(math.atan2(dir_vec[1], max(horiz, 1e-3)))
        free = self.remaining()
        target_patch = None
        if free:
            def angle_to(p):
                q = self.painting.point(p['u'], p['v'])
                py = math.degrees(math.atan2(q[0], q[2]))
                pe = math.degrees(math.atan2(q[1] - head[1], math.hypot(q[0], q[2])))
                return (py - yaw) ** 2 + (pe - elev) ** 2
            target_patch = min(free, key=angle_to)
            target_patch['clearing'] = True   # rezerwacja, by kolejny rzut wybrał inny
            target = self.painting.point(target_patch['u'], target_patch['v'], PAINTING_RADIUS - 2.0)
        else:
            u = max(0.05, min(0.95, 0.5 + yaw / PAINTING_SPAN + rng.uniform(-.05, .05)))
            target = self.painting.point(u, rng.uniform(0.4, 0.9), PAINTING_RADIUS - 2.0)
        p0 = list(h['pos'])
        flat = direction(math.degrees(math.atan2(target[0] - p0[0], target[2] - p0[2])), 0)
        p1 = [p0[0] + flat[0] * 7, p0[1] + 6.0, p0[2] + flat[2] * 7]
        h.update(p0=p0, p1=p1, p2=target, t=0.0, spark_t=0.0, patch=target_patch, fade=0.0)
        self.flying.append(h)
        return True

    def reveal_one(self):
        """Łagodne rozwiewanie mgły w fazie oglądania dzieła."""
        free = self.remaining()
        if free:
            p = min(free, key=lambda q: abs(q['u'] - 0.5) + abs(q['v'] - 0.6))
            p['clearing'] = True

    def _spark(self, pos):
        s = self.sparks[self.spark_i]
        self.spark_i = (self.spark_i + 1) % len(self.sparks)
        s['node'].setPosition(pos)
        s['node'].visible(True)
        s['life'] = 1.2

    def update(self, dt):
        self.time += dt
        for h in list(self.flying):
            if h['t'] < 1.0:
                h['t'] = min(1.0, h['t'] + dt / FLIGHT_SECONDS)
                u = 1.0 - (1.0 - h['t']) ** 2.2
                pos = bezier(h['p0'], h['p1'], h['p2'], u)
                dist = math.sqrt(sum((pos[i] - h['p0'][i]) ** 2 for i in range(3)))
                sc = 1.0 + dist * 0.12
                for n in (h['core'], h['halo']):
                    n.setPosition(pos)
                h['core'].setScale([sc] * 3)
                h['halo'].setScale([sc * 1.2] * 3)
                h['spark_t'] += dt
                if h['spark_t'] > 0.08:
                    h['spark_t'] = 0.0
                    self._spark(pos)
            else:
                # Myśl rozpływa się: rośnie, blednie i znika.
                if h['fade'] == 0.0 and self.on_arrive is not None:
                    self.on_arrive()
                h['fade'] += dt / 1.6
                k = min(1.0, h['fade'])
                h['core'].alpha(1.0 - k)
                h['halo'].alpha(0.28 * (1.0 - k))
                h['halo'].setScale([6.0 + 10.0 * k] * 3)
                if k >= 1.0:
                    h['core'].remove()
                    h['halo'].remove()
                    self.flying.remove(h)
        for s in self.sparks:
            if s['life'] > 0:
                s['life'] -= dt
                s['node'].alpha(max(0.0, s['life'] / 1.2) * 0.7)
                if s['life'] <= 0:
                    s['node'].visible(False)
        arriving = set(id(h['patch']) for h in self.flying if h['patch'] is not None and h['t'] < 1.0)
        for p in self.patches:
            if p['cleared']:
                continue
            if p['clearing'] and id(p) not in arriving:
                p['alpha'] = max(0.0, p['alpha'] - dt * 0.97 / CLEAR_SECONDS)
                if p['alpha'] <= 0.0:
                    p['cleared'] = True
                    if p['node'] is not None:
                        p['node'].visible(False)
            if p['node'] is not None:
                p['node'].alpha(p['alpha'] * (0.96 + 0.04 * math.sin(self.time * 0.4 + p['phase'])))
        if all(p['cleared'] for p in self.patches):
            self.clear_all = min(1.0, self.clear_all + dt / ALL_CLEAR_SECONDS)
        strengths = []
        for p in self.patches:
            k = 1.0 - p['alpha'] / 0.97
            strengths.append(0.0 if k <= 0.0 else 1.0 - (1.0 - k) ** 2)
        self.painting.set_mist(strengths, self.clear_all, self.time)


# ----- STEROWANIE / INPUT -----
class Rig(object):
    """Desktop: strzałki + SPACJA. VR: ruch dłoni z kontrolerem i spust."""

    def __init__(self, display):
        self.mode, self.xr, self.client, self.hmd, self.link = display
        self.yaw, self.pitch = 0.0, -12.0
        self.grip = None
        self.aim = None
        self.history = []
        self.warned = False
        if self.mode == 'VR':
            try:
                self.grip = self.client.getRightHandGrip()
                self.aim = self.client.getRightHand()
            except Exception as exc:
                print('Right hand unavailable / Brak prawej dłoni:', exc)
        self.home()

    def home(self):
        if self.mode == 'DESKTOP':
            self.yaw, self.pitch = 0.0, -12.0
            viz.MainView.setPosition([0, EYE_HEIGHT, 0])
            viz.MainView.setEuler([self.yaw, self.pitch, 0])

    def look(self, dt):
        if self.mode != 'DESKTOP':
            return
        self.yaw += 50 * dt * (int(viz.key.isDown(viz.KEY_RIGHT)) - int(viz.key.isDown(viz.KEY_LEFT)))
        self.pitch += 35 * dt * (int(viz.key.isDown(viz.KEY_DOWN)) - int(viz.key.isDown(viz.KEY_UP)))
        self.pitch = max(-80, min(40, self.pitch))
        viz.MainView.setEuler([self.yaw, self.pitch, 0])

    def head(self):
        return list(viz.MainView.getPosition())

    def throw_held(self):
        """Czy uczestnik trzyma przycisk „wyciągania” myśli."""
        if self.mode == 'DESKTOP':
            return viz.key.isDown(' ')
        try:
            if self.client.getSessionState() != self.xr.SESSION_STATE_FOCUSED or self.aim is None:
                return False
            return bool(self.aim.getInputState(self.xr.CONTROLLER_TRIGGER_BUTTON))
        except Exception as exc:
            if not self.warned:
                print('Trigger unavailable; use SPACE / Spust niedostępny; użyj SPACJI:', exc)
                self.warned = True
            return viz.key.isDown(' ')

    def hand_position(self, gather_k):
        """Desktop: kula wyłania się z czoła i przesuwa do „dłoni”."""
        if self.mode == 'VR' and self.grip is not None:
            try:
                p = list(self.grip.getPosition())
                self.history.append((time.monotonic(), p))
                self.history = self.history[-12:]
                return p
            except Exception:
                pass
        fwd, yaw, elev = view_forward()
        right = direction(yaw + 90, 0)
        head = self.head()
        forehead = [head[i] + fwd[i] * 0.28 for i in range(3)]
        forehead[1] += 0.06
        hand = [head[i] + fwd[i] * 0.50 + right[i] * 0.16 for i in range(3)]
        hand[1] -= 0.12
        return lerp(forehead, hand, min(1.0, gather_k * 1.4))

    def throw_direction(self):
        fwd = view_forward()[0]
        if self.mode == 'VR' and len(self.history) >= 2:
            (t0, a), (t1, b) = self.history[0], self.history[-1]
            if t1 - t0 > 1e-3:
                v = [(b[i] - a[i]) / (t1 - t0) for i in range(3)]
                speed = math.sqrt(sum(c * c for c in v))
                if speed > 0.6:
                    fwd = [c / speed for c in v]
        self.history = []
        return fwd


# ----- DŹWIĘK I LEKTOR / SOUND AND VOICE -----
def wav_seconds(path):
    try:
        import wave
        with wave.open(path, 'rb') as w:
            return w.getnframes() / float(w.getframerate())
    except Exception:
        return 30.0  # nieznana długość: zakładamy, że nagranie jeszcze trwa


class Sounds(object):
    """Ambient w pętli i krótkie efekty. Brak pliku = cisza, bez błędu."""

    def __init__(self):
        self.items = {}
        self.turn = {}
        if not USE_SOUND:
            return
        files = [('ambient', PALETTE['ambient'], 1), ('gather', 'wyciaganie.wav', 1),
                 ('throw', 'rzut.wav', 2), ('dissolve', 'rozplyniecie.wav', 3)]
        for key, name, copies in files:
            path = os.path.join(PROJECT_DIR, SOUND_DIR, name)
            if not os.path.exists(path):
                print('Brak dźwięku / Missing sound:', path)
                continue
            try:
                # kilka kopii, by nakładające się rzuty nie ucinały sobie dźwięku
                self.items[key] = [viz.addAudio(path) for i in range(copies)]
                self.turn[key] = 0
            except Exception as exc:
                print('Sound load failed / Błąd dźwięku:', name, exc)
        amb = self.items.get('ambient')
        if amb:
            try_call(amb[0].loop, viz.ON)
            try_call(amb[0].volume, AMBIENT_VOLUME)
            try_call(amb[0].play)

    def play(self, key, volume=1.0):
        group = self.items.get(key)
        if not group:
            return
        s = group[self.turn[key] % len(group)]
        self.turn[key] += 1
        try_call(s.stop)
        try_call(s.volume, volume * EFFECTS_VOLUME)
        try_call(s.play)

    def stop(self, key):
        for s in self.items.get(key, []):
            try_call(s.stop)

    def duck(self, on):
        """Ciszej w pauzie."""
        amb = self.items.get('ambient')
        if amb:
            try_call(amb[0].volume, AMBIENT_VOLUME * (PAUSE_VOLUME if on else 1.0))


class Voice(object):
    """Lektor: odtwarza assets/lektor/<id>.wav, jeśli plik istnieje.
    Każdy komunikat czyta raz na sesję (powrót z pauzy go nie powtarza)."""

    def __init__(self):
        self.current = None
        self.cache = {}
        self.said = set()
        self.left = 0.0        # ile sekund nagrania zostało do końca
        self.paused_mid = False
        folder = os.path.join(PROJECT_DIR, VOICE_DIR)
        self.enabled = USE_VOICE and os.path.isdir(folder)
        if USE_VOICE and not self.enabled:
            print('Lektor wyłączony: brak katalogu', folder)

    def say(self, key):
        if not self.enabled or key in teksty.NO_VOICE or key in self.said:
            return
        self.said.add(key)
        path = os.path.join(PROJECT_DIR, VOICE_DIR, key + '.wav')
        if not os.path.exists(path):
            return
        self.stop()
        try:
            if key not in self.cache:
                self.cache[key] = viz.addAudio(path)
            self.current = self.cache[key]
            try_call(self.current.volume, VOICE_VOLUME)
            self.current.play()
            self.left = wav_seconds(path)
        except Exception as exc:
            print('Voice failed / Błąd lektora:', key, exc)
            self.current = None

    def stop(self):
        if self.current is not None:
            try_call(self.current.stop)
        self.current = None
        self.left = 0.0
        self.paused_mid = False

    def update(self, dt, paused):
        if not paused:
            self.left = max(0.0, self.left - dt)

    def pause(self, on):
        # Wstrzymuje tylko nagranie, które jeszcze trwa; skończonego nie wznawia od nowa.
        if self.current is None:
            return
        if on and self.left > 0.0:
            try_call(self.current.pause)
            self.paused_mid = True
        elif not on and self.paused_mid:
            try_call(self.current.play)
            self.paused_mid = False

    def reset(self):
        self.stop()
        self.said = set()


# ----- WIDOCZNA DŁOŃ / VISIBLE HAND -----
class Hand(object):
    """Stylizowana dłoń z zaokrąglonych brył (kule i walce), lekko zgięte
    palce, cieniowana światłem głowy. VR: podąża za uchwytem kontrolera.
    Monitor: spoczywa w prawym dolnym rogu widoku, przy „wyciąganiu” myśli
    unosi się pod kulę, a przy rzucie wykonuje krótki ruch do przodu."""

    # (x, długość członu 1, długość członu 2, zgięcie w stopniach)
    FINGERS = ((-0.026, 0.040, 0.030, 18), (-0.009, 0.046, 0.033, 14),
               (0.009, 0.044, 0.031, 16), (0.025, 0.034, 0.026, 22))

    def __init__(self, rig):
        self.rig = rig
        self.root = viz.addGroup()
        self.parts = []
        col = PALETTE['hand']
        palm = vizshape.addSphere(radius=1.0, slices=20, stacks=14)
        self._add(palm, self.root, [0, 0, 0], [0, 0, 0], col, scale=[0.043, 0.015, 0.050])
        for x, l1, l2, bend in self.FINGERS:
            self._segment(self.root, [x, 0.002, 0.040], [0, bend, 0], l1, 0.0085, col,
                          child=(l2, 0.0078, bend * 1.3))
        self._segment(self.root, [-0.040, -0.004, 0.006], [-48, 10, 0], 0.034, 0.0095, col,
                      child=(0.028, 0.0088, 20))
        self.flick = 0.0
        self.lift = 0.0
        self.link = None
        if rig.mode == 'VR' and rig.grip is not None:
            try:
                self.link = viz.link(rig.grip, self.root)
                self.link.preEuler(HAND_VR_EULER)
            except Exception as exc:
                print('Hand link failed / Błąd dłoni VR:', exc)
                self.link = None
        self.root.visible(SHOW_HAND and (rig.mode == 'DESKTOP' or self.link is not None))

    def _segment(self, parent, pos, euler, length, radius, col, child=None):
        """Człon palca: walec z zaokrąglonymi końcami, zgięty w stawie."""
        joint = viz.addGroup()
        joint.setParent(parent)
        joint.setPosition(pos)
        joint.setEuler(euler)
        body = vizshape.addCylinder(height=length, radius=radius, axis=vizshape.AXIS_Z, slices=14)
        self._add(body, joint, [0, 0, length * 0.5], [0, 0, 0], col)
        tip = vizshape.addSphere(radius=radius, slices=12, stacks=8)
        self._add(tip, joint, [0, 0, length], [0, 0, 0], col)
        base = vizshape.addSphere(radius=radius * 1.05, slices=12, stacks=8)
        self._add(base, joint, [0, 0, 0], [0, 0, 0], col)
        if child is not None:
            l2, r2, bend2 = child
            self._segment(joint, [0, 0, length], [0, bend2, 0], l2, r2, col)

    def _add(self, node, parent, pos, euler, col, scale=None):
        node.setParent(parent)
        node.setPosition(pos)
        node.setEuler(euler)
        if scale is not None:
            node.setScale(scale)
        node.color(col)
        try_call(node.emissive, [c * 0.45 for c in col])  # widoczna także w ciemnej scenie
        self.parts.append(node)

    def throw(self):
        self.flick = 0.35

    def update(self, dt, orb_pos):
        if self.link is not None or self.rig.mode != 'DESKTOP':
            return
        target = 1.0 if orb_pos is not None else 0.0
        self.lift += (target - self.lift) * min(1.0, dt * 6.0)
        self.flick = max(0.0, self.flick - dt)
        fwd, yaw, elev = view_forward()
        right = direction(yaw + 90, 0)
        up = direction(yaw, elev + 90)
        head = self.rig.head()
        push = math.sin(math.pi * self.flick / 0.35) * 0.12 if self.flick > 0 else 0.0
        rest = [head[i] + fwd[i] * (0.50 + push) + right[i] * 0.20 - up[i] * 0.15 for i in range(3)]
        if orb_pos is not None:
            under = [orb_pos[i] - up[i] * 0.045 for i in range(3)]
            rest = lerp(rest, under, self.lift)
        self.root.setPosition(rest)
        # palce do przodu i lekko w górę, grzbiet dłoni zwrócony do patrzącego
        self.root.setEuler([yaw - 12, -elev - 20 - 30 * push, -25])

    def reset(self):
        self.flick = self.lift = 0.0


# ----- DOŚWIADCZENIE / EXPERIENCE -----
class Experience(object):
    """Trzy etapy: wprowadzenie → ćwiczenie → zakończenie; pauza, przerwanie,
    reset i znaczniki BIOPAC dla każdego przejścia."""

    def __init__(self, rig, meadow, mist, sounds, voice, hand):
        self.rig, self.meadow, self.mist = rig, meadow, mist
        self.sounds, self.voice, self.hand = sounds, voice, hand
        self.mist.on_arrive = lambda: self.sounds.play('dissolve', 0.9)
        self.show_text = True
        # Panel z napisami: obraca się przodem do uczestnika na starcie, w pauzie i na końcu.
        self.panel = viz.addGroup()
        self.board = vizshape.addBox(size=[2.6, 0.78, 0.03])
        self.board.setParent(self.panel)
        self.board.setPosition([0, 1.3, 3.6])
        self.board.setEuler([0, 12, 0])
        self.board.color([0.03, 0.05, 0.09])
        self.board.disable(viz.LIGHTING)
        self.board.alpha(0.75)
        self.text = viz.addText3D('')
        self.text.setParent(self.panel)
        self.text.alignment(viz.ALIGN_CENTER_CENTER)
        self.text.setPosition([0, 1.37, 3.55])
        self.text.setEuler([0, 12, 0])
        self.text.setScale([0.068] * 3)
        self.text.color(0.86, 0.88, 0.95)
        self.text.disable(viz.LIGHTING)
        self.hint = viz.addText3D('')
        self.hint.setParent(self.panel)
        self.hint.alignment(viz.ALIGN_CENTER_CENTER)
        self.hint.setPosition([0, 1.02, 3.5])
        self.hint.setEuler([0, 12, 0])
        self.hint.setScale([0.04] * 3)
        self.hint.color(0.62, 0.68, 0.8)
        self.hint.disable(viz.LIGHTING)
        # Zasłona pauzy: półprzezroczysta kula wokół głowy, rysowana na końcu,
        # przyciemnia świat za panelem napisów (panel jest bliżej niż zasłona).
        self.veil = vizshape.addSphere(radius=5.0, slices=24, stacks=16)
        self.veil.color([0.0, 0.0, 0.02])
        self.veil.disable(viz.LIGHTING)
        self.veil.disable(viz.CULL_FACE)
        self.veil.alpha(0.6)
        try_call(self.veil.drawOrder, 100)
        self.veil.visible(False)
        self.last_key = None
        self.last_hint = None
        self._clear_state()
        self.refresh()

    def _clear_state(self):
        self.running = self.paused = self.done = False
        self.ended_early = False
        self.stage = None
        self.stage_start = 0.0
        self.trial_done = False
        self.elapsed = 0.0
        self.last_release = -100.0
        self.feedback_until = -1.0
        self.feedback_key = 'rzut'
        self.throw_feedback_shown = False  # „Myśl rozpływa się…” tylko po pierwszym rzucie w ćwiczeniu
        self.next_reveal = 0.0
        self.was_held = False

    # Etapy
    @staticmethod
    def stage_for(elapsed):
        if elapsed < INTRO_SECONDS:
            return 'intro'
        if elapsed < SESSION_SECONDS - CLOSING_SECONDS:
            return 'exercise'
        return 'closing'

    def face_user(self):
        head = self.rig.head()
        yaw = viz.MainView.getEuler()[0]
        # Napis ok. 0,5 m poniżej oczu, także na siedząco; nigdy pod ziemią.
        self.panel.setPosition([head[0], max(1.0, head[1]) - EYE_HEIGHT, head[2]])
        self.panel.setEuler([yaw, 0, 0])

    # Akcje
    def start(self):
        if self.running or closing:
            return
        self.mist.reset()
        self.voice.reset()
        self._clear_state()
        self.running = True
        self.stage, self.stage_start = 'intro', 0.0
        self.face_user()
        marker(1, 'START')

    def on_a(self):
        """Przycisk A: start; w pauzie – zakończ teraz; na końcu – od nowa."""
        if self.paused:
            self.stop_early()
        elif self.done:
            self.reset()
        elif not self.running:
            self.start()

    def on_b(self):
        """Przycisk B: w trakcie – pauza/wznowienie; przed startem i na końcu –
        wyjście z aplikacji, więc można skończyć bez klawiatury i bez operatora."""
        if self.running:
            self.pause()
        else:
            request_exit()

    def _reveal_all(self):
        self.mist.cancel_gather()
        self.sounds.stop('gather')
        for p in self.mist.remaining():
            p['clearing'] = True

    def finish(self):
        """Naturalny koniec po SESSION_SECONDS."""
        if not self.running:
            return
        self.running = False
        self.elapsed = SESSION_SECONDS
        self._reveal_all()
        marker(2, 'END')
        self.done, self.stage = True, None
        self.face_user()

    def stop_early(self):
        """Bezpieczne przerwanie przez uczestnika: obraz się odsłania, bez oceny."""
        if not self.running:
            return
        self.running = False
        self._set_paused(False, send=False)
        self._reveal_all()
        self.voice.stop()
        marker(4, 'ABORT')
        self.done, self.ended_early, self.stage = True, True, None
        self.face_user()

    def abort(self):
        """Przerwanie przy resecie lub wyjściu."""
        if self.running:
            self.running = False
            marker(4, 'ABORT')

    def reset(self):
        if closing:
            return
        self.abort()
        self._set_paused(False, send=False)
        self._clear_state()
        self.voice.reset()
        self.sounds.stop('gather')
        self.mist.reset()
        self.rig.home()
        self.hand.reset()
        self.face_user()
        marker(5, 'RESET')

    def _set_paused(self, on, send=True):
        if self.paused == on:
            return
        self.paused = on
        self.veil.visible(on)
        self.sounds.duck(on)
        self.voice.pause(on)
        if on:
            self.mist.cancel_gather()
            self.sounds.stop('gather')
            self.face_user()
        if send and on:
            marker(13, 'PAUSE')
        elif send:
            marker(14, 'RESUME')

    def pause(self):
        if self.running:
            self._set_paused(not self.paused)

    def toggle_text(self):
        self.show_text = not self.show_text
        self.panel.visible(self.show_text)

    # Pętla
    def handle_throw(self, dt):
        active = self.running and not self.paused
        held = active and self.rig.throw_held()
        cooled = self.elapsed - self.last_release >= RELEASE_COOLDOWN
        if held and not self.was_held and cooled:
            self.mist.begin_gather(self.rig.hand_position(0.0))
            self.sounds.play('gather', 0.8)
        if held and self.mist.holding:
            k = self.mist.holding['held'] / GATHER_SECONDS
            self.mist.update_gather(self.rig.hand_position(k), dt)
        if not held and self.mist.holding:
            self.sounds.stop('gather')
            if active and self.mist.throw(self.rig.head(), self.rig.throw_direction()):
                self.last_release = self.elapsed
                self.sounds.play('throw')
                self.hand.throw()
                marker(10, 'THOUGHT_RELEASED')
                if self.stage == 'intro' and not self.trial_done:
                    self.trial_done = True
                    self.feedback_key = 'proba_ok'
                    self.feedback_until = self.elapsed + TRIAL_FEEDBACK_SECONDS
                elif self.stage == 'exercise' and not self.throw_feedback_shown:
                    # tylko raz: kolejne rzuty nie przełączają napisu w tę i z powrotem
                    self.throw_feedback_shown = True
                    self.feedback_key = 'rzut'
                    self.feedback_until = self.elapsed + 4.0
            else:
                self.mist.cancel_gather()
        self.was_held = held

    def refresh(self):
        if self.done:
            key = 'przerwano' if self.ended_early else 'koniec'
            msg = teksty.STATES[key].format(obraz=painting_label())
        elif not self.running:
            key = 'czekanie'
            msg = teksty.STATES[key]
        elif self.paused:
            key = 'pauza'
            msg = teksty.STATES[key]
        elif self.elapsed < self.feedback_until:
            key = self.feedback_key
            msg = teksty.STATES[key]
        else:
            key, msg = teksty.stage_message(self.stage, self.elapsed - self.stage_start, self.trial_done,
                                            PAINTING_KEY)
        hint = teksty.HINTS['koniec' if self.done else 'czekanie' if not self.running
                            else 'pauza' if self.paused else 'trwa']
        if hint != self.last_hint:
            self.hint.message(hint)
            self.last_hint = hint
        if key != self.last_key:
            self.text.message(msg)
            self.last_key = key
            if self.running and not self.paused or self.done:
                self.voice.say(key)

    def update(self, dt):
        self.rig.look(dt)
        self.meadow.update(dt)
        self.veil.setPosition(self.rig.head())
        self.voice.update(dt, self.paused)
        if not self.paused:
            self.mist.update(dt)
            if self.running:
                self.elapsed = min(SESSION_SECONDS, self.elapsed + dt)
                stage = self.stage_for(self.elapsed)
                if stage != self.stage:
                    self.stage, self.stage_start = stage, self.elapsed
                    if stage == 'exercise':
                        marker(11, 'EXERCISE_START')
                    elif stage == 'closing':
                        marker(12, 'CLOSING_START')
                        self.next_reveal = self.elapsed
                if self.stage == 'closing' and self.elapsed >= self.next_reveal:
                    self.mist.reveal_one()
                    self.next_reveal = self.elapsed + REVEAL_INTERVAL
                if self.elapsed >= SESSION_SECONDS:
                    self.finish()
        self.handle_throw(dt)
        holding = self.mist.holding
        self.hand.update(dt, holding['pos'] if holding else None)
        self.refresh()


closing = False
rig = Rig(display)
meadow = NightMeadow()
mist = ThoughtMist(meadow.painting)
sounds = Sounds()
voice = Voice()
hand = Hand(rig)
experience = Experience(rig, meadow, mist, sounds, voice, hand)


# ----- BIOPAC FOOTER / STOPKA BIOPAC -----
# NDT: WorldViz biopacndt. TTL: physical parallel port via vizparallel.
# NDT: zdarzenia sieciowe. TTL: fizyczny port LPT przez vizparallel.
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
    # Serialize pulses and leave a zero gap / Kolejkuj impulsy i rozdzielaj zerem.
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

def test_marker():
    if not closing:
        marker(3, 'TEST')


def update():
    ttl_tick()
    if closing:
        if marker_failed or (ttl_state == 'IDLE' and not ttl_queue):
            viz.quit()
        return
    dt = min(max(viz.getFrameElapsed(), 0.0), 0.1)
    buttons.update()
    experience.update(dt)


buttons = ControllerButtons(display, [
    ('CONTROLLER_A_BUTTON', experience.on_a),
    ('CONTROLLER_B_BUTTON', experience.on_b),
])
vizact.onkeydown(viz.KEY_RETURN, experience.start)
vizact.onkeydown('p', experience.pause)
vizact.onkeydown('e', experience.stop_early)
vizact.onkeydown('r', experience.reset)
vizact.onkeydown('h', experience.toggle_text)
vizact.onkeydown('t', test_marker)
vizact.onkeydown(viz.KEY_HOME, rig.home)


def request_exit():
    global closing
    if closing:
        return
    experience.abort()
    closing = True
    # update() drains queued TTL pulses before quit / zakoncz impulsy przed wyjsciem.


def on_exit():
    # Forced close can truncate TTL; always try to reset to zero.
    # Wymuszone zamkniecie moze skrocic impuls; sprobuj wyzerowac.
    if not closing:
        experience.abort()
    marker_shutdown()


vizact.onkeydown(viz.KEY_ESCAPE, request_exit)
viz.callback(viz.EXIT_EVENT, on_exit)
vizact.onupdate(0, update)
print('Gwiazdzista noc za mgla mysli | beta 0.3 | ' + mode + ' | ' + PAINTING_FILE)
print('ENTER start | SPACJA (trzymaj/pusc) mysl | P pauza | E zakoncz teraz | R od nowa | H napisy | T test | HOME widok | ESC wyjscie')
