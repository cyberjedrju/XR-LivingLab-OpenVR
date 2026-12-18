# -*- coding: utf-8 -*-
"""Nocne Jezioro — Galeria na Wodzie (6 dzieł Hokusaia, dwustronne obrazy, muzyka, timer 5 min).
WorldViz Vizard 8 (Desktop / OpenXR VR).

Sterowanie:
- Strzalki / WASD: Plywanie lodka po jeziorze (w VR: spust kontrolera plynie do przodu)
- Q / E: Rozgladanie sie na boki
- M: Wycisz / wlacz muzyke
- P / Przycisk B: Pauza (wstrzymuje tez muzyke i timer)
- H: Pokaz/ukryj tablice z instrukcjami
- R: Powrot na srodek jeziora i restart timera/muzyki | ESC: Wyjscie
"""
import math
import os
import random
import viz
import vizact
import vizinput
import vizshape


# ==============================================================================
# 1. KONFIGURACJA 6 OBRAZÓW (ŚCIEŻKI WZGLĘDNE + DOPASOWANE PROPORCJE)
# ==============================================================================
IMAGES_DIR = 'obrazy'
AUDIO_DIR = 'audio'
LAKE_WATER_RADIUS = 27.5   # Promień linii brzegowej
BOAT_MAX_RADIUS = 23.2     # Maksymalny zasięg łódki (blokada przed wyjściem na brzeg)
SESSION_DURATION = 280.0   # 4 minuty 40 sekund (20 sekund zapasu na komunikat końcowy)
FADE_OUT_DURATION = 15.0   # Stopniowe wyciszanie muzyki przez ostatnie 15 sekund

PAINTINGS_DATA = [
    {
        'pos': [0, 1.85, 13],
        'yaw': 180,
        'base': os.path.join(IMAGES_DIR, 'obraz1'),
        'size': [5.1, 1.5],  # bardzo szeroka panorama (karpie i żółwie)
        'title': '1. Katsushika Hokusai - Karpie i żółwie',
        'prompt': 'Zatrzymaj łódkę przed tym obrazem.\nZauważ spokojny ruch karpi i żółwi w wodzie - podobnie jak ryby pływające pod Twoją łódką.\nNie musisz niczego oceniać - po prostu patrz.'
    },
    {
        'pos': [12, 1.85, 8],
        'yaw': 125,
        'base': os.path.join(IMAGES_DIR, 'obraz2'),
        'size': [3.5, 2.4],
        'title': '2. Katsushika Hokusai - Irysy',
        'prompt': 'Przesuń wzrok wzdłuż łodyg i płatków irysów.\nZauważ kolory i delikatne linie,\na gdy pojawią się myśli, łagodnie wróć do obserwacji kwiatów.'
    },
    {
        'pos': [13, 1.85, -6],
        'yaw': 65,
        'base': os.path.join(IMAGES_DIR, 'obraz3'),
        'size': [3.55, 2.4],
        'title': '3. Katsushika Hokusai - Mierniczowie (okres Edo)',
        'prompt': 'Przyjrzyj się najpierw postaciom na pierwszym planie,\na potem przenieś uwagę na zatokę, wzgórza i niebo w oddali.'
    },
    {
        'pos': [0, 1.85, -14],
        'yaw': 0,
        'base': os.path.join(IMAGES_DIR, 'obraz4'),
        'size': [3.5, 2.4],
        'title': '4. Katsushika Hokusai - Wielka fala w Kanagawie',
        'prompt': 'Spójrz na kontrast między potężną falą a spokojnym szczytem góry Fudżi w tle.\nNawet gdy wokół dzieje się dużo, w środku możesz zachować stabilny punkt oparcia.'
    },
    {
        'pos': [-13, 1.85, -6],
        'yaw': -65,
        'base': os.path.join(IMAGES_DIR, 'obraz5'),
        'size': [3.55, 2.4],
        'title': '5. Katsushika Hokusai - Łagodny wiatr, czysta pogoda (Czerwona Fudżi)',
        'prompt': 'Pozwól wzrokowi spocząć na spokojnej sylwetce góry i rytmie chmur.\nKażdy oddech może być jak ten łagodny wiatr.'
    },
    {
        'pos': [-12, 1.85, 8],
        'yaw': -125,
        'base': os.path.join(IMAGES_DIR, 'obraz6'),
        'size': [2.55, 2.4],  # niemal kwadratowy autoportret
        'title': '6. Katsushika Hokusai - Autoportret w wieku 83 lat',
        'prompt': 'Spójrz na wyraz twarzy i gest artysty. Jakie emocje w nim widzisz?\nZauważ, że poświęcenie chwili sztuce to troska o własny dobrostan.'
    }
]


