# -*- coding: utf-8 -*-
# Copyright (c) 2026 s35952 - Petr Kubiena
# SPDX-License-Identifier: GPL-3.0-only
# Project: Latajace wyspy / Floating islands
# Na podstawie szablonu XR Living Lab (template/main.py);
# zmieniona sekcja sceny, predkosc rozgladania i klawisz markera testowego (T), 2026-12.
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
    yaw += 120 * dt * (int(viz.key.isDown(viz.KEY_RIGHT)) - int(viz.key.isDown(viz.KEY_LEFT)))
    pitch += 90 * dt * (int(viz.key.isDown(viz.KEY_DOWN)) - int(viz.key.isDown(viz.KEY_UP)))
    pitch = max(-80, min(80, pitch))
    viz.MainView.setEuler([yaw, pitch, 0])

def home():
    global yaw, pitch
    if mode == 'DESKTOP':
        yaw = pitch = 0.0
        viz.MainView.setPosition([0, 1.55, 0])
        viz.MainView.setEuler([0, 0, 0])

# ----- YOUR SCENE / TWOJA SCENA -----
import os
import math
import random

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

TRAWA  = [.42, .74, .30]
SKALA  = [.55, .36, .24]
PIEN   = [.42, .28, .18]
LISCIE = [.26, .58, .22]
CHMURA = [.97, .98, 1.0]
RAMA   = [.30, .20, .12]

viz.clearcolor([.86, .93, 1.0])

slonce = viz.addLight()
slonce.position(0.5, 0.6, 0.6, 0)
slonce.intensity(0.8)
viz.MainView.getHeadLight().intensity(0.5)


def wyspa(x, y, z, promien):
    trawa = vizshape.addCylinder(height=0.25, radius=promien, slices=24)
    trawa.setPosition([x, y - 0.125, z])
    trawa.color(TRAWA)

    wysokosc = promien * 0.9
    skala = vizshape.addCylinder(height=wysokosc, topRadius=promien * 0.95,
                                 bottomRadius=promien * 0.15, slices=10)
    skala.setPosition([x, y - 0.25 - wysokosc / 2, z])
    skala.color(SKALA)


def drzewo(x, y, z, wielkosc=1.0, kolor_pnia=None, kolor_lisci=None):
    w = wielkosc
    pien = vizshape.addCylinder(height=1.2 * w, radius=0.12 * w)
    pien.setPosition([x, y + 0.6 * w, z])
    pien.color(kolor_pnia or PIEN)
    for dx, dy, dz, r in [(0, 1.6, 0, .7), (.45, 1.35, .1, .5), (-.4, 1.4, -.1, .5)]:
        kula = vizshape.addSphere(radius=r * w, slices=12, stacks=8)
        kula.setPosition([x + dx * w, y + dy * w, z + dz * w])
        kula.color(kolor_lisci or LISCIE)


def chmura(x, y, z, wielkosc=1.0):
    for i, (dy, r) in enumerate([(0, .8), (.2, 1.1), (.35, 1.3), (.15, 1.0), (0, .7)]):
        kula = vizshape.addSphere(radius=r * wielkosc, slices=12, stacks=8)
        kula.setPosition([x + (i - 2) * 1.1 * wielkosc, y + dy * wielkosc, z])
        kula.setScale([1, .6, 1])
        kula.color(CHMURA)
        kula.disable(viz.LIGHTING)


HORYZONT = [.86, .93, 1.0]
SRODEK_NIEBA = [.55, .77, .97]
ZENIT = [.25, .48, .86]
SLONCE_POS = [70, 70, 110]


def mieszaj(k1, k2, t):
    return [k1[i] + (k2[i] - k1[i]) * t for i in range(3)]


def kolor_nieba(elewacja, kierunek):
    if elewacja < 0:
        k = mieszaj(HORYZONT, [.95, .97, 1.0], min(1.0, -elewacja / 30.0))
    elif elewacja < 25:
        k = mieszaj(HORYZONT, SRODEK_NIEBA, elewacja / 25.0)
    else:
        k = mieszaj(SRODEK_NIEBA, ZENIT, (elewacja - 25) / 65.0)
    dl = math.sqrt(sum(c * c for c in SLONCE_POS))
    blask = max(0.0, sum(kierunek[i] * SLONCE_POS[i] / dl for i in range(3))) ** 6
    return mieszaj(k, [1.0, .96, .82], 0.7 * blask)


def niebo(promien=400.0):
    punkty = []

    def punkt(elew, azym):
        e, a = math.radians(elew), math.radians(azym)
        kier = [math.cos(e) * math.sin(a), math.sin(e), math.cos(e) * math.cos(a)]
        punkty.append((kolor_nieba(elew, kier), [k * promien for k in kier]))

    for elew in range(-40, 90, 5):
        for azym in range(0, 360, 10):
            punkt(elew, azym)
            punkt(elew + 5, azym)
            punkt(elew + 5, azym + 10)
            punkt(elew, azym)
            punkt(elew + 5, azym + 10)
            punkt(elew, azym + 10)

    viz.startLayer(viz.TRIANGLES)
    try:
        for kolor, poz in punkty:
            viz.vertexColor(kolor[0], kolor[1], kolor[2])
            viz.vertex(poz[0], poz[1], poz[2])
    finally:
        kopula = viz.endLayer()
    for opcja in ('LIGHTING', 'CULL_FACE'):
        try:
            kopula.disable(getattr(viz, opcja))
        except Exception as exc:
            print('Niebo - nie udalo sie wylaczyc', opcja, exc)


def daleka_wyspa(x, y, z, promien):
    trawa = vizshape.addCylinder(height=1.0, radius=promien, slices=24)
    trawa.setPosition([x, y - 0.5, z])
    trawa.color(TRAWA)
    skala = vizshape.addCylinder(height=promien, topRadius=promien * 0.95,
                                 bottomRadius=promien * 0.15, slices=10)
    skala.setPosition([x, y - 1 - promien / 2, z])
    skala.color([.68, .62, .66])
    los_d = random.Random(int(x * 7 + z))
    for _ in range(int(promien / 2)):
        kat = los_d.uniform(0, 2 * math.pi)
        odl = los_d.uniform(0, promien * 0.75)
        drzewo(x + odl * math.cos(kat), y, z + odl * math.sin(kat),
               los_d.uniform(2.0, 3.2))


try:
    niebo()
except Exception as exc:
    print('NIEBO - BLAD, zostaje zwykle tlo:', exc)

DALEKIE_WYSPY = [(-120, 25, 150, 12), (140, 35, 120, 10),
                 (60, 15, 210, 14), (-170, 5, 60, 9), (110, -5, -90, 11)]

for x, y, z, r in DALEKIE_WYSPY:
    daleka_wyspa(x, y, z, r)

for k in range(18):
    kat = math.radians(k * 20 + 7 * math.sin(k))
    chmura(230 * math.sin(kat), -14 + 6 * math.sin(k * 1.3), 230 * math.cos(kat),
           9 + 3 * math.sin(k * 2.0))

WYSPY = {
    'start':  (0, 0, 0, 10.5),
    'blisko': (-11.8, -1.2, 26.9, 8.4),
    'srodek': (16.8, 3.6, 50.4, 10.5),
    'daleko': (-6.7, 9.6, 87.4, 14.7),
    'mala1':  (37, 13.2, 97.4, 5.3),
    'mala2':  (-37, -3.6, 57.1, 5.3),
    'mala3':  (30.2, -6, 23.5, 8),
}

DRZEWA = {
    'start':  [(-6.7, -4.2, 1.7), (5.3, -6.3, 1.3), (-7, 4, 1.5), (6, 3, 1.2)],
    'blisko': [(-4.2, 3.1, 1.8), (3.1, 2.1, 1.3), (-5, -3, 1.5)],
    'srodek': [(-4.2, 4.2, 2.3), (5.3, 3.1, 2), (6, -4, 1.8), (-6, -3, 1.6)],
    'daleko': [(-8.4, 4.2, 2.9), (0, 8.4, 2.6), (10.5, 5.3, 2.7), (-10, -4, 2.4), (9, -5, 2.2)],
    'mala1':  [(-1, -2, 1.3), (2, 2.5, 1.1), (0.5, -3.5, 1.0), (-1.5, 3, 0.9)],
    'mala2':  [(-1.9, -1.0, 1.1), (1.9, -1.0, 1.1), (0, 2.5, 1.0), (-2.5, 2, 0.9)],
    'mala3':  [(5.5, 3.5, 1.0), (-1, 6, 0.9), (5, -4.5, 1.0)],
}

