# -*- coding: utf-8 -*-
# Copyright (c) 2026 lenar13
# SPDX-License-Identifier: GPL-3.0-only
# Project: Chmury myśli / Clouds of Thought
#
# Na podstawie przykładu „Liście na strumieniu – alfa 0.1”
# (examples/leaves_on_stream/liscie_na_strumieniu_alpha_01.py,
# XR Living Lab IP PAN, GPL-3.0). Funkcje start_display() i ControllerButtons
# przejęto bez zmian. Zmodyfikowano 2026-12-13 (lenar13): strumień i liście
# zastąpiono malowanym niebem, wyspą unoszącą się w chmurach i chmurami myśli,
# dodano słońce, odległe wyspy, własny pejzaż dźwiękowy i nowe komunikaty.
"""Chmury myśli — wersja 0.2 / WorldViz Vizard 8.3.1 / Windows.

Uruchom F5 w Vizardzie i wybierz Desktop lub VR (OpenXR).
ENTER: start sesji; SPACJA: chmura; P: pauza; R: nowa sesja;
H: napisy; M: dźwięk; strzałki: rozglądanie; HOME: przywróć widok; ESC: wyjście.
Quest 3 (Link/Air Link): A start, spust wypuszcza chmurę, B pauza.

Scena jest proceduralna (bez modeli i tekstur). Dźwięki w assets/ są
własnym, wygenerowanym materiałem (zob. pl/LICENCJE_ZASOBOW.md).
Nie zapisuje treści myśli ani danych użytkownika.
Prototyp badawczy, nie zwalidowana interwencja kliniczna.

Źródła API:
https://docs.worldviz.com/vizard/latest/commands/viz/startLayer.htm
https://docs.worldviz.com/vizard/latest/commands/viz/vertex.htm
https://docs.worldviz.com/vizard/latest/commands/viz/addText3D.htm
https://docs.worldviz.com/vizard/latest/commands/vizact/onupdate.htm
https://docs.worldviz.com/vizard/latest/commands/viz/addAudio.htm
"""
import math
import os
import random
import viz
import vizact

# --- Przejęte bez zmian z przykładu Liście na strumieniu (XR Living Lab IP PAN) ---
# Shared startup pattern / Wspolny schemat uruchomienia (WorldViz Vizard 8.3.1).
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
# --- Koniec fragmentu przejętego bez zmian ---

# ---------------------------------------------------------------------------
# PARAMETRY: metry, sekundy. Zmiana SEED daje inny układ chmur i wysp.
# ---------------------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, 'assets')          # ścieżka względna do skryptu

SEED = 1821                    # rok „skyingu” – studiów chmur Johna Constable'a
SESSION_SECONDS = 300.0
DRIFT_SPEED = 0.55             # m/s, tempo oddalania się chmur myśli
AMBIENT_CLOUDS = 14
MAX_USER_CLOUDS = 16           # pula, bez tworzenia obiektów co klatkę
RELEASE_COOLDOWN = 1.5
WIND_SPEED = 0.35              # m/s, dryf dalekich chmur
EYE_HEIGHT = 1.55
SKY_RADIUS = 160.0
SUN_YAW, SUN_ELEVATION = 38.0, 24.0   # stopnie
AMBIENT_VOLUME = 0.35
CHIME_VOLUME = 0.30

# Paleta „malowanego nieba” – pastelowy zmierzch inspirowany studiami chmur
# Constable'a i malarstwem barwnego pola. Własna kompozycja, nie reprodukcja.
ZENITH = (.40, .58, .86)
MIDSKY = (.72, .80, .93)
HORIZON = (1.0, .86, .76)
BELOW = (.80, .76, .90)
SUN_COLOR = (1.0, .93, .74)
CLOUD_LIGHT = (1.0, .98, .95)
CLOUD_SHADOW = (.70, .73, .88)
THOUGHT_TINT = (1.0, .90, .86)        # chmury myśli są lekko brzoskwiniowe


def _sun_dir():
    y, e = math.radians(SUN_YAW), math.radians(SUN_ELEVATION)
    return (math.cos(e) * math.sin(y), math.sin(e), math.cos(e) * math.cos(y))


SUN_DIR = _sun_dir()


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def clamp_color(c):
    return tuple(max(0.0, min(1.0, v)) for v in c)


