# -*- coding: utf-8 -*-
# Copyright (c) 2026 s35952 - Petr Kubiena
# SPDX-License-Identifier: GPL-3.0-only
# Project: Latajace wyspy / Floating islands
# Na podstawie szablonu XR Living Lab (template/main.py);
# zmieniona sekcja sceny, 2026-12.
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
import os
import math

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

NIEBO  = [.62, .82, .96]
TRAWA  = [.42, .74, .30]
SKALA  = [.55, .36, .24]
PIEN   = [.42, .28, .18]
LISCIE = [.26, .58, .22]
CHMURA = [.97, .98, 1.0]
RAMA   = [.30, .20, .12]

viz.clearcolor(NIEBO)

slonce = viz.addLight()
slonce.position(0.5, 0.6, 0.6, 0)
slonce.intensity(0.8)
viz.MainView.getHeadLight().intensity(0.5)


def wyspa(x, y, z, promien):
    trawa = vizshape.addCylinder(height=0.25, radius=promien, slices=24)
    trawa.setPosition([x, y - 0.125, z])
    trawa.color(TRAWA)

    wysokosc = promien * 1.5
    skala = vizshape.addCylinder(height=wysokosc, topRadius=promien * 0.95,
                                 bottomRadius=promien * 0.15, slices=10)
    skala.setPosition([x, y - 0.25 - wysokosc / 2, z])
    skala.color(SKALA)


def drzewo(x, y, z, wielkosc=1.0):
    w = wielkosc
    pien = vizshape.addCylinder(height=1.2 * w, radius=0.12 * w)
    pien.setPosition([x, y + 0.6 * w, z])
    pien.color(PIEN)
    for dx, dy, dz, r in [(0, 1.6, 0, .7), (.45, 1.35, .1, .5), (-.4, 1.4, -.1, .5)]:
        kula = vizshape.addSphere(radius=r * w, slices=12, stacks=8)
        kula.setPosition([x + dx * w, y + dy * w, z + dz * w])
        kula.color(LISCIE)


def chmura(x, y, z, wielkosc=1.0):
    for i, (dy, r) in enumerate([(0, .8), (.2, 1.1), (.35, 1.3), (.15, 1.0), (0, .7)]):
        kula = vizshape.addSphere(radius=r * wielkosc, slices=12, stacks=8)
        kula.setPosition([x + (i - 2) * 1.1 * wielkosc, y + dy * wielkosc, z])
        kula.setScale([1, .6, 1])
        kula.color(CHMURA)
        kula.disable(viz.LIGHTING)


def tlo(plik, odleglosc=70.0):
    sciezka = os.path.join(PROJECT_DIR, plik)
    if not os.path.exists(sciezka):
        print('Brak pliku tla:', sciezka)
        return
    szerokosc = odleglosc * 2.4
    wysokosc = szerokosc * 415.0 / 740.0
    plotno = vizshape.addQuad(size=[szerokosc, wysokosc])
    plotno.setPosition([0, 6, odleglosc])
    plotno.setEuler([180, 0, 0])
    plotno.texture(viz.addTexture(sciezka))
    plotno.disable(viz.LIGHTING)


tlo('assets/tlo_wyspy.jpg')

wyspa(0, 0, 0, 3)
drzewo(-2, 0, -1.2)

wyspa(-3, -0.5, 7, 2.2)
drzewo(-4, -0.5, 7.8, 0.9)

wyspa(4.5, 1.5, 14, 3)
drzewo(3.2, 1.5, 15, 1.2)
drzewo(6, 1.5, 14.8, 1.0)

wyspa(-2, 4, 26, 4)
drzewo(-4.5, 4, 27, 1.5)
drzewo(-2, 4, 28.5, 1.3)
drzewo(1, 4, 27.5, 1.4)

wyspa(11, 6, 30, 1.2)
wyspa(-11, -2, 18, 1.4)
drzewo(-11, -2, 18, 0.7)
wyspa(9, -3, 8, 0.9)

for x, y, z, w in [(-14, 3, 22, 2.5), (14, 9, 26, 3), (0, 14, 40, 4),
                   (-22, 8, 35, 3.5), (20, 0, 18, 2.5), (-8, 12, 15, 2),
                   (6, -9, 20, 5), (-10, -10, 10, 4), (12, -11, 0, 4),
                   (-15, -9, -10, 5), (10, 5, -18, 3), (-6, 7, -22, 3)]:
    chmura(x, y, z, w)

tarcza = vizshape.addSphere(radius=4, slices=24, stacks=16)
tarcza.setPosition([35, 35, 55])
tarcza.color([1.0, .95, .55])
tarcza.disable(viz.LIGHTING)
poswiata = vizshape.addSphere(radius=7, slices=24, stacks=16)
poswiata.setPosition([35, 35, 55])
poswiata.color([1.0, .97, .75])
poswiata.alpha(0.3)
poswiata.disable(viz.LIGHTING)


