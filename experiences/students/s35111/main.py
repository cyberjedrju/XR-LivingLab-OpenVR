# -*- coding: utf-8 -*-
# Copyright (c) 2026 Antoni Kucharczyk
# SPDX-License-Identifier: GPL-3.0-only
# Project: Zanurzenie / Descent
# Based on the XR Living Lab minimal template (GPL-3.0), modified 2026-12-17 (beta 0.5):
# submarine interior (lodz_geometria.py), ~5-minute sequence (intro, exercise,
# closing), breathing guide, custom lighting, sea life, ambient sounds, markers.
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
SESSION_SECONDS = 420  # twardy limit bezpieczenstwa; scenariusz trwa ok. 5 min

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
# "Zanurzenie" - ok. 5-minutowe doswiadczenie w lodzi podwodnej:
# WPROWADZENIE (powierzchnia) -> CWICZENIE (zanurzanie: obserwacja, oddech,
# mysli jak meduzy, refleksja na dnie) -> ZAKONCZENIE (wynurzenie, podsumowanie).
# Uzytkownik pozostaje nieruchomy - zanurzenie pokazuja swiatlo, kolor wody,
# ryby, babelki i drobinki za oknami (bez ruchu kamery).
import os
import sys
import math
import random

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lodz_geometria as G

VOICE_DIR = os.path.join(HERE, 'assets', 'voice')    # nagrania lektora (opcjonalne)
SOUND_DIR = os.path.join(HERE, 'assets', 'sounds')   # dzwieki otoczenia

# =====================================================================
# KONFIGURACJA / CONFIGURATION
# =====================================================================
# Poziomy glebokosci: kolor wody i jasnosc lamp w lodzi (0-1)
STAGES = [
    {'depth': 0,    'water': [.45, .78, .92], 'light': 1.00},  # powierzchnia, slonce
    {'depth': 30,   'water': [.12, .48, .68], 'light': .80},
    {'depth': 150,  'water': [.04, .24, .44], 'light': .50},
    {'depth': 500,  'water': [.01, .07, .18], 'light': .20},
    {'depth': 1500, 'water': [.00, .00, .00], 'light': .00},   # dno, pelna ciemnosc
]
TAU_DESCENT = 2.5        # s - plynnosc zanurzania (mniej = szybciej)
TAU_ASCENT = 6.0         # s - wynurzenie jest wolniejsze i lagodniejsze
BIOLUMINESCENCE = True   # swiecace fale na dnie (element artystyczny)
SCREEN_MIN_LIGHT = .28   # minimalna jasnosc ekranu - instrukcje zawsze czytelne
POLISH_CHARS = True      # False, jesli czcionka nie pokazuje polskich znakow
TEXT_FONT = 'Arial'
VOLUME = 1.0             # glosnosc dzwiekow otoczenia (0-1)
FOLLOW_PANEL = True      # panel z instrukcja podaza za wzrokiem, gdy patrzysz w okna
FOLLOW_DISTANCE = 1.0    # m od oczu
FOLLOW_ANGLE = 25        # stopnie od ekranu na dziobie, od ktorych pojawia sie panel
FOLLOW_DROP = .34        # m ponizej oczu - jak napisy, nie zaslania okna

