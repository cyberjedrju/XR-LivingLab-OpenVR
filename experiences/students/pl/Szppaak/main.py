# -*- coding: utf-8 -*-
"""Nocna plaża - ćwiczenie "Blisko-daleko" (XR Living Lab, Vizard 8.3.1).
Night beach - "Near-far" exercise.

PL: Inspiracja MBCT (katalog ćwiczeń, nr 3): elastyczne kierowanie uwagą i dystans do
bieżących myśli. Stoisz tuż przy morzu (kierunek +Z). ZA TOBĄ (kierunek -Z) jest życie:
lampy, taras z rozmowami, ścieżka do miasta. Odwrócenie się jest dobrowolne - kamera
NIE jest poruszana automatycznie. Prototyp, nie zwalidowana interwencja kliniczna.
EN: MBCT-inspired (catalogue exercise no. 3): flexible attention and distance from
thoughts. You stand at the water's edge facing the sea; life (lamps, terrace, path to
the city) is behind you. Turning around is voluntary; the camera is never moved for you.

Autor / Author: Alicja Szpak (GitHub: Szppaak). Licencja / License: GPL-3.0.
Brak zewnętrznych zasobów / No external assets: only simple Vizard shapes.

Klawisze / Keys (zgodne z szablonem / as in the template):
  ENTER / A   - START          E / B  - END
  SPACE / trigger - marker TEST
  R           - przerwanie + reset / abort + reset
  strzałki / arrows - rozglądanie (desktop); VR: obróć się fizycznie
  HOME        - widok początkowy / reset view
  N           - (tylko testy) następny etap / (testing only) next stage
  ESC         - wyjście / exit
Zmiany względem szablonu oznaczone / Changes vs. template are marked: [MOJE]
"""
# Shared startup pattern / Wspolny schemat uruchomienia (WorldViz Vizard 8.3.1).
import math
import random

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
MARKER_MODE = 'OFF'        # 'OFF', 'TTL', 'NDT'
TTL_PORT = None            # Verified LPT I/O address / Sprawdzony adres LPT
TTL_PULSE_SECONDS = 0.2    # Pulse width / Szerokosc impulsu
TTL_GAP_SECONDS = 0.05     # Zero interval / Przerwa w stanie 0
SESSION_SECONDS = 310      # [MOJE] scenariusz trwa 300 s i sam wywoła end(); to tylko bezpiecznik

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

def _krok():
    """[MOJE] Krok płynnego podświetlania na klatkę (przejście ~3 s)."""
    return min(viz.getFrameElapsed(), 0.1) / 3.0

# ----- YOUR SCENE / TWOJA SCENA -----
# ---------------------------------------------------------------------------
# POMOCNICZE
# ---------------------------------------------------------------------------
def flat(node, color, alpha=None):
    node.disable(viz.LIGHTING)
    node.color(color)
    if alpha is not None:
        node.alpha(alpha)
    return node

def miekki(node):
    """Półprzezroczyste elementy nie zasłaniają się nawzajem."""
    try:
        node.disable(viz.DEPTH_WRITE)
    except Exception:
        pass
    return node

def okrag(radius):
    try:
        return vizshape.addCircle(radius, axis=vizshape.AXIS_Y)
    except Exception:
        return vizshape.addPlane(size=(radius * 2, radius * 2), axis=vizshape.AXIS_Y)

def lerp(a, b, t):
    return [a[i] + (b[i] - a[i]) * t for i in range(3)]

# ---------------------------------------------------------------------------
# PODŚWIETLENIE PLANÓW (poziom 0..1, płynne przejścia ~3 s)
#  blisko  = mokry piasek i pianka u stóp
#  srednio = ciemne fale
#  daleko  = horyzont, księżyc, światła w oddali
#  zycie   = światła, taras i miasto ZA Tobą
# ---------------------------------------------------------------------------
PLANY = {'blisko': [], 'srednio': [], 'daleko': [], 'zycie': []}
poziom = dict((k, 0.0) for k in PLANY)
cel = dict((k, 0.0) for k in PLANY)

