# -*- coding: utf-8 -*-
"""Strumienie w swiatyni / Streams in the Temple - s35222 (2026).
Na podstawie szablonu XR Living Lab (template/main.py, GPL-3.0).
Dziala bez BIOPAC (MARKER_MODE = 'OFF').
"""
# Copyright (c) 2026 s35222
# SPDX-License-Identifier: GPL-3.0-only
# Project: Strumienie w swiatyni
# Zmodyfikowano 2026-12: wlasna scena, przebieg cwiczenia, panel dzwieku, drzwi wyjscia.
# Startup, ControllerButtons i stopka BIOPAC przejete z template/main.py bez zmian logiki.

import viz
import vizact
import vizinput
import os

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
    viz.MainView.setPosition([0, EYE_HEIGHT, 0])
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
import vizmat
import time

# ===================== KONFIGURACJA =====================
MARKER_MODE = 'OFF'     # 'OFF', 'TTL', 'NDT'
TTL_PORT = None         # Verified LPT I/O address / Sprawdzony adres LPT
TTL_PULSE_SECONDS = 0.2 # Pulse width / Szerokosc impulsu
TTL_GAP_SECONDS = 0.05  # Zero interval / Przerwa w stanie 0
SESSION_SECONDS = 300   # czas cwiczenia (s)

EYE_HEIGHT = 1.8        # wysokosc oczu na lawce (desktop)
WYSPA_GORA = 0.25       # wysokosc gornej powierzchni wysepki nad podloga (VR)
FADE_SECONDS = 3.0      # czas rozjasniania / sciemniania
SOUND_FADE = 2.0        # czas plynnej zmiany dzwieku

# Woda (dane z Blendera: obiekt Woda_test)
WODA_X, WODA_Y, WODA_Z = 0.0, 0.0, 0.3     # Location X, Y, Z w Blenderze
WODA_SZER, WODA_DLUG = 73.8, 73.8          # Dimensions X, Y

# Panel dzwieku i drzwi (tymczasowe bryly - pozniej modele z Blendera)
PANEL_POS = [0.9, 1.05, 0.7]    # obok lawki, po prawej z przodu
PANEL_YAW = 35                  # obrot panelu w strone siedzacego
DOOR_POS = [0.0, 1.3, -9.0]     # drzwi za plecami; Z = -(promien sciany sali - 0.3)
DOOR_YAW = 0                    # obrot drzwi (stopnie)

# Kody znacznikow (1-5 wedlug protokolu kursu, reszta wlasne zdarzenia)
M_START, M_END, M_TEST, M_ABORT, M_RESET = 1, 2, 3, 4, 5
M_PAUSE, M_RESUME = 6, 7
M_SOUND = {'muzyka': 11, 'natura': 13}
M_DOOR = 21

TEKST_INTRO = (
    'Znajdujesz si\u0119 w zaginionej rzymskiej \u015bwi\u0105tyni,\n'
    'w kt\u00f3rej od wiek\u00f3w nikogo nie by\u0142o.\n\n'
    'Zrelaksuj si\u0119. Obracaj si\u0119 dooko\u0142a\n'
    'i obserwuj strumienie p\u0142yn\u0105ce w r\u00f3\u017cne strony.\n\n'
    'Na panelu obok wybierz, czy chcesz s\u0142ucha\u0107\n'
    'uspokajaj\u0105cej muzyki, czy odg\u0142os\u00f3w natury.\n\n'
    'Za tob\u0105 s\u0105 drzwi, do kt\u00f3rych prowadzi mostek.\n'
    'Gdy zechcesz wyj\u015b\u0107, kliknij w drzwi.\n\n'
    '[ ENTER / przycisk A - rozpocznij ]'
)
TEKST_KONIEC = (
    'Dzi\u0119kujemy za wsp\u00f3ln\u0105 chwil\u0119.\n\n'
    'Mo\u017cesz spokojnie zdj\u0105\u0107 gogle.\n\n'
    '[ R - od nowa   |   ESC - wyj\u015bcie ]'
)
TEKST_PAUZA = 'Pauza\n\n[ P / przycisk B - wr\u00f3\u0107 ]'

BASE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(BASE, 'assets')

def zasob(*czesci):
    return os.path.join(ASSETS, *czesci)

display = start_display()
mode = display[0]
if mode == 'VR':
    # podnies widz do poziomu wysepki (fizyczna podloga = gora wysepki)
    display[4].postTrans([0, WYSPA_GORA, 0])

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
        viz.MainView.setPosition([0, EYE_HEIGHT, 0])
        viz.MainView.setEuler([0, 0, 0])

# ===================== SCENA =====================
viz.clearcolor([0.72, 0.78, 0.85])

scena_path = zasob('scena.glb')
if os.path.exists(scena_path):
    scena = viz.addChild(scena_path)