# Scenariusz: (czas od poczatku fazy [s], tekst na ekranie, plik lektora)
# 'dive_from' - od kiedy SPACJA zanurza (minimalny czas na kluczowa czesc etapu);
# 'auto' - po ilu s lodz zanurza sie sama (kontrola czasu ok. 5 min)
BREATH_IN, BREATH_OUT = 4.0, 6.0     # prowadzenie oddechu: 6 oddechow / min
BREATH_START, BREATH_CYCLES = 12.0, 3
PHASES = {
    'idle': {'stage': 0, 'lines': [
        (0, 'ZANURZENIE\n\nNaciśnij ENTER lub SPACJĘ\n(przycisk A), aby rozpocząć.', None)]},
    'intro': {'stage': 0, 'dive_from': 34, 'auto': 60, 'lines': [
        (0, 'Witaj na pokładzie.\nZa chwilę zanurzysz się\nw ciszy oceanu.', 'intro_1.wav'),
        (9, 'Nie musisz niczego osiągać.\nWystarczy patrzeć\ni oddychać.', 'intro_2.wav'),
        (18, 'Okna są po lewej\ni po prawej stronie.\nRozejrzyj się.', 'intro_3.wav'),
        (26, 'W każdej chwili możesz\nwrócić na powierzchnię:\nE (przycisk B).', 'intro_4.wav'),
        (34, 'Kiedy poczujesz gotowość,\nnaciśnij SPACJĘ (spust),\naby się zanurzyć.', 'intro_5.wav')]},
    'stage1': {'stage': 1, 'dive_from': 16, 'auto': 38, 'lines': [
        (0, 'Woda zamyka się\nnad Tobą.', 's1_1.wav'),
        (6, 'Popatrz w okna.\nZauważ kolory\ni ruch ryb.', 's1_2.wav'),
        (16, 'Kiedy zechcesz:\nSPACJA - głębiej.', 's1_3.wav')]},
    'stage2': {'stage': 2, 'dive_from': BREATH_START + BREATH_CYCLES * (BREATH_IN + BREATH_OUT),
               'auto': BREATH_START + BREATH_CYCLES * (BREATH_IN + BREATH_OUT) + 10, 'lines': [
        (0, 'Gwar świata\nzostał na górze.', 's2_1.wav'),
        (6, 'Oddychaj razem\nze światłem.', 's2_2.wav'),
        (BREATH_START + BREATH_CYCLES * (BREATH_IN + BREATH_OUT),
         'Kiedy zechcesz:\nSPACJA - głębiej.', 's2_3.wav')]},
    'stage3': {'stage': 3, 'dive_from': 26, 'auto': 40, 'lines': [
        (0, 'Światła przygasają.', 's3_1.wav'),
        (6, 'Myśli mogą przepływać\njak meduzy za oknem.', 's3_2.wav'),
        (15, 'Zauważ je.\nNie musisz\nich zatrzymywać.', 's3_3.wav'),
        (26, 'Kiedy zechcesz:\nSPACJA - na dno.', 's3_4.wav')]},
    'bottom': {'stage': 4, 'auto': 80, 'lines': [
        (0, 'Jesteś na dnie.\nTylko Ty i cisza.', 'b_1.wav'),
        (16, 'Co jest teraz\ndla Ciebie\nnaprawdę ważne?', 'b_2.wav'),
        (36, 'Nie szukaj od razu\nodpowiedzi.\nPozwól pytaniu pobyć.', 'b_3.wav'),
        (56, 'Zauważ, co czujesz\nw ciele.', 'b_4.wav')]},
    'closing': {'stage': 0, 'auto': 42, 'lines': [
        (0, 'Powoli wracasz\nku światłu.', 'c_1.wav'),
        (12, 'Zabierz ze sobą\njedną myśl z dna.', 'c_2.wav'),
        (24, 'Poczuj oparcie i podłogę.\nWeź głębszy oddech.', 'c_3.wav'),
        (34, 'Jesteś na powierzchni.\nDziękuję.', 'c_4.wav')]},
    'done': {'stage': 0, 'lines': [
        (0, 'Dziękuję za udział.\nMożesz zdjąć gogle.\n\nENTER - rozpocznij ponownie.', None)]},
}
NEXT_PHASE = {'intro': 'stage1', 'stage1': 'stage2', 'stage2': 'stage3',
              'stage3': 'bottom', 'bottom': 'closing'}

# Znaczniki zdarzen dla hipotezy (1-5 sa w stopce szablonu)
M_EXERCISE = (10, 'EXERCISE_START')
M_DEPTH = {'stage1': (11, 'DEPTH_30'), 'stage2': (12, 'DEPTH_150'),
           'stage3': (13, 'DEPTH_500'), 'bottom': (14, 'BOTTOM_REFLECTION')}
M_BREATH_START = (15, 'BREATH_START')
M_BREATH_END = (16, 'BREATH_END')
M_CLOSING = (17, 'CLOSING_ASCENT')
M_EARLY = (18, 'EARLY_SURFACE')

# =====================================================================
# POMOCNICZE / HELPERS
# =====================================================================
PL_ASCII = str.maketrans('ąćęłńóśźżĄĆĘŁŃÓŚŹŻ', 'acelnoszzACELNOSZZ')

def txt(s):
    return s if POLISH_CHARS else s.translate(PL_ASCII)

try:
    viz.MainView.getHeadLight().disable()   # oswietlenie liczymy sami / custom lighting
except Exception:
    pass

def unlit(node, fog=True):
    node.disable(viz.LIGHTING)
    try:
        node.disable(viz.CULL_FACE)
        if not fog:
            node.disable(viz.FOG)
    except Exception:
        pass
    return node

def lerp(a, b, t):
    return a + (b - a) * t

def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))

def load_sound(name, loop=False):
    path = os.path.join(SOUND_DIR, name)
    if not os.path.exists(path):
        print('Missing sound / Brak dzwieku:', path)
        return None
    try:
        s = viz.addAudio(path)
        if loop:
            s.loop(viz.ON)
        return s
    except Exception as exc:
        print('Sound error / Blad dzwieku:', name, exc)
        return None

def set_volume(sound, v):
    if sound is not None:
        try:
            sound.volume(clamp(v * VOLUME))
        except Exception:
            pass

