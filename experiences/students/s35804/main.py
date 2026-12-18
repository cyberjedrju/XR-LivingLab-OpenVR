# -*- coding: utf-8 -*-
# Copyright (c) 2026 Jakub Bar
# SPDX-License-Identifier: GPL-3.0-only
# Project: Leśna galeria
# Na podstawie przykładu „Liście na strumieniu – alfa 0.1” (XR Living Lab, IP PAN).
# Zmodyfikowano 2026-12-11: chodzenie WASD, polana, granice chodzenia, start na brzegu.
"""Liście na strumieniu — alfa 0.1 / WorldViz Vizard 8 / Windows.

Uruchom F5 w Vizardzie. Nie wymaga modeli, tekstur ani bibliotek zewnętrznych.
ENTER: start sesji; SPACJA: liść; P: pauza; R: nowa sesja;
H: napisy; strzałki: rozglądanie; HOME: przywróć widok; ESC: wyjście.

Desktop or OpenXR PC VR selected at launch / Wybór Desktop lub OpenXR przy starcie.
Quest 3: Link/Air Link. A starts, trigger releases, B pauses; keyboard R/ESC.
Quest 3: A start, spust wypuszcza liść, B pauza; klawiatura R/ESC.
No external Vizconnect file / Bez zewnętrznego pliku Vizconnect.
Hardware tests pending / Testy sprzętowe oczekują.
Napisy są obiektami świata 3D, a nie przechwyceniem ekranu jednego oka.

Alfa ma oprawę proceduralną, bez nagrania głosu i bez dźwięku.
Nie zapisuje treści myśli ani danych użytkownika. To prototyp ćwiczenia,
nie zwalidowany program profilaktyki nawrotów.

Sprawdzone źródła API:
https://docs.worldviz.com/vizard/latest/commands/viz/startLayer.htm
https://docs.worldviz.com/vizard/latest/commands/viz/vertex.htm
https://docs.worldviz.com/vizard/latest/commands/viz/addText3D.htm
https://docs.worldviz.com/vizard/latest/commands/vizact/onupdate.htm
https://docs.worldviz.com/vizard/latest/vizconnect_tutorial_inputs_navigators.htm
"""
import math
import os
import random
import viz
import vizact

# PARAMETRY: metry, sekundy. Zmiana seed odtwarza inny układ otoczenia.
# Shared startup pattern / Wspolny schemat uruchomienia (WorldViz Vizard 8.3.1).
import viz
import vizact
import vizinput

def start_display():
    choice = vizinput.choose('Display mode / Tryb wyswietlania',
                             ['Desktop / Monitor', 'VR / Gogle (OpenXR)'])
    viz.setMultiSample(4)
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

SEED = 2418
SESSION_SECONDS = 300.0
FLOW_SPEED = 0.36                  # m/s, prędkość oddalania się liści
AMBIENT_LEAVES = 16
MAX_USER_LEAVES = 14              # pula, bez tworzenia obiektów co klatkę
RELEASE_COOLDOWN = 1.5
STREAM_WIDTH = 3.8
STREAM_LENGTH = 34.0
EYE_HEIGHT = 1.55
WALK_SPEED = 1.2                  # m/s, spokojne tempo spaceru (ZMIANA 1)
TREES_PER_SIDE = 30               # ZMIANA 2: gęstszy las (było 15 drzew na brzeg)
POLANA_X, POLANA_Z = -8.5, 12.0   # ZMIANA 2: środek polany (lewy brzeg strumienia)
POLANA_R = 5.0                    # ZMIANA 2: promień polany w metrach
START_X, START_Z = -5.5, 0.0      # ZMIANA 2c: start na lewym brzegu, przy strumieniu
MIN_X, MAX_X = -13.0, -2.8        # ZMIANA 2c: granice chodzenia lewo-prawo
MIN_Z, MAX_Z = -1.0, 30.0         # ZMIANA 2c: granice chodzenia tył-przód