DROGI = [('start', 'blisko'), ('blisko', 'srodek'), ('srodek', 'daleko'),
         ('daleko', 'mala1'), ('blisko', 'mala2'), ('start', 'mala3')]


def wezyk(n, t, dlugosc):
    return 1.2 * math.sin(math.pi * t) * math.sin(t * dlugosc / 6.0 + n * 2.0)


def wysokosc_drogi(a, b, t):
    ax, ay, az, ar = WYSPY[a]
    bx, by, bz, br = WYSPY[b]
    dlugosc = math.hypot(bx - ax, bz - az)
    t1 = (ar - 0.8) / dlugosc
    t2 = 1.0 - (br - 0.8) / dlugosc
    u = max(0.0, min(1.0, (t - t1) / (t2 - t1)))
    u = u * u * (3 - 2 * u)
    return ay + (by - ay) * u


def droga(n, a, b):
    los = random.Random(n)
    ax, ay, az, ar = WYSPY[a]
    bx, by, bz, br = WYSPY[b]
    dx, dz = bx - ax, bz - az
    dlugosc = math.hypot(dx, dz)
    kx, kz = dx / dlugosc, dz / dlugosc
    t1 = (ar - 0.8) / dlugosc
    t2 = 1.0 - (br - 0.8) / dlugosc
    kroki = int((t2 - t1) * dlugosc / 0.7) + 1
    for i in range(kroki + 1):
        t = t1 + (t2 - t1) * i / float(kroki)
        o = wezyk(n, t, dlugosc)
        x = ax + dx * t - kz * o
        z = az + dz * t + kx * o
        y = wysokosc_drogi(a, b, t)
        for j in range(los.randint(2, 4)):
            bok = los.uniform(-1.1, 1.1)
            r = los.uniform(0.55, 1.15)
            kula = vizshape.addSphere(radius=r, slices=12, stacks=8)
            kula.setPosition([x - kz * bok + los.uniform(-.3, .3),
                              y - 0.35 - r * 0.2 + los.uniform(-.15, .2),
                              z + kx * bok + los.uniform(-.3, .3)])
            kula.setScale([los.uniform(1.0, 1.4), los.uniform(.6, .95), los.uniform(1.0, 1.4)])
            kula.color(CHMURA if los.random() < .6 else [.92, .95, 1.0])
            kula.disable(viz.LIGHTING)


for nazwa, (x, y, z, r) in WYSPY.items():
    wyspa(x, y, z, r)
    for dx, dz, w in DRZEWA[nazwa]:
        drzewo(x + dx, y, z + dz, w)

for n, (a, b) in enumerate(DROGI):
    droga(n, a, b)

for x, y, z, w in [(-30, 6, 45, 4), (30, 16, 50, 5), (0, 26, 85, 7),
                   (-45, 14, 70, 6), (40, 0, 35, 4), (-18, 22, 28, 3),
                   (22, 10, -35, 5), (-14, 12, -40, 5)]:
    chmura(x, y, z, w)

PODLOGA_Y = -20.0

for ix, x in enumerate(range(-84, 85, 14)):
    for iz, z in enumerate(range(-42, 141, 14)):
        kula = vizshape.addSphere(radius=10, slices=12, stacks=8)
        kula.setPosition([x + 3 * math.sin(iz * 2.1), PODLOGA_Y - 2.5 + 0.8 * math.sin(ix * 1.3 + iz), z])
        kula.setScale([1, .3, 1])
        kula.color(CHMURA if (ix + iz) % 2 else [.92, .95, 1.0])
        kula.disable(viz.LIGHTING)

tarcza = vizshape.addSphere(radius=8, slices=24, stacks=16)
tarcza.setPosition([70, 70, 110])
tarcza.color([1.0, .95, .55])
tarcza.disable(viz.LIGHTING)
poswiata = vizshape.addSphere(radius=14, slices=24, stacks=16)
poswiata.setPosition([70, 70, 110])
poswiata.color([1.0, .97, .75])
poswiata.alpha(0.3)
poswiata.disable(viz.LIGHTING)


PREDKOSC = 7.0
WZROST = 1.55
GRAWITACJA = 9.8
ODBICIE = 25.0

predkosc_y = 0.0
POMOSTY = []


def wysokosc_gruntu(x, z, stopy):
    najwyzej = None
    kandydaci = []
    for wx, wy, wz, wr in WYSPY.values():
        if math.hypot(x - wx, z - wz) < wr - 0.2:
            kandydaci.append(wy)
    for n, (a, b) in enumerate(DROGI):
        ax, ay, az, ar = WYSPY[a]
        bx, by, bz, br = WYSPY[b]
        dx, dz = bx - ax, bz - az
        dlugosc = math.hypot(dx, dz)
        t = ((x - ax) * dx + (z - az) * dz) / (dlugosc * dlugosc)
        if 0.0 <= t <= 1.0:
            boczna = ((z - az) * dx - (x - ax) * dz) / dlugosc
            if abs(boczna - wezyk(n, t, dlugosc)) < 1.5:
                kandydaci.append(wysokosc_drogi(a, b, t))
    for p in POMOSTY:
        wzdluz = (x - p['x']) * p['kx'] + (z - p['z']) * p['kz']
        wpoprzek = -(x - p['x']) * p['kz'] + (z - p['z']) * p['kx']
        if abs(wzdluz) <= p['dl'] / 2 and abs(wpoprzek) <= p['sz'] / 2:
            u = 2 * wzdluz / p['dl']
            kandydaci.append(p['y'] + p['luk'] * (1 - u * u))
    for g in kandydaci:
        if g <= stopy + 0.6 and (najwyzej is None or g > najwyzej):
            najwyzej = g
    return najwyzej


def ruch():
    global predkosc_y
    if mode != 'DESKTOP':
        return
    dt = min(viz.getFrameElapsed(), .05)
    przod = int(viz.key.isDown('w')) - int(viz.key.isDown('s'))
    bok = int(viz.key.isDown('d')) - int(viz.key.isDown('a'))
    kat = math.radians(viz.MainView.getEuler()[0])
    x, y, z = viz.MainView.getPosition()
    x += PREDKOSC * dt * (przod * math.sin(kat) + bok * math.cos(kat))
    z += PREDKOSC * dt * (przod * math.cos(kat) - bok * math.sin(kat))

    stopy = y - WZROST
    grunt = wysokosc_gruntu(x, z, stopy)
    predkosc_y -= GRAWITACJA * dt
    nowe_stopy = stopy + predkosc_y * dt
    if grunt is not None and predkosc_y <= 0 and nowe_stopy <= grunt:
        nowe_stopy = grunt
        predkosc_y = 0.0
    if nowe_stopy <= PODLOGA_Y:
        nowe_stopy = PODLOGA_Y
        predkosc_y = ODBICIE
    viz.MainView.setPosition([x, nowe_stopy + WZROST, z])


def zatrzymaj_spadanie():
    global predkosc_y
    predkosc_y = 0.0

vizact.onupdate(0, ruch)
vizact.onkeydown(viz.KEY_HOME, zatrzymaj_spadanie)


instrukcja = viz.addText(
    'ENTER - start cwiczenia (ok. 5 min)\n'
    'R - przerwij i od nowa\n'
    'W / S / A / D - chodzenie\n'
    'Strzalki - rozgladanie   HOME - powrot na start\n'
    'H - ukryj instrukcje   ESC - wyjscie',
    viz.SCREEN)
instrukcja.setPosition(0.02, 0.97)
instrukcja.alignment(viz.ALIGN_LEFT_TOP)
instrukcja.fontSize(22)
instrukcja.color(viz.WHITE)
instrukcja.setBackdrop(viz.BACKDROP_OUTLINE)

