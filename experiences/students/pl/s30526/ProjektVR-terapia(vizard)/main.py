# -*- coding: utf-8 -*-
"""VR-SoundTherapy: zakrzywiony ekran z wideo + muzyka własna (FL Studio)
+ ekran powitalny z instrukcją + menu za plecami użytkownika (wybór wzrokiem).

Sterowanie:
  VR / wzrok : na starcie patrz ~1,5 s na "Rozpocznij";
               menu: odwróć się o 180°, patrz na przycisk ~1,5 s
  Klawiatura : Spacja = start/pauza, R = restart, C = wyśrodkuj obraz,
               Esc = wyjście
  Mysz       : rozglądanie się (tylko na monitorze, bez gogli)
"""
import math
import viz
import vizact
import vizshape

viz.setMultiSample(4)
viz.go()

# ================= PARAMETRY =================
RADIUS     = 20.0           # odległość ekranu od głowy [m] (było 10)
H_FOV      = 90.0           # szerokość ekranu w stopniach (było 120);
                            # to ona decyduje, jak "blisko" wydaje się obraz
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

INTRO_DIST  = 2.5           # odległość panelu z instrukcją [m]
PANEL_W, PANEL_H = 2.4, 2.0
PANEL_COLOR = [0.08, 0.10, 0.16]
TEXT_COLOR  = [0.92, 0.94, 0.97]
TITLE_SCALE = 0.11
TEXT_SCALE  = 0.055         # zwiększ, jeśli tekst w goglach jest za mały

MOUSE_SENS  = 0.12          # czułość myszy (tryb monitora)

viz.clearcolor(BG_COLOR)
viz.MainWindow.clip(0.05, RADIUS * 3)   # ekran musi mieścić się w zasięgu kamery

# ================= GOGLE VR (pełny obrót głowy) / MONITOR =================
VR = False
try:
    import openvr
    hmd = openvr.HMD()
    if hmd.getSensor():
        nav = viz.addGroup()
        view_link = viz.link(nav, viz.MainView)
        view_link.preMultLinkable(hmd.getSensor())   # yaw + pitch + roll z gogli
        VR = True
except Exception:
    VR = False

if not VR:
    # Monitor: rozglądanie się myszą na boki ORAZ w górę/dół
    viz.mouse.setOverride(viz.ON)      # wyłącza domyślną nawigację Vizarda
    viz.mouse.setTrap(viz.ON)
    viz.mouse.setVisible(viz.OFF)

    def mouse_look(e):
        eul = viz.MainView.getEuler(viz.HEAD_ORI)
        eul[0] += e.dx * MOUSE_SENS
        eul[1] = max(-85.0, min(85.0, eul[1] - e.dy * MOUSE_SENS))
        eul[2] = 0.0
        viz.MainView.setEuler(eul, viz.HEAD_ORI)
    viz.callback(viz.MOUSE_MOVE_EVENT, mouse_look)

def head_yaw():
    return viz.MainView.getMatrix().getEuler()[0]

# Kotwica: podąża za POZYCJĄ głowy (nie obrotem).
# Stage: obrócony tak, by "przód" sceny był tam, gdzie patrzy użytkownik.
anchor = viz.addGroup()
viz.link(viz.MainView, anchor, mask=viz.LINK_POS)
stage = viz.addGroup(parent=anchor)

def recenter():
    stage.setEuler([head_yaw(), 0, 0])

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
screen.setParent(stage)
screen.disable(viz.LIGHTING)
screen.disable(viz.CULL_FACE)
screen.disable(viz.INTERSECTION)
screen.visible(False)          # pojawia się dopiero po starcie sesji

# ================= WIDEO + MUZYKA =================
video = viz.addVideo('video/sfera360.wmv')
screen.texture(video)

music = viz.addAudio('audio/muzyka.wav')
music.volume(0.0)

# status: 'idle' (przed startem), 'playing', 'paused', 'finished', 'exiting'
S = {'status': 'idle', 'vol': 0.0, 'target': 0.0, 'elapsed': 0.0,
     'intro': True}

def hide_intro():
    if not S['intro']:
        return
    S['intro'] = False
    intro.visible(False)
    start_btn['node'].disable(viz.INTERSECTION)
    screen.visible(True)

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
    if S['status'] == 'exiting':
        return
    hide_intro()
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

# ================= PRZYCISKI (wspólne dla menu i ekranu startowego) =================
buttons = []   # dict: node, bar, action

