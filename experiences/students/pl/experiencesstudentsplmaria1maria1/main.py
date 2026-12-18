
# -*- coding: utf-8 -*-
# ==========================================================
# GARDEN OF THOUGHTS  -  wersja rozszerzona (Vizard)
# ----------------------------------------------------------
# Co nowego wzgledem poprzedniej wersji:
#  * tekstury generowane proceduralnie (trawa, kora, liscie, woda,
#    kamien, niebo) - zapisywane do folderu "_tekstury" (jednorazowo)
#  * realistyczne drzewa: korzenie, rozszerzony pien z kora, galezie,
#    korona z wielu kep lisci + sosny z warstw stozkow
#  * mgla, niebo z gradientem, ksiezyc, gwiazdy, wzgorza w tle
#  * rzeka jako gladka krzywa (spline), plynaca woda, kamienie, lilie,
#    mostek
#  * magia: swietliki, spadajace platki, swiecace grzyby i kwiaty,
#    poswiata wokol obrazow, slad swiatla za lodeczka
#  * dokladniejsza logika: lodeczka zawsze startuje od poczatku rzeki,
#    refleksja wymaga chwili bezruchu przy obrazie, koniec sesji po
#    5 uwolnionych myslach, komunikaty na ekranie (+ print jak wczesniej)
#
# Sterowanie: strzalki lub W/A/S/D (chodzenie), Q/E (obrot),
# mysz (rozgladanie - domyslna nawigacja Vizarda), SPACJA (uwolnij mysl)
# ==========================================================

import viz
import vizshape
import vizact
import vizmat
import math
import os
import random
import struct
import zlib
import bisect

# ----------------------------------------------------------
# KONFIGURACJA
# ----------------------------------------------------------
BASE = os.path.dirname(os.path.abspath(__file__))
PHOTO_FOLDER = os.path.join(BASE, "zdjecia")
TEX_FOLDER = os.path.join(BASE, "_tekstury")

photo_files = [
    "zdjecie1.jpg",
    "zdjecie2.jpg",
    "zdjecie3.jpg",
    "zdjecie4.jpg",
    "zdjecie5.jpg"
]

photo_positions = [
    [-5.0, 1.8, 2.0],
    [-2.5, 1.8, 4.0],
    [0.0, 1.8, 5.0],
    [2.5, 1.8, 4.0],
    [5.0, 1.8, 2.0]
]
NUM_PHOTOS = len(photo_positions)

# Kolory poswiaty przypisane do obrazow (i do swiatla lodeczki)
FRAME_COLORS = [
    [1.00, 0.75, 0.45],
    [0.55, 0.85, 1.00],
    [0.85, 0.60, 1.00],
    [0.60, 1.00, 0.75],
    [1.00, 0.60, 0.70]
]

EYE_HEIGHT = 1.7
WALK_SPEED = 2.0          # m/s
TURN_SPEED = 70.0         # stopnie/s (Q/E)
WORLD_LIMIT = 13.0        # granica spaceru (kwadrat +-)
PROXIMITY = 3.0           # odleglosc aktywacji obrazu [m]
DWELL_TIME = 4.0          # ile sekund bezruchu przed obrazem
STILL_SPEED = 0.35        # ponizej tej predkosci [m/s] = "stoi"
BOAT_SPEED = 1.3          # m/s
WATER_Y = 0.04
END_AFTER_ALL_PHOTOS = True

FOG_COLOR = [0.05, 0.09, 0.13]
FOCUS_POINT = [0.0, 1.8, -4.0]   # w ta strone patrza obrazy

rng = random.Random(7)    # staly seed = ten sam ogrod za kazdym razem


# ----------------------------------------------------------
# POMOCNICZE FUNKCJE MATEMATYCZNE
# ----------------------------------------------------------
def lerp(a, b, t):
    return a + (b - a) * t


def lerp_col(c1, c2, t):
    return [lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t), lerp(c1[2], c2[2], t)]


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


# ----------------------------------------------------------
# GENEROWANIE TEKSTUR (czysty Python, zapis PNG bez zewnetrznych bibliotek)
# ----------------------------------------------------------
def write_png(path, width, height, rows, channels):
    raw = bytearray()
    for r in rows:
        raw.append(0)
        raw.extend(r)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    ctype = 6 if channels == 4 else 2
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, ctype, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    f = open(path, "wb")
    f.write(png)
    f.close()


class Noise(object):
    """Szum wartosciowy, kafelkowalny (calkowite czestotliwosci <= 64)."""

    def __init__(self, seed, size=64):
        r = random.Random(seed)
        self.g = [[r.random() for _ in range(size)] for _ in range(size)]

    def value(self, u, v, fx, fy):
        px = u * fx
        py = v * fy
        x0 = int(math.floor(px))
        y0 = int(math.floor(py))
        tx = px - x0
        ty = py - y0
        tx = tx * tx * (3.0 - 2.0 * tx)
        ty = ty * ty * (3.0 - 2.0 * ty)
        xa = x0 % fx
        xb = (x0 + 1) % fx
        ya = y0 % fy
        yb = (y0 + 1) % fy
        g = self.g
        top = lerp(g[ya][xa], g[ya][xb], tx)
        bot = lerp(g[yb][xa], g[yb][xb], tx)
        return lerp(top, bot, ty)

    def fbm(self, u, v, fx, fy, octaves):
        total = 0.0
        amp = 1.0
        norm = 0.0
        for o in range(octaves):
            total += amp * self.value(u, v, fx * (2 ** o), fy * (2 ** o))
            norm += amp
            amp *= 0.5
        return total / norm


def build_grass():
    n = Noise(1)
    W = H = 128
    rows = []
    for y in range(H):
        row = bytearray()
        for x in range(W):
            u = x / float(W)
            v = y / float(H)
            k = clamp(n.fbm(u, v, 4, 4, 3) * 0.65 + n.fbm(u, v, 16, 16, 2) * 0.35, 0, 1)
            c = lerp_col([18, 40, 26], [62, 104, 52], k)
            row.extend([int(c[0]), int(c[1]), int(c[2])])
        rows.append(row)
    return W, H, rows, 3


def build_bark():
    n = Noise(2)
    W = H = 128
    rows = []
    for y in range(H):
        row = bytearray()
        for x in range(W):
            u = x / float(W)
            v = y / float(H)
            a = n.fbm(u, v, 8, 2, 3)
            ridge = 0.5 + 0.5 * math.sin(2 * math.pi * (u * 10 + 0.8 * a))
            k = clamp(0.55 * a + 0.45 * ridge, 0, 1)
            c = lerp_col([36, 25, 17], [114, 82, 54], k)
            row.extend([int(c[0]), int(c[1]), int(c[2])])
        rows.append(row)
    return W, H, rows, 3