def przelacz_instrukcje():
    instrukcja.visible(not instrukcja.getVisible())

vizact.onkeydown('h', przelacz_instrukcje)


X, Z = 1.0, 1.7
rama = vizshape.addBox(size=[1.8, 1.15, .06])
rama.color(RAMA)
deska = vizshape.addQuad(size=[1.68, 1.03])
deska.setParent(rama)
deska.setPosition([0, 0, -0.035])
deska.color([.93, .87, .72])
deska.disable(viz.CULL_FACE)
deska.disable(viz.LIGHTING)

tekst = viz.addText3D('')
tekst.setParent(rama)
tekst.alignment(viz.ALIGN_CENTER_CENTER)
tekst.setPosition([0, 0, -0.045])
tekst.setScale([0.08] * 3)
tekst.color([.25, .16, .08])
tekst.disable(viz.LIGHTING)

rama.setPosition([X, 1.5, Z])
rama.setEuler([math.degrees(math.atan2(X, Z)), 0, 0])
slupek = vizshape.addCylinder(height=0.9, radius=0.05)
slupek.setPosition([X, 0.45, Z])
slupek.color(RAMA)

napis = viz.addText('', viz.SCREEN)
napis.alignment(viz.ALIGN_CENTER_BOTTOM)
napis.setPosition(0.5, 0.05)
napis.fontSize(26)
napis.color(viz.WHITE)
napis.setBackdrop(viz.BACKDROP_OUTLINE)

ETAPY = [
    (0,   20,  None, None, None,
     'Witaj nad chmurami.\nTutaj nic nie musisz.\nTo potrwa ok. 5 minut.'),
    (20,  40,  None, None, True,
     'Gdy promienie słońca\nrosną - wdech, gdy\nmaleją - wydech.\nBez pośpiechu.'),
    (40,  95,  12, 'PRZESTRZEN', True,
     'Rozejrzyj się szeroko.\nNiebo nie ma granic.\nOddychaj ze słońcem.'),
    (95,  160, 13, 'SWOBODA', True,
     'Wybierz dowolną wyspę\ni idź do niej po chmurach.\nNie ma złej drogi.'),
    (160, 210, 14, 'LEKKOSC', True,
     'Zatrzymaj się na chwilę.\nPoczuj wiatr. Z wydechem\noddaj mu trochę napięcia.'),
    (210, 250, 15, 'Z_GORY', None,
     'Spójrz w dół na chmury.\nTwoje sprawy mogą\npoczekać tam, na dole.'),
    (250, 9999, 16, 'ZAKONCZENIE', None,
     'Zabierz ze sobą\ntę lekkość. Poczuj stopy\ni wróć do pokoju.'),
]
POCZATEK = 'Latające wyspy\nMiejsce swobody.\n\nNaciśnij ENTER,\ngdy chcesz zacząć.'
KONIEC = 'Dziękujemy!\nMożesz zostać tu dłużej.\nR - od nowa\nESC - wyjście'
PAUZA = 'Pauza\n\nP - powrót do ćwiczenia\nR - przerwij i od nowa'
POCZATEK_ODDECHU = 20
WDECH, WYDECH = 4.0, 6.0

SLONCE = [70, 70, 110]
promienie = viz.addGroup()
promienie.setPosition(SLONCE)
dx, dy, dz = 0 - SLONCE[0], 1.55 - SLONCE[1], 0 - SLONCE[2]
PROMIENIE_KIERUNEK = [math.degrees(math.atan2(dx, dz)),
                      -math.degrees(math.atan2(dy, math.hypot(dx, dz)))]
promienie.setEuler(PROMIENIE_KIERUNEK + [0])
for i in range(16):
    dlugosc = 12 if i % 2 == 0 else 7
    promien_slonca = vizshape.addBox(size=[1.2, dlugosc, 0.2])
    promien_slonca.setParent(promienie)
    kat = math.radians(i * 22.5)
    odl = 16 + dlugosc / 2
    promien_slonca.setPosition([odl * math.sin(kat), odl * math.cos(kat), 0])
    promien_slonca.setEuler([0, 0, -i * 22.5])
    promien_slonca.color([1.0, .85, .30])
    promien_slonca.disable(viz.LIGHTING)
    promien_slonca.alpha(0.8)
oddech_slonca = 0.5
podmuch_nasion = False

sesja_trwala = False
pauza = False
ostatni = None
ostatni_etap = None
ostatni_czas = time.monotonic()


def czas_sesji():
    return time.monotonic() - started if started is not None else 0.0


def oddech(t):
    p = (t - POCZATEK_ODDECHU) % (WDECH + WYDECH)
    if p < WDECH:
        u = p / WDECH
    else:
        u = 1.0 - (p - WDECH) / WYDECH
    return u * u * (3 - 2 * u)


def sesja():
    global sesja_trwala, ostatni, ostatni_etap, ostatni_czas, started, oddech_slonca, podmuch_nasion
    teraz = time.monotonic()
    dt = min(teraz - ostatni_czas, .1)
    ostatni_czas = teraz

    if started is not None and pauza:
        started += dt

    aktywne = False
    podmuch_nasion = False
    if started is not None:
        if not sesja_trwala:
            sesja_trwala = True
            home()
            zatrzymaj_spadanie()
        t = czas_sesji()
        etap = next(e for e in ETAPY if e[0] <= t < e[1])
        if etap is not ostatni_etap:
            ostatni_etap = etap
            if etap[2] is not None:
                marker(etap[2], etap[3])
        msg = PAUZA if pauza else etap[5]
        aktywne = bool(etap[4])
        f = oddech(t)
        faza = (t - POCZATEK_ODDECHU) % (WDECH + WYDECH)
        podmuch_nasion = etap[2] == 14 and faza >= WDECH and not pauza
    else:
        ostatni_etap = None
        msg = KONIEC if sesja_trwala else POCZATEK
        f = 0.0

    cel = f if aktywne else 0.5
    oddech_slonca += max(-dt * 0.6, min(dt * 0.6, cel - oddech_slonca))
    skala = 0.75 + 0.5 * oddech_slonca
    promienie.setScale([skala] * 3)
    promienie.setEuler(PROMIENIE_KIERUNEK + [viz.tick() * 3.0])

    if msg != ostatni:
        tekst.message(msg)
        napis.message(msg.replace('\n', ' '))
        ostatni = msg

    sprawdz_wyspe()


ostatnia_wyspa = 'start'


def sprawdz_wyspe():
    global ostatnia_wyspa
    if started is None:
        ostatnia_wyspa = 'start'
        return
    x, y, z = viz.MainView.getPosition()
    for nazwa, (wx, wy, wz, wr) in WYSPY.items():
        if math.hypot(x - wx, z - wz) < wr and abs(y - WZROST - wy) < 0.3:
            if nazwa != ostatnia_wyspa:
                ostatnia_wyspa = nazwa
                marker(17, 'WYSPA_' + nazwa.upper())
            return


def przelacz_pauze():
    global pauza
    if started is None:
        return
    pauza = not pauza
    if pauza:
        marker(6, 'PAUSE')
    else:
        marker(7, 'RESUME')


def od_nowa():
    global sesja_trwala, pauza, ostatni_etap
    sesja_trwala = False
    pauza = False
    ostatni_etap = None
    zatrzymaj_spadanie()


def koniec_pauzy():
    global pauza
    pauza = False


vizact.onupdate(0, sesja)
vizact.onkeydown('r', od_nowa)
vizact.onkeydown('p', przelacz_pauze)
vizact.onkeydown('e', koniec_pauzy)

WIATR_KIERUNEK = 75
WIATR_ILE = 40
los_wiatru = random.Random(42)
kreski = []


def nowa_kreska(k, na_start=False):
    x, y, z = viz.MainView.getPosition()
    k['poz'] = [x + los_wiatru.uniform(-40, 40),
                y + los_wiatru.uniform(-4, 10),
                z + los_wiatru.uniform(-40, 40)]
    k['predkosc'] = los_wiatru.uniform(6, 11)
    k['zycie'] = los_wiatru.uniform(2.5, 5.0)
    k['wiek'] = los_wiatru.uniform(0, k['zycie']) if na_start else 0.0
    k['faza'] = los_wiatru.uniform(0, 6.28)