def play(sound, v=1.0):
    if sound is not None:
        try:
            sound.stop()
            set_volume(sound, v)
            sound.play()
        except Exception:
            pass

# =====================================================================
# WNETRZE LODZI / INTERIOR
# =====================================================================
mesh = G.build_interior()
viz.startLayer(viz.QUADS)
for p, c in zip(mesh.verts, mesh.base):
    viz.vertexColor(c[0], c[1], c[2])
    viz.vertex(p[0], p[1], p[2])
interior = unlit(viz.endLayer(), fog=False)
V_BASE, V_LAMP, V_WIN = mesh.base, mesh.lamp, mesh.win
N_VERTS = len(mesh.verts)
print('Interior vertices / Wierzcholki wnetrza:', N_VERTS)

lamp_bulbs = []
for (lx, ly, lz) in G.LAMPS:
    housing = vizshape.addCylinder(height=.05, radius=.13)
    housing.setPosition([lx, ly + .06, lz])
    unlit(housing, fog=False).color([.2, .22, .22])
    bulb = vizshape.addSphere(radius=.075, slices=12, stacks=8)
    bulb.setPosition([lx, ly, lz])
    lamp_bulbs.append(unlit(bulb, fog=False))

bolts = []
for p in G.bolt_positions():
    b = vizshape.addSphere(radius=.016, slices=6, stacks=4)
    b.setPosition(p)
    bolts.append((unlit(b, fog=False), G.lamp_factor(p), G.window_factor(p)))

glass = []
for side, th in G.windows():
    viz.startLayer(viz.QUADS)
    for q in G.glass_quads(th):
        for p in q:
            viz.vertex(p[0], p[1], p[2])
    g = unlit(viz.endLayer(), fog=False)
    g.alpha(.10)
    glass.append(g)

# Ekran na dziobie / Bow screen
SCREEN_Z = G.Z1 - .075
screen = vizshape.addQuad(size=[1.72, .94])
screen.setPosition([0, 1.6, SCREEN_Z])
unlit(screen, fog=False)

def make_text(scale, pos, align):
    t = viz.addText3D('')
    try:
        t.font(TEXT_FONT)
    except Exception:
        pass
    t.alignment(align)
    t.setScale([scale] * 3)
    t.setPosition(pos)
    return unlit(t, fog=False)

prompt = make_text(.058, [0, 1.52, SCREEN_Z - .01], viz.ALIGN_CENTER_CENTER)
gauge = make_text(.045, [.78, 1.98, SCREEN_Z - .01], viz.ALIGN_RIGHT_CENTER)
phase_label = make_text(.04, [-.78, 1.98, SCREEN_Z - .01], viz.ALIGN_LEFT_CENTER)

# Krag oddechu na ekranie / Breathing circle
breath_ring = vizshape.addCircle(radius=.2, axis=vizshape.AXIS_Z, slices=48)
breath_ring.setPosition([0, 1.7, SCREEN_Z - .005])
unlit(breath_ring, fog=False)
breath_ring.alpha(.55)
breath_ring.visible(False)

# Panel podazajacy za wzrokiem / Follow-me instruction panel
def overlay(node, order=1000):
    unlit(node, fog=False)
    try:
        node.disable(viz.DEPTH_TEST)      # zawsze na wierzchu, nie chowa sie za rama okna
        node.drawOrder(order)
    except Exception:
        pass
    return node

follow = viz.addGroup()
follow_bg = overlay(vizshape.addQuad(size=[.64, .27]))
follow_bg.setParent(follow)
follow_bg.setPosition([0, 0, .002])
follow_text = make_text(.024, [0, -.025, 0], viz.ALIGN_CENTER_CENTER)
overlay(follow_text, 1002)
follow_text.setParent(follow)
follow_text.setPosition([0, -.025, 0])
follow_label = make_text(.015, [-.3, .11, 0], viz.ALIGN_LEFT_CENTER)
overlay(follow_label, 1002)
follow_label.setParent(follow)
follow_label.setPosition([-.3, .11, 0])
follow_ring = overlay(vizshape.addCircle(radius=.035, axis=vizshape.AXIS_Z, slices=32), 1001)
follow_ring.setParent(follow)
follow_ring.setPosition([0, .045, .001])
follow_ring.visible(False)
follow_state = {'yaw': 0.0, 'w': 0.0}

def set_prompt(text):
    prompt.message(txt(text))
    follow_text.message(txt(text.strip('\n')))

# =====================================================================
# SWIAT ZA OKNAMI / OUTSIDE WORLD
# =====================================================================
def outside_xyz(xmin=1.8, xmax=6.5):
    side = random.choice((-1, 1))
    return [side * random.uniform(xmin, xmax), random.uniform(-2, 5), random.uniform(-5, 6)]

surface = unlit(vizshape.addPlane(size=[80, 80]))