def build_leaves():
    n = Noise(3)
    r = random.Random(33)
    W = H = 128
    rows = []
    for y in range(H):
        row = bytearray()
        for x in range(W):
            u = x / float(W)
            v = y / float(H)
            a = n.fbm(u, v, 6, 6, 3)
            b = n.fbm(u, v, 24, 24, 1)
            c = lerp_col([14, 48, 30], [72, 132, 72], a)
            if b > 0.72:
                c = lerp_col(c, [150, 200, 110], (b - 0.72) * 2.5)
            s = r.randint(-8, 8)
            row.extend([int(clamp(c[0] + s, 0, 255)),
                        int(clamp(c[1] + s, 0, 255)),
                        int(clamp(c[2] + s, 0, 255))])
        rows.append(row)
    return W, H, rows, 3


def build_water():
    n = Noise(4)
    W = H = 128
    rows = []
    for y in range(H):
        row = bytearray()
        for x in range(W):
            u = x / float(W)
            v = y / float(H)
            a = n.fbm(u, v, 4, 4, 2)
            rip = 0.5 + 0.5 * math.sin(2 * math.pi * (3 * v + 1.5 * a))
            k = clamp(rip * 0.6 + a * 0.4, 0, 1)
            c = lerp_col([14, 70, 100], [44, 135, 165], k)
            if rip > 0.93:
                c = [min(255, c[0] + 60), min(255, c[1] + 80), min(255, c[2] + 80)]
            row.extend([int(c[0]), int(c[1]), int(c[2])])
        rows.append(row)
    return W, H, rows, 3


def build_stone():
    n = Noise(5)
    W = H = 128
    rows = []
    for y in range(H):
        row = bytearray()
        for x in range(W):
            u = x / float(W)
            v = y / float(H)
            k = n.fbm(u, v, 6, 6, 3)
            c = lerp_col([66, 72, 82], [140, 144, 150], k)
            row.extend([int(c[0]), int(c[1]), int(c[2])])
        rows.append(row)
    return W, H, rows, 3


def build_glow():
    W = H = 64
    rows = []
    for y in range(H):
        row = bytearray()
        for x in range(W):
            d = math.sqrt((x - 31.5) ** 2 + (y - 31.5) ** 2) / 32.0
            a = max(0.0, 1.0 - d) ** 2.2
            row.extend([255, 255, 255, int(255 * a)])
        rows.append(row)
    return W, H, rows, 4


def build_blade():
    W, H = 32, 64
    blades = [(8, -4, 0.75, 2.2), (13, -1, 1.0, 2.4), (17, 3, 0.9, 2.2),
              (22, 6, 0.7, 2.0), (11, 5, 0.55, 1.8)]
    rows = []
    for py in range(H):
        row = bytearray()
        hf = (H - 1 - py) / float(H - 1)
        for px in range(W):
            alpha = 0
            col = [30, 80, 40]
            for bx, lean, bh, w0 in blades:
                if hf <= bh:
                    t = hf / bh
                    cx = bx + lean * t * t
                    w = w0 * (1 - t) + 0.35
                    if abs(px - cx) <= w:
                        alpha = 255
                        col = lerp_col([20, 60, 30], [120, 190, 90], t)
            row.extend([int(col[0]), int(col[1]), int(col[2]), alpha])
        rows.append(row)
    return W, H, rows, 4


def build_sky():
    W, H = 4, 256
    stops = [(0.00, [5, 8, 26]), (0.30, [14, 26, 62]), (0.46, [58, 62, 108]),
             (0.50, [70, 80, 120]), (0.54, [24, 38, 52]), (1.00, [8, 16, 22])]
    rows = []
    for y in range(H):
        s = y / float(H - 1)
        c = stops[-1][1]
        for i in range(len(stops) - 1):
            if stops[i][0] <= s <= stops[i + 1][0]:
                t = (s - stops[i][0]) / (stops[i + 1][0] - stops[i][0])
                c = lerp_col(stops[i][1], stops[i + 1][1], t)
                break
        row = bytearray()
        for x in range(W):
            row.extend([int(c[0]), int(c[1]), int(c[2])])
        rows.append(row)
    return W, H, rows, 3


def build_placeholder(idx):
    pal = [([240, 170, 90], [90, 40, 80]), ([110, 200, 240], [20, 50, 110]),
           ([210, 150, 250], [50, 30, 100]), ([150, 240, 190], [20, 80, 80]),
           ([250, 150, 170], [90, 30, 70])]
    c1, c2 = pal[idx % len(pal)]
    n = Noise(10 + idx)
    W = H = 128
    rows = []
    for y in range(H):
        row = bytearray()
        for x in range(W):
            u = x / float(W)
            v = y / float(H)
            k = clamp(0.5 * (u + v) + 0.35 * (n.fbm(u, v, 4, 4, 3) - 0.5), 0, 1)
            c = lerp_col(c1, c2, k)
            row.extend([int(c[0]), int(c[1]), int(c[2])])
        rows.append(row)
    return W, H, rows, 3


def ensure_texture(name, builder):
    path = os.path.join(TEX_FOLDER, name + ".png")
    if not os.path.exists(path):
        W, H, rows, ch = builder()
        write_png(path, W, H, rows, ch)
    return path


if not os.path.exists(TEX_FOLDER):
    os.makedirs(TEX_FOLDER)

print("Generuje tekstury (tylko przy pierwszym uruchomieniu)...")
TEX_PATHS = {
    "grass": ensure_texture("grass", build_grass),
    "bark": ensure_texture("bark", build_bark),
    "leaves": ensure_texture("leaves", build_leaves),
    "water": ensure_texture("water", build_water),
    "stone": ensure_texture("stone", build_stone),
    "glow": ensure_texture("glow", build_glow),
    "blade": ensure_texture("blade", build_blade),
    "sky": ensure_texture("sky", build_sky),
}
for _i in range(NUM_PHOTOS):
    TEX_PATHS["ph%d" % _i] = ensure_texture(
        "placeholder%d" % _i, lambda i=_i: build_placeholder(i))

# ----------------------------------------------------------
# START VIZARDA
# ----------------------------------------------------------
try:
    viz.setMultiSample(4)