for _ in range(WIATR_ILE):
    dlugosc = los_wiatru.uniform(2, 5)
    kreska = vizshape.addBox(size=[0.03, 0.03, dlugosc])
    kreska.color(CHMURA)
    kreska.disable(viz.LIGHTING)
    kreska.alpha(0)
    k = {'wezel': kreska}
    nowa_kreska(k, na_start=True)
    kreski.append(k)


def wiatr():
    dt = min(viz.getFrameElapsed(), .05)
    kat = math.radians(WIATR_KIERUNEK)
    kx, kz = math.sin(kat), math.cos(kat)
    for k in kreski:
        k['wiek'] += dt
        if k['wiek'] >= k['zycie']:
            nowa_kreska(k)
        k['poz'][0] += kx * k['predkosc'] * dt
        k['poz'][2] += kz * k['predkosc'] * dt
        falowanie = 0.4 * math.sin(k['wiek'] * 2.0 + k['faza'])
        k['wezel'].setPosition([k['poz'][0], k['poz'][1] + falowanie, k['poz'][2]])
        k['wezel'].setEuler([WIATR_KIERUNEK, -8 * math.cos(k['wiek'] * 2.0 + k['faza']), 0])
        k['wezel'].alpha(0.45 * math.sin(math.pi * k['wiek'] / k['zycie']))


vizact.onupdate(0, wiatr)

PX, PY, PZ, PR = WYSPY['mala3']
WOLNE_MIEJSCA = [(PX + 2.0, PZ - 1.0, 2.6), (PX - 1.5, PZ - 3.5, 1.6)]
_dx, _dy, _dz, _dr = WYSPY['daleko']
_kat = math.atan2(-0.35, -0.94)
for _o, _r in [(_dr - 10.5, 5.3), (_dr - 5.5, 3.8), (_dr - 1.5, 3.8)]:
    WOLNE_MIEJSCA.append((_dx + math.sin(_kat) * _o, _dz + math.cos(_kat) * _o, _r))
_sx, _sy, _sz, _sr = WYSPY['srodek']
WOLNE_MIEJSCA.append((_sx + 4.0, _sz - 1.0, 2.0))


def wolne(x, z):
    return all(math.hypot(x - mx, z - mz) > mr for mx, mz, mr in WOLNE_MIEJSCA)


TRAWA_GESTOSC = 0.35
TRAWA_WYSOKOSC = (0.45, 0.9)
los_trawy = random.Random(7)
kepki = []


def kepka_trawy():
    viz.startLayer(viz.TRIANGLES)
    try:
        for _ in range(12):
            kat = los_trawy.uniform(0, 2 * math.pi)
            odl = los_trawy.uniform(0, 0.4)
            bx, bz = odl * math.cos(kat), odl * math.sin(kat)
            obrot = los_trawy.uniform(0, math.pi)
            sx, sz = 0.035 * math.cos(obrot), 0.035 * math.sin(obrot)
            h = los_trawy.uniform(*TRAWA_WYSOKOSC)
            pochyl_x = los_trawy.uniform(-0.15, 0.15)
            pochyl_z = los_trawy.uniform(-0.15, 0.15)
            ciemny = [.22, .48 + los_trawy.uniform(-.05, .05), .16]
            jasny = [.55, .82 + los_trawy.uniform(-.06, .06), .35]
            viz.vertexColor(*ciemny)
            viz.vertex(bx - sx, 0, bz - sz)
            viz.vertexColor(*ciemny)
            viz.vertex(bx + sx, 0, bz + sz)
            viz.vertexColor(*jasny)
            viz.vertex(bx + pochyl_x, h, bz + pochyl_z)
    finally:
        wezel = viz.endLayer()
    wezel.disable(viz.LIGHTING)
    wezel.disable(viz.CULL_FACE)
    return wezel


for wx, wy, wz, wr in WYSPY.values():
    ile = int(math.pi * wr * wr * TRAWA_GESTOSC)
    for _ in range(ile):
        kat = los_trawy.uniform(0, 2 * math.pi)
        odl = (wr - 0.6) * math.sqrt(los_trawy.random())
        x, z = wx + odl * math.cos(kat), wz + odl * math.sin(kat)
        if not wolne(x, z):
            continue
        kepka = kepka_trawy()
        kepka.setPosition([x, wy, z])
        kepki.append((kepka, x, z))

for wx, wy, wz, wr in DALEKIE_WYSPY:
    for _ in range(int(math.pi * wr * wr * 0.12)):
        kat = los_trawy.uniform(0, 2 * math.pi)
        odl = (wr - 0.8) * math.sqrt(los_trawy.random())
        x, z = wx + odl * math.cos(kat), wz + odl * math.sin(kat)
        kepka = kepka_trawy()
        kepka.setPosition([x, wy, z])
        kepka.setScale([3, 3, 3])
        kepki.append((kepka, x, z))


def trawa_na_wietrze():
    t = viz.tick()
    kat = math.radians(WIATR_KIERUNEK)
    kx, kz = math.sin(kat), math.cos(kat)
    for kepka, x, z in kepki:
        fala = (x * kx + z * kz) * 0.3
        podmuch = 0.5 + 0.5 * math.sin(t * 0.5 - fala * 0.3)
        wychylenie = 6 + 10 * podmuch + 5 * math.sin(t * 2.2 - fala)
        kepka.setEuler([WIATR_KIERUNEK, wychylenie, 0])


vizact.onupdate(0, trawa_na_wietrze)

WODA = [.40, .70, .98]
WODA_JASNA = [.80, .92, 1.0]
wx, wy, wz, wr = WYSPY['daleko']
kat_wodospadu = math.atan2(-0.35, -0.94)
kx_w, kz_w = math.sin(kat_wodospadu), math.cos(kat_wodospadu)
WODOSPAD_X = wx + kx_w * (wr + 0.8)
WODOSPAD_Z = wz + kz_w * (wr + 0.8)
WODOSPAD_GORA = wy
WODOSPAD_DOL = PODLOGA_Y + 0.5
WODOSPAD_SZEROKOSC = 7.0
obrot_wodospadu = math.degrees(kat_wodospadu)

staw = vizshape.addCylinder(height=0.06, radius=5.0, slices=32)
STAW_X, STAW_Z = wx + kx_w * (wr - 10.5), wz + kz_w * (wr - 10.5)
staw.setPosition([STAW_X, wy + 0.03, STAW_Z])
staw.color(WODA)
staw.disable(viz.LIGHTING)

strumien = vizshape.addBox(size=[WODOSPAD_SZEROKOSC, 0.06, 7.5])
strumien.setPosition([wx + kx_w * (wr - 3.4), wy + 0.03, wz + kz_w * (wr - 3.4)])
strumien.setEuler([obrot_wodospadu, 0, 0])
strumien.color(WODA)
strumien.disable(viz.LIGHTING)

wysokosc_spadku = WODOSPAD_GORA - WODOSPAD_DOL
sciana_wody = vizshape.addBox(size=[WODOSPAD_SZEROKOSC, wysokosc_spadku, 0.4])
sciana_wody.setPosition([WODOSPAD_X, WODOSPAD_DOL + wysokosc_spadku / 2, WODOSPAD_Z])
sciana_wody.setEuler([obrot_wodospadu, 0, 0])
sciana_wody.color(WODA)
sciana_wody.disable(viz.LIGHTING)
sciana_wody.alpha(0.55)

los_wody = random.Random(3)
krople = []
for _ in range(220):
    kropla = vizshape.addBox(size=[los_wody.uniform(.3, .8), los_wody.uniform(2.0, 5.0), .15])
    kropla.color(WODA_JASNA)
    kropla.disable(viz.LIGHTING)
    kropla.alpha(0.7)
    krople.append({'wezel': kropla,
                   'bok': los_wody.uniform(-WODOSPAD_SZEROKOSC / 2, WODOSPAD_SZEROKOSC / 2),
                   'y': los_wody.uniform(WODOSPAD_DOL, WODOSPAD_GORA),
                   'predkosc': los_wody.uniform(10, 16)})

