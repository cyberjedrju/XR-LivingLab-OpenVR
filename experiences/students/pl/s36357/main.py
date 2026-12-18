# -*- coding: utf-8 -*-
"""XR Living Lab - minimal Vizard 8.3.1 starter / minimalny szablon.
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

# Configuration / Konfiguracja
MARKER_MODE = 'OFF'     # 'OFF', 'TTL', 'NDT'
TTL_PORT = None         # Verified LPT I/O address / Sprawdzony adres LPT
TTL_PULSE_SECONDS = 0.2 # Pulse width / Szerokosc impulsu
TTL_GAP_SECONDS = 0.05  # Zero interval / Przerwa w stanie 0
SESSION_SECONDS = 300

display = start_display()
mode = display[0]
# Desktop: arrows rotate view. VR: physical head tracking, no artificial motion.
# Desktop: strzalki obracaja widok. VR: sledzenie glowy, bez sztucznego ruchu.
yaw = pitch = 0.0

def look():
    global yaw, pitch
    if mode != 'DESKTOP':
        return
    dt = min(viz.getFrameElapsed(), .1)
    yaw += 55 * dt * (int(viz.key.isDown(viz.KEY_RIGHT)) - int(viz.key.isDown(viz.KEY_LEFT)))
    pitch += 40 * dt * (int(viz.key.isDown(viz.KEY_DOWN)) - int(viz.key.isDown(viz.KEY_UP)))
    pitch = max(-80, min(80, pitch))
    viz.MainView.setEuler([yaw, pitch, 0])

def home():
    global yaw, pitch
    reset_position()
    if mode == 'DESKTOP':
        yaw = pitch = 0.0
        viz.MainView.setPosition([0, 1.55, 0])
        viz.MainView.setEuler([0, 0, 0])

# ----- YOUR SCENE / TWOJA SCENA -----
# "Pustynia uwaznosci" / "Desert of Mindfulness" - MBCT: decentering + 3-min breathing space.
# Wszystko generowane proceduralnie; dzwiek: gen_audio.py (wlasny, bez licencji zewnetrznych).
import math
import random

random.seed(7)  # powtarzalna scena / repeatable scene
viz.clip(.1, 1000)
viz.clearcolor([.95, .50, .22])

def flat(obj, color, alpha=None):
    obj.color(color)
    obj.disable(viz.LIGHTING)  # styl graficzny, bez cieniowania
    if alpha is not None:
        obj.alpha(alpha)
    return obj

def lerp(a, b, t):
    return a + (b - a) * t

# --- Niebo: kopula z gradientem zmierzchu (podaza za graczem) ---
sky = viz.addGroup()
SKY_STOPS = [(-10, (.95, .50, .22)), (6, (.90, .40, .22)), (22, (.50, .24, .40)),
             (50, (.13, .10, .32)), (90, (.03, .04, .14))]

def sky_color(e):
    for (e0, c0), (e1, c1) in zip(SKY_STOPS, SKY_STOPS[1:]):
        if e <= e1:
            k = (e - e0) / float(e1 - e0)
            return [lerp(c0[i], c1[i], k) for i in range(3)]
    return list(SKY_STOPS[-1][1])

def build_dome(R=300, rings=18, seg=32):
    viz.startLayer(viz.QUADS)
    for i in range(rings):
        e0 = -10 + 100.0 * i / rings
        e1 = -10 + 100.0 * (i + 1) / rings
        for j in range(seg):
            a0, a1 = 2 * math.pi * j / seg, 2 * math.pi * (j + 1) / seg
            for e, a in ((e0, a0), (e0, a1), (e1, a1), (e1, a0)):
                c = sky_color(e)
                er = math.radians(e)
                viz.vertexColor(c[0], c[1], c[2])
                viz.vertex(R * math.cos(er) * math.sin(a), R * math.sin(er), R * math.cos(er) * math.cos(a))
    node = viz.endLayer()
    node.disable(viz.LIGHTING)
    node.disable(viz.CULL_FACE)
    return node

dome = build_dome()
dome.setParent(sky)

# --- Gwiazdy: ~1500 punktow + 2 warstwy migoczace ---
def star_layer(n, size, bmin, R=285):
    viz.startLayer(viz.POINTS)
    viz.pointSize(size)
    for i in range(n):
        el = math.asin(random.uniform(.12, 1.0))   # rownomiernie na polkuli, nad horyzontem
        az = random.uniform(0, 2 * math.pi)
        b = random.uniform(bmin, 1.0)
        warm = random.random()
        viz.vertexColor(b, b * (.85 + .1 * warm), b * (1.0 - .25 * warm))
        viz.vertex(R * math.cos(el) * math.sin(az), R * math.sin(el), R * math.cos(el) * math.cos(az))
    node = viz.endLayer()
    node.disable(viz.LIGHTING)
    node.setParent(sky)
    return node

stars_dim = star_layer(1100, 2, .35)
stars_a = star_layer(220, 3, .6)
stars_b = star_layer(220, 3, .6)

moon = flat(vizshape.addSphere(radius=14), [.25, .62, .55])
moon.setParent(sky)
moon.setPosition([-22, 24, 85])
sun = flat(vizshape.addSphere(radius=4), [1, .93, .75])
sun.setParent(sky)
sun.setPosition([34, 16, 90])

# --- Podloga i wydmy (wokol gracza, 360 stopni) ---
floor = flat(vizshape.addBox(size=[600, .1, 600]), [.78, .33, .12])
floor.setPosition([0, -.06, 0])

RIVER_W = 3.0

def river_z(x):
    return 8 + 2.5 * math.sin(x * .11) + 1.2 * math.sin(x * .27 + 1)

def path_z(x):
    return river_z(x) - 6.0   # sciezka biegnie 6 m od osi rzeki, po stronie gracza

placed = 0
tries = 0
while placed < 34 and tries < 600:
    tries += 1
    dist = random.uniform(14, 90)
    ang = random.uniform(0, 2 * math.pi)
    x, z = math.sin(ang) * dist, math.cos(ang) * dist
    w, h = random.uniform(6, 16), random.uniform(.8, 3.2)
    if dist < w + 6 or abs(z - river_z(x)) < w + 3 or math.hypot(x, z - 14) < w + 2 or math.hypot(x + 16, z - 11) < w + 8 or abs(z - path_z(x)) < w + 3:
        continue
    t = min(dist / 90.0, 1.0)
    d = flat(vizshape.addSphere(radius=1), [.62 + .30 * t, .22 + .30 * t, .08 + .16 * t])
    d.setScale([w, h, w * random.uniform(.6, 1.1)])
    d.setPosition([x, 0, z])
    placed += 1

# --- Rzeka: segmenty podazajace za krzywa + plynace refleksy ---
for i in range(-60, 60):
    x0, x1 = i * 2.0, i * 2.0 + 2.0
    z0, z1 = river_z(x0), river_z(x1)
    length = math.hypot(x1 - x0, z1 - z0) + .15
    yaw_deg = math.degrees(math.atan2(x1 - x0, z1 - z0))
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    bank = flat(vizshape.addBox(size=[RIVER_W + 1.2, .02, length]), [.45, .20, .10])
    bank.setPosition([cx, .01, cz]); bank.setEuler([yaw_deg, 0, 0])
    water = flat(vizshape.addBox(size=[RIVER_W, .04, length]), [.18, .52, .55])
    water.setPosition([cx, .03, cz]); water.setEuler([yaw_deg, 0, 0])

ripples = []
for i in range(46):
    r = flat(vizshape.addBox(size=[random.uniform(.5, 1.3), .02, .05]), [.75, .95, .90], alpha=.7)
    ripples.append([r, random.uniform(-100, 100), random.uniform(-RIVER_W / 2 + .3, RIVER_W / 2 - .3),
                    random.uniform(.5, 1.1)])

# --- Wodospad: skalny prog, tafla wody, strugi, mgielka, basen i kanalik do rzeki ---
WF_X, WF_Z = -16.0, 12.5
ROCK = [[.36, .17, .11], [.42, .20, .12], [.30, .14, .10]]
for i in range(9):
    center = 2 <= i <= 6
    rw = random.uniform(1.3, 2.0)
    rh = 3.3 if center else random.uniform(1.6, 3.0)
    rd = 2.0 if center else random.uniform(1.4, 2.4)
    rx = WF_X + (i - 4) * 1.15
    rz = WF_Z if center else WF_Z + random.uniform(-.2, .9)
    rock = flat(vizshape.addBox(size=[rw, rh, rd]), random.choice(ROCK))
    rock.setPosition([rx, rh / 2 - .05, rz])
    rock.setEuler([0 if center else random.uniform(-18, 18), 0, 0])
WF_FACE_Z = WF_Z - 1.15
fall = flat(vizshape.addBox(size=[1.3, 3.2, .08]), [.45, .80, .82], alpha=.8)
fall.setPosition([WF_X, 1.6, WF_FACE_Z])
fall_streaks = []
for i in range(10):
    s = flat(vizshape.addBox(size=[.07, .55, .05]), [.92, 1, 1], alpha=.85)
    fall_streaks.append([s, -.55 + i * .122, random.uniform(0, 3.0), random.uniform(2.4, 3.6)])
pool = flat(vizshape.addBox(size=[4.2, .04, 2.6]), [.18, .52, .55])
pool.setPosition([WF_X, .03, WF_Z - 2.6])
pool_bank = flat(vizshape.addBox(size=[5.2, .02, 3.6]), [.45, .20, .10])
pool_bank.setPosition([WF_X, .01, WF_Z - 2.6])
chan = flat(vizshape.addBox(size=[1.4, .04, 2.0]), [.18, .52, .55])
chan.setPosition([WF_X, .03, 8.1])
mist = []
for i in range(6):
    m = flat(vizshape.addSphere(radius=.5), [1, 1, 1], alpha=.25)
    m.setPosition([WF_X + random.uniform(-.8, .8), .4, WF_FACE_Z - random.uniform(.2, 1.0)])
    mist.append([m, random.uniform(0, 6)])

# --- Zielen: drzewa przy rzece, krzewy, kepki trawy, plamy ---
GREENS = [[.22, .52, .28], [.32, .62, .30], [.16, .44, .30], [.42, .66, .32]]

def make_tree(x, z, s):
    trunk = flat(vizshape.addBox(size=[.18 * s, 2.2 * s, .18 * s]), [.30, .17, .10])
    trunk.setPosition([x, 1.1 * s, z])
    for k in range(3):
        c = flat(vizshape.addSphere(radius=1), random.choice(GREENS))
        c.setScale([1.1 * s, .55 * s, 1.1 * s])
        c.setPosition([x + random.uniform(-.5, .5) * s, (2.3 + k * .35) * s, z + random.uniform(-.5, .5) * s])

def river_side_point(lo, hi):
    x = random.uniform(-70, 70)
    off = random.uniform(lo, hi) * random.choice([-1, 1])
    while abs(off + 6.0) < 2.2:   # omin pas zlotej sciezki
        off = random.uniform(lo, hi) * random.choice([-1, 1])
    return x, river_z(x) + off

for i in range(16):
    x, z = river_side_point(4.5, 9)
    make_tree(x, z, random.uniform(.9, 1.6))
for x, z in [(WF_X - 3.5, WF_Z - 1.0), (WF_X + 3.8, WF_Z - .5), (WF_X + 1.5, WF_Z + 2.5)]:
    make_tree(x, z, random.uniform(1.0, 1.4))
for i in range(26):
    x, z = river_side_point(3.4, 8)
    b = flat(vizshape.addSphere(radius=1), random.choice(GREENS))
    b.setScale([random.uniform(.5, 1.0), random.uniform(.3, .6), random.uniform(.5, 1.0)])
    b.setPosition([x, .1, z])
for i in range(46):
    x, z = river_side_point(2.6, 6.5)
    for k in range(2):
        g = flat(vizshape.addCone(radius=.07, height=random.uniform(.4, .8)), random.choice(GREENS))
        g.setPosition([x + random.uniform(-.2, .2), .3, z + random.uniform(-.2, .2)])
        g.setEuler([random.uniform(0, 360), random.uniform(-12, 12), random.uniform(-12, 12)])

# Plamy: zielone przy wodzie, piaskowe (ciemniejsze/jasniejsze) na pustyni
for i in range(26):
    r = random.uniform(1.0, 3.0)
    x, z = river_side_point(3.4 + r * .7, 11)
    p = flat(vizshape.addSphere(radius=1), random.choice(GREENS))
    p.setScale([r, .02, r * random.uniform(.5, .9)])
    p.setPosition([x, random.uniform(.012, .026), z])
    p.setEuler([random.uniform(0, 180), 0, 0])
SAND_PATCH = [[.68, .26, .10], [.88, .46, .20], [.58, .22, .09], [.95, .58, .28]]
for i in range(60):
    ang = random.uniform(0, 2 * math.pi)
    dist = random.uniform(5, 60)
    x, z = math.sin(ang) * dist, math.cos(ang) * dist
    r = random.uniform(.8, 3.5)
    if abs(z - river_z(x)) < 3.2 + r or math.hypot(x - WF_X, z - WF_Z) < 8:
        continue
    p = flat(vizshape.addSphere(radius=1), random.choice(SAND_PATCH))
    p.setScale([r, .02, r * random.uniform(.4, .9)])
    p.setPosition([x, random.uniform(.006, .02), z])
    p.setEuler([random.uniform(0, 180), 0, 0])

# --- Chmury (podazaja za graczem, powoli dryfuja) ---
cloud_root = viz.addGroup()
clouds = []
CLOUD_COLS = [[1, .74, .60], [.96, .64, .56], [.86, .56, .62]]
for i in range(18):
    g = viz.addGroup()
    g.setParent(cloud_root)
    col = random.choice(CLOUD_COLS)
    for k in range(random.randint(4, 7)):
        p = flat(vizshape.addSphere(radius=1), col, alpha=.72)
        p.setParent(g)
        p.setScale([random.uniform(7, 14), random.uniform(2, 4), random.uniform(4, 8)])
        p.setPosition([(k - 3) * random.uniform(6, 9), random.uniform(-1, 1.5), random.uniform(-3, 3)])
    cx, cy, cz = random.uniform(-170, 170), random.uniform(42, 75), random.uniform(-170, 170)
    g.setPosition([cx, cy, cz])
    clouds.append([g, cx, cy, cz, random.uniform(.5, 1.5)])

# --- Postac-obserwator w oddali (sylwetka) ---
body = flat(vizshape.addCone(radius=.35, height=1.7), [.12, .05, .04])
body.setPosition([0, .85, 14])
head = flat(vizshape.addSphere(radius=.14), [.12, .05, .04])
head.setPosition([0, 1.8, 14])

# --- Halo oddechu ---
halo = flat(vizshape.addTorus(radius=1, tubeRadius=.02, axis=vizshape.AXIS_Z), [1, .95, .8])
halo.setPosition([0, 1.5, 4])
glow = flat(vizshape.addSphere(radius=1), [.5, .9, .85], alpha=.2)   # swiecacy dysk wewnatrz pierscienia
glow.setScale([1, 1, .02])
glow.setPosition([0, 1.5, 4.02])
HALO_WARM = [1.0, .62, .38]   # wydech: cieply bursztyn
HALO_COOL = [.45, .95, .90]   # wdech: chlodny turkus

# --- Mysli jako dryfujace "pyly" (decentering) ---
wisps = []
for i in range(14):
    w = flat(vizshape.addSphere(radius=.25), [.25, .12, .08], alpha=.55)
    w.setScale([random.uniform(1.2, 2.2), .45, .6])
    w.setPosition([random.uniform(-12, 12), random.uniform(.8, 3.0), random.uniform(10, 18)])
    wisps.append((w, random.uniform(.15, .4)))

# --- Skrzydlate latarnie: wlasny, oryginalny typ maszyn (3 pary lisciastych skrzydel) - w tle ---
LANTERN_BODY = [.10, .36, .40]
LANTERN_WING = [.95, .72, .28]
LANTERN_GLOW = [1, .85, .45]

def make_ornithopter():
    root = viz.addGroup()
    b = flat(vizshape.addSphere(radius=.5), LANTERN_BODY)
    b.setParent(root); b.setScale([.7, .7, 1.25]); b.setPosition([0, 0, 0])
    lamp = flat(vizshape.addSphere(radius=.22), LANTERN_GLOW)
    lamp.setParent(root); lamp.setPosition([0, -.05, .65])
    tail = flat(vizshape.addBox(size=[.07, .07, 2.4]), LANTERN_BODY)
    tail.setParent(root); tail.setPosition([0, 0, -1.8])
    ring = flat(vizshape.addTorus(radius=.35, tubeRadius=.04, axis=vizshape.AXIS_Z), LANTERN_WING)
    ring.setParent(root); ring.setPosition([0, 0, -2.9])
    wings = []
    for zoff in (.8, .1, -.6):
        for side in (-1, 1):
            pivot = viz.addGroup()
            pivot.setParent(root); pivot.setPosition([side * .3, .2, zoff])
            wing = flat(vizshape.addSphere(radius=1), LANTERN_WING, alpha=.7)
            wing.setParent(pivot); wing.setScale([1.4, .02, .32]); wing.setPosition([side * 1.4, 0, 0])
            wings.append((pivot, side, zoff))
    root.setScale([3, 3, 3])
    return root, wings

ornithopters = []
for i in range(4):
    root, wings = make_ornithopter()
    ornithopters.append({'root': root, 'wings': wings,
                         'r': random.uniform(55, 95), 'alt': random.uniform(22, 40),
                         'w': random.choice([-1, 1]) * random.uniform(.025, .045),
                         'a': random.uniform(0, 2 * math.pi), 'ph': random.uniform(0, 6)})

# --- Ksiazka "Dune" (wlasny projekt okladki) + latajace strony z WLASNYMI streszczeniami ---
# UWAGA: tekst powiesci F. Herberta jest chroniony prawem autorskim - strony zawieraja
# krotkie, wlasne streszczenia i mysli uwaznosci, a nie fragmenty ksiazki.
import textwrap

COVER = [.62, .20, .08]
book = viz.addGroup()
for size, pos, col in [([.92, 1.38, .05], [0, 0, .11], COVER),          # tyl
                       ([.86, 1.30, .15], [.01, 0, 0], [.95, .89, .72]),  # strony
                       ([.92, 1.38, .05], [0, 0, -.11], COVER),          # przod
                       ([.06, 1.38, .27], [-.46, 0, 0], [.48, .14, .06])]:  # grzbiet
    part = flat(vizshape.addBox(size=size), col)
    part.setParent(book); part.setPosition(pos)
cover_moon = flat(vizshape.addSphere(radius=1), [.25, .62, .55])
cover_moon.setParent(book); cover_moon.setScale([.26, .26, .01]); cover_moon.setPosition([0, .12, -.14])
cover_dune = flat(vizshape.addSphere(radius=1), [.12, .05, .04])
cover_dune.setParent(book); cover_dune.setScale([.46, .12, .01]); cover_dune.setPosition([0, -.18, -.14])

def txt(message, scale, color, align=viz.ALIGN_LEFT_TOP):
    try:
        t = viz.addText3D(message, scale=[scale, scale, scale], align=align, font='Arial')
    except Exception:
        t = viz.addText3D(message, scale=[scale, scale, scale], align=align)
    t.color(color)
    t.disable(viz.LIGHTING)
    return t

cover_title = txt('DUNE', .12, [1, .9, .7], viz.ALIGN_CENTER_TOP)
cover_title.setParent(book); cover_title.setPosition([0, .62, -.15])
cover_author = txt('Frank Herbert', .06, [1, .9, .7], viz.ALIGN_CENTER_TOP)
cover_author.setParent(book); cover_author.setPosition([0, -.36, -.15])
book.setPosition([2.6, 1.5, 4.2])
book_base = [2.6, 1.5, 4.2]

PAGES = [
    ('KSIĘGA I · Arrakis', 'Pustynna planeta, jedyne źródło cennej przyprawy. Woda jest tu większym bogactwem niż złoto.'),
    ('KSIĘGA I · Przeprowadzka', 'Ród Atreidów obejmuje rządy na Arrakis. Młody Paul czuje, że ten dar może być pułapką.'),
    ('KSIĘGA I · Próba', 'Paul musi zachować spokój mimo bólu i strachu. Uczy się, że uwaga potrafi być tarczą.'),
    ('KSIĘGA I · Zdrada', 'Wrogowie uderzają, a rodzina traci dom. Paul z matką uciekają na otwartą pustynię.'),
    ('KSIĘGA II · Pustynni ludzie', 'Fremeni żyją w zgodzie z suszą. Szanują każdą kroplę i uczą Paula cierpliwości.'),
    ('KSIĘGA II · Piaskowy czerw', 'Aby przetrwać, trzeba wsłuchać się w rytm piasku i poruszać się bez pośpiechu.'),
    ('KSIĘGA II · Wizje', 'Przyprawa wyostrza przeczucia Paula. Widzi wiele możliwych przyszłości naraz.'),
    ('KSIĘGA III · Przewodnik', 'Paul jednoczy ludy pustyni, lecz przekonuje się, że władza i legenda mają swoją cenę.'),
    ('ZATRZYMAJ SIĘ', 'Co zauważasz teraz? Oddech, szum wody, ciepło światła na horyzoncie. Nie musisz niczego zmieniać.'),
    ('MYŚLI JAK PIASEK', 'Myśli przesypują się jak ziarna na wietrze. Możesz je obserwować i pozwolić im odpłynąć.'),
]
page_rng = random.Random()   # bez stalego ziarna: przy kazdym uruchomieniu inny uklad
floating_pages = []
for title, body in PAGES:
    g = viz.addGroup()
    paper = flat(vizshape.addBox(size=[1.9, 1.75, .02]), [.96, .90, .76])
    paper.setParent(g); paper.setPosition([0, 0, .03])
    t1 = txt(title, .085, [.10, .38, .36])
    t1.setParent(g); t1.setPosition([-.86, .78, 0])
    t2 = txt(textwrap.fill(body, 24), .082, [.16, .09, .05])
    t2.setParent(g); t2.setPosition([-.86, .52, 0])
    while True:
        ang = page_rng.uniform(0, 2 * math.pi)
        dist = page_rng.uniform(3.5, 8)
        px, pz = math.sin(ang) * dist, math.cos(ang) * dist
        if math.hypot(px - 0, pz - 4) > 2.2 and math.hypot(px - 2.6, pz - 4.2) > 2.2:
            break
    base = [px, page_rng.uniform(1.4, 3.6), pz]
    g.setPosition(base)
    floating_pages.append([g, base, page_rng.uniform(0, 6.3), page_rng.uniform(-6, 6)])

# --- Zlota sciezka WZDLUZ RZEKI (po stronie gracza), z palmami po obu stronach i stronami ---
PATH_X0, PATH_X1 = -40.0, 85.0
path_tiles = []
px_cur = PATH_X0
while px_cur < PATH_X1:
    q0 = (px_cur, path_z(px_cur))
    q1 = (px_cur + 2.2, path_z(px_cur + 2.2))
    tile = flat(vizshape.addBox(size=[1.1, .03, 2.0]), [1, .78, .22], alpha=.85)
    tile.setPosition([(q0[0] + q1[0]) / 2, .075, (q0[1] + q1[1]) / 2])
    tile.setEuler([math.degrees(math.atan2(q1[0] - q0[0], q1[1] - q0[1])), 0, 0])
    path_tiles.append(tile)
    px_cur += 2.2

sparks = []
for i in range(48):
    sp = flat(vizshape.addSphere(radius=.035), [1, .88, .45], alpha=.8)
    sparks.append([sp, random.uniform(PATH_X0, PATH_X1), random.uniform(-.7, .7),
                   random.uniform(0, 2.2), random.uniform(.15, .4)])

GOLDEN_PAGES = [
    ('ZŁOTA ŚCIEŻKA · Idea', 'W dalszych tomach sagi pojawia się plan jednej drogi, która ma pozwolić ludzkości przetrwać bardzo długo.'),
    ('Zagrożenie', 'Największym niebezpieczeństwem nie jest jeden wróg, lecz świat zależny od jednej siły i jednego scenariusza.'),
    ('Rozproszenie', 'Plan zakłada rozejście się ludzi po wielu światach, by żadna katastrofa nie zniszczyła wszystkich naraz.'),
    ('Wizja', 'Przyszłość pokazuje wiele ślepych zaułków i jedną wąską drogę. Mało kto potrafi ją dostrzec.'),
    ('Cena', 'Podążanie tą drogą wymaga ogromnej ofiary od przewodnika i trudnych decyzji przez tysiące lat.'),
    ('Paradoks wolności', 'Długi okres przymusu ma nauczyć ludzi, jak nigdy więcej nie oddawać steru jednej ręce.'),
    ('Krok po kroku', 'Złote kamienie pod stopami przypominają, że nawet daleki cel osiąga się jednym krokiem naraz.'),
    ('Zatrzymaj się', 'Poczuj podłoże pod stopami. Dokąd prowadzi Cię ta ścieżka i co chcesz zabrać ze sobą?'),
]

def build_page(title, body):
    g = viz.addGroup()
    paper = flat(vizshape.addBox(size=[1.9, 1.75, .02]), [.98, .91, .70])
    paper.setParent(g); paper.setPosition([0, 0, .03])
    t1 = txt(title, .085, [.55, .33, .02])
    t1.setParent(g); t1.setPosition([-.86, .78, 0])
    t2 = txt(textwrap.fill(body, 24), .082, [.16, .09, .05])
    t2.setParent(g); t2.setPosition([-.86, .52, 0])
    return g

# Rowne odstepy wzdluz sciezki: strony rozmieszczone co stala DLUGOSC LUKU krzywej (nie co stala wspolrzedna x)
_samples = []
_xx, _acc, _prev = PATH_X0, 0.0, None
while _xx <= PATH_X1:
    _pz = path_z(_xx)
    if _prev is not None:
        _acc += math.hypot(_xx - _prev[0], _pz - _prev[1])
    _samples.append((_xx, _pz, _acc))
    _prev = (_xx, _pz)
    _xx += .25

def arc_at_x(x):
    for sx, sz, sa in _samples:
        if sx >= x:
            return sa
    return _samples[-1][2]

def path_at(arc):
    # punkt sciezki i jednostkowy wektor stycznej dla zadanej dlugosci luku
    for i in range(1, len(_samples)):
        if _samples[i][2] >= arc:
            x0, z0, a0 = _samples[i - 1]
            x1, z1, a1 = _samples[i]
            k = (arc - a0) / (a1 - a0) if a1 > a0 else 0.0
            ln = math.hypot(x1 - x0, z1 - z0) or 1.0
            return x0 + (x1 - x0) * k, z0 + (z1 - z0) * k, (x1 - x0) / ln, (z1 - z0) / ln
    x0, z0, a0 = _samples[-2]
    x1, z1, a1 = _samples[-1]
    ln = math.hypot(x1 - x0, z1 - z0) or 1.0
    return x1, z1, (x1 - x0) / ln, (z1 - z0) / ln

PAGE_SIDE_OFFSET = 2.9
arc_first, arc_last = arc_at_x(-28), arc_at_x(70)
PAGE_SPACING = (arc_last - arc_first) / (len(GOLDEN_PAGES) - 1)   # staly odstep w metrach

side_pages = []
page_slots = []   # (x, strona) - palmy omijaja te miejsca
for k, (title, body) in enumerate(GOLDEN_PAGES):
    px0, pz0, tx, tz = path_at(arc_first + k * PAGE_SPACING)
    side = 1 if k % 2 == 0 else -1          # +1 = strona rzeki, -1 = strona pustyni
    # przesuniecie prostopadle do sciezki -> ten sam odstep boczny na calej trasie
    base = [px0 - tz * side * PAGE_SIDE_OFFSET, 1.5, pz0 + tx * side * PAGE_SIDE_OFFSET]
    g = build_page(title, body)
    g.setPosition(base)
    side_pages.append([g, base, random.uniform(0, 6.3)])
    page_slots.append((px0, side))

# Palmy wzdluz sciezki
def make_palm(x, z, h):
    seg = h / 3.0
    for i in range(3):
        tr = flat(vizshape.addBox(size=[.22 - .04 * i, seg * 1.1, .22 - .04 * i]), [.40, .24, .13])
        tr.setPosition([x + .08 * i, seg * (i + .5), z])
    tx = x + .16
    crown = flat(vizshape.addSphere(radius=.22), [.30, .20, .10])
    crown.setPosition([tx, h, z])
    for k in range(6):
        pv = viz.addGroup()
        pv.setPosition([tx, h, z])
        pv.setEuler([k * 60 + random.uniform(-12, 12), random.uniform(14, 26), 0])
        fr = flat(vizshape.addSphere(radius=1), random.choice(GREENS))
        fr.setParent(pv)
        fr.setScale([.24, .03, 1.45])
        fr.setPosition([0, 0, 1.25])

palm_count = 0
x = PATH_X0 + 3
while x < PATH_X1 and palm_count < 22:
    for side in (1, -1):
        if any(abs(x - px) < 3.2 and side == ps for px, ps in page_slots):
            continue
        if random.random() < .75:
            off = 3.0 if side == 1 else random.uniform(3.6, 4.6)
            make_palm(x + random.uniform(-1, 1), path_z(x) + side * off, random.uniform(3.4, 5.2))
            palm_count += 1
    x += random.uniform(6.5, 9)

# --- Dzwiek: muzyka + rzeka (pliki z gen_audio.py) ---
music = river = None
music_on = [True]
try:
    music = viz.addAudio('chill_loop.wav')
    music.loop(viz.ON); music.volume(.35); music.play()
    river = viz.addAudio('river_loop.wav')
    river.loop(viz.ON); river.volume(.2); river.play()
except Exception as exc:
    print('Audio unavailable; run gen_audio.py / Brak audio; uruchom gen_audio.py:', exc)

def toggle_music():
    music_on[0] = not music_on[0]
    try:
        music.volume(.35 if music_on[0] else 0)
    except Exception:
        pass

vizact.onkeydown('m', toggle_music)

# --- Poruszanie sie po mapie: WASD (+Shift = szybciej); VR: lewy drazek, jesli dostepny ---
cam = [0.0, 0.0]
MAP_LIMIT = 95.0
vr_warned = [False]

def reset_position():
    cam[0] = cam[1] = 0.0
    if mode == 'VR':
        try:
            display[4].postTrans([0, 0, 0])
        except Exception:
            pass

def vr_stick():
    # Prawdopodobne nazwy API; jesli brak - zostaje klawiatura WASD.
    try:
        if display[2].getSessionState() != display[1].SESSION_STATE_FOCUSED:
            return 0.0, 0.0
        hand = display[1].getLeftHand()
        for name in ('getThumbstick', 'getJoystick', 'getStick'):
            fn = getattr(hand, name, None)
            if fn is not None:
                v = fn()
                return float(v[0]), float(v[1])
    except Exception as exc:
        if not vr_warned[0]:
            print('VR stick unavailable; use WASD / Brak drazka; uzyj WASD:', exc)
            vr_warned[0] = True
    return 0.0, 0.0

def move(dt):
    sx = int(viz.key.isDown('d')) - int(viz.key.isDown('a'))
    sy = int(viz.key.isDown('w')) - int(viz.key.isDown('s'))
    if mode == 'VR':
        vx, vy = vr_stick()
        if abs(vx) > .2 or abs(vy) > .2:
            sx, sy = vx, vy
        heading = math.radians(display[3].getSensor().getEuler()[0])
    else:
        heading = math.radians(yaw)
    if sx == 0 and sy == 0:
        return
    speed = (4.5 if viz.key.isDown(viz.KEY_SHIFT_L) else 2.0) * dt
    cam[0] += (math.sin(heading) * sy + math.cos(heading) * sx) * speed
    cam[1] += (math.cos(heading) * sy - math.sin(heading) * sx) * speed
    d = math.hypot(cam[0], cam[1])
    if d > MAP_LIMIT:
        cam[0] *= MAP_LIMIT / d
        cam[1] *= MAP_LIMIT / d
    if mode == 'VR':
        try:
            display[4].postTrans([cam[0], 0, cam[1]])
        except Exception:
            pass
    else:
        viz.MainView.setPosition([cam[0], 1.55, cam[1]])

BREATH_CYCLE = 8.0  # 4 s wdech + 4 s wydech

def scene_update():
    dt = min(viz.getFrameElapsed(), .1)
    now = time.monotonic()
    move(dt)
    sky.setPosition([cam[0], 0, cam[1]])
    # migotanie gwiazd
    stars_a.alpha(.55 + .45 * math.sin(now * 1.1))
    stars_b.alpha(.55 + .45 * math.sin(now * 1.1 + math.pi))
    # mysli
    for w, speed in wisps:
        p = w.getPosition()
        p[0] -= speed * dt
        if p[0] < -14:
            p[0] = 14
        w.setPosition(p)
    # rzeka: refleksy + glosnosc zalezna od odleglosci
    for r in ripples:
        r[1] += r[3] * dt
        if r[1] > 100:
            r[1] = -100
        r[0].setPosition([r[1], .06, river_z(r[1]) + r[2]])
    if river is not None:
        d = min(abs(cam[1] - river_z(cam[0])), math.hypot(cam[0] - WF_X, cam[1] - (WF_Z - 2)))
        river.volume(max(.08, min(1.0, 1.1 - d / 25.0)) * .8)
    # ornitoptery
    for o in ornithopters:
        o['a'] += o['w'] * dt
        a = o['a']
        o['root'].setPosition([o['r'] * math.sin(a), o['alt'] + 1.5 * math.sin(now * .4 + o['ph']),
                               o['r'] * math.cos(a)])
        sgn = 1 if o['w'] > 0 else -1
        o['root'].setEuler([math.degrees(math.atan2(sgn * math.cos(a), -sgn * math.sin(a))), 0,
                            sgn * 6 * math.sin(now * .5 + o['ph'])])
        flap = 14 * math.sin(now * 14 + o['ph'])
        for pivot, side, zoff in o['wings']:
            pivot.setEuler([0, 0, side * flap * (1 if zoff > 0 else -1)])
    # chmury
    cloud_root.setPosition([cam[0], 0, cam[1]])
    for c in clouds:
        c[1] += c[4] * dt
        if c[1] > 170:
            c[1] = -170
        c[0].setPosition([c[1], c[2], c[3]])
    # wodospad
    for s in fall_streaks:
        s[2] += s[3] * dt
        if s[2] > 3.0:
            s[2] -= 3.0
        s[0].setPosition([WF_X + s[1], 3.1 - s[2], WF_FACE_Z - .05])
    for m, ph in mist:
        k = .5 + .5 * math.sin(now * .9 + ph)
        m.setScale([1.0 + .8 * k, .5 + .4 * k, 1.0 + .8 * k])
        m.alpha(.12 + .16 * k)
    # ksiazka i latajace strony (zawsze obrocone twarza do gracza)
    book.setPosition([book_base[0], book_base[1] + .08 * math.sin(now * .8), book_base[2]])
    book.setEuler([25 * math.sin(now * .3), 0, 0])
    for g, base, ph, roll in floating_pages:
        g.setPosition([base[0] + .15 * math.sin(now * .35 + ph), base[1] + .18 * math.sin(now * .6 + ph),
                       base[2] + .15 * math.cos(now * .3 + ph)])
        g.setEuler([math.degrees(math.atan2(base[0] - cam[0], base[2] - cam[1])), 0, roll])
    # zlota sciezka: fala swiatla biegnaca wzdluz kamieni + iskry
    for i, tile in enumerate(path_tiles):
        tile.alpha(.55 + .35 * math.sin(now * 2.0 - i * .45))
    for sp in sparks:
        sp[3] += sp[4] * dt
        if sp[3] > 2.2:
            sp[3] = 0
        sp[0].setPosition([sp[1] + .1 * math.sin(now + sp[1]), .1 + sp[3], path_z(sp[1]) + sp[2]])
    for g, base, ph in side_pages:
        g.setPosition([base[0], base[1] + .12 * math.sin(now * .6 + ph), base[2]])
        g.setEuler([math.degrees(math.atan2(base[0] - cam[0], base[2] - cam[1])), 0, 0])
    # halo: oddech = zmiana rozmiaru, wysokosci i koloru (turkus przy wdechu, bursztyn przy wydechu)
    # Przed startem animacja dziala w tle (pokaz), po starcie liczona od momentu START.
    t = ((now - started) if started is not None else now) % BREATH_CYCLE
    k = .5 - .5 * math.cos(2 * math.pi * t / BREATH_CYCLE)   # 0 (wydech) .. 1 (wdech)
    s = .55 + .75 * k
    col = [lerp(HALO_WARM[i], HALO_COOL[i], k) for i in range(3)]
    halo.setScale([s, s, s])
    halo.setPosition([0, 1.5 + .15 * k, 4])
    halo.color(col)
    glow.setScale([s * .96, s * .96, .02])
    glow.setPosition([0, 1.5 + .15 * k, 4.02])
    glow.color(col)
    glow.alpha(.10 + .25 * k)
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
    scene_update()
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
print('WASD (+Shift): ruch | strzalki: obrot | M: muzyka | ENTER/A: START | SPACE/trigger: TEST | E/B: END | R: RESET | HOME: start | ESC: exit')
