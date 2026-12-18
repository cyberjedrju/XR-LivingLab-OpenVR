# -*- coding: utf-8 -*-
"""XR Living Lab - "Laka malych krokow" / Meadow of small steps.
Vizard 8.3.1, zajecia 3 - wersja beta (okolo 5 minut).

Cel psychologiczny: aktywacja behawioralna (CBT) + uwaznosc na biezace
doswiadczenie (MBCT). Male, natychmiast nagradzane dzialania (sadzenie),
poczucie sprawczosci i kontroli (ksztaltowanie granic wlasnego ogrodu),
kamienie milowe (kumulacja malych sukcesow), pauza uwaznosci i pytanie refleksyjne.
Bez zewnetrznych zasobow (niebo, wzgorza, skrzynka rysowane kodem); dzwieki generowane przy pierwszym uruchomieniu.
"""
import viz
import vizact
import vizinput

# ---------------------------------------------------------------------------
# Shared startup pattern / Wspolny schemat uruchomienia (szablon, bez zmian)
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
import os
import wave
import struct
import zlib
try:
    import vizmat
except Exception:
    vizmat = None

# ---------------------------------------------------------------------------
# Konfiguracja / Configuration
# ---------------------------------------------------------------------------
MARKER_MODE = 'OFF'          # 'OFF', 'TTL', 'NDT'
TTL_PORT = None              # Sprawdzony adres LPT
TTL_PULSE_SECONDS = 0.2
TTL_GAP_SECONDS = 0.05

SESSION_SECONDS = 300        # calosc: 5 minut
INTRO_END = 5                # 0-5 s     krotkie wprowadzenie, potem od razu sadzenie
BOUNDARY_EARLIEST = 50       # krzewy i nozyce: najwczesniej po 50 s, jesli uczestnik posadzil...
BOUNDARY_MIN_FLOWERS = 6     # ...co najmniej tyle kwiatow
BOUNDARY_START = 90          # ...albo najpozniej po 90 s (niezaleznie od liczby kwiatow)
PAUSE_START = 170            # 170-185 s pauza uwaznosci (otoczenie sie uspokaja)
PAUSE_END = 185
OUTRO_START = 250            # 250-300 s zakonczenie
MILESTONES = (5, 10, 20)     # liczba posadzonych kwiatow = maly kamien milowy
MAX_BUTTERFLIES = 11

ASCII_TEXT = False           # True, jesli polskie znaki w Vizardzie sie nie wyswietlaja
SOUND_ON = True
MAX_FLOWERS = 70
MAX_BUSHES = 24
ACTION_COOLDOWN = 0.4        # s, ochrona przed zalewem markerow

# Markery projektu (1-5 to wspolne markery z protokolu BIOPAC)
M_PLANT_FLOWER, M_PLANT_BUSH, M_TRIM_BUSH, M_REMOVE_BUSH = 10, 11, 12, 13
M_STAGE_EXERCISE, M_STAGE_BOUNDARY, M_STAGE_OUTRO = 21, 22, 23
M_MILESTONE, M_PAUSE = 14, 24   # kamien milowy / poczatek pauzy uwaznosci

_PL = str.maketrans('ąćęłńóśźżĄĆĘŁŃÓŚŹŻ', 'acelnoszzACELNOSZZ')


def T(s):
    return s.translate(_PL) if ASCII_TEXT else s


def pl(n, one, few, many):
    if n == 1:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


display = start_display()
mode = display[0]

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
    if mode == 'DESKTOP':
        yaw, pitch = 0.0, 25.0           # lekko w dol: widac pien z koszykiem i lake
        viz.MainView.setPosition([0, 1.55, 0])
        viz.MainView.setEuler([yaw, pitch, 0])


def view_forward():
    try:
        f = viz.MainView.getMatrix().getForward()
        return [f[0], f[1], f[2]]
    except Exception:
        e = viz.MainView.getEuler()
        ya, pi = math.radians(e[0]), math.radians(e[1])
        return [math.sin(ya) * math.cos(pi), -math.sin(pi), math.cos(ya) * math.cos(pi)]


def kill(node):
    try:
        node.remove(children=True)
    except TypeError:
        node.remove()
    except Exception:
        pass


# ---------------------------------------------------------------------------
# DZWIEKI (generowane programowo, folder sounds/ obok main.py)
# ---------------------------------------------------------------------------
try:
    BASE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    BASE = os.getcwd()
SOUND_DIR = os.path.join(BASE, 'sounds')
SOUNDS = {                       # nazwa: (czestotliwosci, czas, szum)
    'plant': ([659.25, 783.99], .8, False),
    'bush': ([329.63, 392.0], .7, False),
    'trim': ([], .15, True),
    'start': ([392.0, 523.25], 1.0, False),
    'end': ([523.25, 659.25, 783.99], 2.2, False),
    'milestone': ([523.25, 659.25, 783.99, 1046.5], 1.4, False),
    'calm': ([440.0, 659.25], 1.8, False),
}


def write_wav(path, freqs, dur, noise):
    rate = 22050
    frames = bytearray()
    for i in range(int(rate * dur)):
        t = i / rate
        if noise:
            s = random.uniform(-1, 1) * math.exp(-18 * t) * .5
        else:
            s = 0.0
            for k, f in enumerate(freqs):
                tl = t - k * .12
                if tl >= 0:
                    s += math.sin(2 * math.pi * f * tl) * math.exp(-4 * tl) * min(1.0, tl * 80)
            s /= max(1, len(freqs))
        frames += struct.pack('<h', int(max(-1.0, min(1.0, s)) * 32767 * .4))
    w = wave.open(path, 'wb')
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(rate)
    w.writeframes(bytes(frames))
    w.close()


def prepare_sounds():
    global SOUND_ON
    if not SOUND_ON:
        return
    try:
        os.makedirs(SOUND_DIR, exist_ok=True)
        for name, (freqs, dur, noise) in SOUNDS.items():
            path = os.path.join(SOUND_DIR, name + '.wav')
            if not os.path.exists(path):
                write_wav(path, freqs, dur, noise)
    except Exception as exc:
        print('Sound disabled / Dzwieki wylaczone:', exc)
        SOUND_ON = False


def play(name):
    if not SOUND_ON:
        return
    try:
        viz.playSound(os.path.join(SOUND_DIR, name + '.wav'))
    except Exception:
        pass


prepare_sounds()

# ---------------------------------------------------------------------------
# SCENA: laka / MEADOW
# ---------------------------------------------------------------------------
HAZE = [.80, .90, .93]
viz.clearcolor(HAZE)
try:
    viz.MainWindow.clip(.1, 200)         # dalsza plaszczyzna, zeby niebo sie zmiescilo
except Exception:
    pass

rng = random.Random(7)
rng = random.Random(7)
TEX_DIR = os.path.join(BASE, 'textures')