def rejestruj(plan, node, alfa_bazowa, alfa_wysoka):
    node.alpha(alfa_bazowa)
    if plan is not None:
        PLANY[plan].append((node, alfa_bazowa, alfa_wysoka))
    return node

def odswiez_podswietlenie():
    for plan, lista in PLANY.items():
        stary = poziom[plan]
        if stary < cel[plan]:
            poziom[plan] = min(cel[plan], stary + _krok())
        elif stary > cel[plan]:
            poziom[plan] = max(cel[plan], stary - _krok())
        if poziom[plan] != stary:
            p = poziom[plan]
            for node, a0, a1 in lista:
                node.alpha(a0 + (a1 - a0) * p)

# ---------------------------------------------------------------------------
# STAŁE UKŁADU
# ---------------------------------------------------------------------------
SHORE = 2.8          # linia wody (stoisz w z=0, woda zaczyna się 2,8 m przed Tobą)
TLO = [0.015, 0.02, 0.06]
viz.clearcolor(TLO)
CIEPLY = [1.0, 0.78, 0.42]

# ---------------------------------------------------------------------------
# NIEBO: przed Tobą chłodne, za Tobą cieplejsze (poświata miasta)
# ---------------------------------------------------------------------------
for i in range(24):
    t = i / 23.0
    pas = vizshape.addBox(size=[1000, 10.2, 1])
    pas.setPosition([0, i * 10 + 5, 470])
    flat(pas, lerp([0.10, 0.14, 0.26], TLO, min(1.0, t * 1.4)))
    pas2 = vizshape.addBox(size=[1000, 10.2, 1])
    pas2.setPosition([0, i * 10 + 5, -470])
    flat(pas2, lerp([0.24, 0.15, 0.14], TLO, min(1.0, t * 1.2)))

random.seed(5)
for _ in range(6):
    ch = vizshape.addSphere(radius=1, slices=10, stacks=10)
    ch.setScale([random.uniform(50, 90), 3.5, random.uniform(8, 14)])
    ch.setPosition([random.uniform(-250, 250), random.uniform(45, 100), 420])
    flat(ch, [0.14, 0.17, 0.28], alpha=0.14)
    miekki(ch)

random.seed(7)
for sgn, n in ((1, 70), (-1, 25)):
    for _ in range(n):
        az = math.radians(random.uniform(-70, 70))
        el = math.radians(random.uniform(12, 62))
        r = 350.0
        g = vizshape.addSphere(radius=0.5, slices=4, stacks=4)
        g.setPosition([r * math.cos(el) * math.sin(az), r * math.sin(el),
                       sgn * r * math.cos(el) * math.cos(az)])
        flat(g, [0.85, 0.88, 1.0], alpha=random.uniform(0.3, 0.75))

# ---------------------------------------------------------------------------
# PIASEK I WODA
# ---------------------------------------------------------------------------
# piasek: ciemniejszy przy wodzie, jaśniejszy w świetle lamp za Tobą
ZAKRES = [(SHORE, -3, [0.09, 0.08, 0.07]), (-3, -12, [0.13, 0.11, 0.09]),
          (-12, -26, [0.19, 0.16, 0.12]), (-26, -45, [0.17, 0.14, 0.11]),
          (-45, -80, [0.11, 0.10, 0.09])]
for z_a, z_b, kol in ZAKRES:
    p = vizshape.addPlane(size=(200, abs(z_a - z_b) + 0.05), axis=vizshape.AXIS_Y)
    p.setPosition([0, 0, (z_a + z_b) / 2.0])
    flat(p, kol)

# teren za plażą (do miasta)
grunt = vizshape.addPlane(size=(900, 320), axis=vizshape.AXIS_Y)
grunt.setPosition([0, -0.03, -240])
flat(grunt, [0.04, 0.04, 0.05])

# mokry piasek, na którym stoisz
mokry = vizshape.addBox(size=[200, 0.004, SHORE + 1.8])
mokry.setPosition([0, 0.004, (SHORE - 1.8) / 2.0])
flat(mokry, [0.05, 0.05, 0.06], alpha=0.65)
miekki(mokry)

