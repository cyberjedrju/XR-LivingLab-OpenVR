# -*- coding: utf-8 -*-
# Copyright (c) 2026 s36221-arch
# SPDX-License-Identifier: GPL-3.0-only
# Project: Vaporwave Drive (working title / tytul roboczy)
# Based on XR Living Lab template/main.py (modified 2026-12-09).
# Mesh helper pattern adapted from examples/leaves_on_stream (modified 2026-12-09).
# OpenXR grip pose / analog input pattern after examples/art_portal (2026-12-09).
"""Vaporwave Drive - retro arcade drive / retro jazda w stylu arcade.

WorldViz Vizard 8.3.1, Windows. Uruchom F5 i wybierz Desktop lub VR (OpenXR).
Scena w calosci proceduralna: bez modeli, tekstur, dzwieku i plikow zewnetrznych.

Gracz sam dodaje gazu, hamuje i kreci kierownica. Droga ma lagodne zakrety,
ale punkt widzenia nigdy nie jest obracany ani przesuwany programowo:
droga wygina sie przed autem i plynie w strone gracza, a niebo, slonce
i miasto stoja w miejscu jako stabilne odniesienie (komfort w VR).
Bez HUD-u: tylko tablica z wyjasnieniem na poczatku i komunikat na koncu.

Klawiatura: ENTER start | strzalka w gore gaz | strzalka w dol hamulec
strzalki w bok kierownica | SPACJA marker TEST
E koniec | R reset | H tablica | HOME widok/kalibracja | ESC wyjscie
Quest: A start | B koniec | grip przy kierownicy: chwyt
prawy spust gaz | lewy spust hamulec | galka: gora gaz, dol hamulec, bok skret

Sprawdzone zrodla API (poza szablonem i przykladami):
https://docs.worldviz.com/vizard/latest/openxr.htm  (CONTROLLER_SQUEEZE_VALUE,
    getLeftHandGrip/getRightHandGrip, getInputState: bool/float/vec2)
https://docs.worldviz.com/vizard/latest/commands/viz/vertexColor.htm
https://docs.worldviz.com/vizard/latest/commands/viz/startLayer.htm
https://docs.worldviz.com/vizard/latest/commands/viz/lineWidth.htm
https://docs.worldviz.com/vizard/latest/commands/viz/clip.htm
https://docs.worldviz.com/vizard/latest/commands/node3d/setEuler.htm
https://docs.worldviz.com/vizard/latest/commands/node3d/disable.htm
https://docs.worldviz.com/vizard/latest/commands/vizact/onkeydown.htm

Prototyp dydaktyczny, nie interwencja kliniczna. Nie zapisuje danych uczestnika.
"""
import math
import random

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
SESSION_SECONDS = 300   # Never commit another value / Nie commitowac innej wartosci

# Driving, player controlled / Jazda sterowana przez gracza
MAX_SPEED = 20.0        # m/s (~72 km/h)
ACCEL = 3.5             # m/s^2 at full throttle / pelny gaz
BRAKE = 7.0             # m/s^2 at full brake / pelny hamulec
COAST_DRAG = 0.8        # m/s^2 without throttle / bez gazu
END_BRAKE = 2.0         # m/s^2 automatic stop at the end / hamowanie na koncu
OFFROAD_SPEED = 7.0     # m/s limit beside the road / poza droga
OFFROAD_DRAG = 4.0      # m/s^2 smooth slow-down off the road
STEER_LATERAL = 0.18    # sideways m/s per m/s of speed at full lock
CENTRIFUGAL = 2.0       # outward drift in curves / znoszenie na zakretach
WHEEL_MAX_DEG = 120.0   # full lock / pelny skret kierownicy
STEER_RATE = 2.5        # keys and stick: lock fractions per second
STEER_RETURN = 2.0      # self-centering when released / powrot do srodka
GRAB_DISTANCE = 0.35    # m from the wheel centre to grab it / zasieg chwytu
STICK_DEADZONE = 0.2
EYE_HEIGHT = 1.2        # seated eye height / oczy osoby siedzacej
SEAT_ADJUST = 0.4       # max vertical VR calibration / max korekta wysokosci
SEED = 1986

# Gentle curves; the view never rotates / Lagodne zakrety, widok sie nie obraca
CURVE_MAX = 0.0028      # 1/m, radius >= ~360 m / promien >= ~360 m
CURVE_START = 150.0     # m of straight road first / najpierw prosta
CURVE_EASE = 200.0
CURVE_WAVE = 150.0

# Text board: explanation at the start only / tablica tylko na poczatku
TEXT_SECONDS = 8.0      # stays this long after START / tyle zostaje po starcie
BOARD_MOVE_SECONDS = 2.5
BOARD_DROP = 0.75       # hides behind the hood / chowa sie za maske

# Scene layout (m) / Uklad sceny
ROAD_HALF = 5.0
LATERAL_LIMIT = ROAD_HALF + 2.0
SLOT_STEP = 4.0
SLOT_NEAR = -16.0
SLOT_FAR = 240.0
GRID_FAR = 170.0
GRID_HALF = 140.0
DASH_LENGTH = 1.8
PROFILE_STEP = 2.0
PALMS_PER_SIDE = 16
PALM_SPACING = 16.0
PALM_GAP = 3.5
PALM_FADE = 45.0
RECYCLE_BEHIND = 16.0
SKY_RADIUS = 900.0
SUN_Z = 560.0
SUN_Y = 95.0            # disc from ~-2.5 to ~22 deg elevation / od -2,5 do 22 st.
SUN_RADIUS = 120.0
CITY_Z = 440.0
BOARD_Z = 3.0
TEXT_Y = 0.99
WHEEL_CENTER = (0.0, 0.88, 0.44)
WHEEL_RADIUS = 0.19
WHEEL_TILT = 25.0       # deg, top away from the driver / gora od kierowcy

