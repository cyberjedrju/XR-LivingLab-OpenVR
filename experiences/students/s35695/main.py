# -*- coding: utf-8 -*-
"""XR Living Lab - Japonska Chatka i Zuraw Origami (Vizard 8.3.1).
No external assets or BIOPAC required / Bez zewnetrznych zasobow i BIOPAC.
"""
import viz
import vizact
import vizinput
import vizshape
import time
import math
from collections import deque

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
    viz.mouse.setVisible(viz.ON)
    viz.MainView.setPosition([0.3, 1.65, -1.2])
    print('Desktop / Monitor')
    return ('DESKTOP', None, None, None, None)

class ControllerButtons:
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

# Configuration / Konfiguracja
MARKER_MODE = 'OFF'
TTL_PORT = None
TTL_PULSE_SECONDS = 0.2
TTL_GAP_SECONDS = 0.05
SESSION_SECONDS = 300

display = start_display()
mode = display[0]
yaw = 2.0
pitch = 16.0
right_mouse_down = False
last_mouse_pos = None

def on_right_down():
    global right_mouse_down, last_mouse_pos
    right_mouse_down = True
    last_mouse_pos = viz.mouse.getPosition()

def on_right_up():
    global right_mouse_down
    right_mouse_down = False

vizact.onmousedown(viz.MOUSEBUTTON_RIGHT, on_right_down)
vizact.onmouseup(viz.MOUSEBUTTON_RIGHT, on_right_up)

def look():
    global yaw, pitch, last_mouse_pos
    if mode != 'DESKTOP':
        return
    dt = min(viz.getFrameElapsed(), .1)

    if right_mouse_down:
        cur_pos = viz.mouse.getPosition()
        if last_mouse_pos is not None:
            dx = cur_pos[0] - last_mouse_pos[0]
            dy = cur_pos[1] - last_mouse_pos[1]
            yaw += dx * 160.0
            pitch -= dy * 120.0
        last_mouse_pos = cur_pos

    rot_left = int(viz.key.isDown('q') or viz.key.isDown('Q') or viz.key.isDown(viz.KEY_LEFT))
    rot_right = int(viz.key.isDown('e') or viz.key.isDown('E') or viz.key.isDown(viz.KEY_RIGHT))
    look_up = int(viz.key.isDown(viz.KEY_UP))
    look_down = int(viz.key.isDown(viz.KEY_DOWN))

    yaw += 75 * dt * (rot_right - rot_left)
    pitch += 55 * dt * (look_down - look_up)
    pitch = max(-75, min(75, pitch))
    viz.MainView.setEuler([yaw, pitch, 0])

    move_forward = int(viz.key.isDown('w') or viz.key.isDown('W'))
    move_back = int(viz.key.isDown('s') or viz.key.isDown('S'))
    move_left = int(viz.key.isDown('a') or viz.key.isDown('A'))
    move_right = int(viz.key.isDown('d') or viz.key.isDown('D'))

    forward = move_forward - move_back
    strafe = move_right - move_left
    if forward != 0 or strafe != 0:
        move_speed = 3.2 * dt
        rad = math.radians(yaw)
        pos = viz.MainView.getPosition()
        nx = pos[0] + (forward * math.sin(rad) + strafe * math.cos(rad)) * move_speed
        nz = pos[2] + (forward * math.cos(rad) - strafe * math.sin(rad)) * move_speed
        nx = max(-2.5, min(2.5, nx))
        nz = max(-2.2, min(6.2, nz))
        viz.MainView.setPosition([nx, 1.65, nz])

def home():
    global yaw, pitch
    if mode == 'DESKTOP':
        yaw = 2.0
        pitch = 16.0
        viz.MainView.setPosition([0.3, 1.65, -1.2])
        viz.MainView.setEuler([yaw, pitch, 0])

# ----- YOUR SCENE / TWOJA SCENA: JAPONSKA CHATKA I ZURAW ORIGAMI -----
viz.clearcolor(0.86, 0.70, 0.65)

light = viz.addLight()
light.setEuler(35, 45, 0)
light.color(1.0, 0.90, 0.80)

