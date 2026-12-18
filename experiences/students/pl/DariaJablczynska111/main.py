# -*- coding: utf-8 -*-
# Copyright (c) 2026 Daria Jabłczyńska
# SPDX-License-Identifier: GPL-3.0-only
# Project: Strumień spokoju (beta 0.2)
# Zmodyfikowana wersja przykładu examples/leaves_on_stream (XR Living Lab,
# gpVRLABippas/XR-LivingLab-OpenVR, GPL-3.0) oraz stopki BIOPAC z template/main.py.
# Zmiany 2026-12: pełna 5-minutowa sekwencja, kotwica oddechu, notowanie
# rozproszeń liściem, dźwięk, pauza/reset/wyjście, markery BIOPAC.
"""Strumień spokoju — beta 0.2 / WorldViz Vizard 8 / Windows.

Uruchom main.py (F5 w Vizardzie). Wybór: Desktop lub VR (OpenXR).

Klawiatura                      Kontroler (prawy, Quest 3 przez Link)
  ENTER  start sesji              A        start sesji
  SPACJA zauważam rozproszenie    spust    zauważam rozproszenie
  P      pauza / wznowienie       B        pauza / wznowienie
  R      przerwij i zacznij od nowa (ABORT + RESET)
  M      dźwięk wł./wył.          H        napisy wł./wył.
  T      marker testowy           strzałki rozglądanie, HOME widok
  ESC    bezpieczne wyjście (ABORT, jeśli sesja trwa)

Prototyp badawczy, nie zwalidowana interwencja kliniczna.
Nie zapisuje danych osobowych ani treści myśli.
"""
import math
import os
import random
import time
from collections import deque

import viz
import vizact
import vizinput
import vizshape

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------- KONFIGURACJA ----------------
MARKER_MODE = 'OFF'      # 'OFF' (bez sprzętu), 'TTL', 'NDT'
TTL_PORT = None          # sprawdzony adres LPT, np. 0x378
TTL_PULSE_SECONDS = 0.2
TTL_GAP_SECONDS = 0.05
LOG_MARKERS = True       # zapis markerów do logs/*.csv (tylko czas i kod)

SEED = 2418
EYE_HEIGHT = 1.55
FLOW_SPEED = 0.20
AMBIENT_LEAVES = 16
MAX_USER_LEAVES = 14
RELEASE_COOLDOWN = 1.5
STREAM_WIDTH = 3.8
STREAM_LENGTH = 34.0

# Etapy (sekundy czasu aktywnego, pauzy nie są liczone). Suma = 300 s.
PHASES = [
    ('WPROWADZENIE', 30.0, 10),   # instrukcja
    ('ORIENTACJA',   60.0, 11),   # zauważanie otoczenia i dźwięków
    ('CWICZENIE',   180.0, 12),   # kotwica oddechu + notowanie rozproszeń
    ('ZAKONCZENIE',  30.0, 13),   # refleksja i powrót
]
SESSION_SECONDS = sum(p[1] for p in PHASES)

INHALE_SECONDS = 4.0     # rytm kuli: 4 s wdech, 6 s wydech (~6 oddechów/min)
EXHALE_SECONDS = 6.0

# Kody markerów (1–5 wg protokołu BIOPAC; pozostałe własne)
M_START, M_END, M_TEST, M_ABORT, M_RESET = 1, 2, 3, 4, 5
M_DISTRACTION = 20       # uczestnik zauważył rozproszenie i wypuścił liść
M_PAUSE, M_RESUME = 30, 31

SKY_START = (.82, .88, .92)
SKY_END = (.93, .88, .80)


# ---------------- WYŚWIETLANIE (z template/main.py) ----------------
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
    viz.MainView.setPosition([0, EYE_HEIGHT, 0])
    print('Desktop / Monitor')
    return ('DESKTOP', None, None, None, None)


class ControllerButtons(object):
    # Tylko nowe naciśnięcia; ignoruj przytrzymanie po odzyskaniu fokusu.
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
                print('Kontroler niedostępny; użyj klawiatury:', exc)
                self.warned = True
            return
        previous = self.previous
        self.previous = current
        if previous is not None:
            for i, pressed in enumerate(current):
                if pressed and not previous[i]:
                    self.bindings[i][1]()


