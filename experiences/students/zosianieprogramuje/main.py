# -*- coding: utf-8 -*-
# Copyright (c) 2026 zosianieprogramuje
# SPDX-License-Identifier: GPL-3.0-only
# Project: DeadArt Simulator
#
# Based on template/main.py from XR-LivingLab-OpenVR (XR Living Lab, IP PAN),
# GPL-3.0. Modified 2026-12-18: still-life scene in the manner of Paul Cezanne,
# moving / duplicating objects, out-of-frame shelf, symmetry axis, drying paint
# stages with markers 20-22 and 40-43. Startup, controller and BIOPAC footer
# from the template kept; session control extended with scene hooks.
# Na podstawie template/main.py (XR-LivingLab-OpenVR, GPL-3.0); zmieniono 2026-12-18.
"""DeadArt Simulator - Vizard 8.3.1. No external assets or BIOPAC required.
Bez zewnetrznych zasobow i BIOPAC.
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

# ----- SCENE / SCENA: DeadArt Simulator -----
# Still life "in the manner of Cezanne": everything is procedural (vizshape and
# custom geometry), no external files.
# Martwa natura w duchu Cezanne'a: wszystko proceduralne, bez plikow zewnetrznych.
import math
import random

FRAME_Z = 2.0            # wall with the painting / sciana z obrazem
OPEN_W, OPEN_H = 1.8, 1.25
OPEN_CY = 1.45           # centre of the frame opening / srodek otworu ramy
TABLE_Y = 0.95           # table top inside the painting / blat stolu w obrazie
TABLE_Z = 2.45
ITEM_Y = TABLE_Y + 0.02  # where objects stand / poziom stawiania przedmiotow
SLOT_XS = [-0.625, -0.375, -0.125, 0.125, 0.375, 0.625]
SLOT_ZS = [FRAME_Z + 0.22, FRAME_Z + 0.42, FRAME_Z + 0.62]
SHELF_XS = [1.15, 1.35, 1.55, 1.75]
SHELF_Y = 0.95
SHELF_Z = FRAME_Z - 0.17
MAX_COPIES = 3
AXIS_SECONDS = 3.0

# Drying paint: (start second, marker code, marker name, label, gloss, move time)
# Schnaca farba: (sekunda startu, kod, nazwa markera, etykieta, polysk, czas ruchu)
PAINT_STAGES = [
    (0,   40, 'PAINT_WET',     u'mokra',   1.00, 0.5),
    (120, 41, 'PAINT_TACKY',   u'lepka',   0.55, 1.2),
    (210, 42, 'PAINT_SETTING', u'zastyga', 0.25, 2.0),
    (255, 43, 'PAINT_DRY',     u'sucha',   0.00, None),
]
PAINT_TEXT = [
    u'Farba jest mokra. Wszystko jeszcze mo\u017cna zmieni\u0107.',
    u'Farba g\u0119stnieje. Przedmioty poruszaj\u0105 si\u0119 wolniej.',
    u'Farba zastyga. Mo\u017cna przesun\u0105\u0107 tylko o jedno pole.',
    u'Farba wysch\u0142a. Obraz zostaje taki, jaki jest.',
]
INTRO_TEXT = (u'DeadArt Simulator\n'
              u'Obraz jest \u015bwie\u017co namalowany. Farba schnie.\n'
              u'Kiedy wyschnie, obraz zostanie taki, jaki b\u0119dzie.\n'
              u'ENTER / A \u2013 start   R \u2013 od nowa   ESC \u2013 wyj\u015bcie')
END_TEXT = (u'Koniec. Farba wysch\u0142a, obraz jest gotowy.\n'
            u'R \u2013 od nowa   ESC \u2013 wyj\u015bcie')
HELP_TEXT = (u'Klik / spust: wybierz i od\u0142\u00f3\u017c   Q: duplikuj   '
             u'X: poza ram\u0119   S: o\u015b symetrii   R: od nowa   ESC: wyj\u015bcie')


def no_pick(node):
    # Exclude helper geometry from picking / Wylacz z wybierania.
    for flag in ('INTERSECTION', 'PICKING'):
        try:
            node.disable(getattr(viz, flag))
        except Exception:
            pass


def box(size, pos, color, pickable=False):
    node = vizshape.addBox(size=size)
    node.setPosition(pos)
    node.color(color)
    if not pickable:
        no_pick(node)
    return node


GRAPHITE = [0.13, 0.13, 0.14]
PAPER = [0.97, 0.96, 0.93]


def outline(segments, width=2.0):
    """Graphite pencil lines / Grafitowe linie olowka."""
    viz.startLayer(viz.LINES)
    try:
        viz.linewidth(width)
    except Exception:
        pass
    viz.vertexColor(*GRAPHITE)
    for a, b in segments:
        viz.vertex(*a)
        viz.vertex(*b)
    node = viz.endLayer()
    try:
        node.disable(viz.LIGHTING)
    except Exception:
        pass
    no_pick(node)
    return node


def sketch_box(size, pos):
    """Sketch-style box: flat white fill + graphite edges (everything outside the
    painting). Szkicowa bryla: biale wypelnienie + grafitowe krawedzie."""
    node = box(size, pos, PAPER)
    try:
        node.disable(viz.LIGHTING)
    except Exception:
        pass
    hx, hy, hz = size[0] / 2.0, size[1] / 2.0, size[2] / 2.0
    cx, cy, cz = pos
    c = [[cx + sx * hx, cy + sy * hy, cz + sz * hz]
         for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    edges = [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7),
             (0, 4), (1, 5), (2, 6), (3, 7)]
    outline([(c[a], c[b]) for a, b in edges])
    return node


def lathe(profile, segments=28):
    """Surface of revolution from (radius, height) points, like a potter's wheel.
    Bryla obrotowa z profilu (promien, wysokosc), jak na kole garncarskim."""
    n = len(profile)
    rings = []
    for i, (r, y) in enumerate(profile):
        r0, y0 = profile[max(i - 1, 0)]
        r1, y1 = profile[min(i + 1, n - 1)]
        dr, dy = r1 - r0, y1 - y0
        length = math.hypot(dr, dy) or 1.0
        rings.append((r, y, dy / length, -dr / length))
    viz.startLayer(viz.TRIANGLES)
    for i in range(n - 1):
        for j in range(segments):
            a0 = 2 * math.pi * j / segments
            a1 = 2 * math.pi * (j + 1) / segments
            quad = [(i, a0), (i + 1, a0), (i + 1, a1), (i, a1)]
            for k in (0, 1, 2, 0, 2, 3):
                ring, angle = quad[k]
                r, y, nr, ny = rings[ring]
                c, s = math.cos(angle), math.sin(angle)
                viz.normal(nr * c, ny, nr * s)
                viz.vertex(r * c, y, r * s)
    node = viz.endLayer()
    node.disable(viz.CULL_FACE)
    return node


def make_cloth(width, depth, nx=30, nz=14):
    """Crumpled white tablecloth (Cezanne's favourite) / Pomiety bialy obrus."""
    def h(x, z):
        return (0.009 * math.sin(x * 9 + z * 3) + 0.006 * math.sin(z * 17 - x * 5)
                + 0.004 * math.sin((x + z) * 23))

    def colour(x, z):
        v = 0.06 * math.sin(x * 13 + z * 7) + 0.04 * math.sin(z * 29)
        return [0.86 + v, 0.87 + v, 0.92 + v * 0.5]

    viz.startLayer(viz.TRIANGLES)
    for i in range(nx):
        for j in range(nz):
            cell = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            for k in (0, 1, 2, 0, 2, 3):
                ci, cj = cell[k]
                x = -width / 2 + width * ci / nx
                z = -depth / 2 + depth * cj / nz
                e = 0.01
                dx = (h(x + e, z) - h(x - e, z)) / (2 * e)
                dz = (h(x, z + e) - h(x, z - e)) / (2 * e)
                ln = math.sqrt(dx * dx + 1 + dz * dz)
                viz.vertexColor(*colour(x, z))
                viz.normal(-dx / ln, 1 / ln, -dz / ln)
                viz.vertex(x, h(x, z), z)
    node = viz.endLayer()
    node.disable(viz.CULL_FACE)
    return node


# --- Room, wall with opening, frame / Sala, sciana z otworem, rama ---
viz.clearcolor(*PAPER)
try:
    viz.MainView.getHeadLight().disable()
except Exception:
    pass
key_light = viz.addLight()
key_light.position(-1.0, 1.5, -0.6, 0)   # directional, from the left / z lewej
key_light.color([1.0, 0.93, 0.82])
key_light.intensity(1.0)
fill_light = viz.addLight()
fill_light.position(1.0, 0.6, -1.0, 0)
fill_light.color([0.45, 0.48, 0.58])
fill_light.intensity(0.55)

# Only the painting (and later Emil) are in colour; the room is a pencil sketch.
# Tylko obraz (i pozniej Emil) sa kolorowe; sala jest szkicem olowkiem.
sketch_box([8, 0.1, 8], [0, -0.05, 1])                                     # floor
outline([([x, 0.001, -3], [x, 0.001, FRAME_Z]) for x in range(-4, 5)]
        + [([-4, 0.001, z], [4, 0.001, z]) for z in (-3, -2, -1, 0, 1)], 1.0)
left_w = 4 - OPEN_W / 2
sketch_box([left_w, 3.5, 0.06], [-(OPEN_W / 2 + left_w / 2), 1.75, FRAME_Z])
sketch_box([left_w, 3.5, 0.06], [OPEN_W / 2 + left_w / 2, 1.75, FRAME_Z])
top_h = 3.5 - (OPEN_CY + OPEN_H / 2)
sketch_box([OPEN_W, top_h, 0.06], [0, OPEN_CY + OPEN_H / 2 + top_h / 2, FRAME_Z])
bottom_h = OPEN_CY - OPEN_H / 2
sketch_box([OPEN_W, bottom_h, 0.06], [0, bottom_h / 2, FRAME_Z])

# Inside the painting: dark studio corner / Wnetrze obrazu: ciemny kat pracowni
UMBER = [0.22, 0.17, 0.12]
box([2.0, 1.6, 0.05], [0, OPEN_CY, FRAME_Z + 0.95], UMBER)
box([0.05, 1.6, 1.0], [-1.0, OPEN_CY, FRAME_Z + 0.47], [0.19, 0.15, 0.11])
box([0.05, 1.6, 1.0], [1.0, OPEN_CY, FRAME_Z + 0.47], [0.19, 0.15, 0.11])
box([1.75, 0.05, 0.78], [0, TABLE_Y - 0.025, TABLE_Z], [0.45, 0.28, 0.15])  # table top
box([1.75, 0.35, 0.05], [0, TABLE_Y - 0.2, FRAME_Z + 0.07], [0.36, 0.22, 0.12])
cloth = make_cloth(1.55, 0.7)
cloth.setPosition([0.05, TABLE_Y + 0.002, TABLE_Z])
no_pick(cloth)

GOLD = [0.78, 0.60, 0.25]
fw = 0.11
for size, pos in [
        ([OPEN_W + 2 * fw, fw, 0.06], [0, OPEN_CY + OPEN_H / 2 + fw / 2, FRAME_Z - 0.04]),
        ([OPEN_W + 2 * fw, fw, 0.06], [0, OPEN_CY - OPEN_H / 2 - fw / 2, FRAME_Z - 0.04]),
        ([fw, OPEN_H, 0.06], [-(OPEN_W / 2 + fw / 2), OPEN_CY, FRAME_Z - 0.04]),
        ([fw, OPEN_H, 0.06], [OPEN_W / 2 + fw / 2, OPEN_CY, FRAME_Z - 0.04])]:
    part = box(size, pos, GOLD)
    part.specular([0.6, 0.5, 0.3])
    part.shininess(40)

# Paint blob in the frame corner: dries together with the painting.
# Kleks farby w rogu ramy: schnie razem z obrazem.
blob = vizshape.addSphere(radius=0.035, slices=16, stacks=12)
blob.setScale([1.3, 1.0, 0.35])
blob.setPosition([OPEN_W / 2 + fw / 2, OPEN_CY - OPEN_H / 2 - fw / 2, FRAME_Z - 0.085])
blob.color([0.80, 0.25, 0.12])
no_pick(blob)

# Shelf "outside the frame" / Polka "poza rama"
sketch_box([0.85, 0.03, 0.22], [sum(SHELF_XS) / 4, SHELF_Y - 0.015, SHELF_Z])

# Symmetry axis / Os symetrii
axis_line = box([0.006, 0.9, 0.006], [0, TABLE_Y + 0.45, TABLE_Z], [1.0, 0.95, 0.7])
axis_line.emissive([1.0, 0.95, 0.7])
axis_line.visible(False)

info_text = viz.addText(INTRO_TEXT, parent=viz.WORLD)
info_text.alignment(viz.ALIGN_CENTER_BOTTOM)
info_text.setPosition([0, OPEN_CY + OPEN_H / 2 + fw + 0.08, FRAME_Z - 0.06])
info_text.setScale([0.055, 0.055, 0.055])
info_text.color(GRAPHITE)
no_pick(info_text)
paint_text = viz.addText('', parent=viz.WORLD)
paint_text.alignment(viz.ALIGN_CENTER_TOP)
paint_text.setPosition([0, OPEN_CY - OPEN_H / 2 - fw - 0.05, FRAME_Z - 0.06])
paint_text.setScale([0.045, 0.045, 0.045])
paint_text.color(GRAPHITE)
no_pick(paint_text)
help_text = viz.addText(HELP_TEXT, parent=viz.SCREEN)
help_text.alignment(viz.ALIGN_CENTER_BOTTOM)
help_text.setPosition([0.5, 0.02, 0])
help_text.fontSize(18)
help_text.color(GRAPHITE)


# --- Slots and objects / Pola i przedmioty ---
pick_map = {}


class Slot(object):
    def __init__(self, pos, in_frame):
        self.pos = pos
        self.in_frame = in_frame
        self.occupant = None
        self.disc = vizshape.addCylinder(height=0.004, radius=0.07, slices=24)
        self.disc.setPosition([pos[0], pos[1] + 0.004, pos[2]])
        self.disc.color([0.95, 0.9, 0.6])
        self.disc.alpha(0.35)
        self.disc.visible(False)
        pick_map[self.disc] = self


frame_slots = [Slot([x, ITEM_Y, z], True) for z in SLOT_ZS for x in SLOT_XS]
shelf_slots = [Slot([x, SHELF_Y, SHELF_Z], False) for x in SHELF_XS]
all_slots = frame_slots + shelf_slots


def build_apple(color):
    body = vizshape.addSphere(radius=0.045, slices=20, stacks=14)
    body.setScale([1.0, 0.88, 1.0])
    body.setPosition([0, 0.04, 0])
    body.color(color)
    stem = vizshape.addCylinder(height=0.022, radius=0.004)
    stem.setPosition([0.004, 0.085, 0])
    stem.setEuler([0, 0, 12])
    stem.color([0.30, 0.20, 0.10])
    return [(body, color), (stem, [0.30, 0.20, 0.10])]


def build_peach(color):
    body = vizshape.addSphere(radius=0.046, slices=20, stacks=14)
    body.setScale([1.0, 0.95, 0.97])
    body.setPosition([0, 0.044, 0])
    body.color(color)
    return [(body, color)]


def build_lemon(color):
    body = vizshape.addSphere(radius=0.034, slices=20, stacks=14)
    body.setScale([1.4, 0.92, 0.92])
    body.setPosition([0, 0.031, 0])
    body.color(color)
    return [(body, color)]


def build_jug(color):
    body = lathe([(0, 0), (0.05, 0), (0.066, 0.04), (0.071, 0.09), (0.057, 0.15),
                  (0.036, 0.19), (0.04, 0.22), (0.047, 0.232)])
    body.color(color)
    band = lathe([(0.0712, 0.075), (0.0715, 0.09), (0.069, 0.105)])
    band.color([0.25, 0.35, 0.60])
    handle = vizshape.addBox(size=[0.012, 0.12, 0.022])
    handle.setPosition([-0.085, 0.135, 0])
    handle.setEuler([0, 0, -12])
    handle.color(color)
    return [(body, color), (band, [0.25, 0.35, 0.60]), (handle, color)]


def build_jar(color):
    body = lathe([(0, 0), (0.06, 0), (0.066, 0.02), (0.066, 0.16), (0.05, 0.18),
                  (0.05, 0.2)])
    body.color(color)
    return [(body, color)]


def build_cup(color):
    saucer = vizshape.addCylinder(height=0.008, radius=0.065, slices=28)
    saucer.setPosition([0, 0.004, 0])
    saucer.color(color)
    cup = lathe([(0, 0), (0.03, 0), (0.04, 0.02), (0.046, 0.065)])
    cup.setPosition([0, 0.008, 0])
    cup.color(color)
    return [(saucer, color), (cup, color)]


# kind, builder, base colour, round? (round objects will roll in Zad 2)
# rodzaj, funkcja, kolor, okragly? (okragle beda sie turlac w Zad 2)
ITEM_TYPES = [
    ('apple_red',    build_apple, [0.74, 0.18, 0.10], True),
    ('apple_green',  build_apple, [0.70, 0.70, 0.26], True),
    ('apple_orange', build_apple, [0.86, 0.46, 0.15], True),
    ('peach',        build_peach, [0.93, 0.60, 0.42], True),
    ('lemon',        build_lemon, [0.95, 0.82, 0.25], True),
    ('jug',          build_jug,   [0.86, 0.84, 0.76], False),
    ('jar',          build_jar,   [0.45, 0.31, 0.18], False),
    ('cup',          build_cup,   [0.90, 0.90, 0.86], False),
]
# Deliberately uneven start / Celowo nierowny uklad poczatkowy
START_SLOTS = [1, 9, 4, 14, 16, 12, 7, 3]


class Item(object):
    def __init__(self, kind, builder, color, is_round, origin=None):
        self.kind = kind
        self.builder = builder
        self.color = color
        self.is_round = is_round
        self.origin = origin            # original item for copies / oryginal kopii
        self.copies = 0
        self.group = viz.addGroup()
        self.parts = builder(color)
        for node, _ in self.parts:
            node.setParent(self.group)
            pick_map[node] = self
        self.slot = None
        self.in_frame = True

    def place(self, slot):
        if self.slot is not None:
            self.slot.occupant = None
        self.slot = slot
        slot.occupant = self
        self.group.setPosition(slot.pos)
        self.set_in_frame(slot.in_frame)

    def set_in_frame(self, in_frame):
        self.in_frame = in_frame
        for node, color in self.parts:
            if in_frame:
                node.color(color)
            else:
                node.color([0.93, 0.93, 0.92])   # white sketch / bialy szkic
        apply_gloss_to(self)

    def remove(self):
        if self.slot is not None:
            self.slot.occupant = None
        for node, _ in self.parts:
            pick_map.pop(node, None)
        self.group.remove()


items = []
selected = None
paint_index = 0
axis_until = 0.0
session_state = 'INTRO'   # INTRO, RUN, DONE

select_ring = vizshape.addCylinder(height=0.004, radius=0.085, slices=28)
select_ring.color([1.0, 0.85, 0.3])
select_ring.emissive([0.6, 0.45, 0.1])
select_ring.visible(False)
no_pick(select_ring)


def current_gloss():
    return PAINT_STAGES[paint_index][4]


def apply_gloss_to(item):
    g = current_gloss() if item.in_frame else 0.0
    for node, _ in item.parts:
        node.specular([g, g, g])
        node.shininess(90 if g > 0 else 1)


def apply_paint_stage():
    g = current_gloss()
    for item in items:
        apply_gloss_to(item)
    cloth.specular([g * 0.6] * 3)
    cloth.shininess(60 if g > 0 else 1)
    blob.specular([g, g, g])
    blob.shininess(120 if g > 0 else 1)
    dry = [0.80, 0.25, 0.12]
    blob.color([c * (0.6 + 0.4 * g) for c in dry])
    paint_text.message(u'Farba: ' + PAINT_STAGES[paint_index][3] + u'\n'
                       + PAINT_TEXT[paint_index])


def build_items():
    for (kind, builder, color, is_round), slot_index in zip(ITEM_TYPES, START_SLOTS):
        item = Item(kind, builder, color, is_round)
        item.place(frame_slots[slot_index])
        items.append(item)


def show_free_slots(show):
    for slot in all_slots:
        slot.disc.visible(bool(show) and slot.occupant is None)


def select(item):
    global selected
    selected = None if selected is item else item
    select_ring.visible(selected is not None)
    show_free_slots(selected is not None)


def interactive():
    return session_state == 'RUN' and PAINT_STAGES[paint_index][5] is not None


def move_to(item, slot):
    if slot.occupant is not None or not interactive():
        return
    stage = PAINT_STAGES[paint_index]
    if stage[2] == 'PAINT_SETTING':
        dx = abs(slot.pos[0] - item.slot.pos[0])
        dz = abs(slot.pos[2] - item.slot.pos[2])
        if slot.in_frame != item.in_frame or dx > 0.3 or dz > 0.25:
            info_text.message(u'Farba zastyga: tylko o jedno pole.')
            return
    was_in_frame = item.in_frame
    old_slot = item.slot
    old_slot.occupant = None
    item.slot = slot
    slot.occupant = item
    item.group.endAction()
    item.group.runAction(vizact.moveTo(slot.pos, time=stage[5],
                                       interpolate=vizact.easeInOut))
    item.set_in_frame(slot.in_frame)
    if was_in_frame and not slot.in_frame:
        marker(21, 'OUT_OF_FRAME')
    else:
        marker(20, 'MOVE')
    select(None)


def on_pick(node):
    if not interactive():
        return
    target = pick_map.get(node)
    if isinstance(target, Item):
        select(target)
    elif isinstance(target, Slot) and selected is not None:
        move_to(selected, target)


def desktop_click():
    if mode != 'DESKTOP':
        return
    info = viz.pick(info=True)
    if info.valid:
        on_pick(info.object)


def gaze_select():
    # VR: head-gaze ray + right trigger (no eye tracker needed).
    # VR: promien wzroku glowy + prawy spust (bez eye trackera).
    pos = viz.MainView.getPosition()
    yaw, pitch, _ = viz.MainView.getEuler()
    y, p = math.radians(yaw), math.radians(pitch)
    d = [math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p)]
    end = [pos[i] + d[i] * 6 for i in range(3)]
    info = viz.intersect(pos, end)
    if info.valid:
        on_pick(info.object)