# Tafla wody
water = vizshape.addBox(size=(100, 0.05, 100))
water.setPosition([0, -0.25, 0])
water.color([0.08, 0.32, 0.45])
water.shininess(90)

# Zielony brzeg wokół stawu
shore_specs = [
    ([0, -0.15, 25], (100, 0.4, 24)),
    ([0, -0.15, -25], (100, 0.4, 24)),
    ([25, -0.15, 0], (24, 0.4, 100)),
    ([-25, -0.15, 0], (24, 0.4, 100)),
]
for pos, dims in shore_specs:
    bank = vizshape.addBox(size=dims)
    bank.setPosition(pos)
    bank.color([0.18, 0.38, 0.18])

# Szeroki drewniany pomost
pier = vizshape.addBox(size=(5.6, 0.12, 9.6))
pier.setPosition([0, 0.0, 2.2])
pier.color([0.34, 0.19, 0.11])

# --- JAPOŃSKA CHATKA HERBACIANA ---
hut = viz.addGroup()
hut.setPosition([-1.5, 0.06, 3.8])

hut_floor = vizshape.addBox(size=(2.4, 0.14, 2.6), parent=hut)
hut_floor.setPosition([0, 0.07, 0])
hut_floor.color([0.62, 0.58, 0.36])

for hx in [-1.05, 1.05]:
    for hz in [-1.15, 1.15]:
        pillar = vizshape.addBox(size=(0.14, 2.3, 0.14), parent=hut)
        pillar.setPosition([hx, 1.25, hz])
        pillar.color([0.24, 0.13, 0.07])

back_wall = vizshape.addBox(size=(2.1, 2.1, 0.05), parent=hut)
back_wall.setPosition([0, 1.2, 1.15])
back_wall.color([0.96, 0.94, 0.88])

side_wall = vizshape.addBox(size=(0.05, 2.1, 2.3), parent=hut)
side_wall.setPosition([-1.05, 1.2, 0])
side_wall.color([0.96, 0.94, 0.88])

roof_lower = vizshape.addBox(size=(3.1, 0.18, 3.3), parent=hut)
roof_lower.setPosition([0, 2.45, 0])
roof_lower.color([0.16, 0.17, 0.20])

roof_mid = vizshape.addBox(size=(2.2, 0.24, 2.4), parent=hut)
roof_mid.setPosition([0, 2.65, 0])
roof_mid.color([0.20, 0.21, 0.25])

roof_top = vizshape.addBox(size=(1.1, 0.22, 1.2), parent=hut)
roof_top.setPosition([0, 2.86, 0])
roof_top.color([0.16, 0.17, 0.20])

hut_lamp = vizshape.addBox(size=(0.24, 0.30, 0.24), parent=hut)
hut_lamp.setPosition([0, 2.05, 0])
hut_lamp.color([1.0, 0.82, 0.35])
hut_lamp.emissive([0.85, 0.45, 0.10])

# --- CZERWONA BRAMA TORII I DRZEWA SAKURA ---
torii = viz.addGroup()
torii.setPosition([1.2, 0.0, 13.0])

for x_pillar in [-1.5, 1.5]:
    pillar = vizshape.addCylinder(height=3.5, radius=0.15, parent=torii)
    pillar.setPosition([x_pillar, 1.65, 0])
    pillar.color([0.78, 0.12, 0.10])

top_beam = vizshape.addBox(size=(4.4, 0.22, 0.34), parent=torii)
top_beam.setPosition([0, 3.35, 0])
top_beam.color([0.82, 0.13, 0.11])

mid_beam = vizshape.addBox(size=(3.6, 0.16, 0.20), parent=torii)
mid_beam.setPosition([0, 2.65, 0])
mid_beam.color([0.78, 0.12, 0.10])

def add_sakura_tree(x, z, scale=1.0):
    trunk = vizshape.addCylinder(height=2.2 * scale, radius=0.17 * scale)
    trunk.setPosition([x, 1.0 * scale, z])
    trunk.color([0.28, 0.16, 0.10])

    blossom_colors = [[0.98, 0.72, 0.80], [0.95, 0.62, 0.74], [1.00, 0.82, 0.88]]
    offsets = [(0, 2.5, 0, 1.15), (0.55, 2.9, -0.2, 0.9), (-0.5, 2.8, 0.25, 0.85)]
    for idx, (ox, oy, oz, rad) in enumerate(offsets):
        crown = vizshape.addSphere(radius=rad * scale)
        crown.setPosition([x + ox * scale, oy * scale, z + oz * scale])
        crown.color(blossom_colors[idx % len(blossom_colors)])