def write_png(path, w, h, rows):
    raw = b''.join(b'\x00' + r for r in rows)

    def chunk(t, d):
        c = struct.pack('>I', len(d)) + t + d
        return c + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    png = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) +
           chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))
    f = open(path, 'wb')
    f.write(png)
    f.close()


def make_grass_png(path, size=256):
    """Powtarzalna tekstura trawy (szum + ciemne/jasne zdzbla + drobne kwiatki)."""
    r = random.Random(3)
    grids = {n: [[r.random() for _ in range(n)] for _ in range(n)] for n in (8, 32, 64)}

    def samp(n, x, y):
        g = grids[n]
        fx, fy = x * n, y * n
        ix, iy = int(fx), int(fy)
        tx, ty = fx - ix, fy - iy
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        a, b = g[iy % n][ix % n], g[iy % n][(ix + 1) % n]
        c, d = g[(iy + 1) % n][ix % n], g[(iy + 1) % n][(ix + 1) % n]
        return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty
    dots = [[1, 1, 1], [1, .9, .3], [.95, .6, .75], [.7, .6, 1]]
    rows = []
    for j in range(size):
        row = bytearray()
        for i in range(size):
            x, y = i / size, j / size
            n = .5 * samp(8, x, y) + .3 * samp(32, x, y) + .2 * samp(64, x, y)
            col = [.28 + .24 * n, .56 + .26 * n, .18 + .12 * n]
            k = r.random()
            if k < .08:
                col = [c * .8 for c in col]
            elif k > .93:
                col = [min(1, c * 1.18) for c in col]
            if r.random() < .0:
                col = r.choice(dots)
            row += bytes(min(255, int(c * 255)) for c in col)
        rows.append(bytes(row))
    write_png(path, size, size, rows)


ground = vizshape.addBox(size=[400, .1, 400])
ground.setPosition([0, -.05, 0])
ground.color([.40, .68, .30])
ground.disable(viz.LIGHTING)
try:
    os.makedirs(TEX_DIR, exist_ok=True)
    gpath = os.path.join(TEX_DIR, 'grass_clean.png')
    if not os.path.exists(gpath):
        make_grass_png(gpath)
    grass_tex = viz.addTexture(gpath)
    grass_tex.wrap(viz.WRAP_S, viz.REPEAT)
    grass_tex.wrap(viz.WRAP_T, viz.REPEAT)
    ground.texture(grass_tex)
    tm = vizmat.Transform()
    tm.setScale([200, 200, 1])
    ground.texmat(tm)
    ground.color([1, 1, 1])
except Exception as exc:
    print('Grass texture failed / Tekstura trawy nie dziala:', exc)

clouds = []
clouds = []
butterflies = []


def _unlit(n, col):
    n.color(col)
    n.disable(viz.LIGHTING)
    return n


def _vfunc(*names):
    for nm in names:
        f = getattr(viz, nm, None)
        if f is not None:
            return f
    raise AttributeError(names[0])


def _lerp(a, b, t):
    return [x + (y - x) * t for x, y in zip(a, b)]


SKY_RINGS = [(-14, [.80, .90, .90]), (0, [.82, .92, .94]), (8, [.70, .87, .97]),
             (25, [.50, .76, .96]), (50, [.33, .62, .92]), (90, [.22, .50, .86])]


def build_sky(radius=95.0, segs=36):
    """Rysunkowe niebo: gladki gradient (kolory wierzcholkow), bez rozmytej tekstury."""
    start_layer = _vfunc('startLayer', 'startlayer')
    end_layer = _vfunc('endLayer', 'endlayer')
    vcolor = _vfunc('vertexColor', 'vertexcolor')
    vertex = _vfunc('vertex')
    start_layer(viz.QUADS)
    for i in range(len(SKY_RINGS) - 1):
        (e0, c0), (e1, c1) = SKY_RINGS[i], SKY_RINGS[i + 1]
        for j in range(segs):
            a0, a1 = 2 * math.pi * j / segs, 2 * math.pi * (j + 1) / segs
            for e, c, a in ((e0, c0, a0), (e0, c0, a1), (e1, c1, a1), (e1, c1, a0)):
                er = math.radians(e)
                vcolor(c[0], c[1], c[2])
                vertex(radius * math.cos(er) * math.sin(a), radius * math.sin(er),
                       radius * math.cos(er) * math.cos(a))
    dome = end_layer()
    dome.disable(viz.LIGHTING)
    try:
        dome.disable(viz.CULL_FACE)
    except Exception:
        pass
    return dome


def build_backdrop():
    # slonce z poswiata
    sx, sy, sz = 62, 52, 55
    sun = vizshape.addSphere(radius=4.2, slices=16, stacks=12)
    sun.setPosition([sx, sy, sz])
    _unlit(sun, [1, .96, .72])
    halo = vizshape.addSphere(radius=7.5, slices=16, stacks=12)
    halo.setPosition([sx * 1.01, sy * 1.01, sz * 1.01])
    _unlit(halo, [1, .97, .8])
    halo.alpha(.25)
    # dalekie, blekitne gory (low-poly) z sniegiem
    for i in range(16):
        a = 2 * math.pi * i / 16 + rng.uniform(-.12, .12)
        d = 86
        r, h = rng.uniform(9, 14), rng.uniform(14, 24)
        x, z = math.sin(a) * d, math.cos(a) * d
        m = vizshape.addCone(radius=r, height=h, slices=7)
        m.setPosition([x, h / 2 - 2, z])
        m.setEuler([rng.uniform(0, 360), 0, 0])
        _unlit(m, [.52 + rng.uniform(0, .05), .64 + rng.uniform(0, .04), .80])
        cap = vizshape.addCone(radius=r * .3, height=h * .3, slices=7)
        cap.setPosition([x, h * .7 + h * .15 - 2, z])
        _unlit(cap, [.96, .97, 1.0])
    # lagodne wzgorza: dalsze jasniejsze (efekt glebi), blizsze bardziej zielone
    green, haze = [.30, .62, .30], [.62, .82, .80]
    for i in range(26):
        a = 2 * math.pi * i / 26 + rng.uniform(-.1, .1)
        d = rng.uniform(58, 80)
        w, h = rng.uniform(12, 22), rng.uniform(3.5, 8)
        hill = vizshape.addSphere(radius=1, slices=14, stacks=8)
        hill.setPosition([math.sin(a) * d, -h * .45, math.cos(a) * d])
        hill.setScale([w, h, rng.uniform(8, 12)])
        hill.setEuler([math.degrees(a), 0, 0])
        t = (d - 58) / 22.0
        c = _lerp(green, haze, .15 + .5 * t)
        _unlit(hill, [c[0] + rng.uniform(-.03, .03), c[1] + rng.uniform(-.03, .03), c[2]])


