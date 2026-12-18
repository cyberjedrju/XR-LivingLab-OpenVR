# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 technopol99
#
# Tytuł / Title: Próg i punkt światła / Threshold and Point of Light
# Licencja / License: MIT (zobacz pl/LICENCJE_ZASOBOW.md oraz en/ASSETS_LICENSE.md)
# Oryginał / Original: https://github.com/technopol99/XR-LivingLab-OpenVR/tree/main/experiences/students/pl/technopol99>
# Repozytorium bazowe / Base repository: https://github.com/gpVRLABippas/XR-LivingLab-OpenVR
#
# UWAGA / NOTE: Wersja przygotowana pod WorldViz Vizard 8.3.1 (Windows).
# Brak ścieżek bezwzględnych i zewnętrznych plików zasobów (100% geometrii proceduralnej).
# Logi markerów sesji zapisywane są lokalnie w katalogu local_logs/ (ignorowanym przez Git).
# Status testu w Vizardzie 8.3.1: NIE TESTOWANO (oczekuje na uruchomienie na Windows).

import csv
import datetime
import os
import random

import viz
import vizact
import vizshape

# --- USTAWIENIA SCENY I CZASU (łącznie 300 s = 5 min 00 s) ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, 'local_logs')

PHASE_SCHEDULE = [
    {
        'id': 'PHASE_0_INTRO',
        'name': 'Wprowadzenie i uziemienie',
        'duration': 20,
        'mode': 'day',
        'prompt': 'Rozejrzyj się spokojnie po polu i drzwiach na horyzoncie.\nOddychaj naturalnie.',
    },
    {
        'id': 'PHASE_1_DAY_OVERLOAD',
        'name': 'Dzień — wielość bodźców',
        'duration': 60,
        'mode': 'day',
        'prompt': 'Widać wiele obiektów naraz. Możesz nacisnąć E, by zebrać najbliższy,\nlub po prostu zauważać wrażenie rozproszenia uwagi.',
    },
    {
        'id': 'PHASE_2_NIGHT_FOCUS',
        'name': 'Noc — skupienie na jednym punkcie',
        'duration': 140,
        'mode': 'night',
        'prompt': 'Światło wyodrębnia tylko jeden obiekt w trawie.\nSkup uwagę na nim; gdy będziesz gotowa/gotowy, naciśnij E.',
    },
    {
        'id': 'PHASE_3_DAY_PERSPECTIVE',
        'name': 'Powrót do dnia — szersza perspektywa',
        'duration': 50,
        'mode': 'day',
        'prompt': 'Wraca pełny horyzont. Zauważ różnicę między zawężoną uwagą\na szerokim obrazem całej przestrzeni.',
    },
    {
        'id': 'PHASE_4_REFLECTION',
        'name': 'Domknięcie przy progu',
        'duration': 30,
        'mode': 'day',
        'prompt': 'Spójrz na drzwi pośrodku pola. Zostań chwilę w ciszy,\nzanim sesja dobiegnie końca.',
    },
]

TOTAL_DURATION_S = sum(p['duration'] for p in PHASE_SCHEDULE)
TOTAL_ITEMS = 18

# --- STAN SESJI ---
session_state = 'IDLE'  # 'IDLE' | 'RUNNING' | 'ABORTED' | 'FINISHED'
elapsed_s = 0
current_phase_idx = 0
is_night = False
current_focus_idx = 0
collected_count = 0
log_file_path = None
random.seed(42)

# --- ZAPIS MARKERÓW (wyłącznie lokalnie, bez danych uczestników) ---
def init_log_file():
    global log_file_path
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        log_file_path = os.path.join(LOG_DIR, f'session_markers_{stamp}.csv')
        with open(log_file_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['timestamp_iso', 'elapsed_s', 'phase', 'event', 'detail'])
    except OSError:
        log_file_path = None


