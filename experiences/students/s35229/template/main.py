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
# SWIETLIKI: na lace czekaja swietliki. LPM na swietliku = zabierasz go.
# LPM w pustym miejscu (przytrzymany) = rysujesz linie; zabrane swietliki
# rozkladaja sie rownomiernie na WSZYSTKICH narysowanych liniach.
import math
import random
import bisect
from collections import deque

# --- Ustawienia / Settings ---
DRAW_DISTANCE = 2.0        # odleglosc rysunku od kamery (m)
FIREFLY_RADIUS = 0.011      # wielkosc swietlika (m)
FIREFLY_COUNT = 250         # ile swietlikow czeka na lace
PICK_RADIUS = 0.10         # tolerancja klikniecia w swietlika (m)
LINE_RADIUS = 0.005        # grubosc cienkiej linii rysunku (m)
MIN_POINT_STEP = 0.01     # co ile metrow zapisujemy punkt linii
MAX_LINE_POINTS = 9000     # limit punktow widocznej linii
LINE_LIFETIME = 120.0      # po tylu sekundach widoczna linia gasnie
FOLLOW_SPEED = 4.0         # jak szybko swietliki leca na swoje miejsce
LINE_COLOR = [0.9, 0.75, 0.35]

# --- Pomocnicze / Helpers ---
def make_glow(radius, color, detail=8):
    s = vizshape.addSphere(radius=radius, slices=detail, stacks=detail)
    s.disable(viz.LIGHTING)
    s.color(color)
    return s

def sky_point(az_deg, el_deg, dist):
    az, el = math.radians(az_deg), math.radians(el_deg)
    return [dist * math.cos(el) * math.sin(az),
            1.55 + dist * math.sin(el),
            dist * math.cos(el) * math.cos(az)]

def soft(node):
    # polprzezroczyste obiekty nie zaslaniaja tego, co za nimi
    try:
        node.disable(viz.DEPTH_WRITE)
    except Exception:
        pass

flowers = []   # kwiaty reagujace na swietliki