except Exception:
    pass

viz.go()
viz.clearcolor(FOG_COLOR)

try:
    viz.MainWindow.clip(0.1, 300)
    viz.MainWindow.fov(70)
except Exception:
    pass

# Mgla - buduje glebie i klimat
try:
    viz.fogcolor(FOG_COLOR)
    viz.fog(0.03)
except Exception:
    pass

# Oswietlenie: przyciemniona latarka + swiatlo ksiezyca
try:
    head = viz.MainView.getHeadLight()
    head.color([0.45, 0.52, 0.70])
    head.ambient([0.20, 0.24, 0.32])
except Exception:
    pass
try:
    moonlight = viz.addLight()
    moonlight.position(-0.34, 0.43, 0.80, 0)
    moonlight.color([0.55, 0.65, 0.95])
    moonlight.ambient([0.10, 0.12, 0.18])
    moonlight.enable()
except Exception:
    pass

viz.MainView.setPosition([0, EYE_HEIGHT, -7])
viz.MainView.lookAt([0, 1.5, 0])


# ----------------------------------------------------------
# WCZYTYWANIE TEKSTUR I FUNKCJE POMOCNICZE SCENY
# ----------------------------------------------------------
def load_tex(path, repeat=False):
    t = viz.addTexture(path)
    if repeat:
        try:
            t.wrap(viz.WRAP_S, viz.REPEAT)
            t.wrap(viz.WRAP_T, viz.REPEAT)
        except Exception:
            pass
    return t


TEX = {}
for _name in ("grass", "bark", "leaves", "water", "stone", "glow", "blade", "sky"):
    TEX[_name] = load_tex(TEX_PATHS[_name], repeat=(_name in ("grass", "water", "bark", "leaves", "stone")))


def opt_disable(node, *states):
    for s in states:
        try:
            node.disable(s)
        except Exception:
            pass


def unlit(node):
    opt_disable(node, viz.LIGHTING)
    return node


def make_cyl(height, radius, top_radius=None, **kw):
    if top_radius is not None:
        try:
            return vizshape.addCylinder(height, radius, topRadius=top_radius, **kw)
        except TypeError:
            pass
    return vizshape.addCylinder(height, radius, **kw)


def textured(node, name, tint=None):
    node.texture(TEX[name])
    if tint is not None:
        node.color(tint)
    return node


def add_glow(pos, size, color, alpha=1.0, parent=None, flat=False):
    """Miekka, swiecaca poswiata (blending addytywny)."""
    if parent is not None:
        q = viz.addTexQuad(parent=parent, size=[size, size])
    else:
        q = viz.addTexQuad(size=[size, size])
    q.texture(TEX["glow"])
    q.setPosition(pos)
    q.color(color)
    q.alpha(alpha)
    opt_disable(q, viz.LIGHTING, viz.CULL_FACE, viz.DEPTH_WRITE)
    try:
        q.blendFunc(viz.GL_SRC_ALPHA, viz.GL_ONE)
    except Exception:
        pass
    if flat:
        q.setEuler([0, 90, 0])
    else:
        try:
            q.billboard(viz.BILLBOARD_VIEW)
        except Exception:
            pass
    return q


# ----------------------------------------------------------
# NIEBO, KSIEZYC, GWIAZDY, WZGORZA
# ----------------------------------------------------------
sky = vizshape.addSphere(radius=90, slices=32, stacks=32)
sky.texture(TEX["sky"])
sky.color([1, 1, 1])
opt_disable(sky, viz.LIGHTING, viz.CULL_FACE, viz.FOG)

MOON_POS = [-30, 38, 70]
moon = vizshape.addSphere(radius=4, pos=MOON_POS, color=[0.92, 0.95, 1.0])
opt_disable(moon, viz.LIGHTING, viz.FOG)
moon_halo = add_glow(MOON_POS, 38, [0.55, 0.68, 1.0], 0.55)
opt_disable(moon_halo, viz.FOG)

stars = []
for _ in range(170):
    az = rng.uniform(0, 2 * math.pi)
    el = math.radians(rng.uniform(8, 80))
    R = 84.0
    p = [R * math.cos(el) * math.sin(az), R * math.sin(el), R * math.cos(el) * math.cos(az)]
    s = add_glow(p, rng.uniform(1.2, 3.2), [0.8, 0.88, 1.0], rng.uniform(0.4, 1.0))
    opt_disable(s, viz.FOG)
    stars.append([s, rng.uniform(0, 6.28), rng.uniform(1.0, 3.0)])

# Odlegle wzgorza
for _ in range(16):
    ang = rng.uniform(0, 2 * math.pi)
    dist = rng.uniform(44, 54)
    R = rng.uniform(9, 15)
    hill = vizshape.addSphere(radius=R, slices=18, stacks=14)
    hill.setPosition([dist * math.sin(ang), -R * 0.6, dist * math.cos(ang)])
    hill.setScale([1.4, 0.75, 1.4])
    textured(hill, "grass", [0.55, 0.65, 0.8])

# ----------------------------------------------------------
# TEREN
# ----------------------------------------------------------
ground = vizshape.addPlane(size=[80, 80], axis=vizshape.AXIS_Y)
ground.texture(TEX["grass"])
ground.color([0.85, 0.95, 0.9])
try:
    _gm = vizmat.Transform()
    _gm.setScale([12, 12, 1])
    ground.texmat(_gm)
except Exception:
    pass

# ----------------------------------------------------------
# RZEKA (spline Catmull-Rom)
# ----------------------------------------------------------
river_ctrl = [(-10, -4.5), (-7, -3.2), (-4, -2.0), (-2, -2.6), (0, -3.2),
              (2, -2.6), (4, -1.8), (7, -3.2), (10, -4.5)]


def catmull(p0, p1, p2, p3, t):
    t2 = t * t
    t3 = t2 * t
    return [0.5 * ((2 * p1[i]) + (-p0[i] + p2[i]) * t +
                   (2 * p0[i] - 5 * p1[i] + 4 * p2[i] - p3[i]) * t2 +
                   (-p0[i] + 3 * p1[i] - 3 * p2[i] + p3[i]) * t3) for i in range(2)]


river = []
_ext = [river_ctrl[0]] + river_ctrl + [river_ctrl[-1]]
for i in range(1, len(_ext) - 2):
    for k in range(12):
        c = catmull(_ext[i - 1], _ext[i], _ext[i + 1], _ext[i + 2], k / 12.0)
        river.append([c[0], 0.0, c[1]])
