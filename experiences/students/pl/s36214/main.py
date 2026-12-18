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
    if mode == 'DESKTOP':
        yaw = pitch = 0.0
        viz.MainView.setPosition([0, 1.55, 0])
        viz.MainView.setEuler([0, 0, 0])

# ----- YOUR SCENE / TWOJA SCENA -----

# ----- THE ART OF LETTING GO -----

viz.clearcolor([0.91, 0.91, 0.88])

# Podloga galerii
floor = vizshape.addBox(size=[20, 0.1, 20])
floor.setPosition([0, -0.06, 0])
floor.color([0.82, 0.80, 0.75])

# Tylna sciana
back_wall = vizshape.addBox(size=[12, 6, 0.2])
back_wall.setPosition([0, 3, 8])
back_wall.color([0.96, 0.95, 0.91])

# Sciany boczne
left_wall = vizshape.addBox(size=[0.2, 6, 16])
left_wall.setPosition([-6, 3, 0])
left_wall.color([0.96, 0.95, 0.91])

right_wall = vizshape.addBox(size=[0.2, 6, 16])
right_wall.setPosition([6, 3, 0])
right_wall.color([0.96, 0.95, 0.91])

# Sufit
ceiling = vizshape.addBox(size=[12, 0.1, 16])
ceiling.setPosition([0, 6, 0])
ceiling.color([0.98, 0.98, 0.96])

# Minimalistyczne obrazy na scianach
artworks = []

def create_artwork(x, y, color1, color2):
    canvas = vizshape.addBox(size=[1.7, 2.1, 0.08])
    canvas.setPosition([x, y, 7.82])
    canvas.color([0.99, 0.98, 0.95])

    shape1 = vizshape.addSphere(radius=0.48)
    shape1.setScale([1.0, 1.25, 0.15])
    shape1.setPosition([x - 0.2, y + 0.1, 7.68])
    shape1.color(color1)

    shape2 = vizshape.addSphere(radius=0.28)
    shape2.setPosition([x + 0.35, y - 0.35, 7.62])
    shape2.color(color2)

    artworks.extend([canvas, shape1, shape2])

create_artwork(-3.2, 2.7, [0.78, 0.70, 0.66], [0.85, 0.81, 0.72])
create_artwork(0, 2.7, [0.72, 0.78, 0.72], [0.88, 0.77, 0.72])
create_artwork(3.2, 2.7, [0.75, 0.73, 0.82], [0.85, 0.82, 0.75])

# Centralna rzezba - symbol uwalniania mysli
sculpture = vizshape.addSphere(radius=0.75)
sculpture.setPosition([0, 1.9, 4.5])
sculpture.color([0.78, 0.72, 0.66])

# Dodatkowe organiczne formy
orb1 = vizshape.addSphere(radius=0.42)
orb1.setPosition([-0.8, 2.2, 4.8])
orb1.color([0.76, 0.82, 0.76])

orb2 = vizshape.addSphere(radius=0.3)
orb2.setPosition([0.65, 2.7, 4.4])
orb2.color([0.85, 0.75, 0.70])

orb3 = vizshape.addSphere(radius=0.22)
orb3.setPosition([0.3, 1.2, 4.1])
orb3.color([0.83, 0.82, 0.72])

# Kamienie prowadzace przez galerie
for x, z in [
    (-1.5, 1.0),
    (-0.8, 2.0),
    (0.0, 2.8),
    (0.8, 2.0),
    (1.5, 1.0)
]:
    stone = vizshape.addBox(size=[0.8, 0.08, 0.5])
    stone.setPosition([x, 0.03, z])
    stone.color([0.72, 0.70, 0.65])

# Punkt skupienia uwagi
focus = vizshape.addSphere(radius=0.12)
focus.setPosition([0, 1.9, 3.2])
focus.color([0.88, 0.78, 0.62])

# Interakcje i komunikaty MBCT
def observe():
    print("Zatrzymaj sie. Zauwaz, co widzisz.")
    print("Obserwuj kolory, ksztalty i detale.")

def accept():
    sculpture.color([0.76, 0.82, 0.76])
    print("Zauwaz swoje mysli bez oceniania ich.")
    print("Pozwol im pojawiac sie i odchodzic.")

def release():
    sculpture.color([0.85, 0.75, 0.70])
    print("Nie musisz zatrzymywac zadnej mysli.")
    print("Pozwol jej swobodnie odejsc.")

def restore_art():
    sculpture.color([0.78, 0.72, 0.66])
    print("Wroc uwaga do dziela sztuki.")

vizact.onkeydown('1', observe)
vizact.onkeydown('2', accept)
vizact.onkeydown('3', release)
vizact.onkeydown('0', restore_art)

print("--------------------------------")
print("THE ART OF LETTING GO")
print("--------------------------------")
print("1 - Obserwuj dzielo sztuki")
print("2 - Zauwazaj mysli bez oceniania")
print("3 - Pozwol myslom odejsc")
print("0 - Przywroc wyglad rzezby")
print("ENTER - Rozpocznij sesje")
print("E - Zakoncz sesje")
print("R - Reset")
print("ESC - Wyjscie")
print("--------------------------------")

# ----- BIOPAC FOOTER / STOPKA BIOPAC -----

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