def make_button(parent, name, y, action):
    quad = vizshape.addQuad(size=[BTN_W, BTN_H], parent=parent)
    quad.setPosition([0, y, -0.005])
    quad.color(BTN_COLOR)
    quad.disable(viz.LIGHTING)
    quad.disable(viz.CULL_FACE)

    txt = viz.addText3D(name, parent=parent)
    txt.alignment(viz.ALIGN_CENTER_CENTER)
    txt.setScale([0.11] * 3)
    txt.setPosition([0, y, -0.015])    # odrobinę bliżej użytkownika
    txt.color(TEXT_COLOR)
    txt.disable(viz.LIGHTING)
    txt.disable(viz.INTERSECTION)

    bar = vizshape.addQuad(size=[BTN_W, 0.025], parent=parent)
    bar.setPosition([0, y - BTN_H / 2 - 0.03, -0.015])
    bar.color(BAR_COLOR)
    bar.disable(viz.LIGHTING)
    bar.disable(viz.CULL_FACE)
    bar.disable(viz.INTERSECTION)
    bar.setScale([0.001, 1, 1])

    b = {'node': quad, 'bar': bar, 'action': action}
    buttons.append(b)
    return b

# ================= EKRAN STARTOWY (instrukcja) =================
INTRO_TITLE = u"VR-SoundTherapy"
INTRO_BODY = (
    u"Za chwilę przez ok. 6,5 minuty zobaczysz powolne, świetliste\n"
    u"formy i usłyszysz spokojną muzykę. Obraz i dźwięk\n"
    u"„oddychają” razem, w jednym rytmie.\n"
    u"\n"
    u"Cel: wyciszenie i uspokojenie, chwila odpoczynku od bodźców.\n"
    u"Nic nie musisz robić. Usiądź wygodnie. Jeśli chcesz, oddychaj\n"
    u"w rytmie obrazu: formy się rozszerzają – wdech,\n"
    u"skupiają się – wydech (ok. 6 oddechów na minutę).\n"
    u"\n"
    u"Sterowanie:\n"
    u"   Spacja – start / pauza    ·    R – restart\n"
    u"   C – wyśrodkuj obraz    ·    Esc – wyjście\n"
    u"   Mysz – rozglądanie się (na monitorze)\n"
    u"   W goglach menu jest za Twoimi plecami: odwróć się\n"
    u"   i patrz na przycisk ok. 1,5 s.\n"
    u"\n"
    u"Przy padaczce, zawrotach głowy, w ciąży lub przy poważnych\n"
    u"zaburzeniach psychicznych skonsultuj się przed użyciem.\n"
    u"Sesję możesz przerwać w każdej chwili."
)

intro = viz.addGroup(parent=stage)
intro.setPosition([0, 0, INTRO_DIST])

panel = vizshape.addQuad(size=[PANEL_W, PANEL_H], parent=intro)
panel.color(PANEL_COLOR)
panel.disable(viz.LIGHTING)
panel.disable(viz.CULL_FACE)
panel.disable(viz.INTERSECTION)

def add_text(msg, pos, scale, align):
    t = viz.addText(msg, parent=intro)
    t.font('Arial')                 # polskie znaki
    t.alignment(align)
    t.setScale([scale] * 3)
    t.setPosition(pos)
    t.color(TEXT_COLOR)
    t.disable(viz.LIGHTING)
    t.disable(viz.INTERSECTION)
    return t

add_text(INTRO_TITLE, [0, PANEL_H / 2 - 0.10, -0.01], TITLE_SCALE,
         viz.ALIGN_CENTER_TOP)
add_text(INTRO_BODY, [-PANEL_W / 2 + 0.12, PANEL_H / 2 - 0.30, -0.01],
         TEXT_SCALE, viz.ALIGN_LEFT_TOP)

START_Y = -PANEL_H / 2 + 0.22
start_btn = make_button(intro, u"Rozpocznij", START_Y, do_start)
add_text(u"patrz na przycisk 1,5 s albo naciśnij Spację",
         [0, START_Y - BTN_H / 2 - 0.08, -0.01], 0.045, viz.ALIGN_CENTER_TOP)

# Ustaw scenę przed użytkownikiem, gdy gogle już podają orientację
vizact.ontimer2(0.5, 0, recenter)

# ================= MENU ZA PLECAMI =================
menu = viz.addGroup(parent=stage)
menu.setPosition([0, 0, -MENU_DIST])   # za plecami
menu.setEuler([180, 0, 0])             # zwrócone w stronę użytkownika

labels = [(u'Start', do_start), (u'Pauza', do_pause),
          (u'Restart', do_restart), (u'Exit', do_exit)]
top = (len(labels) - 1) * BTN_GAP / 2.0
for idx, (name, action) in enumerate(labels):
    make_button(menu, name, top - idx * BTN_GAP, action)

# Celownik (kropka) – na ekranie startowym i przy patrzeniu w stronę menu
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

    # yaw względem "przodu" sceny (po wyśrodkowaniu)
    rel = (m.getEuler()[0] - stage.getEuler()[0] + 180.0) % 360.0 - 180.0
    reticle.visible(S['intro'] or abs(rel) > 110)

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

# ================= KLAWIATURA =================
vizact.onkeydown(' ', toggle_play)
vizact.onkeydown('r', do_restart)
vizact.onkeydown('c', recenter)
vizact.onkeydown(viz.KEY_ESCAPE, do_exit)
