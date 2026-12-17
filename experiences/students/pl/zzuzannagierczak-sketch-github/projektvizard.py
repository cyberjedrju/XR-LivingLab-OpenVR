# -*- coding: utf-8 -*-
"""Geometryczna Rzeka (Dancing Line MBCT) z wbudowana melodia fortepianowa.
Skrypt automatycznie generuje legalny plik audio/dancing_line_piano.wav
i synchronizuje zakrety rzeki z rytmem muzyki.
"""
import math
import os
import random
import struct
import wave
import viz
import vizact
import vizinput
import vizshape


# ==============================================================================
# 1. GENERATOR LEGALNEJ MUZYKI W STYLU DANCING LINE (NEOKLASYCZNE PIANINO)
# ==============================================================================
AUDIO_DIR = 'audio'
AUDIO_PATH = os.path.join(AUDIO_DIR, 'dancing_line_piano.wav')
BEAT_INTERVAL = 0.75  # 80 BPM - spokojne, melodyjne tempo jak w "The Piano"


def ensure_music_file():
    """Generuje czysty, wielowarstwowy plik WAV z pasażami w stylu Dancing Line."""
    if not os.path.exists(AUDIO_DIR):
        os.makedirs(AUDIO_DIR)
    if os.path.exists(AUDIO_PATH):
        return

    sample_rate = 22050
    # Progresja akordów charakterystyczna dla Dancing Line: Am - F - C - G (w Hz)
    # Każdy krok trwa BEAT_INTERVAL (0.75 s), cała pętla = 16 uderzeń (12 s)
    notes_hz = [
        220.00, 261.63, 329.63, 440.00,  # Am (A3, C4, E4, A4)
        174.61, 220.00, 261.63, 349.23,  # F  (F3, A3, C4, F4)
        130.81, 196.00, 261.63, 329.63,  # C  (C3, G3, C4, E4)
        196.00, 246.94, 293.66, 392.00,  # G  (G3, B3, D4, G4)
    ]
    bass_hz = [
        110.00, 110.00, 110.00, 110.00,
        87.31,  87.31,  87.31,  87.31,
        65.41,  65.41,  65.41,  65.41,
        98.00,  98.00,  98.00,  98.00,
    ]

    samples_per_beat = int(sample_rate * BEAT_INTERVAL)
    frames = bytearray()

    for idx, (freq, b_freq) in enumerate(zip(notes_hz, bass_hz)):
        for n in range(samples_per_beat):
            t = n / float(sample_rate)
            # Obwiednia fortepianowa (szybki atak, miękkie wybrzmiewanie)
            env = math.exp(-3.2 * t) * min(1.0, t / 0.015)
            bass_env = math.exp(-1.5 * t) * min(1.0, t / 0.02)

            # Ciepłe brzmienie pianina (ton podstawowy + 2. i 3. harmoniczna)
            melody = (
                0.55 * math.sin(2.0 * math.pi * freq * t)
                + 0.25 * math.sin(2.0 * math.pi * freq * 2.0 * t) * math.exp(-2.0 * t)
                + 0.10 * math.sin(2.0 * math.pi * freq * 3.0 * t) * math.exp(-4.0 * t)
            ) * env

            bass = (
                0.45 * math.sin(2.0 * math.pi * b_freq * t)
                + 0.15 * math.sin(2.0 * math.pi * b_freq * 2.0 * t)
            ) * bass_env

            val = max(-0.95, min(0.95, (melody + bass) * 0.55))
            frames.extend(struct.pack('<h', int(val * 32767)))

    with wave.open(AUDIO_PATH, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(frames)


# ==============================================================================
# 2. INICJALIZACJA EKRANU I OPENXR
# ==============================================================================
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
                raise RuntimeError('No OpenXR runtime')
            for space in (openxr.REFERENCE_SPACE_STAGE, openxr.REFERENCE_SPACE_LOCAL_FLOOR):
                if client.isReferenceSpaceSupported(space):
                    client.setReferenceSpace(space)
                    break
            else:
                raise RuntimeError('Floor tracking unavailable')
            hmd = openxr.HMD(window=viz.MainWindow)
            head = hmd.getSensor()
            if head is None:
                raise RuntimeError('No head sensor')
            hmd.setMonoMirror(True)
            viz.mouse.setOverride(viz.ON)
            link = viz.link(head, viz.MainView)
            return ('VR', openxr, client, hmd, link)
        except Exception as exc:
            if hmd is not None:
                try:
                    hmd.remove()
                except Exception:
                    pass
            print('VR fallback to desktop:', exc)
    viz.mouse.setOverride(viz.ON)
    return ('DESKTOP', None, None, None, None)


class ControllerButtons:
    def __init__(self, display, bindings):
        self.mode, self.xr, self.client, self.hmd, self.link = display
        self.bindings = bindings
        self.previous = None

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
                       for name, _ in self.bindings]
        except Exception:
            self.previous = None
            return
        previous = self.previous
        self.previous = current
        if previous is not None:
            for i, pressed in enumerate(current):
                if pressed and not previous[i]:
                    self.bindings[i][1]()