def duplicate():
    if selected is None or not interactive():
        return
    origin = selected.origin or selected
    if origin.copies >= MAX_COPIES:
        info_text.message(u'Tego przedmiotu jest ju\u017c wystarczaj\u0105co du\u017co.')
        return
    free = [s for s in frame_slots if s.occupant is None]
    if not free:
        return
    sp = selected.slot.pos
    free.sort(key=lambda s: (s.pos[0] - sp[0]) ** 2 + (s.pos[2] - sp[2]) ** 2)
    # A copy is never identical / Kopia nigdy nie jest identyczna
    tint = [min(1.0, max(0.0, c * random.uniform(0.88, 1.1))) for c in origin.color]
    copy = Item(origin.kind, origin.builder, tint, origin.is_round, origin)
    copy.place(free[0])
    origin.copies += 1
    items.append(copy)
    marker(22, 'DUPLICATE')
    select(None)


def out_of_frame():
    if selected is None or not selected.in_frame:
        return
    free = [s for s in shelf_slots if s.occupant is None]
    if free:
        move_to(selected, free[0])


def show_axis():
    global axis_until
    if interactive():
        axis_until = time.monotonic() + AXIS_SECONDS
        axis_line.visible(True)


def scene_start():
    global session_state, paint_index
    session_state = 'RUN'
    paint_index = 0
    apply_paint_stage()
    info_text.message(u'Uk\u0142adaj kompozycj\u0119 tak, jak lubisz. Farba schnie.')
    marker(40, 'PAINT_WET')


