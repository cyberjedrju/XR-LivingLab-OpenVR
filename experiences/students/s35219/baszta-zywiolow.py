# -*- coding: utf-8 -*-
"""XR Living Lab - Baszta zywiolow (Vizard 8.3.1).
Galeria-skarbiec (blisko) + Baszta widokowa (daleko). Wersja probna: 5 minut.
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
import math
import random

# Configuration / Konfiguracja
MARKER_MODE = 'OFF'     # 'OFF', 'TTL', 'NDT'
TTL_PORT = None         # Verified LPT I/O address / Sprawdzony adres LPT
TTL_PULSE_SECONDS = 0.2 # Pulse width / Szerokosc impulsu
TTL_GAP_SECONDS = 0.05  # Zero interval / Przerwa w stanie 0
SESSION_SECONDS = 300   # Wersja probna: 5 minut / Trial version: 5 minutes

# Wybor miejsca na poczatku / Choose starting place
place_choice = vizinput.choose('Wybierz miejsce / Choose place',
                               ['Galeria-skarbiec (z bliska)', 'Baszta widokowa (z daleka)'])
start_place = 'GALLERY' if place_choice == 0 else 'TOWER'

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
# Gracz zawsze stoi w punkcie (0,0,0) na podlodze. W trybie baszty podloga
# platformy jest na y=0, a pustkowia leza 16 m nizej (y=-16).
# Four elements, left to right in front of the viewer / cztery zywioly przed widzem.
ELEMENTS = [('Ziemia', -50, 'earth'), ('Woda', -17, 'water'),
            ('Ogień', 17, 'fire'), ('Powietrze', 50, 'air')]
BEACON_COLOR = {'earth': [.7, .5, .25], 'water': [.3, .6, 1.0],
                'fire': [1.0, .4, .1], 'air': [.85, .92, 1.0]}
GROUND = -16.0
anims = []          # funkcje animacji f(t) / animation callbacks

def polar(angle_deg, dist):
    a = math.radians(angle_deg)
    return dist * math.sin(a), dist * math.cos(a)

def box(parent, size, pos, color, yaw_deg=0.0):
    n = vizshape.addBox(size=size)
    n.setParent(parent)
    n.setPosition(pos)
    if yaw_deg:
        n.setEuler([yaw_deg, 0, 0])
    n.color(color)
    return n

def cyl(parent, height, radius, pos, color):
    n = vizshape.addCylinder(height=height, radius=radius)
    n.setParent(parent)
    n.setPosition(pos)
    n.color(color)
    return n

def make_element(kind):
    """Jednostkowy pierwiastek zywiolu (srednica ok. 1) / unit-size element."""
    g = viz.addGroup()
    rnd = random.Random(ord(kind[0]) * 13)
    if kind == 'earth':
        core = vizshape.addBox(size=[.7, .7, .7])
        core.setParent(g)
        core.setEuler([20, 30, 10])
        core.color(.42, .3, .2)
        for i in range(18):          # fakturowane odlamki / textured shards
            s = rnd.uniform(.1, .24)
            d = [rnd.uniform(-1, 1) for _ in range(3)]
            n = math.sqrt(sum(x * x for x in d)) or 1.0
            r = rnd.uniform(.42, .6)
            b = vizshape.addBox(size=[s, s * rnd.uniform(.8, 1.8), s])
            b.setParent(g)
            b.setPosition([d[0] / n * r, d[1] / n * r, d[2] / n * r])
            b.setEuler([rnd.uniform(0, 360) for _ in range(3)])
            c = rnd.uniform(.25, .55)
            b.color(c, c * .75, c * .5)
    elif kind == 'water':
        outer = vizshape.addSphere(radius=.5, slices=32, stacks=32)
        outer.setParent(g)
        outer.color(.2, .5, .95)
        outer.alpha(.5)
        inner = vizshape.addSphere(radius=.28, slices=24, stacks=24)
        inner.setParent(g)
        inner.color(.5, .8, 1.0)
        inner.emissive(.3, .6, 1.0)
        for tilt in (0, 60, 120):
            ring = vizshape.addTorus(radius=.62, tubeRadius=.015)
            ring.setParent(g)
            ring.setEuler([tilt, tilt * .5, 0])
            ring.color(.6, .85, 1.0)
            ring.emissive(.3, .5, .8)
        anims.append(lambda t, n=inner: n.setScale([1 + .08 * math.sin(t * 1.1)] * 3))
    elif kind == 'fire':
        specs = [(0, 0, 0, .33, 1.1, [1, .45, .1]), (.18, 0, .05, .22, .8, [1, .25, .05]),
                 (-.2, 0, -.05, .22, .75, [1, .6, .1]), (0, 0, .2, .18, .6, [1, .85, .3]),
                 (.05, 0, -.2, .18, .65, [.9, .2, .05])]
        for i, (x, y, z, r, h, c) in enumerate(specs):
            cone = vizshape.addCone(radius=r, height=h)
            cone.setParent(g)
            cone.setPosition([x, h / 2 - .5, z])
            cone.color(c)
            cone.emissive(c)
            anims.append(lambda t, n=cone, ph=i * 1.3:
                         n.setScale([1, 1 + .1 * math.sin(t * 1.7 + ph), 1]))
    else:  # air
        core = vizshape.addSphere(radius=.1)
        core.setParent(g)
        core.color(1, 1, 1)
        core.emissive(1, 1, 1)
        for i, (rad, e) in enumerate(((.55, (0, 0)), (.42, (60, 0)), (.3, (0, 60)))):
            ring = vizshape.addTorus(radius=rad, tubeRadius=.035)
            ring.setParent(g)
            ring.color(.85, .92, 1.0)
            ring.emissive(.5, .6, .8)
            ring.alpha(.85)
            anims.append(lambda t, n=ring, e=e, k=i + 1:
                         n.setEuler([e[0] + t * 14 * k, e[1] + t * 9 * k, 0]))
    anims.append(lambda t, n=g: n.setEuler([t * 6, 0, 0]))   # powolny obrot / slow spin
    return g

# ---------- Galeria-skarbiec (blisko) ----------
gallery = viz.addGroup()
stone = [.22, .23, .28]
box(gallery, [8, .1, 8], [0, -.05, 0], [.16, .16, .19])
box(gallery, [8.4, .1, 8.4], [0, 3.05, 0], [.14, .14, .17])
box(gallery, [8.4, 3, .2], [0, 1.5, 4.1], stone)
box(gallery, [8.4, 3, .2], [0, 1.5, -4.1], stone)
box(gallery, [.2, 3, 8.4], [4.1, 1.5, 0], stone)
box(gallery, [.2, 3, 8.4], [-4.1, 1.5, 0], stone)
cyl(gallery, .02, 2.4, [0, .01, 0], [.24, .24, .3])
# schody i wejscie za plecami (zejscie pod ziemie) / stairs behind the viewer
for i in range(4):
    box(gallery, [2, .22 * (i + 1), .4], [0, .11 * (i + 1), -3.75 + .4 * (3 - i)], [.3, .29, .32])
box(gallery, [1.8, 2.2, .05], [0, .88 + 1.1, -3.95], [.02, .02, .03])
for name, ang, kind in ELEMENTS:
    px, pz = polar(ang, 1.7)
    cyl(gallery, 1.0, .3, [px, .5, pz], [.3, .3, .34])
    cyl(gallery, .06, .37, [px, 1.03, pz], [.4, .4, .45])
    el = make_element(kind)
    el.setParent(gallery)
    el.setPosition([px, 1.37, pz])
    el.setScale([.3, .3, .3])
    lx, lz = polar(ang, 1.38)
    label = viz.addText3D(name, pos=[lx, .78, lz], scale=[.06, .06, .06],
                          align=viz.ALIGN_CENTER_BASE)
    label.setParent(gallery)
    label.setPosition([lx, .78, lz])
    label.setEuler([ang, 0, 0])
    label.color(.85, .85, .9)

# ---------- Baszta widokowa (daleko) ----------
tower = viz.addGroup()
rnd = random.Random(7)
box(tower, [900, 1, 900], [0, GROUND - .5, 0], [.55, .47, .38])
for i in range(70):                     # pekniecia ziemi / ground cracks
    a = rnd.uniform(0, 360)
    x, z = polar(a, rnd.uniform(10, 110))
    box(tower, [rnd.uniform(6, 20), .02, .15], [x, GROUND + .02, z], [.3, .24, .18],
        yaw_deg=rnd.uniform(0, 180))
for i in range(140):                    # glazy / rocks
    a = rnd.uniform(0, 360)
    x, z = polar(a, rnd.uniform(12, 130))
    r = rnd.uniform(.6, 2.6)
    rock = vizshape.addSphere(radius=r, slices=10, stacks=8)
    rock.setParent(tower)
    rock.setPosition([x, GROUND + r * .25, z])
    rock.setScale([1, .55, rnd.uniform(.8, 1.3)])
    c = rnd.uniform(.35, .5)
    rock.color(c, c * .88, c * .75)
for i in range(26):                     # martwe drzewa / dead trees
    a = rnd.uniform(0, 360)
    x, z = polar(a, rnd.uniform(15, 110))
    h = rnd.uniform(3, 6)
    cyl(tower, h, .15, [x, GROUND + h / 2, z], [.25, .2, .16])
    br = cyl(tower, h * .5, .08, [x + .6, GROUND + h * .8, z], [.25, .2, .16])
    br.setEuler([0, 0, 50])
for i in range(16):                     # gory na horyzoncie / distant mountains
    a = i * 22.5 + rnd.uniform(-5, 5)
    h = rnd.uniform(30, 70)
    x, z = polar(a, rnd.uniform(170, 210))
    m = vizshape.addCone(radius=rnd.uniform(28, 48), height=h)
    m.setParent(tower)
    m.setPosition([x, GROUND + h / 2, z])
    c = rnd.uniform(.36, .46)
    m.color(c, c * .88, c * .8)
# sama baszta / the tower itself
cyl(tower, 16, 3.2, [0, -8, 0], [.45, .43, .42])
cyl(tower, .3, 4.0, [0, -.15, 0], [.35, .35, .38])
for i in range(14):
    a = i * (360.0 / 14)
    x, z = polar(a, 3.8)
    box(tower, [.7, 1.0, .5], [x, .5, z], [.4, .39, .4], yaw_deg=a)
# miejsca zywiolow na pustkowiach / elemental sites in the wasteland
SITE_SCALE = 9.0
for name, ang, kind in ELEMENTS:
    sx, sz = polar(ang, 45)
    cyl(tower, .3, 6.5, [sx, GROUND + .15, sz], [.28, .26, .25])
    el = make_element(kind)
    el.setParent(tower)
    el.setPosition([sx, GROUND + SITE_SCALE * .6, sz])
    el.setScale([SITE_SCALE] * 3)
    beacon = cyl(tower, 40, .5, [sx, GROUND + 20, sz], BEACON_COLOR[kind])
    beacon.emissive(BEACON_COLOR[kind])
    beacon.alpha(.3)
    label = viz.addText3D(name, pos=[sx, GROUND + 14, sz], scale=[2.5, 2.5, 2.5],
                          align=viz.ALIGN_CENTER_BASE)
    label.setParent(tower)
    label.setPosition([sx, GROUND + 14, sz])
    label.setEuler([ang, 0, 0])
    label.color(1, 1, 1)

try:
    viz.MainView.getHeadLight().intensity(.7)
except Exception:
    pass

current_place = None

def set_place(p):
    global current_place
    current_place = p
    gallery.visible(viz.ON if p == 'GALLERY' else viz.OFF)
    tower.visible(viz.ON if p == 'TOWER' else viz.OFF)
    if p == 'GALLERY':
        viz.clearcolor(.02, .02, .04)
        viz.fog(0)
    else:
        viz.clearcolor(.78, .7, .6)
        viz.fogcolor(.78, .7, .6)
        viz.fog([60, 320])
    print('PLACE / MIEJSCE:', p)

def toggle_place():
    if closing:
        return
    new = 'TOWER' if current_place == 'GALLERY' else 'GALLERY'
    set_place(new)
    if new == 'GALLERY':
        marker(6, 'PLACE_GALLERY')
    else:
        marker(7, 'PLACE_TOWER')

set_place(start_place)

def animate_scene():
    t = viz.tick()
    for f in anims:
        f(t)

hud = None
if mode == 'DESKTOP':
    hud = viz.addText('', viz.SCREEN, pos=[.02, .95, 0])
    hud.fontSize(22)
    hud.color(1, 1, 1)
    hud.setBackdrop(viz.BACKDROP_OUTLINE)

def update_hud():
    if hud is None:
        return
    place = 'Galeria-skarbiec' if current_place == 'GALLERY' else 'Baszta widokowa'
    if started is None:
        s = 'ENTER: start sesji (5 min)'
    else:
        left = max(0, int(SESSION_SECONDS - (time.monotonic() - started)))
        s = '%d:%02d' % (left // 60, left % 60)
    hud.message('%s | %s | T: zmień miejsce' % (place, s))

vizact.onkeydown('t', toggle_place)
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
    animate_scene()
    update_hud()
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
print('ENTER/A: START | SPACE/trigger: TEST | E/B: END | T: miejsce (galeria/baszta) | R: RESET | HOME: view | ESC: exit')