# --- Tlo: nocna laka (generowane kodem, bez zewnetrznych zasobow) ---
def build_night_meadow():
    viz.clearcolor([0.02, 0.03, 0.07])
    bg = random.Random(35229)   # osobny generator: tlo zawsze takie samo

    def bg_sphere(radius, color, pos, scale=None, detail=6):
        s = make_glow(radius, color, detail)
        s.setPosition(pos)
        if scale:
            s.setScale(scale)
        return s

    # ziemia
    ground = vizshape.addBox(size=[90, .1, 90])
    ground.setPosition([0, -.05, 0])
    ground.disable(viz.LIGHTING)
    ground.color([0.03, 0.05, 0.05])

    # trzy warstwy wzgorz: im dalej, tym jasniej i bardziej niebiesko (glebia)
    for dist, col, hmin, hmax, step in [
            (30, [0.03, 0.04, 0.08], 4.0, 7.5, 22),
            (19, [0.02, 0.03, 0.05], 2.5, 4.5, 20),
            (11, [0.012, 0.02, 0.025], 1.1, 2.0, 24)]:
        for az in range(0, 360, step):
            a = math.radians(az + bg.uniform(-6, 6))
            h = bg.uniform(hmin, hmax)
            w = dist * 0.32 * bg.uniform(0.9, 1.3)
            bg_sphere(1, col, [dist * math.sin(a), -h * 0.25, dist * math.cos(a)],
                      scale=[w, h, dist * 0.12], detail=22)

    # poswiata nad horyzontem (bardzo delikatna, polprzezroczysta)
    for k in range(3):
        g = bg_sphere(1, [0.10, 0.14, 0.26], [0, 1.0 + k * 0.5, 0],
                      scale=[34 - k * 4, 3.0 + k * 1.2, 34 - k * 4], detail=20)
        g.alpha(0.05)
        soft(g)

    # gwiazdy rozsiane po niebie
    for _ in range(330):
        c = bg.uniform(0.4, 1.0)
        bg_sphere(bg.uniform(0.02, 0.05), [c, c, min(1.0, c + 0.1)],
                  sky_point(bg.uniform(0, 360), bg.uniform(4, 88), 20), detail=4)

    # pas Drogi Mlecznej: gesto ulozone slabsze gwiazdy + miekkie obloki pylu
    def band_el(az):
        return 30 + 0.45 * az
    for _ in range(420):
        az = bg.uniform(-80, 80)
        el = band_el(az) + bg.gauss(0, 7)
        if 3 < el < 88:
            c = bg.uniform(0.25, 0.65)
            bg_sphere(bg.uniform(0.015, 0.035), [c, c * 0.95, c * 0.9],
                      sky_point(az, el, 20), detail=4)
    for _ in range(26):
        az = bg.uniform(-75, 75)
        el = band_el(az) + bg.gauss(0, 4)
        if 5 < el < 85:
            cloud = bg_sphere(bg.uniform(1.2, 2.6), [0.33, 0.30, 0.34],
                              sky_point(az, el, 21), scale=[1.6, 1.0, 0.4], detail=10)
            cloud.alpha(0.05)
            soft(cloud)

    # kwiaty: lodyga, srodek i platki (biale, niebieskie, zolte)
    petal_colors = [[0.78, 0.82, 0.92], [0.38, 0.46, 0.88],
                    [0.92, 0.72, 0.32], [0.82, 0.86, 0.92]]
    centers = [[0.95, 0.65, 0.25], [0.9, 0.8, 0.4]]
    for _ in range(90):
        r = bg.uniform(1.8, 13)
        a = bg.uniform(0, 6.28)
        x, z = r * math.sin(a), r * math.cos(a)
        h = bg.uniform(0.18, 0.4)
        try:
            stem = vizshape.addCylinder(height=h, radius=0.004, slices=5)
            stem.disable(viz.LIGHTING)
            stem.color([0.04, 0.12, 0.07])
            stem.setPosition([x, h / 2, z])
        except Exception:
            pass
        pc = bg.choice(petal_colors)
        ccol = bg.choice(centers)
        cen = bg_sphere(0.017, ccol, [x, h + 0.01, z], detail=6)
        fh = make_glow(0.11, [1.0, 0.9, 0.55], 8)
        fh.setPosition([x, h + 0.01, z])
        fh.alpha(0.0)
        soft(fh)
        flowers.append({'pos': [x, h + 0.01, z], 'center': cen, 'halo': fh,
                        'level': 0.0, 'base': ccol})
        for p in range(5):
            pa = p * 6.2832 / 5 + bg.uniform(0, 1)
            bg_sphere(0.02, pc, [x + 0.032 * math.sin(pa), h, z + 0.032 * math.cos(pa)],
                      scale=[1.0, 0.35, 1.0], detail=6)

    # kepy trawy (stozki)
    try:
        for _ in range(420):
            r = bg.uniform(0.8, 14)
            a = bg.uniform(0, 6.28)
            gh = bg.uniform(0.2, 0.5)
            blade = vizshape.addCone(radius=0.013, height=gh, slices=4)
            blade.disable(viz.LIGHTING)
            g = bg.uniform(0.05, 0.11)
            blade.color([0.02, g, g * 0.6])
            blade.setPosition([r * math.sin(a), gh / 2, r * math.cos(a)])
            blade.setEuler([bg.uniform(0, 360), bg.uniform(-14, 14), bg.uniform(-14, 14)])
    except Exception as exc:
        print('Trawa pominieta / Grass skipped:', exc)

build_night_meadow()

# --- Dodatki: zorza, spadajace gwiazdy, pylki, kwiaty reagujace na swietliki ---
aurora = []
motes = []
meteors = []
next_meteor = viz.tick() + 8.0
flower_timer = 0.0