for sx, sz, ss in [(-5.5, 11.5, 1.2), (6.0, 11.5, 1.25), (-8.5, 7.0, 1.1), (8.5, 7.5, 1.15)]:
    add_sakura_tree(sx, sz, ss)

# --- STOLIK I JAPOŃSKI ŻURAW ORIGAMI (ORIZURU) - 5 KROKÓW ZGINANIA ---
TABLE_X = 0.8
PAPER_Y = 0.86
PAPER_Z = 1.6

table_top = vizshape.addBox(size=(1.1, 0.06, 1.1))
table_top.setPosition([TABLE_X, 0.82, PAPER_Z])
table_top.color([0.42, 0.24, 0.13])

table_leg = vizshape.addCylinder(height=0.82, radius=0.12)
table_leg.setPosition([TABLE_X, 0.41, PAPER_Z])
table_leg.color([0.28, 0.15, 0.08])

origami_root = viz.addGroup()
origami_root.setPosition([TABLE_X, PAPER_Y, PAPER_Z])
# Lekkie obrócenie żurawia bokiem/skosem do kamery, żeby było widać ogon, szyję i oba skrzydła!
origami_root.setEuler([35, 0, 0])

# Środkowy korpus żurawia (romb / diament)
viz.startLayer(viz.TRIANGLES)
viz.vertexColor([0.96, 0.96, 0.98])
viz.normal([0, 1, 0])
viz.vertex([0.0, 0.002, 0.14])    # przód (nasada szyi)
viz.vertex([0.09, 0.002, 0.0])    # prawy bok
viz.vertex([-0.09, 0.002, 0.0])   # lewy bok
viz.vertex([0.0, 0.002, -0.14])   # tył (nasada ogona)
viz.vertex([-0.09, 0.002, 0.0])
viz.vertex([0.09, 0.002, 0.0])
viz.endLayer(parent=origami_root)

# Zawiasy 5 części żurawia:
# 0: Ogon (podnosi się ukośnie w górę do tyłu)
# 1: Szyja (podnosi się ukośnie w górę do przodu)
# 2: Głowa i dziób (zagina się na czubku szyi w dół)
# 3: Lewe skrzydło (unosi się w bok jak rozpostarte skrzydło)
# 4: Prawe skrzydło (unosi się w drugą stronę)

# 0. Ogon
tail_hinge = viz.addGroup(parent=origami_root)
tail_hinge.setPosition([0.0, 0.003, -0.12])
viz.startLayer(viz.TRIANGLES)
viz.vertexColor([0.99, 0.99, 0.97])
viz.normal([0, 1, 0])
viz.vertex([-0.045, 0.001, 0.0])
viz.vertex([0.045, 0.001, 0.0])
viz.vertex([0.0, 0.001, -0.22])
viz.endLayer(parent=tail_hinge)

# 1. Szyja
neck_hinge = viz.addGroup(parent=origami_root)
neck_hinge.setPosition([0.0, 0.003, 0.12])
viz.startLayer(viz.TRIANGLES)
viz.vertexColor([0.99, 0.99, 0.97])
viz.normal([0, 1, 0])
viz.vertex([-0.045, 0.001, 0.0])
viz.vertex([0.045, 0.001, 0.0])
viz.vertex([0.0, 0.001, 0.20])
viz.endLayer(parent=neck_hinge)

# 2. Głowa / dziób (umieszczona na końcu szyi - zgina się w dół!)
head_hinge = viz.addGroup(parent=neck_hinge)
head_hinge.setPosition([0.0, 0.002, 0.19])
viz.startLayer(viz.TRIANGLES)
viz.vertexColor([0.96, 0.94, 0.92])
viz.normal([0, 1, 0])
viz.vertex([-0.03, 0.001, 0.0])
viz.vertex([0.03, 0.001, 0.0])
viz.vertex([0.0, 0.001, 0.09])
viz.endLayer(parent=head_hinge)