rays = []
for i in range(14):
    r = vizshape.addBox(size=[.35, 12, .35])
    pos = outside_xyz(2.5, 9)
    pos[1] = 3
    r.setPosition(pos)
    rays.append((unlit(r), random.uniform(0, 90), random.uniform(-18, 18), random.uniform(0, 6.28)))

seabed = unlit(vizshape.addPlane(size=[80, 80]))
rocks = []
for i in range(16):
    rk = vizshape.addSphere(radius=random.uniform(.4, 1.1), slices=10, stacks=6)
    pos = outside_xyz(2.2, 9)
    rk.setScale([1, random.uniform(.35, .6), random.uniform(.8, 1.4)])
    rocks.append((unlit(rk), pos[0], pos[2]))

snow = []
for i in range(150):
    s = vizshape.addSphere(radius=.012, slices=4, stacks=3)
    snow.append([unlit(s)] + outside_xyz() + [random.uniform(.6, 1.4)])

# Babelki przy zanurzaniu / Bubbles when diving
bubbles = []
for i in range(60):
    b = unlit(vizshape.addSphere(radius=random.uniform(.012, .035), slices=8, stacks=6))
    b.alpha(.55)
    b.visible(False)
    bubbles.append({'node': b, 'x': 0, 'y': -10, 'z': 0, 'v': 0, 'ph': random.uniform(0, 6.28)})

def emit_bubbles():
    for b in bubbles:
        side = random.choice((-1, 1))
        b['x'] = side * random.uniform(1.65, 2.6)
        b['y'] = random.uniform(.2, 1.4)
        b['z'] = G.WIN_Z + random.uniform(-1.2, 1.2)
        b['v'] = random.uniform(.9, 2.0)
        b['node'].visible(True)

# Ryby / Fish (plytsze poziomy)
FISH_COLORS = [[1, .55, .15], [1, .85, .2], [.25, .55, 1], [.95, .35, .45], [.85, .9, .95]]

def make_fish(size):
    grp = viz.addGroup()
    body = vizshape.addSphere(radius=size, slices=12, stacks=8)
    body.setScale([.45, .75, 1.6])
    tail = vizshape.addBox(size=[size * .12, size * 1.3, size * .7])
    tail.setPosition([0, 0, -size * 1.75])
    fin = vizshape.addBox(size=[size * .08, size * .6, size * .7])
    fin.setPosition([0, size * .75, -size * .1])
    parts = []
    for part in (body, tail, fin):
        part.setParent(grp)
        parts.append(unlit(part))
    return grp, parts

fish = []
for school in range(6):
    color = FISH_COLORS[school % len(FISH_COLORS)]
    side = 1 if school % 2 else -1
    sx, sy, sz = side * random.uniform(2.3, 5.5), random.uniform(.3, 2.6), random.uniform(-5, 5)
    direction = random.choice((-1, 1))
    speed = random.uniform(.5, 1.0)
    max_depth = random.uniform(90, 420)
    for k in range(random.randint(4, 7)):
        grp, parts = make_fish(random.uniform(.07, .13))
        fish.append({'grp': grp, 'parts': parts,
                     'color': [clamp(c * random.uniform(.85, 1.1)) for c in color],
                     'x': sx + random.uniform(-.5, .5), 'y': sy + random.uniform(-.4, .4),
                     'z': sz + random.uniform(-.8, .8), 'dir': direction,
                     'speed': speed * random.uniform(.9, 1.1), 'phase': random.uniform(0, 6.28),
                     'max_depth': max_depth * random.uniform(.85, 1.15)})

# Meduzy na glebokosci ok. 500 m - "mysli, ktore przeplywaja" / Jellyfish
JELLY_COLORS = [[.75, .55, 1], [.45, .85, 1], [1, .6, .85]]
jellies = []
for i in range(7):
    grp = viz.addGroup()
    bell = vizshape.addSphere(radius=.16, slices=16, stacks=10)
    bell.setScale([1, .62, 1])
    bell.setParent(grp)
    parts = [unlit(bell)]
    for k in range(6):
        a = 2 * math.pi * k / 6
        ten = vizshape.addBox(size=[.008, random.uniform(.3, .55), .008])
        ten.setPosition([.09 * math.cos(a), -.28, .09 * math.sin(a)])
        ten.setParent(grp)
        parts.append(unlit(ten))
    for p in parts:
        p.alpha(.5)
    side = random.choice((-1, 1))
    jellies.append({'grp': grp, 'bell': bell, 'parts': parts, 'color': random.choice(JELLY_COLORS),
                    'x': side * random.uniform(2.0, 4.5), 'y': random.uniform(-.5, 2.8),
                    'z': random.uniform(-3, 3.5), 'ph': random.uniform(0, 6.28),
                    'vz': random.uniform(-.08, .08)})