PREDKOSC = 3.0

def ruch():
    if mode != 'DESKTOP':
        return
    dt = min(viz.getFrameElapsed(), .1)
    przod = int(viz.key.isDown('w')) - int(viz.key.isDown('s'))
    bok = int(viz.key.isDown('d')) - int(viz.key.isDown('a'))
    gora = int(viz.key.isDown(' ')) - int(viz.key.isDown(viz.KEY_CONTROL_L)
                                          or viz.key.isDown(viz.KEY_CONTROL_R))
    if not (przod or bok or gora):
        return
    kat = math.radians(viz.MainView.getEuler()[0])
    x, y, z = viz.MainView.getPosition()
    x += PREDKOSC * dt * (przod * math.sin(kat) + bok * math.cos(kat))
    z += PREDKOSC * dt * (przod * math.cos(kat) - bok * math.sin(kat))
    y = max(-5, min(15, y + PREDKOSC * dt * gora))
    viz.MainView.setPosition([x, y, z])

vizact.onupdate(0, ruch)


instrukcja = viz.addText(
    'ENTER - start\n'
    'W / S - do przodu / do tylu\n'
    'A / D - w lewo / w prawo\n'
    'SPACJA / CTRL - w gore / w dol\n'
    'Strzalki - rozgladanie\n'
    'HOME lub R - powrot na start\n'
    'H - ukryj instrukcje   ESC - wyjscie',
    viz.SCREEN)
instrukcja.setPosition(0.02, 0.97)
instrukcja.alignment(viz.ALIGN_LEFT_TOP)
instrukcja.fontSize(22)
instrukcja.color(viz.WHITE)
instrukcja.setBackdrop(viz.BACKDROP_OUTLINE)

def przelacz_instrukcje():
    instrukcja.visible(not instrukcja.getVisible())

vizact.onkeydown('h', przelacz_instrukcje)


X, Z = 1.0, 1.7
rama = vizshape.addBox(size=[1.8, 1.15, .06])
rama.color(RAMA)
deska = vizshape.addQuad(size=[1.68, 1.03])
deska.setParent(rama)
deska.setPosition([0, 0, -0.035])
deska.color([.93, .87, .72])
deska.disable(viz.CULL_FACE)
deska.disable(viz.LIGHTING)

tekst = viz.addText3D('')
tekst.setParent(rama)
tekst.alignment(viz.ALIGN_CENTER_CENTER)
tekst.setPosition([0, 0, -0.045])
tekst.setScale([0.08] * 3)
tekst.color([.25, .16, .08])
tekst.disable(viz.LIGHTING)

rama.setPosition([X, 1.5, Z])
rama.setEuler([math.degrees(math.atan2(X, Z)), 0, 0])
slupek = vizshape.addCylinder(height=0.9, radius=0.05)
slupek.setPosition([X, 0.45, Z])
slupek.color(RAMA)

KOMUNIKATY = [
    (0.10, 'Witaj nad chmurami.\nRozejrzyj się spokojnie\ni oddychaj swobodnie.'),
    (0.35, 'Spójrz na najbliższą\nwyspę. Jakie ma\nkolory i kształty?'),
    (0.60, 'Teraz wyspa trochę dalej.\nCo wygląda inaczej?'),
    (0.85, 'Najdalsza wyspa\ni chmury za nią.'),
    (1.01, 'Zobacz wszystko naraz:\nwyspy, niebo i słońce.'),
]
POCZATEK = 'Latające wyspy\n\nNaciśnij ENTER,\ngdy chcesz zacząć.'
KONIEC = 'Dziękujemy!\nMożesz zostać\ntu dłużej.\nR - od nowa'

sesja_trwala = False
ostatni = None

def aktualizuj_tekst():
    global sesja_trwala, ostatni
    if started is not None:
        sesja_trwala = True
        czesc = (time.monotonic() - started) / SESSION_SECONDS
        msg = next(t for prog, t in KOMUNIKATY if czesc < prog)
    elif sesja_trwala:
        msg = KONIEC
    else:
        msg = POCZATEK
    if msg != ostatni:
        tekst.message(msg)
        ostatni = msg

def od_nowa():
    global sesja_trwala
    sesja_trwala = False

vizact.onupdate(0, aktualizuj_tekst)
vizact.onkeydown('r', od_nowa)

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
vizact.onkeydown('t',test_marker)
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
print('ENTER/A: START | T/trigger: TEST | E/B: END | R: RESET | HOME: view | ESC: exit')