def make_cloud(x, y, z):
    g = viz.addGroup()
    n = rng.randint(4, 6)
    for k in range(n):
        puff = vizshape.addSphere(radius=rng.uniform(1.7, 2.6), slices=12, stacks=8)
        puff.setParent(g)
        puff.setPosition([(k - n / 2.0) * 1.9 + rng.uniform(-.4, .4),
                          rng.uniform(-.1, .7) * (1 if 0 < k < n - 1 else .3),
                          rng.uniform(-.6, .6)])
        puff.setScale([1.3, .65, 1])
        _unlit(puff, [1, 1, 1] if k % 2 else [.94, .96, 1.0])
    g.setPosition([x, y, z])
    return g


def build_scenery():
    # las wokol laki
    for i in range(46):
        a = rng.uniform(0, math.pi * 2)
        d = rng.uniform(30, 48)
        x, z, sc = math.cos(a) * d, math.sin(a) * d, rng.uniform(.9, 1.5)
        h = rng.uniform(2.2, 3.6) * sc
        trunk = vizshape.addCylinder(height=h, radius=.18 * sc)
        trunk.setPosition([x, h / 2, z])
        _unlit(trunk, [.40, .28, .18])
        tsh = vizshape.addCylinder(height=.004, radius=1.9 * sc)          # miekki cien drzewa
        tsh.setPosition([x - .7 * sc, .004, z - .7 * sc])
        _unlit(tsh, [.10, .25, .08])
        tsh.alpha(.30)
        for k in range(4):
            c = vizshape.addSphere(radius=rng.uniform(1.3, 2.0) * sc, slices=10, stacks=8)
            c.setPosition([x + rng.uniform(-1, 1) * sc, h + rng.uniform(.2, 1.7) * sc,
                           z + rng.uniform(-1, 1) * sc])
            t = rng.uniform(0, .14)
            _unlit(c, [.17 + t, .44 + t * 1.5, .2 + t * .5])
    # kepki trawy
    for i in range(170):
        a, d = rng.uniform(0, math.pi * 2), rng.uniform(2, 22)
        x, z = math.cos(a) * d, math.sin(a) * d
        for k in range(3):
            hh = rng.uniform(.14, .3)
            c = vizshape.addCone(radius=.022, height=hh)
            c.setPosition([x + rng.uniform(-.05, .05), hh / 2, z + rng.uniform(-.05, .05)])
            c.setEuler([rng.uniform(0, 360), 0, rng.uniform(-18, 18)])
            c.color([.22 + rng.uniform(0, .12), .5 + rng.uniform(0, .15), .15])
    # Celowo BEZ dzikich kwiatow: wszystkie kwiaty na lace sadzi uczestnik.
    # Dzieki temu kazdy kolor w polu widzenia jest "jego" malym sukcesem.


class Butterfly:
    def __init__(self):
        self.root = viz.addGroup()
        col = random.choice([[1, .6, .15], [1, 1, 1], [.55, .75, 1], [1, .9, .3]])
        self.wings = []                      # (grupa skrzydla, strona): machaja jak litera V
        dark = [c * .8 for c in col]
        for sx in (-1, 1):
            wg = viz.addGroup()
            wg.setParent(self.root)
            up = vizshape.addSphere(radius=.065, slices=8, stacks=6)      # gorne, wieksze
            up.setParent(wg)
            up.setPosition([sx * .06, 0, .02])
            up.setScale([1, .1, .8])
            _unlit(up, col)
            lo = vizshape.addSphere(radius=.046, slices=8, stacks=6)      # dolne, mniejsze
            lo.setParent(wg)
            lo.setPosition([sx * .045, 0, -.035])
            lo.setScale([1, .1, .8])
            _unlit(lo, dark)
            self.wings.append((wg, sx))
        body = vizshape.addSphere(radius=.017, slices=6, stacks=6)
        body.setParent(self.root)
        body.setScale([1, 1, 3])
        _unlit(body, [.15, .12, .1])
        self.cx, self.cz = random.uniform(-3, 3), random.uniform(1.5, 5)
        self.rad = random.uniform(1.2, 3.0)
        self.sp = random.uniform(.25, .5) * random.choice([-1, 1])
        self.ph = random.uniform(0, 6.28)
        self.h = random.uniform(.6, 1.4)

    def update(self, now):
        a = now * self.sp + self.ph
        self.root.setPosition([self.cx + self.rad * math.cos(a),
                               self.h + .15 * math.sin(now * 2 + self.ph),
                               self.cz + self.rad * .7 * math.sin(a)])
        self.root.setEuler([math.degrees(math.atan2(-self.rad * math.sin(a) * self.sp,
                                                     .7 * self.rad * math.cos(a) * self.sp)), 0, 0])
        ang = 28 + 32 * math.sin(now * 14 + self.ph)        # kat uniesienia skrzydel 0-60 stopni
        for wg, sx in self.wings:
            wg.setEuler([0, 0, -sx * ang])


try:
    build_sky()
    build_backdrop()
except Exception as exc:
    print('Sky/backdrop failed / Niebo lub tlo nie dziala:', exc)
for i in range(9):                        # chmury (rysunkowe, wolno dryfuja)
    a, d = rng.uniform(0, 2 * math.pi), rng.uniform(25, 60)
    clouds.append(make_cloud(math.sin(a) * d, rng.uniform(24, 34), math.cos(a) * d))

try:
    build_scenery()
except Exception as exc:
    print('Scenery partly failed / Scenografia czesciowo nie dziala:', exc)
try:
    for i in range(5):
        butterflies.append(Butterfly())
except Exception as exc:
    print('Butterflies failed / Motyle nie dzialaja:', exc)
BASE_BUTTERFLIES = len(butterflies)

# Drewniana skrzynka z nasionami (bez zadnych "latajacych" elementow)
BASKET = [.45, 0, 1.45]                    # nazwa zachowana: pozycja skrzynki (uzywana przez kod sadzenia)
PED = .7                                   # wysokosc pnia, na ktorym stoi skrzynka
stump = vizshape.addCylinder(height=PED, radius=.3)
stump.setPosition([BASKET[0], PED / 2, BASKET[2]])
stump.color([.45, .3, .18])
stump_top = vizshape.addCylinder(height=.012, radius=.31)
stump_top.setPosition([BASKET[0], PED + .006, BASKET[2]])
stump_top.color([.72, .56, .36])
stump_shadow = vizshape.addCylinder(height=.004, radius=.5)
stump_shadow.setPosition([BASKET[0] - .15, .004, BASKET[2] - .15])
_unlit(stump_shadow, [.10, .25, .08])
stump_shadow.alpha(.30)