river.append([river_ctrl[-1][0], 0.0, river_ctrl[-1][1]])


def dist_to_river(x, z):
    best = 1e9
    for p in river:
        d = math.hypot(x - p[0], z - p[2])
        if d < best:
            best = d
    return best


water_segments = []
for i in range(len(river) - 1):
    a = river[i]
    b = river[i + 1]
    dx = b[0] - a[0]
    dz = b[2] - a[2]
    length = math.sqrt(dx * dx + dz * dz)
    width = 1.3 + 0.25 * math.sin(i * 0.4)
    seg = vizshape.addBox(size=[width, 0.04, length + 0.12])
    seg.setPosition([(a[0] + b[0]) / 2.0, WATER_Y + (i % 2) * 0.002, (a[2] + b[2]) / 2.0])
    seg.setEuler([math.degrees(math.atan2(dx, dz)), 0, 0])
    textured(seg, "water", [0.8, 0.95, 1.0])
    seg.alpha(0.88)
    water_segments.append(seg)

    # kamienie brzegowe
    if i % 2 == 0 and length > 0:
        nx = dz / length
        nz = -dx / length
        for side in (-1, 1):
            off = width / 2.0 + rng.uniform(0.0, 0.25)
            r = rng.uniform(0.08, 0.2)
            st = vizshape.addSphere(radius=r, slices=10, stacks=8)
            st.setPosition([(a[0] + b[0]) / 2.0 + side * nx * off, r * 0.4,
                            (a[2] + b[2]) / 2.0 + side * nz * off])
            st.setScale([1.0, 0.7, 1.0])
            textured(st, "stone", [0.85, 0.9, 1.0])

# Lilie wodne
for _ in range(9):
    p = river[rng.randint(4, len(river) - 5)]
    ox = rng.uniform(-0.3, 0.3)
    oz = rng.uniform(-0.3, 0.3)
    pad = make_cyl(0.012, rng.uniform(0.15, 0.25), pos=[p[0] + ox, WATER_Y + 0.04, p[2] + oz],
                   color=[0.15, 0.42, 0.25])
    if rng.random() < 0.5:
        fl = vizshape.addSphere(radius=0.05, pos=[p[0] + ox, WATER_Y + 0.08, p[2] + oz],
                                color=[1.0, 0.75, 0.9])
        unlit(fl)
        add_glow([p[0] + ox, WATER_Y + 0.12, p[2] + oz], 0.5, [1.0, 0.7, 0.9], 0.45)

# Iskrzenie na wodzie
sparkles = []
for _ in range(34):
    p = river[rng.randint(0, len(river) - 1)]
    s = add_glow([p[0] + rng.uniform(-0.4, 0.4), WATER_Y + 0.06, p[2] + rng.uniform(-0.4, 0.4)],
                 rng.uniform(0.12, 0.25), [0.7, 0.9, 1.0], 0.6)
    sparkles.append([s, rng.uniform(0, 6.28), rng.uniform(1.5, 4.0)])

# Mostek (w miejscu, gdzie rzeka przecina x = 0)
bi = min(range(1, len(river) - 1), key=lambda i: abs(river[i][0]))
bx = river[bi][0]
bz = river[bi][2]
_tx = river[bi + 1][0] - river[bi - 1][0]
_tz = river[bi + 1][2] - river[bi - 1][2]
bridge = viz.addGroup()
bridge.setPosition([bx, 0, bz])
bridge.setEuler([math.degrees(math.atan2(_tx, _tz)), 0, 0])
for k in range(-7, 8):
    lx = k * 0.21
    ly = 0.10 + 0.22 * (1 - (lx / 1.55) ** 2)
    pl = vizshape.addBox(size=[0.19, 0.07, 1.25], parent=bridge, pos=[lx, ly, 0])
    textured(pl, "bark", [1.0, 0.85, 0.7])
for side in (-0.65, 0.65):
    rail = vizshape.addBox(size=[3.4, 0.05, 0.05], parent=bridge, pos=[0, 0.62, side])
    textured(rail, "bark", [1.0, 0.85, 0.7])
    for lx in (-1.5, -0.75, 0.0, 0.75, 1.5):
        ly = 0.10 + 0.22 * (1 - (lx / 1.55) ** 2)
        h = 0.62 - ly
        post = make_cyl(h, 0.035, parent=bridge, pos=[lx, ly + h / 2.0, side])
        textured(post, "bark", [1.0, 0.85, 0.7])
        if abs(lx) > 1.4:
            orb = vizshape.addSphere(radius=0.05, parent=bridge, pos=[lx, 0.68, side])
            unlit(orb)
            orb.color([1.0, 0.85, 0.55])
            add_glow([lx, 0.68, side], 0.7, [1.0, 0.8, 0.45], 0.6, parent=bridge)

# ----------------------------------------------------------
# DRZEWA
# ----------------------------------------------------------
COLLIDERS = []     # (x, z, promien)
tree_spots = []


def spot_free(x, z, margin):
    if dist_to_river(x, z) < 1.6:
        return False
    for p in photo_positions:
        if math.hypot(x - p[0], z - p[2]) < 2.2:
            return False
    for tx, tz in tree_spots:
        if math.hypot(x - tx, z - tz) < margin:
            return False
    # nie na sciezce startowej
    if abs(x) < 1.2 and -8 < z < 2:
        return False
    return True


