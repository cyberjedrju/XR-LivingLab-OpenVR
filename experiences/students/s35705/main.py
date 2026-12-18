# -*- coding: utf-8 -*-
"""XR Living Lab - Wystawa na leśnej polanie (Blisko-daleko / MBCT) - wersja beta (zajęcia 3).
Autor: Mateusz Małolepszy (s35705)
Rok: 2026
Licencja kodu: GPL-3.0
Na podstawie minimalnego szablonu XR Living Lab IP PAN (WorldViz Vizard 8.3.1).
Bez zewnętrznych zasobów (geometria proceduralna). BIOPAC: domyślnie OFF...
"""
import math
import random
import time
from collections import deque

import viz
import vizact
import vizinput
import vizshape


def start_display():
    choice = vizinput.choose(
        'Display mode / Tryb wyswietlania',
        ['Desktop / Monitor', 'VR / Gogle (OpenXR)']
    )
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
            current = [
                bool(right.getInputState(getattr(self.xr, name)))
                for name, callback in self.bindings
            ]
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
MARKER_MODE = 'OFF'      # 'OFF', 'TTL', 'NDT'
TTL_PORT = None          # Verified LPT I/O address
TTL_PULSE_SECONDS = 0.2
TTL_GAP_SECONDS = 0.05
SESSION_SECONDS = 300.0
SEED = 35705

display = start_display()
mode = display[0]
yaw = pitch = 0.0


def look():
    global yaw, pitch
    if mode != 'DESKTOP':
        return
    dt = min(viz.getFrameElapsed(), 0.1)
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
# Wystawa na leśnej polanie - 3 plany głębi (blisko, średnio, daleko)
viz.clearcolor(0.68, 0.78, 0.84)


def flat_ground(half_size, y, color):
    viz.startLayer(viz.TRIANGLES)
    p1 = (-half_size, y, -half_size)
    p2 = (half_size, y, -half_size)
    p3 = (half_size, y, half_size)
    p4 = (-half_size, y, half_size)
    for pt in (p1, p2, p3, p1, p3, p4):
        viz.vertex(pt)
    node = viz.endLayer()
    node.color(color)
    node.disable(viz.LIGHTING)
    node.disable(viz.CULL_FACE)
    return node


def flat_path(half_w, z_start, z_end, y, color):
    viz.startLayer(viz.TRIANGLES)
    p1 = (-half_w, y, z_start)
    p2 = (half_w, y, z_start)
    p3 = (half_w, y, z_end)
    p4 = (-half_w, y, z_end)
    for pt in (p1, p2, p3, p1, p3, p4):
        viz.vertex(pt)
    node = viz.endLayer()
    node.color(color)
    node.disable(viz.LIGHTING)
    node.disable(viz.CULL_FACE)
    return node


def add_small_arrow(pos, scale=1.0, direction='down'):
    # Statyczna mała strzałka: direction='down' wskazuje w dół, 'up' wskazuje w górę
    arrow_group = viz.addGroup()
    arrow_group.setPosition(pos)
    arrow_group.setScale([scale, scale, scale])

    shaft = vizshape.addCylinder(height=0.22, radius=0.025, axis=vizshape.AXIS_Y)
    head = vizshape.addCone(height=0.14, radius=0.075, axis=vizshape.AXIS_Y)

    if direction == 'up':
        shaft.setPosition([0, -0.02, 0])
        head.setPosition([0, 0.14, 0])
        head.setEuler([0, 0, 0])
    else:
        shaft.setPosition([0, 0.14, 0])
        head.setPosition([0, -0.02, 0])
        head.setEuler([0, 0, 180])

    shaft.color([0.96, 0.78, 0.24])
    shaft.disable(viz.LIGHTING)
    shaft.setParent(arrow_group)

    head.color([0.96, 0.78, 0.24])
    head.disable(viz.LIGHTING)
    head.setParent(arrow_group)

    return arrow_group


# Zielone podłoże polany
ground = flat_ground(55.0, -0.02, [0.32, 0.46, 0.29])

# Ścieżka prowadząca wzrok przez trzy plany
path = flat_path(1.3, -2.0, 32.0, 0.005, [0.58, 0.51, 0.41])