else:
    print('BRAK PLIKU / MISSING:', scena_path)
    scena = vizshape.addBox(size=[20, .1, 20])

# --- woda: dwie przesuwane warstwy tekstury ---
def zrob_teksture():
    t = viz.addTexture(zasob('woda.png'))
    t.wrap(viz.WRAP_S, viz.REPEAT)
    t.wrap(viz.WRAP_T, viz.REPEAT)
    t.filter(viz.MIN_FILTER, viz.LINEAR_MIPMAP_LINEAR)
    return t

woda = vizshape.addPlane(size=(WODA_SZER, WODA_DLUG), axis=vizshape.AXIS_Y)
woda.setPosition([WODA_X, WODA_Z, WODA_Y])
woda.texture(zrob_teksture())
woda.disable(viz.LIGHTING)
woda.color([0.5, 0.66, 0.65])

woda2 = vizshape.addPlane(size=(WODA_SZER, WODA_DLUG), axis=vizshape.AXIS_Y)
woda2.setPosition([WODA_X, WODA_Z + 0.01, WODA_Y])
woda2.texture(zrob_teksture())
woda2.disable(viz.LIGHTING)
woda2.alpha(0.35)

KAFEL = 3.0
warstwy_wody = [(woda, 1.0, 0.10, 0.00), (woda2, 0.6, 0.22, 0.03)]
czas_wody = [0.0]

def plyn_woda(dt):
    czas_wody[0] += dt
    for obiekt, skala, predkosc, skos in warstwy_wody:
        m = vizmat.Transform()
        m.setScale([WODA_SZER / KAFEL / skala, WODA_DLUG / KAFEL / skala, 1])
        m.setTrans([czas_wody[0] * skos, -czas_wody[0] * predkosc, 0])
        obiekt.texmat(m)

# --- panel dzwieku (3 przyciski) ---
panel = viz.addGroup()
panel.setPosition(PANEL_POS)
panel.setEuler([PANEL_YAW, 0, 0])
podstawa = vizshape.addBox(size=[0.75, 0.5, 0.06])
podstawa.setParent(panel)
podstawa.color([0.55, 0.5, 0.42])

przyciski = {}
for i, (klucz, napis) in enumerate([('muzyka', 'Muzyka'),
                                     ('natura', 'Natura')]):
    b = vizshape.addBox(size=[0.24, 0.16, 0.05])
    b.setParent(panel)
    b.setPosition([-0.18 + i * 0.36, 0.03, -0.05])
    t = viz.addText3D(napis)
    t.setParent(panel)
    t.font('Arial')
    t.setPosition([-0.18 + i * 0.36, -0.13, -0.05])
    t.alignment(viz.ALIGN_CENTER_CENTER)
    t.setScale([0.045] * 3)
    t.color(viz.WHITE)
    t.disable(viz.PICKING)          # klik w napis nie zaslania przycisku
    przyciski[klucz] = b

# --- drzwi wyjscia ---
DRZWI_KOLOR = [0.35, 0.22, 0.12]
DRZWI_PODSWIETLENIE = [0.75, 0.5, 0.25]
drzwi = vizshape.addBox(size=[1.6, 2.6, 0.3])
drzwi.setPosition(DOOR_POS)
drzwi.setEuler([DOOR_YAW, 0, 0])
drzwi.color(DRZWI_KOLOR)
napis_drzwi = viz.addText3D('WYJSCIE')
napis_drzwi.setParent(drzwi)
napis_drzwi.font('Arial')
napis_drzwi.alignment(viz.ALIGN_CENTER_CENTER)
napis_drzwi.setPosition([0, 1.55, 0.2])     # nad drzwiami, od strony lawki
napis_drzwi.setEuler([180, 0, 0])
napis_drzwi.setScale([0.25] * 3)
napis_drzwi.color(viz.WHITE)
napis_drzwi.disable(viz.LIGHTING)
napis_drzwi.disable(viz.PICKING)
print('DRZWI / DOOR:', DOOR_POS)

# ===================== DZWIEK =====================
# Szuka pliku muzyka.* / natura.* w assets/audio (najpierw .wav, potem .mp3, .ogg)
SOUND_FILES = {'muzyka': 'muzyka', 'natura': 'natura'}
FORMATY = ['.wav', '.mp3', '.ogg']   # Vizard na Windows nie odtwarza .ogg - uzyj .wav
dzwieki = {}
print('FOLDER AUDIO:', zasob('audio'))
if os.path.isdir(zasob('audio')):
    print('  pliki:', os.listdir(zasob('audio')))
else:
    print('  BRAK FOLDERU assets/audio')