def scene_end():
    global session_state
    session_state = 'DONE'
    select(None)
    info_text.message(END_TEXT)


def scene_reset():
    global session_state, paint_index, axis_until
    select(None)
    for item in list(items):
        item.group.endAction()
        if item.origin is not None:
            item.remove()
            items.remove(item)
        else:
            item.copies = 0
    for slot in all_slots:
        slot.occupant = None
    for item, slot_index in zip(items, START_SLOTS):
        item.slot = None
        item.place(frame_slots[slot_index])
    session_state = 'INTRO'
    paint_index = 0
    axis_until = 0.0
    axis_line.visible(False)
    apply_paint_stage()
    info_text.message(INTRO_TEXT)


def scene_update(elapsed):
    global paint_index
    if selected is not None:
        p = selected.group.getPosition()
        select_ring.setPosition([p[0], p[1] + 0.003, p[2]])
    if axis_until and time.monotonic() > axis_until:
        axis_line.visible(False)
    if session_state != 'RUN' or elapsed is None:
        return
    while (paint_index + 1 < len(PAINT_STAGES)
           and elapsed >= PAINT_STAGES[paint_index + 1][0]):
        paint_index += 1
        stage = PAINT_STAGES[paint_index]
        marker(stage[1], stage[2])
        apply_paint_stage()
        info_text.message(PAINT_TEXT[paint_index])
        if stage[5] is None:
            select(None)