def add_tree(x, z, height=5.0):
    trunk_h = height * 0.45
    trunk = vizshape.addCylinder(height=trunk_h, radius=0.16, axis=vizshape.AXIS_Y)
    trunk.setPosition([x, trunk_h * 0.5, z])
    trunk.color([0.33, 0.25, 0.18])
    for i in range(3):
        cone = vizshape.addCone(
            height=height * (0.42 - i * 0.06),
            radius=height * (0.28 - i * 0.05),
            axis=vizshape.AXIS_Y
        )
        cone.setPosition([x, trunk_h + i * (height * 0.18) + 0.6, z])
        cone.color([0.16 + i * 0.03, 0.34 + i * 0.04, 0.22 + i * 0.02])


# Drzewa tworzące naturalną ramę polany
rng = random.Random(SEED)
for side in (-1, 1):
    for i in range(14):
        tx = side * rng.uniform(4.5, 16.5)
        tz = rng.uniform(2.0, 38.0)
        add_tree(tx, tz, height=rng.uniform(4.5, 7.2))

# --- Plan 1: BLISKO (detal faktury/koloru, ~2.8 m) ---
near_plinth = vizshape.addBox(size=[0.7, 0.9, 0.7])
near_plinth.setPosition([-1.15, 0.45, 2.8])
near_plinth.color([0.82, 0.80, 0.75])

near_art = vizshape.addTorus(radius=0.28, tubeRadius=0.07)
near_art.setPosition([-1.15, 1.32, 2.8])
near_art.setEuler([0, 90, 20])
near_art.color([0.82, 0.46, 0.24])

near_label = viz.addText3D('1. BLISKO\nDetal i kształt')
near_label.alignment(viz.ALIGN_CENTER_CENTER)
near_label.setPosition([-1.15, 1.78, 2.8])
near_label.setScale([0.055, 0.055, 0.055])
near_label.color([0.96, 0.95, 0.88])
near_label.disable(viz.LIGHTING)

near_arrow = add_small_arrow([-1.15, 2.05, 2.8], scale=0.85, direction='down')

# --- Plan 2: ŚREDNIO (przesunięte bardziej na prawo, aby nie zasłaniać dalszego planu) ---
mid_plinth = vizshape.addBox(size=[1.35, 1.0, 1.35])
mid_plinth.setPosition([2.65, 0.5, 9.0])
mid_plinth.color([0.80, 0.79, 0.76])

mid_art_1 = vizshape.addBox(size=[0.90, 1.85, 0.22])
mid_art_1.setPosition([2.65, 1.92, 9.0])
mid_art_1.setEuler([22, 0, 0])
mid_art_1.color([0.24, 0.48, 0.62])

mid_art_2 = vizshape.addSphere(radius=0.36)
mid_art_2.setPosition([2.38, 1.82, 8.75])
mid_art_2.color([0.90, 0.78, 0.45])

mid_label = viz.addText3D('2. ŚREDNIO\nForma w przestrzeni')
mid_label.alignment(viz.ALIGN_CENTER_CENTER)
mid_label.setPosition([2.65, 3.02, 9.0])
mid_label.setScale([0.085, 0.085, 0.085])
mid_label.color([0.96, 0.95, 0.88])
mid_label.disable(viz.LIGHTING)

mid_arrow = add_small_arrow([2.65, 3.40, 9.0], scale=1.35, direction='down')

# --- Plan 3: DALEKO (monumentalna rama na tle lasu, ~22 m) ---
far_base = vizshape.addBox(size=[6.2, 0.5, 1.0])
far_base.setPosition([0, 0.25, 22.0])
far_base.color([0.75, 0.74, 0.70])

for side in (-1, 1):
    pillar = vizshape.addBox(size=[0.45, 4.4, 0.45])
    pillar.setPosition([side * 2.5, 2.7, 22.0])
    pillar.color([0.88, 0.85, 0.79])

top_beam = vizshape.addBox(size=[5.45, 0.45, 0.45])
top_beam.setPosition([0, 4.85, 22.0])
top_beam.color([0.88, 0.85, 0.79])

far_sun = vizshape.addSphere(radius=0.85)
far_sun.setPosition([0, 2.75, 22.0])
far_sun.color([0.86, 0.62, 0.28])