def build_extras():
    rnd = random.Random(99)
    palette = [[0.10, 0.85, 0.55], [0.15, 0.70, 0.80], [0.45, 0.35, 0.85]]
    segments = 28
    for i in range(segments):
        u = i / float(segments - 1)
        az = -60 + 120 * u
        for layer in range(3):
            node = make_glow(1, palette[layer], 10)
            node.alpha(0.05)
            soft(node)
            node.setScale([2.2, 1.8 + layer * 1.0, 0.25])
            node.setEuler([az, 0, 0])
            aurora.append({'node': node, 'az': az, 'layer': layer, 'u': u})
    # drobne pylki unoszace sie w powietrzu
    for _ in range(70):
        node = make_glow(0.006, [0.75, 0.8, 0.6], 4)
        pos = [rnd.uniform(-6, 6), rnd.uniform(0.2, 2.2), rnd.uniform(1, 8)]
        node.setPosition(pos)
        motes.append({'node': node, 'pos': pos, 'ph': rnd.uniform(0, 6.28),
                      'sp': rnd.uniform(0.02, 0.06)})

build_extras()

def spawn_meteor(now):
    # bardzo wolna, lagodna spadajaca gwiazda (3,5 s, bez blyskow)
    meteors.append({
        't0': now, 'dur': 3.5,
        'a0': random.uniform(-70, 70), 'e0': random.uniform(45, 70),
        'da': random.choice([-1, 1]) * random.uniform(25, 40),
        'de': -random.uniform(12, 20),
        'nodes': [make_glow(0.04 - 0.004 * k, [0.9, 0.95, 1.0], 6) for k in range(8)],
    })

def extras_update(dt, now):
    global next_meteor, flower_timer
    # zorza: powolne falowanie i oddychanie
    for a in aurora:
        u, layer = a['u'], a['layer']
        az = a['az'] + 4.0 * math.sin(now * 0.05 + u * 3)
        el = 24 + layer * 5 + 6 * math.sin(u * 5 + now * 0.12 + layer)
        a['node'].setPosition(sky_point(az, el, 24))
        a['node'].alpha((0.06 + 0.03 * math.sin(now * 0.3 + u * 4 + layer)) * (0.15 + 0.85 * awake))
    # pylki
    for m in motes:
        m['pos'][1] += m['sp'] * dt
        if m['pos'][1] > 2.4:
            m['pos'][1] = 0.2
        ph = m['ph']
        m['node'].setPosition([m['pos'][0] + 0.15 * math.sin(now * 0.3 + ph),
                               m['pos'][1],
                               m['pos'][2] + 0.15 * math.cos(now * 0.25 + ph)])
    # spadajace gwiazdy co 18-35 s
    if now >= next_meteor:
        spawn_meteor(now)
        next_meteor = now + random.uniform(18, 35) * (1.6 - 0.9 * awake)
    for mt in meteors[:]:
        u = (now - mt['t0']) / mt['dur']
        if u > 1.3:
            for nd in mt['nodes']:
                nd.remove()
            meteors.remove(mt)
            continue
        for k, nd in enumerate(mt['nodes']):
            p = u - k * 0.025
            if 0.0 <= p <= 1.0:
                nd.visible(viz.ON)
                nd.setPosition(sky_point(mt['a0'] + mt['da'] * p, mt['e0'] + mt['de'] * p, 20))
                f = (1 - k / 8.0) * math.sin(math.pi * p)
                nd.color([f * 0.9, f * 0.95, f])
            else:
                nd.visible(viz.OFF)
    # kwiaty rozswietlaja sie, gdy swietlik jest blisko (sprawdzane 5 razy na sekunde)
    flower_timer -= dt
    if flower_timer <= 0:
        flower_timer = 0.2
        for fl in flowers:
            fp = fl['pos']
            near = 0.0
            for f in fireflies:
                p = f['pos']
                if (p[0]-fp[0])**2 + (p[1]-fp[1])**2 + (p[2]-fp[2])**2 < 0.64:
                    near = 1.0
                    break
            fl['target'] = near
    for fl in flowers:
        tgt = max(fl.get('target', 0.0), wave_level(fl, now))
        fl['level'] += (tgt - fl['level']) * min(1.0, dt * 2.5)
        lv = fl['level']
        if abs(lv - fl.get('applied', -1.0)) > 0.01:
            fl['applied'] = lv
            fl['halo'].alpha(lv * 0.25)
            b = fl['base']
            fl['center'].color([b[0] + (1.0 - b[0]) * lv,
                                b[1] + (1.0 - b[1]) * lv,
                                b[2] + (0.85 - b[2]) * lv])