def build_seedbox():
    W, D, H, TH = .36, .26, .15, .018
    g = viz.addGroup()
    g.setPosition([BASKET[0], PED + .012, BASKET[2]])
    g.setEuler([12, 0, 0])

    def box(size, pos, col):
        b = vizshape.addBox(size=size)
        b.setParent(g)
        b.setPosition(pos)
        b.color(col)
        return b
    box([W, .012, D], [0, .006, 0], [.33, .22, .12])                       # dno
    for k, yc in enumerate((.046, .116)):                                    # dwa rzedy desek
        col = [[.64, .45, .26], [.56, .38, .21]][k]
        for sz in (-1, 1):
            box([W, .068, TH], [0, yc, sz * (D / 2 - TH / 2)], col)          # przod / tyl
        for sx in (-1, 1):
            box([TH, .068, D - 2 * TH], [sx * (W / 2 - TH / 2), yc, 0], col)  # boki
    for sx in (-1, 1):                                                       # slupki w rogach
        for sz in (-1, 1):
            box([TH * 1.4, H, TH * 1.4], [sx * (W / 2 - TH * .7), H / 2, sz * (D / 2 - TH * .7)],
                [.36, .24, .13])
    rx, rz = (W - 2 * TH - .01) / 2, (D - 2 * TH - .01) / 2                  # kopiec nasion
    mound = vizshape.addSphere(radius=1, slices=14, stacks=8)
    mound.setParent(g)
    mound.setPosition([0, .125, 0])
    mound.setScale([rx, .05, rz])
    mound.color([.78, .62, .34])
    sr = random.Random(11)
    for i in range(46):                                                      # pojedyncze nasiona
        while True:
            x, z = sr.uniform(-rx, rx), sr.uniform(-rz, rz)
            q = 1 - (x / rx) ** 2 - (z / rz) ** 2
            if q > .05:
                break
        seed = vizshape.addSphere(radius=.011, slices=6, stacks=4)
        seed.setParent(g)
        seed.setPosition([x, .125 + .05 * math.sqrt(q) + .004, z])
        seed.setScale([1, .65, 1.5])
        seed.setEuler([sr.uniform(0, 180), 0, 0])
        seed.color(sr.choice([[.55, .38, .2], [.85, .7, .4], [.35, .24, .14], [.7, .55, .3]]))
    for i, col in enumerate(([.9, .35, .3], [.3, .55, .9], [.98, .85, .3])):   # torebki z nasionami
        pk = box([.075, .11, .004], [(i - 1) * .1, .19, -.075], col)
        pk.setEuler([(i - 1) * 8, -10, 0])
        lb = box([.045, .04, .004], [(i - 1) * .1, .2, -.0725], [1, 1, .95])
        lb.setEuler([(i - 1) * 8, -10, 0])
    return g


seedbox = build_seedbox()

# Pierscien celowania (wzrok): gdzie posadzisz / zetniesz
class CursorRing:
    """Cienki, pulsujacy pierscien z lekkim wypelnieniem (zamiast bialego owalu)."""

    def __init__(self, segs=36):
        self.root = viz.addGroup()
        self.parts = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            d = vizshape.addSphere(radius=.07, slices=6, stacks=4)
            d.setParent(self.root)
            d.setPosition([math.sin(a), 0, math.cos(a)])
            d.setScale([1, .12, 1])
            d.disable(viz.LIGHTING)
            self.parts.append(d)
        fill = vizshape.addCylinder(height=.006, radius=.92)
        fill.setParent(self.root)
        fill.disable(viz.LIGHTING)
        fill.alpha(.18)
        self.parts.append(fill)
        self._col = None

    def color(self, col):
        if self._col != list(col):
            self._col = list(col)
            for p in self.parts:
                p.color(col)

    def setScale(self, v):
        self.root.setScale(v)

    def setPosition(self, v):
        self.root.setPosition(v)

    def visible(self, v):
        self.root.visible(v)


cursor = CursorRing()
cursor.visible(viz.OFF)


# ---------------------------------------------------------------------------
# PANELE TEKSTOWE (przestrzenne - dzialaja i na monitorze, i w goglach)
# ---------------------------------------------------------------------------
class Panel:
    def __init__(self, text_scale, dist, dy):
        self.ts, self.dist, self.dy = text_scale, dist, dy
        self.root = viz.addGroup()
        self.bg = vizshape.addBox(size=[1, 1, .02])
        self.bg.setParent(self.root)
        self.bg.setPosition([0, 0, .03])
        self.bg.color([.08, .12, .15])
        self.bg.alpha(.6)
        self.bg.disable(viz.LIGHTING)
        self.txt = viz.addText3D('', scale=[text_scale] * 3, align=viz.ALIGN_CENTER_CENTER)
        self.txt.setParent(self.root)
        self.txt.setPosition([0, 0, 0])
        self.txt.color([1, 1, 1])
        self.txt.disable(viz.LIGHTING)
        self.root.visible(viz.OFF)
        self.pending = None
        self.hide_at = None

    def say(self, text, duration=None, delay=0.0):
        now = time.monotonic()
        self.pending = (now + delay, T(text), duration)

    def hide(self):
        self.pending = None
        self.hide_at = None
        self.root.visible(viz.OFF)

    def _show(self, text, duration, now):
        lines = text.split('\n')
        w = max(len(x) for x in lines) * self.ts * .52 + .5
        h = len(lines) * self.ts * 1.1 + .35
        self.txt.message(text)
        self.bg.setScale([w, h, 1])
        self.txt.setPosition([0, 0, 0])                                  # tekst wysrodkowany w ramce
        pos = viz.MainView.getPosition()
        f = view_forward()
        n = max(1e-3, math.sqrt(f[0] ** 2 + f[1] ** 2 + f[2] ** 2))
        f = [f[0] / n, f[1] / n, f[2] / n]
        ya = math.degrees(math.atan2(f[0], f[2]))
        pa = math.degrees(math.asin(max(-1.0, min(1.0, -f[1]))))
        pa = max(-10.0, min(8.0, pa))     # panel wyzej, zeby nie zaslanial skrzynki
        r, p = math.radians(ya), math.radians(pa)
        d = self.dist
        y = max(pos[1] - math.sin(p) * d + self.dy, h / 2 + .3)    # nigdy nizej niz nad trawa
        self.root.setPosition([pos[0] + math.sin(r) * math.cos(p) * d, y,
                               pos[2] + math.cos(r) * math.cos(p) * d])
        self.root.setEuler([ya, pa, 0])
        self.root.visible(viz.ON)
        self.hide_at = None if duration is None else now + duration

    def update(self, now):
        if self.pending is not None and now >= self.pending[0]:
            _, text, duration = self.pending
            self.pending = None
            self._show(text, duration, now)
        if self.hide_at is not None and now >= self.hide_at:
            self.hide_at = None
            self.root.visible(viz.OFF)


main_panel = Panel(.065, 2.4, .0)        # instrukcje (na wysokosci oczu)
fb_panel = Panel(.045, 2.2, -.45)         # krotkie informacje zwrotne (nizej)