far_label = viz.addText3D('3. DALEKO\nCały horyzont')
far_label.alignment(viz.ALIGN_CENTER_CENTER)
far_label.setPosition([0, 5.40, 22.0])
far_label.setScale([0.15, 0.15, 0.15])
far_label.color([0.96, 0.95, 0.88])
far_label.disable(viz.LIGHTING)

# Strzałka od dołu (wskazująca w górę) dobrze widoczna w kadrze
far_arrow = add_small_arrow([0, 1.15, 22.0], scale=2.0, direction='up')

# Tablica 3D prowadząca ćwiczenie - wyżej i dalej, aby nie zasłaniała rzeźb
board_bg = vizshape.addBox(size=[3.50, 0.72, 0.03])
board_bg.setPosition([0, 3.05, 6.2])
board_bg.color([0.12, 0.18, 0.15])
board_bg.disable(viz.LIGHTING)

guide_text = viz.addText3D('')
guide_text.alignment(viz.ALIGN_CENTER_CENTER)
guide_text.setPosition([0, 3.13, 6.17])
guide_text.setScale([0.060, 0.060, 0.060])
guide_text.color([0.96, 0.95, 0.88])
guide_text.disable(viz.LIGHTING)

hint_text = viz.addText3D(
    'ENTER/A: start  |  P: pauza  |  R: reset  |  H: napisy  |  E/B: koniec  |  ESC: wyjscie'
)
hint_text.alignment(viz.ALIGN_CENTER_CENTER)
hint_text.setPosition([0, 2.80, 6.17])
hint_text.setScale([0.040, 0.040, 0.040])
hint_text.color([0.78, 0.86, 0.80])
hint_text.disable(viz.LIGHTING)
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


# ----- LOGIKA 5-MINUTOWEGO ĆWICZENIA (MBCT: Blisko–daleko) -----
STAGES = [
    (
        0.0, 10, 'STAGE_INTRO', 'none',
        'Wprowadzenie (ok. 45 s)\n'
        'Usiądź wygodnie i rozejrzyj się spokojnie po polanie.\n'
        'Nie musisz niczego oceniać ani zmieniać.'
    ),
    (
        45.0, 11, 'STAGE_NEAR', 'near',
        'Plan 1: BLISKO (45 s)\n'
        'Skieruj uwagę na najbliższą rzeźbę po lewej stronie.\n'
        'Zauważ jej kształt, kolor i powolny obrót.'
    ),
    (
        90.0, 12, 'STAGE_MID', 'mid',
        'Plan 2: ŚREDNIO (55 s)\n'
        'Przenieś wzrok nieco dalej, na kompozycję po prawej.\n'
        'Gdy pojawią się myśli, łagodnie wróć do jej formy.'
    ),
    (
        145.0, 13, 'STAGE_FAR', 'far',
        'Plan 3: DALEKO (55 s)\n'
        'Skieruj uwagę na monumentalną ramę i kulę w głębi.\n'
        'Zauważ przestrzeń między Tobą a dalekim planem.'
    ),
    (
        200.0, 14, 'STAGE_WIDE', 'all',
        'Cała polana (55 s)\n'
        'Rozszerz uwagę tak, by objąć wszystkie trzy plany naraz.\n'
        'Pozwól wzrokowi swobodnie przemieszczać się między nimi.'
    ),
    (
        255.0, 15, 'STAGE_CLOSING', 'none',
        'Zakończenie (45 s)\n'
        'Zauważ jeden detal, który najbardziej przyciągnął Twoją uwagę.\n'
        'Zatrzymaj się na chwilę przed wyjściem z doświadczenia.'
    ),
]

started = None
paused = False
elapsed = 0.0
current_stage_idx = -1
show_board = True
last_message = ''
session_finished = False


def set_board_visibility(visible):
    board_bg.visible(visible)
    guide_text.visible(visible)
    hint_text.visible(visible)


def toggle_board():
    global show_board
    show_board = not show_board
    set_board_visibility(show_board)


def update_visual_highlights(active_plan):
    near_arrow.visible(active_plan in ('near', 'all'))
    mid_arrow.visible(active_plan in ('mid', 'all'))
    far_arrow.visible(active_plan in ('far', 'all'))