class HardwareRig(object):
    """Widok: siedzisz na wyspie i patrzysz lekko w górę. Bez wymuszonego ruchu."""
    HOME_YAW, HOME_PITCH = 0.0, -14.0    # ujemny pitch = spojrzenie w górę

    def __init__(self):
        self.yaw, self.pitch = self.HOME_YAW, self.HOME_PITCH
        self.display = start_display()
        self.mode = self.display[0]
        self.home()

    def home(self):
        if self.mode == 'DESKTOP':
            self.yaw, self.pitch = self.HOME_YAW, self.HOME_PITCH
            viz.MainView.setPosition([0, EYE_HEIGHT, 0])
            viz.MainView.setEuler([self.yaw, self.pitch, 0])

    def update(self, dt):
        if self.mode != 'DESKTOP':
            return
        self.yaw += 32 * dt * (int(viz.key.isDown(viz.KEY_RIGHT)) -
                               int(viz.key.isDown(viz.KEY_LEFT)))
        self.pitch += 25 * dt * (int(viz.key.isDown(viz.KEY_DOWN)) -
                                 int(viz.key.isDown(viz.KEY_UP)))
        self.yaw = max(-100, min(100, self.yaw))
        self.pitch = max(-70, min(30, self.pitch))
        viz.MainView.setEuler([self.yaw, self.pitch, 0])


# ---------------------------------------------------------------------------
# Geometria proceduralna
# ---------------------------------------------------------------------------
_vcolor_ok = [hasattr(viz, 'vertexColor')]


def _vertex_color(c):
    if not _vcolor_ok[0]:
        return
    try:
        viz.vertexColor(c[0], c[1], c[2])
    except Exception:
        try:
            viz.vertexColor(list(c))
        except Exception:
            _vcolor_ok[0] = False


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


def colored_mesh(triangles, colors, fallback):
    """Siatka z kolorem każdego wierzchołka – miękkie, malarskie przejścia."""
    viz.startLayer(viz.TRIANGLES)
    for tri, cols in zip(triangles, colors):
        for point, c in zip(tri, cols):
            _vertex_color(c)
            viz.vertex(point)
    node = viz.endLayer()
    if not _vcolor_ok[0]:
        node.color(fallback)
    node.disable(viz.LIGHTING)
    node.disable(viz.CULL_FACE)
    return node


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


def crown(position, radius, height, color, sides=7):
    triangles = []
    for i in range(sides):
        a, b = i * math.tau / sides, (i+1) * math.tau / sides
        triangles.append(((radius*math.cos(a),0,radius*math.sin(a)),
                          (0,height,0),
                          (radius*math.cos(b),0,radius*math.sin(b))))
    node = mesh(triangles, color)
    node.setPosition(position)
    return node


def grid_sphere(fn_point, fn_color, lon, lat):
    """Siatka sfery: fn_point/fn_color(theta, phi) -> punkt / kolor."""
    tris, cols = [], []
    for i in range(lat):
        t0 = -math.pi/2 + math.pi*i/lat
        t1 = -math.pi/2 + math.pi*(i+1)/lat
        for j in range(lon):
            p0 = math.tau*j/lon
            p1 = math.tau*(j+1)/lon
            q = [(t0,p0),(t0,p1),(t1,p1),(t1,p0)]
            pts = [fn_point(t,p) for t,p in q]
            cs = [fn_color(t,p) for t,p in q]
            tris.extend([(pts[0],pts[1],pts[2]), (pts[0],pts[2],pts[3])])
            cols.extend([(cs[0],cs[1],cs[2]), (cs[0],cs[2],cs[3])])
    return tris, cols


def direction(theta, phi):
    return (math.cos(theta)*math.sin(phi), math.sin(theta),
            math.cos(theta)*math.cos(phi))


def sky_color(theta, phi):
    """Malowane niebo: gradient + delikatne „pociągnięcia pędzla” + poświata."""
    if theta >= 0:
        t = (theta / (math.pi/2)) ** .55
        c = lerp(HORIZON, MIDSKY, t*2) if t < .5 else lerp(MIDSKY, ZENITH, (t-.5)*2)
    else:
        c = lerp(HORIZON, BELOW, -theta/.45)
    stroke = (.022*math.sin(phi*7 + theta*11) +
              .016*math.sin(phi*3 - theta*17 + 1.3))
    d = direction(theta, phi)
    cosang = sum(d[i]*SUN_DIR[i] for i in range(3))
    glow = math.exp(-(1.0 - cosang) / .045) * .22
    return clamp_color((c[0] + stroke + glow,
                        c[1] + stroke*.8 + glow*.8,
                        c[2] + stroke*.4 + glow*.45))


