# -*- coding: utf-8 -*-
"""XR Living Lab - minimal Vizard 8.3.1 starter / minimalny szablon.
No external assets or BIOPAC required / Bez zewnetrznych zasobow i BIOPAC.
"""
# Shared startup pattern / Wspolny schemat uruchomienia (WorldViz Vizard 8.3.1).
import viz
import vizact
import vizinput
import vizfx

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
import math
import random
import vizinfo

# Widoczny kursor myszy do obslugi panelu ekranowego w trybie Desktop
viz.mouse.setVisible(viz.ON)

# Ciemna atmosfera hali koncertowej
viz.clearcolor([0.02, 0.02, 0.04])
viz.MainView.getHeadLight().disable()

# Delikatne swiatlo bazowe (zeby po wylaczeniu reflektorow scena nie byla calkiem czarna)
ambient_light = viz.addLight()
ambient_light.position(0, 8, 0, 0)
ambient_light.intensity(0.35)
ambient_light.color([0.6, 0.65, 0.8])

scena = vizfx.addChild('Modele/scena.osgb')
scena.setPosition([0, 0, 0])

singer = viz.addAvatar('vcc_female.cfg')
singer.setPosition([-0.57, 0.87, 6.0])
singer.setEuler([180, 0, 0])
singer.setScale([1.0, 1.0, 1.0])
DANCE_STATE = 5
singer.state(DANCE_STATE)
singer.speed(1.0)

def enable_singer_animation(model, target_name='dance', speed=1.0):
    """Wlacza zapetlona animacje w modelu OSGB (domyslnie szuka 'dance')."""
    if not hasattr(model, 'getAnimationNames'):
        print('Model singer nie udostepnia getAnimationNames() - jesli to avatar .cfg, uzyj viz.addAvatar().')
        return None

    anims = model.getAnimationNames()
    print('Dostepne animacje singer:', anims)

    if not anims:
        print('Uwaga: singer.osgb nie ma wbudowanych animacji (pusta lista getAnimationNames).')
        return None

    target_low = target_name.lower()
    # 1. Dokladna nazwa, 2. zawierajaca 'dance', 3. zawierajaca 'danc' (np. 'dancing')
    chosen = next((a for a in anims if a.lower() == target_low), None)
    if chosen is None:
        chosen = next((a for a in anims if target_low in a.lower()), None)
    if chosen is None and target_low == 'dance':
        chosen = next((a for a in anims if 'danc' in a.lower()), None)

    if chosen is None:
        chosen = anims[0]
        print(f"Nie znaleziono animacji '{target_name}', uruchamiam pierwsza dostepna: '{chosen}'")
    else:
        print(f"Uruchamiam animacje singer: '{chosen}'")

    model.setAnimation(chosen)
    model.setAnimationLoopMode(viz.LOOP)
    model.setAnimationSpeed(speed)
    model.setAnimationState(viz.PLAY)
    return chosen

singer_anim = enable_singer_animation(singer, target_name='dance', speed=1.0)
# --- POMOCNICZE LADOWANIE AUDIO ---
def load_loop_audio(filename, volume=1.0):
    try:
        audio = viz.addAudio(filename)
        audio.loop(viz.ON)
        audio.volume(volume)
        audio.play()
        return audio
    except Exception as exc:
        print(f'Audio info ({filename}): brak pliku w folderze projektu ({exc})')
        return None

# --- BODZIEC 3: MUZYKA KONCERTOWA (REGULACJA GLOSNOSCI) ---
music_volume = 0.7
music_audio = load_loop_audio('maroon5.wav', volume=music_volume)

# --- BODZIEC 1: TLUM LUDZI DOOKOLA UZYTKOWNIKA (RUCH + DZWIEK) ---
crowd_enabled = True
crowd_audio = load_loop_audio('tlum.wav', volume=0.65)
crowd_members = []