piana = []
for i in range(16):
    kat_p = i * 22.5
    r_p = los_wody.uniform(3.0, 5.0)
    kula = vizshape.addSphere(radius=r_p, slices=12, stacks=8)
    kula.setPosition([WODOSPAD_X + 5.0 * math.sin(math.radians(kat_p)),
                      WODOSPAD_DOL + 0.8,
                      WODOSPAD_Z + 5.0 * math.cos(math.radians(kat_p))])
    kula.color(CHMURA)
    kula.disable(viz.LIGHTING)
    kula.alpha(0.8)
    piana.append((kula, los_wody.uniform(0, 6.28)))


def wodospad():
    dt = min(viz.getFrameElapsed(), .05)
    t = viz.tick()
    for k in krople:
        k['y'] -= k['predkosc'] * dt
        if k['y'] < WODOSPAD_DOL:
            k['y'] = WODOSPAD_GORA
            k['bok'] = los_wody.uniform(-WODOSPAD_SZEROKOSC / 2, WODOSPAD_SZEROKOSC / 2)
        k['wezel'].setPosition([WODOSPAD_X + kz_w * k['bok'] + kx_w * 0.3,
                                k['y'],
                                WODOSPAD_Z - kx_w * k['bok'] + kz_w * 0.3])
        k['wezel'].setEuler([obrot_wodospadu, 0, 0])
    for kula, faza in piana:
        skala = 1.0 + 0.15 * math.sin(t * 1.5 + faza)
        kula.setScale([skala, skala * 0.6, skala])


vizact.onupdate(0, wodospad)

DZWIEK_WIATRU = 'assets/wiatr.wav'
GLOSNOSC_WIATRU = 0.5

try:
    sciezka_dzwieku = os.path.join(PROJECT_DIR, DZWIEK_WIATRU)
    if os.path.exists(sciezka_dzwieku):
        szum_wiatru = viz.addAudio(sciezka_dzwieku)
        szum_wiatru.loop(viz.ON)
        szum_wiatru.volume(GLOSNOSC_WIATRU)
        szum_wiatru.play()
    else:
        print('Brak pliku dzwieku:', sciezka_dzwieku)
except Exception as exc:
    print('DZWIEK WIATRU - BLAD, scena dziala bez dzwieku:', exc)
PTAK_KOLOR = [.22, .25, .30]
los_ptakow = random.Random(11)
ptaki = []


def ptak():
    cialo = viz.addGroup()
    tulow = vizshape.addSphere(radius=0.18, slices=10, stacks=6)
    tulow.setParent(cialo)
    tulow.setScale([0.7, 0.6, 1.8])
    tulow.color(PTAK_KOLOR)
    skrzydla = []
    for strona in (-1, 1):
        zawias = viz.addGroup()
        zawias.setParent(cialo)
        skrzydlo = vizshape.addBox(size=[1.1, 0.04, 0.4])
        skrzydlo.setParent(zawias)
        skrzydlo.setPosition([strona * 0.6, 0, 0])
        skrzydlo.color(PTAK_KOLOR)
        skrzydla.append((zawias, strona))
    return cialo, skrzydla


for nazwa, ile, r_min, r_max, h_min, h_max in [('srodek', 4, 16, 24, 14, 20),
                                                ('daleko', 4, 24, 34, 18, 26)]:
    sx, sy, sz, sr = WYSPY[nazwa]
    for _ in range(ile):
        cialo, skrzydla = ptak()
        ptaki.append({'cialo': cialo, 'skrzydla': skrzydla, 'srodek': (sx, sz),
                      'r': los_ptakow.uniform(r_min, r_max),
                      'h': sy + los_ptakow.uniform(h_min, h_max),
                      'kat': los_ptakow.uniform(0, 2 * math.pi),
                      'omega': los_ptakow.uniform(0.08, 0.14) * los_ptakow.choice((-1, 1)),
                      'faza': los_ptakow.uniform(0, 6.28)})


def lot_ptakow():
    t = viz.tick()
    for p in ptaki:
        kat = p['kat'] + p['omega'] * t
        x = p['srodek'][0] + p['r'] * math.cos(kat)
        z = p['srodek'][1] + p['r'] * math.sin(kat)
        y = p['h'] + 1.5 * math.sin(0.4 * t + p['faza'])
        dx = -p['r'] * p['omega'] * math.sin(kat)
        dz = p['r'] * p['omega'] * math.cos(kat)
        przechyl = -18 if p['omega'] > 0 else 18
        p['cialo'].setPosition([x, y, z])
        p['cialo'].setEuler([math.degrees(math.atan2(dx, dz)), 0, przechyl])
        macha = math.sin(0.35 * t + p['faza']) > 0.2
        kat_skrzydla = 28 * math.sin(7 * t + p['faza']) if macha else 8
        for zawias, strona in p['skrzydla']:
            zawias.setEuler([0, 0, -strona * kat_skrzydla])


vizact.onupdate(0, lot_ptakow)


HX, HY, HZ = PX - 5.0, PY, PZ + 0.5
pien_hustawki = vizshape.addCylinder(height=3.6, radius=0.24)
pien_hustawki.setPosition([HX, HY + 1.8, HZ])
pien_hustawki.color(PIEN)
for dx, dy, dz, r in [(0, 4.3, 0, 1.6), (1.0, 3.9, 0.4, 1.2), (-0.9, 4.0, -0.3, 1.2), (2.0, 3.7, 0, 1.0)]:
    korona = vizshape.addSphere(radius=r, slices=12, stacks=8)
    korona.setPosition([HX + dx, HY + dy, HZ + dz])
    korona.color(LISCIE)
galaz = vizshape.addCylinder(height=2.4, radius=0.1)
galaz.setEuler([0, 0, 90])
galaz.setPosition([HX + 1.2, HY + 3.1, HZ])
galaz.color(PIEN)

hustawka = viz.addGroup()
hustawka.setPosition([HX + 1.9, HY + 3.05, HZ])
for bok in (-0.4, 0.4):
    lina = vizshape.addCylinder(height=2.45, radius=0.02)
    lina.setParent(hustawka)
    lina.setPosition([bok, -1.225, 0])
    lina.color([.80, .72, .55])
siedzisko = vizshape.addBox(size=[1.0, 0.07, 0.38])
siedzisko.setParent(hustawka)
siedzisko.setPosition([0, -2.45, 0])
siedzisko.color(RAMA)


DREWNO = [.93, .62, .20]
DACH = [.25, .27, .30]
ZJEZDZALNIA = [.85, .22, .15]
PIASEK = [.90, .80, .55]


def slupek_placu(x, z, h, kolor=DREWNO, r=0.07):
    n = vizshape.addCylinder(height=h, radius=r)
    n.setPosition([x, PY + h / 2, z])
    n.color(kolor)
    return n


def belka(x, y, z, sx, sy, sz, kolor=DREWNO, euler=(0, 0, 0)):
    n = vizshape.addBox(size=[sx, sy, sz])
    n.setPosition([x, y, z])
    n.setEuler(list(euler))
    n.color(kolor)
    return n


WX_, WZ_ = PX + 2.0, PZ - 1.0
for dx in (-0.75, 0.75):
    for dz in (-0.75, 0.75):
        slupek_placu(WX_ + dx, WZ_ + dz, 3.0)
belka(WX_, PY + 1.4, WZ_, 1.7, 0.1, 1.7)
for dz in (-0.75, 0.75):
    belka(WX_, PY + 1.9, WZ_ + dz, 1.5, 0.06, 0.06)
belka(WX_ - 0.75, PY + 1.9, WZ_, 0.06, 0.06, 1.5)
dach = vizshape.addCylinder(height=1.0, topRadius=0.0, bottomRadius=1.4, slices=4)
dach.setPosition([WX_, PY + 3.5, WZ_])
dach.setEuler([45, 0, 0])
dach.color(DACH)
belka(WX_ + 1.9, PY + 0.75, WZ_, 2.9, 0.06, 0.8, ZJEZDZALNIA, (0, 0, -29))
for dz in (-0.42, 0.42):
    belka(WX_ + 1.9, PY + 0.9, WZ_ + dz, 2.9, 0.25, 0.05, ZJEZDZALNIA, (0, 0, -29))
