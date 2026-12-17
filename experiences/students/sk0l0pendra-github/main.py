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
camera_x, camera_z = 0.0, 1.0

def look():
    global yaw, pitch, camera_x, camera_z
    if mode != 'DESKTOP':
        return

    dt = min(viz.getFrameElapsed(), .1)

    # Arrow keys look around; WASD moves through the room.
    yaw += 85 * dt * (int(viz.key.isDown(viz.KEY_RIGHT)) - int(viz.key.isDown(viz.KEY_LEFT)))
    pitch += 55 * dt * (int(viz.key.isDown(viz.KEY_DOWN)) - int(viz.key.isDown(viz.KEY_UP)))
    pitch = max(-75, min(75, pitch))
    viz.MainView.setEuler([yaw, pitch, 0])

    forward = int(viz.key.isDown('w')) - int(viz.key.isDown('s'))
    strafe = int(viz.key.isDown('d')) - int(viz.key.isDown('a'))
    if forward or strafe:
        import math
        speed = 2.0 * dt
        angle = math.radians(yaw)
        camera_x += (math.sin(angle) * forward + math.cos(angle) * strafe) * speed
        camera_z += (math.cos(angle) * forward - math.sin(angle) * strafe) * speed
        camera_x = max(-3.35, min(3.35, camera_x))
        camera_z = max(-0.45, min(8.35, camera_z))
        viz.MainView.setPosition([camera_x, 1.6, camera_z])

def home():
    global yaw, pitch, camera_x, camera_z
    if mode == 'DESKTOP':
        yaw = pitch = 0.0
        camera_x, camera_z = 0.0, 1.0
        viz.MainView.setPosition([camera_x, 1.6, camera_z])
        viz.MainView.setEuler([0, 0, 0])

# ----- COMFORT MAKER: IMMERSIVE 360-DEGREE HOME -----
# The room is a real 3D scene, not a flat 360-degree picture.
# In VR, look around by moving your head. On desktop, use arrow keys.
viz.clearcolor([0.10, 0.13, 0.18])

def make_box(size, position, color):
    obj = vizshape.addBox(size=size)
    obj.setPosition(position)
    obj.color(color)
    return obj

# Room shell: floor, four walls, ceiling and a doorway.
make_box([8, 0.16, 10], [0, -0.08, 4], [0.48, 0.43, 0.37])
make_box([0.16, 3.1, 10], [-4, 1.5, 4], [0.82, 0.78, 0.70])
make_box([0.16, 3.1, 10], [4, 1.5, 4], [0.82, 0.78, 0.70])
make_box([8, 3.1, 0.16], [0, 1.5, 9], [0.82, 0.78, 0.70])
make_box([8, 0.16, 10], [0, 3.08, 4], [0.72, 0.69, 0.63])

# Front wall with an open doorway, so the room feels like a space.
make_box([3.15, 3.1, 0.16], [-2.42, 1.5, -1], [0.76, 0.72, 0.65])
make_box([3.15, 3.1, 0.16], [2.42, 1.5, -1], [0.76, 0.72, 0.65])
make_box([1.7, 0.85, 0.16], [0, 2.68, -1], [0.76, 0.72, 0.65])

# Large window and simple frame on the far wall.
make_box([2.5, 1.45, 0.035], [0, 1.95, 8.90], [0.28, 0.52, 0.68])
make_box([2.65, 0.10, 0.08], [0, 2.72, 8.84], [0.94, 0.91, 0.84])
make_box([2.65, 0.10, 0.08], [0, 1.18, 8.84], [0.94, 0.91, 0.84])
make_box([0.10, 1.62, 0.08], [-1.32, 1.95, 8.84], [0.94, 0.91, 0.84])
make_box([0.10, 1.62, 0.08], [1.32, 1.95, 8.84], [0.94, 0.91, 0.84])
make_box([0.07, 1.45, 0.07], [0, 1.95, 8.82], [0.94, 0.91, 0.84])
make_box([2.5, 0.06, 0.07], [0, 1.95, 8.82], [0.94, 0.91, 0.84])

# Fixed architectural details: skirting boards and ceiling light.
make_box([7.7, 0.12, 0.08], [0, 0.06, 8.88], [0.35, 0.29, 0.24])
make_box([0.08, 0.12, 9.7], [-3.88, 0.06, 4], [0.35, 0.29, 0.24])
make_box([0.08, 0.12, 9.7], [3.88, 0.06, 4], [0.35, 0.29, 0.24])
make_box([1.0, 0.08, 0.65], [0, 2.94, 3.5], [0.96, 0.83, 0.55])

# Items are added in small steps. Each item is a simple, locally generated 3D model.
added_items = set()
design_steps = []