def add_oak(x, z, s):
    g = viz.addGroup()
    g.setPosition([x, 0, z])
    g.setEuler([rng.uniform(0, 360), 0, 0])
    h = 2.6 * s

    trunk = make_cyl(h, 0.20 * s, 0.12 * s, parent=g, pos=[0, h / 2.0, 0])
    textured(trunk, "bark")
    flare = make_cyl(0.5 * s, 0.34 * s, 0.20 * s, parent=g, pos=[0, 0.25 * s, 0])
    textured(flare, "bark")

    # korzenie
    for k in range(5):
        rg = viz.addGroup(parent=g)
        rg.setPosition([0, 0.12 * s, 0])
        rg.setEuler([k * 72 + rng.uniform(-15, 15), 72, 0])
        root = make_cyl(0.8 * s, 0.07 * s, 0.02 * s, parent=rg, pos=[0, 0.4 * s, 0])
        textured(root, "bark")

    # galezie z kepami lisci na koncach
    for k in range(4):
        bg = viz.addGroup(parent=g)
        bg.setPosition([0, h * rng.uniform(0.62, 0.9), 0])
        bg.setEuler([k * 90 + rng.uniform(-25, 25), rng.uniform(38, 55), 0])
        blen = rng.uniform(1.0, 1.5) * s
        br = make_cyl(blen, 0.06 * s, 0.025 * s, parent=bg, pos=[0, blen / 2.0, 0])
        textured(br, "bark")
        tip = vizshape.addSphere(radius=0.55 * s, slices=12, stacks=10, parent=bg, pos=[0, blen, 0])
        tip.setScale([1.0, 0.8, 1.0])
        textured(tip, "leaves", [rng.uniform(0.7, 1.0), rng.uniform(0.85, 1.1), rng.uniform(0.7, 1.0)])

    # glowna korona
    for k in range(7):
        ang = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0.0, 0.9) * s
        r = rng.uniform(0.8, 1.3) * s
        ball = vizshape.addSphere(radius=r, slices=14, stacks=12, parent=g,
                                  pos=[rr * math.cos(ang), h + rng.uniform(0.0, 1.2) * s, rr * math.sin(ang)])
        ball.setScale([1.0, 0.82, 1.0])
        textured(ball, "leaves", [rng.uniform(0.7, 1.0), rng.uniform(0.85, 1.1), rng.uniform(0.7, 1.0)])

    # magiczne lampiony w koronie
    for k in range(2):
        ang = rng.uniform(0, 2 * math.pi)
        lp = [1.1 * s * math.cos(ang), h + rng.uniform(0.1, 0.8) * s, 1.1 * s * math.sin(ang)]
        orb = vizshape.addSphere(radius=0.07, parent=g, pos=lp)
        unlit(orb)
        orb.color([1.0, 0.85, 0.55])
        add_glow(lp, 0.9, [1.0, 0.8, 0.45], 0.7, parent=g)

    COLLIDERS.append((x, z, 0.4 * s))
    tree_spots.append((x, z))


def add_pine(x, z, s):
    g = viz.addGroup()
    g.setPosition([x, 0, z])
    g.setEuler([rng.uniform(0, 360), 0, 0])
    h = 2.0 * s
    trunk = make_cyl(h, 0.16 * s, 0.09 * s, parent=g, pos=[0, h / 2.0, 0])
    textured(trunk, "bark")
    for k in range(5):
        r = 1.35 * s * (1 - k * 0.17)
        cone = vizshape.addCone(radius=r, height=1.5 * s, slices=16, parent=g,
                                pos=[0, 1.1 * s + k * 0.85 * s, 0])
        textured(cone, "leaves", [0.45, 0.75, 0.7])
    COLLIDERS.append((x, z, 0.3 * s))
    tree_spots.append((x, z))


# drzewa z oryginalnego ukladu (teraz jako debowe)
for (tx, tz) in [(-7, 0), (-6, 6), (-3, 7), (3, 7), (6, 6), (7, 0), (-7, -5), (7, -5)]:
    add_oak(tx, tz, rng.uniform(1.0, 1.25))

# drzewa dodatkowe, tlo
attempts = 0
count = 0
while count < 26 and attempts < 400:
    attempts += 1
    ang = rng.uniform(0, 2 * math.pi)
    rad = rng.uniform(11, 24)
    x = rad * math.sin(ang)
    z = rad * math.cos(ang) + 2
    if not spot_free(x, z, 3.0):
        continue
    if rng.random() < 0.55:
        add_pine(x, z, rng.uniform(0.9, 1.5))
    else:
        add_oak(x, z, rng.uniform(0.9, 1.3))
    count += 1

# ----------------------------------------------------------
# TRAWA, KWIATY, GRZYBY, SCIEZKA
# ----------------------------------------------------------
def add_tuft(x, z, h):
    yaw = rng.uniform(0, 180)
    for rot in (0, 90):
        q = viz.addTexQuad(size=[h * 0.8, h])
        q.texture(TEX["blade"])
        q.setPosition([x, h / 2.0, z])
        q.setEuler([yaw + rot, 0, 0])
        opt_disable(q, viz.CULL_FACE)
        try:
            q.alphaFunc(viz.GL_GREATER, 0.4)
        except Exception:
            pass


for _ in range(260):
    x = rng.uniform(-WORLD_LIMIT - 2, WORLD_LIMIT + 2)
    z = rng.uniform(-10, 14)
    if dist_to_river(x, z) < 0.8:
        continue
    add_tuft(x, z, rng.uniform(0.35, 0.7))

# kepy trawy przy brzegach
for i in range(0, len(river), 3):
    p = river[i]
    for side in (-1, 1):
        add_tuft(p[0] + rng.uniform(-0.2, 0.2), p[2] + side * rng.uniform(0.9, 1.3), rng.uniform(0.5, 0.9))

# kwiaty (swiecace)
FLOWER_COLORS = [[1.0, 0.7, 0.85], [0.7, 0.85, 1.0], [1.0, 0.9, 0.55], [0.85, 0.7, 1.0]]
for _ in range(36):
    x = rng.uniform(-10, 10)
    z = rng.uniform(-8, 9)
    if dist_to_river(x, z) < 1.2:
        continue
    col = rng.choice(FLOWER_COLORS)
    h = rng.uniform(0.25, 0.5)
    make_cyl(h, 0.008, pos=[x, h / 2.0, z], color=[0.2, 0.5, 0.25])
    bl = vizshape.addSphere(radius=0.045, pos=[x, h, z], color=col)
    unlit(bl)
    add_glow([x, h, z], 0.35, col, 0.45)

# swiecace grzyby
for _ in range(14):
    x = rng.uniform(-11, 11)
    z = rng.uniform(-8, 10)
    if dist_to_river(x, z) < 1.2:
        continue
    sc = rng.uniform(0.8, 1.6)
    col = rng.choice([[0.5, 0.9, 1.0], [0.8, 0.6, 1.0], [0.6, 1.0, 0.8]])
    make_cyl(0.18 * sc, 0.035 * sc, 0.03 * sc, pos=[x, 0.09 * sc, z], color=[0.9, 0.88, 0.8])
    cap = vizshape.addSphere(radius=0.1 * sc, pos=[x, 0.2 * sc, z], color=col)
    cap.setScale([1.0, 0.55, 1.0])
    unlit(cap)
    add_glow([x, 0.17 * sc, z], 0.9 * sc, col, 0.5)