# delikatny połysk mokrego piasku (podświetlany przy planie "blisko")
blysk = vizshape.addBox(size=[200, 0.005, SHORE + 0.6])
blysk.setPosition([0, 0.007, (SHORE - 0.6) / 2.0])
flat(blysk, [0.50, 0.56, 0.68])
miekki(blysk)
rejestruj('blisko', blysk, 0.04, 0.16)

DL_WODY = 480 - SHORE
woda = vizshape.addPlane(size=(1000, DL_WODY), axis=vizshape.AXIS_Y)
woda.setPosition([0, -0.05, SHORE + DL_WODY / 2.0])
flat(woda, [0.012, 0.03, 0.07])          # ciemna woda

for z_c, dl, al in ((255, 130, 0.20), (400, 150, 0.35)):
    w2 = vizshape.addPlane(size=(1000, dl), axis=vizshape.AXIS_Y)
    w2.setPosition([0, -0.04, z_c])
    flat(w2, [0.06, 0.10, 0.18], alpha=al)
    miekki(w2)

# ---------------------------------------------------------------------------
# BLISKI PLAN: kamienie, muszle, kłoda
# ---------------------------------------------------------------------------
random.seed(11)
for _ in range(16):
    k = vizshape.addSphere(radius=random.uniform(0.03, 0.10), slices=10, stacks=10)
    k.setScale([1, 0.5, random.uniform(0.8, 1.3)])
    k.setPosition([random.uniform(-2.8, 2.8), 0.025, random.uniform(-0.8, SHORE - 0.5)])
    flat(k, lerp([0.13, 0.13, 0.13], [0.24, 0.23, 0.22], random.random()))

kloda = vizshape.addCylinder(2.0, 0.12, slices=10)
kloda.setPosition([-2.6, 0.10, 0.6])
kloda.setEuler([30, 0, 90])
flat(kloda, [0.14, 0.11, 0.08])

# ---------------------------------------------------------------------------
# FALE: ciemne, delikatne linie piany + język fali u stóp
# ---------------------------------------------------------------------------
FALE = []
random.seed(3)
# z0, amplituda ruchu [m], alfa piany, okres [s]
RZEDY = [(SHORE + 2.6, 0.30, 0.22, 9.0), (SHORE + 5.3, 0.28, 0.19, 10.5),
         (SHORE + 8.8, 0.24, 0.15, 8.5), (SHORE + 13.8, 0.20, 0.12, 11.0),
         (SHORE + 20.0, 0.16, 0.10, 9.5), (SHORE + 29.0, 0.12, 0.08, 10.0),
         (SHORE + 42.0, 0.10, 0.06, 10.5)]
for z0, amp, al, per in RZEDY:
    x = -70.0
    while x < 70.0:
        w = random.uniform(4, 12)
        seg = vizshape.addBox(size=[w, 0.02, 0.12 + z0 * 0.004])
        flat(seg, [0.55, 0.60, 0.68])
        miekki(seg)
        rejestruj('srednio', seg, al, min(0.8, al * 2.6))
        FALE.append((seg, x + w / 2.0, z0, amp, per, random.uniform(0, 6.28)))
        x += w + random.uniform(1.5, 5.0)

jezyk = vizshape.addBox(size=[200, 0.005, 2.0])
flat(jezyk, [0.04, 0.05, 0.08], alpha=0.32)
miekki(jezyk)
krawedz = vizshape.addBox(size=[200, 0.02, 0.10])
flat(krawedz, [0.62, 0.68, 0.76])
miekki(krawedz)
rejestruj('blisko', krawedz, 0.25, 0.60)

def ruch_fal():
    t = viz.tick()
    for seg, x, z0, amp, per, ph in FALE:
        z = z0 + amp * math.sin(2 * math.pi * t / per + ph + x * 0.05)
        seg.setPosition([x, -0.03, z])
    f = SHORE - 0.45 + 0.38 * math.sin(2 * math.pi * t / 9.0)
    jezyk.setPosition([0, 0.006, f - 1.0])
    krawedz.setPosition([0, 0.01, f])