class HardwareRig(object):
    def __init__(self):
        self.yaw, self.pitch = 0.0, 16.0
        self.display = start_display()
        self.mode = self.display[0]
        self.home()

    def home(self):
        if self.mode == 'DESKTOP':
            self.yaw, self.pitch = 0.0, 16.0
            viz.MainView.setPosition([0, EYE_HEIGHT, 0])
            viz.MainView.setEuler([self.yaw, self.pitch, 0])

    def update(self, dt):
        # Desktop: strzałki obracają widok. VR: tylko śledzenie głowy, bez sztucznego ruchu.
        if self.mode != 'DESKTOP':
            return
        self.yaw += 32 * dt * (int(viz.key.isDown(viz.KEY_RIGHT)) -
                               int(viz.key.isDown(viz.KEY_LEFT)))
        self.pitch += 25 * dt * (int(viz.key.isDown(viz.KEY_DOWN)) -
                                 int(viz.key.isDown(viz.KEY_UP)))
        self.yaw = max(-75, min(75, self.yaw))
        self.pitch = max(-25, min(65, self.pitch))
        viz.MainView.setEuler([self.yaw, self.pitch, 0])


# ---------------- MARKERY BIOPAC (z template/main.py + log CSV) ----------------
server = None
ttl = None
marker_failed = False
ttl_queue = deque()
ttl_state = 'IDLE'
ttl_deadline = 0.0
marker_log = None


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


def marker_init():
    global server, ttl, marker_log
    if MARKER_MODE not in ('OFF', 'TTL', 'NDT'):
        raise ValueError('MARKER_MODE must be OFF, TTL or NDT')
    if LOG_MARKERS:
        try:
            folder = os.path.join(HERE, 'logs')
            if not os.path.isdir(folder):
                os.makedirs(folder)
            name = time.strftime('markery_%Y%m%d_%H%M%S.csv')
            marker_log = open(os.path.join(folder, name), 'w', encoding='utf-8')
            marker_log.write('monotonic_s,mode,code,name\n')
        except Exception as exc:
            marker_log = None
            print('Brak logu markerów:', exc)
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
                raise ValueError('TTL times must be positive')
            import vizparallel
            ttl = vizparallel
            ttl.write(0, TTL_PORT)
        print('MARKER MODE / TRYB:', MARKER_MODE, '(sprawdź zapis)')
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
        raise ValueError('Marker code must be 1..255')
    now = time.monotonic()
    print('MARKER REQUEST / ZADANIE', now, MARKER_MODE, code, name)
    if marker_log is not None:
        try:
            marker_log.write('%.4f,%s,%d,%s\n' % (now, MARKER_MODE, code, name))
            marker_log.flush()
        except Exception:
            pass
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
            print('TTL interrupted:', len(ttl_queue))
        ttl_queue.clear()
        try:
            ttl.write(0, TTL_PORT)
        except Exception as exc:
            marker_error(exc)
    if marker_log is not None:
        try:
            marker_log.close()
        except Exception:
            pass


# ---------------- DŹWIĘK (własne pliki proceduralne, ścieżki względne) ----------------
class Sound(object):
    def __init__(self):
        self.enabled = True
        self.stream = self._load('strumien.wav')
        self.bell = self._load('dzwonek.wav')
        if self.stream is not None:
            self.stream.loop(viz.ON)
            self.stream.volume(0.45)
            self.stream.play()
        if self.bell is not None:
            self.bell.volume(0.5)

    def _load(self, name):
        path = os.path.join(HERE, 'audio', name)
        if not os.path.isfile(path):
            print('Brak pliku dźwięku (działam bez niego):', path)
            return None
        try:
            return viz.addAudio(path)
        except Exception as exc:
            print('Nie udało się wczytać dźwięku:', name, exc)
            return None

    def chime(self):
        if self.enabled and self.bell is not None:
            try:
                self.bell.stop()
                self.bell.play()
            except Exception:
                pass

    def set_paused(self, paused):
        if self.stream is None or not self.enabled:
            return
        try:
            self.stream.pause() if paused else self.stream.play()
        except Exception:
            pass

    def toggle(self):
        self.enabled = not self.enabled
        if self.stream is not None:
            try:
                self.stream.play() if self.enabled else self.stream.pause()
            except Exception:
                pass


# ---------------- GEOMETRIA ----------------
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
    p = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
         (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
             (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)]
    triangles = []
    for a, b, c, d in faces:
        triangles.extend([(p[a], p[b], p[c]), (p[a], p[c], p[d])])
    node = mesh(triangles, color)
    node.setPosition(position)
    return node