# kamienna sciezka od startu do mostu
for k in range(0, 16):
    z = -7.5 + k * 0.45
    if abs(z - bz) < 1.9:
        continue
    x = 0.7 * math.sin((z - bz) * 0.5)
    stone = make_cyl(0.05, rng.uniform(0.25, 0.38), pos=[x, 0.025, z])
    textured(stone, "stone", [0.9, 0.95, 1.0])

# ----------------------------------------------------------
# OBRAZY, RAMKI I MIEJSCA OBSERWACJI
# ----------------------------------------------------------
frame_halos = []
halo_alpha = [0.25] * NUM_PHOTOS

for i in range(NUM_PHOTOS):
    pos = photo_positions[i]
    col = FRAME_COLORS[i]
    dx = FOCUS_POINT[0] - pos[0]
    dz = FOCUS_POINT[2] - pos[2]
    yaw = math.degrees(math.atan2(-dx, -dz))   # przod obrazu (-z lokalne) w strone gracza

    g = viz.addGroup()
    g.setPosition(pos)
    g.setEuler([yaw, 0, 0])

    outer = vizshape.addBox(size=[2.0, 2.0, 0.14], parent=g)
    textured(outer, "bark", [1.2, 0.95, 0.65])
    inner = vizshape.addBox(size=[1.72, 1.72, 0.16], parent=g, color=[0.05, 0.04, 0.04])

    photo_path = os.path.join(PHOTO_FOLDER, photo_files[i])
    if os.path.exists(photo_path):
        photo_tex = viz.addTexture(photo_path)
        print("Wczytano: " + photo_files[i])
    else:
        photo_tex = viz.addTexture(TEX_PATHS["ph%d" % i])
        print("Brakuje zdjecia: " + photo_files[i] + " (uzyto zastepczego obrazu)")
    photo = viz.addTexQuad(parent=g, size=[1.6, 1.6], pos=[0, 0, -0.085])
    photo.texture(photo_tex)
    unlit(photo)
    opt_disable(photo, viz.CULL_FACE)

    # slupki
    for sx in (-0.7, 0.7):
        post = make_cyl(0.9, 0.07, parent=g, pos=[sx, -1.35, 0.0])
        textured(post, "bark", [1.0, 0.85, 0.7])

    # lampion na szczycie
    orb = vizshape.addSphere(radius=0.07, parent=g, pos=[0, 1.2, -0.05])
    unlit(orb)
    orb.color(col)
    add_glow([0, 1.2, -0.05], 0.9, col, 0.8, parent=g)

    # poswiata za obrazem (reaguje na zblizenie)
    halo = add_glow([0, 0, 0.25], 4.4, col, 0.25, parent=g)
    frame_halos.append(halo)

    # kamienne miejsce obserwacji
    fx = pos[0] + (-math.sin(math.radians(yaw))) * 1.9
    fz = pos[2] + (-math.cos(math.radians(yaw))) * 1.9
    vs = make_cyl(0.06, 0.6, pos=[fx, 0.03, fz])
    textured(vs, "stone", [0.9, 0.95, 1.0])
    add_glow([fx, 0.08, fz], 1.9, col, 0.35, flat=True)

    COLLIDERS.append((pos[0], pos[2], 0.9))

# ----------------------------------------------------------
# LODECZKA Z LISCIA
# ----------------------------------------------------------
i0 = 0
for _i in range(len(river)):
    if river[_i][0] >= -6.5:
        i0 = _i
        break
boat_pts = river[i0:]
boat_cum = [0.0]
for _i in range(1, len(boat_pts)):
    boat_cum.append(boat_cum[-1] + math.hypot(boat_pts[_i][0] - boat_pts[_i - 1][0],
                                              boat_pts[_i][2] - boat_pts[_i - 1][2]))
boat_total = boat_cum[-1]

boat = viz.addGroup()
hull = vizshape.addSphere(radius=0.25, slices=16, stacks=12, parent=boat)
hull.setScale([0.55, 0.14, 1.5])
textured(hull, "leaves", [1.0, 1.1, 0.8])
rim = vizshape.addSphere(radius=0.25, slices=16, stacks=12, parent=boat, pos=[0, 0.03, 0])
rim.setScale([0.40, 0.10, 1.2])
textured(rim, "leaves", [0.6, 0.9, 0.6])
lantern = vizshape.addSphere(radius=0.05, parent=boat, pos=[0, 0.2, 0.0])
unlit(lantern)
lantern.color([1.0, 0.85, 0.55])
lantern_glow = add_glow([0, 0.22, 0], 0.9, [1.0, 0.8, 0.45], 0.8, parent=boat)

# Slad swiatla
TRAIL_N = 40
trail = []
for _ in range(TRAIL_N):
    t = add_glow([0, 0, 0], 0.4, [1.0, 0.85, 0.5], 0.0)
    t.visible(viz.OFF)
    trail.append([t, 0.0, 1.6])
trail_idx = 0
trail_timer = 0.0

# ----------------------------------------------------------
# SWIETLIKI I SPADAJACE PLATKI
# ----------------------------------------------------------
motes = []
FLY_COLORS = [[1.0, 0.95, 0.5], [0.6, 1.0, 0.9], [1.0, 0.7, 0.9], [0.7, 0.85, 1.0]]
for _ in range(44):
    c = rng.choice(FLY_COLORS)
    base = [rng.uniform(-12, 12), rng.uniform(0.4, 2.6), rng.uniform(-9, 12)]
    g = add_glow(base, rng.uniform(0.18, 0.32), c, 0.8)
    motes.append({"n": g, "kind": "fly", "b": base, "ph": rng.uniform(0, 6.28),
                  "s": [rng.uniform(0.3, 0.9), rng.uniform(0.4, 1.0), rng.uniform(0.3, 0.9)],
                  "r": rng.uniform(0.5, 1.6), "pulse": rng.uniform(1.0, 3.0)})
for _ in range(30):
    c = rng.choice([[1.0, 0.8, 0.9], [0.9, 0.95, 1.0]])
    base = [rng.uniform(-12, 12), 0, rng.uniform(-9, 12)]
    g = add_glow([base[0], 3, base[2]], 0.14, c, 0.7)
    motes.append({"n": g, "kind": "petal", "b": base, "ph": rng.uniform(0, 6.28),
                  "vy": rng.uniform(0.12, 0.3), "top": 4.0})