# ---------------------------------------------------------------------------
# DALEKI PLAN: księżyc, rozbite odbicie, światła w oddali
# ---------------------------------------------------------------------------
ksiezyc = vizshape.addSphere(radius=6, slices=24, stacks=24)
ksiezyc.setPosition([-40, 45, 250])
flat(ksiezyc, [0.90, 0.92, 0.85])
rejestruj('daleko', ksiezyc, 0.78, 1.0)

for promien, a0, a1 in ((11, 0.09, 0.26), (20, 0.04, 0.11)):
    halo = vizshape.addSphere(radius=promien, slices=20, stacks=20)
    halo.setPosition([-40, 45, 250])
    flat(halo, [0.85, 0.9, 1.0])
    miekki(halo)
    rejestruj('daleko', halo, a0, a1)

for zz in (30, 50, 75, 105, 140, 180, 225, 275, 330, 390):
    odb = vizshape.addBox(size=[0.6 + (400 - zz) * 0.012, 0.01, 7.0])
    odb.setPosition([-0.16 * zz, -0.035, zz])
    flat(odb, [0.78, 0.83, 0.88])
    miekki(odb)
    rejestruj('daleko', odb, 0.10, 0.36)

for x in (-60, -22, 25, 68):
    s = vizshape.addSphere(radius=0.6, slices=8, stacks=8)
    s.setPosition([x, 1.5, 395])
    flat(s, [1.0, 0.82, 0.50])
    rejestruj('daleko', s, 0.45, 1.0)
    r = vizshape.addBox(size=[0.5, 0.01, 18])
    r.setPosition([x, -0.035, 388])
    flat(r, [1.0, 0.82, 0.50])
    miekki(r)
    rejestruj('daleko', r, 0.10, 0.28)

# ===========================================================================
# ZA TOBĄ: ŻYCIE (kierunek -Z)
# ===========================================================================
def plama_swiatla(x, z, promien, plan=None, warstw=6, a0=0.045, a1=0.11):
    """Plama światła na piasku: warstwy o malejącym promieniu = miękki gradient."""
    for k in range(warstw):
        c = okrag(promien * (1 - k * 0.15))
        c.setPosition([x, 0.012 + k * 0.002, z])
        flat(c, [1.0, 0.72, 0.35])
        miekki(c)
        rejestruj(plan, c, a0, a1)

def lampa(x, z, h, plan=None, promien_plamy=3.0):
    """Lampa plażowa: drewniany słup + latarenka + poświata + plama światła."""
    slup = vizshape.addBox(size=[0.1, h, 0.1])
    slup.setPosition([x, h / 2, z])
    flat(slup, [0.20, 0.14, 0.09])
    for y, sz in ((h + 0.02, 0.32), (h + 0.44, 0.36)):
        pl = vizshape.addBox(size=[sz, 0.04, sz])
        pl.setPosition([x, y, z])
        flat(pl, [0.08, 0.06, 0.05])
    dach = vizshape.addCone(radius=0.24, height=0.16, slices=4)
    dach.setPosition([x, h + 0.54, z])
    dach.setEuler([45, 0, 0])
    flat(dach, [0.08, 0.06, 0.05])
    for dx, dz in ((-0.15, -0.15), (0.15, -0.15), (-0.15, 0.15), (0.15, 0.15)):
        sl = vizshape.addBox(size=[0.03, 0.4, 0.03])
        sl.setPosition([x + dx, h + 0.22, z + dz])
        flat(sl, [0.08, 0.06, 0.05])
    wn = vizshape.addBox(size=[0.22, 0.36, 0.22])
    wn.setPosition([x, h + 0.22, z])
    flat(wn, CIEPLY)
    for promien, a0, a1 in ((0.55, 0.12, 0.28), (1.0, 0.05, 0.14)):
        au = vizshape.addSphere(radius=promien, slices=14, stacks=14)
        au.setPosition([x, h + 0.22, z])
        flat(au, [1.0, 0.75, 0.35])
        miekki(au)
        rejestruj(plan, au, a0, a1)
    plama_swiatla(x, z, promien_plamy, plan)

# rząd lamp plażowych tuż za Tobą + girlanda
WYS = 2.1
RZAD = [(-14.0, -13.0), (-7.0, -11.0), (0.0, -10.2), (7.0, -11.0), (14.0, -13.0)]
for x, z in RZAD:
    lampa(x, z, WYS, 'zycie', promien_plamy=3.4)