for i in range(6):
    belka(WX_, PY + 0.12 + i * 0.24, WZ_ - 0.95 - (5 - i) * 0.28, 0.9, 0.06, 0.3)
for dx in (-0.48, 0.48):
    belka(WX_ + dx, PY + 0.75, WZ_ - 1.65, 0.06, 0.06, 2.0, DREWNO, (0, 40, 0))

SX_, SZ_ = PX - 1.5, PZ - 3.5
for dx, dz, sx, sz in [(0, -1.2, 2.5, 0.12), (0, 1.2, 2.5, 0.12), (-1.2, 0, 0.12, 2.5), (1.2, 0, 0.12, 2.5)]:
    belka(SX_ + dx, PY + 0.12, SZ_ + dz, sx, 0.24, sz)
belka(SX_, PY + 0.05, SZ_, 2.3, 0.1, 2.3, PIASEK)
kopiec = vizshape.addSphere(radius=0.8, slices=14, stacks=8)
kopiec.setPosition([SX_ + 0.3, PY + 0.1, SZ_ - 0.2])
kopiec.setScale([1.0, 0.55, 1.0])
kopiec.color(PIASEK)

DRX_, DRZ_ = PX - 1.5, PZ + 4.0
for dx in (-1.5, 1.5):
    for dz in (-0.4, 0.4):
        slupek_placu(DRX_ + dx, DRZ_ + dz, 1.9)
for i in range(7):
    belka(DRX_ - 1.5 + i * 0.5, PY + 1.9, DRZ_, 0.05, 0.05, 0.9, [.75, .40, .12])
for dz in (-0.4, 0.4):
    belka(DRX_, PY + 1.9, DRZ_ + dz, 3.1, 0.08, 0.08)


def kolysanie():
    t = viz.tick()
    kat = 10 * math.sin(1.6 * t) + 4 * math.sin(0.45 * t)
    hustawka.setEuler([0, kat, 0])


vizact.onupdate(0, kolysanie)


los_dmuchawcow = random.Random(5)
glowki = []
for nazwa, ile in [('start', 20), ('blisko', 30), ('srodek', 25), ('daleko', 30)]:
    DX_, DY_, DZ_, DR_ = WYSPY[nazwa]
    for _ in range(ile):
        kat = los_dmuchawcow.uniform(0, 2 * math.pi)
        odl = (DR_ - 1.0) * math.sqrt(los_dmuchawcow.random())
        x, z = DX_ + odl * math.cos(kat), DZ_ + odl * math.sin(kat)
        if nazwa == 'daleko' and math.hypot(x - STAW_X, z - STAW_Z) < 5.5:
            continue
        h = los_dmuchawcow.uniform(0.35, 0.6)
        lodyga = vizshape.addCylinder(height=h, radius=0.012)
        lodyga.setPosition([x, DY_ + h / 2, z])
        lodyga.color([.35, .55, .25])
        glowka = vizshape.addSphere(radius=0.11, slices=10, stacks=8)
        glowka.setPosition([x, DY_ + h + 0.08, z])
        glowka.color([.97, .97, .95])
        glowka.disable(viz.LIGHTING)
        glowka.alpha(0.85)
        glowki.append([x, DY_ + h + 0.08, z])

nasiona = []
for _ in range(150):
    nasiono = vizshape.addSphere(radius=0.045, slices=6, stacks=4)
    nasiono.color(CHMURA)
    nasiono.disable(viz.LIGHTING)
    nasiono.alpha(0)
    nasiona.append({'wezel': nasiono, 'zyje': False, 'poz': [0, 0, 0], 'wiek': 0.0,
                    'zycie': 1.0, 'faza': 0.0})
zapas_nasion = 0.0


def dmuchawce():
    global zapas_nasion
    dt = min(viz.getFrameElapsed(), .05)
    t = viz.tick()
    zapas_nasion += dt * (22.0 if podmuch_nasion else 4.0)
    kat = math.radians(WIATR_KIERUNEK)
    kx, kz = math.sin(kat), math.cos(kat)
    for n in nasiona:
        if not n['zyje']:
            if zapas_nasion >= 1.0:
                zapas_nasion -= 1.0
                n['zyje'] = True
                n['poz'] = list(los_dmuchawcow.choice(glowki))
                n['wiek'] = 0.0
                n['zycie'] = los_dmuchawcow.uniform(7, 12)
                n['faza'] = los_dmuchawcow.uniform(0, 6.28)
            else:
                continue
        n['wiek'] += dt
        if n['wiek'] >= n['zycie']:
            n['zyje'] = False
            n['wezel'].alpha(0)
            continue
        predkosc = 2.0 + (1.5 if podmuch_nasion else 0.0)
        n['poz'][0] += (kx * predkosc + 0.4 * math.sin(t * 1.3 + n['faza'])) * dt
        n['poz'][1] += (0.45 + 0.3 * math.sin(t * 2.1 + n['faza'])) * dt
        n['poz'][2] += (kz * predkosc + 0.4 * math.cos(t * 1.1 + n['faza'])) * dt
        n['wezel'].setPosition(n['poz'])
        n['wezel'].alpha(0.9 * min(1.0, n['wiek'] / 0.5, (n['zycie'] - n['wiek']) / 2.0))
    zapas_nasion = min(zapas_nasion, 3.0)


vizact.onupdate(0, dmuchawce)
def deska(x, y, z, sx, sy, sz, kolor, yaw=0, pitch=0, roll=0):
    n = vizshape.addBox(size=[sx, sy, sz])
    n.setPosition([x, y, z])
    n.setEuler([yaw, pitch, roll])
    n.color(kolor)
    return n


DESKI = [.62, .44, .26]

TX, TY, TZ, TR = WYSPY['blisko']
tk = math.atan2(-0.94, -0.34)
tkx, tkz = math.sin(tk), math.cos(tk)
T_DL, T_SZ = 6.5, 3.0
tcx, tcz = TX + tkx * (TR + 1.0), TZ + tkz * (TR + 1.0)
tyaw = math.degrees(tk)
deska(tcx, TY + 0.05, tcz, T_SZ, 0.2, T_DL, DESKI, tyaw)
POMOSTY.append({'x': tcx, 'z': tcz, 'kx': tkx, 'kz': tkz, 'dl': T_DL, 'sz': T_SZ,
                'y': TY + 0.15, 'luk': 0.0})
for strona in (-1, 1):
    for i in range(7):
        o = -T_DL / 2 + 1.2 + i * (T_DL - 1.2) / 6
        bx = tcx + tkx * o + tkz * strona * (T_SZ / 2 - 0.05)
        bz = tcz + tkz * o - tkx * strona * (T_SZ / 2 - 0.05)
        deska(bx, TY + 0.65, bz, 0.08, 1.0, 0.08, DESKI, tyaw)
    bx = tcx + tkx * 0.6 + tkz * strona * (T_SZ / 2 - 0.05)
    bz = tcz + tkz * 0.6 - tkx * strona * (T_SZ / 2 - 0.05)
    deska(bx, TY + 1.15, bz, 0.1, 0.08, T_DL - 1.2, DESKI, tyaw)
ex, ez = tcx + tkx * (T_DL / 2 - 0.05), tcz + tkz * (T_DL / 2 - 0.05)
deska(ex, TY + 1.15, ez, T_SZ, 0.08, 0.1, DESKI, tyaw)
for strona in (-1, 0, 1):
    deska(ex + tkz * strona * 1.4, TY + 0.65, ez - tkx * strona * 1.4, 0.08, 1.0, 0.08, DESKI, tyaw)
for o in (-1.0, 1.5):
    for strona in (-1, 1):
        px = tcx + tkx * o + tkz * strona * 1.2
        pz = tcz + tkz * o - tkx * strona * 1.2
        podpora = vizshape.addCylinder(height=3.0, radius=0.1)
        podpora.setPosition([px, TY - 1.5, pz])
        podpora.color(DESKI)


