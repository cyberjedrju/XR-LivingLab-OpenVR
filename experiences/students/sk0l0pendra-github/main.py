# -*- coding: utf-8 -*-
"""XR Living Lab - minimal Vizard 8.3.1 starter / minimalny szablon.
No external assets or BIOPAC required / Bez zewnetrznych zasobow i BIOPAC.
"""
# Shared startup pattern / Wspolny schemat uruchomienia (WorldViz Vizard 8.3.1).
import viz
import vizact
import vizinput

def start_display():
    choice = vizinput.choose('Tryb wyświetlania',
                             ['Monitor', 'Gogle VR (OpenXR)'])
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
                raise RuntimeError('Brak środowiska OpenXR')
            for space in (openxr.REFERENCE_SPACE_STAGE, openxr.REFERENCE_SPACE_LOCAL_FLOOR):
                if client.isReferenceSpaceSupported(space):
                    client.setReferenceSpace(space)
                    break
            else:
                raise RuntimeError('Śledzenie podłogi jest niedostępne')
            hmd = openxr.HMD(window=viz.MainWindow)
            head = hmd.getSensor()
            if head is None:
                raise RuntimeError('Brak czujnika ruchu głowy')
            hmd.setMonoMirror(True)
            viz.mouse.setOverride(viz.ON)
            link = viz.link(head, viz.MainView, offset=[0, 0, 0])
            print('Tryb VR: OpenXR')
            return ('VR', openxr, client, hmd, link)
        except Exception as exc:
            if hmd is not None:
                try:
                    hmd.remove()
                except Exception:
                    pass
            print('Nie udało się uruchomić VR. Przełączam na monitor:', exc)
    viz.mouse.setOverride(viz.ON)
    viz.MainView.setPosition([0,1.55,0])
    print('Tryb monitora')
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
                print('Kontroler niedostępny. Użyj klawiatury:', exc)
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
vr_link = display[4]
# Desktop: arrows rotate view. VR: physical head tracking, no artificial motion.
# Desktop: strzalki obracaja widok. VR: sledzenie glowy, bez sztucznego ruchu.
yaw = pitch = 0.0
camera_x, camera_z = 0.0, 1.0

def look():
    global yaw, pitch, camera_x, camera_z
    if mode != 'DESKTOP':
        return

    dt = min(viz.getFrameElapsed(), .1)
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

def vr_locomotion():
    # Lewy drążek OpenXR: ruch w kierunku, w którym patrzy użytkownik.
    if mode != 'VR':
        return
    try:
        if display[2].getSessionState() != display[1].SESSION_STATE_FOCUSED:
            return
        left = display[1].getLeftHand()
        if left is None:
            return
        axis = left.getInputState(display[1].CONTROLLER_THUMBSTICK_VALUE)
        if axis is None:
            return
        x, y = float(axis[0]), float(axis[1])
        if abs(x) < 0.15 and abs(y) < 0.15:
            return
        import math
        dt = min(viz.getFrameElapsed(), .1)
        speed = 1.8 * dt
        view_yaw = viz.MainView.getEuler()[0]
        angle = math.radians(view_yaw)
        camera_x, camera_z = 0, 0
        # Przesuwamy widok z użyciem offsetu linku OpenXR.
        offset = vr_link.getOffset()
        offset = list(offset)
        offset[0] += (math.sin(angle) * y + math.cos(angle) * x) * speed
        offset[2] += (math.cos(angle) * y - math.sin(angle) * x) * speed
        offset[0] = max(-3.35, min(3.35, offset[0]))
        offset[2] = max(-0.45, min(8.35, offset[2]))
        vr_link.setOffset(offset)
    except Exception as exc:
        if not getattr(vr_locomotion, 'warned', False):
            print('Nie udało się odczytać drążka VR:', exc)
            vr_locomotion.warned = True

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

design_nodes = []
building_design = False

def make_box(size, position, color):
    obj = vizshape.addBox(size=size)
    obj.setPosition(position)
    obj.color(color)
    if building_design:
        design_nodes.append(obj)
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

# ----- KATALOG MATERIALOW -----
# Uzytkownik tworzy pojedyncze deski zamiast wybierac gotowe meble.
import vizinfo

added_items = set()
design_steps = []
selected_board = None
selected_board_index = -1
created_boards = []
building_design = False
board_dimensions = None

MATERIALS = {
    'Dąb': (0.55, 0.32, 0.16),
    'Sosna': (0.78, 0.62, 0.36),
    'Orzech': (0.28, 0.16, 0.10),
}

def read_number(field, label):
    try:
        return float(field.get().replace(',', '.'))
    except (TypeError, ValueError):
        raise ValueError('Niepoprawna wartość: ' + label)