# ==============================================================================
# 3. SCENA KANCIASTEJ RZEKI ZSYNCHRONIZOWANA Z MUZYKĄ
# ==============================================================================
SESSION_SECONDS = 300.0
LINE_SPEED = 3.2
SEGMENT_LENGTH = LINE_SPEED * BEAT_INTERVAL


def create_box(pos, size, color):
    node = vizshape.addBox(size=size)
    node.setPosition(pos)
    node.color(color)
    node.disable(viz.LIGHTING)
    return node


class GeometricRiverScene:
    def __init__(self):
        viz.clearcolor([0.11, 0.15, 0.23])

        self.platform = create_box([0, 0.0, -1.5], [3.6, 0.12, 2.5], [0.20, 0.24, 0.32])
        self.rail = create_box([0, 0.85, -0.3], [3.6, 0.05, 0.05], [0.42, 0.50, 0.65])
        self.world_root = viz.addGroup()

        curr_x = 0.0
        curr_z = 0.0
        direction = 1
        rng = random.Random(42)

        # Każdy segment odpowiada dokładnie 1 nucie w muzyce (0.75 s)
        for i in range(420):
            # Zakręty wypadają na mocne akcenty muzyczne (co 2 lub 4 nuty)
            if i > 2 and i % rng.choice([2, 4]) == 0:
                direction *= -1
                marker_node = vizshape.addSphere(radius=0.22, slices=10, stacks=10)
                marker_node.setParent(self.world_root)
                marker_node.setPosition([curr_x, 0.22, curr_z])
                marker_node.color([0.98, 0.80, 0.35])
                marker_node.disable(viz.LIGHTING)

            next_x = curr_x + direction * (SEGMENT_LENGTH * 0.707)
            next_z = curr_z + (SEGMENT_LENGTH * 0.707)
            mid_x = (curr_x + next_x) * 0.5
            mid_z = (curr_z + next_z) * 0.5

            seg = vizshape.addBox(size=[1.5, 0.16, SEGMENT_LENGTH + 0.3])
            seg.setParent(self.world_root)
            seg.setPosition([mid_x, -0.2, mid_z])
            seg.setEuler([45 * direction, 0, 0])
            shade = 0.38 + 0.08 * math.sin(i * 0.4)
            seg.color([0.16, shade, 0.66])
            seg.disable(viz.LIGHTING)

            for side in (-1, 1):
                if rng.random() > 0.35:
                    dist = rng.uniform(2.4, 6.0)
                    h = rng.uniform(0.8, 4.2)
                    pillar = vizshape.addBox(size=[rng.uniform(0.6, 1.3), h, rng.uniform(0.6, 1.3)])
                    pillar.setParent(self.world_root)
                    pillar.setPosition([mid_x + side * dist, h * 0.5 - 0.3, mid_z])
                    pillar.color([0.23 + 0.04 * (i % 3), 0.27, 0.38])
                    pillar.disable(viz.LIGHTING)

            curr_x, curr_z = next_x, next_z

        self.cursor = vizshape.addBox(size=[0.38, 0.38, 0.38])
        self.cursor.color([1.0, 0.88, 0.40])
        self.cursor.disable(viz.LIGHTING)

        self.pulse_disc = vizshape.addCylinder(height=0.02, radius=0.65, slices=24)
        self.pulse_disc.color([0.95, 0.78, 0.35])
        self.pulse_disc.alpha(0.55)
        self.pulse_disc.disable(viz.LIGHTING)

        self.reset()

    def switch_direction(self):
        self.cursor_dir *= -1
        self.pulse_flash = 1.0

    def reset(self):
        self.cursor_x = 0.0
        self.cursor_dir = 1
        self.beat_timer = 0.0
        self.scroll_z = 0.0
        self.pulse_flash = 0.0
        self.world_root.setPosition([0, 0, 0])

    def update(self, dt, running):
        if not running:
            return

        self.beat_timer += dt
        if self.beat_timer >= BEAT_INTERVAL:
            self.beat_timer -= BEAT_INTERVAL

        vz = LINE_SPEED * 0.707
        self.scroll_z += vz * dt
        self.cursor_x += self.cursor_dir * vz * dt

        self.world_root.setPosition([-self.cursor_x * 0.65, 0, -self.scroll_z])

        rel_x = self.cursor_x * 0.35
        self.cursor.setPosition([rel_x, 0.16, 3.2])
        self.cursor.setEuler([45 * self.cursor_dir, 0, 0])

        phase = self.beat_timer / BEAT_INTERVAL
        scale = 1.45 - 0.85 * phase
        self.pulse_disc.setPosition([rel_x, 0.01, 3.2])
        self.pulse_disc.setScale([scale, 1.0, scale])

        if self.pulse_flash > 0:
            self.pulse_flash = max(0.0, self.pulse_flash - dt * 3.0)
            self.cursor.color([1.0, 1.0, 0.65 + 0.35 * self.pulse_flash])
        else:
            self.cursor.color([1.0, 0.85, 0.35])