# ==============================================================================
# 2. INICJALIZACJA EKRANU, OPENXR I MUZYKI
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
            return ('VR', openxr, client, hmd, head)
        except Exception as exc:
            if hmd is not None:
                try:
                    hmd.remove()
                except Exception:
                    pass
            print('VR fallback to desktop:', exc)
    viz.mouse.setOverride(viz.ON)
    return ('DESKTOP', None, None, None, None)


def start_music():
    """Wyszukuje plik audio/muzyka.wav, audio/muzyka.mp3 lub audio/n72.wav i uruchamia go w pętli."""
    if not os.path.exists(AUDIO_DIR):
        os.makedirs(AUDIO_DIR)

    for filename in ('muzyka.wav', 'muzyka.mp3', 'n72.wav'):
        path = os.path.join(AUDIO_DIR, filename)
        if os.path.exists(path):
            try:
                music = viz.addAudio(path)
                music.loop(viz.ON)
                music.volume(0.45)
                music.play()
                print('Odtwarzam muzyke:', path)
                return music
            except Exception as exc:
                print('Blad ladowania muzyki:', path, exc)
    print('Brak pliku audio/muzyka.wav (lub .mp3 / n72.wav) — scena uruchomi sie bez dzwieku.')
    return None


class ControllerButtons:
    def __init__(self, display, bindings):
        self.mode, self.xr, self.client, self.hmd, self.head = display
        self.bindings = bindings
        self.previous = None

    def is_trigger_held(self):
        if self.mode != 'VR':
            return False
        try:
            right = self.xr.getRightHand()
            if right:
                return bool(right.getInputState(self.xr.CONTROLLER_TRIGGER_BUTTON))
        except Exception:
            pass
        return False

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


def add_box(pos, size, color, parent=None):
    node = vizshape.addBox(size=size)
    if parent is not None:
        node.setParent(parent)
    node.setPosition(pos)
    node.color(color)
    node.disable(viz.LIGHTING)
    return node


def add_cone(pos, radius, height, color, parent=None, slices=10):
    node = vizshape.addCone(radius=radius, height=height, slices=slices)
    if parent is not None:
        node.setParent(parent)
    node.setPosition(pos)
    node.color(color)
    node.disable(viz.LIGHTING)
    return node


# ==============================================================================
# 3. BUDOWA ZWIERZĄT NA BRZEGU (JELENIE I ŁOSIE)
# ==============================================================================
def build_deer_or_moose(pos, yaw, is_moose=False):
    root = viz.addGroup()
    root.setPosition(pos)
    root.setEuler([yaw, 0, 0])

    if is_moose:
        body_col = [0.16, 0.11, 0.08]
        leg_col = [0.22, 0.17, 0.13]
        antler_col = [0.68, 0.62, 0.50]
        body_size = [0.65, 0.72, 1.45]
        leg_h = 0.95
    else:
        body_col = [0.36, 0.22, 0.12]
        leg_col = [0.30, 0.18, 0.10]
        antler_col = [0.76, 0.70, 0.58]
        body_size = [0.46, 0.52, 1.15]
        leg_h = 0.78

    lx = body_size[0] * 0.34
    lz = body_size[2] * 0.36
    for sx in (-lx, lx):
        for sz in (-lz, lz):
            add_box([sx, leg_h * 0.5, sz], [0.11, leg_h, 0.11], leg_col, root)

    body_y = leg_h + body_size[1] * 0.42
    add_box([0, body_y, 0], body_size, body_col, root)

    neck_pivot = viz.addGroup(parent=root)
    neck_pivot.setPosition([0, body_y + body_size[1] * 0.2, body_size[2] * 0.42])

    if is_moose:
        neck = add_box([0, 0.25, 0.22], [0.34, 0.52, 0.42], body_col, neck_pivot)
        neck.setEuler([25, 0, 0])
        add_box([0, 0.42, 0.52], [0.28, 0.28, 0.56], body_col, neck_pivot)
        add_box([0, 0.20, 0.38], [0.08, 0.22, 0.10], body_col, neck_pivot)
        for side in (-1, 1):
            add_box([side * 0.36, 0.68, 0.35], [0.46, 0.08, 0.34], antler_col, neck_pivot)
            add_box([side * 0.54, 0.74, 0.35], [0.14, 0.16, 0.36], antler_col, neck_pivot)
    else:
        neck = add_box([0, 0.32, 0.14], [0.22, 0.58, 0.24], body_col, neck_pivot)
        neck.setEuler([18, 0, 0])
        add_box([0, 0.58, 0.32], [0.20, 0.20, 0.42], body_col, neck_pivot)
        for side in (-1, 1):
            beam = add_box([side * 0.16, 0.88, 0.22], [0.04, 0.52, 0.04], antler_col, neck_pivot)
            beam.setEuler([0, 0, -side * 22])
            add_box([side * 0.24, 0.92, 0.32], [0.03, 0.22, 0.03], antler_col, neck_pivot)
            add_box([side * 0.28, 1.04, 0.18], [0.03, 0.24, 0.03], antler_col, neck_pivot)

    return root, neck_pivot