def create_board():
    global selected_board, selected_board_index, building_design, board_dimensions

    selection = material_list.getSelection()
    if selection is None or selection < 0:
        print('Najpierw wybierz materiał.')
        return
    material_name = material_list.getItems()[selection]
    color = MATERIALS[material_name]

    try:
        length = read_number(length_box, 'długość')
        width = read_number(width_box, 'szerokość')
        thickness = read_number(thickness_box, 'grubość')
    except ValueError as exc:
        print(exc)
        return

    if not (0.1 <= length <= 3.0 and 0.05 <= width <= 1.5 and 0.01 <= thickness <= 0.3):
        print('Wymiary poza zakresem. Długość: 0,1–3 m, szerokość: 0,05–1,5 m, grubość: 0,01–0,3 m.')
        return

    building_design = True
    try:
        selected_board = make_box(
            [length, thickness, width],
            [0, thickness / 2.0, 2.5],
            color
        )
    finally:
        building_design = False

    board_dimensions = (length, width, thickness)
    created_boards.append({
        'node': selected_board,
        'material': material_name,
        'dimensions': board_dimensions,
        'scale': 1.0
    })
    selected_board_index = len(created_boards) - 1
    added_items.add('deska_{}'.format(len(created_boards)))
    # Wpisz początkowe współrzędne i obrót nowej deski do pól.
    set_transform_fields([0, thickness / 2.0, 2.5], [0, 0, 0], 1.0)
    update_ratio_label()
    print('Utworzono deskę:', material_name, '| wymiary:', length, 'x', width, 'x', thickness, 'm')
    update_hud()

def select_board(index):
    global selected_board, selected_board_index, board_dimensions
    if not created_boards:
        print('Nie ma jeszcze żadnej deski.')
        return
    selected_board_index = index % len(created_boards)
    data = created_boards[selected_board_index]
    selected_board = data['node']
    board_dimensions = data['dimensions']
    set_transform_fields(
        selected_board.getPosition(),
        selected_board.getEuler(),
        data['scale']
    )
    update_ratio_label()
    print('Wybrano deskę {} z {}: {}'.format(
        selected_board_index + 1, len(created_boards), data['material']
    ))

def previous_board():
    if created_boards:
        select_board(selected_board_index - 1)

def next_board():
    if created_boards:
        select_board(selected_board_index + 1)

def set_transform_fields(position, rotation, scale):
    for field, value in zip(position_fields, position):
        field.message('{:.3f}'.format(value))
    for field, value in zip(rotation_fields, rotation):
        field.message('{:.1f}'.format(value))
    scale_field.message('{:.3f}'.format(scale))

def update_ratio_label():
    if board_dimensions:
        length, width, thickness = board_dimensions
        ratio_label.message(
            'Proporcje dł./szer./gr.: {:.2f} : 1 : {:.2f}'.format(
                length / width, thickness / width
            )
        )
    else:
        ratio_label.message('Proporcje: —')

def apply_transform():
    global selected_board
    if selected_board is None:
        print('Najpierw utwórz deskę.')
        return
    try:
        position = [read_number(f, 'pozycja') for f in position_fields]
        rotation = [read_number(f, 'obrót') for f in rotation_fields]
        scale = read_number(scale_field, 'skala')
    except ValueError as exc:
        print(exc)
        return
    if not (0.05 <= scale <= 10.0):
        print('Skala musi mieścić się w zakresie 0,05–10.')
        return

    selected_board.setPosition(position)
    selected_board.setEuler(rotation)
    # Jednolita skala zachowuje proporcje deski.
    selected_board.setScale([scale, scale, scale])
    if 0 <= selected_board_index < len(created_boards):
        created_boards[selected_board_index]['scale'] = scale
    print('Zastosowano pozycję, obrót i skalę. Proporcje zostały zachowane.')

def move_selected_board(dx=0.0, dz=0.0, dyaw=0.0):
    if selected_board is None:
        return
    position = list(selected_board.getPosition())
    position[0] += dx
    position[2] += dz
    selected_board.setPosition(position)
    euler = list(selected_board.getEuler())
    euler[1] += dyaw
    selected_board.setEuler(euler)
    scale_value = 1.0
    if 0 <= selected_board_index < len(created_boards):
        scale_value = created_boards[selected_board_index]['scale']
    set_transform_fields(position, euler, scale_value)

def current_scale_value():
    try:
        return read_number(scale_field, 'skala')
    except Exception:
        return 1.0

# Panel katalogu i parametrów. Naciśnij C, aby go pokazać lub ukryć.
catalog_panel = vizinfo.InfoPanel(
    '',
    title='Katalog materiałów',
    icon=False,
    key='c',
    fontSize=9
)