# ==============================================================================
# 4. KONTROLER SESJI I AUDIO
# ==============================================================================
class ExperienceController:
    def __init__(self, scene, music):
        self.scene = scene
        self.music = music
        self.running = True
        self.paused = False
        self.elapsed = 0.0
        self.show_ui = True

        self.board = create_box([0, 2.75, 5.6], [5.2, 1.15, 0.05], [0.09, 0.12, 0.19])
        self.text = viz.addText3D('')
        self.text.alignment(viz.ALIGN_CENTER_CENTER)
        self.text.setPosition([0, 2.85, 5.54])
        self.text.setScale([0.11, 0.11, 0.11])
        self.text.color([0.95, 0.94, 0.89])
        self.text.disable(viz.LIGHTING)

        self.hint = viz.addText3D('SPACJA / Spust: Skret w rytm muzyki   |   P / B: Pauza   |   R: Reset   |   H: Ukryj napisy')
        self.hint.alignment(viz.ALIGN_CENTER_CENTER)
        self.hint.setPosition([0, 2.35, 5.54])
        self.hint.setScale([0.06, 0.06, 0.06])
        self.hint.color([0.68, 0.78, 0.90])
        self.hint.disable(viz.LIGHTING)

        self.last_msg = None
        if self.music:
            self.music.play()
        self.refresh_ui()

    def start(self):
        if not self.running:
            self.running = True
            self.paused = False
            self.elapsed = 0.0
            self.scene.reset()
            if self.music:
                self.music.play()
            self.refresh_ui()

    def pause(self):
        if self.running and self.elapsed < SESSION_SECONDS:
            self.paused = not self.paused
            if self.music:
                if self.paused:
                    self.music.pause()
                else:
                    self.music.play()
            self.refresh_ui()

    def reset(self):
        self.running = True
        self.paused = False
        self.elapsed = 0.0
        self.scene.reset()
        if self.music:
            self.music.stop()
            self.music.play()
        self.refresh_ui()

    def action_turn(self):
        if self.running and not self.paused and self.elapsed < SESSION_SECONDS:
            self.scene.switch_direction()

    def toggle_ui(self):
        self.show_ui = not self.show_ui
        self.board.visible(self.show_ui)
        self.text.visible(self.show_ui)
        self.hint.visible(self.show_ui)

    def refresh_ui(self):
        progress = self.elapsed / SESSION_SECONDS
        if self.paused:
            msg = 'Pauza\nMożesz odpocząć lub przerwać w dowolnej chwili.\nNaciśnij P lub B, aby wrócić do muzyki.'
        elif progress >= 1.0:
            msg = 'Sesja dobiegła końca.\nZauważ, jak uwaga wracała do rytmu po każdym rozproszeniu.\nNaciśnij R, aby zacząć od nowa, lub ESC, aby wyjść.'
        elif progress < 0.12:
            msg = 'Etap 1: Wsłuchaj się w melodię\nObserwuj świetlistą kostkę płynącą w rytm fortepianu.\nNaciśnij SPACJĘ lub spust na zakręcie rzeki.'
        elif progress < 0.45:
            msg = 'Etap 2: Podążanie za jedną linią (MBCT)\nZmieniaj kierunek kostki zgodnie z rytmem muzyki.\nSkup się na dźwięku i ruchu w bieżącej chwili.'
        elif progress < 0.80:
            msg = 'Etap 3: Łagodny powrót uwagi\nJeśli przegapisz zakręt lub pojawią się myśli — to naturalne.\nBez oceniania wróć uwagą do kolejnej nuty.'
        else:
            msg = 'Etap 4: Wyciszenie\nPozwól melodii i geometrycznej rzece płynąć dalej.\nZauważ swój oddech i kontakt stóp z podłożem.'

        if msg != self.last_msg:
            self.text.message(msg)
            self.last_msg = msg

    def update(self, dt):
        if not self.paused:
            self.scene.update(dt, self.running and self.elapsed < SESSION_SECONDS)
            if self.running and self.elapsed < SESSION_SECONDS:
                self.elapsed += dt
                if self.elapsed >= SESSION_SECONDS and self.music:
                    self.music.stop()
        self.refresh_ui()