# 3. Lewe skrzydło
left_wing_hinge = viz.addGroup(parent=origami_root)
left_wing_hinge.setPosition([-0.07, 0.004, 0.0])
viz.startLayer(viz.TRIANGLES)
viz.vertexColor([0.98, 0.98, 1.0])
viz.normal([0, 1, 0])
viz.vertex([0.0, 0.001, 0.11])
viz.vertex([0.0, 0.001, -0.11])
viz.vertex([-0.26, 0.001, -0.03])
viz.endLayer(parent=left_wing_hinge)

# 4. Prawe skrzydło
right_wing_hinge = viz.addGroup(parent=origami_root)
right_wing_hinge.setPosition([0.07, 0.004, 0.0])
viz.startLayer(viz.TRIANGLES)
viz.vertexColor([0.98, 0.98, 1.0])
viz.normal([0, 1, 0])
viz.vertex([0.0, 0.001, -0.11])
viz.vertex([0.0, 0.001, 0.11])
viz.vertex([0.26, 0.001, -0.03])
viz.endLayer(parent=right_wing_hinge)

hinges = [tail_hinge, neck_hinge, head_hinge, left_wing_hinge, right_wing_hinge]
# Docelowe kąty zgięcia (yaw, pitch, roll) dla każdego z 5 kroków:
target_eulers = [
    [0,  58, 0],    # 1. Ogon unosi się w górę
    [0, -62, 0],    # 2. Szyja unosi się w górę
    [0,  75, 0],    # 3. Dziób pochyla się poziomo do przodu
    [0,   0, -38],  # 4. Lewe skrzydło rozkłada się w górę/bok
    [0,   0,  38],  # 5. Prawe skrzydło rozkłada się w drugą stronę
]

# Definicja 5 linii zgięcia (rodzic, pozycja, obrót, długość)
crease_configs = [
    (origami_root, [0.0,  0.005, -0.12], [0, 0, 0],   0.10),  # linia ogona
    (origami_root, [0.0,  0.005,  0.12], [0, 0, 0],   0.10),  # linia szyi
    (neck_hinge,   [0.0,  0.004,  0.19], [0, 0, 0],   0.07),  # linia dzioba
    (origami_root, [-0.07, 0.006, 0.0],  [90, 0, 0],  0.22),  # linia lewego skrzydła
    (origami_root, [0.07,  0.006, 0.0],  [90, 0, 0],  0.22),  # linia prawego skrzydła
]

crease_lines = []
hitboxes_a = []
hitboxes_b = []

for parent_node, pos, eul, length in crease_configs:
    grp = viz.addGroup(parent=parent_node)
    grp.setPosition(pos)
    grp.setEuler(eul)

    cline = vizshape.addBox(size=(length, 0.004, 0.008), parent=grp)
    crease_lines.append(cline)

    half = length * 0.45
    ba = vizshape.addBox(size=(half, 0.016, 0.042), parent=grp)
    ba.setPosition([-length * 0.25, 0.006, 0])
    ba.alpha(0.45)
    hitboxes_a.append(ba)

    bb = vizshape.addBox(size=(half, 0.016, 0.042), parent=grp)
    bb.setPosition([length * 0.25, 0.006, 0])
    bb.alpha(0.45)
    hitboxes_b.append(bb)

fold_step = 0
drag_started = False

def update_crease_visuals():
    for i in range(len(hinges)):
        if i < fold_step:
            crease_lines[i].color([0.65, 0.70, 0.75])
            hitboxes_a[i].visible(viz.OFF)
            hitboxes_b[i].visible(viz.OFF)
        elif i == fold_step:
            crease_lines[i].color([0.10, 0.55, 0.95])
            hitboxes_a[i].visible(viz.ON)
            hitboxes_b[i].visible(viz.ON)
            hitboxes_a[i].color([1.0, 0.55, 0.1] if drag_started else [0.15, 0.82, 0.35])
            hitboxes_b[i].color([0.15, 0.60, 0.95])
        else:
            crease_lines[i].color([0.78, 0.82, 0.85])
            hitboxes_a[i].visible(viz.OFF)
            hitboxes_b[i].visible(viz.OFF)