def cloud_shade(n, tint):
    """Cieniowanie chmury liczone ręcznie: jasna góra, chłodny spód, ciepła strona słońca."""
    lambert = max(0.0, sum(n[i]*SUN_DIR[i] for i in range(3)))
    t = .55*(n[1]+1)/2 + .45*lambert
    c = lerp(CLOUD_SHADOW, CLOUD_LIGHT, t)
    warm = .05*lambert
    return clamp_color((c[0]*tint[0] + warm, c[1]*tint[1] + warm*.6, c[2]*tint[2]))


def make_cloud(rng, size, tint):
    """Chmura kłębiasta z 5–8 spłaszczonych od spodu kul."""
    tris, cols = [], []
    count = rng.randint(5, 8)
    for k in range(count):
        a = k/(count-1) - .5
        cx = a*size*2.3 + rng.uniform(-.15,.15)*size
        cy = (1-abs(a)*1.6)*size*.45 + rng.uniform(0,.15)*size
        cz = rng.uniform(-.35,.35)*size
        r = size*(.55 + .45*(1-abs(a)*1.5))*rng.uniform(.85,1.1)
        rx, ry, rz = r, r*.85, r*.9
        floor = -ry*.35

        def point(t, p, cx=cx, cy=cy, cz=cz, rx=rx, ry=ry, rz=rz, floor=floor):
            n = direction(t, p)
            return (cx + n[0]*rx, cy + max(n[1]*ry, floor), cz + n[2]*rz)

        def color(t, p):
            return cloud_shade(direction(t, p), tint)

        pt, pc = grid_sphere(point, color, 10, 7)
        tris.extend(pt)
        cols.extend(pc)
    return colored_mesh(tris, cols, lerp(CLOUD_SHADOW, CLOUD_LIGHT, .7))


def island_mesh(rng, radius, depth, grass, rock):
    """Wyspa unosząca się w powietrzu: trawiasta góra i skalny stożek pod spodem."""
    seg = 36
    phase = rng.uniform(0, 6.28)

    def rim(i):
        a = math.tau*i/seg
        r = radius*(1 + .07*math.sin(3*a+phase) + .04*math.sin(5*a+1+phase))
        return (r*math.sin(a), 0.0, r*math.cos(a))

    tris, cols = [], []
    centre, apex = (0.0, 0.0, 0.0), (0.0, -depth, 0.0)
    for i in range(seg):
        a, b = rim(i), rim(i+1)
        g = .03*math.sin(i*1.7)
        tris.append((centre, a, b))
        cols.append((clamp_color((grass[0]+.04, grass[1]+.05, grass[2])),
                     clamp_color((grass[0]+g, grass[1]+g, grass[2])),
                     clamp_color((grass[0]-g, grass[1]-g, grass[2]))))
        lip_a, lip_b = (a[0], -.25, a[2]), (b[0], -.25, b[2])
        tris.extend([(a, b, lip_b), (a, lip_b, lip_a)])
        dark = lerp(grass, rock, .6)
        cols.extend([(dark, dark, rock), (dark, rock, rock)])
        deep = lerp(rock, BELOW, .45)
        tris.append((lip_a, lip_b, apex))
        cols.append((rock, rock, deep))
    return colored_mesh(tris, cols, grass)