# Lista Twoich modeli postaci w folderze projektu
CROWD_MODELS = [
    'Modele/publicznosc.osgb'
]

def load_crowd_person(model_path, rng):
    """Wczytuje wlasny model 3D z animacja lub tworzy zastepcza sylwetke."""
    try:
        person = vizfx.addChild(model_path)
        # Dostosuj skale, jesli modele sa za duze lub za male:
        # person.setScale([1.0, 1.0, 1.0])

        anims = person.getAnimationNames()
        has_anim = bool(anims)
        if has_anim:
            person.setAnimation(anims[0])
            person.setAnimationLoopMode(viz.LOOP)
            # Lekko rozne tempo tanca/ruchu dla kazdej osoby
            person.setAnimationSpeed(rng.uniform(0.85, 1.15))
            person.setAnimationState(viz.PLAY)
        return person, has_anim
    except Exception as exc:
        print(f'Brak modelu {model_path}, uzywam sylwetki zastepczej ({exc})')
        fallback = vizshape.addCylinder(height=1.7, radius=0.22)
        fallback.setPosition([0, 0.85, 0])
        return fallback, False

rng = random.Random(42)

for idx in range(26):
    angle_deg = rng.uniform(-145, 145)
    radius = rng.uniform(1.75, 6.2)
    rad = math.radians(angle_deg)
    px = math.sin(rad) * radius
    pz = math.cos(rad) * radius

    if abs(px) < 0.55 and pz < 2.2:
        px += 0.8 if px >= 0 else -0.8

    chosen_model = CROWD_MODELS[idx % len(CROWD_MODELS)]
    person_node, has_anim = load_crowd_person(chosen_model, rng)
    person_node.setPosition([px, 0, pz])

    # Uwaga: niektore modele z Mixamo/Blendera sa zwrocone tylem (+Z zamiast -Z).
    # Jesli stoja tylem do sceny, dodaj + 180 do look_yaw.
    look_yaw = math.degrees(math.atan2(0.0 - px, 9.0 - pz)) + rng.uniform(-18, 18)
    person_node.setEuler([look_yaw, 0, 0])

    crowd_members.append({
        'node': person_node,
        'has_anim': has_anim,
        'base_pos': [px, 0, pz],
        'base_yaw': look_yaw,
        'phase': rng.uniform(0, math.tau),
        'freq': rng.uniform(1.8, 3.1),
        'jump_amp': rng.uniform(0.03, 0.10),
        'sway_amp': rng.uniform(4.0, 10.0),
    })



# --- BODZIEC 2: MOCNE, NIEPRZEWIDYWALNE SWIATLA SCENOWE ---
lights_enabled = True
stage_fixtures = []
strobe_light = viz.addLight()
strobe_light.position(0, 5.0, 7.2, 1)
strobe_light.color([1.0, 1.0, 1.0])
strobe_light.intensity(0.0)

light_colors = [
    [1.0, 0.08, 0.55],  # Neon magenta
    [0.05, 0.85, 1.0],  # Electric cyan
    [1.0, 0.95, 0.9],   # Oslepiajaca biel
    [0.95, 0.15, 0.1],  # Gleboka czerwien
    [0.55, 0.1, 1.0],   # UV fiolet
    [1.0, 0.65, 0.05],  # Bursztyn
]