def on_mouse_down():
    global drag_started
    if fold_step >= len(hinges):
        return
    picked = viz.pick()
    if picked == hitboxes_a[fold_step]:
        drag_started = True
        update_crease_visuals()

def on_mouse_up():
    global drag_started
    if drag_started:
        drag_started = False
        update_crease_visuals()

def check_crease_drag():
    global drag_started
    if not drag_started or fold_step >= len(hinges):
        return
    picked = viz.pick()
    if picked == hitboxes_b[fold_step]:
        drag_started = False
        test_marker()

vizact.onmousedown(viz.MOUSEBUTTON_LEFT, on_mouse_down)
vizact.onmouseup(viz.MOUSEBUTTON_LEFT, on_mouse_up)

def start_crane_flight():
    # Gotowy żuraw unosi się nad stolikiem i spokojnie macha skrzydłami!
    origami_root.addAction(vizact.moveTo([TABLE_X, 1.18, PAPER_Z], time=1.6))
    flap_left = vizact.sequence([
        vizact.spinTo(euler=[0, 0, 22], speed=55),
        vizact.spinTo(euler=[0, 0, -42], speed=55),
    ], viz.FOREVER)
    flap_right = vizact.sequence([
        vizact.spinTo(euler=[0, 0, -22], speed=55),
        vizact.spinTo(euler=[0, 0, 42], speed=55),
    ], viz.FOREVER)
    left_wing_hinge.addAction(flap_left)
    right_wing_hinge.addAction(flap_right)

def fold_next_step():
    global fold_step, drag_started
    if fold_step < len(hinges):
        drag_started = False
        hinges[fold_step].addAction(vizact.spinTo(euler=target_eulers[fold_step], speed=110))
        fold_step += 1
        update_crease_visuals()
        print('Żuraw origami - krok / Crane step:', fold_step, 'z / of', len(hinges))
        if fold_step == len(hinges):
            vizact.ontimer2(0.8, 0, start_crane_flight)

def reset_origami():
    global fold_step, drag_started
    fold_step = 0
    drag_started = False
    origami_root.clearActions()
    origami_root.setPosition([TABLE_X, PAPER_Y, PAPER_Z])
    origami_root.setEuler([35, 0, 0])
    for h in hinges:
        h.clearActions()
        h.setEuler([0, 0, 0])
    update_crease_visuals()

update_crease_visuals()
home()
# ----------------------------------

# ----- BIOPAC FOOTER / STOPKA BIOPAC -----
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
        marker(1, 'START')

def end():
    global started
    if started is not None:
        started = None
        marker(2, 'END')

def abort():
    global started
    if started is not None:
        started = None
        marker(4, 'ABORT')

def reset():
    if closing:
        return
    abort()
    home()
    reset_origami()
    marker(5, 'RESET')

def test_marker():
    if not closing:
        marker(3, 'TEST')
        fold_next_step()

def update():
    ttl_tick()
    if closing:
        if marker_failed or (ttl_state == 'IDLE' and not ttl_queue):
            viz.quit()
        return
    look()
    buttons.update()
    check_crease_drag()
    if started is not None and time.monotonic() - started >= SESSION_SECONDS:
        end()

buttons = ControllerButtons(display, [
    ('CONTROLLER_A_BUTTON', start),
    ('CONTROLLER_TRIGGER_BUTTON', test_marker),
    ('CONTROLLER_B_BUTTON', end),
])
vizact.onkeydown(viz.KEY_RETURN, start)
vizact.onkeydown(' ', test_marker)
vizact.onkeydown('x', end)
vizact.onkeydown('r', reset)
vizact.onkeydown(viz.KEY_HOME, home)
closing = False

def request_exit():
    global closing
    if closing:
        return
    closing = True
    abort()

def on_exit():
    if not closing:
        abort()
    marker_shutdown()

vizact.onkeydown(viz.KEY_ESCAPE, request_exit)
viz.callback(viz.EXIT_EVENT, on_exit)
vizact.onupdate(0, update)
print('Przeciagnij myszka po kolejnych 5 liniach zurawia origami (zielona -> niebieska strefa) | R: RESET')