class HardwareRig(object):
    def __init__(self):
        self.yaw, self.pitch = 0.0, 16.0
        self.pos = [START_X, START_Z]        # ZMIANA 1: pozycja gracza na ziemi [x, z]
        self.display = start_display()
        self.mode = self.display[0]
        self.home()

    def home(self):
        if self.mode == 'DESKTOP':
            self.yaw, self.pitch = 0.0, 16.0
            self.pos = [START_X, START_Z]   # ZMIANA 2c: HOME wraca na nowy start
            viz.MainView.setPosition([START_X, EYE_HEIGHT, START_Z])
            viz.MainView.setEuler([self.yaw, self.pitch, 0])

    def update(self, dt):
        if self.mode != 'DESKTOP':
            return
        self.yaw += 32 * dt * (int(viz.key.isDown(viz.KEY_RIGHT)) -
                               int(viz.key.isDown(viz.KEY_LEFT)))
        self.pitch += 25 * dt * (int(viz.key.isDown(viz.KEY_DOWN)) -
                                 int(viz.key.isDown(viz.KEY_UP)))
        self.pitch = max(-25, min(65, self.pitch))
        viz.MainView.setEuler([self.yaw, self.pitch, 0])
        
                # ZMIANA 1: chodzenie W/S (przód/tył) i A/D (krok w bok).
        forward = int(viz.key.isDown('w')) - int(viz.key.isDown('s'))
        side = int(viz.key.isDown('d')) - int(viz.key.isDown('a'))
        if forward or side:
            rad = math.radians(self.yaw)   # kierunek, w którym patrzysz
            step = WALK_SPEED * dt         # ile metrów w tej klatce
            self.pos[0] += step * (forward * math.sin(rad) + side * math.cos(rad))
            self.pos[1] += step * (forward * math.cos(rad) - side * math.sin(rad))
                        # ZMIANA 2c: nie pozwól wyjść poza prostokąt chodzenia.
            self.pos[0] = max(MIN_X, min(MAX_X, self.pos[0]))
            self.pos[1] = max(MIN_Z, min(MAX_Z, self.pos[1]))
            viz.MainView.setPosition([self.pos[0], EYE_HEIGHT, self.pos[1]])


def mesh(triangles, color):
    viz.startLayer(viz.TRIANGLES)
    for tri in triangles:
        for point in tri:
            viz.vertex(point)
    node = viz.endLayer()
    node.color(color)
    node.disable(viz.LIGHTING)
    node.disable(viz.CULL_FACE)
    return node


def quad(a, b, c, d, color):
    return mesh([(a, b, c), (a, c, d)], color)