for i, lx in enumerate([-3.95, -3.21, 3.17, 3.95]):
    pivot = viz.addGroup()
    pivot.setPosition([lx, 3.83, 4.07])

    # Stozek swiatla wolumetrycznego widoczny w przestrzeni 3D
    beam = vizshape.addCone(height=13.0, radius=1.9, parent=pivot)
    beam.setPosition([0, -6.5, 0])
    beam.alpha(0.24)
    beam.blendFunc(viz.GL_SRC_ALPHA, viz.GL_ONE)
    beam.disable(viz.LIGHTING)

    spot = viz.addLight()
    spot.position(lx, 5.1, 7.3, 1)
    spot.spread(38)
    spot.spotexponent(12)

    col = light_colors[i % len(light_colors)]
    beam.color(col)
    spot.color(col)
    spot.intensity(2.8)

    stage_fixtures.append({
        'pivot': pivot,
        'beam': beam,
        'spot': spot,
        'pos': [lx, 5.1, 7.3],
        'next_change': time.monotonic() + random.uniform(0.05, 0.35),
        'target_pitch': random.uniform(35, 75),
        'target_yaw': random.uniform(-35, 35),
        'curr_pitch': 55.0,
        'curr_yaw': 0.0,
        'active': True
    })

next_strobe_time = time.monotonic() + 0.3
strobe_is_on = False

# --- FUNKCJE PRZELACZAJACE BODZCE ---
def set_crowd_enabled(state, send_marker=True):
    global crowd_enabled
    crowd_enabled = bool(state)
    vis = viz.ON if crowd_enabled else viz.OFF
    for member in crowd_members:
        member['node'].visible(vis)
        if member['has_anim']:
            member['node'].setAnimationState(viz.PLAY if crowd_enabled else viz.PAUSE)
    if crowd_audio:
        if crowd_enabled:
            crowd_audio.play()
        else:
            crowd_audio.pause()
    if send_marker:
        marker(10 if crowd_enabled else 11, 'CROWD_ON' if crowd_enabled else 'CROWD_OFF')


def set_lights_enabled(state, send_marker=True):
    global lights_enabled, strobe_is_on
    lights_enabled = bool(state)
    vis = viz.ON if lights_enabled else viz.OFF
    for fix in stage_fixtures:
        fix['beam'].visible(vis)
        if lights_enabled:
            fix['spot'].enable()
        else:
            fix['spot'].disable()
    if not lights_enabled:
        strobe_is_on = False
        strobe_light.intensity(0.0)
        ambient_light.intensity(0.65)
    else:
        ambient_light.intensity(0.25)
    if send_marker:
        marker(20 if lights_enabled else 21, 'LIGHTS_ON' if lights_enabled else 'LIGHTS_OFF')

def set_music_volume(val, send_marker=True):
    global music_volume
    music_volume = max(0.0, min(1.0, float(val)))
    if music_audio:
        music_audio.volume(music_volume)
    if send_marker:
        marker(30, f'MUSIC_VOL_{int(round(music_volume * 100))}')

# --- PANEL EKRANOWY DLA UZYTKOWNIKA ---
ui_panel = vizinfo.InfoPanel('Bodzce koncertowe', align=viz.ALIGN_LEFT_TOP, icon=False)
cb_crowd = ui_panel.addLabelItem('1. Tlum (ruch + dzwiek)', viz.addCheckbox())
cb_crowd.set(viz.ON)

cb_lights = ui_panel.addLabelItem('2. Swiatla scenowe', viz.addCheckbox())
cb_lights.set(viz.ON)

sl_music = ui_panel.addLabelItem('3. Glosnosc muzyki', viz.addSlider())
sl_music.set(music_volume)

def on_ui_button(obj, state):
    if obj is cb_crowd:
        set_crowd_enabled(state == viz.ON)
    elif obj is cb_lights:
        set_lights_enabled(state == viz.ON)

def on_ui_slider(obj, pos):
    if obj is sl_music:
        set_music_volume(pos)

viz.callback(viz.BUTTON_EVENT, on_ui_button)
viz.callback(viz.SLIDER_EVENT, on_ui_slider)


# Skroty klawiszowe zsynchronizowane z panelem (wygodne tez przy testach)
def toggle_crowd_key():
    new_state = not crowd_enabled
    cb_crowd.set(viz.ON if new_state else viz.OFF)
    set_crowd_enabled(new_state)

def toggle_lights_key():
    new_state = not lights_enabled
    cb_lights.set(viz.ON if new_state else viz.OFF)
    set_lights_enabled(new_state)