# ----------------------------------------------------------
# INTERFEJS (napisy na ekranie)
# ----------------------------------------------------------
ui_text = viz.addText("", parent=viz.SCREEN)
ui_text.setPosition(0.5, 0.14, 0)
ui_text.alignment(viz.ALIGN_CENTER_CENTER)
ui_text.fontSize(26)
ui_text.color([0.92, 0.98, 0.96])
ui_text.alpha(0)
try:
    ui_text.setBackdrop(viz.BACKDROP_OUTLINE)
except Exception:
    pass

hud = viz.addText("", parent=viz.SCREEN)
hud.setPosition(0.02, 0.96, 0)
hud.alignment(viz.ALIGN_LEFT_TOP)
hud.fontSize(18)
hud.color([0.75, 0.9, 0.9])
hud.alpha(0.8)


def update_hud():
    hud.message("Mysli uwolnione: %d / %d" % (len(released), NUM_PHOTOS))


def show_message(msg, hold=5.0):
    """hold=None -> komunikat zostaje na ekranie, dopoki nie zostanie zastapiony."""
    try:
        ui_text.clearActions()
        ui_text.message(msg)
        acts = [vizact.fadeTo(1, time=0.8)]
        if hold is not None:
            acts += [vizact.waittime(hold), vizact.fadeTo(0, time=1.5)]
        ui_text.addAction(vizact.sequence(acts))
    except Exception:
        pass


# ----------------------------------------------------------
# STAN DOSWIADCZENIA
# ----------------------------------------------------------
current_photo = None
boat_moving = False
reflection_ready = False
session_finished = False
released = set()
dwell = 0.0
last_view = None
sim_time = 0.0
frame_no = 0

boat_state = "idle"    # idle | sailing | vanishing | appearing
boat_s = 0.0
boat_timer = 0.0

update_hud()
print("EXP_START")
print("Witaj w Ogrodzie Mysli.")
print("Podejdz do jednego z pieciu obrazow.")
print("Zatrzymaj sie i zauwaz swoje mysli.")
print("SPACJA - pozwol mysli odplynac.")
show_message("Witaj w Ogrodzie Mysli.\nPodejdz do jednego z pieciu obrazow.", 7.0)


def nearest_photo(view):
    best = None
    best_d = PROXIMITY
    for i in range(NUM_PHOTOS):
        d = math.hypot(view[0] - photo_positions[i][0], view[2] - photo_positions[i][2])
        if d < best_d:
            best_d = d
            best = i
    return best


def boat_pose(s):
    s = clamp(s, 0.0, boat_total)
    i = bisect.bisect_right(boat_cum, s) - 1
    i = int(clamp(i, 0, len(boat_pts) - 2))
    seg = boat_cum[i + 1] - boat_cum[i]
    t = (s - boat_cum[i]) / seg if seg > 0 else 0.0
    a = boat_pts[i]
    b = boat_pts[i + 1]
    x = lerp(a[0], b[0], t)
    z = lerp(a[2], b[2], t)
    yaw = math.degrees(math.atan2(b[0] - a[0], b[2] - a[2]))
    return x, z, yaw


# ----------------------------------------------------------
# LOGIKA DOSWIADCZENIA
# ----------------------------------------------------------
def update_experience(dt, view):
    global current_photo, reflection_ready, dwell, last_view

    if last_view is None:
        last_view = list(view)
    moved = math.hypot(view[0] - last_view[0], view[2] - last_view[2])
    last_view = list(view)
    still = (moved / dt) < STILL_SPEED

    if boat_moving or session_finished:
        return

    nearby = nearest_photo(view)

    if nearby != current_photo:
        current_photo = nearby
        reflection_ready = False
        dwell = 0.0
        if nearby is not None:
            print("Obraz %d" % (nearby + 1))
            print("Co pojawia sie teraz w Twoich myslach?")
            print("Masz chwile na refleksje.")
            show_message("Obraz %d\nCo pojawia sie teraz w Twoich myslach?" % (nearby + 1), 6.0)

    if current_photo is not None and not reflection_ready:
        if still:
            dwell += dt
            if dwell >= DWELL_TIME:
                reflection_ready = True
                show_message("Gdy bedziesz gotow, nacisnij SPACJE,\naby pozwolic mysli odplynac.", None)


def send_boat():
    global boat_moving, reflection_ready, boat_state, boat_s

    if boat_moving or session_finished:
        return

    if current_photo is None:
        print("Podejdz najpierw do obrazu.")
        show_message("Podejdz najpierw do obrazu.", 3.0)
        return

    if not reflection_ready:
        show_message("Zatrzymaj sie jeszcze na chwile\ni zauwaz swoje mysli.", 3.0)
        return

    boat_moving = True
    reflection_ready = False
    released.add(current_photo)
    update_hud()

    col = FRAME_COLORS[current_photo]
    lantern.color(col)
    lantern_glow.color(col)

    boat_s = 0.0                # lodeczka zawsze startuje od poczatku rzeki
    boat_state = "sailing"

    print("EXP_THOUGHT_RELEASE")
    print("Twoja mysl odplywa. Nie musisz jej zatrzymywac.")
    show_message("Twoja mysl odplywa.\nNie musisz jej zatrzymywac.", 6.0)


def boat_arrived():
    global boat_moving, current_photo, reflection_ready, dwell

    boat_moving = False
    current_photo = None
    reflection_ready = False
    dwell = 0.0

    print("Mysl odplynela.")
    print("Mozesz podejsc do kolejnego obrazu.")

    if END_AFTER_ALL_PHOTOS and len(released) >= NUM_PHOTOS:
        finish_session()
    else:
        show_message("Mysl odplynela.\nMozesz podejsc do kolejnego obrazu.", 6.0)
        lantern.color([1.0, 0.85, 0.55])
        lantern_glow.color([1.0, 0.8, 0.45])


def finish_session():
    global session_finished
    session_finished = True
    print("EXP_END")
    print("Wszystkie mysli odplynely. Ogrod dziekuje.")
    show_message("Wszystkie mysli odplynely.\nOgrod dziekuje za te chwile.", 12.0)


vizact.onkeydown(" ", send_boat)