def crown(position, radius, height, color):
    triangles = []
    for i in range(9):
        a, b = i * math.tau / 9, (i + 1) * math.tau / 9
        triangles.append(((radius * math.cos(a), 0, radius * math.sin(a)),
                          (0, height, 0),
                          (radius * math.cos(b), 0, radius * math.sin(b))))
    node = mesh(triangles, color)
    node.setPosition(position)
    return node


def make_leaf(color):
    outline = [(0, 0, -.20), (-.10, 0, -.09), (-.12, 0, .035),
               (-.075, 0, .13), (0, 0, .23), (.075, 0, .13),
               (.12, 0, .035), (.10, 0, -.09)]
    triangles = [((0, .018, 0), outline[i], outline[(i + 1) % 8]) for i in range(8)]
    node = mesh(triangles, color)
    vein = quad((-.004, .020, -.17), (.004, .020, -.17),
                (.004, .020, .19), (-.004, .020, .19), (.36, .25, .10))
    vein.setParent(node)
    return node


def lerp(a, b, f):
    return tuple(x + (y - x) * f for x, y in zip(a, b))


def breath_value(t):
    """0 = pełny wydech, 1 = pełny wdech; płynne przejścia. Zwraca (wartość, faza)."""
    cycle = INHALE_SECONDS + EXHALE_SECONDS
    c = t % cycle
    if c < INHALE_SECONDS:
        f = c / INHALE_SECONDS
        return .5 - .5 * math.cos(math.pi * f), 'wdech'
    f = (c - INHALE_SECONDS) / EXHALE_SECONDS
    return .5 + .5 * math.cos(math.pi * f), 'wydech'