ZARY = []   # żarówki do delikatnego migotania

def girlanda(p1, p2, y_gora, zwis, n=10, plan='zycie'):
    (x1, z1), (x2, z2) = p1, p2
    for i in range(n + 1):
        s = i / float(n)
        x = x1 + (x2 - x1) * s
        z = z1 + (z2 - z1) * s
        y = y_gora - zwis * (1 - (2 * s - 1) ** 2)
        zar = vizshape.addSphere(radius=0.045, slices=8, stacks=8)
        zar.setPosition([x, y, z])
        flat(zar, [1.0, 0.82, 0.5])
        rejestruj(plan, zar, 0.75, 1.0)
        ZARY.append((zar, random.uniform(0, 6.28)))

for a, b in zip(RZAD[:-1], RZAD[1:]):
    girlanda(a, b, WYS + 0.1, 0.38)

# --- taras / bar plażowy z ludźmi (impreza, z której wyszłaś) ----------------
TX, TZ = -8.0, -31.0       # środek tarasu
platforma = vizshape.addBox(size=[22, 0.25, 12])
platforma.setPosition([TX, 0.125, TZ])
flat(platforma, [0.22, 0.15, 0.10])

blat = vizshape.addBox(size=[7, 1.1, 1.1])
blat.setPosition([TX - 6, 0.8, TZ - 4.8])
flat(blat, [0.16, 0.10, 0.07])
polki = vizshape.addBox(size=[7, 1.8, 0.15])
polki.setPosition([TX - 6, 1.7, TZ - 5.8])
flat(polki, CIEPLY)

STX = [(TX - 11, TZ + 6), (TX + 11, TZ + 6), (TX - 11, TZ - 6), (TX + 11, TZ - 6)]
for x, z in STX:
    sl = vizshape.addBox(size=[0.14, 3.2, 0.14])
    sl.setPosition([x, 1.6, z])
    flat(sl, [0.18, 0.12, 0.08])

random.seed(13)
for a, b in ((STX[0], STX[1]), (STX[2], STX[3]), (STX[0], STX[2]), (STX[1], STX[3]),
             (STX[0], STX[3]), (STX[1], STX[2])):
    girlanda(a, b, 3.15, 0.45, n=12)

for r, a0, a1 in ((9, 0.07, 0.15), (15, 0.04, 0.09)):
    g = vizshape.addSphere(radius=r, slices=16, stacks=16)
    g.setPosition([TX, 2.5, TZ])
    flat(g, [1.0, 0.70, 0.36])
    miekki(g)
    rejestruj('zycie', g, a0, a1)

plama_swiatla(TX, TZ + 6.5, 9.0, 'zycie', warstw=6, a0=0.03, a1=0.07)

# stoliki ze świecami
for x, z in ((TX - 3, TZ + 3), (TX + 1.5, TZ + 4.2), (TX + 5.5, TZ + 1.0), (TX - 1.5, TZ - 1.5)):
    noga = vizshape.addCylinder(0.75, 0.05, slices=8)
    noga.setPosition([x, 0.62, z])
    flat(noga, [0.10, 0.08, 0.06])
    blatek = vizshape.addCylinder(0.05, 0.45, slices=14)
    blatek.setPosition([x, 1.0, z])
    flat(blatek, [0.20, 0.14, 0.10])
    sw = vizshape.addSphere(radius=0.07, slices=8, stacks=8)
    sw.setPosition([x, 1.1, z])
    flat(sw, [1.0, 0.85, 0.5])
    ha = vizshape.addSphere(radius=0.45, slices=10, stacks=10)
    ha.setPosition([x, 1.1, z])
    flat(ha, [1.0, 0.75, 0.35])
    miekki(ha)
    rejestruj('zycie', ha, 0.10, 0.22)

# ludzie: ciemne sylwetki w grupkach, lekko kołyszące się
LUDZIE = []
random.seed(17)
GRUPY = [(TX - 9, TZ + 2), (TX - 4, TZ - 1), (TX - 1, TZ + 6.5), (TX + 4, TZ + 3),
         (TX + 8, TZ - 2), (TX - 6.5, TZ + 6.5), (TX + 2, TZ - 4)]
