# -*- coding: utf-8 -*-
"""XR Living Lab - Baszta zywiolow (Vizard 8.3.1).
Galeria-skarbiec (blisko) + Baszta widokowa (daleko). Wersja probna: 5 minut.
No external assets or BIOPAC required / Bez zewnetrznych zasobow i BIOPAC.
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

import vizshape
import time
import math
import random

# Configuration / Konfiguracja
MARKER_MODE = 'OFF'     # 'OFF', 'TTL', 'NDT'
TTL_PORT = None         # Verified LPT I/O address / Sprawdzony adres LPT
TTL_PULSE_SECONDS = 0.2 # Pulse width / Szerokosc impulsu
TTL_GAP_SECONDS = 0.05  # Zero interval / Przerwa w stanie 0
SESSION_SECONDS = 300   # Wersja probna: 5 minut / Trial version: 5 minutes

# Wybor miejsca na poczatku / Choose starting place
place_choice = vizinput.choose('Wybierz miejsce / Choose place',
                               ['Galeria-skarbiec (z bliska)', 'Baszta widokowa (z daleka)'])
start_place = 'GALLERY' if place_choice == 0 else 'TOWER'

display = start_display()
mode = display[0]
# Desktop: arrows rotate view. VR: physical head tracking, no artificial motion.
# Desktop: strzalki obracaja widok. VR: sledzenie glowy, bez sztucznego ruchu.
yaw = pitch = 0.0

# Sledzenie klawiszy przez zdarzenia (niezalezne od viz.key.isDown) i wylaczenie
# domyslnej nawigacji, ktora mogla nadpisywac widok.
held = set()

def _kd(key):
    held.add(key)

def _ku(key):
    held.discard(key)

viz.callback(viz.KEYDOWN_EVENT, _kd)
viz.callback(viz.KEYUP_EVENT, _ku)

if mode == 'DESKTOP':
    try:
        viz.cam.setHandler(None)
    except Exception as exc:
        print('cam handler:', exc)

def key_down(*keys):
    for k in keys:
        if k in held:
            return True
        try:
            if viz.key.isDown(k):
                return True
        except Exception:
            pass
    return False

def look():
    global yaw, pitch
    if mode != 'DESKTOP':
        return
    dt = min(viz.getFrameElapsed(), .1)
    yaw += 55 * dt * (int(key_down(viz.KEY_RIGHT, 'd')) - int(key_down(viz.KEY_LEFT, 'a')))
    pitch += 40 * dt * (int(key_down(viz.KEY_DOWN, 's')) - int(key_down(viz.KEY_UP, 'w')))
    pitch = max(-80, min(80, pitch))
    viz.MainView.setEuler([yaw, pitch, 0])

def home():
    global yaw, pitch
    if mode == 'DESKTOP':
        yaw = pitch = 0.0
        viz.MainView.setPosition([0, 1.55, 0])
        viz.MainView.setEuler([0, 0, 0])

# ----- YOUR SCENE / TWOJA SCENA -----
# Gracz zawsze stoi w punkcie (0,0,0) na podlodze. W trybie baszty podloga
# platformy jest na y=0, a pustkowia leza 16 m nizej (y=-16).
# Four elements, left to right in front of the viewer / cztery zywioly przed widzem.
ELEMENTS = [('Ziemia', -54, 'earth'), ('Woda', -18, 'water'),
            ('Ogień', 18, 'fire'), ('Powietrze', 54, 'air')]
BEACON_COLOR = {'earth': [.7, .5, .25], 'water': [.3, .6, 1.0],
                'fire': [1.0, .4, .1], 'air': [.85, .92, 1.0]}
GROUND = -50.0
anims = []          # funkcje animacji f(t) / animation callbacks

def polar(angle_deg, dist):
    a = math.radians(angle_deg)
    return dist * math.sin(a), dist * math.cos(a)

def box(parent, size, pos, color, yaw_deg=0.0):
    n = vizshape.addBox(size=size)
    n.setParent(parent)
    n.setPosition(pos)
    if yaw_deg:
        n.setEuler([yaw_deg, 0, 0])
    n.color(color)
    return n

def cyl(parent, height, radius, pos, color):
    n = vizshape.addCylinder(height=height, radius=radius)
    n.setParent(parent)
    n.setPosition(pos)
    n.color(color)
    return n

def make_element(kind):
    """Jednostkowy pierwiastek zywiolu (srednica ok. 1) / unit-size element."""
    g = viz.addGroup()
    rnd = random.Random(ord(kind[0]) * 13)
    if kind == 'earth':
        core = vizshape.addBox(size=[.7, .7, .7])
        core.setParent(g)
        core.setEuler([20, 30, 10])
        core.color(.42, .3, .2)
        for i in range(18):          # fakturowane odlamki / textured shards
            s = rnd.uniform(.1, .24)
            d = [rnd.uniform(-1, 1) for _ in range(3)]
            n = math.sqrt(sum(x * x for x in d)) or 1.0
            r = rnd.uniform(.42, .6)
            b = vizshape.addBox(size=[s, s * rnd.uniform(.8, 1.8), s])
            b.setParent(g)
            b.setPosition([d[0] / n * r, d[1] / n * r, d[2] / n * r])
            b.setEuler([rnd.uniform(0, 360) for _ in range(3)])
            c = rnd.uniform(.25, .55)
            b.color(c, c * .75, c * .5)
    elif kind == 'water':
        outer = vizshape.addSphere(radius=.5, slices=32, stacks=32)
        outer.setParent(g)
        outer.color(.2, .5, .95)
        outer.alpha(.5)
        inner = vizshape.addSphere(radius=.28, slices=24, stacks=24)
        inner.setParent(g)
        inner.color(.5, .8, 1.0)
        inner.emissive(.3, .6, 1.0)
        for tilt in (0, 60, 120):
            ring = vizshape.addTorus(radius=.62, tubeRadius=.015)
            ring.setParent(g)
            ring.setEuler([tilt, tilt * .5, 0])
            ring.color(.6, .85, 1.0)
            ring.emissive(.3, .5, .8)
        anims.append(lambda t, n=inner: n.setScale([1 + .08 * math.sin(t * 1.1)] * 3))
    elif kind == 'fire':
        specs = [(0, 0, 0, .33, 1.1, [1, .45, .1]), (.18, 0, .05, .22, .8, [1, .25, .05]),
                 (-.2, 0, -.05, .22, .75, [1, .6, .1]), (0, 0, .2, .18, .6, [1, .85, .3]),
                 (.05, 0, -.2, .18, .65, [.9, .2, .05])]
        for i, (x, y, z, r, h, c) in enumerate(specs):
            cone = vizshape.addCone(radius=r, height=h)
            cone.setParent(g)
            cone.setPosition([x, h / 2 - .5, z])
            cone.color(c)
            cone.emissive(c)
            anims.append(lambda t, n=cone, ph=i * 1.3:
                         n.setScale([1, 1 + .1 * math.sin(t * 1.7 + ph), 1]))
    else:  # air
        core = vizshape.addSphere(radius=.1)
        core.setParent(g)
        core.color(1, 1, 1)
        core.emissive(1, 1, 1)
        for i, (rad, e) in enumerate(((.55, (0, 0)), (.42, (60, 0)), (.3, (0, 60)))):
            ring = vizshape.addTorus(radius=rad, tubeRadius=.035)
            ring.setParent(g)
            ring.color(.85, .92, 1.0)
            ring.emissive(.5, .6, .8)
            ring.alpha(.85)
            anims.append(lambda t, n=ring, e=e, k=i + 1:
                         n.setEuler([e[0] + t * 14 * k, e[1] + t * 9 * k, 0]))
    anims.append(lambda t, n=g: n.setEuler([t * 6, 0, 0]))   # powolny obrot / slow spin
    return g

# ---------- Galeria-skarbiec (blisko) ----------
gallery = viz.addGroup()
stone = [.22, .23, .28]
box(gallery, [8, .1, 8], [0, -.05, 0], [.16, .16, .19])
box(gallery, [8.4, .1, 8.4], [0, 3.05, 0], [.14, .14, .17])
box(gallery, [8.4, 3, .2], [0, 1.5, 4.1], stone)
box(gallery, [8.4, 3, .2], [0, 1.5, -4.1], stone)
box(gallery, [.2, 3, 8.4], [4.1, 1.5, 0], stone)
box(gallery, [.2, 3, 8.4], [-4.1, 1.5, 0], stone)
cyl(gallery, .02, 2.4, [0, .01, 0], [.24, .24, .3])
# schody i wejscie za plecami (zejscie pod ziemie) / stairs behind the viewer
for i in range(4):
    box(gallery, [2, .22 * (i + 1), .4], [0, .11 * (i + 1), -3.75 + .4 * (3 - i)], [.3, .29, .32])
box(gallery, [1.8, 2.2, .05], [0, .88 + 1.1, -3.95], [.02, .02, .03])
# --- Piedestaly-prostopadloscjany z mapa 3D na wierzchu i pierwiastkiem na kolumnie w rogu ---
PED_W, PED_D, PED_H = .9, .7, 1.0
TERR_NX, TERR_NZ, TERR_CS = 10, 8, .075
TERR_CX = .03         # srodek mapy w lokalnym ukladzie piedestalu (x w prawo)
TERR_TOP = 1.0        # mapa stoi bezposrednio na blacie piedestalu

def pbox(parent, size, pos, color, unlit=False, alpha=None):
    n = vizshape.addBox(size=size)
    n.setParent(parent)
    n.setPosition(pos)
    n.color(color)
    if unlit:
        n.disable(viz.LIGHTING)
    if alpha is not None:
        n.alpha(alpha)
    return n

def terrarium(ped, kind):
    """Miniaturowa mapa 3D zywiolu, bez szklanej gabloty."""
    rt = random.Random(ord(kind[0]) * 31)
    nx, nz, cs = TERR_NX, TERR_NZ, TERR_CS
    ox = TERR_CX - (nx - 1) * cs / 2.0
    oz = -(nz - 1) * cs / 2.0

    def cell(i, j, h, col, unlit=False):
        pbox(ped, [cs, h, cs], [ox + i * cs, TERR_TOP + h / 2.0, oz + j * cs], col, unlit)

    for i in range(nx):
        for j in range(nz):
            v = rt.uniform(.9, 1.1)
            if kind == 'earth':          # pustynia i strzeliste gory / desert and spiky mountains
                if i in (0, 1, nx - 2, nx - 1):
                    h = .04 + .09 * rt.random()
                    col = [.95, .95, .97] if h > .105 else [.5 * v, .41 * v, .34 * v]
                    cell(i, j, h, col)
                elif j == nz - 1 and 3 <= i <= 6:
                    cell(i, j, .11, [.95, .95, .97])
                else:
                    cell(i, j, .008 + .006 * (1 + math.sin(i * 1.1 + j * .7)),
                         [.85 * v, .7 * v, .45 * v])
            elif kind == 'water':        # ocean z wyspami / ocean with islands
                d1 = math.hypot(i - 4.5, j - 3.5) / 2.0
                d2 = math.hypot(i - 7.5, j - 1.5) / 1.2
                dm = min(d1, d2)
                if dm < 1:
                    h = .02 + (1 - dm) * .03
                    cell(i, j, h, [.3 * v, .55 * v, .22 * v] if dm < .75 else [.85 * v, .78 * v, .5 * v])
                else:
                    cell(i, j, .006, [.1 * v, .32 * v, .62 * v])
            elif kind == 'fire':         # wulkan i lawa / volcano and lava
                dv = math.hypot(i - 4.5, j - 3.5)
                if dv < 4.0:
                    h = .012 + (4.0 - dv) * .024
                    if h > .08 or (i in (4, 5) and j < 3):
                        cell(i, j, h, [1, .38, .06], True)
                    else:
                        cell(i, j, h, [.22 * v, .15 * v, .13 * v])
                elif rt.random() < .12:
                    cell(i, j, .008, [1, .38, .06], True)
                else:
                    cell(i, j, .01, [.14 * v, .09 * v, .08 * v])
            else:                        # niziny w dole / lowlands far below
                col = rt.choice([[.45, .65, .38], [.62, .72, .45], [.4, .6, .8], [.55, .5, .4]])
                cell(i, j, .006, [col[0] * v, col[1] * v, col[2] * v])
    if kind == 'air':                    # wyspy: odwrocone stozki z warstw / floating islands
        for ci, cj, rad, top in ((2.5, 2.5, 1.8, .1), (7, 5, 2.2, .12), (4.5, 6.5, 1.2, .07),
                                 (7.5, 1.5, 1.2, .09)):
            for k in range(4):
                rk = rad - .55 * k
                if rk <= .4:
                    break
                for i in range(nx):
                    for j in range(nz):
                        if math.hypot(i - ci, j - cj) < rk:
                            col = [.3, .55, .22] if k == 0 else [.45, .36, .28]
                            pbox(ped, [cs, .013, cs],
                                 [ox + i * cs, TERR_TOP + top - k * .014, oz + j * cs], col)

for name, ang, kind in ELEMENTS:
    px, pz = polar(ang, 2.0)
    ped = viz.addGroup()
    ped.setParent(gallery)
    ped.setPosition([px, 0, pz])
    ped.setEuler([ang, 0, 0])             # przod piedestalu (-z) zwrocony do widza
    pbox(ped, [PED_W, PED_H - .04, PED_D], [0, (PED_H - .04) / 2, 0], [.3, .3, .34])
    pbox(ped, [PED_W + .06, .04, PED_D + .06], [0, PED_H - .02, 0], [.42, .42, .47])
    terrarium(ped, kind)
    base = vizshape.addCylinder(height=.015, radius=.055)      # kolumna w lewym tylnym rogu
    base.setParent(ped)
    base.setPosition([-.395, 1.0075, .29])
    base.color(.45, .45, .5)
    col = vizshape.addCylinder(height=.18, radius=.04)
    col.setParent(ped)
    col.setPosition([-.395, 1.09, .29])
    col.color(.55, .55, .6)
    el = make_element(kind)
    el.setParent(ped)
    el.setPosition([-.395, 1.25, .29])
    el.setScale([.12, .12, .12])
    label = viz.addText3D(name, pos=[0, .55, -.37], scale=[.06, .06, .06],
                          align=viz.ALIGN_CENTER_BASE)
    label.setParent(ped)
    label.setPosition([0, .55, -.37])
    label.color(.85, .85, .9)

# ---------- Baszta widokowa (cztery okna - cztery krajobrazy) ----------
# Kamienna izba 5x5 m z drewniana podloga. Kazde okno patrzy w inna strone:
# Ziemia (0 st., przod), Woda (90, prawo), Ogien (180, tyl), Powietrze (270, lewo).
# Krajobrazy leza 50 m nizej (GROUND) i sa budowane w wachlarzu +-30 st. przed oknem.
tower = viz.addGroup()
rnd = random.Random(7)
TOWER_ANG = {'earth': 0, 'water': 90, 'fire': 180, 'air': 270}

def P(ang, lat, fwd):
    """Wspolrzedne swiata dla punktu: lat = w prawo, fwd = przed oknem o kacie ang."""
    a = math.radians(ang)
    return (fwd * math.sin(a) + lat * math.cos(a),
            fwd * math.cos(a) - lat * math.sin(a))

def T_box(size, ang, lat, y, fwd, color, unlit=False, pitch=0.0, yaw_extra=0.0):
    x, z = P(ang, lat, fwd)
    n = vizshape.addBox(size=size)
    n.setParent(tower)
    n.setPosition([x, y, z])
    n.setEuler([ang + yaw_extra, pitch, 0])
    n.color(color)
    if unlit:
        n.disable(viz.LIGHTING)
    return n

def T_sphere(radius, ang, lat, y, fwd, color, scale=None, unlit=False, alpha=None):
    x, z = P(ang, lat, fwd)
    n = vizshape.addSphere(radius=radius, slices=14, stacks=10)
    n.setParent(tower)
    n.setPosition([x, y, z])
    if scale:
        n.setScale(scale)
    n.color(color)
    if unlit:
        n.disable(viz.LIGHTING)
    if alpha is not None:
        n.alpha(alpha)
    return n

def T_cyl(height, radius, ang, lat, y, fwd, color, unlit=False):
    x, z = P(ang, lat, fwd)
    n = vizshape.addCylinder(height=height, radius=radius)
    n.setParent(tower)
    n.setPosition([x, y, z])
    n.color(color)
    if unlit:
        n.disable(viz.LIGHTING)
    return n

def T_cone(radius, height, ang, lat, fwd, base_y, color, unlit=False):
    """Stozek z podstawa na wysokosci base_y (niezaleznie od tego, gdzie ma srodek)."""
    x, z = P(ang, lat, fwd)
    n = vizshape.addCone(radius=radius, height=height)
    n.setParent(tower)
    n.setPosition([x, 0, z])
    n.color(color)
    try:
        y = base_y - n.getBoundingBox().ymin
    except Exception:
        y = base_y + height / 2.0
    n.setPosition([x, y, z])
    if unlit:
        n.disable(viz.LIGHTING)
    return n

def ground_fan(ang, y, color, unlit=False, f0=20, f1=620, step=50):
    """Podloze w wachlarzu +-30 st., zeby sasiednie krajobrazy sie nie zakrywaly."""
    f = f0
    while f < f1:
        far = f + step
        half = far * .58 + 8
        T_box([2 * half, 1, step + .5], ang, 0, y - .5, f + step / 2.0, color, unlit)
        f = far

def backdrop(ang, sky, haze, zenith):
    T_box([1500, 700, 2], ang, 0, 0, 650, sky, True)
    T_box([1500, 120, 2], ang, 0, -10, 646, haze, True)
    T_box([1500, 300, 2], ang, 0, 260, 648, zenith, True)

# ----- Izba / the room -----
WOOD = [.35, .23, .13]
for k in range(-6, 7):                   # deski podlogi / floor planks
    c = rnd.uniform(.85, 1.15)
    T_box([.44, .06, 6.2], 0, k * .45, -.03, 0, [.5 * c, .35 * c, .2 * c])
T_box([6.3, .1, 6.3], 0, 0, -.1, 0, [.12, .08, .05])
T_box([6.4, .1, 6.4], 0, 0, 3.25, 0, [.3, .2, .12])      # strop / ceiling
for k in range(-2, 3):                                      # belki / beams
    T_box([.22, .28, 6.2], 0, k * 1.1, 3.06, 0, WOOD)
for z in (-1.6, 1.6):
    T_box([6.2, .22, .22], 0, 0, 3.0, z, WOOD)

def window_wall(ang, name):
    for j in range(8):                   # 8 warstw kamienia po 0,4 m
        for k in range(-4, 5):           # 9 kolumn po 0,7 m
            if abs(k) <= 1 and 1 <= j <= 5:
                continue                 # otwor okienny: 2,1 m x 2,0 m
            c = rnd.uniform(.86, 1.1)
            T_box([.7, .4, .4], ang, k * .7, (j + .5) * .4, 2.7, [.62 * c, .58 * c, .52 * c])
    T_box([2.5, .06, .7], ang, 0, .43, 2.45, WOOD)         # parapet
    T_box([2.5, .15, .6], ang, 0, 2.325, 2.55, WOOD)       # nadproze
    for s in (-1.05, 1.05):
        T_box([.08, 2.0, .3], ang, s, 1.4, 2.5, WOOD)      # ramy okna

for name, gang, kind in ELEMENTS:
    window_wall(TOWER_ANG[kind], name)

# pien-stolik i tablica / stump table and info stand
T_cyl(.45, .38, 0, 0, .225, 0, [.55, .4, .25]).setPosition([-1.5, .225, -1.3])
T_cyl(.01, .36, 0, 0, .455, 0, [.72, .57, .36]).setPosition([-1.5, .455, -1.3])
T_cyl(.9, .04, 0, 0, .45, 0, WOOD).setPosition([1.5, .45, -1.4])
T_box([.55, .03, .4], 0, 1.5, .95, -1.4, [.3, .28, .26], pitch=35)

# ================= ZIEMIA: pustynia i dolina miedzy dwoma pasmami gor =================
def build_earth(a):
    backdrop(a, [.6, .8, .97], [.93, .88, .75], [.38, .62, .9])
    ground_fan(a, GROUND, [.84, .7, .45])
    for i in range(40):                  # wydmy w dolinie / dunes in the valley
        fwd = rnd.uniform(120, 560)
        c = rnd.uniform(.88, 1.08)
        d = T_sphere(rnd.uniform(15, 35), a, rnd.uniform(-60, 60), GROUND, fwd,
                     [.86 * c, .7 * c, .44 * c], scale=[1.5, .22, 1.3])
        d.setEuler([a + rnd.uniform(-15, 15), 0, 0])
    for side in (-1, 1):                 # dwa pasma rownolegle do kierunku patrzenia
        fwd = 130.0
        while fwd < 590:
            h = rnd.uniform(65, 135)
            rad = h * rnd.uniform(.34, .46)
            lat = side * (105 + rnd.uniform(-10, 14))
            c = rnd.uniform(.85, 1.1)
            T_cone(rad, h, a, lat, fwd, GROUND, [.5 * c, .41 * c, .34 * c])
            if h > 90:
                T_cone(rad * .3, h * .28, a, lat, fwd, GROUND + h * .72, [.95, .95, .97])
            fwd += rnd.uniform(24, 34)
    # masyw zamykajacy doline / massif closing the valley
    T_cone(85, 175, a, 0, 600, GROUND, [.45, .4, .4])
    T_cone(26, 50, a, 0, 600, GROUND + 125, [.95, .95, .98])

# ================= WODA: ocean =================
def build_water(a):
    backdrop(a, [.45, .72, .97], [.85, .93, .98], [.3, .55, .9])
    sea = GROUND - 6
    ground_fan(a, sea, [.08, .33, .6], True)

    def drift(n, l0, f, ph):
        def step(t):
            x, z = P(a, l0 + 2.5 * math.sin(t * .35 + ph), f)
            n.setPosition([x, sea + .06, z])
        return step

    for i in range(90):                  # grzywy fal / wave crests
        fwd = rnd.uniform(110, 580)
        lat = rnd.uniform(-.5, .5) * fwd
        w = T_box([rnd.uniform(10, 40), .1, rnd.uniform(.8, 2.0)], a, lat, sea + .06, fwd,
                  [.55, .8, .95], True)
        anims.append(drift(w, lat, fwd, rnd.uniform(0, 6.28)))
    T_sphere(20, a, -90, 90, 500, [1, .96, .75], unlit=True)    # slonce / sun
    for i in range(10):                  # sloneczna sciezka / sun glitter
        fwd = 120 + i * 46
        T_box([rnd.uniform(6, 12) * (1 + i * .12), .1, 3.0], a, -90.0 * fwd / 500, sea + .12,
              fwd, [1, .97, .82], True)
    T_sphere(60, a, 170, sea, 520, [.28, .45, .3], scale=[1.6, .35, 1])   # odlegle wyspy
    T_sphere(45, a, -230, sea, 500, [.3, .46, .32], scale=[1.5, .3, 1])

# ================= OGIEN: wulkan (mniejszy i dalej) =================
def build_fire(a):
    backdrop(a, [.3, .13, .1], [.95, .42, .12], [.12, .06, .07])
    ground_fan(a, GROUND, [.17, .1, .09], True)
    lava = [1, .38, .06]
    for i in range(12):                  # jeziora lawy / lava pools
        fwd = rnd.choice([rnd.uniform(120, 270), rnd.uniform(500, 570)])
        lat = rnd.uniform(-.45, .45) * fwd
        T_box([rnd.uniform(25, 70), .1, rnd.uniform(10, 30)], a, lat, GROUND + .06, fwd, lava, True,
              yaw_extra=rnd.uniform(-30, 30))
    V, R, H = 380.0, 95.0, 95.0
    T_cone(R, H, a, 0, V, GROUND, [.24, .17, .15])
    T_cone(R * .2 * 1.08, H * .2, a, 0, V, GROUND + H * .8, [1, .28, .05], True)
    apex = GROUND + H
    T_sphere(7, a, 0, apex + 1, V, [1, .75, .3], unlit=True)
    L = math.hypot(R, H)
    slope = math.degrees(math.atan2(H, R))
    for phi_deg in (-24, -9, 6, 21):     # strumienie lawy po zboczu / lava streams
        phi = math.radians(phi_deg)
        hr = R * .5 + .8 * H / L
        yc = H * .5 + .8 * R / L
        T_box([4.5, .4, L * .88], a, hr * math.sin(phi), GROUND + yc, V - hr * math.cos(phi),
              lava, True, pitch=-slope, yaw_extra=-phi_deg)

    def smoke(n, r0, ph, dx):
        def step(t):
            u = (t * .03 + ph) % 1.0
            x, z = P(a, dx + u * 110, V)
            n.setPosition([x, apex + 8 + u * 45, z])
            s = r0 * (.6 + u * 1.4)
            n.setScale([s, s * .8, s])
        return step

    for i in range(14):                  # slup dymu / smoke plume
        n = T_sphere(1, a, 0, apex, V, [.18, .16, .17], unlit=True, alpha=.75)
        anims.append(smoke(n, rnd.uniform(12, 26), i / 14.0, rnd.uniform(-8, 8)))

    def ember(n, l0, ph, spd):
        def step(t):
            u = (t * spd + ph) % 1.0
            x, z = P(a, l0 + u * 30, V)
            n.setPosition([x, apex + u * 50, z])
        return step

    for i in range(30):                  # iskry / embers
        n = T_sphere(1.6, a, 0, apex, V, [1, .6, .2], unlit=True)
        anims.append(ember(n, rnd.uniform(-12, 12), rnd.uniform(0, 1), rnd.uniform(.03, .06)))
    for i in range(14):                  # chmury popiolu / ash clouds
        fwd = rnd.uniform(300, 520)
        T_sphere(rnd.uniform(40, 80), a, rnd.uniform(-.4, .4) * fwd, rnd.uniform(30, 90), fwd,
                 [.2, .15, .15], scale=[1, .3, 1], unlit=True, alpha=.8)

# ================= POWIETRZE: latajace wyspy-stozki i przepastne niziny =================
def gcone(g, radius, height, x, base_y, z, color, flip=False):
    """Stozek w grupie g (grupa musi byc jeszcze w punkcie 0,0,0). flip = czubkiem w dol."""
    n = vizshape.addCone(radius=radius, height=height)
    n.setParent(g)
    n.color(color)
    n.setPosition([0, 0, 0])
    if flip:
        n.setEuler([0, 180, 0])
    try:
        bb = n.getBoundingBox()
        dy = base_y - (bb.ymax if flip else bb.ymin)
    except Exception:
        dy = base_y - height / 2.0 if flip else base_y + height / 2.0
    n.setPosition([x, dy, z])
    return n

def gsphere(g, r, pos, scale, color):
    n = vizshape.addSphere(radius=r, slices=14, stacks=10)
    n.setParent(g)
    n.setPosition(pos)
    n.setScale(scale)
    n.color(color)
    return n

def build_air(a):
    backdrop(a, [.42, .68, .97], [.9, .95, 1.0], [.25, .5, .9])
    low = GROUND - 45
    ground_fan(a, low, [.5, .66, .55], True)
    for i in range(50):                  # pola i rzeki w dole / fields and rivers far below
        fwd = rnd.uniform(200, 600)
        lat = rnd.uniform(-.5, .5) * fwd
        col = rnd.choice([[.45, .65, .38], [.62, .72, .45], [.4, .6, .8], [.55, .5, .4]])
        T_box([rnd.uniform(25, 80), .1, rnd.uniform(25, 80)], a, lat, low + .06, fwd, col, True,
              yaw_extra=rnd.uniform(0, 90))

    def cdrift(n, l0, f, y, ph):
        def step(t):
            x, z = P(a, l0 + 6 * math.sin(t * .05 + ph), f)
            n.setPosition([x, y, z])
        return step

    for i in range(40):                  # chmury / clouds
        fwd = rnd.uniform(100, 560)
        lat = rnd.uniform(-.5, .5) * fwd
        y = rnd.uniform(-85, -20)
        n = T_sphere(rnd.uniform(18, 45), a, lat, y, fwd, [1, 1, 1], scale=[1.8, .3, 1.2],
                     unlit=True, alpha=.88)
        anims.append(cdrift(n, lat, fwd, y, rnd.uniform(0, 6.28)))

    def bob(g, x, y, z, ph):
        def step(t):
            g.setPosition([x, y + 1.5 * math.sin(t * .3 + ph), z])
        return step

    for i in range(9):                   # wyspy: odwrocone stozki porosniete zielenia
        fwd = rnd.uniform(130, 440)
        lat = rnd.uniform(-.4, .4) * fwd
        y = rnd.uniform(-30, 45)
        r = rnd.uniform(10, 26)
        g = viz.addGroup()
        g.setParent(tower)
        gcone(g, r * .7, r * 2.0, 0, -.02 * r, 0, [.45, .36, .28], flip=True)   # skalny czubek
        gcone(g, r * 1.03, r * 1.39, 0, 0, 0, [.3, .5, .2], flip=True)          # zielony stozek
        gsphere(g, r * 1.03, [0, 0, 0], [1, .12, 1], [.35, .62, .25])           # laka
        for hx, hz in ((.3, .2), (-.35, -.1), (.05, -.4)):                       # pagorki
            gsphere(g, r * .4, [hx * r, .08 * r, hz * r], [1, .35, 1], [.3, .55, .22])
        for t in range(8):               # drzewa / trees
            ang_t = rnd.uniform(0, 6.28)
            dist = rnd.uniform(0, .75) * r
            gcone(g, r * .07, r * rnd.uniform(.22, .34), dist * math.cos(ang_t), .1 * r,
                  dist * math.sin(ang_t), [.1, .35, .12])
        for t in range(5):               # krzaki / bushes
            ang_t = rnd.uniform(0, 6.28)
            dist = rnd.uniform(0, .8) * r
            gsphere(g, r * .07, [dist * math.cos(ang_t), .13 * r, dist * math.sin(ang_t)],
                    [1, .8, 1], [.45, .7, .25])
        if i % 3 == 0:                   # wodospad / waterfall
            fall = vizshape.addCylinder(height=60, radius=max(.3, r * .04))
            fall.setParent(g)
            fall.setPosition([r * .55, -30, 0])
            fall.color(.8, .92, 1)
            fall.disable(viz.LIGHTING)
            fall.alpha(.7)
        x, z = P(a, lat, fwd)
        g.setPosition([x, y, z])
        anims.append(bob(g, x, y, z, rnd.uniform(0, 6.28)))

import traceback
for _build, _kind in ((build_earth, 'earth'), (build_water, 'water'),
                      (build_fire, 'fire'), (build_air, 'air')):
    try:
        _build(TOWER_ANG[_kind])
    except Exception:
        print('BLAD BUDOWY KRAJOBRAZU / LANDSCAPE BUILD ERROR:', _kind)
        traceback.print_exc()

try:
    viz.MainView.getHeadLight().intensity(.7)
except Exception:
    pass

current_place = None

def set_place(p):
    global current_place
    current_place = p
    gallery.visible(viz.ON if p == 'GALLERY' else viz.OFF)
    tower.visible(viz.ON if p == 'TOWER' else viz.OFF)
    if p == 'GALLERY':
        viz.clearcolor(.02, .02, .04)
    else:
        viz.clearcolor(.55, .72, .95)
        try:
            viz.clip(.1, 1200)
        except Exception:
            pass
    print('PLACE / MIEJSCE:', p)

def toggle_place():
    if closing:
        return
    new = 'TOWER' if current_place == 'GALLERY' else 'GALLERY'
    set_place(new)
    if new == 'GALLERY':
        marker(6, 'PLACE_GALLERY')
    else:
        marker(7, 'PLACE_TOWER')

set_place(start_place)

def animate_scene():
    t = viz.tick()
    for f in anims:
        f(t)

hud = None
if mode == 'DESKTOP':
    hud = viz.addText('', viz.SCREEN, pos=[.02, .95, 0])
    hud.fontSize(22)
    hud.color(1, 1, 1)
    hud.setBackdrop(viz.BACKDROP_OUTLINE)

def update_hud():
    if hud is None:
        return
    place = 'Galeria-skarbiec' if current_place == 'GALLERY' else 'Baszta widokowa'
    if started is None:
        s = 'ENTER: start sesji (5 min)'
    else:
        left = max(0, int(SESSION_SECONDS - (time.monotonic() - started)))
        s = '%d:%02d' % (left // 60, left % 60)
    hud.message('%s | %s | T: miejsce | strzałki: rozglądanie' % (place, s))

vizact.onkeydown('t', toggle_place)
# ----------------------------------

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

started = None

def start():
    global started
    if not closing and started is None:
        started = time.monotonic()
        marker(1,'START')

def end():
    global started
    if started is not None:
        started = None
        marker(2,'END')

def abort():
    global started
    if started is not None:
        started = None
        marker(4,'ABORT')

def reset():
    if closing:
        return
    abort()
    home()
    marker(5,'RESET')

def test_marker():
    if not closing:
        marker(3,'TEST')

def update():
    ttl_tick()
    if closing:
        if marker_failed or (ttl_state == 'IDLE' and not ttl_queue):
            viz.quit()
        return
    look()
    animate_scene()
    update_hud()
    buttons.update()
    if started is not None and time.monotonic() - started >= SESSION_SECONDS:
        end()

buttons = ControllerButtons(display, [
    ('CONTROLLER_A_BUTTON',start),
    ('CONTROLLER_TRIGGER_BUTTON',test_marker),
    ('CONTROLLER_B_BUTTON',end),
])
vizact.onkeydown(viz.KEY_RETURN,start)
vizact.onkeydown(' ',test_marker)
vizact.onkeydown('e',end)
vizact.onkeydown('r',reset)
vizact.onkeydown(viz.KEY_HOME,home)
closing = False

def request_exit():
    global closing
    if closing:
        return
    closing = True
    abort()
    # update() drains queued TTL pulses before quit / zakoncz impulsy przed wyjsciem.

def on_exit():
    # Forced close can truncate TTL; always try to reset to zero.
    # Wymuszone zamkniecie moze skrocic impuls; sprobuj wyzerowac.
    if not closing:
        abort()
    marker_shutdown()

vizact.onkeydown(viz.KEY_ESCAPE, request_exit)
viz.callback(viz.EXIT_EVENT,on_exit)
vizact.onupdate(0,update)
print('ENTER/A: START | SPACE/trigger: TEST | E/B: END | T: miejsce (galeria/baszta) | R: RESET | HOME: view | ESC: exit')