# ---------------- SCENA ----------------
class StreamScene(object):
    def __init__(self):
        rng = random.Random(SEED)
        viz.clearcolor(*SKY_START)
        box([0, -.31, 14], [90, .3, 90], (.29, .39, .29))
        w = STREAM_WIDTH * .5
        quad((-w, -.025, -2), (-w, -.025, STREAM_LENGTH),
             (w, -.025, STREAM_LENGTH), (w, -.025, -2), (.35, .65, .68))
        for side in [-1, 1]:
            box([side * (w + .22), -.055, 15], [.44, .13, 34], (.46, .46, .32))
        for i in range(12):   # pomost
            box([0, -.045, -1.5 + i * .23], [2.1, .09, .21],
                (.42 + (i % 3) * .018, .33 + (i % 3) * .013, .23))
        for side in [-1, 1]:
            for i in range(15):
                x = side * rng.uniform(3.3, 14)
                z = rng.uniform(3, 34)
                h = rng.uniform(3.4, 6.5)
                box([x, h * .32, z], [.23, h * .64, .23], (.32, .29, .22))
                for layer in range(3):
                    crown([x, h * .32 + layer * h * .16, z],
                          h * (.29 - layer * .055), h * .40,
                          (.32 + layer * .03, .48 + layer * .045, .36 + layer * .015))
        self.ripples = []
        for i in range(42):
            length = rng.uniform(.13, .5)
            node = quad((-.012, 0, 0), (.012, 0, 0), (.012, 0, length),
                        (-.012, 0, length), (.37, .58, .59))
            self.ripples.append((node, rng.uniform(-w + .1, w - .1),
                                 rng.uniform(1.2, STREAM_LENGTH), rng.uniform(0, 6)))
        self.leaves = []
        for i in range(AMBIENT_LEAVES + MAX_USER_LEAVES):
            user = i >= AMBIENT_LEAVES
            color = (.88, .65, .25) if user else rng.choice([
                (.68, .48, .22), (.58, .61, .30), (.78, .55, .27)])
            node = make_leaf(color)
            node.setScale([1.25] * 3 if user else [.9] * 3)
            item = dict(node=node, user=user, active=not user,
                        x=rng.uniform(-1.2, 1.2), z=rng.uniform(2, 32),
                        phase=rng.uniform(0, 6.28), speed=rng.uniform(.85, 1.15))
            node.visible(not user)
            self.leaves.append(item)

        # Kula oddechu — kotwica uwagi nad wodą.
        self.breath_sphere = vizshape.addSphere(radius=0.25, slices=32, stacks=32)
        self.breath_sphere.setPosition([0, 1.75, 3.2])
        self.breath_sphere.color(.85, .95, 1.0)
        self.breath_sphere.disable(viz.LIGHTING)
        self.breath_sphere.alpha(.55)
        self.breath_label = viz.addText3D('')
        self.breath_label.alignment(viz.ALIGN_CENTER_CENTER)
        self.breath_label.setPosition([0, 2.22, 3.2])
        self.breath_label.setScale([.07] * 3)
        self.breath_label.color(.30, .40, .45)
        self.breath_label.disable(viz.LIGHTING)
        self.time = 0.0
        self.reset()

    def reset(self):
        self.time = 0.0
        viz.clearcolor(*SKY_START)
        self.breath_sphere.setScale([1, 1, 1])
        self.breath_sphere.alpha(.55)
        self.breath_label.message('')
        self.reset_user_leaves()
        self.update(0, None, 0.0, 0.0)

    def release(self):
        free = next((v for v in self.leaves if v['user'] and not v['active']), None)
        if free is None:
            return False
        free.update(active=True, x=.10 * math.sin(self.time), z=2.05)
        free['node'].visible(True)
        return True

    def reset_user_leaves(self):
        for v in self.leaves:
            if v['user']:
                v['active'] = False
                v['node'].visible(False)

    def update(self, dt, phase, phase_t, session_t):
        self.time += dt
        t = self.time

        # Kula: w spoczynku delikatnie „oddycha”; w ćwiczeniu prowadzi rytm 4/6.
        if phase == 'CWICZENIE':
            b, label = breath_value(phase_t)
            scale = .80 + .55 * b
            self.breath_sphere.alpha(.55 + .30 * b)
            self.breath_label.message(label)
        elif phase == 'ORIENTACJA':
            b, label = breath_value(phase_t)
            scale = .90 + .25 * b                 # łagodne wprowadzenie rytmu
            self.breath_sphere.alpha(.55)
            self.breath_label.message('')
        elif phase == 'ZAKONCZENIE':
            f = min(1.0, phase_t / 20.0)
            scale = 1.0
            self.breath_sphere.alpha(.55 * (1 - f) + .05)
            self.breath_label.message('')
        else:
            scale = 1.0 + .06 * math.sin(t * math.tau / 10)
            self.breath_label.message('')
        self.breath_sphere.setScale([scale] * 3)

        # Zmiana otoczenia: niebo powoli cieplej pod koniec sesji.
        if phase == 'ZAKONCZENIE':
            viz.clearcolor(*lerp(SKY_START, SKY_END, min(1.0, phase_t / 25.0)))

        for node, x, z, ph in self.ripples:
            node.setPosition([x + .025 * math.sin(t * .3 + ph), -.016,
                              1.2 + (z - 1.2 + t * FLOW_SPEED * .8) % (STREAM_LENGTH - 1.2)])
        for v in self.leaves:
            if not v['active']:
                continue
            v['z'] += dt * FLOW_SPEED * v['speed'] * (1.6 if v['user'] else 1.0)
            if v['z'] > STREAM_LENGTH:
                if v['user']:
                    v['active'] = False
                    v['node'].visible(False)
                    continue
                v['z'] = 1.3
            p = v['phase']
            drift = .12 * math.sin(.31 * t + p) + .045 * math.sin(.73 * t + 2 * p)
            v['node'].setPosition([v['x'] + drift, .012 + .004 * math.sin(t + p), v['z']])
            v['node'].setEuler([25 * math.sin(.21 * t + p),
                                2 * math.sin(.8 * t + p), 3 * math.sin(.61 * t + p)])