# ==============================================================================
# 4. SCENA NOCNEGO JEZIORA Z BRZEGAMI, LASEM, ZWIERZĘTAMI I OBRAZAMI
# ==============================================================================
class NightLakeScene:
    def __init__(self):
        if not os.path.exists(IMAGES_DIR):
            os.makedirs(IMAGES_DIR)

        viz.clearcolor([0.02, 0.04, 0.09])
        rng = random.Random(2026)

        # 1. Tafla jeziora
        water = vizshape.addCylinder(height=0.08, radius=LAKE_WATER_RADIUS + 0.5, slices=64)
        water.setPosition([0, -0.04, 0])
        water.color([0.03, 0.09, 0.18])
        water.disable(viz.LIGHTING)

        # 2. Wyraźne, ciągłe brzegi jeziora
        ground = vizshape.addCylinder(height=0.35, radius=75.0, slices=64)
        ground.setPosition([0, -0.19, 0])
        ground.color([0.04, 0.10, 0.06])
        ground.disable(viz.LIGHTING)

        shore_segments = 64
        for i in range(shore_segments):
            ang = (i / float(shore_segments)) * math.tau
            bx = math.cos(ang) * (LAKE_WATER_RADIUS + 1.2)
            bz = math.sin(ang) * (LAKE_WATER_RADIUS + 1.2)
            deg = -math.degrees(ang)

            bank = add_box([bx, 0.18, bz], [4.2, 0.55, 3.8],
                           [0.05 + 0.01 * (i % 3), 0.12 + 0.02 * (i % 2), 0.07])
            bank.setEuler([deg, 0, 0])

            if i % 2 == 0:
                rx = math.cos(ang) * (LAKE_WATER_RADIUS - 0.1)
                rz = math.sin(ang) * (LAKE_WATER_RADIUS - 0.1)
                rock = add_box([rx, 0.08, rz],
                               [rng.uniform(0.7, 1.5), rng.uniform(0.25, 0.55), rng.uniform(0.7, 1.4)],
                               [0.14, 0.16, 0.19])
                rock.setEuler([rng.uniform(0, 360), 0, 0])

            for _ in range(3):
                reed_ang = ang + rng.uniform(-0.04, 0.04)
                reed_r = LAKE_WATER_RADIUS - rng.uniform(0.2, 0.9)
                rx = math.cos(reed_ang) * reed_r
                rz = math.sin(reed_ang) * reed_r
                rh = rng.uniform(0.9, 1.7)
                reed = add_box([rx, rh * 0.45, rz], [0.06, rh, 0.06], [0.08, 0.22, 0.11])
                reed.setEuler([rng.uniform(0, 360), rng.uniform(-6, 6), 0])

        # 3. Drzewa i krzewy na brzegach
        for i in range(95):
            ang = (i / 95.0) * math.tau + rng.uniform(-0.03, 0.03)
            dist = rng.uniform(LAKE_WATER_RADIUS + 2.2, LAKE_WATER_RADIUS + 16.0)
            tx = math.cos(ang) * dist
            tz = math.sin(ang) * dist
            h = rng.uniform(4.2, 8.8)

            add_box([tx, h * 0.22 + 0.2, tz], [0.34, h * 0.45, 0.34], [0.14, 0.09, 0.06])

            if i % 3 == 0:
                foliage_col = [0.04, rng.uniform(0.14, 0.22), 0.08]
                c1 = vizshape.addSphere(radius=h * 0.26, slices=10, stacks=10)
                c1.setPosition([tx, h * 0.62, tz])
                c1.color(foliage_col)
                c1.disable(viz.LIGHTING)
            else:
                pine_col = [0.03, rng.uniform(0.12, 0.20), 0.09]
                for layer in range(3):
                    add_cone([tx, h * (0.42 + layer * 0.18), tz],
                             h * (0.26 - layer * 0.05), h * 0.38, pine_col)

            if rng.random() > 0.35:
                bx = math.cos(ang + 0.02) * (LAKE_WATER_RADIUS + rng.uniform(0.8, 2.5))
                bz = math.sin(ang + 0.02) * (LAKE_WATER_RADIUS + rng.uniform(0.8, 2.5))
                bush = vizshape.addSphere(radius=rng.uniform(0.55, 0.95), slices=8, stacks=8)
                bush.setPosition([bx, 0.45, bz])
                bush.setScale([1.2, 0.75, 1.2])
                bush.color([0.05, rng.uniform(0.18, 0.26), 0.09])
                bush.disable(viz.LIGHTING)

        # 4. Jelenie i łosie na brzegach
        self.animals = []
        animal_spots = [
            (22, True),
            (78, False),
            (142, False),
            (205, True),
            (265, False),
            (325, False),
        ]
        for idx, (deg_pos, is_moose) in enumerate(animal_spots):
            ang = math.radians(deg_pos)
            r = LAKE_WATER_RADIUS + 1.3
            ax = math.cos(ang) * r
            az = math.sin(ang) * r
            facing_yaw = -deg_pos - 65
            _, neck_pivot = build_deer_or_moose([ax, 0.32, az], facing_yaw, is_moose=is_moose)
            self.animals.append((neck_pivot, idx * 1.4))

        # 5. Księżyc i poświata
        moon = vizshape.addSphere(radius=2.6, slices=24, stacks=24)
        moon.setPosition([18, 24, 52])
        moon.color([1.0, 0.98, 0.88])
        moon.disable(viz.LIGHTING)

        halo = vizshape.addSphere(radius=4.5, slices=24, stacks=24)
        halo.setPosition([18, 24, 52.5])
        halo.color([0.45, 0.55, 0.78])
        halo.alpha(0.24)
        halo.disable(viz.LIGHTING)

        reflection = vizshape.addCylinder(height=0.01, radius=2.6, slices=24)
        reflection.setPosition([10, 0.01, 21])
        reflection.color([0.90, 0.90, 0.80])
        reflection.alpha(0.18)
        reflection.disable(viz.LIGHTING)

        # 6. 6 obrazów unoszących się na tafli jeziora (dwustronne, dopasowane proporcje)
        for data in PAINTINGS_DATA:
            w, h = data['size']
            group = viz.addGroup()
            group.setPosition(data['pos'])
            group.setEuler([data['yaw'], 0, 0])

            # Pomost i rama automatycznie dopasowane do szerokości i wysokości obrazu
            add_box([0, -h * 0.5 - 0.62, 0], [w + 0.9, 0.14, 1.5], [0.16, 0.12, 0.08], group)
            add_box([0, 0, 0], [w + 0.3, h + 0.3, 0.12], [0.38, 0.28, 0.16], group)

            # Przód obrazu
            canvas_front = vizshape.addQuad(size=[w, h])
            canvas_front.setParent(group)
            canvas_front.setPosition([0, 0, 0.07])
            canvas_front.setEuler([180, 0, 0])
            canvas_front.disable(viz.LIGHTING)

            # Tył obrazu (ta sama tekstura po drugiej stronie ramy)
            canvas_back = vizshape.addQuad(size=[w, h])
            canvas_back.setParent(group)
            canvas_back.setPosition([0, 0, -0.07])
            canvas_back.setEuler([0, 0, 0])
            canvas_back.disable(viz.LIGHTING)

            found_file = None
            for ext in ('.jpg', '.jpeg', '.png'):
                if os.path.exists(data['base'] + ext):
                    found_file = data['base'] + ext
                    break

            if found_file:
                tex = viz.addTexture(found_file)
                canvas_front.texture(tex)
                canvas_back.texture(tex)
            else:
                canvas_front.color([0.14, 0.24, 0.38])
                canvas_back.color([0.14, 0.24, 0.38])

        # 7. Lilie wodne
        self.lilies = []
        for _ in range(55):
            ang = rng.uniform(0, math.tau)
            dist = rng.uniform(3.2, LAKE_WATER_RADIUS - 1.5)
            lx = math.cos(ang) * dist
            lz = math.sin(ang) * dist
            pad = vizshape.addCylinder(height=0.02, radius=rng.uniform(0.35, 0.65), slices=14)
            pad.setPosition([lx, 0.01, lz])
            pad.color([0.07, 0.26, 0.15])
            pad.disable(viz.LIGHTING)

            if rng.random() > 0.35:
                flower = vizshape.addSphere(radius=0.11, slices=8, stacks=8)
                flower.setParent(pad)
                flower.setPosition([0.05, 0.06, 0.05])
                flower.color(rng.choice([[0.96, 0.75, 0.82], [0.98, 0.96, 0.90]]))
                flower.disable(viz.LIGHTING)

            self.lilies.append((pad, lx, lz, rng.uniform(0, 6.28)))

        # 8. Powolne karpie koi
        self.koi_fish = []
        koi_colors = [
            [0.95, 0.38, 0.15],
            [0.96, 0.92, 0.85],
            [0.95, 0.68, 0.18],
        ]
        for _ in range(14):
            fish_group = viz.addGroup()
            col = rng.choice(koi_colors)
            add_box([0, -0.02, 0], [0.16, 0.08, 0.55], col, fish_group)
            tail = add_box([0, -0.02, -0.35], [0.04, 0.12, 0.22], [0.98, 0.85, 0.75], fish_group)

            cx = rng.uniform(-16, 16)
            cz = rng.uniform(-16, 16)
            radius = rng.uniform(2.5, 5.0)
            speed = rng.uniform(0.08, 0.15) * rng.choice([-1, 1])
            phase = rng.uniform(0, 6.28)
            self.koi_fish.append((fish_group, tail, cx, cz, radius, speed, phase))

        # 9. 45 małych, jasnych i powoli dryfujących świetlików
        self.fireflies = []
        for _ in range(45):
            ff_group = viz.addGroup()
            core = vizshape.addSphere(radius=0.014, slices=6, stacks=6)
            core.setParent(ff_group)
            core.color([1.0, 1.0, 0.85])
            core.disable(viz.LIGHTING)

            aura = vizshape.addSphere(radius=0.042, slices=8, stacks=8)
            aura.setParent(ff_group)
            aura.color([0.92, 1.0, 0.45])
            aura.blendFunc(viz.GL_SRC_ALPHA, viz.GL_ONE)
            aura.disable(viz.LIGHTING)

            fx = rng.uniform(-22, 22)
            fy = rng.uniform(0.45, 3.2)
            fz = rng.uniform(-22, 22)
            self.fireflies.append((ff_group, core, aura, fx, fy, fz,
                                   rng.uniform(0, 6.28), rng.uniform(0.18, 0.36)))

        self.time = 0.0

    def update(self, dt):
        self.time += dt
        t = self.time

        for neck_pivot, ph in self.animals:
            nod = 10.0 * math.sin(t * 0.45 + ph)
            look_side = 14.0 * math.sin(t * 0.28 + ph * 1.3)
            neck_pivot.setEuler([look_side, nod, 0])

        for pad, lx, lz, ph in self.lilies:
            pad.setPosition([lx + 0.03 * math.sin(t * 0.4 + ph),
                             0.01 + 0.004 * math.sin(t * 0.9 + ph),
                             lz + 0.03 * math.cos(t * 0.35 + ph)])

        for fish, tail, cx, cz, rad, spd, ph in self.koi_fish:
            ang = t * spd + ph
            nx = cx + math.cos(ang) * rad
            nz = cz + math.sin(ang) * rad
            fish.setPosition([nx, 0.01, nz])
            heading = math.degrees(math.atan2(-math.sin(ang) * spd, math.cos(ang) * spd))
            fish.setEuler([heading, 0, 0])
            tail.setEuler([12 * math.sin(t * 2.4 + ph), 0, 0])

        for ff_group, core, aura, fx, fy, fz, ph, spd in self.fireflies:
            ff_group.setPosition([
                fx + 0.35 * math.sin(t * spd + ph),
                fy + 0.22 * math.cos(t * spd * 1.1 + ph),
                fz + 0.35 * math.cos(t * spd * 0.8 + ph)
            ])
            pulse = 0.5 + 0.5 * math.sin(t * 1.2 * spd + ph)
            brightness = 0.40 + 0.60 * (pulse ** 2)
            core.alpha(brightness)
            aura.alpha(brightness * 0.85)
            s = 0.85 + 0.35 * pulse
            aura.setScale([s, s, s])