for klucz, nazwa in SOUND_FILES.items():
    for ext in FORMATY:
        sciezka = zasob('audio', nazwa + ext)
        if not os.path.exists(sciezka):
            continue
        try:
            a = viz.addAudio(sciezka)
            a.loop(viz.ON)
            a.volume(0.0)
            dzwieki[klucz] = a
            print('DZWIEK OK:', klucz, sciezka)
            break
        except Exception as exc:
            print('NIE UDALO SIE WCZYTAC:', sciezka, exc)
    else:
        print('BRAK DZWIEKU / MISSING AUDIO:', klucz)

glosnosc = {k: 0.0 for k in SOUND_FILES}
cel_glosnosci = {k: 0.0 for k in SOUND_FILES}
wybrany_dzwiek = [None]

def podswietl_przyciski():
    for klucz, b in przyciski.items():
        b.color([0.95, 0.85, 0.55] if klucz == wybrany_dzwiek[0] else [0.75, 0.72, 0.66])

def wybierz_dzwiek(klucz, znacznik=True):
    if wybrany_dzwiek[0] == klucz:
        return
    wybrany_dzwiek[0] = klucz
    for k in cel_glosnosci:
        cel_glosnosci[k] = 1.0 if k == klucz else 0.0
        if k == klucz and k in dzwieki:
            dzwieki[k].play()
    podswietl_przyciski()
    if znacznik and stan == 'CWICZENIE':
        marker(M_SOUND[klucz], 'SOUND_' + klucz.upper())

def wycisz_wszystko():
    wybrany_dzwiek[0] = None
    for k in cel_glosnosci:
        cel_glosnosci[k] = 0.0
    podswietl_przyciski()

def aktualizuj_dzwiek(dt):
    krok = dt / SOUND_FADE
    for k in glosnosc:
        g, c = glosnosc[k], cel_glosnosci[k]
        if g < c:
            g = min(c, g + krok)
        elif g > c:
            g = max(c, g - krok)
        glosnosc[k] = g
        if k in dzwieki:
            dzwieki[k].volume(g * (0.3 if stan == 'PAUZA' else 1.0))
            if g == 0.0 and c == 0.0:
                dzwieki[k].pause()

podswietl_przyciski()

# ===================== ZASLONA I NAPISY =====================
zaslona = vizshape.addSphere(radius=1.5, flipFaces=True)
zaslona.color(viz.BLACK)
zaslona.disable(viz.LIGHTING)
zaslona.disable(viz.DEPTH_TEST)
zaslona.drawOrder(1000)
zaslona_link = viz.link(viz.MainView, zaslona)

napis = viz.addText3D('')
napis.alignment(viz.ALIGN_CENTER_CENTER)
napis.setScale([0.045] * 3)
napis.font('Arial')
napis.color(viz.WHITE)
napis.disable(viz.LIGHTING)
napis.disable(viz.DEPTH_TEST)
napis.drawOrder(1001)
napis_link = viz.link(viz.MainView, napis)
napis_link.preTrans([0, 0, 1.2])

def pokaz_napis(tekst):
    napis.message(tekst)
    napis.visible(viz.ON)

def ukryj_napis():
    napis.visible(viz.OFF)

def sciemnij():
    zaslona.visible(viz.ON)
    zaslona.runAction(vizact.fadeTo(1, time=FADE_SECONDS))

def rozjasnij():
    zaslona.runAction(vizact.sequence(vizact.fadeTo(0, time=FADE_SECONDS),
                                      vizact.call(zaslona.visible, viz.OFF)))

# ===================== WSKAZYWANIE (klik / laser) =====================
laser = None

def ustaw_laser():
    global laser
    if mode != 'VR':
        return
    try:
        reka = display[1].getRightHand()
        laser = vizshape.addCylinder(height=6, radius=0.003, axis=vizshape.AXIS_Z)
        laser.color([1, 1, 0.8])
        laser.disable(viz.LIGHTING)
        l = viz.link(reka, laser)
        l.preTrans([0, 0, 3])
    except Exception as exc:
        print('Laser niedostepny / Laser unavailable:', exc)

blad_wskazywania = [False]

def trafiony_obiekt():
    if mode == 'VR':
        try:
            reka = display[1].getRightHand()
            start_p = reka.getPosition(viz.ABS_GLOBAL)
            kierunek = reka.getMatrix(viz.ABS_GLOBAL).getForward()
            koniec_p = [start_p[i] + kierunek[i] * 30 for i in range(3)]
            info = viz.intersect(start_p, koniec_p)
            return info.object if info.valid else None
        except Exception as exc:
            if not blad_wskazywania[0]:
                print('Wskazywanie niedostepne / Pointing unavailable:', exc)
                blad_wskazywania[0] = True
            return None
    return viz.pick()