MX, MY, MZ, MR = WYSPY['srodek']
mx, mz = MX + 4.0, MZ - 1.0
wieza = vizshape.addCylinder(height=7.0, topRadius=1.1, bottomRadius=1.6, slices=16)
wieza.setPosition([mx, MY + 3.5, mz])
wieza.color([.93, .90, .82])
dach_wiatraka = vizshape.addCylinder(height=2.0, topRadius=0.0, bottomRadius=1.4, slices=16)
dach_wiatraka.setPosition([mx, MY + 8.0, mz])
dach_wiatraka.color([.62, .25, .18])
myaw = math.atan2(-mx, -mz)
drzwi = deska(mx + 1.55 * math.sin(myaw), MY + 0.9, mz + 1.55 * math.cos(myaw),
              0.9, 1.8, 0.1, DESKI, math.degrees(myaw))
wirnik = viz.addGroup()
wirnik.setPosition([mx + 1.5 * math.sin(myaw), MY + 6.4, mz + 1.5 * math.cos(myaw)])
os_ = vizshape.addSphere(radius=0.3, slices=10, stacks=8)
os_.setParent(wirnik)
os_.color(DESKI)
for i in range(4):
    ramie = viz.addGroup()
    ramie.setParent(wirnik)
    ramie.setEuler([0, 0, i * 90])
    listwa = vizshape.addBox(size=[0.15, 5.0, 0.1])
    listwa.setParent(ramie)
    listwa.setPosition([0, 2.6, 0])
    listwa.color(DESKI)
    plotno_skrzydla = vizshape.addBox(size=[1.0, 4.0, 0.04])
    plotno_skrzydla.setParent(ramie)
    plotno_skrzydla.setPosition([0.55, 3.0, 0])
    plotno_skrzydla.color([.95, .93, .86])
kat_wirnika = 0.0


def wiatrak():
    global kat_wirnika
    dt = min(viz.getFrameElapsed(), .05)
    t = viz.tick()
    podmuch = 0.5 + 0.5 * math.sin(t * 0.5)
    kat_wirnika += (25 + 45 * podmuch) * dt
    wirnik.setEuler([math.degrees(myaw), 0, kat_wirnika])


vizact.onupdate(0, wiatrak)


BX, BY, BZ, BR = WYSPY['daleko']
m_o = BR - 3.4
mcx, mcz = BX + kx_w * m_o, BZ + kz_w * m_o
mkx, mkz = kz_w, -kx_w
M_DL, M_SZ, M_LUK = 9.5, 1.6, 1.0
myaw_m = math.degrees(math.atan2(mkx, mkz))
POMOSTY.append({'x': mcx, 'z': mcz, 'kx': mkx, 'kz': mkz, 'dl': M_DL, 'sz': M_SZ,
                'y': BY + 0.05, 'luk': M_LUK})
for i in range(14):
    u0, u1 = -1 + i * 2 / 14.0, -1 + (i + 1) * 2 / 14.0
    um = (u0 + u1) / 2
    o = um * M_DL / 2
    y = BY + 0.05 + M_LUK * (1 - um * um) - 0.06
    nachylenie = math.degrees(math.atan(-2 * M_LUK * um * 2 / M_DL))
    deska(mcx + mkx * o, y, mcz + mkz * o, M_SZ, 0.1, M_DL / 14 + 0.05, DESKI,
          myaw_m, -nachylenie)
    if i % 2 == 0:
        for strona in (-1, 1):
            deska(mcx + mkx * o + mkz * strona * 0.75, y + 0.5, mcz + mkz * o - mkx * strona * 0.75,
                  0.07, 0.9, 0.07, DESKI, myaw_m)

los_kamieni = random.Random(9)
for i in range(14):
    kat = i * 2 * math.pi / 14 + los_kamieni.uniform(-.1, .1)
    r = los_kamieni.uniform(0.35, 0.7)
    kamien = vizshape.addSphere(radius=r, slices=10, stacks=6)
    kamien.setPosition([STAW_X + 5.2 * math.cos(kat), BY + 0.05, STAW_Z + 5.2 * math.sin(kat)])
    kamien.setScale([1.2, 0.6, 1.0])
    kamien.color([.55, .55, .58])
for i in range(7):
    kat = los_kamieni.uniform(0, 2 * math.pi)
    odl = los_kamieni.uniform(1.0, 4.0)
    lx, lz = STAW_X + odl * math.cos(kat), STAW_Z + odl * math.sin(kat)
    lisc = vizshape.addCylinder(height=0.02, radius=0.45, slices=14)
    lisc.setPosition([lx, BY + 0.07, lz])
    lisc.color([.25, .60, .30])
    kwiat = vizshape.addSphere(radius=0.16, slices=10, stacks=6)
    kwiat.setPosition([lx + 0.1, BY + 0.14, lz])
    kwiat.setScale([1, 0.6, 1])
    kwiat.color([1.0, .75, .85] if i % 2 else [1.0, 1.0, .95])


AX, AY, AZ, AR = WYSPY['mala1']
bx, bz = AX + 3.0, AZ + 0.2
balon = viz.addGroup()
balon.setPosition([bx, AY, bz])
powloka = vizshape.addSphere(radius=3.5, slices=20, stacks=14)
powloka.setParent(balon)
powloka.setPosition([0, 11.5, 0])
powloka.setScale([1, 1.15, 1])
powloka.color([.90, .25, .22])
for wys, kolor in [(11.5, [1.0, .82, .25]), (13.3, [1.0, .95, .85]), (9.7, [1.0, .95, .85])]:
    pas = vizshape.addCylinder(height=0.6, radius=3.5 * math.sqrt(max(0.05, 1 - ((wys - 11.5) / 4.0) ** 2)) + 0.05, slices=20)
    pas.setParent(balon)
    pas.setPosition([0, wys, 0])
    pas.color(kolor)
dol_powloki = vizshape.addCylinder(height=2.0, topRadius=2.6, bottomRadius=0.7, slices=16)
dol_powloki.setParent(balon)
dol_powloki.setPosition([0, 7.6, 0])
dol_powloki.color([.90, .25, .22])
kosz = vizshape.addBox(size=[1.2, 1.0, 1.2])
kosz.setParent(balon)
kosz.setPosition([0, 5.0, 0])
kosz.color([.55, .38, .20])
for dx, dz in [(-0.55, -0.55), (0.55, -0.55), (-0.55, 0.55), (0.55, 0.55)]:
    linka = vizshape.addCylinder(height=1.4, radius=0.02)
    linka.setParent(balon)
    linka.setPosition([dx * 0.9, 6.2, dz * 0.9])
    linka.color([.80, .72, .55])
cuma = vizshape.addCylinder(height=5.5, radius=0.03)
cuma.setParent(balon)
cuma.setPosition([0, 2.0, 0])
cuma.color([.80, .72, .55])
palik = vizshape.addCylinder(height=0.5, radius=0.08)
palik.setPosition([bx, AY + 0.25, bz])
palik.color(PIEN)


def balon_lot():
    t = viz.tick()
    balon.setPosition([bx, AY + 0.6 * math.sin(0.5 * t), bz])
    balon.setEuler([0, 2.0 * math.sin(0.4 * t), 2.5 * math.sin(0.33 * t + 1)])


vizact.onupdate(0, balon_lot)


HMX, HMY, HMZ, HMR = WYSPY['mala2']
h1 = (HMX - 1.9, HMZ - 1.0)
h2 = (HMX + 1.9, HMZ - 1.0)
H_DL = math.hypot(h2[0] - h1[0], h2[1] - h1[1])
H_Y = HMY + 1.25
hamak = viz.addGroup()
hamak.setPosition([(h1[0] + h2[0]) / 2, H_Y, (h1[1] + h2[1]) / 2])
hamak_yaw = math.degrees(math.atan2(h2[1] - h1[1], h2[0] - h1[0]))
N_H = 10
for i in range(N_H):
    x0 = -H_DL / 2 + 0.35 + i * (H_DL - 0.7) / N_H
    x1 = x0 + (H_DL - 0.7) / N_H
    xm = (x0 + x1) / 2
    y0 = -0.65 * (1 - (2 * x0 / (H_DL - 0.7)) ** 2)
    y1 = -0.65 * (1 - (2 * x1 / (H_DL - 0.7)) ** 2)
    pas_hamaka = vizshape.addBox(size=[math.hypot(x1 - x0, y1 - y0) + 0.02, 0.04, 0.9])
    pas_hamaka.setParent(hamak)
    pas_hamaka.setPosition([xm, (y0 + y1) / 2, 0])
    pas_hamaka.setEuler([0, 0, math.degrees(math.atan2(y1 - y0, x1 - x0))])
    pas_hamaka.color([.85, .30, .25] if i % 2 else [.96, .88, .62])