# ---------------------------------------------------------------------------
# Scena
# ---------------------------------------------------------------------------
class SkyScene(object):
    def __init__(self):
        rng = random.Random(SEED)
        viz.clip(.1, SKY_RADIUS*2.5)
        viz.clearcolor(*MIDSKY)
        self._build_sky()
        self._build_sun()
        self._build_island(rng)
        self._build_far_islands(rng)

        self.ambient = []
        for i in range(AMBIENT_CLOUDS):
            yaw = math.radians(rng.uniform(-120, 120))
            dist = rng.uniform(35, 85)
            node = make_cloud(rng, rng.uniform(2.6, 5.5), (1, 1, 1))
            self.ambient.append(dict(node=node, x=dist*math.sin(yaw),
                                     y=rng.uniform(9, 30), z=dist*math.cos(yaw),
                                     speed=rng.uniform(.7, 1.3),
                                     phase=rng.uniform(0, 6.28)))
        # Chmury myśli: stała pula, ukryta do chwili wypuszczenia.
        self.thoughts = []
        for i in range(MAX_USER_CLOUDS):
            node = make_cloud(rng, .55, THOUGHT_TINT)
            node.visible(False)
            self.thoughts.append(dict(node=node, active=False, age=0.0,
                                      x=0.0, y=0.0, z=0.0,
                                      phase=rng.uniform(0, 6.28),
                                      speed=rng.uniform(.85, 1.15)))
        self.time = 0.0
        self.update(0)

    def _build_sky(self):
        r = SKY_RADIUS
        tris, cols = grid_sphere(
            lambda t, p: tuple(v*r for v in direction(t, p)),
            sky_color, 48, 22)
        self.sky = colored_mesh(tris, cols, MIDSKY)

    def _build_sun(self):
        dist = SKY_RADIUS*.9
        core, halo = 4.0, 13.0
        edge = sky_color(math.radians(SUN_ELEVATION), math.radians(SUN_YAW))
        tris, cols = [], []
        seg = 32
        for i in range(seg):
            a, b = math.tau*i/seg, math.tau*(i+1)/seg
            ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
            tris.append(((0,0,0), (core*ca,core*sa,0), (core*cb,core*sb,0)))
            cols.append((SUN_COLOR, SUN_COLOR, SUN_COLOR))
            tris.extend([((core*ca,core*sa,0),(halo*ca,halo*sa,0),(halo*cb,halo*sb,0)),
                         ((core*ca,core*sa,0),(halo*cb,halo*sb,0),(core*cb,core*sb,0))])
            cols.extend([(SUN_COLOR, edge, edge), (SUN_COLOR, edge, SUN_COLOR)])
        self.sun = colored_mesh(tris, cols, SUN_COLOR)
        self.sun.setPosition([v*dist for v in SUN_DIR])
        self.sun.setEuler([SUN_YAW, -SUN_ELEVATION, 0])

    def _build_island(self, rng):
        island_mesh(rng, 7.0, 5.5, (.42, .62, .38), (.52, .43, .40))
        for i in range(46):
            a = rng.uniform(0, math.tau)
            d = rng.uniform(1.4, 6.3)
            crown([d*math.sin(a), 0, d*math.cos(a)], rng.uniform(.06, .12),
                  rng.uniform(.18, .38),
                  (.32+rng.uniform(0,.08), .52+rng.uniform(0,.1), .30))
        petals = [(.98,.78,.84), (.96,.92,.66), (.80,.78,.98), (1,1,1)]
        for i in range(36):
            a = rng.uniform(0, math.tau)
            d = rng.uniform(1.2, 6.0)
            box([d*math.sin(a), .07, d*math.cos(a)], [.07,.05,.07],
                rng.choice(petals))
        # Kocyk – miejsce, z którego obserwujesz niebo.
        box([0, .012, 0], [1.4, .02, 1.9], (.86, .74, .62))
        box([0, .024, -.55], [1.4, .02, .08], (.70, .52, .46))

    def _build_far_islands(self, rng):
        for i in range(5):
            yaw = math.radians(-70 + i*35 + rng.uniform(-8, 8))
            dist = rng.uniform(45, 75)
            node = island_mesh(rng, rng.uniform(3, 6), rng.uniform(4, 8),
                               (.50, .66, .52), (.60, .54, .60))
            node.setPosition([dist*math.sin(yaw), rng.uniform(-8, 6),
                              dist*math.cos(yaw)])

    def release(self):
        free = next((c for c in self.thoughts if not c['active']), None)
        if free is None:   # pula pełna: użyj chmury, która odpłynęła najdalej
            free = max(self.thoughts, key=lambda c: c['z'])
        free.update(active=True, age=0.0, x=.35*math.sin(self.time*.7),
                    y=EYE_HEIGHT + .9, z=4.6)
        free['node'].visible(True)
        self.update(0)
        return True

    def reset_thoughts(self):
        for c in self.thoughts:
            c['active'] = False
            c['node'].visible(False)

    def update(self, dt):
        self.time += dt
        t = self.time
        for c in self.ambient:
            c['x'] += dt*WIND_SPEED*c['speed']
            if c['x'] > 95:
                c['x'] = -95
            c['node'].setPosition([c['x'], c['y'] + .4*math.sin(.05*t + c['phase']),
                                   c['z']])
        for c in self.thoughts:
            if not c['active']:
                continue
            c['age'] += dt
            step = dt*DRIFT_SPEED*c['speed']
            c['z'] += step
            c['y'] += step*.42
            grow = min(1.0, c['age']/1.6)
            grow = grow*grow*(3 - 2*grow)          # łagodne pojawienie się
            fade = max(0.0, min(1.0, (48.0 - c['z'])/10.0))
            if fade <= 0.0:
                c['active'] = False
                c['node'].visible(False)
                continue
            s = .25 + .75*grow
            sway = .25*math.sin(.35*t + c['phase'])
            c['node'].setPosition([c['x'] + sway, c['y'], c['z']])
            c['node'].setScale([s, s, s])
            c['node'].setEuler([8*math.sin(.1*t + c['phase']), 0, 0])
            c['node'].alpha(min(grow*1.2, 1.0)*fade)