# --- Instrukcja na ekranie ---
hint = viz.addText('PPM (przytrzymaj) i przesuwaj po swietlikach: zbieraj | LPM (przytrzymaj): rysuj\n'
                   'swietliki usiada na liniach | R: od nowa | strzalki: rozgladanie | ESC: wyjscie',
                   viz.SCREEN)
hint.setPosition([0.02, 0.96, 0])
hint.setScale([0.25, 0.25, 0.25])
hint.color([0.6, 0.6, 0.7])

# --- Stan / State ---
fireflies = []
trail = deque()      # widoczna cienka linia: [wezel, czas, kolor]
strokes = []         # wszystkie narysowane linie: {'pts': [...], 'cum': [...]}
current = None       # linia rysowana teraz
drawing = False
collecting = False   # PPM przytrzymany: zbieranie swietlikow
last_fade = 0.0

def mouse_ray(pos=None):
    if pos is None:
        pos = viz.mouse.getPosition()
    line = viz.MainWindow.screenToWorld(pos)
    b, d = line.begin, line.dir
    n = math.sqrt(d[0]**2 + d[1]**2 + d[2]**2) or 1.0
    return b, [d[0]/n, d[1]/n, d[2]/n]

def mouse_point(dist):
    b, d = mouse_ray()
    return [b[0] + d[0]*dist, b[1] + d[1]*dist, b[2] + d[2]*dist]

# --- Nagrody: swiat odpowiada na kazdy maly krok (lagodnie, bez blyskow) ---
# Zasada: maly krok -> natychmiastowa, wyraznie wieksza odpowiedz swiata.
awake = 0.0                 # 0..1: jak bardzo swiat sie "obudzil" dzieki dzialaniom
collected_count = 0
last_collect = -99.0
last_ripple = -99.0
combo = 0
ripples = []
shown_msgs = set()
milestone_flags = set()
msg_until = 0.0

COLLECT_MSGS = {
    1: 'Jeden maly krok. Zobacz, jak laka odpowiada.',
    3: 'Nie musisz miec ochoty. Wystarczy nastepny maly krok.',
    8: 'Narysuj cokolwiek: swietliki usiada na Twoich liniach.',
    14: 'Zobacz, ile juz powstalo z malych krokow.',
}

msg = viz.addText('', viz.SCREEN)
msg.setPosition([0.5, 0.07, 0])
msg.setScale([0.35, 0.35, 0.35])
msg.color([0.95, 0.88, 0.65])
try:
    msg.alignment(viz.ALIGN_CENTER_BOTTOM)
except Exception:
    pass

def say(key, text, seconds=7.0):
    # kazdy komunikat pokazuje sie tylko raz
    global msg_until
    if key in shown_msgs:
        return
    shown_msgs.add(key)
    msg.message(text)
    msg.alpha(1.0)
    msg_until = viz.tick() + seconds

def add_ripple(pos, size=1.2, dur=1.8):
    # miekka, rozszerzajaca sie "fala swiatla"
    node = make_glow(1, [1.0, 0.9, 0.5], 14)
    node.alpha(0.18)
    soft(node)
    node.setPosition(pos)
    node.setScale([0.05, 0.05, 0.05])
    ripples.append({'node': node, 't0': viz.tick(), 'size': size, 'dur': dur})

def bloom_wave(origin, now):
    # kwiaty rozkwitaja kolejno, od miejsca zabranego swietlika, jak fala
    for fl in flowers:
        p = fl['pos']
        d = math.sqrt(sum((p[j] - origin[j])**2 for j in range(3)))
        if d < 7.0:
            fl['wave_at'] = now + d / 3.0