# Palette sampled from the reference image / Paleta z obrazu referencyjnego
SKY_TOP = '#440444'
SKY_HORIZON = '#4F0B71'
SUN_BANDS = ['#F09070', '#FC6A92', '#FB49D2', '#F52CDC']  # horizon -> top
NEON_MAGENTA = '#F030F0'
NEON_PINK = '#F03090'
NEON_DEEP = '#D01090'
NEON_CYAN = '#30E0F0'
GROUND = '#1F0526'
ROAD = '#550553'
PALM_FROND = '#7010B0'
PALM_TRUNK = '#5010B0'
CITY = '#160426'
COCKPIT = '#12031A'
HOOD = '#2A0838'
BOARD = '#1A0422'
TEXT = '#FCE6F6'

WELCOME_TEXT = (u'VAPORWAVE DRIVE\n'
                u'Jedź przed siebie we własnym tempie.\n'
                u'Gaz: strzałka w górę / prawy spust.\n'
                u'Hamulec: strzałka w dół / lewy spust / gałka w dół.\n'
                u'Skręt: strzałki w bok albo chwyć kierownicę (grip).\n'
                u'Dyskomfort? Zwolnij, zamknij oczy lub zdejmij gogle.\n'
                u'ENTER lub A – start')
END_TEXT = (u'Koniec przejażdżki.\n'
            u'Zauważ krzesło pod sobą i dźwięki w pokoju.\n'
            u'R – od nowa, ESC – wyjście.')

display = start_display()
mode = display[0]
# Desktop: fixed forward view, arrows drive. VR: physical head tracking only.
# Desktop: staly widok do przodu, strzalki sluza do jazdy. VR: tylko sledzenie glowy.

def home():
    # Desktop: restore view. VR: re-align the seat with the head (when parked).
    # Desktop: przywroc widok. VR: dopasuj fotel do glowy (na postoju).
    if mode == 'DESKTOP':
        viz.MainView.setPosition([0, EYE_HEIGHT, 0])
        viz.MainView.setEuler([0, 0, 0])
    elif 'experience' in globals():
        experience.recalibrate()

# ----- YOUR SCENE / TWOJA SCENA -----