material_list = viz.addDropList()
material_list.addItems(list(MATERIALS.keys()))
catalog_panel.addLabelItem('Materiał', material_list)

length_box = viz.addTextbox()
length_box.message('1.20')
catalog_panel.addLabelItem('Długość (m)', length_box)

width_box = viz.addTextbox()
width_box.message('0.18')
catalog_panel.addLabelItem('Szerokość (m)', width_box)

thickness_box = viz.addTextbox()
thickness_box.message('0.05')
catalog_panel.addLabelItem('Grubość (m)', thickness_box)

create_board_button = viz.addButtonLabel('Utwórz deskę')
catalog_panel.addItem(create_board_button)
vizact.onbuttondown(create_board_button, create_board)

catalog_panel.addSeparator(padding=(6, 6))
previous_button = viz.addButtonLabel('Poprzednia deska')
catalog_panel.addItem(previous_button)
vizact.onbuttondown(previous_button, previous_board)
next_button = viz.addButtonLabel('Następna deska')
catalog_panel.addItem(next_button)
vizact.onbuttondown(next_button, next_board)

position_fields = []
for axis in ('X', 'Y', 'Z'):
    field = viz.addTextbox()
    field.message('0.000')
    position_fields.append(field)
    catalog_panel.addLabelItem('Pozycja ' + axis + ' (m)', field)

rotation_fields = []
for axis in ('X', 'Y', 'Z'):
    field = viz.addTextbox()
    field.message('0.0')
    rotation_fields.append(field)
    catalog_panel.addLabelItem('Obrót ' + axis + ' (°)', field)

scale_field = viz.addTextbox()
scale_field.message('1.000')
catalog_panel.addLabelItem('Skala jednolita', scale_field)

ratio_label = viz.addText('Proporcje: —')
catalog_panel.addItem(ratio_label)

apply_button = viz.addButtonLabel('Zastosuj transformację')
catalog_panel.addItem(apply_button)
vizact.onbuttondown(apply_button, apply_transform)
catalog_panel.getPanel().fontSize(9)

print('Katalog materiałów: C = pokaż/ukryj | deskę utworzysz w panelu.')
print('Po utworzeniu deski: wpisz pozycję X/Y/Z, obrót X/Y/Z i skalę, a następnie zastosuj.')

vizact.onkeydown('j', lambda: move_selected_board(dx=-0.1))
vizact.onkeydown('l', lambda: move_selected_board(dx=0.1))
vizact.onkeydown('i', lambda: move_selected_board(dz=0.1))
vizact.onkeydown('k', lambda: move_selected_board(dz=-0.1))
vizact.onkeydown('u', lambda: move_selected_board(dyaw=-5))
vizact.onkeydown('o', lambda: move_selected_board(dyaw=5))

# Start inside the room. The user can turn around and explore the whole 3D space.
if mode == 'DESKTOP':
    home()

print('COMFORT MAKER - STWÓRZ SWOJĄ PRZESTRZEŃ')
print('MONITOR: strzałki = rozglądanie | W A S D = poruszanie się')
print('C = katalog | J/L/I/K = przesuń deskę | U/O = obróć')
print('VR: rozglądaj się ruchem głowy; do poruszania użyj lewego drążka kontrolera.')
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
    print('BŁĄD ZNACZNIKA:', MARKER_MODE, exc)
    if ttl is not None:
        try:
            ttl.write(0, TTL_PORT)
        except Exception as reset_error:
            print('BŁĄD ZEROWANIA TTL:', reset_error)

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
    print('TRYB ZNACZNIKÓW:', MARKER_MODE, '(sprawdź zapis)')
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
            print('Zapis TTL', sent, code, name)
    except Exception as exc:
        marker_error(exc)

def marker(code, name):
    if type(code) is not int or not 1 <= code <= 255:
        raise ValueError('Marker code must be 1..255 / Kod musi byc 1..255')
    print('ZNACZNIK:', time.monotonic(), MARKER_MODE, code, name)
    if MARKER_MODE == 'OFF':
        return
    if marker_failed:
        print('Nie wysłano:', code, name)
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
            print('Dodano do kolejki TTL:', code, name)

def marker_shutdown():
    if MARKER_MODE == 'TTL' and ttl is not None:
        if ttl_state == 'HIGH' or ttl_queue:
            print('Przerwany impuls lub kolejka TTL:', len(ttl_queue))
        ttl_queue.clear()
        try:
            ttl.write(0, TTL_PORT)
        except Exception as exc:
            marker_error(exc)

# ----- FIVE-MINUTE EXPERIENCE FLOW -----
# 0-30 s: introduction; 30-90 s: explore; 90-270 s: build;
# 270-300 s: conclusion. R restarts; ESC safely aborts.
INTRO_SECONDS = 0
EXPLORE_SECONDS = 90
EXERCISE_SECONDS = 180
CONCLUSION_SECONDS = 30