# ---------------------------------------------------------------------------
# ROSLINY I ANIMACJE
# ---------------------------------------------------------------------------
FLOWER_COLORS = [[.95, .55, .7], [.98, .85, .3], [.95, .95, .95],
                 [.65, .5, .9], [.98, .6, .25], [.9, .35, .4]]
TRIM_Y = [1.0, .72, .5]                  # wysokosc krzewu po kolejnych ciach

flowers = []
bushes = []
anims = []
tool = 0                                 # 0 kwiat, 1 krzew, 2 nozyce
TOOL_NAMES = ['Kwiat', 'Krzew', 'Nożyce']
stage = 'IDLE'                           # IDLE, INTRO, EXERCISE, OUTRO, DONE
sched_i = 0
bush_unlocked = False
prompts_done = set()
milestones_done = set()
calm = 1.0                               # 1 = normalnie, ~.3 = spokojnie (pauza uwaznosci, zakonczenie)
wind_t = 0.0                             # "czas wiatru": plynie wolniej, gdy otoczenie sie uspokaja
pause_marked = False
last_action = 0.0
n_flowers_planted = n_bushes_planted = n_trims = 0
aim_state = {'x': 0, 'z': 0, 'ok': False, 'bush': None}


def ease_out_back(x):
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


class Grow:
    def __init__(self, node, s0, s1, dur, back=True, on_done=None, remove_at_end=False):
        self.node, self.s0, self.s1, self.dur = node, s0, s1, dur
        self.back, self.on_done, self.remove_at_end = back, on_done, remove_at_end
        self.t0 = time.monotonic()

    def update(self, now):
        u = (now - self.t0) / self.dur
        if u >= 1:
            self.node.setScale(list(self.s1))
            if self.remove_at_end:
                kill(self.node)
            if self.on_done:
                self.on_done()
            return True
        e = ease_out_back(u) if self.back else u * u * (3 - 2 * u)
        self.node.setScale([a + (b - a) * e for a, b in zip(self.s0, self.s1)])
        return False

    def dispose(self):
        if self.remove_at_end:
            kill(self.node)


class SeedFlight:
    def __init__(self, tx, tz, on_land):
        self.node = vizshape.addSphere(radius=.03, slices=8, stacks=6)
        self.node.color([.5, .35, .18])
        self.s = [BASKET[0], PED + .24, BASKET[2]]
        self.t = [tx, .03, tz]
        self.on_land, self.t0, self.dur = on_land, time.monotonic(), .6

    def update(self, now):
        u = min(1.0, (now - self.t0) / self.dur)
        p = [self.s[0] + (self.t[0] - self.s[0]) * u,
             self.s[1] + (self.t[1] - self.s[1]) * u + 4 * .45 * u * (1 - u),
             self.s[2] + (self.t[2] - self.s[2]) * u]
        self.node.setPosition(p)
        if u >= 1:
            kill(self.node)
            self.on_land()
            return True
        return False

    def dispose(self):
        kill(self.node)


class Leaf:
    def __init__(self, x, y, z):
        self.node = vizshape.addBox(size=[.04, .01, .07])
        self.node.color([.2 + random.uniform(0, .1), .55, .2])
        self.p = [x, y, z]
        self.v = [random.uniform(-.8, .8), random.uniform(.8, 1.8), random.uniform(-.8, .8)]
        self.t0 = self.last = time.monotonic()
        self.node.setPosition(self.p)

    def update(self, now):
        dt = now - self.last
        self.last = now
        self.v[1] -= 4 * dt
        for i in range(3):
            self.p[i] += self.v[i] * dt
        self.node.setPosition(self.p)
        if self.p[1] < .01 or now - self.t0 > 1.0:
            kill(self.node)
            return True
        return False

    def dispose(self):
        kill(self.node)


class Sparkle:
    """Zlota iskra / platek unoszacy sie po posadzeniu: dodatkowa, natychmiastowa nagroda."""

    def __init__(self, x, y, z, col):
        self.node = vizshape.addSphere(radius=.014, slices=6, stacks=4)
        self.node.color(col)
        self.node.disable(viz.LIGHTING)
        a, sp = random.uniform(0, 2 * math.pi), random.uniform(.15, .5)
        self.v = [math.cos(a) * sp, random.uniform(.5, 1.1), math.sin(a) * sp]
        self.p = [x, y, z]
        self.life = random.uniform(.8, 1.3)
        self.t0 = self.last = time.monotonic()
        self.node.setPosition(self.p)

    def update(self, now):
        dt = now - self.last
        self.last = now
        self.v[1] -= .9 * dt
        for i in range(3):
            self.p[i] += self.v[i] * dt
        u = (now - self.t0) / self.life
        if u >= 1 or self.p[1] < .01:
            kill(self.node)
            return True
        self.node.setPosition(self.p)
        k = max(.05, 1 - u * u)
        self.node.setScale([k, k, k])
        return False

    def dispose(self):
        kill(self.node)


SPARK_GOLD = [[1, .9, .4], [1, 1, .8], [1, .75, .3]]
SPARK_GREEN = [[.6, 1, .5], [.85, 1, .7], [.4, .9, .4]]


def burst(x, z, cols, n):
    for _ in range(n):
        anims.append(Sparkle(x + random.uniform(-.04, .04), .08 + random.uniform(0, .12),
                             z + random.uniform(-.04, .04), random.choice(cols)))


FLOWER_KINDS = ['daisy'] * 3 + ['poppy'] * 2 + ['tulip'] * 2 + ['lavender'] * 2 + ['cornflower'] * 2


def _sph(g, pos, radius, scale, color, euler=None):
    n = vizshape.addSphere(radius=radius, slices=8, stacks=6)
    n.setParent(g)
    n.setPosition(pos)
    n.setScale(scale)
    n.color(color)
    if euler:
        n.setEuler(euler)
    return n


def _petals(g, count, h, radial, size, scale, color, pitch=0.0, dy=0.0, jitter=0.0):
    for k in range(count):
        a = 2 * math.pi * k / count
        col = [min(1, max(0, c + random.uniform(-jitter, jitter))) for c in color]
        _sph(g, [radial * math.sin(a), h + dy, radial * math.cos(a)], size, scale, col,
             [math.degrees(a), pitch, 0])