# ---------------- PRZEBIEG DOŚWIADCZENIA ----------------
# Komunikaty: (od sekundy etapu, tekst)
MESSAGES = {
    'IDLE': [(0, 'Strumień spokoju\n'
                 'Około 5 minut: wprowadzenie, ćwiczenie uważnego oddechu, zakończenie.\n'
                 'Usiądź wygodnie. ENTER lub A — start.')],
    'WPROWADZENIE': [
        (0, 'Witaj nad strumieniem.\nNie musisz niczego osiągać ani robić dobrze.\n'
            'Wystarczy, że będziesz tu przez kilka minut.'),
        (12, 'Przed Tobą kula — to kotwica dla uwagi.\nJeśli myśl Cię odciągnie, naciśnij SPACJĘ lub spust:\n'
             'liść popłynie z nurtem, a Ty wrócisz do oddechu.'),
        (24, 'Możesz przerwać w każdej chwili:\nP lub B — pauza,  R — od nowa,  ESC — wyjście.'),
    ],
    'ORIENTACJA': [
        (0, 'Rozejrzyj się powoli.\nZauważ kolory wody i drzew.'),
        (20, 'Posłuchaj szumu strumienia.\nZauważ, jak siedzisz — plecy, dłonie, stopy.'),
        (40, 'Kula zaczyna delikatnie pulsować.\nNa razie tylko ją obserwuj.'),
    ],
    'CWICZENIE': [
        (0, 'Gdy kula rośnie — wdech.\nGdy maleje — długi, spokojny wydech.\n'
            'Jeśli ten rytm nie jest wygodny, oddychaj po swojemu.'),
        (40, 'Poczuj powietrze wpływające i wypływające.\nNie musisz oddychać głębiej niż zwykle.'),
        (80, 'Uwaga co jakiś czas odpływa — to naturalne.\nZauważ to, wypuść liść i łagodnie wróć do kuli.'),
        (125, 'Myśli mogą płynąć jak liście.\nNie musisz ich zatrzymywać ani oceniać.'),
        (160, 'Jeszcze kilka oddechów w swoim tempie.'),
    ],
    'ZAKONCZENIE': [
        (0, 'Pozwól oddechowi wrócić do naturalnego rytmu.\nZauważ kontakt stóp z podłożem.'),
        (12, 'Co zauważasz teraz w ciele?\nCo chcesz zabrać z tej chwili do swojego dnia?'),
        (24, 'Powoli przenieś uwagę na pomieszczenie wokół Ciebie.'),
    ],
    'KONIEC': [(0, 'Dziękuję.\nĆwiczenie zakończone.\nR — rozpocznij ponownie,  ESC — wyjście.')],
}
DISTRACTION_FEEDBACK = 'Zauważone. Liść odpływa z nurtem.\nŁagodnie wróć do kuli i oddechu.'
PAUSE_TEXT = 'Pauza\nCzas sesji jest zatrzymany.\nP lub B — wróć,  R — od nowa,  ESC — wyjście.'
HINT_TEXT = 'ENTER/A start   SPACJA/spust: zauważam rozproszenie   P/B pauza\nR od nowa   M dźwięk   H napisy   ESC wyjście'