def wave_level(fl, now):
    w = fl.get('wave_at')
    if w is None or now < w:
        return 0.0
    return max(0.0, 1.0 - (now - w) / 2.0)

def line_length():
    return sum(st['cum'][-1] for st in strokes if len(st['cum']) >= 2)

def progress():
    return min(1.0, 0.5 * min(1.0, collected_count / 40.0) +
               0.5 * min(1.0, line_length() / 12.0))

def on_collected(f):
    global collected_count, last_collect, combo, last_ripple
    now = viz.tick()
    collected_count += 1
    combo = combo + 1 if now - last_collect < 2.0 else 1
    last_collect = now
    # odpowiedz rosnie z kazdym krokiem i z szybkoscia dzialania
    size = 0.8 + 0.12 * min(collected_count, 15) + 0.12 * min(combo, 5)
    if now - last_ripple > 0.15:
        last_ripple = now
        add_ripple(f['pos'], size)
        bloom_wave(f['pos'], now)
    if collected_count in COLLECT_MSGS:
        say('c%d' % collected_count, COLLECT_MSGS[collected_count])
    if collected_count in (5, 15) and ('m%d' % collected_count) not in milestone_flags:
        milestone_flags.add('m%d' % collected_count)
        spawn_meteor(now)

def on_stroke_started():
    add_ripple(mouse_point(DRAW_DISTANCE), 0.6, 1.4)
    say('draw1', 'Swietliki ustawia sie na Twoich liniach. Rysuj, co chcesz.')

def rewards_update(dt, now):
    global awake, msg_until
    # swiat stopniowo "budzi sie": jasniejsze niebo, mocniejsza zorza, czestsze gwiazdy
    awake += (progress() - awake) * min(1.0, dt * 0.5)
    viz.clearcolor([0.006 + 0.014 * awake, 0.008 + 0.022 * awake, 0.02 + 0.05 * awake])
    # fale swiatla
    for r in ripples[:]:
        u = (now - r['t0']) / r['dur']
        if u >= 1.0:
            r['node'].remove()
            ripples.remove(r)
            continue
        e = 1.0 - (1.0 - u) ** 2
        sc = 0.05 + r['size'] * e
        r['node'].setScale([sc, sc, sc])
        r['node'].alpha(0.18 * (1.0 - u))
    # komunikat: lagodne znikanie
    if msg_until > 0.0:
        remaining = msg_until - now
        if remaining <= 0.0:
            msg.message('')
            msg.alpha(1.0)
            msg_until = 0.0
        else:
            msg.alpha(min(1.0, remaining))
    # kamienie milowe zwiazane z dlugoscia rysunku
    length = line_length()
    if length > 6.0 and 'line6' not in milestone_flags:
        milestone_flags.add('line6')
        spawn_meteor(now)
        say('line6', 'Ta linia swieci dzieki Tobie.')
    if awake > 0.85 and 'final' not in shown_msgs and msg_until == 0.0:
        say('final', 'Jaki maly krok mozesz zrobic dzis poza VR? Wybierz jeden.', 14.0)

say('intro', 'Zbieraj swietliki prawym przyciskiem myszy.', 12.0)

# --- Swietliki ---
def make_firefly(home, seed):
    body = make_glow(FIREFLY_RADIUS, [1.0, 0.9, 0.5], 10)
    halo = make_glow(FIREFLY_RADIUS * 3.2, [1.0, 0.85, 0.4], 10)
    halo.alpha(0.12)
    soft(halo)
    halo.setParent(body)
    body.setPosition(home)
    return {
        'node': body, 'halo': halo, 'state': 'meadow',
        'home': list(home), 'pos': list(home), 'base': list(home),
        'born': 0.0, 'rise': 0.5, 'speed': 0.15,
        'phase': seed.uniform(0, 6.28),
    }

