# -*- coding: utf-8 -*-
import math, os, random, viz, vizact, vizinput, vizshape

SEED = 4207
EYE_HEIGHT = 1.55
STAR_COUNT = 1400

SKYBOX_FILE = '8k_stars_milky_way.jpg'
EARTH_TEX_FILE = '8k_earth_daymap.jpg'
EARTH_CLOUDS_FILE = '8k_earth_clouds.jpg'
AMBIENT_AUDIO_FILE = 'jano_music.wav'
VOICEOVER_AUDIO_FILE = 'lektor.wav'

def start_display():
    choice = vizinput.choose('Display mode / Tryb wyswietlania', ['Desktop / Monitor', 'VR / Gogle (OpenXR)'])
    viz.setMultiSample(4)
    viz.go()
    hmd = None
    if choice == 1:
        try:
            import openxr
            openxr.config.AssignDefaultInputActions = True
            client = openxr.getClient()
            if client is None:
                raise RuntimeError('Brak runtime OpenXR')
            for space in (openxr.REFERENCE_SPACE_STAGE, openxr.REFERENCE_SPACE_LOCAL_FLOOR):
                if client.isReferenceSpaceSupported(space):
                    client.setReferenceSpace(space)
                    break
            else:
                raise RuntimeError('Brak sledzenia podlogi')
            hmd = openxr.HMD(window=viz.MainWindow)
            head = hmd.getSensor()
            if head is None:
                raise RuntimeError('Brak sensora glowy')
            hmd.setMonoMirror(True)
            viz.mouse.setOverride(viz.ON)
            link = viz.link(head, viz.MainView)
            return ('VR', openxr, client, hmd, link)
        except Exception as exc:
            if hmd is not None:
                try: hmd.remove()
                except Exception: pass
            print('Tryb Desktop:', exc)
    viz.mouse.setOverride(viz.ON)
    viz.MainView.setPosition([0, EYE_HEIGHT, 0])
    return ('DESKTOP', None, None, None, None)

class HardwareRig:
    def __init__(self):
        self.yaw, self.pitch = 0.0, -4.0
        self.display = start_display()
        self.mode = self.display[0]
        self.last_mouse = None
        self.home()

    def home(self):
        if self.mode == 'DESKTOP':
            self.yaw, self.pitch = 0.0, -4.0
            viz.MainView.setPosition([0, EYE_HEIGHT, 0])
            viz.MainView.setEuler([self.yaw, self.pitch, 0])

    def update(self, dt):
        if self.mode != 'DESKTOP':
            return
        right = int(viz.key.isDown(viz.KEY_RIGHT) or viz.key.isDown('d'))
        left = int(viz.key.isDown(viz.KEY_LEFT) or viz.key.isDown('a'))
        down = int(viz.key.isDown(viz.KEY_DOWN) or viz.key.isDown('s'))
        up = int(viz.key.isDown(viz.KEY_UP) or viz.key.isDown('w'))

        self.yaw += 55.0 * dt * (right - left)
        self.pitch += 40.0 * dt * (down - up)

        if viz.mouse.getState() & viz.MOUSEBUTTON_LEFT:
            pos = viz.mouse.getPosition()
            if self.last_mouse is not None:
                self.yaw += (pos[0] - self.last_mouse[0]) * 180.0
                self.pitch -= (pos[1] - self.last_mouse[1]) * 120.0
            self.last_mouse = pos
        else:
            self.last_mouse = None

        self.pitch = max(-75.0, min(80.0, self.pitch))
        viz.MainView.setEuler([self.yaw, self.pitch, 0])