def rgb(value):
    value = value.lstrip('#')
    return tuple(int(value[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def clamp(value, low, high):
    return max(low, min(high, value))


def v_add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def v_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_cross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def v_norm(a):
    length = math.sqrt(v_dot(a, a)) or 1.0
    return (a[0] / length, a[1] / length, a[2] / length)


def quat_rotate(q, v):
    # Vizard quaternion [x, y, z, w] (same formula as examples/art_portal).
    u, w = (q[0], q[1], q[2]), q[3]
    a = v_scale(u, 2.0 * v_dot(u, v))
    b = v_scale(v, w * w - v_dot(u, u))
    c = v_scale(v_cross(u, v), 2.0 * w)
    return v_add(v_add(a, b), c)


def wrap_angle(a):
    while a > math.pi:
        a -= 2 * math.pi
    while a < -math.pi:
        a += 2 * math.pi
    return a


def flat(node):
    # Neon look: no lighting, both faces visible / Neony: bez oswietlenia.
    node.disable(viz.LIGHTING)
    node.disable(viz.CULL_FACE)
    return node


def mesh(triangles, color):
    # One colour per node (pattern from Leaves on a Stream).
    viz.startLayer(viz.TRIANGLES)
    for tri in triangles:
        for point in tri:
            viz.vertex(point)
    node = viz.endLayer()
    node.color(color)
    return flat(node)


def colored_mesh(kind, vertices, width=None):
    # vertices: [(point, colour), ...]; colour per vertex via viz.vertexColor.
    viz.startLayer(kind)
    if width is not None:
        viz.lineWidth(width)
    for point, color in vertices:
        viz.vertexColor(list(color))
        viz.vertex(point)
    return flat(viz.endLayer())


def add_quad(out, corners, colors):
    a, b, c, d = corners
    ca, cb, cc, cd = colors
    out.extend([(a, ca), (b, cb), (c, cc), (a, ca), (c, cc), (d, cd)])


def add_line(out, a, b, ca, cb):
    out.extend([(a, ca), (b, cb)])


def box_triangles(center, size):
    cx, cy, cz = center
    x, y, z = [s * .5 for s in size]
    p = [(cx - x, cy - y, cz - z), (cx + x, cy - y, cz - z),
         (cx + x, cy + y, cz - z), (cx - x, cy + y, cz - z),
         (cx - x, cy - y, cz + z), (cx + x, cy - y, cz + z),
         (cx + x, cy + y, cz + z), (cx - x, cy + y, cz + z)]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
             (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)]
    triangles = []
    for a, b, c, d in faces:
        triangles.extend([(p[a], p[b], p[c]), (p[a], p[c], p[d])])
    return triangles


def beam_triangles(p0, p1, thickness):
    # Square prism between two points / Belka miedzy dwoma punktami.
    axis = v_norm(v_sub(p1, p0))
    ref = (0, 1, 0) if abs(axis[1]) < .9 else (1, 0, 0)
    u = v_scale(v_norm(v_cross(axis, ref)), thickness * .5)
    v = v_scale(v_norm(v_cross(axis, u)), thickness * .5)
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ring0 = [v_add(v_add(p0, v_scale(u, a)), v_scale(v, b)) for a, b in corners]
    ring1 = [v_add(v_add(p1, v_scale(u, a)), v_scale(v, b)) for a, b in corners]
    triangles = []
    for i in range(4):
        j = (i + 1) % 4
        triangles.append((ring0[i], ring0[j], ring1[j]))
        triangles.append((ring0[i], ring1[j], ring1[i]))
    return triangles


def frame_triangles(half_w, half_h, t, z=0.0):
    # Empty rectangle outline in the XY plane / Pusta rama w plaszczyznie XY.
    bars = [(-half_w, half_h - t, half_w, half_h),
            (-half_w, -half_h, half_w, -half_h + t),
            (-half_w, -half_h, -half_w + t, half_h),
            (half_w - t, -half_h, half_w, half_h)]
    triangles = []
    for x0, y0, x1, y1 in bars:
        a, b, c, d = (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)
        triangles.extend([(a, b, c), (a, c, d)])
    return triangles


def curvature(s):
    """Road curvature (1/m) at distance s: straight start, then gentle bends.
    Krzywizna drogi: prosty poczatek, potem lagodne luki przedzielone prostymi."""
    if s < CURVE_START:
        return 0.0
    ease = smoothstep((s - CURVE_START) / CURVE_EASE)
    wave = .62 * math.sin(s / CURVE_WAVE) + .38 * math.sin(s / (CURVE_WAVE * .43) + 2.1)
    shaped = math.copysign(max(abs(wave) - .22, 0.0) / .78, wave)
    return CURVE_MAX * ease * shaped


class RoadProfile(object):
    """Centre line of the road relative to the car (car always aligned).

    Out-run-style 'curved world': the road bends ahead of the car and the
    bend flows towards the player; nothing rotates the viewpoint.
    """

    def __init__(self):
        self.back = int(math.ceil((RECYCLE_BEHIND + SLOT_STEP) / PROFILE_STEP))
        self.ahead = int(math.ceil((SLOT_FAR + SLOT_STEP) / PROFILE_STEP))
        size = self.back + self.ahead + 1
        self.x = [0.0] * size
        self.slope = [0.0] * size

    def update(self, s):
        h, b = PROFILE_STEP, self.back
        self.x[b] = self.slope[b] = 0.0
        for j in range(b, b + self.ahead):
            k = curvature(s + (j - b) * h + h * .5)
            self.slope[j + 1] = self.slope[j] + k * h
            self.x[j + 1] = self.x[j] + (self.slope[j] + self.slope[j + 1]) * .5 * h
        for j in range(b, 0, -1):
            k = curvature(s + (j - b) * h - h * .5)
            self.slope[j - 1] = self.slope[j] - k * h
            self.x[j - 1] = self.x[j] - (self.slope[j] + self.slope[j - 1]) * .5 * h

    def at(self, d):
        f = clamp(d / PROFILE_STEP + self.back, 0.0, len(self.x) - 1.0001)
        i = int(f)
        t = f - i
        return (self.x[i] + (self.x[i + 1] - self.x[i]) * t,
                self.slope[i] + (self.slope[i + 1] - self.slope[i]) * t)


class VaporwaveWorld(object):
    """Procedural vaporwave landscape in the car's frame of reference.

    Static (never move): sky, stars, sun, mountains, city, ground, cockpit.
    Flowing towards the player: road slots with grid, palms. Plus the
    steering wheel and the text board. In VR the whole frame is aligned
    once with the seated player's head (calibrate), never during driving.
    """

    def __init__(self, display):
        self.mode = display[0]
        self.head = display[3].getSensor() if display[3] is not None else None
        self.rng = random.Random(SEED)
        self.static_nodes = []
        self.offset, self.yaw0, self.cos0, self.sin0 = (0.0, 0.0, 0.0), 0.0, 1.0, 0.0
        self.calibrated = self.mode != 'VR'
        self.ground = rgb(GROUND)
        self.profile = RoadProfile()
        self.s = 0.0
        self.car_u = 0.0
        viz.clip(0.1, 3000)
        viz.clearcolor(*rgb(SKY_TOP))
        self._build_sky()
        self._build_sun()
        self._build_mountains()
        self._build_city()
        self.keep(colored_mesh(viz.TRIANGLES, self._ground_quad()))
        self._build_slots()
        self._build_palms()
        self._build_cockpit()
        self._build_wheel()
        self._build_board()
        self._build_hands()
        self.reset()

    # ---- frame of reference / uklad odniesienia ----
    def keep(self, node):
        self.static_nodes.append(node)
        return node

    def place(self, node, p, yaw=0.0, pitch=0.0, roll=0.0):
        c, s = self.cos0, self.sin0
        node.setPosition([self.offset[0] + p[0] * c + p[2] * s,
                          self.offset[1] + p[1],
                          self.offset[2] - p[0] * s + p[2] * c])
        node.setEuler([self.yaw0 + yaw, pitch, roll])

    def to_local(self, p):
        q = v_sub(p, self.offset)
        c, s = self.cos0, self.sin0
        return (q[0] * c - q[2] * s, q[1], q[0] * s + q[2] * c)

    def set_frame(self, offset, yaw):
        self.offset, self.yaw0 = tuple(offset), yaw
        self.cos0, self.sin0 = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for node in self.static_nodes:
            node.setPosition(list(self.offset))
            node.setEuler([yaw, 0, 0])
        self.update(0.0, self.s, self.car_u)

    def calibrate(self):
        """VR: put the seat where the player sits, facing where they look."""
        if self.mode != 'VR' or self.head is None:
            return False
        try:
            p = list(self.head.getPosition())
            q = list(self.head.getQuat())
        except Exception as exc:
            print('Head pose unavailable / Brak pozycji glowy:', exc)
            return False
        if p[1] < 0.3:
            return False
        forward = quat_rotate(q, (0.0, 0.0, 1.0))
        yaw = math.degrees(math.atan2(forward[0], forward[2]))
        lift = clamp(p[1] - EYE_HEIGHT, -SEAT_ADJUST, SEAT_ADJUST)
        self.set_frame((p[0], lift, p[2]), yaw)
        self.calibrated = True
        print('Seat aligned / Fotel dopasowany: yaw %.0f, lift %.2f' % (yaw, lift))
        return True

    def road_pose(self, d, u=0.0):
        """Car-frame (x, z, yaw) of a point d ahead and u beside the road centre."""
        x, slope = self.profile.at(d)
        a = math.atan(slope)
        return (x + u * math.cos(a) - self.car_u, d - u * math.sin(a), math.degrees(a))

    # ---- far layers (static) / dalekie warstwy (nieruchome) ----
    def _build_sky(self):
        top, horizon = rgb(SKY_TOP), rgb(SKY_HORIZON)
        rings = [(-30.0, horizon), (0.0, horizon), (140.0, mix(horizon, top, .55)),
                 (520.0, top), (900.0, top)]
        segments = 64
        verts = []

        def at(angle, y):
            return (SKY_RADIUS * math.sin(angle), y, SKY_RADIUS * math.cos(angle))

        for i in range(segments):
            a0 = 2 * math.pi * i / segments
            a1 = 2 * math.pi * (i + 1) / segments
            for (y0, c0), (y1, c1) in zip(rings, rings[1:]):
                add_quad(verts, (at(a0, y0), at(a1, y0), at(a1, y1), at(a0, y1)),
                         (c0, c0, c1, c1))
        self.keep(colored_mesh(viz.TRIANGLES, verts))

        # Stars: small static quads, no twinkling / gwiazdy bez migotania.
        rng = self.rng
        star = rgb('#FFD8F4')
        radius = SKY_RADIUS - 5
        verts = []
        for i in range(260):
            angle = rng.uniform(0, 2 * math.pi)
            y = radius * math.tan(math.radians(rng.uniform(9, 62)))
            if y > SKY_RADIUS - 20:
                continue
            size = rng.uniform(1.0, 2.4)
            color = mix(star, top, rng.uniform(0, .5))
            center = (radius * math.sin(angle), y, radius * math.cos(angle))
            side = (math.cos(angle) * size, 0, -math.sin(angle) * size)
            up = (0, size, 0)
            add_quad(verts, (v_sub(v_sub(center, side), up), v_sub(v_add(center, side), up),
                             v_add(v_add(center, side), up), v_add(v_sub(center, side), up)),
                     (color,) * 4)
        self.keep(colored_mesh(viz.TRIANGLES, verts))

    def _build_sun(self):
        bands = [rgb(c) for c in SUN_BANDS]
        horizon = rgb(SKY_HORIZON)

        def sun_color(t):
            # t: 0 at the bottom of the disc, 1 at the top.
            scaled = t * (len(bands) - 1)
            i = min(int(scaled), len(bands) - 2)
            return mix(bands[i], bands[i + 1], scaled - i)

        # Horizontal gaps, wider near the horizon, kept above the city skyline.
        # Poziome przerwy, szersze przy horyzoncie, widoczne nad miastem.
        gaps = [(.15, .032), (.23, .027), (.31, .022), (.39, .017), (.47, .013), (.55, .009)]

        def in_gap(t):
            for center, half in gaps:
                if abs(t - center) < half:
                    return True
            return False

        # Soft halo behind the disc / poswiata za tarcza.
        verts = []
        halo_in = mix(horizon, bands[2], .35)
        segments = 72
        for i in range(segments):
            a0 = 2 * math.pi * i / segments
            a1 = 2 * math.pi * (i + 1) / segments
            r0, r1 = SUN_RADIUS * .98, SUN_RADIUS * 1.4
            z = SUN_Z + 4

            def p(a, r):
                return (r * math.sin(a), SUN_Y + r * math.cos(a), z)

            add_quad(verts, (p(a0, r0), p(a1, r0), p(a1, r1), p(a0, r1)),
                     (halo_in, halo_in, horizon, horizon))
        self.keep(colored_mesh(viz.TRIANGLES, verts))

        # Striped disc built from horizontal slices / tarcza z poziomych pasow.
        verts = []
        slices = 96
        for i in range(slices):
            t0, t1 = i / float(slices), (i + 1) / float(slices)
            if in_gap((t0 + t1) * .5):
                continue
            y0 = -SUN_RADIUS + 2 * SUN_RADIUS * t0
            y1 = -SUN_RADIUS + 2 * SUN_RADIUS * t1
            w0 = math.sqrt(max(SUN_RADIUS ** 2 - y0 ** 2, 0.0))
            w1 = math.sqrt(max(SUN_RADIUS ** 2 - y1 ** 2, 0.0))
            c0, c1 = sun_color(t0), sun_color(t1)
            add_quad(verts, ((-w0, SUN_Y + y0, SUN_Z), (w0, SUN_Y + y0, SUN_Z),
                             (w1, SUN_Y + y1, SUN_Z), (-w1, SUN_Y + y1, SUN_Z)),
                     (c0, c0, c1, c1))
        self.keep(colored_mesh(viz.TRIANGLES, verts))

    def _build_mountains(self):
        # Wireframe silhouettes on both sides of the sun / siatkowe gory.
        rng = self.rng
        horizon = rgb(SKY_HORIZON)
        neon = rgb(NEON_MAGENTA)
        layers = [(500.0, mix(self.ground, horizon, .55), mix(neon, horizon, .55), 90.0),
                  (390.0, mix(self.ground, horizon, .25), mix(neon, horizon, .30), 60.0)]
        for z, fill, line, peak in layers:
            fill_verts, line_verts = [], []
            for side in (-1, 1):
                x = 70.0 + rng.uniform(0, 20)
                points = [(side * x, 0.0)]
                while x < 760:
                    x += rng.uniform(25, 60)
                    height = rng.uniform(.25, 1.0) * peak * min(1.0, (x - 40) / 160.0)
                    points.append((side * x, height))
                points.append((side * (x + 30), 0.0))
                for (x0, y0), (x1, y1) in zip(points, points[1:]):
                    add_quad(fill_verts, ((x0, 0, z), (x1, 0, z), (x1, y1, z), (x0, y0, z)),
                             (fill,) * 4)
                    add_line(line_verts, (x0, y0, z - .5), (x1, y1, z - .5), line, line)
                    add_line(line_verts, (x1, y1, z - .5), (x1, 0, z - .5), line, fill)
            self.keep(colored_mesh(viz.TRIANGLES, fill_verts))
            self.keep(colored_mesh(viz.LINES, line_verts, width=1.5))

    def _build_city(self):
        # Skyline in front of the sun, static lit windows / miasto, okna bez migotania.
        rng = self.rng
        city = rgb(CITY)
        lights = [(rgb(NEON_PINK), .6), (rgb(NEON_CYAN), .25), (rgb('#FFC6A0'), .15)]
        triangles, windows = [], []
        x = -150.0
        while x < 150:
            width = rng.uniform(6, 16)
            depth = rng.uniform(10, 18)
            center_x = x + width * .5
            # Max ~44 m (~6 deg): the sun stripes stay visible above the skyline.
            height = rng.uniform(6, 18) + 26 * math.exp(-(center_x / 70.0) ** 2) * rng.uniform(.3, 1.0)
            center_z = CITY_Z + rng.uniform(0, 40)
            triangles.extend(box_triangles((center_x, height * .5, center_z), (width, height, depth)))
            front = center_z - depth * .5 - .05
            row_y = 3.0
            while row_y < height - 2:
                col_x = x + 1.2
                while col_x < x + width - 1.6:
                    if rng.random() < .28:
                        pick, total = rng.random(), 0.0
                        color = lights[0][0]
                        for candidate, weight in lights:
                            total += weight
                            if pick <= total:
                                color = candidate
                                break
                        color = mix(color, city, rng.uniform(.1, .45))
                        add_quad(windows, ((col_x, row_y, front), (col_x + 1.3, row_y, front),
                                           (col_x + 1.3, row_y + .9, front), (col_x, row_y + .9, front)),
                                 (color,) * 4)
                    col_x += 2.6
                row_y += 3.2
            x += width + rng.uniform(0, 4)
        self.keep(mesh(triangles, city))
        self.keep(colored_mesh(viz.TRIANGLES, windows))

    def _ground_quad(self):
        g, far = self.ground, 880.0
        verts = []
        add_quad(verts, ((-far, 0, -far), (far, 0, -far), (far, 0, far), (-far, 0, far)), (g,) * 4)
        return verts

    # ---- road slots with grid (flowing) / odcinki drogi z siatka (plyna) ----
    def _fade(self, color, d, u=0.0, near=20.0, far=GRID_FAR):
        # Distance fade replaces fog (fog API not verified for 8.3.1).
        distance = math.sqrt(d * d + u * u)
        return mix(color, self.ground, smoothstep((distance - near) / (far - near)))

    def _build_slots(self):
        """Fixed slots along the road; each frame they shift by the distance
        modulo SLOT_STEP and follow the bend, so colours stay baked in."""
        road = rgb(ROAD)
        edge = mix(rgb(NEON_MAGENTA), self.ground, .15)
        dash = mix(rgb(NEON_PINK), self.ground, .2)
        grid = mix(rgb(NEON_MAGENTA), self.ground, .25)
        self.slots = []
        count = int(round((SLOT_FAR - SLOT_NEAR) / SLOT_STEP))
        for i in range(count):
            base = SLOT_NEAR + i * SLOT_STEP
            d = base - SLOT_STEP * .5          # mean distance while shifting
            tris = []
            c = self._fade(road, d, near=60.0, far=SLOT_FAR - 10.0)
            add_quad(tris, ((-ROAD_HALF, .04, -.03), (ROAD_HALF, .04, -.03),
                            (ROAD_HALF, .04, SLOT_STEP + .03), (-ROAD_HALF, .04, SLOT_STEP + .03)),
                     (c,) * 4)
            ce = self._fade(edge, d)
            for side in (-1, 1):
                x0, x1 = side * (ROAD_HALF - .35), side * (ROAD_HALF - .2)
                add_quad(tris, ((x0, .07, 0), (x1, .07, 0), (x1, .07, SLOT_STEP), (x0, .07, SLOT_STEP)),
                         (ce,) * 4)
            cd = self._fade(dash, d)
            for u in (-ROAD_HALF * .5, 0.0, ROAD_HALF * .5):
                add_quad(tris, ((u - .07, .07, 0), (u + .07, .07, 0),
                                (u + .07, .07, DASH_LENGTH), (u - .07, .07, DASH_LENGTH)), (cd,) * 4)
            road_node = colored_mesh(viz.TRIANGLES, tris)
            line_node = None
            if base < GRID_FAR:
                lines = []
                for side in (-1, 1):
                    u = ROAD_HALF + 1.0
                    while u < GRID_HALF:
                        c0 = self._fade(grid, d, u)
                        add_line(lines, (side * u, .05, 0), (side * (u + SLOT_STEP), .05, 0),
                                 c0, self._fade(grid, d, u + SLOT_STEP))
                        add_line(lines, (side * u, .05, 0), (side * u, .05, SLOT_STEP),
                                 c0, self._fade(grid, d + SLOT_STEP, u))
                        u += SLOT_STEP
                line_node = colored_mesh(viz.LINES, lines, width=1.5)
            self.slots.append((base, road_node, line_node))

    def _update_slots(self):
        phase = self.s % SLOT_STEP
        for base, road_node, line_node in self.slots:
            x, z, yaw = self.road_pose(base - phase)
            self.place(road_node, (x, 0, z), yaw)
            if line_node is not None:
                self.place(line_node, (x, 0, z), yaw)

    # ---- palms (object pool) / palmy (pula obiektow) ----
    def _make_palm(self, height, lean):
        rng = self.rng
        trunk, previous = [], None
        steps = 6
        for i in range(steps + 1):
            t = i / float(steps)
            point = (lean * t * t, height * t, 0.0)
            if previous is not None:
                trunk.extend(beam_triangles(previous, point, .42 - .2 * t))
            previous = point
        top = previous
        fronds = []
        count = 8
        for k in range(count):
            angle = 2 * math.pi * k / count + rng.uniform(-.2, .2)
            direction = (math.cos(angle), 0.0, math.sin(angle))
            side = (-math.sin(angle), 0.0, math.cos(angle))
            length = rng.uniform(2.8, 3.6)
            pairs = []
            for i in range(7):
                t = i / 6.0
                center = v_add(top, (direction[0] * length * t,
                                     .9 * t - 2.0 * t * t,
                                     direction[2] * length * t))
                half = .5 * math.sin(math.pi * min(t + .08, 1.0))
                pairs.append((v_sub(center, v_scale(side, half)), v_add(center, v_scale(side, half))))
            for (l0, r0), (l1, r1) in zip(pairs, pairs[1:]):
                fronds.extend([(l0, r0, r1), (l0, r1, l1)])
        return mesh(trunk, rgb(PALM_TRUNK)), mesh(fronds, rgb(PALM_FROND))

    def _build_palms(self):
        rng = self.rng
        self.palm_span = PALMS_PER_SIDE * PALM_SPACING
        self.palm_far = -RECYCLE_BEHIND + self.palm_span
        self.palm_hidden = mix(self.ground, rgb(SKY_HORIZON), .5)
        self.palms = []
        for side in (-1, 1):
            for i in range(PALMS_PER_SIDE):
                offset = PALM_SPACING * (.5 if side > 0 else 0.0)
                start = -RECYCLE_BEHIND + i * PALM_SPACING + offset + rng.uniform(0, 2)
                trunk, fronds = self._make_palm(rng.uniform(7.5, 11.0), side * rng.uniform(.3, 1.2))
                self.palms.append(dict(trunk=trunk, fronds=fronds, start=start, s=start,
                                       u=side * (ROAD_HALF + PALM_GAP + rng.uniform(0, 2.0)),
                                       fade=-1.0))

    def _update_palms(self):
        trunk_color, frond_color = rgb(PALM_TRUNK), rgb(PALM_FROND)
        for palm in self.palms:
            d = palm['s'] - self.s
            while d < -RECYCLE_BEHIND:
                palm['s'] += self.palm_span
                d += self.palm_span
            x, z, yaw = self.road_pose(d, palm['u'])
            self.place(palm['trunk'], (x, 0, z))
            self.place(palm['fronds'], (x, 0, z))
            # New palms emerge from the horizon colour, no pop-in.
            fade = smoothstep((self.palm_far - d) / PALM_FADE)
            if fade != palm['fade']:
                palm['fade'] = fade
                palm['trunk'].color(mix(self.palm_hidden, trunk_color, fade))
                palm['fronds'].color(mix(self.palm_hidden, frond_color, fade))

    # ---- cockpit (fixed) / kokpit (nieruchomy) ----
    def _build_cockpit(self):
        dark, hood = rgb(COCKPIT), rgb(HOOD)
        self.trim = trim = mix(rgb(NEON_PINK), dark, .35)
        # Dashboard below the windshield / deska rozdzielcza.
        self.keep(mesh(box_triangles((0, .74, .80), (1.72, .36, .38)), dark))
        self.keep(mesh(beam_triangles((-.8, .925, .615), (.8, .925, .615), .014), trim))
        # Generic hood, no brand features / ogolna maska bez cech marki.
        hood_tris = []
        a, b, c, d = (-.84, .9, .98), (.84, .9, .98), (.72, .80, 2.5), (-.72, .80, 2.5)
        hood_tris.extend([(a, b, c), (a, c, d)])
        for p, q in ((a, d), (b, c), (d, c)):
            hood_tris.extend([(p, q, (q[0], .55, q[2])), (p, (q[0], .55, q[2]), (p[0], .55, p[2]))])
        self.keep(mesh(hood_tris, hood))
        edge = []
        edge.extend(beam_triangles((-.84, .905, .98), (-.72, .805, 2.5), .02))
        edge.extend(beam_triangles((.84, .905, .98), (.72, .805, 2.5), .02))
        self.keep(mesh(edge, trim))
        # Windshield frame, doors, floor, roof, B-pillars (open at the back).
        # Rama szyby, drzwi, podloga, dach, slupki B (tyl otwarty).
        body = []
        body.extend(beam_triangles((-.86, .92, .97), (-.76, 1.62, .30), .07))
        body.extend(beam_triangles((.86, .92, .97), (.76, 1.62, .30), .07))
        body.extend(beam_triangles((-.76, 1.62, .30), (.76, 1.62, .30), .07))
        for side in (-1, 1):
            body.extend(box_triangles((side * .9, .7, .15), (.08, .5, 1.7)))
            body.extend(beam_triangles((side * .9, .95, -.65), (side * .78, 1.62, -.75), .07))
        body.extend(box_triangles((0, .35, .15), (1.8, .04, 1.7)))
        body.extend(box_triangles((0, 1.64, -.25), (1.6, .04, 1.1)))
        self.keep(mesh(body, dark))
        sills = []
        for side in (-1, 1):
            sills.extend(beam_triangles((side * .86, .955, -.7), (side * .86, .955, .98), .014))
        self.keep(mesh(sills, trim))
        # Steering column (fixed) / kolumna kierownicy (nieruchoma).
        column_end = (WHEEL_CENTER[0], WHEEL_CENTER[1] - .07, WHEEL_CENTER[2] + .24)
        self.keep(mesh(beam_triangles(WHEEL_CENTER, column_end, .05), mix(dark, rgb(PALM_TRUNK), .25)))

    def _build_wheel(self):
        # Wheel in its own XY plane, rotated by roll / kierownica obracana roll.
        tris, segments = [], 32
        points = [(WHEEL_RADIUS * math.cos(2 * math.pi * i / segments),
                   WHEEL_RADIUS * math.sin(2 * math.pi * i / segments), 0.0)
                  for i in range(segments + 1)]
        for p, q in zip(points, points[1:]):
            tris.extend(beam_triangles(p, q, .024))
        for angle in (0.0, math.pi, 1.5 * math.pi):
            tris.extend(beam_triangles((0, 0, 0), (WHEEL_RADIUS * math.cos(angle),
                                                   WHEEL_RADIUS * math.sin(angle), 0.0), .02))
        tris.extend(box_triangles((0, 0, 0), (.07, .07, .04)))
        self.wheel = mesh(tris, mix(rgb(COCKPIT), rgb(PALM_TRUNK), .3))
        # Neon mark at the top of the rim shows the wheel's rotation.
        self.wheel_mark = mesh(box_triangles((0, WHEEL_RADIUS, -.012), (.05, .03, .03)), self.trim)

    def place_wheel(self, angle_deg):
        # Clockwise for the driver = turn right = negative roll (left-handed axes).
        for node in (self.wheel, self.wheel_mark):
            self.place(node, WHEEL_CENTER, 0.0, WHEEL_TILT, -angle_deg)

    def wheel_frame(self):
        """Car-frame axes of the wheel plane: right, up (tilted), normal."""
        t = math.radians(WHEEL_TILT)
        return (1.0, 0.0, 0.0), (0.0, math.cos(t), math.sin(t))

    # ---- text board / tablica z tekstem ----
    def _build_board(self):
        board = []
        add_quad(board, ((-1.05, .70, BOARD_Z), (1.05, .70, BOARD_Z),
                         (1.05, 1.28, BOARD_Z), (-1.05, 1.28, BOARD_Z)), (rgb(BOARD),) * 4)
        self.board = colored_mesh(viz.TRIANGLES, board)
        self.board_frame = mesh([tuple((p[0], p[1] + .99, p[2]) for p in tri)
                                 for tri in frame_triangles(1.07, .3, .012, BOARD_Z - .005)],
                                mix(rgb(NEON_DEEP), rgb(BOARD), .3))
        self.text = viz.addText3D('')
        self.text.alignment(viz.ALIGN_CENTER_CENTER)
        self.text.setScale([.048, .048, .048])
        self.text.color(*rgb(TEXT))
        self.text.disable(viz.LIGHTING)
        self.board_text = None
        self.board_level = 1.0
        self.board_target = 1.0
        self.board_enabled = True

    def set_board(self, message, shown, instant=False):
        if message is not None and message != self.board_text:
            self.text.message(message)
            self.board_text = message
        self.board_target = 1.0 if shown else 0.0
        if instant:
            self.board_level = self.board_target

    def toggle_board(self):
        self.board_enabled = not self.board_enabled

    def _update_board(self, dt):
        # Slides behind the hood instead of blinking out / chowa sie za maske.
        if self.board_level < self.board_target:
            self.board_level = min(self.board_target, self.board_level + dt / BOARD_MOVE_SECONDS)
        elif self.board_level > self.board_target:
            self.board_level = max(self.board_target, self.board_level - dt / BOARD_MOVE_SECONDS)
        drop = (1.0 - smoothstep(self.board_level)) * BOARD_DROP
        visible = self.board_enabled and self.board_level > 0.001
        for node in (self.board, self.board_frame, self.text):
            node.visible(visible)
        self.place(self.board, (0, -drop, 0))
        self.place(self.board_frame, (0, -drop, 0))
        self.place(self.text, (0, TEXT_Y - drop, BOARD_Z - .02))

    # ---- hand markers in VR / znaczniki dloni w VR ----
    def _build_hands(self):
        self.hand_nodes = []
        for i in range(2):
            node = vizshape.addSphere(radius=0.03)
            node.disable(viz.LIGHTING)
            node.color(rgb(NEON_CYAN))
            node.visible(False)
            self.hand_nodes.append(node)

    def update_hands(self, hands, grabbed):
        for i, node in enumerate(self.hand_nodes):
            hand = hands[i] if i < len(hands) else None
            if hand is None:
                node.visible(False)
                continue
            node.visible(True)
            node.setPosition(list(hand[1]))
            node.color(rgb(NEON_PINK) if grabbed[i] else rgb(NEON_CYAN))

    # ---- state / stan ----
    def reset(self):
        """Exact initial state / dokladny stan poczatkowy."""
        self.s, self.car_u = 0.0, 0.0
        for palm in self.palms:
            palm['s'] = palm['start']
            palm['fade'] = -1.0
        self.update(0.0, 0.0, 0.0)

    def update(self, dt, s, car_u):
        self.s, self.car_u = s, car_u
        self.profile.update(s)
        self._update_slots()
        self._update_palms()
        self._update_board(dt)


class XRControls(object):
    """Analog Quest inputs: triggers, thumbsticks, squeeze and grip poses.
    Analogowe wejscia Quest: spusty, galki, grip i pozycje dloni."""

    NEUTRAL = dict(gas=0.0, brake=0.0, stick_x=0.0, hands=[None, None])

    def __init__(self, display):
        self.mode, self.xr, self.client = display[0], display[1], display[2]
        self.warned = False

    def _deadzone(self, value):
        return 0.0 if abs(value) < STICK_DEADZONE else value

    def read(self):
        if self.mode != 'VR':
            return self.NEUTRAL
        xr = self.xr
        try:
            if self.client.getSessionState() != xr.SESSION_STATE_FOCUSED:
                return self.NEUTRAL
            aims = (self.client.getLeftHand(), self.client.getRightHand())
            grips = (self.client.getLeftHandGrip(), self.client.getRightHandGrip())
            triggers, sticks, hands = [], [], []
            for aim, grip in zip(aims, grips):
                if aim is None:
                    triggers.append(0.0)
                    sticks.append((0.0, 0.0))
                    hands.append(None)
                    continue
                triggers.append(float(aim.getInputState(xr.CONTROLLER_TRIGGER_VALUE) or 0.0))
                stick = aim.getInputState(xr.CONTROLLER_THUMBSTICK_VALUE)
                sticks.append((float(stick[0]), float(stick[1])) if stick is not None else (0.0, 0.0))
                squeeze = float(aim.getInputState(xr.CONTROLLER_SQUEEZE_VALUE) or 0.0)
                position = grip.getPosition() if grip is not None else None
                hands.append((squeeze, tuple(position)) if position is not None else None)
        except Exception as exc:
            if not self.warned:
                print('VR inputs unavailable; use keyboard / Wejscia VR niedostepne; klawiatura:', exc)
                self.warned = True
            return self.NEUTRAL
        (lx, ly), (rx, ry) = [(self._deadzone(x), self._deadzone(y)) for x, y in sticks]
        gas = max(triggers[1], ry, ly, 0.0)
        brake = max(triggers[0], -ry, -ly, 0.0)
        return dict(gas=clamp(gas, 0.0, 1.0), brake=clamp(brake, 0.0, 1.0),
                    stick_x=clamp(rx if rx else lx, -1.0, 1.0), hands=hands)


class SteeringWheel(object):
    """Wheel turned by keys/stick or grabbed in VR with one or two hands.
    Kierownica: klawisze/galka albo chwyt w VR jedna lub dwiema dlonmi."""

    def __init__(self, world):
        self.world = world
        self.reset()

    def reset(self):
        self.angle = 0.0
        self.grabs = [None, None]
        self.world.place_wheel(0.0)

    def update(self, dt, target, hands):
        right, up = self.world.wheel_frame()
        deltas = []
        for i in range(2):
            hand = hands[i] if i < len(hands) else None
            if hand is None:
                self.grabs[i] = None
                continue
            squeeze, position = hand
            h = v_sub(self.world.to_local(position), WHEEL_CENTER)
            hx, hy = v_dot(h, right), v_dot(h, up)
            radial = math.hypot(hx, hy)
            if self.grabs[i] is None:
                if squeeze > .6 and math.sqrt(v_dot(h, h)) < GRAB_DISTANCE and radial > .04:
                    self.grabs[i] = math.atan2(hy, hx)
            elif squeeze < .35:
                self.grabs[i] = None
            elif radial > .04:
                phi = math.atan2(hy, hx)
                deltas.append(wrap_angle(phi - self.grabs[i]))
                self.grabs[i] = phi
        held = any(g is not None for g in self.grabs)
        if deltas:
            # Hand moving clockwise lowers phi; the wheel turns right.
            self.angle -= math.degrees(sum(deltas) / len(deltas))
        elif not held:
            goal = clamp(target, -1.0, 1.0) * WHEEL_MAX_DEG
            rate = (STEER_RATE if target else STEER_RETURN) * WHEEL_MAX_DEG * dt
            self.angle += clamp(goal - self.angle, -rate, rate)
        self.angle = clamp(self.angle, -WHEEL_MAX_DEG, WHEEL_MAX_DEG)
        self.world.place_wheel(self.angle)
        return self.angle / WHEEL_MAX_DEG, [g is not None for g in self.grabs]


class Experience(object):
    """WELCOME -> RUNNING -> DONE. Free driving / swobodna jazda."""

    def __init__(self, world, controls):
        self.world = world
        self.controls = controls
        self.wheel = SteeringWheel(world)
        self.frames = 0
        self.reset()

    def reset(self):
        self.state = 'WELCOME'
        self.elapsed = 0.0
        self.speed = 0.0
        self.s = 0.0
        self.car_u = 0.0
        self.world.reset()
        self.wheel.reset()
        self.world.set_board(WELCOME_TEXT, True, instant=True)
        self.world.calibrate()

    def recalibrate(self):
        # Re-align only while parked: never move the world under a driving player.
        if self.speed < 0.1:
            self.world.calibrate()

    def begin(self):
        self.state = 'RUNNING'
        self.elapsed = 0.0
        self.world.set_board(WELCOME_TEXT, True)
        self.recalibrate()

    def finish(self):
        if self.state == 'RUNNING':
            self.state = 'DONE'
            self.world.set_board(END_TEXT, True)

    def toggle_board(self):
        self.world.toggle_board()

    def update(self, dt):
        self.frames += 1
        if not self.world.calibrated and self.frames % 30 == 0:
            self.recalibrate()
        key = viz.key.isDown
        gas = 1.0 if key(viz.KEY_UP) else 0.0
        brake = 1.0 if key(viz.KEY_DOWN) else 0.0
        steer_key = float(int(key(viz.KEY_RIGHT)) - int(key(viz.KEY_LEFT)))
        vr = self.controls.read()
        steer, grabbed = self.wheel.update(dt, steer_key if steer_key else vr['stick_x'], vr['hands'])
        self.world.update_hands(vr['hands'], grabbed)
        if self.state == 'RUNNING':
            self.elapsed += dt
            gas, brake = max(gas, vr['gas']), max(brake, vr['brake'])
            if self.elapsed >= TEXT_SECONDS:
                self.world.set_board(None, False)
            accel = gas * ACCEL - brake * BRAKE - (COAST_DRAG if gas < .05 else 0.0)
        elif self.state == 'DONE':
            accel = -END_BRAKE
        else:
            accel = -BRAKE
        self.speed = clamp(self.speed + accel * dt, 0.0, MAX_SPEED)
        if abs(self.car_u) > ROAD_HALF - .6 and self.speed > OFFROAD_SPEED:
            # Smooth slow-down beside the road, no shaking / lagodnie, bez wstrzasow.
            self.speed = max(OFFROAD_SPEED, self.speed - OFFROAD_DRAG * dt)
        lateral = (self.speed * steer * STEER_LATERAL -
                   self.speed * self.speed * curvature(self.s) * CENTRIFUGAL)
        self.car_u = clamp(self.car_u + lateral * dt, -LATERAL_LIMIT, LATERAL_LIMIT)
        self.s += self.speed * dt
        self.world.update(dt, self.s, self.car_u)


world = VaporwaveWorld(display)
controls = XRControls(display)
experience = Experience(world, controls)
home()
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
        experience.begin()          # Vaporwave Drive

def end():
    global started
    if started is not None:
        started = None
        marker(2,'END')
        experience.finish()         # Vaporwave Drive: smooth stop / lagodne hamowanie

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
    experience.reset()              # Vaporwave Drive: initial state / stan poczatkowy

def test_marker():
    if not closing:
        marker(3,'TEST')

def update():
    ttl_tick()
    if closing:
        if marker_failed or (ttl_state == 'IDLE' and not ttl_queue):
            viz.quit()
        return
    buttons.update()
    # Vaporwave Drive: frame step capped like the examples / ograniczony krok klatki.
    experience.update(min(max(viz.getFrameElapsed(), 0.0), .1))
    if started is not None and time.monotonic() - started >= SESSION_SECONDS:
        end()

# Vaporwave Drive: trigger is the throttle, so TEST stays on SPACE only.
# Spust to gaz, wiec TEST zostaje tylko pod SPACJA.
buttons = ControllerButtons(display, [
    ('CONTROLLER_A_BUTTON',start),
    ('CONTROLLER_B_BUTTON',end),
])
vizact.onkeydown(viz.KEY_RETURN,start)
vizact.onkeydown(' ',test_marker)
vizact.onkeydown('e',end)
vizact.onkeydown('r',reset)
vizact.onkeydown(viz.KEY_HOME,home)
# Vaporwave Drive keys / klawisze projektu
vizact.onkeydown('h',experience.toggle_board)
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
print('Vaporwave Drive | ' + mode)
print('ENTER/A: START | UP/DOWN: gas/brake | LEFT/RIGHT: steer | SPACE: TEST | E/B: END | R: RESET | H: board | HOME: view | ESC: exit')
