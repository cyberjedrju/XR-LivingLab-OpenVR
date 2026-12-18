# -*- coding: utf-8 -*-
# Copyright (c) 2026 Antoni Kucharczyk
# SPDX-License-Identifier: GPL-3.0-only
# Project: Zanurzenie / Descent
"""Geometria wnetrza lodzi podwodnej (czysty Python, bez Vizarda).
Submarine interior geometry (pure Python, no Vizard imports).

Kazdy wierzcholek ma: pozycje, kolor bazowy, wspolczynnik swiatla lamp
i wspolczynnik swiatla wpadajacego przez okna. main.py miesza je w kazdej
klatce z aktualna jasnoscia lamp i kolorem wody (oswietlenie "wypalone").
"""
import math

# Wymiary / Dimensions (metry)
R = 1.5            # promien kadluba / hull radius
CY = 1.2           # wysokosc osi kadluba nad podloga / hull axis height above deck
Z0, Z1 = -3.0, 4.0 # rufa (tyl) i dziob (przod) / stern and bow
WIN_Y, WIN_Z, WIN_R = 1.45, 0.3, 0.42
WIN_THETA = math.acos((WIN_Y - CY) / R)          # kat okna od gory kadluba
DECK_THETA = math.acos((0.0 - CY) / R)           # gdzie kadlub spotyka podloge
LAMPS = [(0.0, 2.45, -2.2), (0.0, 2.45, 0.3), (0.0, 2.45, 2.0), (0.0, 2.45, 3.5)]
FRAME_DEPTH = 0.09   # jak gleboko rama okna wchodzi do srodka
FRAME_WIDTH = 0.15   # szerokosc kolnierza ramy
GROW = 0.004        # nakladanie sie plyt (m) - zakrywa szczeliny
HULL_THETA = DECK_THETA + 0.06   # kadlub schodzi troche pod podloge

# Kolory bazowe / Base colours
C_HULL = (0.46, 0.52, 0.52)
C_HULL_ALT = (0.42, 0.48, 0.49)
C_RIB = (0.30, 0.34, 0.35)
C_DECK = (0.24, 0.25, 0.26)
C_DECK_ALT = (0.30, 0.31, 0.32)
C_BRASS = (0.72, 0.55, 0.30)
C_COPPER = (0.72, 0.42, 0.26)
C_BULKHEAD = (0.40, 0.45, 0.46)
C_HATCH = (0.28, 0.31, 0.32)
C_CONSOLE = (0.30, 0.33, 0.34)
C_SEAT = (0.45, 0.22, 0.16)


def cyl(theta, z, r=R):
    """Punkt na wewnetrznej powierzchni kadluba (theta=0 to sufit, + w prawo)."""
    return (r * math.sin(theta), CY + r * math.cos(theta), z)


def windows():
    """(strona, theta) dla lewego i prawego okna."""
    return [(-1, -WIN_THETA), (1, WIN_THETA)]


def window_point(side_theta, u, v, depth):
    """Punkt w lokalnym ukladzie okna: u wzdluz luku, v wzdluz z, depth do srodka."""
    return cyl(side_theta + u / R, WIN_Z + v, R - depth)


def lamp_factor(p):
    f = 0.22
    for lx, ly, lz in LAMPS:
        d2 = (p[0] - lx) ** 2 + (p[1] - ly) ** 2 + (p[2] - lz) ** 2
        f += 0.85 / (1.0 + d2 / 1.8)
    return min(f, 1.35)


def window_factor(p):
    f = 0.0
    for side, th in windows():
        c = cyl(th, WIN_Z)
        d = math.sqrt((p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 + (p[2] - c[2]) ** 2)
        f += max(0.0, 1.0 - d / 2.6) ** 1.6
    return min(f, 1.0)


class Mesh:
    def __init__(self):
        self.verts = []
        self.base = []
        self.lamp = []
        self.win = []

    def quad(self, pts, color, grow=GROW):
        if grow > 0:
            # Kazda plyta minimalnie nachodzi na sasiednie - brak szczelin miedzy plytami
            cx = sum(p[0] for p in pts) / 4.0
            cy = sum(p[1] for p in pts) / 4.0
            cz = sum(p[2] for p in pts) / 4.0
            out = []
            for p in pts:
                dx, dy, dz = p[0] - cx, p[1] - cy, p[2] - cz
                d = math.sqrt(dx * dx + dy * dy + dz * dz)
                k = grow / d if d > 1e-9 else 0.0
                out.append((p[0] + dx * k, p[1] + dy * k, p[2] + dz * k))
            pts = out
        for p in pts:
            self.verts.append(p)
            self.base.append(color)
            self.lamp.append(lamp_factor(p))
            self.win.append(window_factor(p))

    def box(self, center, size, color):
        cx, cy, cz = center
        hx, hy, hz = size[0] / 2.0, size[1] / 2.0, size[2] / 2.0
        x0, x1, y0, y1, z0, z1 = cx - hx, cx + hx, cy - hy, cy + hy, cz - hz, cz + hz
        faces = [
            [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)],
            [(x0, y0, z1), (x0, y1, z1), (x1, y1, z1), (x1, y0, z1)],
            [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)],
            [(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)],
            [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
            [(x0, y0, z0), (x0, y0, z1), (x1, y0, z1), (x1, y0, z0)],
        ]
        shade = [0.9, 0.9, 0.8, 0.8, 1.0, 0.6]   # lekkie cieniowanie scianek
        for f, s in zip(faces, shade):
            self.quad(f, tuple(c * s for c in color))