class SpaceshipDeckScene:
    def __init__(self):
        self.rng = random.Random(SEED)
        self.time = 0.0
        self.crystal_flash = 0.0
        self.script_dir = os.path.dirname(os.path.abspath(__file__))
        viz.clearcolor([0.015, 0.02, 0.045])
        viz.MainView.getHeadLight().disable()

        self._setup_lights()
        self._build_skybox()
        self._build_cockpit_360()
        self._build_near_interior()
        self._build_cosmos()
        self._build_thought_orbs()
        self._setup_audio()

    def _setup_lights(self):
        sun_light = viz.addLight()
        sun_light.position(0, 6, 46, 1)
        sun_light.color([1.0, 0.85, 0.65])
        sun_light.intensity(2.1)

        cabin_light = viz.addLight()
        cabin_light.position(0, 2.8, 0.2, 1)
        cabin_light.color([0.35, 0.85, 1.0])
        cabin_light.intensity(1.0)

        earth_shine = viz.addLight()
        earth_shine.position(0, -10, 20, 1)
        earth_shine.color([0.30, 0.60, 1.0])
        earth_shine.intensity(0.9)

    def _build_skybox(self):
        self.sky_dome = None
        sky_path = os.path.join(self.script_dir, SKYBOX_FILE)
        if os.path.isfile(sky_path):
            try:
                sky_tex = viz.addTexture(sky_path)
                sky_tex.wrap(viz.WRAP_S, viz.REPEAT)
                sky_tex.wrap(viz.WRAP_T, viz.CLAMP_TO_EDGE)
                self.sky_dome = vizshape.addSphere(radius=220.0, slices=64, stacks=48, flipFaces=True)
                self.sky_dome.texture(sky_tex)
                self.sky_dome.disable(viz.LIGHTING)
                self.sky_dome.setEuler([25, 12, -18])
            except Exception as exc:
                print('Blad ladowania skyboxa:', exc)

    def _build_cockpit_360(self):
        floor = vizshape.addCylinder(height=0.12, radius=3.4, slices=48)
        floor.setPosition([0, -0.06, 0])
        floor.color([0.06, 0.08, 0.12])

        grid = vizshape.addGrid(size=[6.4, 6.4], step=0.8)
        grid.setPosition([0, 0.005, 0])
        grid.color([0.18, 0.35, 0.48])
        grid.alpha(0.30)
        grid.disable(viz.LIGHTING)

        # Szyba kopuly + subtelna siatka ochronna (refleks struktury szkla)
        dome = vizshape.addSphere(radius=3.35, slices=48, stacks=32)
        dome.setPosition([0, 0.3, 0])
        dome.color([0.25, 0.65, 0.85])
        dome.alpha(0.10)
        dome.disable(viz.LIGHTING)
        dome.disable(viz.CULL_FACE)

        glass_mesh = vizshape.addSphere(radius=3.33, slices=36, stacks=24)
        glass_mesh.setPosition([0, 0.3, 0])
        glass_mesh.polyMode(viz.POLY_WIRE)
        glass_mesh.color([0.35, 0.85, 1.0])
        glass_mesh.alpha(0.055)
        glass_mesh.disable(viz.LIGHTING)

        for y, r, tube in ((0.03, 3.32, 0.05), (0.65, 3.34, 0.03), (2.75, 2.55, 0.045), (3.35, 1.35, 0.04)):
            ring = vizshape.addTorus(radius=r, tubeRadius=tube, slices=64)
            ring.setPosition([0, y, 0])
            ring.setEuler([0, 90, 0])
            ring.color([0.10, 0.14, 0.20])

        self.neon_strips = []
        for y, r, tube in ((0.06, 3.28, 0.015), (0.68, 3.31, 0.012), (2.72, 2.52, 0.016), (3.32, 1.32, 0.016)):
            led = vizshape.addTorus(radius=r, tubeRadius=tube, slices=64)
            led.setPosition([0, y, 0])
            led.setEuler([0, 90, 0])
            led.color([0.30, 0.92, 1.0])
            led.disable(viz.LIGHTING)
            self.neon_strips.append(led)

        for i in range(8):
            angle = i * (360.0 / 8.0) + 22.5
            pivot = viz.addGroup()
            pivot.setEuler([angle, 0, 0])

            rib = vizshape.addCylinder(height=3.4, radius=0.045, slices=12)
            rib.setParent(pivot)
            rib.setPosition([0, 1.65, 3.28])
            rib.setEuler([0, -14, 0])
            rib.color([0.08, 0.11, 0.16])

            strip = vizshape.addBox(size=[0.04, 2.6, 0.02])
            strip.setParent(pivot)
            strip.setPosition([0, 1.75, 3.22])
            strip.setEuler([0, -14, 0])
            strip.color([0.45, 0.95, 1.0])
            strip.disable(viz.LIGHTING)
            self.neon_strips.append(strip)

            ceiling_led = vizshape.addBox(size=[0.14, 0.02, 1.35])
            ceiling_led.setParent(pivot)
            ceiling_led.setPosition([0, 3.12, 1.85])
            ceiling_led.setEuler([0, 24, 0])
            ceiling_led.color([0.55, 0.96, 1.0])
            ceiling_led.disable(viz.LIGHTING)
            self.neon_strips.append(ceiling_led)

    def _build_near_interior(self):
        # 1. PODWYZSZONA PLATFORMA OBSERWACYJNA POD UZYTKOWNIKIEM
        dais = vizshape.addCylinder(height=0.14, radius=1.35, slices=48)
        dais.setPosition([0, 0.07, -0.05])
        dais.color([0.09, 0.12, 0.17])

        dais_led = vizshape.addTorus(radius=1.34, tubeRadius=0.012, slices=48)
        dais_led.setPosition([0, 0.14, -0.05])
        dais_led.setEuler([0, 90, 0])
        dais_led.color([0.30, 0.90, 1.0])
        dais_led.disable(viz.LIGHTING)
        self.neon_strips.append(dais_led)

        # 2. FOTEL OBSERWACYJNY (siedzisko, oparcie i podlokietniki po bokach)
        seat = vizshape.addBox(size=[0.74, 0.14, 0.68])
        seat.setPosition([0, 0.56, -0.08])
        seat.color([0.11, 0.14, 0.20])

        backrest = vizshape.addBox(size=[0.72, 0.85, 0.14])
        backrest.setPosition([0, 1.02, -0.44])
        backrest.setEuler([0, -12, 0])
        backrest.color([0.10, 0.13, 0.19])

        headrest = vizshape.addBox(size=[0.42, 0.24, 0.12])
        headrest.setPosition([0, 1.50, -0.52])
        headrest.setEuler([0, -8, 0])
        headrest.color([0.14, 0.18, 0.25])

        for side in (-1, 1):
            armrest = vizshape.addBox(size=[0.12, 0.08, 0.62])
            armrest.setPosition([side * 0.43, 0.82, 0.02])
            armrest.color([0.12, 0.16, 0.22])

            arm_strip = vizshape.addBox(size=[0.015, 0.015, 0.52])
            arm_strip.setPosition([side * 0.43, 0.865, 0.04])
            arm_strip.color([0.35, 0.92, 1.0])
            arm_strip.disable(viz.LIGHTING)
            self.neon_strips.append(arm_strip)

        # 3. KONSOLA Z LEWITUJACYM KRYSZTALEM MYSLI PRZED UZYTKOWNIKIEM
        pedestal = vizshape.addCylinder(height=0.72, radius=0.065, slices=24)
        pedestal.setPosition([0, 0.50, 0.78])
        pedestal.color([0.08, 0.11, 0.16])

        emitter_ring = vizshape.addTorus(radius=0.16, tubeRadius=0.016, slices=36)
        emitter_ring.setPosition([0, 0.88, 0.78])
        emitter_ring.setEuler([0, 75, 0])
        emitter_ring.color([0.12, 0.16, 0.24])

        emitter_glow = vizshape.addTorus(radius=0.145, tubeRadius=0.008, slices=36)
        emitter_glow.setPosition([0, 0.88, 0.78])
        emitter_glow.setEuler([0, 75, 0])
        emitter_glow.color([0.40, 0.95, 1.0])
        emitter_glow.disable(viz.LIGHTING)
        self.neon_strips.append(emitter_glow)

        # Lewitujacy krysztal (osmioscian / sfera energii)
        self.crystal_pos = [0.0, 1.05, 0.78]
        self.thought_crystal = vizshape.addSphere(radius=0.085, slices=8, stacks=4)
        self.thought_crystal.setPosition(self.crystal_pos)
        self.thought_crystal.color([0.55, 0.96, 1.0])
        self.thought_crystal.alpha(0.88)
        self.thought_crystal.disable(viz.LIGHTING)

        self.crystal_aura = vizshape.addSphere(radius=0.125, slices=16, stacks=16)
        self.crystal_aura.setPosition(self.crystal_pos)
        self.crystal_aura.color([0.35, 0.85, 1.0])
        self.crystal_aura.alpha(0.25)
        self.crystal_aura.disable(viz.LIGHTING)

    def _build_cosmos(self):
        self.main_planet = vizshape.addSphere(radius=28.0, slices=64, stacks=64)
        self.main_planet.setPosition([0, -24.5, 48.0])
        earth_path = os.path.join(self.script_dir, EARTH_TEX_FILE)
        if os.path.isfile(earth_path):
            try:
                earth_tex = viz.addTexture(earth_path)
                earth_tex.wrap(viz.WRAP_S, viz.REPEAT)
                earth_tex.wrap(viz.WRAP_T, viz.CLAMP_TO_EDGE)
                self.main_planet.texture(earth_tex)
                self.main_planet.color([1.0, 1.0, 1.0])
            except Exception as exc:
                print('Blad ladowania tekstury Ziemi:', exc)
                self.main_planet.color([0.12, 0.34, 0.68])
        else:
            self.main_planet.color([0.12, 0.34, 0.68])

        self.earth_clouds = vizshape.addSphere(radius=28.18, slices=64, stacks=64)
        self.earth_clouds.setPosition([0, -24.5, 48.0])
        clouds_path = os.path.join(self.script_dir, EARTH_CLOUDS_FILE)
        if os.path.isfile(clouds_path):
            try:
                clouds_tex = viz.addTexture(clouds_path)
                clouds_tex.wrap(viz.WRAP_S, viz.REPEAT)
                clouds_tex.wrap(viz.WRAP_T, viz.CLAMP_TO_EDGE)
                self.earth_clouds.texture(clouds_tex)
                self.earth_clouds.blendFunc(viz.BLEND_ONE, viz.BLEND_ONE)
                self.earth_clouds.color([0.85, 0.90, 0.98])
            except Exception as exc:
                print('Blad ladowania chmur Ziemi:', exc)
                self.earth_clouds.visible(False)
        else:
            self.earth_clouds.visible(False)

        atmo1 = vizshape.addSphere(radius=28.5, slices=64, stacks=64)
        atmo1.setPosition([0, -24.5, 48.0])
        atmo1.color([0.35, 0.78, 1.0])
        atmo1.alpha(0.24)
        atmo1.disable(viz.LIGHTING)

        sun_core = vizshape.addSphere(radius=1.8, slices=32, stacks=32)
        sun_core.setPosition([0, 3.8, 52.0])
        sun_core.color([1.0, 0.95, 0.85])
        sun_core.disable(viz.LIGHTING)

        for r, col, a in ((4.5, [1.0, 0.75, 0.35], 0.35), (8.5, [1.0, 0.50, 0.20], 0.18), (14.0, [0.95, 0.40, 0.15], 0.09)):
            halo = vizshape.addSphere(radius=r, slices=32, stacks=32)
            halo.setPosition([0, 3.8, 52.0])
            halo.color(col)
            halo.alpha(a)
            halo.disable(viz.LIGHTING)

        self.ring_pivot = viz.addGroup()
        self.ring_pivot.setPosition([42.0, 10.0, 32.0])
        self.ring_pivot.setEuler([20, 15, -28])

        gas_planet = vizshape.addSphere(radius=7.5, slices=48, stacks=48)
        gas_planet.setParent(self.ring_pivot)
        gas_planet.color([0.75, 0.55, 0.35])

        for r, tube, col, a in ((10.5, 0.16, [0.45, 0.85, 1.0], 0.5), (12.2, 0.28, [0.95, 0.75, 0.45], 0.35)):
            ring = vizshape.addTorus(radius=r, tubeRadius=tube, slices=64)
            ring.setParent(self.ring_pivot)
            ring.setEuler([0, 90, 0])
            ring.color(col)
            ring.alpha(a)
            ring.disable(viz.LIGHTING)

        self.moon = vizshape.addSphere(radius=5.2, slices=40, stacks=40)
        self.moon.setPosition([-38.0, 8.0, 26.0])
        self.moon.color([0.88, 0.62, 0.52])

        self.back_planet = vizshape.addSphere(radius=9.0, slices=36, stacks=36)
        self.back_planet.setPosition([12.0, 14.0, -55.0])
        self.back_planet.color([0.22, 0.58, 0.65])

        viz.startLayer(viz.POINTS)
        viz.pointSize(2.6)
        for _ in range(STAR_COUNT):
            theta = self.rng.uniform(0, math.tau)
            phi = math.acos(self.rng.uniform(-1.0, 1.0))
            dist = self.rng.uniform(80.0, 150.0)
            b = self.rng.uniform(0.55, 1.0)
            viz.vertexColor(self.rng.choice([(b, b, b), (b * 0.75, b * 0.9, b), (b, b * 0.85, b * 0.65)]))
            viz.vertex([dist * math.sin(phi) * math.cos(theta), dist * math.cos(phi), dist * math.sin(phi) * math.sin(theta)])
        self.stars = viz.endLayer()
        self.stars.disable(viz.LIGHTING)

        self.particles = []
        for _ in range(45):
            orb = vizshape.addSphere(radius=self.rng.uniform(0.012, 0.03), slices=8, stacks=8)
            orb.color(self.rng.choice([[0.45, 0.95, 1.0], [1.0, 0.80, 0.45], [0.75, 0.65, 1.0]]))
            orb.alpha(0.75)
            orb.disable(viz.LIGHTING)
            self.particles.append({'node': orb, 'x': self.rng.uniform(-8, 8), 'y': self.rng.uniform(0.3, 5.5), 'z': self.rng.uniform(-8, 12), 'phase': self.rng.uniform(0, math.tau), 'speed': self.rng.uniform(0.25, 0.7)})

    def _build_thought_orbs(self):
        self.orbs = []
        for _ in range(12):
            node = vizshape.addSphere(radius=0.075, slices=16, stacks=16)
            node.color([0.65, 0.98, 1.0])
            node.alpha(0.92)
            node.disable(viz.LIGHTING)
            node.visible(False)
            self.orbs.append({'node': node, 'active': False, 'pos': [0, 1.05, 0.78], 'vel': [0, 0.3, 2.5], 'age': 0.0})

    def _setup_audio(self):
        self.music = None
        self.voiceover = None

        audio_path = os.path.join(self.script_dir, AMBIENT_AUDIO_FILE)
        if os.path.isfile(audio_path):
            try:
                self.music = viz.addAudio(audio_path)
                self.music.loop(viz.ON)
                self.music.volume(0.6)
                # self.music.play()
                vizact.ontimer(110.0, self.music.play)
            except Exception as exc:
                print('Blad audio:', exc)

        vo_path = os.path.join(self.script_dir, VOICEOVER_AUDIO_FILE)
        if os.path.isfile(vo_path):
            try:
                self.voiceover = viz.addAudio(vo_path)
                self.voiceover.loop(viz.OFF)
                self.voiceover.volume(1.0)
                vizact.ontimer2(3.0, 1, self.voiceover.play)
            except Exception as exc:
                print('Blad lektora:', exc)
        else:
            print('Brak pliku lektora:', vo_path)

    def release_orb(self):
        free = next((o for o in self.orbs if not o['active']), None)
        if free is None: return
        self.crystal_flash = 1.0
        free.update({
            'active': True,
            'age': 0.0,
            'pos': [0.0, 1.08, 0.78],
            'vel': [self.rng.uniform(-0.18, 0.18), self.rng.uniform(0.22, 0.42), 2.8]
        })
        free['node'].setPosition(free['pos'])
        free['node'].setScale([1.0, 1.0, 1.0])
        free['node'].alpha(0.95)
        free['node'].visible(True)

    def update(self, dt):
        self.time += dt
        self.main_planet.setEuler([0.55 * dt, 0, 0], viz.REL_LOCAL)
        self.earth_clouds.setEuler([0.82 * dt, 0, 0], viz.REL_LOCAL)
        self.moon.setEuler([-0.7 * dt, 0, 0], viz.REL_LOCAL)
        self.back_planet.setEuler([0.6 * dt, 0, 0], viz.REL_LOCAL)

        if self.sky_dome is not None:
            self.sky_dome.setEuler([0.12 * dt, 0, 0], viz.REL_LOCAL)

        # Animacja krysztalu mysli na konsoli
        bob_y = 1.05 + 0.025 * math.sin(self.time * 1.8)
        self.thought_crystal.setPosition([0.0, bob_y, 0.78])
        self.crystal_aura.setPosition([0.0, bob_y, 0.78])
        self.thought_crystal.setEuler([35.0 * dt, 15.0 * dt, 0], viz.REL_LOCAL)

        if self.crystal_flash > 0.0:
            self.crystal_flash = max(0.0, self.crystal_flash - dt * 2.5)
        c_scale = 1.0 + 0.35 * self.crystal_flash
        self.thought_crystal.setScale([c_scale, c_scale, c_scale])
        self.crystal_aura.alpha(0.22 + 0.45 * self.crystal_flash)

        pulse = 0.78 + 0.22 * math.sin(self.time * 1.1)
        for led in self.neon_strips:
            led.alpha(pulse)

        for p in self.particles:
            p['node'].setPosition([p['x'] + 0.2 * math.cos(self.time * p['speed'] + p['phase']), p['y'] + 0.25 * math.sin(self.time * p['speed'] + p['phase']), p['z']])

        for o in self.orbs:
            if not o['active']: continue
            o['age'] += dt
            for i in range(3): o['pos'][i] += o['vel'][i] * dt
            o['node'].setPosition(o['pos'])
            fade = max(0.0, 1.0 - (o['age'] / 10.0))
            o['node'].alpha(fade * 0.95)
            s = max(0.15, 1.0 + o['age'] * 0.15) * fade
            o['node'].setScale([s, s, s])
            if fade <= 0.01:
                o['active'] = False
                o['node'].visible(False)

rig = HardwareRig()
scene = SpaceshipDeckScene()

vizact.onkeydown(' ', scene.release_orb)
vizact.onkeydown(viz.KEY_HOME, rig.home)

def main_update():
    dt = min(max(viz.getFrameElapsed(), 0.0), 0.1)
    rig.update(dt)
    scene.update(dt)

vizact.onupdate(0, main_update)