# Bioluminescencja na dnie: fale swiatla (sztuka generatywna)
BIO_COLORS = [[.2, 1, .9], [.3, .6, 1], [.6, .4, 1]]
bio = []
for i in range(90):
    b = vizshape.addSphere(radius=random.uniform(.015, .035), slices=6, stacks=4)
    pos = outside_xyz(1.8, 5)
    pos[1] = random.uniform(-.6, 2.8)
    b.setPosition(pos)
    bio.append((unlit(b), pos, random.choice(BIO_COLORS)))

# Dzwieki / Sounds
snd_surface = load_sound('ocean_surface.wav', loop=True)
snd_deep = load_sound('deep_drone.wav', loop=True)
snd_dive = load_sound('dive.wav')
snd_sonar = load_sound('sonar.wav')
snd_in = load_sound('breath_in.wav')
snd_out = load_sound('breath_out.wav')
for s in (snd_surface, snd_deep):
    if s is not None:
        set_volume(s, 0)
        s.play()

# =====================================================================
# STAN I SCENARIUSZ / STATE AND TIMELINE
# =====================================================================
exp = {'phase': 'idle', 't0': time.monotonic(), 'line': -1, 'breath': None,
       'breath_marks': set(), 'early': False}
cur = {'depth': 0.0, 'light': 1.0, 'water': list(STAGES[0]['water'])}
voice = [None]
vertex_colors_ok = [True]
gauge_text = ['']

def play_voice(filename):
    if voice[0] is not None:
        try:
            voice[0].stop()
        except Exception:
            pass
        voice[0] = None
    if filename:
        path = os.path.join(VOICE_DIR, filename)
        if os.path.exists(path):
            voice[0] = viz.addAudio(path)
            voice[0].play()

def phase_time():
    return time.monotonic() - exp['t0']

def set_phase(name):
    if exp['breath'] is not None:
        marker(*M_BREATH_END)              # oddech przerwany zmiana fazy
        exp['breath_marks'].add('end')
    exp['phase'] = name
    exp['t0'] = time.monotonic()
    exp['line'] = -1
    exp['breath'] = None
    if name == 'stage1':
        marker(*M_EXERCISE)
    if name in M_DEPTH:
        marker(*M_DEPTH[name])
        play(snd_dive, .8)
        emit_bubbles()
        if name in ('stage2', 'stage3'):
            play(snd_sonar, .35)
    if name == 'closing':
        marker(*M_CLOSING)

def snap_to_surface():
    cur['depth'] = 0.0
    cur['light'] = 1.0
    cur['water'] = list(STAGES[0]['water'])

# Wywolywane ze stopki szablonu / Called from the template footer
def exp_on_start():
    exp['early'] = False
    exp['breath_marks'] = set()
    snap_to_surface()
    set_phase('intro')

def exp_on_end():
    if exp['phase'] not in ('idle', 'done'):
        set_phase('done')

def exp_on_abort():
    play_voice(None)
    set_phase('idle')

def exp_on_reset():
    play_voice(None)
    snap_to_surface()
    set_phase('idle')

def dive():
    """SPACJA / spust: start albo zanurzenie o poziom (od razu)."""
    ph = exp['phase']
    if started is None:
        if ph == 'idle':        # po zakonczeniu restart tylko klawiszem ENTER / A
            start()
        return
    cfg = PHASES[ph]
    if ph in NEXT_PHASE and ph != 'bottom' and phase_time() >= cfg.get('dive_from', 1e9):
        set_phase(NEXT_PHASE[ph])

def surface_request():
    """E / przycisk B: lagodne wynurzenie; drugie nacisniecie konczy od razu."""
    ph = exp['phase']
    if started is None:
        return
    if ph == 'closing':
        end()
    elif ph in ('intro', 'stage1', 'stage2', 'stage3', 'bottom'):
        if ph != 'bottom' or phase_time() < PHASES['bottom']['auto']:
            exp['early'] = True
            marker(*M_EARLY)
        set_phase('closing')