def populate_meadow():
    seed = random.Random(7)
    for i in range(FIREFLY_COUNT):
        if i < FIREFLY_COUNT * 0.75:
            az = seed.uniform(-75, 75)      # glownie przed Toba
        else:
            az = seed.uniform(0, 360)       # reszta dookola
        r = seed.uniform(2.5, 9.0)
        a = math.radians(az)
        home = [r * math.sin(a), seed.uniform(0.2, 1.4), r * math.cos(a)]
        fireflies.append(make_firefly(home, seed))

populate_meadow()

def pick_firefly():
    # Swietlik z laki najblizej promienia wychodzacego z kursora.
    b, d = mouse_ray()
    best, best_d2 = None, 1e9
    for f in fireflies:
        if f['state'] != 'meadow':
            continue
        p = f['pos']
        v = [p[j] - b[j] for j in range(3)]
        t = v[0]*d[0] + v[1]*d[1] + v[2]*d[2]
        if t <= 0:
            continue
        d2 = v[0]**2 + v[1]**2 + v[2]**2 - t*t
        tol = PICK_RADIUS + 0.02 * t
        if d2 < tol * tol and d2 < best_d2:
            best, best_d2 = f, d2
    return best

def collect(f):
    f['state'] = 'free'
    f['pulse'] = viz.tick()   # delikatny rozblysk aureoli
    f['base'] = list(f['pos'])
    f['born'] = viz.tick()
    f['rise'] = random.uniform(0.3, 0.8)
    f['speed'] = random.uniform(0.12, 0.2)
    on_collected(f)

# --- Rysowanie linii ---
def add_line_visual(p):
    s = make_glow(LINE_RADIUS, LINE_COLOR, detail=6)
    s.setPosition(p)
    trail.append([s, viz.tick(), LINE_COLOR])
    if len(trail) > MAX_LINE_POINTS:
        trail.popleft()[0].remove()

def add_stroke_point(p):
    pts, cum = current['pts'], current['cum']
    if not pts:
        pts.append(p)
        cum.append(0.0)
        add_line_visual(p)
        return
    last = pts[-1]
    d = math.sqrt(sum((p[j] - last[j])**2 for j in range(3)))
    if d < MIN_POINT_STEP:
        return
    steps = max(1, min(40, int(d / MIN_POINT_STEP)))
    for k in range(1, steps + 1):
        t = k / float(steps)
        q = [last[j] + (p[j] - last[j]) * t for j in range(3)]
        prev = pts[-1]
        seg = math.sqrt(sum((q[j] - prev[j])**2 for j in range(3)))
        pts.append(q)
        cum.append(cum[-1] + seg)
        add_line_visual(q)

def point_on_stroke(st, s):
    pts, cum = st['pts'], st['cum']
    i = bisect.bisect_left(cum, s)
    if i <= 0:
        return pts[0]
    if i >= len(pts):
        return pts[-1]
    a, b = pts[i - 1], pts[i]
    span = cum[i] - cum[i - 1]
    t = (s - cum[i - 1]) / span if span > 0 else 0.0
    return [a[j] + (b[j] - a[j]) * t for j in range(3)]

def locate(segs, s):
    # Miejsce na dowolnej z linii: s to dlugosc liczona po wszystkich liniach razem.
    off = 0.0
    for st, length in segs:
        if s <= off + length:
            return point_on_stroke(st, s - off)
        off += length
    st = segs[-1][0]
    return st['pts'][-1]

def start_drawing():
    global drawing, current
    drawing = True
    current = {'pts': [], 'cum': []}
    strokes.append(current)
    on_stroke_started()

def stop_drawing():
    global drawing
    drawing = False   # swietliki zostaja na liniach

def on_left_down():
    if mode == 'DESKTOP':
        start_drawing()

def on_right_down():
    global collecting
    if mode == 'DESKTOP':
        collecting = True
        f = pick_firefly()
        if f is not None:
            collect(f)

def on_right_up():
    global collecting
    collecting = False

def clear_scene():
    # R: kasuje linie, a zabrane swietliki wracaja na lake
    global current, drawing, collected_count, combo
    collected_count = 0
    combo = 0
    shown_msgs.clear()
    milestone_flags.clear()
    say('intro', 'Zbieraj swietliki prawym przyciskiem myszy.', 10.0)
    drawing = False
    current = None
    del strokes[:]
    while trail:
        trail.pop()[0].remove()
    for f in fireflies:
        f['state'] = 'meadow'

