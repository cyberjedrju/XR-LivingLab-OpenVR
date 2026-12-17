# -*- coding: utf-8 -*-
# Copyright (c) 2026 [Twoje imie i nazwisko lub pseudonim]
# SPDX-License-Identifier: GPL-3.0-only
# Project: Jedna minuta z dzielem / One Minute with an Artwork
# Based on the XR Living Lab minimal template (GPL-3.0), modified 2026-12-10:
# gallery scene, painting loaded from assets/, draft timed prompts.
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
    if mode == 'DESKTOP':
        yaw = pitch = 0.0
        viz.MainView.setPosition([0, 1.55, 0])
        viz.MainView.setEuler([0, 0, 0])

# ----- YOUR SCENE / TWOJA SCENA -----
# "Jedna minuta z dzielem" - jasna galeria z jednym obrazem.
# "One Minute with an Artwork" - a bright gallery with one painting.
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PAINTING_FILE = os.path.join(HERE, 'assets', 'obraz.jpg')   # relative path / sciezka wzgledna
PAINTING_HEIGHT = 1.1        # metres / metry
PAINTING_CENTER = [0, 1.55, 3.0]
PAINTING_FLIP = True         # set False if the image appears mirrored / ustaw False, jesli obraz jest lustrzany

viz.clearcolor(.92, .91, .88)

def box(size, pos, color):
    node = vizshape.addBox(size=size)
    node.setPosition(pos)
    node.color(color)
    return node

# Room / Sala (8 x 3.2 x 7 m)
WALL = [.93, .92, .89]
box([8, .1, 7], [0, -.05, 1.5], [.55, .44, .33])      # floor / podloga
box([8, .1, 7], [0, 3.25, 1.5], [.97, .97, .96])      # ceiling / sufit
box([8, 3.2, .1], [0, 1.6, 3.15], WALL)               # front wall / sciana z obrazem
box([8, 3.2, .1], [0, 1.6, -2.05], WALL)              # back wall / tylna sciana
box([.1, 3.2, 7], [-4.05, 1.6, 1.5], WALL)            # left / lewa
box([.1, 3.2, 7], [4.05, 1.6, 1.5], WALL)             # right / prawa
box([1.6, .45, .45], [0, .225, 1.0], [.35, .27, .2])  # bench / lawka

# Painting / Obraz
painting_tex = None
if os.path.exists(PAINTING_FILE):
    painting_tex = viz.addTexture(PAINTING_FILE)
    w, h = painting_tex.getSize()[:2]
    aspect = float(w) / h if h else 1.0
    print('Painting / Obraz:', PAINTING_FILE, w, 'x', h)
else:
    aspect = 1.25
    print('MISSING / BRAK:', PAINTING_FILE, '- placeholder / zastepnik')

pw, ph = PAINTING_HEIGHT * aspect, PAINTING_HEIGHT
frame = box([pw + .14, ph + .14, .05], [PAINTING_CENTER[0], PAINTING_CENTER[1], PAINTING_CENTER[2] + .07], [.30, .22, .12])
painting = vizshape.addQuad(size=[pw, ph], cullFace=False)
painting.setPosition(PAINTING_CENTER)
if PAINTING_FLIP:
    painting.setEuler([180, 0, 0])
painting.disable(viz.LIGHTING)   # true colours / prawdziwe kolory
if painting_tex is not None:
    painting.texture(painting_tex)
else:
    painting.color([.35, .45, .6])

# Text panel under the painting (3D, so it is visible in VR)
# Panel tekstu pod obrazem (3D, widoczny takze w goglach)
prompt = viz.addText3D('')
prompt.alignment(viz.ALIGN_CENTER_TOP)
prompt.setScale([.07, .07, .07])
prompt.setPosition([0, PAINTING_CENTER[1] - ph / 2 - .18, PAINTING_CENTER[2] - .05])
prompt.color([.2, .2, .2])
prompt.disable(viz.LIGHTING)

WELCOME = 'Nacisnij ENTER (kontroler: A), aby rozpoczac.'
# DRAFT prompts (full 5-minute sequence = next assignment)
# ROBOCZE wskazowki (pelna 5-minutowa sekwencja = kolejne zadanie)
PROMPTS = [
    (0,  'Usiadz wygodnie. Po prostu popatrz na obraz.'),
    (15, 'Zauwaz jeden szczegol, ktory wczesniej umknal Twojej uwadze.'),
    (30, 'Jesli pojawia sie ocena - "ladne", "nudne" - zauwaz ja\ni lagodnie wroc uwaga do obrazu.'),
    (45, 'Nie musisz niczego oceniac. Wystarczy patrzec.'),
    (60, 'Jaki detal zapamietasz? Mozesz dalej ogladac.'),
]
shown = [None]

def exercise_tick():
    # 'started' is defined in the footer / zmienna z dolnej czesci szablonu
    if started is None:
        text = WELCOME
    else:
        elapsed = time.monotonic() - started
        text = PROMPTS[0][1]
        for t, msg in PROMPTS:
            if elapsed >= t:
                text = msg
    if text != shown[0]:
        shown[0] = text
        prompt.message(text)

vizact.onupdate(1, exercise_tick)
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
print('ENTER/A: START | SPACE/trigger: TEST | E/B: END | R: RESET | HOME: view | ESC: exit')