def log_marker(event, detail=''):
    if not log_file_path:
        return
    phase_id = PHASE_SCHEDULE[current_phase_idx]['id'] if session_state == 'RUNNING' else session_state
    ts = datetime.datetime.now().isoformat(timespec='seconds')
    try:
        with open(log_file_path, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([ts, elapsed_s, phase_id, event, detail])
    except OSError:
        pass


# --- INICJALIZACJA VIZARDA ---
viz.go()
viz.mouse.setVisible(True)

START_POS = [0.0, 1.7, -4.5]
START_LOOK = [0.0, 1.1, 8.0]
viz.MainView.setPosition(START_POS)
viz.MainView.lookAt(START_LOOK)

# --- ŚRODOWISKO LIMINALNE (100% prymitywy wbudowane) ---
ground = vizshape.addPlane(size=(200, 200), axis=vizshape.AXIS_Y)
ground.setPosition([0, 0, 0])

# Prosta rama i skrzydło drzwi na środku bezkresnego pola
door_group = viz.addGroup()
door_panel = vizshape.addBox(size=(1.1, 2.2, 0.08))
door_panel.setParent(door_group)
door_panel.setPosition([0, 1.1, 8.0])

frame_left = vizshape.addBox(size=(0.12, 2.35, 0.14))
frame_left.setParent(door_group)
frame_left.setPosition([-0.61, 1.175, 8.0])

frame_right = vizshape.addBox(size=(0.12, 2.35, 0.14))
frame_right.setParent(door_group)
frame_right.setPosition([0.61, 1.175, 8.0])

frame_top = vizshape.addBox(size=(1.34, 0.14, 0.14))
frame_top.setParent(door_group)
frame_top.setPosition([0, 2.32, 8.0])

# Drobne proceduralne kępki "trawy" dla wrażenia głębi pola
tufts = []
for _ in range(28):
    tx = random.uniform(-8.5, 8.5)
    tz = random.uniform(-2.0, 7.5)
    th = random.uniform(0.18, 0.42)
    tuft = vizshape.addBox(size=(0.05, th, 0.05))
    tuft.setPosition([tx, th * 0.5, tz])
    tufts.append(tuft)

# --- ŚWIATŁA ---
viz.MainView.getHeadLight().disable()

sun_light = viz.addLight()
sun_light.position(10, 20, -10, 0)
sun_light.intensity(1.3)
sun_light.color(1.0, 0.98, 0.92)

spot_light = viz.addLight()
spot_light.position(0, 2.8, -1.0, 1)
spot_light.direction(0, -1, 0.25)
spot_light.spread(26)
spot_light.spotexponent(14)
spot_light.intensity(2.8)
spot_light.color(1.0, 0.95, 0.70)
spot_light.disable()

# --- OBIEKTY DO ZBIERANIA ---
items = []
for _ in range(TOTAL_ITEMS):
    ix = random.uniform(-5.5, 5.5)
    iz = random.uniform(-1.2, 6.2)
    node = vizshape.addSphere(radius=0.14, slices=16, stacks=16)
    node.setPosition([ix, 0.14, iz])
    node.color([0.94, 0.84, 0.45])
    items.append({'node': node, 'collected': False})

# --- WARSTWA TEKSTOWA HUD ---
hud_status = viz.addText('', parent=viz.SCREEN)
hud_status.setPosition([0.03, 0.94])
hud_status.fontSize(15)
hud_status.alignment(viz.ALIGN_LEFT_TOP)

hud_prompt = viz.addText('', parent=viz.SCREEN)
hud_prompt.setPosition([0.03, 0.19])
hud_prompt.fontSize(16)
hud_prompt.alignment(viz.ALIGN_LEFT_TOP)

hud_controls = viz.addText(
    'S: start sesji | Spacja: przełącz Dzień/Noc | E: zbierz obiekt | R: restart | X: przerwij | Esc: wyjście',
    parent=viz.SCREEN,
)
hud_controls.setPosition([0.03, 0.05])
hud_controls.fontSize(12)
hud_controls.alignment(viz.ALIGN_LEFT_TOP)


def format_time(sec):
    m = sec // 60
    s = sec % 60
    return f'{m:02d}:{s:02d}'


def get_uncollected_indices():
    return [i for i, item in enumerate(items) if not item['collected']]


def update_night_focus():
    global current_focus_idx
    uncollected = get_uncollected_indices()
    if not uncollected:
        spot_light.disable()
        for item in items:
            item['node'].visible(False)
        return

    if is_night:
        if current_focus_idx not in uncollected:
            current_focus_idx = uncollected[0]
        for idx, item in enumerate(items):
            item['node'].visible(idx == current_focus_idx)
        pos = items[current_focus_idx]['node'].getPosition()
        spot_light.enable()
        spot_light.position(pos[0], 2.8, pos[2] - 0.6, 1)
        spot_light.direction(0, -1, 0.25)
    else:
        for item in items:
            item['node'].visible(not item['collected'])
        spot_light.disable()


def apply_visual_mode():
    if is_night:
        viz.clearcolor(0.02, 0.02, 0.03)
        viz.fogcolor(0.02, 0.02, 0.03)
        viz.fog(1.5, 9.0)
        sun_light.disable()
        ground.color([0.16, 0.20, 0.10])
        door_panel.color([0.08, 0.08, 0.10])
        for f in (frame_left, frame_right, frame_top):
            f.color([0.06, 0.06, 0.07])
        for t in tufts:
            t.color([0.18, 0.22, 0.10])
        text_color = [0.95, 0.94, 0.86]
    else:
        viz.clearcolor(0.74, 0.81, 0.86)
        viz.fogcolor(0.74, 0.81, 0.86)
        viz.fog(12.0, 55.0)
        sun_light.enable()
        ground.color([0.34, 0.45, 0.25])
        door_panel.color([0.90, 0.88, 0.82])
        for f in (frame_left, frame_right, frame_top):
            f.color([0.76, 0.74, 0.69])
        for t in tufts:
            t.color([0.28, 0.39, 0.20])
        text_color = [0.10, 0.12, 0.10]

    for hud in (hud_status, hud_prompt, hud_controls):
        hud.color(text_color)

    update_night_focus()
    update_hud()


def update_hud():
    mode_label = 'NOC (skupienie na jednym)' if is_night else 'DZIEŃ (wielość bodźców)'
    timer_str = f'{format_time(elapsed_s)} / {format_time(TOTAL_DURATION_S)}'
    hud_status.message(
        f'Stan: {session_state} | Czas: {timer_str} | Tryb: {mode_label} | Zebrane: {collected_count}/{TOTAL_ITEMS}'
    )

    if session_state == 'IDLE':
        hud_prompt.message('Próg i punkt światła (sesja ~5 min).\nNaciśnij S, aby rozpocząć ćwiczenie.')
    elif session_state == 'RUNNING':
        phase = PHASE_SCHEDULE[current_phase_idx]
        if collected_count >= TOTAL_ITEMS:
            hud_prompt.message(f'{phase["name"]}\nWszystkie obiekty zebrane — obserwuj spokojnie przestrzeń.')
        else:
            hud_prompt.message(f'{phase["name"]}\n{phase["prompt"]}')
    elif session_state == 'ABORTED':
        hud_prompt.message('Sesja przerwana.\nNaciśnij R, aby rozpocząć ponownie, lub Esc, aby wyjść.')
    elif session_state == 'FINISHED':
        hud_prompt.message('Sesja zakończona (05:00). Dziękujemy za udział.\nNaciśnij R, aby powtórzyć, lub Esc, aby wyjść.')


def get_phase_index_for_time(sec):
    acc = 0
    for idx, p in enumerate(PHASE_SCHEDULE):
        acc += p['duration']
        if sec < acc:
            return idx
    return len(PHASE_SCHEDULE) - 1


def reset_scene_state():
    global elapsed_s, current_phase_idx, is_night, current_focus_idx, collected_count
    elapsed_s = 0
    current_phase_idx = 0
    collected_count = 0
    current_focus_idx = 0
    is_night = PHASE_SCHEDULE[0]['mode'] == 'night'
    for item in items:
        item['collected'] = False
        item['node'].visible(True)
    viz.MainView.setPosition(START_POS)
    viz.MainView.lookAt(START_LOOK)


def start_session():
    global session_state
    if session_state == 'RUNNING':
        return
    init_log_file()
    reset_scene_state()
    session_state = 'RUNNING'
    log_marker('SESSION_START', f'total_duration_s={TOTAL_DURATION_S}')
    log_marker(PHASE_SCHEDULE[0]['id'], PHASE_SCHEDULE[0]['name'])
    apply_visual_mode()


def restart_session():
    global session_state
    if session_state != 'IDLE':
        log_marker('SESSION_RESTART', 'manual_restart')
    init_log_file()
    reset_scene_state()
    session_state = 'RUNNING'
    log_marker('SESSION_START', 'restart=true')
    log_marker(PHASE_SCHEDULE[0]['id'], PHASE_SCHEDULE[0]['name'])
    apply_visual_mode()


def abort_session():
    global session_state
    if session_state != 'RUNNING':
        return
    log_marker('SESSION_ABORT', f'collected={collected_count}')
    session_state = 'ABORTED'
    update_hud()


def toggle_mode():
    global is_night
    if session_state != 'RUNNING':
        return
    is_night = not is_night
    log_marker('MODE_TOGGLE_NIGHT' if is_night else 'MODE_TOGGLE_DAY', 'manual')
    apply_visual_mode()


def collect_item():
    global collected_count, current_focus_idx
    if session_state != 'RUNNING':
        return
    uncollected = get_uncollected_indices()
    if not uncollected:
        return

    if is_night:
        target_idx = current_focus_idx if current_focus_idx in uncollected else uncollected[0]
    else:
        view_pos = viz.MainView.getPosition()
        target_idx = min(
            uncollected,
            key=lambda i: (items[i]['node'].getPosition()[0] - view_pos[0]) ** 2
            + (items[i]['node'].getPosition()[2] - view_pos[2]) ** 2,
        )

    items[target_idx]['collected'] = True
    items[target_idx]['node'].visible(False)
    collected_count += 1
    mode_tag = 'night' if is_night else 'day'
    log_marker('ITEM_COLLECTED', f'index={target_idx};mode={mode_tag};total={collected_count}')

    remaining = get_uncollected_indices()
    if remaining:
        current_focus_idx = remaining[0]
    update_night_focus()
    update_hud()


def on_timer_tick():
    global elapsed_s, current_phase_idx, is_night, session_state
    if session_state != 'RUNNING':
        return

    elapsed_s += 1
    if elapsed_s >= TOTAL_DURATION_S:
        elapsed_s = TOTAL_DURATION_S
        log_marker('SESSION_END', f'collected={collected_count}')
        session_state = 'FINISHED'
        update_hud()
        return

    new_phase_idx = get_phase_index_for_time(elapsed_s)
    if new_phase_idx != current_phase_idx:
        current_phase_idx = new_phase_idx
        phase = PHASE_SCHEDULE[current_phase_idx]
        is_night = phase['mode'] == 'night'
        log_marker(phase['id'], phase['name'])
        apply_visual_mode()
    else:
        update_hud()


# --- START ---
apply_visual_mode()
vizact.ontimer(1.0, on_timer_tick)
vizact.onkeydown('s', start_session)
vizact.onkeydown(' ', toggle_mode)
vizact.onkeydown('e', collect_item)
vizact.onkeydown('r', restart_session)
vizact.onkeydown('x', abort_session)