def run_timeline():
    ph = exp['phase']
    cfg = PHASES[ph]
    t = phase_time()
    lines = cfg['lines']
    idx = -1
    for i, (lt, text, audio) in enumerate(lines):
        if t >= lt:
            idx = i
    if idx != exp['line']:
        exp['line'] = idx
        if idx >= 0:
            set_prompt(lines[idx][1])
            play_voice(lines[idx][2])
    # Prowadzenie oddechu (poziom 150 m)
    breathing = False
    if ph == 'stage2':
        bt = t - BREATH_START
        total = BREATH_CYCLES * (BREATH_IN + BREATH_OUT)
        if 0 <= bt < total:
            breathing = True
            if 'start' not in exp['breath_marks']:
                exp['breath_marks'].add('start')
                marker(*M_BREATH_START)
            ct = bt % (BREATH_IN + BREATH_OUT)
            inhale = ct < BREATH_IN
            k = ct / BREATH_IN if inhale else 1 - (ct - BREATH_IN) / BREATH_OUT
            k = .5 - .5 * math.cos(math.pi * k)          # miekkie przejscie
            state = 'in' if inhale else 'out'
            if exp['breath'] != state:
                exp['breath'] = state
                set_prompt('\n\n\n\nWdech...' if inhale else '\n\n\n\nWydech...')
                play(snd_in if inhale else snd_out, .7)
            exp['breath_k'] = k
            breath_ring.setScale([.45 + .75 * k] * 3)
            follow_ring.setScale([.45 + .75 * k] * 3)
        elif bt >= total and 'end' not in exp['breath_marks'] and 'start' in exp['breath_marks']:
            exp['breath_marks'].add('end')
            exp['breath'] = None
            marker(*M_BREATH_END)
            exp['line'] = -1                      # wroc do tekstu scenariusza
    breath_ring.visible(breathing)
    follow_ring.visible(breathing)
    # Automatyczne przejscie dalej (kontrola czasu ~5 min)
    if 'auto' in cfg and t >= cfg['auto']:
        if ph == 'closing':
            end()
        elif ph in NEXT_PHASE:
            set_phase(NEXT_PHASE[ph])
    return breathing

PHASE_NAMES = {'idle': '', 'intro': 'WPROWADZENIE', 'stage1': 'ĆWICZENIE 1/4',
               'stage2': 'ĆWICZENIE 2/4', 'stage3': 'ĆWICZENIE 3/4', 'bottom': 'ĆWICZENIE 4/4',
               'closing': 'ZAKOŃCZENIE', 'done': ''}

# =====================================================================
# KOLORY WNETRZA (porcjami, bez zaciec) / INTERIOR COLOURS (chunked)
# =====================================================================
CHUNK = 2500
upd = {'pos': 0, 'params': None, 'done_key': None}

def update_interior(light, water, bio_glow):
    key = (round(light, 3), round(water[0], 3), round(water[1], 3), round(water[2], 3), round(bio_glow, 2))
    if key == upd['done_key'] and upd['pos'] == 0:
        return
    if upd['pos'] == 0:
        upd['params'] = (key, light, water, bio_glow)
    key0, light0, water0, glow0 = upd['params']
    wr, wg, wb = light0 * 1.00, light0 * .93, light0 * .82
    ar = water0[0] * .55 + glow0 * .02
    ag = water0[1] * .55 + glow0 * .10
    ab = water0[2] * .55 + glow0 * .10
    start_i = upd['pos']
    end_i = min(N_VERTS, start_i + CHUNK)
    if vertex_colors_ok[0]:
        try:
            setc = interior.setVertexColor
            for i in range(start_i, end_i):
                b = V_BASE[i]
                lf = V_LAMP[i]
                wf = V_WIN[i]
                setc(i, [min(1.0, b[0] * (wr * lf + ar * wf)),
                         min(1.0, b[1] * (wg * lf + ag * wf)),
                         min(1.0, b[2] * (wb * lf + ab * wf))])
        except Exception as exc:
            vertex_colors_ok[0] = False
            print('Vertex colours unavailable, using node colour / Brak setVertexColor:', exc)
    if not vertex_colors_ok[0]:
        level = clamp(light0 * .8 + (water0[0] + water0[1] + water0[2]) * .1)
        interior.color([level, level, level])
        end_i = N_VERTS
    if end_i >= N_VERTS:
        upd['pos'] = 0
        upd['done_key'] = key0
        for node, lf, wf in bolts:
            node.color([min(1.0, c * (light0 * lf + w * .55 * wf)) for c, w in zip(G.C_BRASS, water0)])
    else:
        upd['pos'] = end_i