for gx, gz in GRUPY:
    n = random.choice([2, 3, 3, 4])
    for j in range(n):
        ang = 2 * math.pi * j / n + random.uniform(-0.4, 0.4)
        x = gx + 0.6 * math.cos(ang)
        z = gz + 0.6 * math.sin(ang)
        sk = random.uniform(0.92, 1.08)
        kol = lerp([0.03, 0.03, 0.04], [0.10, 0.08, 0.07], random.random())
        cialo = vizshape.addCylinder(1.35 * sk, 0.19, slices=10)
        cialo.setPosition([x, 0.25 + 0.68 * sk, z])
        flat(cialo, kol)
        glowa = vizshape.addSphere(radius=0.12, slices=8, stacks=8)
        glowa.setPosition([x, 0.25 + 1.5 * sk, z])
        flat(glowa, kol)
        LUDZIE.append((cialo, glowa, x, 0.25 + 0.68 * sk, 0.25 + 1.5 * sk, z, random.uniform(0, 6.28)))

# --- ścieżka do miasta (tylko ją widzisz) --------------------------------
XP = 18.0
sciezka = vizshape.addBox(size=[3.4, 0.03, 180])
sciezka.setPosition([XP, 0.015, -98])
flat(sciezka, [0.17, 0.16, 0.15])

def lampa_uliczna(x, z):
    sl = vizshape.addBox(size=[0.12, 4.5, 0.12])
    sl.setPosition([x, 2.25, z])
    flat(sl, [0.07, 0.07, 0.08])
    gl = vizshape.addSphere(radius=0.22, slices=10, stacks=10)
    gl.setPosition([x, 4.5, z])
    flat(gl, [1.0, 0.85, 0.55])
    ha = vizshape.addSphere(radius=1.0, slices=10, stacks=10)
    ha.setPosition([x, 4.5, z])
    flat(ha, [1.0, 0.75, 0.40])
    miekki(ha)
    ha.alpha(0.10)
    plama_swiatla(x, z, 3.4, None, warstw=3, a0=0.07, a1=0.07)

for i in range(14):
    lampa_uliczna(XP + (2.4 if i % 2 == 0 else -2.4), -16.0 - 12.0 * i)

# daleko: dwie osoby idące ścieżką (sylwetki)
for z in (-48.0, -95.0):
    c = vizshape.addCylinder(1.3, 0.17, slices=8)
    c.setPosition([XP + 0.4, 0.68, z])
    flat(c, [0.05, 0.05, 0.06])
    h = vizshape.addSphere(radius=0.11, slices=8, stacks=8)
    h.setPosition([XP + 0.4, 1.45, z])
    flat(h, [0.05, 0.05, 0.06])

# miasto na końcu ścieżki
random.seed(21)
x = -70.0
while x < 110.0:
    w = random.uniform(8, 16)
    hb = random.uniform(14, 58)
    zb = -190.0 - random.uniform(0, 12)
    bud = vizshape.addBox(size=[w, hb, 10])
    bud.setPosition([x + w / 2.0, hb / 2.0, zb])
    flat(bud, [0.03, 0.035, 0.06])
    for _ in range(6):
        ok = vizshape.addBox(size=[0.8, 1.0, 0.2])
        ok.setPosition([x + random.uniform(1, w - 1), random.uniform(3, hb - 2), zb + 5.1])
        flat(ok, [1.0, 0.82, 0.5] if random.random() < 0.8 else [0.8, 0.9, 1.0],
             alpha=random.uniform(0.55, 0.95))
    x += w + random.uniform(0.5, 3.0)

for i in range(4):
    h = 30 + i * 22
    gl = vizshape.addBox(size=[240, h, 1])
    gl.setPosition([10, h / 2.0, -215])
    flat(gl, [1.0, 0.65, 0.35])
    miekki(gl)
    rejestruj('zycie', gl, 0.05, 0.11)

