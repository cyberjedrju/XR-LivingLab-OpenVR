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
"""Nocna łąka – Gwiaździsta noc za mgłą myśli – alfa 0.2 (WorldViz Vizard 8.3.1).

Uczestnik stoi nocą na łące otoczonej lasem. Niebo przed nim to obraz
„Gwiaździsta noc” Vincenta van Gogha (1889, domena publiczna), zasnuty mgłą.
Zauważoną myśl „wyciąga z głowy” jako kulę światła i rzuca w niebo. Kula
rozpływa się w mgle i znika, a rozwiany obłok odsłania fragment obrazu.
Pod koniec mgła rozwiewa się sama i uczestnik uważnie ogląda całe dzieło.
Mechanizm: defuzja poznawcza (jak „Liście na strumieniu”) i przekierowanie
uwagi z myśli na dzieło (MBCT, „Jedna minuta z dziełem”).

Obraz: assets/gwiazdzista_noc.jpg (pobierz według pl/INSTRUKCJA.md).
Bez pliku scena działa, a niebo jest jednolicie granatowe.
Nie zapisuje treści myśli ani danych uczestnika.
Prototyp badawczy, nie zwalidowana interwencja kliniczna.

Desktop: ENTER start | przytrzymaj SPACJĘ: wyciągnij myśl, puść: rzuć |
P pauza | E koniec | R od nowa | H napisy | strzałki rozglądanie |
HOME widok | T znacznik testowy | ESC wyjście
VR (Quest przez Link): A start | przytrzymaj spust przy głowie, wykonaj ruch
rzutu i puść | B pauza | klawiatura dla operatora.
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
import time
import vizshape

# ----- KONFIGURACJA / CONFIGURATION -----
MARKER_MODE = 'OFF'     # 'OFF', 'TTL', 'NDT'
TTL_PORT = None         # Verified LPT I/O address / Sprawdzony adres LPT
TTL_PULSE_SECONDS = 0.2 # Pulse width / Szerokosc impulsu
TTL_GAP_SECONDS = 0.05  # Zero interval / Przerwa w stanie 0
SESSION_SECONDS = 300.0 # Docelowo ok. 5 min; w alfie sekwencja jest robocza
SEED = 1107             # Inny seed = inny układ łąki, lasu i gwiazd tła
EYE_HEIGHT = 1.55
PAINTING_FILE = 'assets/gwiazdzista_noc.jpg'  # ścieżka względna do main.py
PAINTING_RADIUS = 45.0  # Odległość „nieba-obrazu” od uczestnika
PAINTING_SPAN = 120.0   # Szerokość kątowa obrazu (stopnie)
PAINTING_BOTTOM = 3.0   # Dolna krawędź obrazu (m) – chowa się za lasem
PAINTING_ASPECT = 1.25  # Proporcje Gwiaździstej nocy (szer./wys.)
PAINTING_CROP = 0.012   # Przycięcie jasnej krawędzi skanu (część szerokości/wysokości)
MIST_COLS, MIST_ROWS = 8, 4   # Siatka miejsc odsłanianych przez kolejne myśli
USE_SHADER_MIST = True  # Miękka mgła w shaderze GLSL; False = prostsze obłoki z geometrii
REVEAL_RADIUS = 0.21    # Promień odsłanianego miejsca (część wysokości obrazu)
ALL_CLEAR_SECONDS = 4.0 # Czas rozwiania całej pozostałej mgły na końcu
FLIGHT_SECONDS = 3.6    # Czas lotu kuli do mgły
GATHER_SECONDS = 1.2    # Czas „wyciągania” myśli (wzrost kuli)
CLEAR_SECONDS = 3.5     # Czas rozwiewania obłoku po dotarciu kuli
RELEASE_COOLDOWN = 1.0
ORB_COLOR = (0.95, 0.85, 0.55)
REVEAL_PHASE = 0.75     # Od tej części sesji pozostała mgła rozwiewa się sama
REVEAL_INTERVAL = 2.5   # Co ile sekund rozwiewa się kolejny obłok w tej fazie
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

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
        viz.clearcolor(0.015, 0.025, 0.07)
        self._sky_gradient()
        self._background_stars()
        self.painting = PaintedSky()
        self._ground_and_grass()
        self._forest()
        self._fireflies()
        self.time = 0.0

    def _sky_gradient(self):
        # Pas poświaty nad horyzontem: od granatu do koloru tła.
        tris = []
        n, r = 48, 95.0
        low, high = (0.10, 0.12, 0.22), (0.015, 0.025, 0.07)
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
        center, edge = (0.05, 0.10, 0.07), (0.02, 0.04, 0.04)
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
            base = (0.04, 0.09 + rng.uniform(0, .04), 0.06)
            tip = (0.18, 0.30 + rng.uniform(0, .08), 0.30)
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
            trunk = (0.05, 0.04, 0.035)
            w = 0.18
            tris += [((x - w, 0, z), trunk), ((x + w, 0, z), trunk), ((x, h * .4, z), trunk)]
            for layer in range(3):
                base_y = h * (.22 + layer * .22)
                rad = h * (.26 - layer * .06)
                top = base_y + h * .38
                dark = (0.02 + layer * .006, 0.05 + layer * .01, 0.05 + layer * .012)
                lit = (0.07, 0.12, 0.15)
                for k in range(8):
                    p, q = k * math.tau / 8, (k + 1) * math.tau / 8
                    tris += [((x + rad * math.cos(p), base_y, z + rad * math.sin(p)), dark),
                             ((x + rad * math.cos(q), base_y, z + rad * math.sin(q)), dark),
                             ((x, top, z), lit)]
        colored_layer(viz.TRIANGLES, tris)

    def _fireflies(self):
        self.flies = []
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
varying vec2 vUv;
float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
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
    vec3 sky = vec3(0.015, 0.025, 0.07);
    float b = min(min(uv.x, 1.0 - uv.x) * 1.25, min(uv.y, 1.0 - uv.y));
    art = mix(sky, art, smoothstep(0.0, 0.3, b));
    vec3 mist = mix(vec3(0.03, 0.04, 0.11), vec3(0.13, 0.15, 0.27), m) + art * 0.04;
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
            viz.vertexColor(0.05, 0.08, 0.18)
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
                         viz.addUniformFloat('crop', PAINTING_CROP)]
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
        self.holding = None
        self.flying = []
        self.sparks = []
        for i in range(60):
            s = glow_sphere(0.02, ORB_COLOR, 0.0)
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
                    center = (painting.point(cu, cv, r), (0.10, 0.12, 0.20))
                    pa = (painting.point(cu + du * wob_a * math.cos(a), cv + dv * wob_a * math.sin(a), r),
                          (0.04, 0.05, 0.10))
                    pb = (painting.point(cu + du * wob_b * math.cos(b), cv + dv * wob_b * math.sin(b), r),
                          (0.04, 0.05, 0.10))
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


# ----- DOŚWIADCZENIE / EXPERIENCE -----
class Experience(object):
    def __init__(self, rig, meadow, mist):
        self.rig, self.meadow, self.mist = rig, meadow, mist
        self.running = self.paused = self.done = False
        self.elapsed = 0.0
        self.last_release = -100.0
        self.feedback_until = -1.0
        self.next_reveal = 0.0
        self.was_held = False
        self.show_text = True
        self.board = vizshape.addBox(size=[2.6, 0.78, 0.03])
        self.board.setPosition([0, 1.0, 3.6])
        self.board.setEuler([0, 12, 0])
        self.board.color([0.03, 0.05, 0.09])
        self.board.disable(viz.LIGHTING)
        self.board.alpha(0.75)
        self.text = viz.addText3D('')
        self.text.alignment(viz.ALIGN_CENTER_CENTER)
        self.text.setPosition([0, 1.07, 3.55])
        self.text.setEuler([0, 12, 0])
        self.text.setScale([0.068] * 3)
        self.text.color(0.86, 0.88, 0.95)
        self.text.disable(viz.LIGHTING)
        self.hint = viz.addText3D('SPACJA/spust: przytrzymaj i puść   P/B: pauza   R: od nowa   H: napisy')
        self.hint.alignment(viz.ALIGN_CENTER_CENTER)
        self.hint.setPosition([0, 0.75, 3.5])
        self.hint.setEuler([0, 12, 0])
        self.hint.setScale([0.04] * 3)
        self.hint.color(0.62, 0.68, 0.8)
        self.hint.disable(viz.LIGHTING)
        self.last_message = None
        self.refresh()

    # Akcje
    def start(self):
        if not self.running and not closing:
            self.mist.reset()
            self.running, self.paused, self.done = True, False, False
            self.elapsed, self.next_reveal = 0.0, 0.0
            self.last_release = -100.0
            marker(1, 'START')

    def finish(self):
        if self.running:
            self.running = False
            self.elapsed = SESSION_SECONDS
            self.mist.cancel_gather()
            for p in self.mist.remaining():
                p['clearing'] = True
            marker(2, 'END')
            self.done = True

    def abort(self):
        if self.running:
            self.running = False
            marker(4, 'ABORT')

    def reset(self):
        if closing:
            return
        self.abort()
        self.paused = self.done = False
        self.elapsed = 0.0
        self.mist.reset()
        self.rig.home()
        marker(5, 'RESET')

    def pause(self):
        if self.running:
            self.paused = not self.paused
            if self.paused:
                self.mist.cancel_gather()

    def toggle_text(self):
        self.show_text = not self.show_text
        for n in (self.board, self.text, self.hint):
            n.visible(self.show_text)

    # Pętla
    def handle_throw(self, dt):
        active = self.running and not self.paused
        held = active and self.rig.throw_held()
        cooled = self.elapsed - self.last_release >= RELEASE_COOLDOWN
        if held and not self.was_held and cooled:
            self.mist.begin_gather(self.rig.hand_position(0.0))
        if held and self.mist.holding:
            k = self.mist.holding['held'] / GATHER_SECONDS
            self.mist.update_gather(self.rig.hand_position(k), dt)
        if not held and self.mist.holding:
            if active and self.mist.throw(self.rig.head(), self.rig.throw_direction()):
                self.last_release = self.elapsed
                self.feedback_until = self.elapsed + 4.0
                marker(10, 'THOUGHT_RELEASED')
            else:
                self.mist.cancel_gather()
        self.was_held = held

    def refresh(self):
        f = self.elapsed / max(1.0, SESSION_SECONDS)
        if self.done:
            msg = ('To jest „Gwiaździsta noc” Vincenta van Gogha (1889).\n'
                   'Myśli odeszły, obraz został. Możesz patrzeć dalej,\n'
                   'jak długo chcesz. R – od nowa, ESC – wyjście.')
        elif not self.running:
            msg = ('Nocna łąka\nNiebo zasnuwa mgła. Stań lub usiądź wygodnie.\n'
                   'Naciśnij ENTER lub A, gdy zechcesz zacząć.')
        elif self.paused:
            msg = 'Pauza\nMożesz przerwać w dowolnym momencie.\nP lub B – powrót do ćwiczenia.'
        elif self.elapsed < self.feedback_until:
            msg = ('Myśl rozpływa się w mgle i znika.\nZobacz, co odsłoniło się na niebie.\n'
                   'Nie musisz sprawdzać, czy myśl wróci.')
        elif f < .10:
            msg = 'Rozejrzyj się: łąka, las, zasnute niebo.\nOddychaj tak, jak jest Ci wygodnie.\nNie musisz niczego zmieniać.'
        elif f < .25:
            msg = ('Gdy zauważysz myśl, nie musisz jej nazywać.\nPrzytrzymaj SPACJĘ lub spust przy głowie,\n'
                   'wyciągnij ją jak kulę światła i rzuć w niebo.')
        elif f < .50:
            msg = 'Za mgłą myśli jest obraz.\nKażda myśl, którą puszczasz, odsłania jego fragment.\nJeśli myśl wraca, możesz ją puścić ponownie.'
        elif f < REVEAL_PHASE:
            msg = 'Możesz puścić kolejną myśl albo tylko patrzeć\nna to, co już widać: kolory, ruch pociągnięć pędzla.\nNie ma właściwej liczby myśli.'
        elif f < .93:
            msg = 'Mgła sama się rozwiewa.\nWybierz jeden szczegół obrazu i przyjrzyj mu się.\nGdy uwaga odpłynie, łagodnie do niego wróć.'
        else:
            msg = 'Popatrz teraz na cały obraz.\nZauważ też kontakt stóp z podłożem\ni dźwięki w swoim pokoju.'
        if msg != self.last_message:
            self.text.message(msg)
            self.last_message = msg

    def update(self, dt):
        self.rig.look(dt)
        self.meadow.update(dt)
        if not self.paused:
            self.mist.update(dt)
            if self.running:
                self.elapsed = min(SESSION_SECONDS, self.elapsed + dt)
                if self.elapsed >= REVEAL_PHASE * SESSION_SECONDS and self.elapsed >= self.next_reveal:
                    self.mist.reveal_one()
                    self.next_reveal = self.elapsed + REVEAL_INTERVAL
                if self.elapsed >= SESSION_SECONDS:
                    self.finish()
        self.handle_throw(dt)
        self.refresh()


closing = False
rig = Rig(display)
meadow = NightMeadow()
mist = ThoughtMist(meadow.painting)
experience = Experience(rig, meadow, mist)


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
    ('CONTROLLER_A_BUTTON', experience.start),
    ('CONTROLLER_B_BUTTON', experience.pause),
])
vizact.onkeydown(viz.KEY_RETURN, experience.start)
vizact.onkeydown('p', experience.pause)
vizact.onkeydown('e', experience.finish)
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
print('Gwiazdzista noc za mgla mysli | alfa 0.2 | ' + mode)
print('ENTER start | SPACJA (trzymaj/pusc) mysl | P pauza | E koniec | R od nowa | H napisy | T test | HOME widok | ESC wyjscie')