class Experience(object):
    def __init__(self, scene, sound):
        self.scene = scene
        self.sound = sound
        self.board = box([0, 1.33, 4.15], [3.6, .95, .045], (.15, .23, .22))
        self.text = viz.addText3D('')
        self.text.alignment(viz.ALIGN_CENTER_CENTER)
        self.text.setPosition([0, 1.40, 4.10])
        self.text.setScale([.080] * 3)
        self.text.color(.95, .94, .83)
        self.text.disable(viz.LIGHTING)
        self.hint = viz.addText3D(HINT_TEXT)
        self.hint.alignment(viz.ALIGN_CENTER_CENTER)
        self.hint.setPosition([0, 1.00, 4.10])
        self.hint.setScale([.042] * 3)
        self.hint.color(.77, .83, .76)
        self.hint.disable(viz.LIGHTING)
        self.show_text = True
        self.last_message = None
        self._init_state()
        self.refresh()

    # --- stan ---
    def _init_state(self):
        self.state = 'IDLE'          # IDLE, RUNNING, DONE
        self.paused = False
        self.elapsed = 0.0
        self.phase_index = -1
        self.last_release = -100.0
        self.feedback_until = -1.0
        self.distractions = 0

    def phase(self):
        if self.state != 'RUNNING' or self.phase_index < 0:
            return None, 0.0
        start = sum(p[1] for p in PHASES[:self.phase_index])
        return PHASES[self.phase_index][0], self.elapsed - start

    # --- akcje ---
    def start(self):
        if closing or self.state != 'IDLE':
            return
        self._init_state()
        self.state = 'RUNNING'
        self.scene.reset()
        marker(M_START, 'START')
        self._enter_phase(0)

    def _enter_phase(self, i):
        self.phase_index = i
        name, dur, code = PHASES[i]
        marker(code, 'PHASE_' + name)
        if i > 0:
            self.sound.chime()
        self.refresh()

    def finish(self):
        if self.state != 'RUNNING':
            return
        self.state = 'DONE'
        self.paused = False
        marker(M_END, 'END')
        print('Sesja zakończona. Zauważone rozproszenia:', self.distractions)
        self.sound.chime()
        self.refresh()

    def abort(self):
        if self.state == 'RUNNING':
            marker(M_ABORT, 'ABORT')
            self.state = 'IDLE'

    def reset(self):
        if closing:
            return
        self.abort()
        self.sound.set_paused(False)
        self._init_state()
        self.scene.reset()
        rig.home()
        marker(M_RESET, 'RESET')
        self.refresh()

    def note_distraction(self):
        name, t = self.phase()
        if self.paused or name not in ('ORIENTACJA', 'CWICZENIE'):
            return
        if self.elapsed - self.last_release < RELEASE_COOLDOWN:
            return
        if self.scene.release():
            self.distractions += 1
            self.last_release = self.elapsed
            self.feedback_until = self.elapsed + 4
            marker(M_DISTRACTION, 'DISTRACTION_NOTED')
            self.refresh()

    def pause(self):
        if self.state != 'RUNNING':
            return
        self.paused = not self.paused
        marker(M_PAUSE if self.paused else M_RESUME, 'PAUSE' if self.paused else 'RESUME')
        self.sound.set_paused(self.paused)
        self.refresh()

    def toggle_text(self):
        self.show_text = not self.show_text
        for node in [self.board, self.text, self.hint]:
            node.visible(self.show_text)

    # --- tekst ---
    def refresh(self):
        name, t = self.phase()
        if self.state == 'IDLE':
            message = MESSAGES['IDLE'][0][1]
        elif self.state == 'DONE':
            message = MESSAGES['KONIEC'][0][1]
        elif self.paused:
            message = PAUSE_TEXT
        elif self.elapsed < self.feedback_until:
            message = DISTRACTION_FEEDBACK
        else:
            message = ''
            for start, text in MESSAGES[name]:
                if t >= start:
                    message = text
        if message != self.last_message:
            self.text.message(message)
            self.last_message = message

    def update(self, dt):
        if self.state == 'RUNNING' and not self.paused:
            self.elapsed = min(SESSION_SECONDS, self.elapsed + dt)
            boundary = sum(p[1] for p in PHASES[:self.phase_index + 1])
            if self.elapsed >= SESSION_SECONDS:
                self.finish()
            elif self.elapsed >= boundary:
                self._enter_phase(self.phase_index + 1)
        if not self.paused:
            name, t = self.phase()
            if self.state == 'DONE':
                name, t = 'ZAKONCZENIE', 999.0
            self.scene.update(min(dt, .1), name, t, self.elapsed)
        self.refresh()


# ---------------- START ----------------
rig = HardwareRig()
marker_init()
scene = StreamScene()
sound = Sound()
experience = Experience(scene, sound)
closing = False


def test_marker():
    if not closing:
        marker(M_TEST, 'TEST')


buttons = ControllerButtons(rig.display, [
    ('CONTROLLER_A_BUTTON', experience.start),
    ('CONTROLLER_TRIGGER_BUTTON', experience.note_distraction),
    ('CONTROLLER_B_BUTTON', experience.pause),
])

vizact.onkeydown(viz.KEY_RETURN, experience.start)
vizact.onkeydown(' ', experience.note_distraction)
vizact.onkeydown('p', experience.pause)
vizact.onkeydown('r', experience.reset)
vizact.onkeydown('h', experience.toggle_text)
vizact.onkeydown('m', sound.toggle)
vizact.onkeydown('t', test_marker)
vizact.onkeydown(viz.KEY_HOME, rig.home)

_last = [time.monotonic()]


def update():
    ttl_tick()
    if closing:
        if marker_failed or (ttl_state == 'IDLE' and not ttl_queue):
            viz.quit()
        return
    now = time.monotonic()
    dt = max(0.0, now - _last[0])   # czas rzeczywisty — sesja trwa 300 s niezależnie od FPS
    _last[0] = now
    rig.update(min(dt, .1))
    buttons.update()
    experience.update(dt)


def request_exit():
    global closing
    if closing:
        return
    experience.abort()
    closing = True   # update() wyśle zaległe impulsy TTL i zamknie program


def on_exit():
    if not closing:
        experience.abort()
    marker_shutdown()


vizact.onkeydown(viz.KEY_ESCAPE, request_exit)
viz.callback(viz.EXIT_EVENT, on_exit)
vizact.onupdate(0, update)
print('Strumień spokoju | beta 0.2 | ' + rig.mode + ' | markery: ' + MARKER_MODE)
print('ENTER/A start | SPACJA/spust rozproszenie | P/B pauza | R od nowa | M dźwięk | H napisy | T test | ESC wyjście')