# =====================================================================
# PETLA KLATKI / FRAME LOOP
# =====================================================================
def experience_tick():
    dt = min(viz.getFrameElapsed(), .1)
    now = time.monotonic()
    breathing = run_timeline()
    ph = exp['phase']

    target = STAGES[PHASES[ph]['stage']]
    tau = TAU_ASCENT if ph in ('closing', 'done') else TAU_DESCENT
    k = min(1.0, dt / tau)
    prev_depth = cur['depth']
    cur['depth'] = lerp(cur['depth'], target['depth'], k)
    cur['light'] = lerp(cur['light'], target['light'], k)
    cur['water'] = [lerp(c, t, k) for c, t in zip(cur['water'], target['water'])]
    depth, light, water = cur['depth'], cur['light'], cur['water']
    rate = (depth - prev_depth) / dt if dt > 0 else 0.0        # m/s, + w dol
    outside = (water[0] + water[1] + water[2]) / 3.0
    deep = clamp((depth - 400) / 900.0) if BIOLUMINESCENCE else 0.0
    sun = math.exp(-depth / 40.0)

    # Woda i mgla
    viz.clearcolor(water)
    try:
        viz.fogcolor(water)
        viz.fog(1.0, lerp(7.0, 32.0, sun))
    except Exception:
        pass

    # Dzwieki: fale na powierzchni, pomruk w glebi
    set_volume(snd_surface, .55 * sun)
    set_volume(snd_deep, .45 * clamp(depth / 400.0) * (1 - .45 * deep))

    # Wnetrze
    bio_glow = deep * (.5 + .5 * math.sin(now * .6))
    update_interior(light, water, bio_glow * .6)
    for bulb in lamp_bulbs:
        bulb.color([clamp(.08 + light), clamp(.06 + .92 * light), clamp(.04 + .75 * light)])
    for g in glass:
        g.color([clamp(.6 * light + outside), clamp(.7 * light + outside), clamp(.75 * light + outside)])
    s_light = max(SCREEN_MIN_LIGHT, light)
    screen.color([.02 * s_light, .09 * s_light, .08 * s_light])
    prompt.color([.55 * s_light, 1.0 * s_light, .8 * s_light])
    gauge.color([1.0 * s_light, .8 * s_light, .35 * s_light])
    phase_label.color([.4 * s_light, .75 * s_light, .6 * s_light])
    gauge_text[0] = 'GŁĘBOKOŚĆ  %d m' % int(round(depth))
    gauge.message(txt(gauge_text[0]))
    phase_label.message(txt(PHASE_NAMES[ph]))
    breath_ring.color([.3 * s_light + .1, .9 * s_light, .8 * s_light])

    # Powierzchnia, promienie, dno
    # Powierzchnia znika szybko po zanurzeniu (na 30 m jej juz nie widac)
    surf_w = clamp(1 - depth / 12.0)
    surface.setPosition([0, 2.9 + depth * .6, 0])
    surface.color([lerp(water[0], .95, surf_w), lerp(water[1], 1.0, surf_w), lerp(water[2], 1.0, surf_w)])
    surface.visible(surf_w > .01)
    for r, yaw, roll, ph_r in rays:
        r.visible(sun > .02)
        if sun > .02:
            r.setEuler([yaw, 0, roll + 3 * math.sin(now * .25 + ph_r)])
            r.alpha(.10 * sun * (.75 + .25 * math.sin(now * .4 + ph_r)))
            r.color([.9, 1, 1])
    bed_y = -.9 - (1500 - depth) * .04
    seabed.setPosition([0, bed_y, 0])
    seabed.visible(depth > 900)
    seabed.color([.05 * bio_glow, .12 * bio_glow, .12 * bio_glow])
    for rk, x, z in rocks:
        rk.setPosition([x, bed_y + .1, z])
        rk.visible(depth > 900)
        rk.color([.06 * bio_glow, .16 * bio_glow, .16 * bio_glow])

    # Snieg morski
    v_up = max(-2.5, min(2.5, rate * .02)) + .03
    snow_c = clamp(outside * 1.3 + .08) * (1 - .6 * deep)
    for s in snow:
        node, x, y, z, sp = s
        y += v_up * sp * dt
        if y > 5:
            y -= 7
        elif y < -2:
            y += 7
        s[2] = y
        node.setPosition([x, y, z])
        node.color([snow_c, snow_c, snow_c * 1.05])

    # Babelki
    bub_c = clamp(outside * 1.2 + .25)
    for b in bubbles:
        if b['y'] < 5:
            b['y'] += b['v'] * dt
            b['node'].setPosition([b['x'] + .03 * math.sin(now * 7 + b['ph']), b['y'], b['z']])
            b['node'].color([bub_c, bub_c, clamp(bub_c * 1.1)])
            if b['y'] >= 5:
                b['node'].visible(False)

    # Ryby
    fish_light = clamp(.25 + outside * 1.1)
    for f in fish:
        visible = depth < f['max_depth']
        f['grp'].visible(visible)
        if not visible:
            continue
        f['z'] += f['dir'] * f['speed'] * dt
        if f['z'] > 9:
            f['z'] = -9
        elif f['z'] < -9:
            f['z'] = 9
        f['y'] += v_up * dt * .5
        if f['y'] > 5:
            f['y'] -= 6
        elif f['y'] < -1:
            f['y'] += 6
        wiggle = math.sin(now * 6 + f['phase']) * 8
        f['grp'].setPosition([f['x'], f['y'] + .08 * math.sin(now * 1.3 + f['phase']), f['z']])
        f['grp'].setEuler([(0 if f['dir'] > 0 else 180) + wiggle, 0, 0])
        c = [ch * fish_light for ch in f['color']]
        for part in f['parts']:
            part.color(c)

    # Meduzy (widoczne ok. 200-1300 m)
    jw = clamp((depth - 200) / 200.0) * clamp((1300 - depth) / 400.0)
    for j in jellies:
        j['grp'].visible(jw > .01)
        if jw <= .01:
            continue
        pulse = math.sin(now * 1.4 + j['ph'])
        j['y'] += (.06 + .04 * max(0.0, pulse)) * dt + v_up * dt * .3
        if j['y'] > 4:
            j['y'] = -1.5
        elif j['y'] < -2:
            j['y'] = 3.5
        j['z'] += j['vz'] * dt
        j['grp'].setPosition([j['x'], j['y'], j['z']])
        j['bell'].setScale([1 + .12 * pulse, .62 - .08 * pulse, 1 + .12 * pulse])
        glow = jw * (.6 + .4 * (.5 + .5 * pulse))
        c = [ch * glow for ch in j['color']]
        for p in j['parts']:
            p.color(c)

    # Bioluminescencja: fale swiatla
    for node, pos, col in bio:
        node.visible(deep > .01)
        if deep > .01:
            wave = .5 + .5 * math.sin(now * .9 - pos[2] * .8 - pos[1] * .5)
            g = deep * wave ** 2
            node.color([col[0] * g, col[1] * g, col[2] * g])

    # Lampy delikatnie "oddychaja" podczas cwiczenia oddechowego
    if breathing:
        k_b = exp.get('breath_k', 0.0)
        for bulb in lamp_bulbs:
            bulb.color([clamp(.1 + light * (.7 + .5 * k_b)), clamp(.08 + .9 * light * (.7 + .5 * k_b)),
                        clamp(.05 + .75 * light * (.7 + .5 * k_b))])

    update_follow(dt, s_light, ph)

