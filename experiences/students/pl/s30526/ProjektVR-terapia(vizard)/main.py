# -*- coding: utf-8 -*-
"""VR-SoundTherapy: zakrzywiony ekran z wideo + muzyka własna (FL Studio)
+ menu za plecami użytkownika (wybór wzrokiem).

Sterowanie:
  VR / wzrok : odwróć się o 180°, patrz na przycisk ~1,5 s
  Klawiatura : Spacja = start/pauza, R = restart, Esc = wyjście
"""
import math
import viz
import vizact
import vizshape

viz.setMultiSample(4)
viz.go()

# ================= PARAMETRY =================
RADIUS     = 10.0           # odległość ekranu od głowy [m]
H_FOV      = 120.0          # szerokość ekranu [stopnie]
ASPECT     = 16.0 / 9.0     # proporcje wideo (1280x720)
V_FOV      = H_FOV / ASPECT
SEGMENTS_H = 48
SEGMENTS_V = 24
BG_COLOR   = [0.039, 0.055, 0.102]   # #0A0E1A, jak tło wideo
FLIP_V     = False          # True, jeśli obraz do góry nogami
FLIP_H     = False          # True, jeśli obraz lustrzanie odbity

MUSIC_VOL  = 0.8
FADE_SEC   = 4.0            # łagodne wejście/wyjście muzyki
DURATION   = 390.0          # długość wideo [s] (6:30)

MENU_DIST  = 2.5            # odległość menu za plecami [m]
DWELL_SEC  = 1.5            # ile patrzeć na przycisk, by go wybrać
BTN_W, BTN_H, BTN_GAP = 0.9, 0.22, 0.30
BTN_COLOR  = [0.18, 0.22, 0.30]
BTN_HOVER  = [0.30, 0.38, 0.52]
BAR_COLOR  = [0.65, 0.80, 0.95]

viz.clearcolor(BG_COLOR)

# Kotwica: podąża za POZYCJĄ głowy (nie obrotem). Ekran i menu są jej dziećmi.
anchor = viz.addGroup()
viz.link(viz.MainView, anchor, mask=viz.LINK_POS)

# ================= ZAKRZYWIONY EKRAN =================
def sph(yaw_deg, pitch_deg):
    a, e = math.radians(yaw_deg), math.radians(pitch_deg)
    return [RADIUS * math.sin(a) * math.cos(e),
            RADIUS * math.sin(e),
            RADIUS * math.cos(a) * math.cos(e)]

def uv(i, j):
    u, v = i / float(SEGMENTS_H), j / float(SEGMENTS_V)
    if FLIP_H: u = 1.0 - u
    if FLIP_V: v = 1.0 - v
    return [u, v]

viz.startLayer(viz.TRIANGLES)
for j in range(SEGMENTS_V):
    for i in range(SEGMENTS_H):
        y0 = -H_FOV / 2 + H_FOV * i / SEGMENTS_H
        y1 = -H_FOV / 2 + H_FOV * (i + 1) / SEGMENTS_H
        p0 = -V_FOV / 2 + V_FOV * j / SEGMENTS_V
        p1 = -V_FOV / 2 + V_FOV * (j + 1) / SEGMENTS_V
        quad = [((y0, p0), (i, j)), ((y1, p0), (i + 1, j)),
                ((y1, p1), (i + 1, j + 1)), ((y0, p1), (i, j + 1))]
        for k in (0, 1, 2, 0, 2, 3):
            (ya, pa), (ii, jj) = quad[k]
            viz.texCoord(uv(ii, jj))
            viz.vertex(sph(ya, pa))
screen = viz.endLayer()
screen.setParent(anchor)
screen.disable(viz.LIGHTING)
screen.disable(viz.CULL_FACE)
screen.disable(viz.INTERSECTION)

# ================= WIDEO + MUZYKA =================
video = viz.addVideo('video/sfera360.wmv')
screen.texture(video)

music = viz.addAudio('audio/muzyka.wav')
music.volume(0.0)

# status: 'idle' (przed startem), 'playing', 'paused', 'finished', 'exiting'
S = {'status': 'idle', 'vol': 0.0, 'target': 0.0, 'elapsed': 0.0}

def do_start():
    """Start od początku albo wznowienie po pauzie."""
    if S['status'] in ('idle', 'finished'):
        do_restart()
    elif S['status'] == 'paused':
        video.play()
        music.play()
        S['status'] = 'playing'

def do_pause():
    if S['status'] == 'playing':
        video.pause()
        music.pause()
        S['status'] = 'paused'

def do_restart():
    video.stop(); music.stop()
    S['elapsed'] = 0.0
    S['vol'] = 0.0
    music.volume(0.0)
    S['target'] = MUSIC_VOL
    video.play(); music.play()
    S['status'] = 'playing'