def format_timer(sec):
    s = max(0, int(sec))
    return f'{s // 60}:{s % 60:02d}'


def set_guide(msg):
    global last_message
    if msg != last_message:
        guide_text.message(msg)
        last_message = msg


def start():
    global started, paused, elapsed, current_stage_idx, session_finished
    if not closing and started is None:
        started = time.monotonic()
        paused = False
        elapsed = 0.0
        current_stage_idx = -1
        session_finished = False
        marker(1, 'START')


def pause():
    global paused
    if closing or started is None or session_finished:
        return
    paused = not paused
    if paused:
        set_guide('Pauza\nMożesz odpocząć lub przerwać w dowolnym momencie.\nNaciśnij P, aby wrócić do ćwiczenia.')
    else:
        idx = max(0, current_stage_idx)
        _, _, _, _, msg = STAGES[idx]
        set_guide(f'[{format_timer(elapsed)} / 5:00]  ' + msg)


def end():
    global started, paused, session_finished
    if started is not None:
        started = None
        paused = False
        session_finished = True
        marker(2, 'END')
        set_guide(
            'Sesja zakończona (5:00).\n'
            'Zauważ otoczenie i kontakt stóp z podłożem.\n'
            'R: nowa sesja  |  ESC: wyjście'
        )
        update_visual_highlights('none')


def abort():
    global started, paused
    if started is not None:
        started = None
        paused = False
        marker(4, 'ABORT')


def reset():
    global elapsed, current_stage_idx, session_finished, paused
    if closing:
        return
    abort()
    elapsed = 0.0
    paused = False
    current_stage_idx = -1
    session_finished = False
    home()
    update_visual_highlights('none')
    set_guide(
        'Wystawa na leśnej polanie  |  Blisko – daleko (MBCT)\n'
        'Ćwiczenie trwa ok. 5 minut. Rozglądaj się strzałkami lub głową.\n'
        'Naciśnij ENTER lub A, aby rozpocząć.'
    )
    marker(5, 'RESET')


def test_marker():
    if not closing:
        marker(3, 'TEST')


def update():
    global elapsed, current_stage_idx
    ttl_tick()
    if closing:
        if marker_failed or (ttl_state == 'IDLE' and not ttl_queue):
            viz.quit()
        return

    dt = min(max(viz.getFrameElapsed(), 0.0), 0.1)
    t = viz.getFrameTime()

    if not paused:
        near_art.setEuler([t * 12.0, 90, 20])
        far_sun.setPosition([0, 2.75 + 0.12 * math.sin(t * 0.6), 22.0])

    look()
    buttons.update()

    if started is not None and not paused:
        elapsed = min(SESSION_SECONDS, elapsed + dt)

        new_idx = 0
        for i, (st_time, _, _, _, _) in enumerate(STAGES):
            if elapsed >= st_time:
                new_idx = i

        if new_idx != current_stage_idx:
            current_stage_idx = new_idx
            _, code, name, _, _ = STAGES[current_stage_idx]
            marker(code, name)

        _, _, _, active_plan, msg = STAGES[current_stage_idx]
        update_visual_highlights(active_plan)
        set_guide(f'[{format_timer(elapsed)} / 5:00]  ' + msg)

        if elapsed >= SESSION_SECONDS:
            end()


update_visual_highlights('none')
set_guide(
    'Wystawa na leśnej polanie  |  Blisko – daleko (MBCT)\n'
    'Ćwiczenie trwa ok. 5 minut. Rozglądaj się strzałkami lub głową.\n'
    'Naciśnij ENTER lub A, aby rozpocząć.'
)

buttons = ControllerButtons(display, [
    ('CONTROLLER_A_BUTTON', start),
    ('CONTROLLER_TRIGGER_BUTTON', test_marker),
    ('CONTROLLER_B_BUTTON', end),
])
vizact.onkeydown(viz.KEY_RETURN, start)
vizact.onkeydown(' ', test_marker)
vizact.onkeydown('p', pause)
vizact.onkeydown('h', toggle_board)
vizact.onkeydown('e', end)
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
print('ENTER/A: START | P: PAUSE | H: text | SPACE/trigger: TEST | E/B: END | R: RESET | HOME: view | ESC: exit')