# ----------------------------------------------------------
# PORUSZANIE
# ----------------------------------------------------------
def move_player(dt):
    fwd = 0.0
    side = 0.0
    if viz.key.isDown(viz.KEY_UP) or viz.key.isDown("w"):
        fwd += 1.0
    if viz.key.isDown(viz.KEY_DOWN) or viz.key.isDown("s"):
        fwd -= 1.0
    if viz.key.isDown(viz.KEY_RIGHT) or viz.key.isDown("d"):
        side += 1.0
    if viz.key.isDown(viz.KEY_LEFT) or viz.key.isDown("a"):
        side -= 1.0

    turn = 0.0
    if viz.key.isDown("e"):
        turn += TURN_SPEED * dt
    if viz.key.isDown("q"):
        turn -= TURN_SPEED * dt
    if turn != 0.0:
        e = viz.MainView.getEuler()
        viz.MainView.setEuler([e[0] + turn, e[1], e[2]])

    mag = math.sqrt(fwd * fwd + side * side)
    if mag > 0:
        step = WALK_SPEED * dt / mag      # normalizacja ruchu po skosie
        viz.MainView.move([side * step, 0, fwd * step], viz.BODY_ORI)

    # ograniczenia: granice swiata, wysokosc oczu, kolizje z pniami
    p = viz.MainView.getPosition()
    x = clamp(p[0], -WORLD_LIMIT, WORLD_LIMIT)
    z = clamp(p[2], -WORLD_LIMIT, WORLD_LIMIT)
    for cx, cz, cr in COLLIDERS:
        dx = x - cx
        dz = z - cz
        d = math.hypot(dx, dz)
        minimum = cr + 0.35
        if d < minimum and d > 1e-4:
            x = cx + dx / d * minimum
            z = cz + dz / d * minimum
    viz.MainView.setPosition([x, EYE_HEIGHT, z])


# ----------------------------------------------------------
# ANIMACJE
# ----------------------------------------------------------
water_mat = vizmat.Transform()
water_anim = True


def update_water():
    global water_anim
    if not water_anim:
        return
    try:
        water_mat.setScale([1.0, 1.0, 1.0])
        water_mat.setTrans([sim_time * 0.05, 0, 0])
        for s in water_segments:
            s.texmat(water_mat)
    except Exception:
        water_anim = False


def update_boat(dt):
    global boat_state, boat_s, boat_timer, trail_idx, trail_timer
    t = sim_time

    if boat_state == "sailing":
        boat_s += BOAT_SPEED * dt
        if boat_s >= boat_total:
            boat_s = boat_total
            boat_state = "vanishing"
            boat_timer = 0.0
    elif boat_state == "vanishing":
        boat_timer += dt
        k = clamp(boat_timer / 1.5, 0.0, 1.0)
        sc = max(0.001, 1.0 - k)
        boat.setScale([sc, sc, sc])
        if k >= 1.0:
            boat_s = 0.0
            boat_state = "appearing"
            boat_timer = 0.0
            boat_arrived()
    elif boat_state == "appearing":
        boat_timer += dt
        k = clamp(boat_timer / 1.5, 0.001, 1.0)
        boat.setScale([k, k, k])
        if boat_timer >= 1.5:
            boat_state = "idle"
            boat.setScale([1, 1, 1])

    x, z, yaw = boat_pose(boat_s)
    bob = 0.03 * math.sin(t * 2.2)
    boat.setPosition([x, WATER_Y + 0.07 + bob, z])
    boat.setEuler([yaw, 2.0 * math.sin(t * 1.3), 4.0 * math.sin(t * 1.7)])
    lantern_glow.alpha(0.65 + 0.25 * math.sin(t * 3.0))

    # slad swiatla
    trail_timer += dt
    if boat_state == "sailing" and trail_timer > 0.1:
        trail_timer = 0.0
        entry = trail[trail_idx]
        trail_idx = (trail_idx + 1) % TRAIL_N
        entry[0].setPosition([x + rng.uniform(-0.08, 0.08), 0.18 + rng.uniform(0, 0.1),
                              z + rng.uniform(-0.08, 0.08)])
        entry[0].color(FRAME_COLORS[current_photo] if current_photo is not None else [1.0, 0.85, 0.5])
        entry[1] = entry[2]
        entry[0].visible(viz.ON)

    for entry in trail:
        if entry[1] > 0:
            entry[1] -= dt
            if entry[1] <= 0:
                entry[0].visible(viz.OFF)
            else:
                f = entry[1] / entry[2]
                entry[0].alpha(0.7 * f)
                sz = 0.3 + 0.5 * (1 - f)
                entry[0].setScale([sz / 0.4, sz / 0.4, 1])


def update_ambient(view):
    t = sim_time
    for m in motes:
        if m["kind"] == "fly":
            b = m["b"]
            ph = m["ph"]
            sx, sy, sz = m["s"]
            m["n"].setPosition([b[0] + m["r"] * math.sin(t * sx + ph),
                                b[1] + 0.4 * math.sin(t * sy + ph * 1.3),
                                b[2] + m["r"] * math.cos(t * sz + ph * 0.7)])
            m["n"].alpha(0.25 + 0.75 * (0.5 + 0.5 * math.sin(t * m["pulse"] + ph)))
        else:
            b = m["b"]
            y = m["top"] - ((t * m["vy"] + m["ph"]) % m["top"])
            m["n"].setPosition([b[0] + 0.6 * math.sin(t * 0.7 + m["ph"]), y,
                                b[2] + 0.6 * math.cos(t * 0.5 + m["ph"])])

    for s in sparkles:
        s[0].alpha(max(0.0, math.sin(t * s[2] + s[1])) * 0.8)

    if frame_no % 4 == 0:
        for st in stars:
            st[0].alpha(0.55 + 0.45 * math.sin(t * st[2] + st[1]))

    # poswiata obrazow: mocniejsza przy zblizeniu, pulsuje na koncu
    near = nearest_photo(view)
    for i in range(NUM_PHOTOS):
        if session_finished:
            target = 0.7 + 0.25 * math.sin(t * 1.5 + i)
        elif i == near:
            target = 0.85 if (reflection_ready and i == current_photo) else 0.6
        else:
            target = 0.22
        halo_alpha[i] += (target - halo_alpha[i]) * min(1.0, 3.0 * 0.016)
        frame_halos[i].alpha(clamp(halo_alpha[i] + 0.05 * math.sin(t * 1.2 + i), 0, 1))


def on_frame():
    global sim_time, frame_no
    dt = max(viz.elapsed(), 1e-3)
    dt = min(dt, 0.1)
    sim_time += dt
    frame_no += 1

    move_player(dt)
    view = viz.MainView.getPosition()
    update_experience(dt, view)
    update_boat(dt)
    update_ambient(view)
    update_water()


vizact.onupdate(0, on_frame)

# ----------------------------------------------------------
# ZAKONCZENIE
# ----------------------------------------------------------
print("Sterowanie: strzalki/WASD + Q/E (obrot) + mysz + SPACJA")