build_items()
apply_paint_stage()

if mode == 'VR':
    reticle = vizshape.addSphere(radius=0.006)
    reticle.color([1.0, 0.9, 0.5])
    reticle.emissive([1.0, 0.9, 0.5])
    no_pick(reticle)
    reticle_link = viz.link(viz.MainView, reticle)
    reticle_link.preTrans([0, 0, 1.5])

vizact.onmousedown(viz.MOUSEBUTTON_LEFT, desktop_click)
vizact.onkeydown('q', duplicate)
vizact.onkeydown('x', out_of_frame)
vizact.onkeydown('s', show_axis)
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
    if not closing and started is None and session_state == 'INTRO':
        started = time.monotonic()
        marker(1,'START')
        scene_start()  # DeadArt Simulator

def end():
    global started
    if started is not None:
        started = None
        marker(2,'END')
        scene_end()  # DeadArt Simulator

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
    scene_reset()  # DeadArt Simulator: initial layout / uklad poczatkowy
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
    scene_update(None if started is None else time.monotonic() - started)
    if started is not None and time.monotonic() - started >= SESSION_SECONDS:
        end()

buttons = ControllerButtons(display, [
    ('CONTROLLER_A_BUTTON',start),
    ('CONTROLLER_TRIGGER_BUTTON',gaze_select),  # DeadArt: select / wybor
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
print('ENTER/A: START | click/trigger: select | Q: duplicate | X: out of frame | S: axis | SPACE: TEST | E/B: END | R: RESET | HOME: view | ESC: exit')