def klik():
    if stan != 'CWICZENIE':
        return
    obiekt = trafiony_obiekt()
    if obiekt is None or not obiekt.valid():
        return
    for klucz, b in przyciski.items():
        if obiekt == b:
            wybierz_dzwiek(klucz)
            return
    if obiekt == drzwi:
        marker(M_DOOR, 'DOOR_EXIT')
        end()

def podswietl_drzwi():
    wskazane = stan == 'CWICZENIE' and trafiony_obiekt() == drzwi
    drzwi.color(DRZWI_PODSWIETLENIE if wskazane else DRZWI_KOLOR)

ustaw_laser()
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

# ===================== PRZEBIEG DOSWIADCZENIA =====================
# Stany: INTRO -> CWICZENIE (<-> PAUZA) -> KONIEC ; R = reset do INTRO
stan = 'INTRO'
koniec_od = [None]      # kiedy zaczelo sie sciemnianie na koniec
started = None          # czas startu cwiczenia (bez pauz)
czas_cwiczenia = 0.0

def przejdz_do_intro():
    global stan, started, czas_cwiczenia
    stan = 'INTRO'
    started = None
    czas_cwiczenia = 0.0
    koniec_od[0] = None
    zaslona.clearActions()
    zaslona.alpha(1.0)
    zaslona.visible(viz.ON)
    wycisz_wszystko()
    home()
    pokaz_napis(TEKST_INTRO)

def start():
    global stan, started, czas_cwiczenia
    if closing or stan != 'INTRO':
        return
    stan = 'CWICZENIE'
    started = time.monotonic()
    czas_cwiczenia = 0.0
    ukryj_napis()
    rozjasnij()
    wybierz_dzwiek('natura', znacznik=False)   # domyslnie odglosy natury
    marker(M_START, 'START')

def end():
    global stan, started
    if stan not in ('CWICZENIE', 'PAUZA'):
        return
    stan = 'KONIEC'
    started = None
    marker(M_END, 'END')
    wycisz_wszystko()
    sciemnij()
    koniec_od[0] = time.monotonic()

def abort():
    global started
    if stan in ('CWICZENIE', 'PAUZA'):
        started = None
        marker(M_ABORT, 'ABORT')

def reset():
    if closing:
        return
    abort()
    marker(M_RESET, 'RESET')
    przejdz_do_intro()

def pauza():
    global stan
    if stan == 'CWICZENIE':
        stan = 'PAUZA'
        marker(M_PAUSE, 'PAUSE')
        pokaz_napis(TEKST_PAUZA)
    elif stan == 'PAUZA':
        stan = 'CWICZENIE'
        marker(M_RESUME, 'RESUME')
        ukryj_napis()

def b_przycisk():
    # B: w pauzie wraca, w cwiczeniu konczy (jak E)
    if stan == 'PAUZA':
        pauza()
    else:
        end()

def test_marker():
    if not closing:
        marker(M_TEST, 'TEST')

def update():
    global czas_cwiczenia
    ttl_tick()
    if closing:
        if marker_failed or (ttl_state == 'IDLE' and not ttl_queue):
            viz.quit()
        return
    dt = min(viz.getFrameElapsed(), .1)
    look()
    buttons.update()
    plyn_woda(dt)
    aktualizuj_dzwiek(dt)
    podswietl_drzwi()
    if stan == 'CWICZENIE':
        czas_cwiczenia += dt
        if czas_cwiczenia >= SESSION_SECONDS:
            end()
    if stan == 'KONIEC' and koniec_od[0] is not None:
        if time.monotonic() - koniec_od[0] >= FADE_SECONDS:
            koniec_od[0] = None
            pokaz_napis(TEKST_KONIEC)

buttons = ControllerButtons(display, [
    ('CONTROLLER_A_BUTTON', start),
    ('CONTROLLER_TRIGGER_BUTTON', klik),
    ('CONTROLLER_B_BUTTON', b_przycisk),
])
vizact.onkeydown(viz.KEY_RETURN, start)
vizact.onkeydown(' ', test_marker)
vizact.onkeydown('e', end)
vizact.onkeydown('r', reset)
vizact.onkeydown('p', pauza)
vizact.onkeydown('1', lambda: wybierz_dzwiek('muzyka') if stan == 'CWICZENIE' else None)
vizact.onkeydown('2', lambda: wybierz_dzwiek('natura') if stan == 'CWICZENIE' else None)
vizact.onmousedown(viz.MOUSEBUTTON_LEFT, klik)
vizact.onkeydown(viz.KEY_HOME, home)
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
viz.callback(viz.EXIT_EVENT, on_exit)
vizact.onupdate(0, update)
przejdz_do_intro()
print('ENTER/A: START | klik/spust: panel i drzwi | 1/2: muzyka/natura | P: pauza | '
      'E/B: koniec | R: reset | SPACE: TEST | HOME: widok | ESC: wyjscie')