def add_design_item(name, creator):
    if name in added_items:
        print(name, 'is already in the room.')
        return
    creator()
    added_items.add(name)
    print('A small step completed:', name)
    print('Items placed:', len(added_items), '/', len(design_steps))

def create_rug():
    make_box([3.1, 0.035, 2.2], [0, 0.025, 3.9], [0.42, 0.28, 0.24])
    make_box([2.85, 0.02, 1.95], [0, 0.05, 3.9], [0.67, 0.53, 0.40])

def create_sofa():
    # Seat, backrest and armrests.
    make_box([2.35, 0.42, 0.88], [0, 0.38, 5.55], [0.22, 0.31, 0.43])
    make_box([2.35, 0.85, 0.22], [0, 0.88, 5.88], [0.18, 0.26, 0.38])
    make_box([0.22, 0.72, 0.88], [-1.06, 0.68, 5.55], [0.18, 0.26, 0.38])
    make_box([0.22, 0.72, 0.88], [1.06, 0.68, 5.55], [0.18, 0.26, 0.38])
    make_box([0.62, 0.30, 0.12], [-0.55, 0.78, 5.73], [0.82, 0.72, 0.63])
    make_box([0.62, 0.30, 0.12], [0.48, 0.78, 5.73], [0.82, 0.72, 0.63])

def create_table():
    make_box([1.35, 0.13, 0.82], [0, 0.62, 3.65], [0.38, 0.22, 0.12])
    for x in (-0.55, 0.55):
        for z in (3.35, 3.95):
            make_box([0.09, 0.58, 0.09], [x, 0.31, z], [0.30, 0.18, 0.10])

def create_plant():
    make_box([0.42, 0.42, 0.42], [2.85, 0.22, 5.9], [0.48, 0.23, 0.12])
    make_box([0.10, 0.90, 0.10], [2.85, 0.82, 5.9], [0.25, 0.38, 0.18])
    make_box([0.68, 0.34, 0.12], [2.65, 1.22, 5.9], [0.20, 0.48, 0.23])
    make_box([0.68, 0.34, 0.12], [3.05, 1.36, 5.9], [0.24, 0.53, 0.25])
    make_box([0.48, 0.42, 0.12], [2.85, 1.58, 5.9], [0.18, 0.42, 0.20])

def create_artwork():
    # A colorful abstract artwork on the left wall.
    make_box([0.06, 1.25, 1.65], [-3.88, 2.0, 4.1], [0.25, 0.20, 0.18])
    make_box([0.035, 1.08, 1.48], [-3.83, 2.0, 4.1], [0.78, 0.49, 0.36])
    make_box([0.025, 0.55, 0.42], [-3.80, 2.05, 3.85], [0.30, 0.48, 0.66])
    make_box([0.025, 0.28, 0.65], [-3.79, 1.85, 4.30], [0.88, 0.72, 0.43])

def create_lamp():
    make_box([0.12, 1.55, 0.12], [2.7, 0.78, 3.2], [0.16, 0.15, 0.14])
    make_box([0.62, 0.38, 0.62], [2.7, 1.62, 3.2], [0.93, 0.78, 0.52])
    make_box([0.48, 0.07, 0.48], [2.7, 0.08, 3.2], [0.16, 0.15, 0.14])

design_steps = [
    ('1 - Rug / Dywan', lambda: create_rug()),
    ('2 - Sofa / Sofa', lambda: create_sofa()),
    ('3 - Coffee table / Stolik', lambda: create_table()),
    ('4 - Plant / Roslina', lambda: create_plant()),
    ('5 - Artwork / Obraz', lambda: create_artwork()),
    ('6 - Floor lamp / Lampa', lambda: create_lamp())
]

def add_step(index):
    if 0 <= index < len(design_steps):
        name, creator = design_steps[index]
        add_design_item(name, creator)

def next_design_step():
    for index, (name, creator) in enumerate(design_steps):
        if name not in added_items:
            add_step(index)
            return
    print('The room is complete. You built it one small step at a time!')

for index in range(6):
    vizact.onkeydown(str(index + 1), lambda i=index: add_step(i))

vizact.onkeydown('n', next_design_step)

# Give the room a visible starting point: the first three small steps
# are already completed, while the remaining details can be added by the user.
add_step(0)  # Rug
add_step(1)  # Sofa
add_step(2)  # Coffee table

# Start inside the room. The user can turn around and explore the whole 3D space.
if mode == 'DESKTOP':
    home()

print('COMFORT MAKER - BUILD YOUR SPACE')
print('DESKTOP: Arrow keys = look around | W A S D = move')
print('1-6 = add an item | N = next small step | HOME = reset view')
print('The room starts with a rug, sofa and table. Add the remaining details!')
print('VR: use head tracking to look around; use keyboard to add design items.')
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