def build_flower(g, kind):
    """Rysuje kwiat danego gatunku w grupie g; zwraca wysokosc lodygi."""
    h = {'daisy': random.uniform(.32, .45), 'poppy': random.uniform(.45, .6),
         'tulip': random.uniform(.4, .55), 'lavender': random.uniform(.4, .55),
         'cornflower': random.uniform(.45, .6)}[kind]
    stem = vizshape.addCylinder(height=h, radius=.014 if kind != 'lavender' else .01)
    stem.setParent(g)
    stem.setPosition([0, h / 2, 0])
    stem.color([.2, .55, .2])
    lw = 1.6 if kind != 'tulip' else 2.4          # tulipan ma dluzsze liscie
    for k in range(3):                                # trzy liscie zamiast dwoch: pelniejsza roslina
        a = k * 2.1 + random.uniform(-.5, .5)
        _sph(g, [.06 * math.sin(a), .08, .06 * math.cos(a)], .05, [.25, .1, lw],
             [.18 + random.uniform(0, .08), .5, .16], [math.degrees(a), -35, 0])
    if kind == 'daisy':
        _petals(g, 14, h, .06, .036, [.3, .12, 1.5], [1, 1, .97])
        _sph(g, [0, h + .004, 0], .034, [1, .6, 1], [.98, .8, .15])
    elif kind == 'poppy':
        col = random.choice([[.9, .12, .1], [.95, .35, .12], [.92, .2, .25]])
        _petals(g, 5, h, .05, .065, [1, .3, .9], col, pitch=-28, jitter=.05)
        _sph(g, [0, h + .005, 0], .026, [1, .8, 1], [.15, .1, .12])
    elif kind == 'tulip':
        col = random.choice([[.95, .45, .6], [.98, .85, .3], [.9, .2, .25], [.7, .5, .9], [1, .95, .9]])
        _petals(g, 4, h, .02, .042, [.8, 1.55, .7], col, pitch=-8, dy=.035, jitter=.04)
    elif kind == 'lavender':
        for k in range(9):
            col = random.choice([[.62, .45, .9], [.55, .38, .85], [.7, .55, .95]])
            _sph(g, [random.uniform(-.006, .006), h - .13 + k * .018, random.uniform(-.006, .006)],
                 max(.01, .026 - k * .0012), [1, 1.5, 1], col)
    else:   # chaber
        _petals(g, 10, h, .055, .034, [.3, .12, 1.6], [.3, .42, .92], pitch=-6, jitter=.05)
        _sph(g, [0, h + .004, 0], .03, [1, .6, 1], [.25, .15, .45])
    return h


def make_flower(x, z):
    g = viz.addGroup()
    kind = random.choice(FLOWER_KINDS)
    build_flower(g, kind)
    fsh = vizshape.addCylinder(height=.004, radius=.1)                    # cien pod kwiatem
    fsh.setParent(g)
    fsh.setPosition([-.03, .003, -.03])
    fsh.color([.10, .25, .08])
    fsh.alpha(.30)
    fsh.disable(viz.LIGHTING)
    yaw = random.uniform(0, 360)
    g.setPosition([x, 0, z])
    g.setEuler([yaw, 0, 0])
    g.setScale([.001] * 3)
    return {'node': g, 'x': x, 'z': z, 's': random.uniform(.9, 1.2), 'kind': kind,
            'yaw': yaw, 'ph': random.uniform(0, 6.28), 'ready': False}


BUSH_KINDS = ['leafy', 'blossom', 'berry']


def make_bush(x, z):
    g = viz.addGroup()
    kind = random.choice(BUSH_KINDS)
    base = random.choice([[.12, .40, .16], [.16, .48, .2], [.10, .36, .18]])
    shadow = vizshape.addCylinder(height=.004, radius=.5)
    shadow.setParent(g)
    shadow.setPosition([0, .003, 0])
    shadow.color([.17, .34, .13])
    shadow.disable(viz.LIGHTING)
    for i in range(random.randint(10, 13)):
        a = random.uniform(0, 2 * math.pi)
        rr = random.uniform(0, .3) * (1 if i > 2 else .3)
        y = .15 + random.uniform(0, .32) * (1 - rr / .55)
        r = random.uniform(.15, .26)
        k = min(1.0, y / .55) * .1 + random.uniform(-.03, .04)
        _sph(g, [rr * math.cos(a), y, rr * math.sin(a)], r, [1, .9, 1],
             [base[0] + k, base[1] + k * 1.4, base[2] + k * .5])
    if kind != 'leafy':
        for i in range(16):
            a = random.uniform(0, 2 * math.pi)
            e = random.uniform(.15, 1.0)
            ex = math.sqrt(1 - e * e)
            col = (random.choice([[1, .75, .85], [1, 1, 1], [.98, .88, .4]]) if kind == 'blossom'
                   else [.8, .1, .15])
            _sph(g, [.4 * ex * math.cos(a), .2 + .32 * e, .4 * ex * math.sin(a)],
                 .022 if kind == 'blossom' else .018, [1, 1, 1], col)
    g.setPosition([x, 0, z])
    g.setEuler([random.uniform(0, 360), 0, 0])
    g.setScale([.001] * 3)
    b = random.uniform(.9, 1.2)
    return {'node': g, 'x': x, 'z': z, 'bs': b, 'level': 0, 'scale': [b, b, b], 'ready': False,
            'kind': kind}


def spot_valid(kind, x, z):
    pos = viz.MainView.getPosition()
    if math.hypot(x - pos[0], z - pos[2]) < .5:
        return False
    if math.hypot(x - BASKET[0], z - BASKET[2]) < .45:
        return False
    if math.hypot(x, z) > 9:
        return False
    if kind == 'flower':
        if len(flowers) >= MAX_FLOWERS:
            return False
        return (all(math.hypot(x - f['x'], z - f['z']) > .22 for f in flowers) and
                all(math.hypot(x - b['x'], z - b['z']) > .55 for b in bushes))
    if len(bushes) >= MAX_BUSHES:
        return False
    return (all(math.hypot(x - b['x'], z - b['z']) > .8 for b in bushes) and
            all(math.hypot(x - f['x'], z - f['z']) > .45 for f in flowers))


def clear_garden():
    for a in anims:
        a.dispose()
    del anims[:]
    for rec in flowers + bushes:
        kill(rec['node'])
    del flowers[:]
    del bushes[:]
    while len(butterflies) > BASE_BUTTERFLIES:     # dodatkowe motyle z kamieni milowych
        kill(butterflies.pop().root)
    milestones_done.clear()


def available_tools():
    return [0, 1, 2] if bush_unlocked else [0]


def set_tool(t):
    global tool
    tool = t
    fb_panel.say('Narzędzie: ' + TOOL_NAMES[tool], 2.5)


def cycle_tool():
    if stage != 'EXERCISE' or closing:
        return
    tools = available_tools()
    if len(tools) == 1:
        fb_panel.say('Krzewy i nożyce odblokują się za chwilę.', 3)
        return
    set_tool(tools[(tools.index(tool) + 1) % len(tools)] if tool in tools else 0)