class Soundscape(object):
    """Własny pejzaż dźwiękowy: wiatr w pętli i miękki dzwonek przy wypuszczeniu chmury."""

    def __init__(self):
        self.enabled = True
        self.wind = self._load('wiatr.wav')
        self.chime = self._load('dzwonek.wav')
        if self.wind is not None:
            self._safe(self.wind.loop, viz.ON)
            self._safe(self.wind.volume, AMBIENT_VOLUME)
            self._safe(self.wind.play)
        if self.chime is not None:
            self._safe(self.chime.volume, CHIME_VOLUME)

    def _load(self, name):
        path = os.path.join(ASSETS, name)
        if not os.path.isfile(path):
            print('Brak pliku dźwięku / Missing sound:', path)
            return None
        try:
            return viz.addAudio(path)
        except Exception as exc:
            print('Nie można wczytać dźwięku / Cannot load sound:', name, exc)
            return None

    @staticmethod
    def _safe(fn, *args):
        try:
            fn(*args)
        except Exception as exc:
            print('Dźwięk / Sound:', exc)

    def chime_once(self):
        if self.enabled and self.chime is not None:
            self._safe(self.chime.stop)
            self._safe(self.chime.play)

    def toggle(self):
        self.enabled = not self.enabled
        if self.wind is not None:
            self._safe(self.wind.play if self.enabled else self.wind.pause)