def update_follow(dt, s_light, ph):
    """Panel z instrukcja pojawia sie, gdy uczestnik patrzy w bok (np. w okno),
    i lagodnie podaza za jego wzrokiem."""
    if not FOLLOW_PANEL:
        follow.visible(False)
        return
    pos = viz.MainView.getPosition()
    head_yaw = viz.MainView.getEuler()[0]
    rel = (head_yaw + 180.0) % 360.0 - 180.0          # 0 = patrzy na ekran na dziobie
    target_w = clamp((abs(rel) - FOLLOW_ANGLE) / 15.0)
    fs = follow_state
    fs['w'] += (target_w - fs['w']) * min(1.0, dt * 4.0)
    diff = (head_yaw - fs['yaw'] + 180.0) % 360.0 - 180.0
    if fs['w'] < .02:
        fs['yaw'] = head_yaw                            # schowany: od razu przed oczami
    elif abs(diff) > 12:
        fs['yaw'] += diff * min(1.0, dt * 2.5)          # widoczny: lagodnie dogania wzrok
    follow.visible(fs['w'] > .02)
    if fs['w'] <= .02:
        return
    yr = math.radians(fs['yaw'])
    follow.setPosition([pos[0] + math.sin(yr) * FOLLOW_DISTANCE, pos[1] - FOLLOW_DROP,
                        pos[2] + math.cos(yr) * FOLLOW_DISTANCE])
    follow.setEuler([fs['yaw'], 0, 0])
    a = fs['w']
    follow_bg.color([.02, .07, .07])
    follow_bg.alpha(.72 * a)
    follow_text.color([.55 * s_light + .25, 1.0, .8 * s_light + .15])
    follow_text.alpha(a)
    follow_label.message(txt(PHASE_NAMES[ph] + '   ' + gauge_text[0]))
    follow_label.color([.5, .85, .7])
    follow_label.alpha(.85 * a)
    follow_ring.color([.35, .95, .85])
    follow_ring.alpha(.6 * a)

vizact.onupdate(1, experience_tick)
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
        exp_on_start()

def end():
    global started
    if started is not None:
        started = None
        marker(2,'END')
        exp_on_end()

def abort():
    global started
    if started is not None:
        started = None
        marker(4,'ABORT')
        exp_on_abort()

def reset():
    if closing:
        return
    abort()
    home()
    marker(5,'RESET')
    exp_on_reset()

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
    ('CONTROLLER_TRIGGER_BUTTON',dive),
    ('CONTROLLER_B_BUTTON',surface_request),
])
vizact.onkeydown(viz.KEY_RETURN,start)
vizact.onkeydown(' ',dive)
vizact.onkeydown('t',test_marker)
vizact.onkeydown('e',surface_request)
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
print('ENTER/A: START | SPACE/trigger: ZANURZ / DIVE | E/B: WYNURZ / SURFACE (2x: END) | T: TEST | R: RESET | HOME: view | ESC: exit')