# ---------------------------------------------------------------------------
# RUCH "ŻYCIA": kołysanie sylwetek, migotanie girland
# ---------------------------------------------------------------------------
def ruch_zycia():
    t = viz.tick()
    for cialo, glowa, x, yc, yg, z, ph in LUDZIE:
        dx = 0.03 * math.sin(0.9 * t + ph)
        cialo.setPosition([x + dx, yc, z])
        glowa.setPosition([x + dx, yg + 0.01 * math.sin(1.7 * t + ph), z])
    for zar, ph in ZARY:
        s = 1.0 + 0.10 * math.sin(2.2 * t + ph)
        zar.setScale([s, s, s])

# ---------------------------------------------------------------------------
# [MOJE] TEKST INSTRUKCJI (zastępnik głosu; na ekranie monitora)
# W goglach tekst z parent=viz.SCREEN nie jest widoczny - to znane ograniczenie,
# docelowo instrukcje poda głos lektora (dźwięk w kolejnym kroku).
# ---------------------------------------------------------------------------
tekst = viz.addText('', parent=viz.SCREEN, pos=[0.5, 0.08, 0])
tekst.alignment(viz.ALIGN_CENTER_BOTTOM)
tekst.fontSize(26)
tekst.color(viz.WHITE)
tekst.setBackdrop(viz.BACKDROP_OUTLINE)

def pokaz(msg):
    tekst.message(msg)

EKRAN_START = ('Nocna plaża - ćwiczenie „Blisko–daleko” (ok. 5 minut)\n'
               'ENTER / A - start   |   SPACJA - marker testowy   |   R - przerwanie i reset\n'
               'strzałki - rozglądanie   |   HOME - widok   |   ESC - wyjście')

# ---------------------------------------------------------------------------
# [MOJE] SCENARIUSZ (300 s). Teksty = przyszły głos lektora.
# ---------------------------------------------------------------------------
ZERO = {'blisko': 0, 'srednio': 0, 'daleko': 0, 'zycie': 0}
ETAPY = [
    ('WSTEP', 30, ZERO,
     'Wyszłaś z hałasu na plażę. Stoisz tuż przy morzu.\n'
     'Przed Tobą ciemna woda i cisza, za Tobą - światła i głosy ludzi.\n'
     'Weź kilka spokojnych oddechów. Poprowadzę Twoją uwagę przez trzy plany.'),
    ('BLISKO', 50, {'blisko': 1, 'srednio': 0, 'daleko': 0, 'zycie': 0},
     'Zauważ mokry piasek pod stopami i delikatną pianę,\n'
     'która dopływa i się cofa. Jeśli pojawi się myśl, zauważ ją:\n'
     '„to tylko myśl” - i wróć do piany u stóp.'),
    ('SREDNIO', 50, {'blisko': 0, 'srednio': 1, 'daleko': 0, 'zycie': 0},
     'Przenieś uwagę na ciemne fale przed sobą.\n'
     'Obserwuj ich powolny rytm. Myśli mogą płynąć jak fale -\n'
     'nie musisz za nimi iść.'),
    ('DALEKO', 50, {'blisko': 0, 'srednio': 0, 'daleko': 1, 'zycie': 0},
     'Spójrz na horyzont, księżyc i odległe światła.\n'
     'Zauważ przestrzeń i ciszę. Myśli są małe jak światła w oddali -\n'
     'możesz obserwować je z dystansu.'),
    ('CALOSC', 40, {'blisko': 0.5, 'srednio': 0.5, 'daleko': 0.5, 'zycie': 0},
     'Obejmij wzrokiem całe morze: piasek, fale i horyzont.\n'
     'Pozwól uwadze swobodnie przechodzić między planami.\n'
     'Kiedy się zgubi - łagodnie ją przywróć.'),
    ('ODWROT', 45, {'blisko': 0, 'srednio': 0, 'daleko': 0, 'zycie': 1},
     'Jeśli chcesz, odwróć się powoli.\n'
     'Za Tobą jest życie: światła, rozmowy, ścieżka do miasta.\n'
     'Zauważ kontrast: cisza przed Tobą, ruch za Tobą. Możesz patrzeć raz tu, raz tam.'),
    ('ZAKONCZENIE', 35, ZERO,
     'Zauważ, jak czujesz się teraz w ciele.\n'
     'Możesz zostać przy morzu albo wrócić do świateł - to Twój wybór.\n'
     'Dziękuję za tę chwilę.'),
]