# ==============================================================================
# 5. ŁÓDKA UŻYTKOWNIKA Z BLOKADĄ, MUZYKĄ I TIMEREM 5 MINUT
# ==============================================================================
class BoatController:
    def __init__(self, display, music=None):
        self.mode, self.xr, self.client, self.hmd, self.head = display
        self.music = music
        self.music_muted = False
        self.root = viz.addGroup()

        add_box([0, 0.05, 0.2], [1.35, 0.14, 3.0], [0.26, 0.17, 0.10], self.root)
        add_box([-0.68, 0.24, 0.2], [0.10, 0.28, 3.0], [0.34, 0.22, 0.13], self.root)
        add_box([0.68, 0.24, 0.2], [0.10, 0.28, 3.0], [0.34, 0.22, 0.13], self.root)
        bow = add_box([0, 0.24, 1.75], [0.75, 0.28, 0.45], [0.34, 0.22, 0.13], self.root)
        bow.setEuler([45, 0, 0])

        
              
        self.board = add_box([0, 2.08, 3.4], [2.05, 0.34, 0.04], [0.05, 0.08, 0.16], self.root)
        self.board.alpha(0.55)  
        
        self.text = viz.addText3D('')
        self.text.setParent(self.root)
        self.text.alignment(viz.ALIGN_CENTER_CENTER)
        self.text.setPosition([0, 2.11, 3.36])
        self.text.setScale([0.042, 0.042, 0.042])
        self.text.color([0.95, 0.94, 0.88])
        self.text.disable(viz.LIGHTING)

        self.hint = viz.addText3D('Strzałki / WASD: Płyń   |   Q/E: Rozglądaj   |   M: Muzyka   |   H: Napisy   |   R: Reset')
        self.hint.setParent(self.root)
        self.hint.alignment(viz.ALIGN_CENTER_CENTER)
        self.hint.setPosition([0, 1.97, 3.36])
        self.hint.setScale([0.026, 0.026, 0.026])
        self.hint.color([0.75, 0.85, 0.98])
        self.hint.disable(viz.LIGHTING)



        if self.mode == 'VR' and self.head is not None:
            link = viz.link(self.head, viz.MainView)
            link.postMultLinkable(self.root)

        self.show_ui = True
        self.paused = False
        self.session_time = 0.0
        self.session_ended = False
        self.last_msg = None
        self.reset()

    def reset(self):
        self.x = 0.0
        self.z = 0.0
        self.boat_yaw = 0.0
        self.head_yaw = 0.0
        self.head_pitch = 6.0
        self.session_time = 0.0
        self.session_ended = False
        if self.music is not None and not self.music_muted:
            self.music.volume(0.45)
            self.music.play()
        self.root.setPosition([0, 0, 0])
        self.root.setEuler([0, 0, 0])

    def toggle_ui(self):
        self.show_ui = not self.show_ui
        self.board.visible(self.show_ui)
        self.text.visible(self.show_ui)
        self.hint.visible(self.show_ui)

    def toggle_music(self):
        if self.music is None or self.session_ended:
            return
        self.music_muted = not self.music_muted
        self.music.volume(0.0 if self.music_muted else 0.45)

    def toggle_pause(self):
        self.paused = not self.paused
        if self.music is not None and not self.session_ended:
            if self.paused:
                self.music.pause()
            else:
                self.music.play()

    def update(self, dt, trigger_held):
        if self.paused:
            self.set_message('Pauza\nOdpocznij na spokojnej wodzie.\nNaciśnij P lub B, aby wrócić.')
            return

        # Odliczanie czasu sesji (pauza zatrzymuje też timer)
        if not self.session_ended:
            self.session_time += dt
            remaining = SESSION_DURATION - self.session_time

            # Stopniowe wyciszanie muzyki przez ostatnie 15 sekund
            if self.music is not None and not self.music_muted and remaining <= FADE_OUT_DURATION:
                fade_factor = max(0.0, remaining / FADE_OUT_DURATION)
                self.music.volume(0.45 * fade_factor)

            if self.session_time >= SESSION_DURATION:
                self.session_ended = True
                if self.music is not None:
                    self.music.volume(0.0)
                    self.music.pause()

        forward = (int(viz.key.isDown(viz.KEY_UP) or viz.key.isDown('w'))
                   - int(viz.key.isDown(viz.KEY_DOWN) or viz.key.isDown('s')))
        turn = (int(viz.key.isDown(viz.KEY_RIGHT) or viz.key.isDown('d'))
                - int(viz.key.isDown(viz.KEY_LEFT) or viz.key.isDown('a')))

        if trigger_held:
            forward = 1

        self.boat_yaw += turn * 38.0 * dt
        rad = math.radians(self.boat_yaw)
        speed = 2.6
        next_x = self.x + math.sin(rad) * forward * speed * dt
        next_z = self.z + math.cos(rad) * forward * speed * dt

        dist_from_center = math.hypot(next_x, next_z)
        if dist_from_center > BOAT_MAX_RADIUS:
            scale = BOAT_MAX_RADIUS / dist_from_center
            next_x *= scale
            next_z *= scale

        self.x = next_x
        self.z = next_z

        self.root.setPosition([self.x, 0, self.z])
        self.root.setEuler([self.boat_yaw, 0, 0])

        if self.mode == 'DESKTOP':
            look_turn = int(viz.key.isDown('e')) - int(viz.key.isDown('q'))
            self.head_yaw += look_turn * 55.0 * dt
            viz.MainView.setPosition([self.x, 1.35, self.z])
            viz.MainView.setEuler([self.boat_yaw + self.head_yaw, self.head_pitch, 0])

        nearest = None
        nearest_dist = 999.0
        for data in PAINTINGS_DATA:
            px, _, pz = data['pos']
            d = math.hypot(self.x - px, self.z - pz)
            if d < nearest_dist:
                nearest_dist = d
                nearest = data

        if self.session_ended:
            msg = (
                'Twoja 5-minutowa chwila na jeziorze dobiegła końca.\n'
                'Weź jeszcze jeden spokojny oddech i zauważ, jak się teraz czujesz.\n'
                'Naciśnij ESC, aby wyjść, lub R, aby zacząć od nowa.'
            )
        elif nearest is not None and nearest_dist < 7.5:
            msg = f"{nearest['title']}\n{nearest['prompt']}"
        elif dist_from_center >= BOAT_MAX_RADIUS - 0.3:
            msg = (
                'Dotarłeś do zarośniętego brzegu jeziora.\n'
                'Możesz przyjrzeć się drzewom, trzcinom oraz jeleniom i łosiom na polanie,\n'
                'a potem zawrócić w stronę obrazów.'
            )
        else:
            msg = (
                'Nocne Jezioro - Galeria na Wodzie (6 dzieł Hokusaia)\n'
                'Płyń powoli strzałkami (lub WASD) w stronę obrazów lub zalesionych brzegów.\n'
                'Obserwuj świetliki, lilie wodne, karpie koi oraz zwierzęta nad wodą.'
            )
        self.set_message(msg)

    def set_message(self, msg):
        if msg != self.last_msg:
            self.text.message(msg)
            self.last_msg = msg


# ==============================================================================
# 6. URUCHOMIENIE
# ==============================================================================
display = start_display()
music = start_music()
lake = NightLakeScene()
boat = BoatController(display, music=music)

buttons = ControllerButtons(display, [
    ('CONTROLLER_B_BUTTON', boat.toggle_pause),
])

vizact.onkeydown('p', boat.toggle_pause)
vizact.onkeydown('m', boat.toggle_music)
vizact.onkeydown('r', boat.reset)
vizact.onkeydown('h', boat.toggle_ui)
vizact.onkeydown(viz.KEY_ESCAPE, viz.quit)


def update():
    dt = min(max(viz.getFrameElapsed(), 0.0), 0.1)
    if not boat.paused:
        lake.update(dt)
    buttons.update()
    boat.update(dt, buttons.is_trigger_held())


vizact.onupdate(0, update)