def box(position, size, color):
    x, y, z = [s * .5 for s in size]
    p = [(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
         (-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    faces = [(0,1,2,3),(4,7,6,5),(0,4,5,1),
             (3,2,6,7),(0,3,7,4),(1,5,6,2)]
    triangles = []
    for a,b,c,d in faces:
        triangles.extend([(p[a],p[b],p[c]), (p[a],p[c],p[d])])
    node = mesh(triangles, color)
    node.setPosition(position)
    return node


def crown(position, radius, height, color):
    triangles = []
    for i in range(9):
        a, b = i * math.tau / 9, (i+1) * math.tau / 9
        triangles.append(((radius*math.cos(a),0,radius*math.sin(a)),
                          (0,height,0),
                          (radius*math.cos(b),0,radius*math.sin(b))))
    node = mesh(triangles, color)
    node.setPosition(position)
    return node

def disc(position, radius, color, segments=24):
    # ZMIANA 2: płaskie koło (trawa na polanie), złożone z 24 trójkątów jak pizza.
    triangles = []
    for i in range(segments):
        a, b = i * math.tau / segments, (i+1) * math.tau / segments
        triangles.append(((0,0,0),
                          (radius*math.cos(a),0,radius*math.sin(a)),
                          (radius*math.cos(b),0,radius*math.sin(b))))
    node = mesh(triangles, color)
    node.setPosition(position)
    return node
    
    
def make_leaf(color):
    # Dwie lekko nachylone połowy dają wyraźny grzbiet liścia.
    outline = [(0,0,-.20),(-.10,0,-.09),(-.12,0,.035),
               (-.075,0,.13),(0,0,.23),(.075,0,.13),
               (.12,0,.035),(.10,0,-.09)]
    triangles = [((0,.018,0), outline[i], outline[(i+1)%8])
                 for i in range(8)]
    node = mesh(triangles, color)
    vein = quad((-.004,.020,-.17),(.004,.020,-.17),
                (.004,.020,.19),(-.004,.020,.19),(.36,.25,.10))
    vein.setParent(node)
    return node


class StreamScene(object):
    def __init__(self):
        rng = random.Random(SEED)
        viz.clearcolor(.69,.80,.81)
        box([0,-.31,14], [90,.3,90], (.29,.39,.29))
                # ZMIANA 2: jaśniejsza trawa polany, 1 cm nad ziemią.
        disc([POLANA_X,-.15,POLANA_Z], POLANA_R, (.40,.52,.31))
        w = STREAM_WIDTH * .5
        quad((-w,-.025,-2),(-w,-.025,STREAM_LENGTH),
             (w,-.025,STREAM_LENGTH),(w,-.025,-2),(.24,.46,.49))
        for side in [-1,1]:
            box([side*(w+.22),-.055,15], [.44,.13,34], (.46,.46,.32))
        # Pomost do początku strumienia, poziom stóp y=0.
        for i in range(12):
            box([0,-.045,-1.5+i*.23], [2.1,.09,.21],
                (.42+(i%3)*.018,.33+(i%3)*.013,.23))
        for side in [-1,1]:
            for i in range(TREES_PER_SIDE):   # ZMIANA 2: było range(15)
                x = side*rng.uniform(3.3,14)
                z = rng.uniform(3,34)
                h = rng.uniform(3.4,6.5)
                # ZMIANA 2: drzewo bliżej środka polany niż jej promień - pomijamy.
                if math.hypot(x - POLANA_X, z - POLANA_Z) < POLANA_R:
                    continue
                box([x,h*.32,z], [.23,h*.64,.23], (.32,.29,.22))
                for layer in range(3):
                    crown([x,h*.32+layer*h*.16,z],
                          h*(.29-layer*.055),h*.40,
                          (.20+layer*.03,.34+layer*.045,.28+layer*.015))
        self.ripples = []
        for i in range(42):
            length = rng.uniform(.13,.5)
            node = quad((-.012,0,0),(.012,0,0),(.012,0,length),
                        (-.012,0,length),(.37,.58,.59))
            self.ripples.append((node,rng.uniform(-w+.1,w-.1),
                                 rng.uniform(1.2,STREAM_LENGTH),rng.uniform(0,6)))
        self.leaves = []
        for i in range(AMBIENT_LEAVES + MAX_USER_LEAVES):
            user = i >= AMBIENT_LEAVES
            color = (.88,.65,.25) if user else rng.choice([
                (.68,.48,.22),(.58,.61,.30),(.78,.55,.27)])
            node = make_leaf(color)
            node.setScale([1.25,1.25,1.25] if user else [.9,.9,.9])
            item = dict(node=node, user=user, active=not user,
                        x=rng.uniform(-1.2,1.2),z=rng.uniform(2,32),
                        phase=rng.uniform(0,6.28),speed=rng.uniform(.85,1.15))
            node.visible(not user)
            self.leaves.append(item)
        self.time = 0.0
        self.update(0)

    def release(self):
        free = next((v for v in self.leaves if v['user'] and not v['active']),None)
        if free is None:
            return False
        free.update(active=True, x=.10*math.sin(self.time), z=2.05)
        free['node'].visible(True)
        self.update(0)
        return True

    def reset_user_leaves(self):
        for v in self.leaves:
            if v['user']:
                v['active'] = False
                v['node'].visible(False)

    def update(self, dt):
        self.time += dt
        t = self.time
        for node,x,z,phase in self.ripples:
            node.setPosition([x+.025*math.sin(t*.3+phase),-.016,
                              1.2+(z-1.2+t*FLOW_SPEED*.8)%(STREAM_LENGTH-1.2)])
        for v in self.leaves:
            if not v['active']:
                continue
            v['z'] += dt*FLOW_SPEED*v['speed']
            if v['z'] > STREAM_LENGTH:
                if v['user']:
                    v['active'] = False
                    v['node'].visible(False)
                    continue
                v['z'] = 1.3
            p = v['phase']
            drift = .12*math.sin(.31*t+p)+.045*math.sin(.73*t+2*p)
            v['node'].setPosition([v['x']+drift,.012+.004*math.sin(t+p),v['z']])
            v['node'].setEuler([25*math.sin(.21*t+p),
                               2*math.sin(.8*t+p),3*math.sin(.61*t+p)])


class Experience(object):
    def __init__(self, scene):
        self.scene = scene
        self.running, self.paused = False, False
        self.elapsed, self.last_release = 0.0, -100.0
        self.feedback_until = -1.0
        self.show_text = True
        # Stała tablica świata: wspólna dla desktopu i przyszłego stereo.
        self.board = box([0,1.33,4.15],[3.45,.90,.045],(.15,.23,.22))
        self.text = viz.addText3D('')
        self.text.alignment(viz.ALIGN_CENTER_CENTER)
        self.text.setPosition([0,1.38,4.10])
        self.text.setScale([.087,.087,.087])
        self.text.color(.95,.94,.83)
        self.text.disable(viz.LIGHTING)
        self.hint = viz.addText3D('ENTER/A: start   SPACE/trigger: leaf / lisc\nP/B: pause / pauza   R: reset   ESC: exit / wyjscie')
        self.hint.alignment(viz.ALIGN_CENTER_CENTER)
        self.hint.setPosition([0,1.01,4.10])
        self.hint.setScale([.048,.048,.048])
        self.hint.color(.77,.83,.76)
        self.hint.disable(viz.LIGHTING)
        self.last_message = None
        self.refresh()

    def start(self):
        if not self.running:
            self.running, self.paused = True, False
            self.elapsed, self.last_release = 0.0, -100.0
            self.scene.reset_user_leaves()
            self.refresh()

    def reset(self):
        self.running, self.paused = False, False
        self.elapsed = 0.0
        self.feedback_until = -1.0
        self.scene.reset_user_leaves()
        self.refresh()

    def release_leaf(self):
        if not self.running or self.paused or self.elapsed >= SESSION_SECONDS:
            return
        if self.elapsed-self.last_release < RELEASE_COOLDOWN:
            return
        if self.scene.release():
            self.last_release = self.elapsed
            self.feedback_until = self.elapsed+3

    def pause(self):
        if self.running and self.elapsed < SESSION_SECONDS:
            self.paused = not self.paused
            self.refresh()

    def toggle_text(self):
        self.show_text = not self.show_text
        for node in [self.board,self.text,self.hint]:
            node.visible(self.show_text)

    def refresh(self):
        f = self.elapsed / max(1,SESSION_SECONDS)
        if not self.running:
            message = 'Liście na strumieniu\nUsiądź wygodnie. To chwila na obserwację.\nNaciśnij ENTER lub A, gdy chcesz zacząć.'
        elif self.paused:
            message = 'Pauza\nMożesz przerwać w dowolnym momencie.\nP lub B — wróć do ćwiczenia.'
        elif f >= 1:
            message = 'Na dziś wystarczy.\nZauważ otoczenie i kontakt stóp z podłożem.\nCo zabierzesz z tej chwili do swojego dnia?'
        elif self.elapsed < self.feedback_until:
            message = 'Możesz powierzyć tę myśl liściowi.\nObserwuj przez chwilę, jak płynie.\nNie musisz sprawdzać, czy myśl zniknęła.'
        elif f < .10:
            message = 'Zauważ wodę, kolory i płynące liście.\nOddychaj tak, jak jest Ci wygodnie.\nNie musisz niczego zmieniać.'
        elif f < .24:
            message = 'Gdy zauważysz myśl, możesz wyobrazić ją na liściu.\nSPACJA lub spust wypuszcza liść na wodę.\nNie wpisuj myśli — wystarczy ją zauważyć.'
        elif f < .46:
            message = 'Pozwól liściowi płynąć we własnym tempie.\nJeśli myśl wraca, to w porządku.\nMożesz zauważyć ją jeszcze raz.'
        elif f < .72:
            message = 'Kiedy pochłonie Cię jakaś historia,\nłagodnie wróć do widoku strumienia.\nNie trzeba zatrzymywać myśli.'
        elif f < .92:
            message = 'Możesz wypuścić kolejny liść albo tylko patrzeć.\nNie ma właściwej liczby liści.\nSpokój nie jest warunkiem ukończenia.'
        else:
            message = 'Za chwilę zakończymy.\nZauważ także dźwięki w swoim pokoju.\nMożesz wracać do zauważania myśli bez gogli.'
        if message != self.last_message:
            self.text.message(message)
            self.last_message = message

    def update(self, dt):
        if not self.paused:
            self.scene.update(dt)
            if self.running:
                self.elapsed = min(SESSION_SECONDS,self.elapsed+dt)
        self.refresh()


rig = HardwareRig()
scene = StreamScene()
experience = Experience(scene)
buttons = ControllerButtons(rig.display, [
    ('CONTROLLER_A_BUTTON', experience.start),
    ('CONTROLLER_TRIGGER_BUTTON', experience.release_leaf),
    ('CONTROLLER_B_BUTTON', experience.pause),
])

vizact.onkeydown(viz.KEY_RETURN, experience.start)
vizact.onkeydown(' ', experience.release_leaf)
vizact.onkeydown('p', experience.pause)
vizact.onkeydown('r', experience.reset)
vizact.onkeydown('h', experience.toggle_text)
vizact.onkeydown(viz.KEY_HOME, rig.home)


def update():
    # Ograniczenie dt zapobiega skokom po zatrzymaniu debuggera/okna.
    dt = min(max(viz.getFrameElapsed(),0.0),.1)
    rig.update(dt)
    buttons.update()
    experience.update(dt)


vizact.onupdate(0,update)
print('Liście na strumieniu | alfa 0.1 | ' + rig.mode)
print('ENTER start | SPACJA liść | P pauza | R reset | H napisy | HOME widok')