def check_milestones():
    """Maly kamien milowy (5/10/20 kwiatow): wiecej motyli, cichy dzwiek, krotki tekst."""
    n = n_flowers_planted
    if n not in MILESTONES or n in milestones_done:
        return
    milestones_done.add(n)
    marker(M_MILESTONE, 'MILESTONE_%d' % n)
    play('milestone')
    try:
        for _ in range(2):
            if len(butterflies) < MAX_BUTTERFLIES:
                bf = Butterfly()
                butterflies.append(bf)
                anims.append(Grow(bf.root, [.01] * 3, [1] * 3, 1.5, back=False))
    except Exception as exc:
        print('Butterfly bonus failed / Dodatkowe motyle nie dzialaja:', exc)
    if n == MILESTONES[1]:
        fb_panel.say('Twoja łąka ożyła.', 4)
    elif n == MILESTONES[-1]:
        fb_panel.say('Zobacz, ile małych kroków już za Tobą.', 4)


def prompt_once(key, text, dur=6):
    if key not in prompts_done:
        prompts_done.add(key)
        fb_panel.say(text, dur)


def act():
    """Sadz kwiat / sadz krzew / tnij krzew (zaleznie od narzedzia)."""
    global last_action, n_flowers_planted, n_bushes_planted, n_trims
    if closing or stage != 'EXERCISE':
        return
    now = time.monotonic()
    if now - last_action < ACTION_COOLDOWN or not aim_state['ok']:
        return
    last_action = now
    x, z = aim_state['x'], aim_state['z']
    if tool == 0:
        rec = make_flower(x, z)
        flowers.append(rec)
        n_flowers_planted += 1
        marker(M_PLANT_FLOWER, 'PLANT_FLOWER')
        s = rec['s']

        def landed(rec=rec, s=s):
            def ready():
                rec['ready'] = True
            anims.append(Grow(rec['node'], [.001] * 3, [s] * 3, 1.4, on_done=ready))
            play('plant')
            burst(x, z, SPARK_GOLD, 12)
        anims.append(SeedFlight(x, z, landed))
        if n_flowers_planted == 1:
            prompt_once('f1', 'Zobacz, jak szybko urósł.', 4)
        check_milestones()
    elif tool == 1:
        rec = make_bush(x, z)
        bushes.append(rec)
        n_bushes_planted += 1
        marker(M_PLANT_BUSH, 'PLANT_BUSH')

        def landed(rec=rec):
            def ready():
                rec['ready'] = True
            anims.append(Grow(rec['node'], [.001] * 3, rec['scale'], 2.2, on_done=ready))
            play('bush')
            burst(x, z, SPARK_GREEN, 14)
        anims.append(SeedFlight(x, z, landed))
    else:
        rec = aim_state['bush']
        if rec is None:
            return
        n_trims += 1
        play('trim')
        for _ in range(6):
            anims.append(Leaf(rec['x'], .3 + .2 * random.random(), rec['z']))
        rec['level'] += 1
        if rec['level'] >= len(TRIM_Y):
            bushes.remove(rec)
            marker(M_REMOVE_BUSH, 'REMOVE_BUSH')
            anims.append(Grow(rec['node'], rec['scale'], [.001] * 3, .35, back=False,
                              remove_at_end=True))
        else:
            new = [rec['bs'], rec['bs'] * TRIM_Y[rec['level']], rec['bs']]
            marker(M_TRIM_BUSH, 'TRIM_BUSH')
            anims.append(Grow(rec['node'], rec['scale'], new, .25, back=False))
            rec['scale'] = new


def compute_aim():
    pos = viz.MainView.getPosition()
    f = view_forward()
    if f[1] < -.08:
        t = -pos[1] / f[1]
        dx, dz = f[0] * t, f[2] * t
    else:
        dx, dz = f[0] * 3, f[2] * 3
    d = math.hypot(dx, dz)
    if d < 1e-3:
        dx, dz, d = f[0], f[2], max(1e-3, math.hypot(f[0], f[2]))
    k = max(.8, min(6.0, d)) / d
    x, z = pos[0] + dx * k, pos[2] + dz * k
    bush = None
    if tool == 2:
        best = .8
        for b in bushes:
            dd = math.hypot(x - b['x'], z - b['z'])
            if b['ready'] and dd < best:
                best, bush = dd, b
        if bush is not None:
            x, z = bush['x'], bush['z']
        ok = bush is not None
    else:
        ok = spot_valid('flower' if tool == 0 else 'bush', x, z)
    aim_state.update(x=x, z=z, ok=ok, bush=bush)


def update_cursor(now):
    r, col = {0: (.2, [1, 1, 1]), 1: (.45, [.7, 1, .6])}.get(tool, (.3, [.6, .6, .6]))
    if tool == 2 and aim_state['bush'] is not None:
        r, col = .55, [1, .6, .1]
    if not aim_state['ok'] and tool != 2:
        col = [1, .3, .3]
    r *= 1 + .06 * math.sin(now * 3)
    cursor.setScale([r, 1, r])
    cursor.setPosition([aim_state['x'], .03, aim_state['z']])
    cursor.color(col)
    cursor.visible(viz.ON)


# ---------------------------------------------------------------------------
# SCENARIUSZ: wprowadzenie -> cwiczenie -> zakonczenie
# ---------------------------------------------------------------------------
def outro_summary():
    n, m = len(flowers), len(bushes)
    return ('Twój ogród to {} {} i {} {}.\nKażdy z nich powstał z jednego małego kroku.'
            .format(n, pl(n, 'kwiat', 'kwiaty', 'kwiatów'), m, pl(m, 'krzew', 'krzewy', 'krzewów')))


SCHEDULE = [   # (czas [s], tekst lub funkcja, czas wyswietlania [s]) - rosnaco wg czasu
    (0, 'Witaj na łące.\nWeź spokojny wdech... i wydech.', 5),
    (5, 'Posadź nasiono w miejscu, które wybierzesz.\nSPACJA lub spust. Przerwanie: R lub B.', 10),
    (30, 'Zauważ kolory wokół siebie.', 6),
    (PAUSE_START, 'Zatrzymaj się i rozejrzyj po swoim ogrodzie.\nCo teraz zauważasz?', 12),
    (OUTRO_START, outro_summary, 12),
    (262, 'Który mały krok dał Ci dziś najwięcej radości?', 12),
    (274, 'Weź spokojny wdech... i wydech.\nTen ogród jest Twoim bezpiecznym miejscem.', 12),
    (288, 'Dziękujemy za udział.', 12),
]

IDLE_TEXT = ('Łąka małych kroków\n\nENTER lub A - rozpocznij (ok. 5 min)\n'
             'W każdej chwili: R lub B - przerwij\nESC - wyjście')
ABORT_TEXT = ('Ćwiczenie zostało przerwane.\nWszystko jest w porządku.\n'
              'Możesz zdjąć gogle i odpocząć.\n\nENTER lub A - zacznij od nowa')