started = None
phase = 'INTRO'
phase_started = None
# Prostokąt instrukcji jest przypięty do widoku i znika po rozpoczęciu.
instruction_panel = vizshape.addBox(size=[1.85, 0.92, 0.035])
instruction_panel.setParent(viz.MainView)
instruction_panel.setPosition([0, 0, 1.8])
instruction_panel.color([0.08, 0.10, 0.13])
instruction_panel.alpha(0.88)

hud = viz.addText(
    'COMFORT MAKER\n\n'
    'WASD - poruszanie się | strzałki - rozglądanie\n'
    'C - otwórz katalog materiałów\n'
    'Wybierz drewno, ustaw wymiary i utwórz deskę.\n'
    'Zmieniaj pozycję, obrót i skalę wybranej deski.\n\n'
    'ENTER / A - rozpocznij',
    parent=viz.SCREEN,
    pos=[0.20, 0.78, 0],
    align=viz.ALIGN_LEFT_TOP
)
hud.setScale([0.52, 0.52, 0.52])
hud.setBackdrop(viz.BACKDROP_RIGHT_BOTTOM)

def update_hud():
    # Instrukcja jest widoczna wyłącznie przed rozpoczęciem doświadczenia.
    if phase == 'INTRO' and started is None:
        hud.visible(viz.ON)
        instruction_panel.visible(viz.ON)
    else:
        hud.visible(viz.OFF)
        instruction_panel.visible(viz.OFF)

def set_phase(new_phase):
    global phase, phase_started
    if phase == new_phase:
        return
    phase = new_phase
    phase_started = time.monotonic()
    print('Etap:', phase)
    update_hud()

def start():
    global started, phase, phase_started
    if not closing and started is None:
        started = time.monotonic()
        phase = 'INTRO'
        phase_started = started
        marker(1, 'START')
        hud.visible(viz.OFF)
        instruction_panel.visible(viz.OFF)
        print('Rozpoczęto doświadczenie')

def end():
    global started
    if started is not None and phase != 'CONCLUSION':
        # Move the elapsed-time clock to the conclusion boundary, even on early end.
        started = time.monotonic() - (INTRO_SECONDS + EXPLORE_SECONDS + EXERCISE_SECONDS)
        marker(2, 'END')
        set_phase('CONCLUSION')
        print('Zakończono ćwiczenie')

def abort():
    global started, phase, phase_started
    if started is not None:
        marker(4, 'ABORT')
        started = None
        phase = 'INTRO'
        phase_started = None
        hud.visible(viz.ON)
        instruction_panel.visible(viz.ON)
        print('Przerwano doświadczenie')

def clear_design():
    global selected_board, selected_board_index, board_dimensions
    for node in list(design_nodes):
        try:
            node.remove()
        except Exception as exc:
            print('Nie udało się usunąć utworzonego obiektu:', exc)
    design_nodes[:] = []
    added_items.clear()
    created_boards[:] = []
    selected_board = None
    selected_board_index = -1
    board_dimensions = None
    update_ratio_label()

def reset():
    global started, phase, phase_started
    if closing:
        return
    if started is not None:
        abort()
    clear_design()
    started = None
    phase = 'INTRO'
    phase_started = None
    home()
    marker(5, 'RESET')
    hud.visible(viz.ON)
    instruction_panel.visible(viz.ON)
    print('Reset: pokój został wyczyszczony')

def test_marker():
    if not closing:
        marker(3, 'TEST')

def update():
    global started
    ttl_tick()
    if closing:
        if marker_failed or (ttl_state == 'IDLE' and not ttl_queue):
            viz.quit()
        return
    look()
    vr_locomotion()
    buttons.update()

    if started is not None:
        elapsed = time.monotonic() - started
        if elapsed < INTRO_SECONDS:
            set_phase('INTRO')
        elif elapsed < INTRO_SECONDS + EXPLORE_SECONDS:
            set_phase('EXPLORE')
        elif elapsed < INTRO_SECONDS + EXPLORE_SECONDS + EXERCISE_SECONDS:
            set_phase('EXERCISE')
        elif phase != 'CONCLUSION':
            end()
        elif phase_started is not None and time.monotonic() - phase_started >= CONCLUSION_SECONDS:
            started = None
            phase_started = None
            update_hud()
            print('Doświadczenie zostało ukończone')
    else:
        # Keep the initial screen visible while waiting to start.
        pass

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
update_hud()
print('ENTER/A: rozpocznij | R: uruchom ponownie | HOME: widok | ESC: przerwij i wyjdź')