def fireflies_update():
    global last_fade
    dt = min(viz.getFrameElapsed(), .1)
    now = viz.tick()
    if collecting:
        f = pick_firefly()   # zbiera swietliki, po ktorych przesuwasz kursor
        if f is not None:
            collect(f)
    if drawing and current is not None:
        add_stroke_point(mouse_point(DRAW_DISTANCE))

    segs = [(st, st['cum'][-1]) for st in strokes if len(st['cum']) >= 2]
    total = sum(length for st, length in segs)
    n_free = sum(1 for f in fireflies if f['state'] == 'free')
    idx = 0

    for f in fireflies:
        ph = f['phase']
        if f['state'] == 'meadow':
            h = f['home']
            target = [h[0] + 0.03 * math.sin(now * 0.6 + ph),
                      h[1] + 0.04 * math.sin(now * 0.8 + ph * 1.7),
                      h[2] + 0.03 * math.cos(now * 0.5 + ph)]
            k = min(1.0, dt * 2)
            glow = 0.40 + 0.15 * math.sin(now * 1.1 + ph)
        else:
            if total > 0.0:
                # miejsce na linii: rownomiernie po wszystkich liniach
                s = (idx + 0.5) / n_free * total
                p = locate(segs, s)
                target = [p[0] + 0.008 * math.sin(now * 1.1 + ph),
                          p[1] + 0.008 * math.sin(now * 0.9 + ph * 1.3),
                          p[2] + 0.008 * math.cos(now * 1.0 + ph)]
                k = min(1.0, dt * FOLLOW_SPEED)
            else:
                rise = min(f['rise'], f['speed'] * (now - f['born']))
                target = [f['base'][0] + 0.08 * math.sin(now * 0.7 + ph),
                          f['base'][1] + rise + 0.03 * math.sin(now * 0.9 + ph),
                          f['base'][2] + 0.08 * math.cos(now * 0.5 + ph)]
                k = min(1.0, dt * 3)
            idx += 1
            glow = 0.80 + 0.20 * math.sin(now * 1.3 + ph)
            if total > 0.0:
                glow = 0.72 + 0.28 * math.sin(now * 1.6 - idx * 0.45)
        old = f['pos']
        f['pos'] = [old[j] + (target[j] - old[j]) * k for j in range(3)]
        f['node'].setPosition(f['pos'])
        f['node'].color([glow, glow * 0.9, glow * 0.5])
        pulse = max(0.0, 1.0 - (now - f.get('pulse', -9.0)) / 1.2)
        ha = (0.07 if f['state'] == 'meadow' else 0.15) + 0.2 * pulse
        if abs(ha - f.get('ha', -1.0)) > 0.004:
            f['ha'] = ha
            f['halo'].alpha(ha)
            f['halo'].setScale([1.0 + 2.0 * pulse] * 3)

    extras_update(dt, now)
    rewards_update(dt, now)

    # wygaszanie cienkiej linii (swietliki zostaja na swoich miejscach)
    while trail and now - trail[0][1] >= LINE_LIFETIME:
        trail.popleft()[0].remove()
    if now - last_fade > 0.5:
        last_fade = now
        for s, born, col in trail:
            k = max(0.0, 1.0 - (now - born) / LINE_LIFETIME) * 0.6
            s.color([col[0] * k, col[1] * k, col[2] * k])

vizact.onmousedown(viz.MOUSEBUTTON_LEFT, on_left_down)
vizact.onmousedown(viz.MOUSEBUTTON_RIGHT, on_right_down)
vizact.onmouseup(viz.MOUSEBUTTON_RIGHT, on_right_up)
vizact.onmouseup(viz.MOUSEBUTTON_LEFT, stop_drawing)
vizact.onkeydown('r', clear_scene)
vizact.onupdate(0, fireflies_update)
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