def _dist_to_windows(theta, z):
    best = 1e9
    for side, th in windows():
        du = R * (theta - th)
        dv = z - WIN_Z
        best = min(best, math.sqrt(du * du + dv * dv))
    return best


def _hull_cell(m, ta, tb, za, zb, color, level, hole):
    corners = [(ta, za), (tb, za), (tb, zb), (ta, zb)]
    dists = [_dist_to_windows(t, z) for t, z in corners]
    cell = max(R * (tb - ta), zb - za)
    if max(dists) < hole:
        return                                  # cala komorka w otworze okna
    if min(dists) > hole + cell * 0.75 or level >= 2:
        tc, zc = (ta + tb) / 2.0, (za + zb) / 2.0
        if level >= 2 and _dist_to_windows(tc, zc) < hole:
            return
        m.quad([cyl(ta, za), cyl(tb, za), cyl(tb, zb), cyl(ta, zb)], color)
        return
    tm, zm = (ta + tb) / 2.0, (za + zb) / 2.0   # granica okna: dziel na 4
    for a, b in ((ta, tm), (tm, tb)):
        for c, d in ((za, zm), (zm, zb)):
            _hull_cell(m, a, b, c, d, color, level + 1, hole)


def build_interior():
    m = Mesh()
    hole = WIN_R

    # Kadlub: blachy (lekko rozne odcienie = widoczne plyty poszycia)
    nt, nz = 36, 20
    for i in range(nt):
        ta = -HULL_THETA + 2 * HULL_THETA * i / nt
        tb = -HULL_THETA + 2 * HULL_THETA * (i + 1) / nt
        for j in range(nz):
            za = Z0 + (Z1 - Z0) * j / nz
            zb = Z0 + (Z1 - Z0) * (j + 1) / nz
            color = C_HULL if ((i // 3) + (j // 2)) % 2 == 0 else C_HULL_ALT
            _hull_cell(m, ta, tb, za, zb, color, 0, hole)

    # Wregi (zebra kadluba) / Ribs
    rib_d, rib_w = 0.07, 0.11
    for z in (-2.4, -1.4, 1.3, 2.3, 3.3):
        n = 20
        for i in range(n):
            ta = -HULL_THETA + 2 * HULL_THETA * i / n
            tb = -HULL_THETA + 2 * HULL_THETA * (i + 1) / n
            za, zb = z - rib_w / 2, z + rib_w / 2
            r2 = R - rib_d
            m.quad([cyl(ta, za, r2), cyl(tb, za, r2), cyl(tb, zb, r2), cyl(ta, zb, r2)], C_RIB)
            m.quad([cyl(ta, za), cyl(tb, za), cyl(tb, za, r2), cyl(ta, za, r2)], tuple(c * .8 for c in C_RIB))
            m.quad([cyl(ta, zb), cyl(ta, zb, r2), cyl(tb, zb, r2), cyl(tb, zb)], tuple(c * .8 for c in C_RIB))

    # Rury pod sufitem / Pipes
    for th in (-0.62, 0.62, -0.75, 0.75):
        r_pipe = 0.04 if abs(th) > 0.7 else 0.055
        cx, cy, _ = cyl(th, 0, R - 0.13)
        sides = 6
        for j in range(7):
            za = Z0 + (Z1 - Z0) * j / 7.0
            zb = Z0 + (Z1 - Z0) * (j + 1) / 7.0
            for k in range(sides):
                a0 = 2 * math.pi * k / sides
                a1 = 2 * math.pi * (k + 1) / sides
                p = lambda a, z: (cx + r_pipe * math.cos(a), cy + r_pipe * math.sin(a), z)
                shade = 0.75 + 0.25 * math.sin((a0 + a1) / 2)
                m.quad([p(a0, za), p(a1, za), p(a1, zb), p(a0, zb)],
                       tuple(c * shade for c in (C_COPPER if abs(th) < 0.7 else C_RIB)))

    # Ramy okien (mosiezne kolnierze z glebia) / Porthole frames
    seg = 32
    for side, th in windows():
        for k in range(seg):
            a0 = 2 * math.pi * k / seg
            a1 = 2 * math.pi * (k + 1) / seg
            ri, ro = WIN_R - 0.045, WIN_R + FRAME_WIDTH
            P = lambda a, r, d: window_point(th, r * math.cos(a), r * math.sin(a), d)
            # tunel okna (wewnetrzna scianka)
            m.quad([P(a0, ri, -0.02), P(a1, ri, -0.02), P(a1, ri, FRAME_DEPTH), P(a0, ri, FRAME_DEPTH)],
                   tuple(c * .7 for c in C_BRASS))
            # czolo kolnierza
            m.quad([P(a0, ri, FRAME_DEPTH), P(a1, ri, FRAME_DEPTH), P(a1, ro, FRAME_DEPTH), P(a0, ro, FRAME_DEPTH)],
                   C_BRASS)
            # zewnetrzna krawedz do kadluba
            m.quad([P(a0, ro, FRAME_DEPTH), P(a1, ro, FRAME_DEPTH), P(a1, ro, 0.0), P(a0, ro, 0.0)],
                   tuple(c * .85 for c in C_BRASS))

    # Podloga z kratka / Deck grating
    half = R * math.sin(DECK_THETA) + 0.05   # podloga wchodzi pod kadlub
    nx, nzd = 6, 20
    for i in range(nx):
        xa = -half + 2 * half * i / nx
        xb = -half + 2 * half * (i + 1) / nx
        for j in range(nzd):
            za = Z0 + (Z1 - Z0) * j / nzd
            zb = Z0 + (Z1 - Z0) * (j + 1) / nzd
            color = C_DECK if (i + j) % 2 == 0 else C_DECK_ALT
            m.quad([(xa, 0.0, za), (xa, 0.0, zb), (xb, 0.0, zb), (xb, 0.0, za)], color)

    # Grodzie: dziob i rufa (kola przyciete podloga) / Bulkheads
    for z, sgn in ((Z1, 1), (Z0, -1)):
        nr, na = 6, 28
        for i in range(nr):
            ra, rb = (R + .05) * i / nr, (R + .05) * (i + 1) / nr
            for k in range(na):
                a0 = 2 * math.pi * k / na
                a1 = 2 * math.pi * (k + 1) / na
                pts = [(r * math.sin(a), CY + r * math.cos(a), z) for r, a in ((ra, a0), (rb, a0), (rb, a1), (ra, a1))]
                if min(p[1] for p in pts) < -0.001:
                    pts = [(p[0], max(0.0, p[1]), p[2]) for p in pts]
                    if max(p[1] for p in pts) <= 0.0:
                        continue
                color = C_BULKHEAD
                if sgn < 0:   # wlaz na rufie / stern hatch
                    rc = math.sqrt(sum((p[0]) ** 2 + (p[1] - 1.05) ** 2 for p in pts) / 4.0)
                    if rc < 0.55:
                        color = C_HATCH
                m.quad(pts, color)

    # Wlaz na rufie - mosiezna obrecz / Stern hatch ring
    for k in range(32):
        a0, a1 = 2 * math.pi * k / 32, 2 * math.pi * (k + 1) / 32
        P = lambda a, r: (r * math.cos(a), 1.05 + r * math.sin(a), Z0 + 0.03)
        m.quad([P(a0, 0.55), P(a1, 0.55), P(a1, 0.63), P(a0, 0.63)], C_BRASS)

    # Konsola i rama ekranu na dziobie / Bow console and screen frame
    m.box((0.0, 0.45, Z1 - 0.35), (1.3, 0.9, 0.6), C_CONSOLE)
    m.box((0.0, 1.6, Z1 - 0.04), (1.84, 1.04, 0.06), C_CONSOLE)
    # Siedzisko za uzytkownikiem / Seat behind the user
    m.box((0.0, 0.42, -0.9), (0.9, 0.08, 0.5), C_SEAT)
    m.box((0.0, 0.2, -0.9), (0.12, 0.4, 0.12), C_RIB)
    return m


def bolt_positions():
    """Nity wokol okien / Bolts around the portholes."""
    out = []
    for side, th in windows():
        for k in range(12):
            a = 2 * math.pi * k / 12
            r = WIN_R + FRAME_WIDTH * 0.55
            out.append(window_point(th, r * math.cos(a), r * math.sin(a), FRAME_DEPTH + 0.01))
    return out


def glass_quads(side_theta):
    """Szyba okna (lekko przezroczysta) / Porthole glass."""
    quads = []
    seg = 32
    for k in range(seg):
        a0, a1 = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
        r = WIN_R - 0.02
        P = lambda a: window_point(side_theta, r * math.cos(a), r * math.sin(a), 0.03)
        c = window_point(side_theta, 0, 0, 0.03)
        quads.append([c, P(a0), P(a1), P(a1)])
    return quads