class Experience(object):
    def __init__(self, scene, sound):
        self.scene, self.sound = scene, sound
        self.running, self.paused = False, False
        self.elapsed, self.last_release = 0.0, -100.0
        self.feedback_until = -1.0
        self.show_text = True
        # Tablica jak płótno w ramie: stała w świecie, wspólna dla desktopu i VR.
        self.board = box([0,1.72,4.15],[3.45,.92,.045],(.17,.23,.36))
        self.frame = [box([0,2.20,4.17],[3.55,.05,.05],(.80,.66,.42)),
                      box([0,1.24,4.17],[3.55,.05,.05],(.80,.66,.42)),
                      box([-1.75,1.72,4.17],[.05,1.0,.05],(.80,.66,.42)),
                      box([1.75,1.72,4.17],[.05,1.0,.05],(.80,.66,.42))]
        self.text = viz.addText3D('')
        self.text.alignment(viz.ALIGN_CENTER_CENTER)
        self.text.setPosition([0,1.80,4.10])
        self.text.setScale([.087,.087,.087])
        self.text.color(.97,.94,.86)
        self.text.disable(viz.LIGHTING)
        self.hint = viz.addText3D('ENTER/A: start   SPACE/trigger: cloud / chmura\n'
                                  'P/B: pause / pauza   R: reset   M: sound / dzwiek   ESC: exit')
        self.hint.alignment(viz.ALIGN_CENTER_CENTER)
        self.hint.setPosition([0,1.40,4.10])
        self.hint.setScale([.045,.045,.045])
        self.hint.color(.82,.84,.92)
        self.hint.disable(viz.LIGHTING)
        self.last_message = None
        self.refresh()

    def start(self):
        if not self.running:
            self.running, self.paused = True, False
            self.elapsed, self.last_release = 0.0, -100.0
            self.scene.reset_thoughts()
            self.refresh()

    def reset(self):
        self.running, self.paused = False, False
        self.elapsed = 0.0
        self.feedback_until = -1.0
        self.scene.reset_thoughts()
        self.refresh()

    def release_cloud(self):
        if not self.running or self.paused or self.elapsed >= SESSION_SECONDS:
            return
        if self.elapsed-self.last_release < RELEASE_COOLDOWN:
            return
        if self.scene.release():
            self.last_release = self.elapsed
            self.feedback_until = self.elapsed+3
            self.sound.chime_once()

    def pause(self):
        if self.running and self.elapsed < SESSION_SECONDS:
            self.paused = not self.paused
            self.refresh()

    def toggle_text(self):
        self.show_text = not self.show_text
        for node in [self.board, self.text, self.hint] + self.frame:
            node.visible(self.show_text)

    def refresh(self):
        f = self.elapsed / max(1,SESSION_SECONDS)
        if not self.running:
            message = 'Chmury myśli\nUsiądź wygodnie i popatrz w niebo.\nNaciśnij ENTER lub A, gdy chcesz zacząć.'
        elif self.paused:
            message = 'Pauza\nMożesz przerwać w dowolnym momencie.\nP lub B — wróć do ćwiczenia.'
        elif f >= 1:
            message = 'Na dziś wystarczy.\nZauważ, na czym siedzisz, i dźwięki wokół.\nNiebo jest tu zawsze, chmury się zmieniają.'
        elif self.elapsed < self.feedback_until:
            message = 'Ta myśl stała się chmurą.\nPopatrz, jak powoli odpływa.\nNie musisz sprawdzać, czy zniknęła.'
        elif f < .10:
            message = 'Zauważ kolory nieba i kształty chmur.\nOddychaj tak, jak jest Ci wygodnie.\nNie musisz niczego zmieniać.'
        elif f < .24:
            message = 'Gdy zauważysz myśl, wyobraź ją sobie jako chmurę.\nSPACJA lub spust wypuszcza ją na niebo.\nNie wpisuj myśli — wystarczy ją zauważyć.'
        elif f < .46:
            message = 'Chmura płynie we własnym tempie.\nJeśli myśl wraca, to w porządku.\nMożesz zauważyć ją jeszcze raz.'
        elif f < .72:
            message = 'Jesteś jak niebo, a myśli jak chmury.\nPojawiają się i przemijają.\nNiebo pozostaje.'
        elif f < .92:
            message = 'Możesz wypuścić kolejną chmurę albo tylko patrzeć.\nNie ma właściwej liczby chmur.\nSpokój nie jest warunkiem ukończenia.'
        else:
            message = 'Za chwilę zakończymy.\nZauważ też dźwięki w swoim pokoju.\nMożesz wracać do patrzenia na myśli jak na chmury.'
        if message != self.last_message:
            self.text.message(message)
            self.last_message = message

    def update(self, dt):
        if not self.paused:
            self.scene.update(dt)
            if self.running:
                self.elapsed = min(SESSION_SECONDS,self.elapsed+dt)
        self.refresh()


rig = HardwareRig()
scene = SkyScene()
sound = Soundscape()
experience = Experience(scene, sound)
buttons = ControllerButtons(rig.display, [
    ('CONTROLLER_A_BUTTON', experience.start),
    ('CONTROLLER_TRIGGER_BUTTON', experience.release_cloud),
    ('CONTROLLER_B_BUTTON', experience.pause),
])

vizact.onkeydown(viz.KEY_RETURN, experience.start)
vizact.onkeydown(' ', experience.release_cloud)
vizact.onkeydown('p', experience.pause)
vizact.onkeydown('r', experience.reset)
vizact.onkeydown('h', experience.toggle_text)
vizact.onkeydown('m', sound.toggle)
vizact.onkeydown(viz.KEY_HOME, rig.home)


def update():
    # Ograniczenie dt zapobiega skokom po zatrzymaniu debuggera/okna.
    dt = min(max(viz.getFrameElapsed(),0.0),.1)
    rig.update(dt)
    buttons.update()
    experience.update(dt)


vizact.onupdate(0,update)
print('Chmury myśli | 0.2 | ' + rig.mode)
print('ENTER start | SPACJA chmura | P pauza | R reset | H napisy | M dźwięk | HOME widok')