# Kody markerów: 1-5 wspólne (START/END/TEST/ABORT/RESET) z protokołu BIOPAC.
# Własne (zdarzenia istotne dla hipotezy) - opisane w README:
ETAP_KODY = {'WSTEP': 10, 'BLISKO': 11, 'SREDNIO': 12, 'DALEKO': 13,
             'CALOSC': 14, 'ODWROT': 15, 'ZAKONCZENIE': 16}
KOD_ODWROT_DO_SWIATEL = 20
KOD_POWROT_DO_MORZA = 21

exp = {'aktywny': False, 'etap': -1, 'koniec_etapu': 0.0}
strona = ['morze']

def ustaw_cele(cele):
    for k, v in cele.items():
        cel[k] = v

def zeruj_podswietlenie():
    """Natychmiast wraca do stanu początkowego (po resecie)."""
    for plan, lista in PLANY.items():
        poziom[plan] = 0.0
        cel[plan] = 0.0
        for node, a0, a1 in lista:
            node.alpha(a0)

def kierunek_teraz():
    """'swiatla' gdy patrzysz za siebie, 'morze' gdy przed siebie, None pomiędzy."""
    try:
        yw = viz.MainView.getEuler()[0] % 360.0
    except Exception:
        return None
    if 120.0 < yw < 240.0:
        return 'swiatla'
    if yw < 60.0 or yw > 300.0:
        return 'morze'
    return None

def sprawdz_kierunek():
    k = kierunek_teraz()
    if k is None or k == strona[0]:
        return
    strona[0] = k
    if exp['aktywny']:
        if k == 'swiatla':
            marker(KOD_ODWROT_DO_SWIATEL, 'TURN_TO_LIGHTS')
        else:
            marker(KOD_POWROT_DO_MORZA, 'TURN_TO_SEA')

def exp_etap(i):
    exp['etap'] = i
    nazwa, czas, cele, msg = ETAPY[i]
    ustaw_cele(cele)
    pokaz(msg)
    exp['koniec_etapu'] = time.monotonic() + czas
    marker(ETAP_KODY[nazwa], 'STAGE_' + nazwa)

def experience_start():
    exp['aktywny'] = True
    strona[0] = kierunek_teraz() or 'morze'
    exp_etap(0)

def experience_next():
    if not exp['aktywny']:
        return
    if exp['etap'] + 1 < len(ETAPY):
        exp_etap(exp['etap'] + 1)
    else:
        end()          # marker END (2) + experience_end()

def experience_end():
    exp['aktywny'] = False
    ustaw_cele(ZERO)
    pokaz('Doświadczenie zakończone. Dziękuję.\n'
          'ENTER / A - uruchom ponownie   |   R - reset   |   ESC - zamknij program')

def experience_abort():
    exp['aktywny'] = False
    ustaw_cele(ZERO)
    pokaz('Doświadczenie przerwane. Wszystko w porządku.\n'
          'R - reset i powrót do początku')

def experience_reset():
    exp['aktywny'] = False
    exp['etap'] = -1
    strona[0] = 'morze'
    zeruj_podswietlenie()
    pokaz(EKRAN_START)

def scene_update():
    odswiez_podswietlenie()
    ruch_fal()
    ruch_zycia()
    sprawdz_kierunek()
    if exp['aktywny'] and time.monotonic() >= exp['koniec_etapu']:
        experience_next()

def test_next_stage():
    """Tylko do testów: przeskok do następnego etapu."""
    experience_next()

vizact.onkeydown('n', test_next_stage)
home()
pokaz(EKRAN_START)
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
        experience_start()            # [MOJE]

def end():
    global started
    if started is not None:
        started = None
        marker(2,'END')
        experience_end()              # [MOJE]

def abort():
    global started
    if started is not None:
        started = None
        marker(4,'ABORT')
        experience_abort()            # [MOJE]

def reset():
    if closing:
        return
    abort()
    home()
    marker(5,'RESET')
    experience_reset()                # [MOJE]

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
    scene_update()                    # [MOJE]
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