for strona in (-1, 1):
    sznur = vizshape.addBox(size=[0.4, 0.03, 0.03])
    sznur.setParent(hamak)
    sznur.setPosition([strona * (H_DL / 2 - 0.17), 0, 0])
    sznur.color([.80, .72, .55])


def hamak_kolysanie():
    t = viz.tick()
    hamak.setEuler([-hamak_yaw, 6 * math.sin(1.1 * t) + 2 * math.sin(0.37 * t), 0])


vizact.onupdate(0, hamak_kolysanie)
KADLUB = [.45, .30, .18]
ZAGIEL = [.97, .95, .90]
SX0 = tcx + tkx * 28
SZ0 = tcz + tkz * 28
SY0 = TY + 1.0
kurs = tk + math.radians(60)
statek_yaw = math.degrees(kurs)
statek = viz.addGroup()


def czesc(wezel, poz, kolor, euler=(0, 0, 0), skala=None):
    wezel.setParent(statek)
    wezel.setPosition(poz)
    wezel.setEuler(list(euler))
    if skala:
        wezel.setScale(skala)
    wezel.color(kolor)
    return wezel


czesc(vizshape.addBox(size=[3.0, 1.4, 8.0]), [0, 0, 0], KADLUB)
czesc(vizshape.addBox(size=[2.12, 1.4, 2.12]), [0, 0, 4.0], KADLUB, (45, 0, 0))
czesc(vizshape.addBox(size=[3.1, 0.25, 8.1]), [0, -0.35, 0], [1.0, .78, .25])
czesc(vizshape.addBox(size=[2.8, 0.1, 9.0]), [0, 0.72, 0.4], [.70, .52, .32])
for strona in (-1, 1):
    czesc(vizshape.addBox(size=[0.08, 0.5, 8.0]), [strona * 1.45, 1.0, 0], KADLUB)
czesc(vizshape.addBox(size=[3.0, 1.0, 2.0]), [0, 1.2, -3.0], KADLUB)

zagle = []
for mz, wysokosc_masztu, szer in [(1.6, 9.0, 4.4), (-1.6, 7.0, 3.6)]:
    czesc(vizshape.addCylinder(height=wysokosc_masztu, radius=0.13), [0, 0.7 + wysokosc_masztu / 2, mz], KADLUB)
    for poziom, h in [(0.55, 3.0), (0.85, 1.8)]:
        y = 0.7 + wysokosc_masztu * poziom
        czesc(vizshape.addCylinder(height=szer + 0.4, radius=0.06), [0, y + h / 2, mz], KADLUB, (0, 0, 90))
        zagiel = czesc(vizshape.addBox(size=[szer * (1 if poziom < 0.7 else 0.75), h, 0.06]),
                       [0, y, mz + 0.15], ZAGIEL)
        zagle.append(zagiel)
flaga = czesc(vizshape.addBox(size=[0.05, 0.5, 0.9]), [0, 10.0, 1.6 - 0.45], [.85, .22, .15])

for dx, dz, r in [(-1.5, -3, 1.6), (1.4, -1, 1.8), (-1.2, 1.5, 1.7), (1.3, 3.5, 1.5), (0, 0, 2.2), (0, 5, 1.2)]:
    oblok = czesc(vizshape.addSphere(radius=r, slices=12, stacks=8), [dx, -1.2, dz], CHMURA, skala=[1.3, 0.5, 1.3])
    oblok.disable(viz.LIGHTING)


def zegluga():
    t = viz.tick()
    przesuniecie = 5.0 * math.sin(0.06 * t)
    x = SX0 + math.sin(kurs) * przesuniecie
    z = SZ0 + math.cos(kurs) * przesuniecie
    statek.setPosition([x, SY0 + 0.5 * math.sin(0.6 * t), z])
    statek.setEuler([statek_yaw, 2.0 * math.sin(0.5 * t), 3.0 * math.sin(0.4 * t)])
    wydecie = 1.0 + 1.5 * (0.5 + 0.5 * math.sin(0.7 * t))
    for zagiel in zagle:
        zagiel.setScale([1, 1, wydecie])
    flaga.setEuler([12 * math.sin(3.0 * t), 0, 0])


vizact.onupdate(0, zegluga)


OPISY_WYSP = [
    ('blisko', 'start', 'Wyspa Widoków', 'Wejdź na taras\ni stań nad chmurami.'),
    ('srodek', 'blisko', 'Wyspa Wiatru', 'Wiatrak kręci się\nw rytmie podmuchów.'),
    ('daleko', 'srodek', 'Wyspa Wodospadu', 'Przejdź przez mostek\ni patrz, jak woda\nspada w chmury.'),
    ('mala1', 'daleko', 'Wyspa Balonu', 'Balon czeka\nna lekki wiatr.'),
    ('mala2', 'blisko', 'Wyspa Odpoczynku', 'Połóż się w myślach\nw hamaku i odpocznij.'),
    ('mala3', 'start', 'Wyspa Zabawy', 'Huśtawka, zjeżdżalnia\ni piaskownica.\nBaw się bez celu.'),
]


def wolne_miejsce_tabliczki(nazwa, x, z):
    wx, wy, wz, wr = WYSPY[nazwa]
    przeszkody = [(wx + dx, wz + dz) for dx, dz, w in DRZEWA[nazwa]]
    przeszkody += [(mx, mz) for mx, mz, mr in WOLNE_MIEJSCA]
    if nazwa == 'mala3':
        przeszkody.append((HX, HZ))
    return min([math.hypot(x - px, z - pz) for px, pz in przeszkody] + [99])


def tabliczka_wyspy(nazwa, inna, tytul, opis):
    wx, wy, wz, wr = WYSPY[nazwa]
    ox, oy, oz, orr = WYSPY[inna]
    d = math.hypot(ox - wx, oz - wz)
    dx, dz = (ox - wx) / d, (oz - wz) / d
    najlepsze = None
    for strona in (-1, 1):
        x = wx + dx * (wr - 2.5) + dz * strona * 2.0
        z = wz + dz * (wr - 2.5) - dx * strona * 2.0
        luz = wolne_miejsce_tabliczki(nazwa, x, z)
        if najlepsze is None or luz > najlepsze[0]:
            najlepsze = (luz, x, z)
    luz, x, z = najlepsze
    tablica = vizshape.addBox(size=[1.5, 0.95, .05])
    tablica.color(RAMA)
    lico = vizshape.addQuad(size=[1.38, 0.83])
    lico.setParent(tablica)
    lico.setPosition([0, 0, -0.03])
    lico.color([.93, .87, .72])
    lico.disable(viz.CULL_FACE)
    lico.disable(viz.LIGHTING)
    napis_t = viz.addText3D(tytul + '\n' + opis)
    napis_t.setParent(tablica)
    napis_t.alignment(viz.ALIGN_CENTER_CENTER)
    napis_t.setPosition([0, 0, -0.04])
    napis_t.setScale([0.075] * 3)
    napis_t.color([.25, .16, .08])
    napis_t.disable(viz.LIGHTING)
    tablica.setPosition([x, wy + 1.35, z])
    tablica.setEuler([math.degrees(math.atan2(-dx, -dz)), 0, 0])
    nozka = vizshape.addCylinder(height=0.9, radius=0.05)
    nozka.setPosition([x, wy + 0.45, z])
    nozka.color(RAMA)


for opis_wyspy in OPISY_WYSP:
    tabliczka_wyspy(*opis_wyspy)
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
vizact.onkeydown('t',test_marker)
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
print('ENTER/A: START | T/trigger: TEST | E/B: END | R: RESET | HOME: view | ESC: exit')