def do_exit():
    if S['status'] == 'exiting':
        return
    S['status'] = 'exiting'
    S['target'] = 0.0
    video.pause()
    vizact.ontimer2(FADE_SEC + 0.5, 0, viz.quit)

def toggle_play():
    if S['status'] == 'playing':
        do_pause()
    else:
        do_start()

# Zegar sesji: fade muzyki + wyciszenie przed końcem (działa też z pauzą)
TICK = 1.0 / 30.0
def tick():
    if S['status'] == 'playing':
        S['elapsed'] += TICK
        if S['elapsed'] >= DURATION - FADE_SEC:
            S['target'] = 0.0
        if S['elapsed'] >= DURATION:
            S['status'] = 'finished'
    step = MUSIC_VOL / (FADE_SEC / TICK)
    if S['vol'] < S['target']:
        S['vol'] = min(S['target'], S['vol'] + step)
    elif S['vol'] > S['target']:
        S['vol'] = max(S['target'], S['vol'] - step)
    music.volume(S['vol'])
vizact.ontimer(TICK, tick)

# ================= MENU ZA PLECAMI =================
menu = viz.addGroup(parent=anchor)
menu.setPosition([0, 0, -MENU_DIST])   # za plecami
menu.setEuler([180, 0, 0])             # zwrócone w stronę użytkownika

buttons = []   # dict: node, bar, action
labels = [('Start', do_start), ('Pauza', do_pause),
          ('Restart', do_restart), ('Exit', do_exit)]
top = (len(labels) - 1) * BTN_GAP / 2.0
for idx, (name, action) in enumerate(labels):
    y = top - idx * BTN_GAP
    quad = vizshape.addQuad(size=[BTN_W, BTN_H], parent=menu)
    quad.setPosition([0, y, 0])
    quad.color(BTN_COLOR)
    quad.disable(viz.LIGHTING)
    quad.disable(viz.CULL_FACE)

    txt = viz.addText3D(name, parent=menu)
    txt.alignment(viz.ALIGN_CENTER_CENTER)
    txt.setScale([0.11] * 3)
    txt.setPosition([0, y, -0.01])     # odrobinę bliżej użytkownika
    txt.color([0.92, 0.94, 0.97])
    txt.disable(viz.LIGHTING)
    txt.disable(viz.INTERSECTION)

    bar = vizshape.addQuad(size=[BTN_W, 0.025], parent=menu)
    bar.setPosition([0, y - BTN_H / 2 - 0.03, -0.01])
    bar.color(BAR_COLOR)
    bar.disable(viz.LIGHTING)
    bar.disable(viz.CULL_FACE)
    bar.disable(viz.INTERSECTION)
    bar.setScale([0.001, 1, 1])

    buttons.append({'node': quad, 'bar': bar, 'action': action})

# Celownik (kropka) – widoczny tylko, gdy patrzysz w stronę menu
reticle = vizshape.addCircle(radius=0.012)
reticle.color([1, 1, 1])
reticle.disable(viz.LIGHTING)
reticle.disable(viz.INTERSECTION)
reticle.disable(viz.DEPTH_TEST)
reticle.drawOrder(100)
rlink = viz.link(viz.MainView, reticle)
rlink.preTrans([0, 0, 1.5])
reticle.visible(False)

G = {'hover': None, 'dwell': 0.0, 'locked': None}

def gaze():
    m = viz.MainView.getMatrix()
    p, f = m.getPosition(), m.getForward()
    end = [p[0] + f[0] * 6, p[1] + f[1] * 6, p[2] + f[2] * 6]

    # celownik tylko przy patrzeniu "do tyłu"
    yaw = viz.MainView.getEuler()[0]
    reticle.visible(abs(yaw) > 110)

    hit = viz.intersect(p, end)
    target = None
    if hit.valid:
        for b in buttons:
            if b['node'] == hit.object:
                target = b
                break

    if target is not G['hover']:
        if G['hover']:
            G['hover']['node'].color(BTN_COLOR)
            G['hover']['bar'].setScale([0.001, 1, 1])
        G['hover'], G['dwell'] = target, 0.0
        if G['locked'] is not target:
            G['locked'] = None
        if target:
            target['node'].color(BTN_HOVER)

    if target and G['locked'] is not target:
        G['dwell'] += TICK
        frac = min(1.0, G['dwell'] / DWELL_SEC)
        target['bar'].setScale([max(0.001, frac), 1, 1])
        if frac >= 1.0:
            G['locked'] = target          # nie powtarzaj, dopóki nie odwrócisz wzroku
            target['bar'].setScale([0.001, 1, 1])
            target['action']()
vizact.ontimer(TICK, gaze)

# ================= KLAWIATURA (testy na monitorze) =================
vizact.onkeydown(' ', toggle_play)
vizact.onkeydown('r', do_restart)
vizact.onkeydown(viz.KEY_ESCAPE, do_exit)