# ==============================================================================
# 5. URUCHOMIENIE
# ==============================================================================
ensure_music_file()
display = start_display()
mode = display[0]
yaw, pitch = 0.0, 22.0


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
        yaw, pitch = 0.0, 22.0
        viz.MainView.setPosition([0, 3.2, -1.8])
        viz.MainView.setEuler([yaw, pitch, 0])


home()
music_track = viz.addAudio(AUDIO_PATH)
music_track.loop(viz.ON)
music_track.volume(0.65)

scene = GeometricRiverScene()
exp = ExperienceController(scene, music_track)

buttons = ControllerButtons(display, [
    ('CONTROLLER_A_BUTTON', exp.start),
    ('CONTROLLER_TRIGGER_BUTTON', exp.action_turn),
    ('CONTROLLER_B_BUTTON', exp.pause),
])

vizact.onkeydown(viz.KEY_RETURN, exp.start)
vizact.onkeydown(' ', exp.action_turn)
vizact.onkeydown('p', exp.pause)
vizact.onkeydown('r', exp.reset)
vizact.onkeydown('h', exp.toggle_ui)
vizact.onkeydown(viz.KEY_HOME, home)
vizact.onkeydown(viz.KEY_ESCAPE, viz.quit)


def update():
    dt = min(max(viz.getFrameElapsed(), 0.0), 0.1)
    look()
    buttons.update()
    exp.update(dt)


vizact.onupdate(0, update)