def change_volume_key(delta):
    new_vol = max(0.0, min(1.0, music_volume + delta))
    sl_music.set(new_vol)
    set_music_volume(new_vol)

vizact.onkeydown('1', toggle_crowd_key)
vizact.onkeydown('2', toggle_lights_key)
vizact.onkeydown('-', change_volume_key, -0.1)
vizact.onkeydown('=', change_volume_key, 0.1)

# --- PETLA ANIMACJI TLUMU I NIEREGULARNYCH SWIATEL ---
def update_concert():
    global next_strobe_time, strobe_is_on
    now = time.monotonic()
    dt = min(viz.getFrameElapsed(), 0.1)

    # 1. Ruch tlumu (bujanie na boki, skakanie, ruch ramion)
    if crowd_enabled:
        for m in crowd_members:
            t = now * m['freq'] + m['phase']
            sway = math.sin(t * 0.5) * m['sway_amp']
            m['node'].setEuler([m['base_yaw'] + sway, 0, 0])

            # Jesli model nie ma wbudowanej animacji, dodaj delikatne podskakiwanie
            if not m['has_anim']:
                bounce = abs(math.sin(t)) * m['jump_amp']
                bx, by, bz = m['base_pos']
                m['node'].setPosition([bx, by + bounce, bz])

    # 2. Nieprzewidywalne, nieregularne swiatla scenowe i blyski stroboskopu
    if lights_enabled:
        if now >= next_strobe_time:
            strobe_is_on = not strobe_is_on
            if strobe_is_on:
                strobe_light.intensity(random.uniform(2.5, 5.0))
                strobe_light.color(random.choice([[1, 1, 1], [0.8, 0.9, 1.0], [1.0, 0.85, 0.95]]))
                # Krotki, ostry blysk (30-90 ms)
                next_strobe_time = now + random.uniform(0.03, 0.09)
            else:
                strobe_light.intensity(0.0)
                # Nieregularna przerwa do kolejnego blysku (0.12 - 1.4 s)
                next_strobe_time = now + random.uniform(0.12, 1.4)

        for fix in stage_fixtures:
            if now >= fix['next_change']:
                fix['next_change'] = now + random.uniform(0.07, 0.55)
                fix['active'] = (random.random() > 0.22)  # Czasem nagly blackout pojedynczej lampy
                fix['target_pitch'] = random.uniform(28, 82)
                fix['target_yaw'] = random.uniform(-45, 45)

                if fix['active']:
                    col = random.choice(light_colors)
                    fix['beam'].color(col)
                    fix['beam'].visible(viz.ON)
                    fix['spot'].color(col)
                    fix['spot'].intensity(random.uniform(1.8, 4.2))
                else:
                    fix['beam'].visible(viz.OFF)
                    fix['spot'].intensity(0.0)

            # Szybkie, skokowe podazanie reflektora za nowym celem
            lerp = min(1.0, dt * 14.0)
            fix['curr_pitch'] += (fix['target_pitch'] - fix['curr_pitch']) * lerp
            fix['curr_yaw'] += (fix['target_yaw'] - fix['curr_yaw']) * lerp
            fix['pivot'].setEuler([fix['curr_yaw'], fix['curr_pitch'], 0])

            # Synchronizacja kierunku swiatla z wiazka wolumetryczna
            rad_y = math.radians(fix['curr_yaw'])
            rad_p = math.radians(fix['curr_pitch'])
            dx = -math.sin(rad_y) * math.sin(rad_p)
            dy = -math.cos(rad_p)
            dz = -math.cos(rad_y) * math.sin(rad_p)
            fix['spot'].direction(dx, dy, dz)

vizact.onupdate(0, update_concert)
print('PANEL / KLAWISZE: 1 = Tlum | 2 = Swiatla | -/= = Glosnosc muzyki')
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