def begin_run():
    global stage, sched_i, bush_unlocked, tool, last_action, calm, pause_marked
    global n_flowers_planted, n_bushes_planted, n_trims
    clear_garden()
    stage, sched_i, bush_unlocked, tool = 'INTRO', 0, False, 0
    last_action = 0.0
    calm, pause_marked = 1.0, False
    n_flowers_planted = n_bushes_planted = n_trims = 0
    prompts_done.clear()
    main_panel.hide()
    fb_panel.hide()
    cursor.visible(viz.OFF)
    play('start')


def to_idle(aborted):
    global stage, bush_unlocked, tool
    clear_garden()
    stage, bush_unlocked, tool = 'IDLE', False, 0
    cursor.visible(viz.OFF)
    fb_panel.hide()
    main_panel.say(ABORT_TEXT if aborted else IDLE_TEXT, None, .4)


def finish_run():
    global stage
    stage = 'DONE'
    cursor.visible(viz.OFF)
    fb_panel.hide()
    main_panel.say('Koniec ćwiczenia.\n' + outro_summary().split('\n')[0] +
                   '\n\nENTER lub A - zacznij od nowa\nESC - wyjście', None, .2)
    play('end')


def game_update(now):
    global stage, bush_unlocked, sched_i, calm, wind_t, pause_marked
    dt = min(viz.getFrameElapsed(), .1)
    el0 = None if started is None else now - started
    quiet = el0 is not None and (PAUSE_START <= el0 < PAUSE_END or el0 >= OUTRO_START)
    calm += ((.3 if quiet else 1.0) - calm) * min(1.0, dt * 1.5)   # plynne wyciszanie / powrot
    wind_t += dt * calm
    for c in clouds:                                   # spokojny dryf chmur
        p = c.getPosition()
        c.setPosition([p[0] + .15 * min(viz.getFrameElapsed(), .1) if p[0] < 65 else -65, p[1], p[2]])
    for bf in butterflies:
        bf.update(wind_t)
    for f in flowers:                                  # lagodne bujanie na wietrze
        if f['ready']:
            f['node'].setEuler([f['yaw'], 3 * math.sin(wind_t * 1.3 + f['ph']),
                                2.5 * math.sin(wind_t * 1.1 + f['ph'] * 1.7)])
    main_panel.update(now)
    fb_panel.update(now)
    for a in anims[:]:
        if a.update(now):
            anims.remove(a)
    if started is None:
        return
    el = now - started
    if stage == 'INTRO' and el >= INTRO_END:
        stage = 'EXERCISE'
        marker(M_STAGE_EXERCISE, 'STAGE_EXERCISE')
    if (stage == 'EXERCISE' and not bush_unlocked and
            (el >= BOUNDARY_START or (el >= BOUNDARY_EARLIEST and n_flowers_planted >= BOUNDARY_MIN_FLOWERS))):
        bush_unlocked = True
        marker(M_STAGE_BOUNDARY, 'STAGE_BOUNDARY')
        main_panel.say('Możesz teraz wyznaczyć granice ogrodu.\nTAB lub A - zmiana narzędzia:\nkwiat, krzew, nożyce.', 10)
    if stage in ('INTRO', 'EXERCISE') and el >= OUTRO_START:
        stage = 'OUTRO'
        cursor.visible(viz.OFF)
        marker(M_STAGE_OUTRO, 'STAGE_OUTRO')
    if stage == 'EXERCISE' and not pause_marked and el >= PAUSE_START:
        pause_marked = True
        marker(M_PAUSE, 'MINDFUL_PAUSE')
        play('calm')
    while sched_i < len(SCHEDULE) and el >= SCHEDULE[sched_i][0]:
        _, text, dur = SCHEDULE[sched_i]
        main_panel.say(text() if callable(text) else text, dur)
        sched_i += 1
    if stage == 'EXERCISE' and el >= 20 and n_flowers_planted < 1:
        prompt_once('hint', 'Spróbuj: SPACJA lub spust, aby posadzić nasiono.', 8)
    if (stage == 'INTRO' and el >= 3) or stage == 'EXERCISE':
        compute_aim()
        update_cursor(now)


def skip_ahead():
    """Tylko do testow: przeskok do nastepnego etapu (klawisz N)."""
    global started
    if started is None:
        return
    el = time.monotonic() - started
    nxt = [b for b in (INTRO_END, BOUNDARY_START, OUTRO_START, SESSION_SECONDS) if b > el + .5]
    if nxt:
        started -= nxt[0] - el


# ---------------------------------------------------------------------------
# BIOPAC FOOTER / STOPKA BIOPAC (szablon; zmienione tylko start/end/abort/reset)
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
        begin_run()
        started = time.monotonic()
        marker(1, 'START')


def end():
    global started
    if started is not None:
        started = None
        marker(2, 'END')
        finish_run()


def abort():
    global started
    if started is not None:
        started = None
        marker(4, 'ABORT')


def reset():
    if closing:
        return
    was_running = started is not None
    abort()
    home()
    marker(5, 'RESET')
    to_idle(was_running)


def test_marker():
    if not closing:
        marker(3, 'TEST')


def on_a():
    # A: start (gdy nic nie trwa) albo zmiana narzedzia (w trakcie cwiczenia)
    if started is None:
        start()
    else:
        cycle_tool()


def update():
    ttl_tick()
    if closing:
        if marker_failed or (ttl_state == 'IDLE' and not ttl_queue):
            viz.quit()
        return
    look()
    buttons.update()
    game_update(time.monotonic())
    if started is not None and time.monotonic() - started >= SESSION_SECONDS:
        end()


# Sterowanie: A = start / zmiana narzedzia, spust = sadz/tnij, B = bezpieczne przerwanie
buttons = ControllerButtons(display, [
    ('CONTROLLER_A_BUTTON', on_a),
    ('CONTROLLER_TRIGGER_BUTTON', act),
    ('CONTROLLER_B_BUTTON', reset),
])

vizact.onkeydown(viz.KEY_RETURN, start)
vizact.onkeydown(' ', act)
vizact.onkeydown(viz.KEY_TAB, cycle_tool)
vizact.onkeydown('t', test_marker)
vizact.onkeydown('e', end)
vizact.onkeydown('r', reset)
vizact.onkeydown('n', skip_ahead)
vizact.onkeydown(viz.KEY_HOME, home)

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
    if not closing:
        abort()
    marker_shutdown()


vizact.onkeydown(viz.KEY_ESCAPE, request_exit)
viz.callback(viz.EXIT_EVENT, on_exit)
vizact.onupdate(0, update)

home()
to_idle(False)
print('ENTER/A: START | SPACJA/spust: sadz/tnij | TAB: narzedzie | R/B: PRZERWIJ | '
      'E: END | T: TEST | N: skok (test) | HOME: widok | ESC: wyjscie')
