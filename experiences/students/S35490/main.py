# -*- coding: utf-8 -*-
# Copyright (c) 2026 Laura
# SPDX-License-Identifier: GPL-3.0-only
# Project: Cicha pracownia
# Na podstawie: XR Living Lab template/main.py (start_display, obsługa
# kontrolera, stopka BIOPAC – zaadaptowane, 2026).
"""Cicha pracownia — ok. 4,5-minutowe doświadczenie VR (WorldViz Vizard 8.3.1, Windows).

Ćwiczenie: uważne słuchanie z kotwicą dźwiękową (MBCT, por. ćwiczenie 5
„Powrót do kotwicy”). Uczestnik siedzi nocą w małej pracowni malarskiej.
Cztery miejsca odzywają się po kolei cichymi, bliskimi dźwiękami pracy nad
dziełem – w porządku pracy malarza: ołówek na papierze (szkic), szpachelka na
palecie (mieszanie farby), pędzel na płótnie (malowanie) i pędzel płukany
w słoiku z wodą. Dźwięk jest kotwicą uwagi; gdy uwaga odpłynie,
uczestnik to zauważa i łagodnie wraca (może to zaznaczyć spustem / SPACJĄ).
Na końcu sam wybiera kotwicę wzrokiem.

Obraz, szkic i mieszanie farby powstają na oczach uczestnika i idą za
obwiednią głośności aktualnie granego pliku – po podmianie nagrania ruch
narzędzia nadal zgadza się z dźwiękiem. Pędzel i szpachelka robią jedno
pociągnięcie na każdy dźwięk nagrania; pędzel maluje barwami zmieszanymi
wcześniej na palecie i co kilka pociągnięć wraca do niej po farbę.

Uruchom F5 w Vizardzie, wybierz Desktop lub VR.

ENTER / A               start (po zakończeniu: od nowa)
SPACJA / spust          zaznacz powrót uwagi do dźwięku
wzrok (etap wyboru)     zatrzymaj wzrok na jednym z czterech miejsc – własna kotwica
P / B                   pauza / wznowienie
R                       przerwij i wróć do początku
E                       zakończ wcześniej
T                       marker testowy
H                       ukryj / pokaż napisy
strzałki, HOME          rozglądanie, reset widoku (desktop)
ESC                     wyjście
"""
import array
import bisect
import math
import os
import random
import sys
import time
import wave

import viz
import vizact
import vizinput
import vizshape
try:
    import vizfx             # shadery Vizarda dla pokoju z pliku (ROOM_MODEL)
except ImportError:
    vizfx = None

# ---------------------------------------------------------------------------
# KONFIGURACJA
# ---------------------------------------------------------------------------
MARKER_MODE = 'OFF'      # 'OFF', 'TTL', 'NDT' – zob. docs/pl/protokol_biopac.md
TTL_PORT = None          # sprawdzony adres LPT
TTL_PULSE_SECONDS = 0.2
TTL_GAP_SECONDS = 0.05

TIME_SCALE = 1.0         # tylko do testów (np. 4.0 = 4x szybciej); oddaj z 1.0
SEED = 2612
EYE_HEIGHT = 1.2         # wysokość oczu osoby siedzącej (desktop)
DESKTOP_FOV = 58.0       # pionowe pole widzenia na monitorze (stopnie)
HOME_VIEW = (0.0, -6.0)  # widok na wprost na monitorze: obrót w bok i w górę/dół (stopnie)
EXPOSURE = 1.35          # jasność całej sceny (większa wartość = jaśniej)
SHADOWS = 2              # cienie lampy i księżyca: 0 – brak, 1 – meble i płótna, 2 – także nogi i narzędzia
DUST = 260               # liczba pyłków kurzu w świetle (0 = brak)

# Oś czasu w sekundach. Razem 270 s: licencja Free Vizarda kończy skrypt po
# 5 minutach od uruchomienia, więc zostaje ok. 30 s na ekran powitalny.
T_ORIENT = 25.0          # koniec wprowadzenia, początek orientacji
ORIENT_TEXT_S = 8.0      # napis orientacji, zanim odezwie się pierwsze miejsce
PREVIEW_S = 6.0          # każde miejsce odzywa się na chwilę (4 x)
T_EXERCISE = 60.0        # początek ćwiczenia: cztery kotwice po kolei
GUIDED_S = 35.0          # czas jednej kotwicy
# Kolejność kotwic (numery miejsc: 0 pędzel, 1 ołówek, 2 woda, 3 paleta) – jak przy pracy
# nad obrazem: szkic, mieszanie farby, malowanie, płukanie pędzla. Markery 21..24 zostają
# przypisane do narzędzi (21 = pędzel itd.), zmienia się tylko kolejność, w jakiej padają.
ORDER = (1, 3, 0, 2)
CHOICE_S = 40.0          # własna kotwica wybrana wzrokiem
CLOSE_S = 30.0           # zakończenie
T_CHOICE = T_EXERCISE + 4 * GUIDED_S
T_CLOSE = T_CHOICE + CHOICE_S
SESSION_SECONDS = T_CLOSE + CLOSE_S

GAZE_SECONDS = 1.6       # po tylu sekundach patrzenia miejsce staje się kotwicą
GAZE_ANGLE = 13.0        # stopnie od środka pola widzenia
FADE_IN_S, FADE_OUT_S = 2.0, 1.5   # narastanie i wygaszanie dźwięku kotwicy

# Dźwięk: głośność warstw (0..1). Kotwice brzmią z miejsca, w którym pracuje
# narzędzie (dźwięk 3D, pliki mono); poza nimi panuje cisza, bez dźwięku tła.
MIX = dict(chime=.40,    # misa: początek i koniec
           pedzel=.85, olowek=.80, woda=.80, paleta=.80)
SOUND_3D = True          # False: wszystko gra zwyczajnie, bez kierunku
SOUND_RANGE = (2.2, 30.0)  # do tej odległości (m) dźwięk 3D ma pełną głośność; zasięg
AUDIO_CLOCK = True       # ruch narzędzia pilnuje rzeczywistej pozycji odtwarzania (False: własny zegar)
SYNC_SHIFT = 0.0         # dostrojenie ruchu do dźwięku (s): + gdy ruch widać za późno, - gdy za wcześnie
                         # (np. słuchawki Bluetooth opóźniają dźwięk: wtedy ok. -0.15)

# Markery (kody 1–5 wspólne dla kursu)
M_START, M_END, M_TEST, M_ABORT, M_RESET = 1, 2, 3, 4, 5
M_PAUSE, M_RESUME = 6, 7
M_ORIENT, M_EXERCISE, M_CLOSE, M_CHOICE = 10, 11, 12, 13
M_ANCHOR_BASE = 20       # 21..24 – początek kotwicy: pędzel, ołówek, woda, paleta (grają w kolejności ORDER)
M_CHOSEN_BASE = 30       # 31..34 – kotwica wybrana wzrokiem
M_RETURN = 40            # uczestnik zaznaczył powrót uwagi

HERE = os.path.dirname(os.path.abspath(__file__))
SOUNDS = os.path.join(HERE, 'sounds')
FONTS = os.path.join(HERE, 'fonts')
FONT_TITLE = 'Cinzel-Regular.ttf'        # tytuł (OFL)
FONT_BODY = 'EBGaramond-Medium.ttf'      # napisy (OFL)
FONT_FALLBACK = 'Palatino Linotype ; Georgia ; Times New Roman'

# Pokój (metry): uczestnik siedzi w punkcie (0, 0, 0) twarzą do sztalugi (+Z)
# ROOM_MODEL: pokój z pliku glTF, oświetlany przez vizfx (shadery Vizarda).
# None = dawny pokój budowany w kodzie (mniejszy, z jednym oknem).
ROOM_MODEL = 'models/japanese_traditional_room.glb'   # Sketchfab, jrevel, CC BY 4.0
if ROOM_MODEL:
    # Model obrócony tak, że ściana z oknami jest po lewej (x = -ROOM_X),
    # a ściana na wprost wypada tuż za sztalugą.
    ROOM_POSE = dict(yaw=90.0, pos=(-0.75, 0.0, -1.25))
    ROOM_X, ROOM_Z0, ROOM_Z1, ROOM_H = 3.0, -5.75, 3.25, 3.0
    # Szyby całej lewej ściany: moduły co 1,5 m, w każdym słupek po bokach,
    # dwa pionowe szczebliny i dwa poziome (wymiary zmierzone w modelu).
    WINDOW = dict(z0=-5.75, z1=3.25, y0=.286, y1=2.176, module=1.5, stile=.092,
                  mullions=(.529, .971), rails=(.911, 1.541), bar=.006)
    ROOM_ENV = .04           # vizfx: siła wbudowanego "dziennego" światła otoczenia (1 = dzień)
    ROOM_LAMP = .25          # jasność lampy na modelach z plików: pokój i meble (1 = jak na obiektach z kodu)
    ROOM_MOON = .8           # vizfx: jasność księżyca wpadającego przez okna
    ROOM_WORK = .35          # vizfx: światło robocze grającego miejsca na podłodze
else:
    ROOM_X, ROOM_Z0, ROOM_Z1, ROOM_H = 2.3, -1.9, 3.2, 2.7
    WINDOW = dict(z0=1.25, z1=2.45, y0=1.05, y1=2.15)     # okno w lewej ścianie
    ROOM_ENV, ROOM_LAMP = .04, 1.0                        # meble z plików: jak wyżej

# Sztaluga z pliku (Sketchfab, Every 3D, CC BY 4.0; środkowa, pusta z trzech w pliku).
# Płótno (z kodu – na nim się maluje) stoi na jej półce i opiera się o maszt.
# None = sztaluga budowana w kodzie.
EASEL_MODEL = 'models/easel.glb'        # drewno przyciemnione w pliku (baseColorFactor), by pasowało do pokoju
EASEL_POS = (0.0, 0.0, 2.0425)          # położenie modelu (półka 0,763 m, maszt pochylony ok. 9°)
if EASEL_MODEL:
    CANVAS_POSE = ((0.0, 1.221, 1.725), 9.0)   # środek płótna i odchylenie od pionu (2,5 cm przed maszt:
                                                # zasłania przesuwny uchwyt sztalugi na 1,45 m)
else:
    CANVAS_POSE = ((0.0, 1.15, 1.75), 10.0)

# Puste płótna oparte o prawą ścianę (Sketchfab, SM5 by Heledahn, CC BY 4.0). None = płótna z kodu.
# Każde: (z środka, skręt przodu), odchylenie od pionu, skala, True = pionowe (model jest
# poziomy, 1,30 x 0,88 m), odstęp górnej krawędzi od ściany (m).
SPARE_CANVAS_MODEL = 'models/blank_canvas.glb'
# Bambus w koszyku (Sketchfab, Snowism, CC BY 4.0; w pliku gałązki przyciemnione, szare kwadraty
# ukryte). Stoi w przednim lewym rogu, przy ścianie z oknem. None = bez rośliny.
PLANT_MODEL = 'models/bamboo.glb'
PLANT_POS = (-2.55, 2.70)               # x, z
PLANT_H = 1.75                           # wysokość (m)
PLANT_YAW = 30.0

SPARE_CANVASES = (((2.45, -.10), 12.0, .85, True, 0.0),     # duże, pionowe, oparte o ścianę
                  ((2.28, .12), 14.0, .85, False, .12))     # tej samej wielkości, poziome, przed nim, oparte o nie

# Stół kreślarski (Sketchfab, Hivebody Design LCC, CC BY 4.0). W pliku dodano współrzędne UV
# i drewno z wycinka tekstury stołka (oryginał był biały, bez tekstur), blat podniesiony do 35° na dwóch
# podpórkach (tools/wood_drafting_table.py). None = stół z kodu.
DRAWING_TABLE_MODEL = 'models/drafting_table.glb'
DRAWING_TABLE_SCALE = .0254 * .90       # plik w calach; 90% – blat ok. 100 × 68 cm
DRAWING_TOP = (.0135, 1.0068, 35.0)     # zmierzone przy skali 1:1: przesunięcie środka blatu od środka
                                        # bryły (m, w stronę widza), wysokość środka (m), nachylenie (°)
DRAWING_TABLE_PATH = os.path.join(HERE, DRAWING_TABLE_MODEL) if DRAWING_TABLE_MODEL else None
if DRAWING_TABLE_PATH and (vizfx is None or not os.path.exists(DRAWING_TABLE_PATH)):
    print('STÓŁ: brak vizfx albo pliku %s – stół z kodu' % DRAWING_TABLE_PATH)
    DRAWING_TABLE_PATH = None
if DRAWING_TABLE_PATH:
    BOARD_POSE = ((-1.10, DRAWING_TOP[1] * DRAWING_TABLE_SCALE / .0254, .30), 90.0 - DRAWING_TOP[2])
else:
    BOARD_POSE = ((-1.10, .93, .30), 50.0)

# Stanowiska wokół siedzącej osoby (patrzy w +z): sztaluga na wprost, po jej bokach
# stołek z paletą (lewo) i stolik ze słoikiem (prawo); stół kreślarski po lewej stronie osoby.
PALETTE_POS = (-.78, .665, 1.55)          # stołek z paletą tuż po lewej od sztalugi
# Barwy zmieszane na palecie – tymi samymi pędzel maluje potem na płótnie.
MIX_ORANGE = (.93, .56, .27)             # ochra + czerwień + biel: słońce i jego odbicie
MIX_VIOLET = (.47, .34, .56)             # błękit + czerwień + biel: wzgórza i obłoki
WASH_TINT = (.62, .52, .54)              # woda po płukaniu pędzla: obie barwy rozmyte w wodzie
WASH_MAX = .55                           # najmocniejsze zmętnienie wody (0..1)
PILE_ORANGE, PILE_VIOLET = (-.055, -.025), (.065, -.035)   # kupki farby na palecie (jej współrzędne, m)
JAR_POS = (.82, .725, 1.50)              # stolik ze słoikiem tuż po prawej od sztalugi

# Stolik pod słoikiem (Sketchfab, Photoant77, CC BY 4.0; drewno przyciemnione w pliku).
# None = stolik z kodu. Blat ląduje na wysokości dna słoika.
SIDE_TABLE_MODEL = 'models/side_table.glb'
SIDE_TABLE_YAW = 20.0                    # obrót stolika (stopnie)

# Stołek pod paletą (Sketchfab, MaX3Dd, CC BY 4.0). None = stołek z kodu.
STOOL_MODEL = 'models/stool.glb'
STOOL_SEAT = .615                        # wysokość siedziska (m) – na nim stoi podpórka palety
STOOL_YAW = 25.0                         # obrót stołka (stopnie)

# Światło – wartości liniowe (przed mapowaniem tonów)
LAMP_POS = (.72, 2.02, 1.05)
LAMP_COLOR = (3.3, 2.15, 1.10)            # ciepła żarówka nad sztalugą
LAMP_FALLOFF = 1.15
LAMP_RADIUS = .07                        # wielkość źródła światła: szerokość półcienia (m)
SHADE_GLOW = .10                         # część światła, którą przepuszcza klosz
LAMP_CONE = (.04, .36)                   # klosz: światło pełne tylko w dół (próg składowej pionowej)
# Lampion z pliku zamiast klosza z kodu (Sketchfab, Abel Gamero, CC BY 4.0). None = klosz z kodu.
LAMP_MODEL = 'models/paper_lantern.glb'
LANTERN_H = .42                          # wysokość lampionu (m); żarówka w jego środku
if LAMP_MODEL:
    # papier rozprasza światło na boki i w górę, nie tylko w dół jak klosz
    SHADE_GLOW = .22
    LAMP_CONE = (-.55, .45)
    # lampion wisi trochę za uczestnikiem, z prawej: światło pada na płótno zza ramienia.
    # Jest dalej od płótna niż dawny klosz, więc światło słabnie wolniej z odległością.
    LAMP_POS = (.45, 2.05, -.40)
    LAMP_FALLOFF = .45
# Światło odbite (pierwsze odbicie): położenie zastępczego źródła i barwa względem lampy
BOUNCE = (((LAMP_POS[0], -.35, LAMP_POS[2]), (.115, .062, .030)),     # jasna plama na podłodze pod lampą
          ((.25, 1.10, 3.55), (.050, .040, .030)))     # ściana i płótno za sztalugą
SKY_AMBIENT = (.030, .030, .040)         # rozproszone światło z góry
GROUND_AMBIENT = (.028, .020, .014)      # odbite od podłogi
# Tablica z napisami: przed sztalugą i nad płótnem, żeby nic nie zasłaniało słów
TEXT_Z = 1.60                            # odległość od uczestnika (m)
TEXT_SCALE = .525                        # wielkość tablicy i liter (bliżej = mniejsze, wyglądają tak samo)
TEXT_Y = 1.885                           # wysokość środka tablicy (m); górna krawędź płótna: ok. 1,68

# Kierunek do księżyca. Dobrany tak, żeby z miejsca uczestnika było go widać
# w lewej górnej szybie; jego światło pada na szkicownik i paletę.
MOON_DIR = (-1.0, .24, .68) if ROOM_MODEL else (-1.0, .33, .64)
MOON_COLOR = (.34, .44, .66)
MOON_SIZE = 1.5                          # średnica tarczy w stopniach (prawdziwa: 0,5)
OUTSIDE_GROUND = -3.2                    # poziom ziemi za oknem (pracownia jest na piętrze)
OUTSIDE_GAIN = 1.5                       # jasność widoku za oknem
TREE_CROWN = (8.45, 2.2)                  # środek korony drzewa za oknem (z, y)
# Widok za oknem ze zdjęcia 360° (Poly Haven, Greg Zaal, CC0). None = widok rysowany w shaderze.
# preller_drive_painted.jpg = zdjęcie przemalowane raz przez tools/paint_panorama.py
PANORAMA = 'textures/preller_drive_painted.jpg'
PANO_YAW = 0.0                           # obrót zdjęcia wokół pionu (stopnie)
PANO_GAIN = .20                          # jasność zdjęcia (to długa ekspozycja: z 1.0 wygląda jak dzień)
# Zdjęcie jak namalowane: filtr Kuwahary (plamy farby), mniej odcieni, ślady pędzla.
PAINT = False                            # True: maluj na żywo (podgląd ustawień przed tools/paint_panorama.py;
                                         # wtedy PANORAMA = 'textures/preller_drive.jpg'), kosztowne w VR
PAINT_RADIUS = 4                         # wielkość plamy farby (liczba próbek w każdą stronę)
PAINT_STEP = 3.0                         # odstęp próbek w pikselach zdjęcia
PAINT_BANDS = 6.0                        # liczba poziomów jasności
PAINT_STROKES = .12                      # siła śladów pędzla
PANO_SAT = .70                           # nasycenie barw zdjęcia w cieniach (nocą oko widzi mniej kolorów)
PANO_PATH = os.path.join(HERE, PANORAMA) if PANORAMA else None
if PANO_PATH and not os.path.exists(PANO_PATH):
    print('OKNO: brak pliku %s – widok rysowany w shaderze' % PANO_PATH)
    PANO_PATH = None
WORK_IDLE, WORK_REST, WORK_ON = .26, .08, 1.15   # światło miejsca: ekran startowy / inne gra / to gra
HALO = .9                                # siła poświaty wokół żarówki

# Barwy (sRGB)
PAPER = (.93, .91, .86)
GRAPHITE = (.15, .15, .17)
WOOD = (.46, .31, .19)
WOOD_DARK = (.30, .20, .13)


# ---------------------------------------------------------------------------
# Wspólny schemat uruchomienia (z template/main.py, XR Living Lab)
# ---------------------------------------------------------------------------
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


class VRInput(object):
    """Prawy kontroler OpenXR: nowe naciśnięcia przycisków (A, B, spust).

    Rozszerzenie ControllerButtons z szablonu kursu."""

    def __init__(self, display, bindings):
        self.mode, self.xr, self.client, self.hmd, self.link = display
        self.bindings = bindings
        self.previous = None
        self.warned = False

    def focused(self):
        return (self.mode == 'VR' and
                self.client.getSessionState() == self.xr.SESSION_STATE_FOCUSED)

    def update(self):
        if self.mode != 'VR':
            return
        try:
            if not self.focused():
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
                print('Kontroler niedostepny; uzyj klawiatury:', exc)
                self.warned = True
            return
        previous = self.previous
        self.previous = current
        if previous is not None:
            for i, pressed in enumerate(current):
                if pressed and not previous[i]:
                    self.bindings[i][1]()


# ---------------------------------------------------------------------------
# Matematyka
# ---------------------------------------------------------------------------
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smoothstep(a, b, x):
    t = clamp((x - a) / float(b - a))
    return t * t * (3 - 2 * t)


def smootherstep(a, b, x):
    """Jak smoothstep, ale także przyspieszenie zaczyna się i kończy od zera."""
    t = clamp((x - a) / float(b - a))
    return t * t * t * (t * (t * 6 - 15) + 10)


def lerp3(a, b, w):
    return tuple(a[i] + (b[i] - a[i]) * w for i in range(3))


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def add(a, b, k=1.0):
    return (a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(v):
    m = math.sqrt(dot(v, v)) or 1.0
    return (v[0] / m, v[1] / m, v[2] / m)


def dist(a, b):
    d = sub(a, b)
    return math.sqrt(dot(d, d))


def slerp(a, b, w):
    """Obrót kierunku a w stronę b ze stałą prędkością kątową (wektory jednostkowe)."""
    angle = math.acos(clamp(dot(a, b), -1.0, 1.0))
    if angle < 1e-4 or angle > 3.13:
        return norm(lerp3(a, b, w))
    ka, kb = math.sin((1.0 - w) * angle), math.sin(w * angle)
    return norm((a[0] * ka + b[0] * kb, a[1] * ka + b[1] * kb, a[2] * ka + b[2] * kb))


def hermite(p0, m0, p1, m1, t):
    """Krzywa Hermite'a: z p0 (prędkość m0) do p1 (prędkość m1)."""
    t2, t3 = t * t, t * t * t
    h00, h10, h01, h11 = 2 * t3 - 3 * t2 + 1, t3 - 2 * t2 + t, -2 * t3 + 3 * t2, t3 - t2
    return tuple(h00 * p0[i] + h10 * m0[i] + h01 * p1[i] + h11 * m1[i] for i in range(3))


def _hash(i, seed):
    x = math.sin(i * 127.1 + seed * 311.7) * 43758.5453
    return (x - math.floor(x)) * 2.0 - 1.0


def wander(t, seed):
    """Gładki szum (-1..1): spokojny, niepowtarzalny ruch dłoni zamiast sumy sinusów."""
    def octave(t, s):
        i = math.floor(t)
        f = t - i
        f = f * f * (3.0 - 2.0 * f)
        a = _hash(i, s)
        return a + (_hash(i + 1, s) - a) * f
    return (octave(t, seed) + .45 * octave(t * 2.3 + 5.1, seed + 7.0)) / 1.45


def smooth_path(pts, sub=3):
    """Zagęść łamaną (punkty 2D albo 3D) krzywą Catmulla-Roma: gładkie pociągnięcia."""
    if len(pts) < 3:
        return list(pts)
    out, n = [], len(pts)
    for i in range(n - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
        for k in range(sub):
            t = k / float(sub)
            t2, t3 = t * t, t * t * t
            out.append(tuple(.5 * (2 * p1[j] + (p2[j] - p0[j]) * t
                                   + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                   + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t3)
                             for j in range(len(p1))))
    out.append(tuple(pts[-1]))
    return out


UP = (0.0, 1.0, 0.0)


class Frame(object):
    """Płaska powierzchnia robocza: środek, „w prawo”, „w górę” i normalna.

    facing – poziomy kierunek od powierzchni do widza; tilt – odchylenie od
    pionu w stopniach (0 = pionowa jak ściana, 90 = leży płasko)."""

    def __init__(self, origin, facing, tilt):
        h = norm((facing[0], 0.0, facing[2]))
        t = math.radians(tilt)
        away = (-h[0], 0.0, -h[2])
        self.o = tuple(origin)
        self.n = norm((h[0] * math.cos(t), math.sin(t), h[2] * math.cos(t)))
        self.r = norm(cross(UP, away))
        self.u = norm(add((0.0, math.cos(t), 0.0), away, math.sin(t)))

    def point(self, u, v, lift=0.0):
        return (self.o[0] + self.r[0] * u + self.u[0] * v + self.n[0] * lift,
                self.o[1] + self.r[1] * u + self.u[1] * v + self.n[1] * lift,
                self.o[2] + self.r[2] * u + self.u[2] * v + self.n[2] * lift)

    def vector(self, r, u, n):
        return norm((self.r[0] * r + self.u[0] * u + self.n[0] * n,
                     self.r[1] * r + self.u[1] * u + self.n[1] * n,
                     self.r[2] * r + self.u[2] * u + self.n[2] * n))


# ---------------------------------------------------------------------------
# Geometria proceduralna (cała scena powstaje w kodzie – bez plików modeli)
# ---------------------------------------------------------------------------
class Shape(object):
    """Zbiera trójkąty jednego materiału; build() tworzy z nich węzeł sceny."""

    def __init__(self):
        self.tris, self.uvs, self.normals = [], [], []

    def tri(self, pts, uvs, normals):
        self.tris.append(pts)
        self.uvs.append(uvs)
        self.normals.append(normals)

    def rect(self, center, a, b, ha, hb, unit=False):
        """Prostokąt o półosiach a*ha, b*hb. UV w metrach (unit=True: 0..1)."""
        n = norm(cross(a, b))
        p, uv = [], []
        for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            p.append(add(add(center, a, sa * ha), b, sb * hb))
            uv.append(((sa + 1) * .5, (sb + 1) * .5) if unit else (sa * ha, sb * hb))
        for i, j, k in ((0, 1, 2), (0, 2, 3)):
            self.tri((p[i], p[j], p[k]), (uv[i], uv[j], uv[k]), (n, n, n))
        return self

    def box(self, center, r, u, n, w, h, d):
        """Prostopadłościan o osiach r, u, n i wymiarach w, h, d."""
        axes = ((r, w * .5), (u, h * .5), (n, d * .5))
        for i in range(3):
            ax, half = axes[i]
            (a, ha), (b, hb) = axes[(i + 1) % 3], axes[(i + 2) % 3]
            for sign in (-1, 1):
                self.rect(add(center, ax, sign * half), a, b, ha, hb)
        return self

    def tube(self, p0, p1, r0, r1, sides=10, caps=True):
        """Walec lub stożek ścięty między dwoma punktami (gładkie normalne)."""
        axis = norm(sub(p1, p0))
        e1 = norm(cross(axis, (1.0, 0.0, 0.0) if abs(axis[0]) < .9 else UP))
        e2 = cross(axis, e1)
        length = dist(p0, p1)
        ring = []
        for k in range(sides + 1):
            a = 2 * math.pi * k / sides
            radial = add((e1[0] * math.cos(a), e1[1] * math.cos(a), e1[2] * math.cos(a)),
                         e2, math.sin(a))
            ring.append((add(p0, radial, r0), add(p1, radial, r1), radial,
                         k / float(sides) * 2 * math.pi * max(r0, r1)))
        for k in range(sides):
            (a0, a1, na, ua), (b0, b1, nb, ub) = ring[k], ring[k + 1]
            self.tri((a0, b0, b1), ((ua, 0.0), (ub, 0.0), (ub, length)), (na, nb, nb))
            self.tri((a0, b1, a1), ((ua, 0.0), (ub, length), (ua, length)), (na, nb, na))
            if caps:
                back = (-axis[0], -axis[1], -axis[2])
                if r0 > 0:
                    self.tri((p0, a0, b0), ((0, 0), (r0, 0), (r0, r0)), (back, back, back))
                if r1 > 0:
                    self.tri((p1, a1, b1), ((0, 0), (r1, 0), (r1, r1)), (axis, axis, axis))
        return self

    def disc(self, center, a, b, ra, rb, segs=28):
        """Elipsa o półosiach a*ra, b*rb."""
        n = norm(cross(a, b))
        rim = []
        for k in range(segs + 1):
            ang = 2 * math.pi * k / segs
            ca, sa = math.cos(ang) * ra, math.sin(ang) * rb
            rim.append((add(add(center, a, ca), b, sa), (ca, sa)))
        for k in range(segs):
            self.tri((center, rim[k][0], rim[k + 1][0]), ((0, 0), rim[k][1], rim[k + 1][1]),
                     (n, n, n))
        return self

    def node(self):
        viz.startLayer(viz.TRIANGLES)
        for i, tri in enumerate(self.tris):
            for k in range(3):
                viz.normal(self.normals[i][k])
                viz.texCoord(self.uvs[i][k])
                viz.vertex(tri[k])
        node = viz.endLayer()
        node.disable(viz.CULL_FACE)
        return node


def ribbon(frame, pts, width, lift):
    """Wstęga wzdłuż łamanej na powierzchni roboczej (jedno pociągnięcie).

    UV: x = 0..1 wzdłuż pociągnięcia, y = 0..1 w poprzek."""
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    total = cum[-1] or 1e-6
    edges = []
    for i, (x, y) in enumerate(pts):
        ax, ay = pts[max(i - 1, 0)]
        bx, by = pts[min(i + 1, len(pts) - 1)]
        tx, ty = bx - ax, by - ay
        m = math.hypot(tx, ty) or 1e-6
        px, py = -ty / m * width * .5, tx / m * width * .5
        edges.append((frame.point(x + px, y + py, lift), frame.point(x - px, y - py, lift),
                      cum[i] / total))
    shape = Shape()
    n = frame.n
    for i in range(len(pts) - 1):
        (l0, r0, f0), (l1, r1, f1) = edges[i], edges[i + 1]
        shape.tri((l0, r0, r1), ((f0, 0.0), (f0, 1.0), (f1, 1.0)), (n, n, n))
        shape.tri((l0, r1, l1), ((f0, 0.0), (f1, 1.0), (f1, 0.0)), (n, n, n))
    return shape.node(), total


def text3d(message, position, scale, color, font=None):
    node = viz.addText3D(message)
    node.alignment(viz.ALIGN_CENTER_CENTER)
    node.setPosition(position)
    node.setScale([scale] * 3)
    node.color(color)
    node.disable(viz.LIGHTING)
    if font:
        try:
            path = os.path.join(FONTS, font)
            node.font((path + ' ; ' if os.path.exists(path) else '') + FONT_FALLBACK)
        except Exception as exc:
            print('CZCIONKA:', exc)
    return node


# ---------------------------------------------------------------------------
# Shadery (GLSL). Scena jest cieniowana per piksel i w całości liczona
# w shaderze – projekt nie potrzebuje plików tekstur ani map cieni:
#  * lampa nad sztalugą świeci stożkiem spod klosza i rzuca miękkie cienie
#    (meble, płótno i narzędzia są opisane prostymi bryłami: prostokąt,
#    elipsa, kapsuła – cień liczy się analitycznie, z półcieniem),
#  * światło odbite od podłogi i ściany, przyciemnienie w narożnikach i pod
#    meblami (ambient occlusion),
#  * księżyc wpada przez okno ostrą plamą ze szprosami,
#  * za oknem: niebo z księżycem, gwiazdami i chmurami, wzgórza, domy
#    z oświetlonymi oknami, latarnia i korona drzewa (z paralaksą),
#  * faktury: deski, tynk, drewno, płótno, pociągnięcia pędzla.
# Obliczenia w przestrzeni liniowej, na końcu łagodne mapowanie tonów.
# ---------------------------------------------------------------------------
WORLD_VERT = """
uniform mat4 osg_ViewMatrixInverse;
varying vec3 vWorldPos;
varying vec3 vWorldNormal;
varying vec3 vObjPos;
varying vec2 vUV;

// Vizard: układ lewoskrętny (Z w przód); OSG: prawoskrętny -> odwracamy Z,
// żeby pozycje w shaderach zgadzały się ze współrzędnymi sceny w Pythonie.
const vec3 FLIP = vec3(1.0, 1.0, -1.0);

void main()
{
    vec4 eye = gl_ModelViewMatrix * gl_Vertex;
    vWorldPos = (osg_ViewMatrixInverse * eye).xyz * FLIP;
    vec3 n = gl_NormalMatrix * gl_Normal;
    vWorldNormal = normalize((osg_ViewMatrixInverse * vec4(n, 0.0)).xyz) * FLIP;
    vObjPos = gl_Vertex.xyz;
    vUV = gl_MultiTexCoord0.xy;
    gl_Position = gl_ProjectionMatrix * eye;
}
"""

# Pyłki kurzu: jeden węzeł, każdy pyłek to czworokąt zwrócony do widza.
# Ruch (powolne opadanie i dryf) liczy shader wierzchołków – bez kosztu w Pythonie.
DUST_VERT = """
uniform mat4 osg_ViewMatrixInverse;
uniform float osg_FrameTime;
varying vec3 vWorldPos;
varying vec3 vWorldNormal;
varying vec3 vObjPos;
varying vec2 vUV;

const vec3 FLIP = vec3(1.0, 1.0, -1.0);

void main()
{
    vec4 s = gl_Color;                      // cztery liczby losowe pyłku
    float t = osg_FrameTime;
    vec3 p = gl_Vertex.xyz;
    float cyc = fract(t * (0.005 + 0.007 * s.x) + s.y);
    p.y += 0.9 * (0.5 - cyc);
    p.x += 0.10 * sin(t * (0.10 + 0.12 * s.z) + s.w * 6.28) + 0.03 * sin(t * 0.53 + s.x * 40.0);
    p.z += 0.10 * cos(t * (0.08 + 0.10 * s.w) + s.z * 6.28) + 0.03 * sin(t * 0.47 + s.y * 40.0);
    vec4 eye = gl_ModelViewMatrix * vec4(p, 1.0);
    vWorldPos = (osg_ViewMatrixInverse * eye).xyz * FLIP;
    // x: zanikanie na początku i końcu cyklu, y: migotanie, z: odległość od oka
    vWorldNormal = vec3(sin(3.14159 * cyc),
                        0.55 + 0.45 * sin(t * (0.6 + 1.8 * s.z) + s.w * 20.0), -eye.z);
    vObjPos = p;
    vUV = gl_MultiTexCoord0.xy;
    float size = 0.0005 + 0.0007 * (-eye.z);
    eye.xy += (vUV - 0.5) * 2.0 * size;
    gl_Position = gl_ProjectionMatrix * eye;
}
"""

# Cienie, przyciemnienie w zakamarkach i stożek lampy: wspólne dla shaderów z kodu
# (COMMON_FRAG) i dla modeli z plików (ROOM_EFFECT), żeby światło było wszędzie to samo.
SHADOW_FUNCS = """
// ---- Cienie analityczne. P – cieniowany punkt, D – wektor od P do światła,
// R – promień źródła światła (im większy i im dalej przesłona, tym szerszy półcień).
// Wynik: 1 = pełne światło, 0 = pełny cień.
float rectShadow(vec3 P, vec3 D, vec3 C, vec3 A, vec3 B, vec2 hs, float R)
{
    vec3 n = cross(A, B);
    float den = dot(D, n);
    if (abs(den) < 1e-5) return 1.0;
    float s = dot(C - P, n) / den;
    if (s <= 0.002 || s >= 1.0) return 1.0;
    vec3 h = P + D * s - C;
    vec2 q = hs - abs(vec2(dot(h, A), dot(h, B)));
    float w = R * s + 0.003;
    return 1.0 - smoothstep(-w, w, min(q.x, q.y));
}

float ellShadow(vec3 P, vec3 D, vec3 C, vec3 A, vec3 B, vec2 rad, float R)
{
    vec3 n = cross(A, B);
    float den = dot(D, n);
    if (abs(den) < 1e-5) return 1.0;
    float s = dot(C - P, n) / den;
    if (s <= 0.002 || s >= 1.0) return 1.0;
    vec3 h = P + D * s - C;
    float q = (1.0 - length(vec2(dot(h, A), dot(h, B)) / rad)) * min(rad.x, rad.y);
    float w = R * s + 0.003;
    return 1.0 - smoothstep(-w, w, q);
}

float capShadow(vec3 P, vec3 D, vec3 A, vec3 B, float r, float R)
{
    // najmniejsza odległość między odcinkiem P..P+D a osią kapsuły A..B
    vec3 v = B - A;
    vec3 w0 = P - A;
    float a = dot(D, D);
    float b = dot(D, v);
    float c = dot(v, v);
    float d = dot(D, w0);
    float e = dot(v, w0);
    float s = clamp((b * e - c * d) / max(a * c - b * b, 1e-7), 0.0, 1.0);
    float t = clamp((b * s + e) / c, 0.0, 1.0);
    s = clamp((b * t - d) / a, 0.0, 1.0);
    if (s <= 0.0005 || s >= 1.0) return 1.0;
    float dist = length(w0 + D * s - v * t);
    float w = R * s + 0.0015;
    // cienki przedmiot daleko od powierzchni nie zasłania całego źródła światła
    float k = clamp(r / w, 0.0, 1.0);
    return 1.0 - k * (1.0 - smoothstep(r - w, r + w, dist));
}

float sphereOcc(vec3 P, vec3 N, vec4 sph)
{
    vec3 r = sph.xyz - P;
    float l2 = dot(r, r);
    return max(dot(N, r), 0.0) * sph.w * sph.w / (l2 * sqrt(l2) + 1e-5);
}

float occluders(vec3 P, vec3 D, float R)
{
    float lit = 1.0;
@OCCLUDERS@
    return lit;
}

// Przyciemnienie światła rozproszonego pod meblami i wokół przedmiotów.
float contactAO(vec3 P, vec3 N)
{
    float occ = 0.0;
@SPHERES@
    return 1.0 - min(occ, 0.75);
}

// Narożniki pokoju: ściana, podłoga i sufit zasłaniają sobie nawzajem światło rozproszone.
float roomAO(vec3 P, vec3 N)
{
    vec3 d = max(min(P - vec3(@ROOM_LO@), vec3(@ROOM_HI@) - P), vec3(0.0));
    vec3 o = (vec3(1.0) - abs(N)) * exp(-d * 6.0);
    return 1.0 - 0.42 * min(o.x + o.y + o.z, 1.0);
}

// Klosz przepuszcza pełne światło tylko w dół; `down` = składowa pionowa
// kierunku od punktu do żarówki.
float lampCone(float down)
{
    return smoothstep(@CONE0@, @CONE1@, down);
}

vec3 softLight(vec3 P, vec3 N, vec3 pos, vec3 col, float fall)
{
    vec3 L = pos - P;
    float d2 = dot(L, L);
    L *= inversesqrt(d2);
    return col * (dot(N, L) * 0.5 + 0.5) / (1.0 + fall * d2);
}
"""

COMMON_FRAG = """
uniform mat4 osg_ViewMatrixInverse;
uniform float osg_FrameTime;
uniform vec3 lampPos;
uniform vec3 lampColor;
uniform vec3 skyColor;
uniform vec3 groundColor;
uniform vec3 moonDir;
uniform vec3 moonColor;
uniform vec4 glow;           // światło robocze czterech miejsc
uniform float exposure;
uniform vec3 toolA0;         // narzędzia jako kapsuły (czubek, koniec trzonka) – do cieni
uniform vec3 toolB0;
uniform vec3 toolA1;
uniform vec3 toolB1;
uniform vec3 toolA2;
uniform vec3 toolB2;
uniform vec3 toolA3;
uniform vec3 toolB3;
varying vec3 vWorldPos;
varying vec3 vWorldNormal;
varying vec3 vObjPos;
varying vec2 vUV;

const vec3 FLIP = vec3(1.0, 1.0, -1.0);
const vec3 WL0 = vec3(@WL0@);
const vec3 WL1 = vec3(@WL1@);
const vec3 WL2 = vec3(@WL2@);
const vec3 WL3 = vec3(@WL3@);
const vec3 WORK = vec3(1.0, 0.80, 0.56);
const vec3 WIN_C = vec3(@WIN_C@);
const vec3 BOUNCE_P0 = vec3(@BP0@);
const vec3 BOUNCE_C0 = vec3(@BC0@);
const vec3 BOUNCE_P1 = vec3(@BP1@);
const vec3 BOUNCE_C1 = vec3(@BC1@);

float gLampVis;              // ile światła lampy dociera do punktu (ustawia lighting())

float hash(vec2 p)
{
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float vnoise(vec2 p)
{
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
               mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

float fbm(vec2 p)
{
    float a = 0.5;
    float s = 0.0;
    for (int i = 0; i < 4; i++) {
        s += a * vnoise(p);
        p = p * 2.03 + 17.0;
        a *= 0.5;
    }
    return s;
}

vec3 toLinear(vec3 c)
{
    return pow(c, vec3(2.2));
}

vec3 camPos()
{
    return (osg_ViewMatrixInverse * vec4(0.0, 0.0, 0.0, 1.0)).xyz * FLIP;
}

@SHADOW_FUNCS@
// Czy promień z punktu P w kierunku dir przechodzi przez okno w lewej ścianie
// (ze szprosami)? e0, e1 – miękkość krawędzi (stała i rosnąca z odległością).
float windowMask(vec3 P, vec3 dir, float e0, float e1)
{
    if (dir.x > -0.001) return 0.0;
    float t = (@WIN_X@ - P.x) / dir.x;
    if (t < 0.0) return 0.0;
    vec3 h = P + dir * t;
    float e = e0 + e1 * t;
    float inside = smoothstep(@WZ0@ - e, @WZ0@ + e, h.z) * (1.0 - smoothstep(@WZ1@ - e, @WZ1@ + e, h.z))
                 * smoothstep(@WY0@ - e, @WY0@ + e, h.y) * (1.0 - smoothstep(@WY1@ - e, @WY1@ + e, h.y));
@WIN_BARS@
    return inside * bars;
}

vec3 pointLight(vec3 P, vec3 N, vec3 pos, vec3 col, float fall)
{
    vec3 L = pos - P;
    float d2 = dot(L, L);
    L *= inversesqrt(d2);
    return col * max(dot(N, L) * 0.85 + 0.15, 0.0) / (1.0 + fall * d2);
}

vec3 lighting(vec3 P, vec3 N)
{
    // światło rozproszone i odbite (bez cieni, za to z przyciemnieniem w zakamarkach)
    vec3 ind = mix(groundColor, skyColor, N.y * 0.5 + 0.5);
    vec3 L = lampPos - P;
    float d2 = dot(L, L);
    vec3 Ln = L * inversesqrt(d2);
    float att = 1.0 / (1.0 + @LAMP_FALL@ * d2);
    float cone = lampCone(Ln.y);
    // klosz: świeci słabo i ciepło we wszystkie strony
    ind += lampColor * vec3(1.0, 0.56, 0.27) * @SHADE_T@ * att * (dot(N, Ln) * 0.5 + 0.5) * (1.0 - 0.6 * cone);
    // pierwsze odbicie: jasna plama na podłodze pod lampą i ściana za sztalugą
    ind += softLight(P, N, BOUNCE_P0, lampColor * BOUNCE_C0, 0.9);
    ind += softLight(P, N, BOUNCE_P1, lampColor * BOUNCE_C1, 0.9);
    // chłodna poświata nieba wpadająca przez okno
    vec3 W = WIN_C - P;
    float w2 = dot(W, W);
    W *= inversesqrt(w2);
    ind += vec3(0.030, 0.045, 0.080) * max(dot(N, W), 0.0) * max(-W.x, 0.0) / (0.5 + w2);
    ind += pointLight(P, N, WL0, WORK * glow.x, 9.0);
    ind += pointLight(P, N, WL1, WORK * glow.y, 9.0);
    ind += pointLight(P, N, WL2, WORK * glow.z, 9.0);
    ind += pointLight(P, N, WL3, WORK * glow.w, 9.0);
    vec3 c = ind * roomAO(P, N) * contactAO(P, N);

    // lampa: światło bezpośrednie z cieniem
    float ndl = max(dot(N, Ln), 0.0);
    gLampVis = cone;
    if (cone * ndl > 0.002) gLampVis = cone * occluders(P, L, @LAMP_R@);
    c += lampColor * (att * ndl * gLampVis);

    // księżyc przez okno
    float ndm = max(dot(N, moonDir), 0.0);
    if (ndm > 0.0) {
        float w = windowMask(P, moonDir, 0.005, 0.008);
        if (w > 0.002) c += moonColor * (ndm * w * occluders(P, moonDir * 9.0, 0.07));
    }
    return c;
}

vec3 lampGloss(vec3 P, vec3 N, vec3 V, float power)
{
    vec3 L = lampPos - P;
    float d2 = dot(L, L);
    vec3 H = normalize(L * inversesqrt(d2) + V);
    return lampColor * (pow(max(dot(N, H), 0.0), power) * gLampVis / (1.0 + @LAMP_FALL@ * d2));
}

vec3 tonemap(vec3 c)
{
    c = vec3(1.0) - exp(-c * exposure);
    c = pow(c, vec3(0.4545));
    // drobny szum: ciemne przejścia tonalne nie układają się w pasy
    return c + (hash(gl_FragCoord.xy) - 0.5) / 255.0;
}
"""

# Lampa dla modeli z plików (vizfx). Mapa cieni Vizarda nie działa dla tak szerokiego
# reflektora, więc modele dostają tę samą lampę, cienie i mapowanie tonów co obiekty
# z kodu. Mnożnik PI: vizfx dzieli światło rozproszone przez PI.
ROOM_EFFECT = """
Effect "StudioLamp" {

    Type StudioLamp

    Float studioLamp { value 1 1 1 }
    Float toolA0 { value 0 -9 0 }
    Float toolB0 { value 0 -9 0.01 }
    Float toolA1 { value 0 -9 0 }
    Float toolB1 { value 0 -9 0.01 }
    Float toolA2 { value 0 -9 0 }
    Float toolB2 { value 0 -9 0.01 }
    Float toolA3 { value 0 -9 0 }
    Float toolB3 { value 0 -9 0.01 }

    Shader {

        RequireMode Lighting

        BEGIN VertexHeader
        varying vec3 studioLampDir;
        varying vec3 studioNormal;
        varying vec3 studioView;
        END

        BEGIN PostTransform
        vec3 toLamp = vec3(@LAMP_POS@) * vec3(1.0, 1.0, -1.0) - (viz_ViewMatrixInverse * eyeVertex).xyz;
        studioLampDir = (vec4(toLamp, 0.0) * viz_ViewMatrixInverse).xyz;
        vizfx_LightingSpace(studioLampDir);
        studioNormal = (viz_ViewMatrixInverse * vec4(eyeNormal, 0.0)).xyz * vec3(1.0, 1.0, -1.0);
        studioView = (viz_ViewMatrixInverse * vec4(-eyeVertex.xyz, 0.0)).xyz * vec3(1.0, 1.0, -1.0);
        END

        BEGIN FragmentHeader
        varying vec3 studioLampDir;
        varying vec3 studioNormal;
        varying vec3 studioView;
@SHADOW_FUNCS@
        END

        BEGIN Lighting
        vec3 P = vizfx_WorldPos * vec3(1.0, 1.0, -1.0);
        vec3 N = normalize(studioNormal);
        if (dot(N, studioView) < 0.0) N = -N;
        vec3 L = vec3(@LAMP_POS@) - P;
        float d2 = dot(L, L);
        vec3 Ln = L * inversesqrt(d2);
        float att = 3.14159 / (1.0 + @LAMP_FALL@ * d2);
        float cone = lampCone(Ln.y);
        float ao = roomAO(P, N) * contactAO(P, N);
        light.direction = normalize(studioLampDir);
        light.color = studioLamp;
        light.attenuation = att * cone;
        if (dot(light.direction, m.normal) > 0.0 && cone > 0.002) light.attenuation *= occluders(P, L, @LAMP_R@);
        vizfx_AddLight(light);
        // światło rozproszone: poświata lampionu, odbicia od podłogi i ściany, niebo
        vec3 ind = mix(vec3(@GROUND_C@), vec3(@SKY_C@), N.y * 0.5 + 0.5);
        ind += studioLamp * vec3(1.0, 0.56, 0.27) * @SHADE_T@ * (att / 3.14159)
             * (dot(N, Ln) * 0.5 + 0.5) * (1.0 - 0.6 * cone);
        ind += softLight(P, N, vec3(@BP0@), studioLamp * vec3(@BC0@), 0.9);
        ind += softLight(P, N, vec3(@BP1@), studioLamp * vec3(@BC1@), 0.9);
        #ifdef VIZFX_LIGHTING_MODEL_PBR
        g.diffuse += g.pbrDiffuseColor * ind * ao;
        #else
        g.diffuse += ind * ao;
        #endif
        END

        BEGIN FinalColor
        gl_FragColor.rgb = vec3(1.0) - exp(-gl_FragColor.rgb * @EXPOSURE@);
        END
    }
}
"""

# Widok za oknem. Liczony z kierunku spojrzenia, więc ma paralaksę: bliskie
# drzewo, domy i latarnia przesuwają się względem nieba, gdy ruszasz głową.
OUTSIDE_FRAG = """
const float GROUND = @GROUND@;
const vec3 STREET_LAMP = vec3(@WIN_X@ - 34.0, @GROUND@ + 5.2, 25.0);

float starField(vec2 sp, float scale, float density, float t)
{
    vec2 g = sp * scale;
    vec2 cell = floor(g);
    float h = hash(cell);
    if (h > density) return 0.0;
    vec2 o = vec2(hash(cell + 3.1), hash(cell + 7.7)) * 0.7 + 0.15;
    float mag = pow(hash(cell + 11.3), 5.0);            // dużo słabych gwiazd, kilka jasnych
    float tw = 0.80 + 0.20 * sin(t * (1.5 + 4.0 * hash(cell + 5.5)) + h * 90.0);
    float r = 0.06 + 0.09 * mag;
    return (0.16 + 0.84 * mag) * tw * smoothstep(r, 0.0, length(fract(g) - o));
}

float sedge(float v, float e)
{
    return clamp(v / e + 0.5, 0.0, 1.0);
}

// Rząd domów w odległości `dist` od okna: dachy dwuspadowe, kominy, okna.
vec4 houseRow(vec3 ro, vec3 rd, float dist, float seed)
{
    float tt = -dist / rd.x;
    vec3 h = ro + rd * tt;
    float e = 0.0016 * tt;
    float cw = 12.0;
    float zz = h.z + seed * 37.0;
    float id = floor(zz / cw);
    float r1 = hash(vec2(id, seed));
    float r2 = hash(vec2(id + 0.37, seed + 1.3));
    float r3 = hash(vec2(id + 0.71, seed + 2.9));
    if (r3 < 0.20) return vec4(0.0);
    float zl = zz - (id + 0.5) * cw - (r1 - 0.5) * 3.0;
    float hw = 2.9 + 2.4 * r2;
    float wallTop = GROUND + 3.1 + 2.6 * r1;
    float roofH = hw * (0.45 + 0.35 * r3);
    float ax = abs(zl);
    float top = wallTop + roofH * clamp(1.0 - ax / (hw + 0.3), 0.0, 1.0);
    float body = sedge(hw + 0.3 - ax, e) * sedge(top - h.y, e);
    float chz = hw * (0.30 + 0.30 * r2) * (r1 > 0.5 ? 1.0 : -1.0);
    float chim = sedge(0.28 - abs(zl - chz), e) * sedge(wallTop + roofH * 0.8 + 0.7 - h.y, e);
    float a = max(body, chim);
    if (a < 0.003) return vec4(0.0);
    vec3 col = mix(vec3(0.007, 0.009, 0.014), vec3(0.013, 0.017, 0.026), sedge(h.y - wallTop, e));
    if (h.y < wallTop - 0.25 && ax < hw - 0.25) {
        vec2 w = vec2((zl + hw) / 1.9, (h.y - GROUND) / 2.7);
        vec2 wc = floor(w);
        vec2 wf = fract(w);
        float ew = e / 1.9;
        float pane = sedge(0.21 - abs(wf.x - 0.5), ew) * sedge(0.22 - abs(wf.y - 0.60), ew);
        float on = step(0.64, hash(wc + vec2(id * 7.0, seed * 3.0)));
        float warm = hash(wc + vec2(id * 3.0 + 5.0, seed));
        vec3 lightc = mix(vec3(1.0, 0.52, 0.18), vec3(1.0, 0.80, 0.50), warm) * (0.30 + 0.45 * warm);
        lightc *= 0.70 + 0.30 * wf.y;
        col = mix(col, mix(vec3(0.014, 0.018, 0.028), lightc, on), pane);
        // poświata wokół oświetlonego okna
        col += lightc * on * 0.10 * exp(-length(wf - vec2(0.5, 0.6)) * 5.0);
    }
    return vec4(col, a);
}

float treeMask(vec3 ro, vec3 rd, float t, out float rim)
{
    float tt = -4.4 / rd.x;
    vec3 h = ro + rd * tt;
    vec2 p = vec2(h.z, h.y);
    float hgt = clamp((p.y - GROUND) / 6.0, 0.0, 1.5);
    // wiatr: gałęzie kołyszą się powoli, listki lekko drżą
    p.x += hgt * (0.040 * sin(t * 0.55 + p.y * 0.9) + 0.018 * sin(t * 0.93 + p.x * 1.7));
    p.y += hgt * 0.010 * sin(t * 0.71 + p.x * 2.3);
    vec2 q = (p - vec2(@TREE@)) / vec2(2.5, 3.0);
    float rad = length(q);
    vec2 dir = q / max(rad, 0.001);
    // korona: nieregularny obrys, na brzegu rozpada się na kępy i pojedyncze liście
    float body = clamp((1.0 - rad - (fbm(dir * 1.7 + 3.0) - 0.5) * 0.60) * 3.0, 0.0, 1.0);
    vec2 flutter = vec2(sin(t * 1.3 + p.y * 5.0), cos(t * 1.1 + p.x * 5.0)) * 0.012;
    float leaves = (vnoise(p * 8.0 + 20.0) - 0.5) * 0.9 + (vnoise((p + flutter) * 24.0) - 0.5) * 0.8;
    float m = smoothstep(0.44, 0.56, body * 1.5 - 0.22 + leaves * (1.0 - 0.55 * body) * smoothstep(0.0, 0.22, body));
    // cienkie gałązki wystające poza liście
    float a = atan(q.y, q.x) / 6.2832 * 18.0 + (vnoise(vec2(rad * 2.6, 4.0)) - 0.5) * 1.6;
    float twig = abs(fract(a) - 0.5) * 0.9 * rad;
    float has = step(0.45, hash(vec2(floor(a), 9.0)));
    float reach = 1.0 - (fbm(dir * 1.7 + 3.0) - 0.5) * 0.60 + 0.03 + 0.09 * hash(vec2(floor(a), 2.0));
    m = max(m, has * smoothstep(0.0075, 0.0035, twig) * smoothstep(reach, reach - 0.06, rad) * step(0.3, rad));
    rim = (1.0 - body) * (0.4 + 0.6 * vnoise(p * 13.0 + 40.0));
    return m;
}

vec3 outside(vec3 ro, vec3 rd)
{
    float t = osg_FrameTime;
    rd = normalize(vec3(min(rd.x, -0.02), rd.y, rd.z));
    float mdot = dot(rd, moonDir);
    float mu = max(mdot, 0.0);
    float el = max(rd.y, 0.0);
    vec3 haze = vec3(0.034, 0.044, 0.068);

    // niebo: ciemny zenit, jaśniejszy horyzont, łuna miasteczka, poświata księżyca
    vec3 col = mix(vec3(0.046, 0.060, 0.096), vec3(0.009, 0.014, 0.036), 1.0 - exp(-el * 4.5));
    col += vec3(0.050, 0.034, 0.020) * exp(-el * 13.0);
    col += vec3(0.060, 0.076, 0.110) * pow(mu, 50.0);

    // gwiazdy (lekko migoczą)
    vec2 sp = vec2(atan(rd.z, -rd.x), asin(clamp(rd.y, -1.0, 1.0)));
    float st = starField(sp, 52.0, 0.34, t) + 0.6 * starField(sp + 3.7, 95.0, 0.22, t);
    vec3 starCol = mix(vec3(0.75, 0.85, 1.0), vec3(1.0, 0.90, 0.75), hash(floor(sp * 52.0) + 2.0));
    float starVis = smoothstep(0.02, 0.22, rd.y) * (1.0 - 0.85 * pow(mu, 30.0));

    // księżyc: tarcza z morzami, tuż przed pełnią
    vec3 m1 = normalize(cross(moonDir, vec3(0.0, 1.0, 0.0)));
    vec3 m2 = cross(m1, moonDir);
    vec2 q = vec2(dot(rd, m1), dot(rd, m2)) / @MOON_R@;
    float qr = length(q);
    vec3 moon = vec3(0.0);
    if (qr < 1.0 && mdot > 0.0) {
        vec3 n = vec3(q, sqrt(1.0 - qr * qr));
        float lit = smoothstep(-0.10, 0.25, dot(n, normalize(vec3(0.50, 0.22, 0.84))));
        float maria = smoothstep(0.38, 0.62, fbm(q * 2.4 + 7.3));
        float tex = mix(0.50, 1.0, maria) * (0.90 + 0.10 * vnoise(q * 13.0));
        moon = vec3(1.0, 0.95, 0.84) * 1.5 * tex * (0.72 + 0.28 * n.z) * lit * smoothstep(1.0, 0.93, qr);
    }
    float ang = sqrt(max(2.0 * (1.0 - mdot), 0.0));
    moon += vec3(0.80, 0.86, 1.0) * (0.20 * exp(-ang * 30.0) + 0.045 * exp(-ang * 7.0));

    // wysokie chmury, powoli płynące; przy księżycu jaśnieją
    vec2 cuv = vec2(rd.z, -rd.x) / max(rd.y + 0.18, 0.03);
    float cl = fbm(cuv * vec2(0.55, 0.90) + vec2(t * 0.006, t * 0.002) + 5.0);
    cl = smoothstep(0.50, 0.82, cl + 0.12 * fbm(cuv * 2.3 - t * 0.004)) * smoothstep(-0.02, 0.10, rd.y);
    vec3 cloudCol = vec3(0.030, 0.038, 0.056) + vec3(0.20, 0.23, 0.28) * pow(mu, 36.0) * (1.0 - 0.55 * cl);
    col += st * starCol * starVis * (1.0 - cl) * 0.7;
    col += moon * (1.0 - 0.8 * cl);
    col = mix(col, cloudCol, cl * 0.82);

    // dwa pasma wzgórz: dalekie we mgle, bliższe z linią lasu
    float az = sp.x;
    float te = rd.y / max(length(rd.xz), 0.001);
    float ridge = 0.060 + 0.070 * (fbm(vec2(az * 2.1 + 4.0, 1.7)) - 0.5);
    col = mix(col, mix(vec3(0.016, 0.022, 0.036), haze, 0.35), smoothstep(ridge + 0.0015, ridge - 0.0015, te));
    ridge = 0.022 + 0.060 * (fbm(vec2(az * 3.7 + 9.0, 5.3)) - 0.5)
          + 0.006 * vnoise(vec2(az * 150.0, 2.0)) + 0.003 * vnoise(vec2(az * 410.0, 7.0));
    col = mix(col, vec3(0.009, 0.013, 0.020), smoothstep(ridge + 0.0015, ridge - 0.0015, te));
    // mgła w dolinie
    col = mix(col, haze, 0.55 * exp(-abs(te - 0.004) * 55.0) * (0.5 + 0.5 * fbm(vec2(az * 5.0 + t * 0.004, 3.0))));

    // ziemia (widać ją, gdy podejdziesz do okna) z plamą światła latarni
    float tg = 1e5;
    if (rd.y < -0.0001) {
        tg = (GROUND - ro.y) / rd.y;
        vec3 g = ro + rd * tg;
        vec3 gc = vec3(0.010, 0.014, 0.014) * (0.7 + 0.6 * fbm(g.zx * 0.35));
        gc += vec3(0.20, 0.11, 0.04) * exp(-length(g.xz - STREET_LAMP.xz) * 0.28);
        col = mix(gc, vec3(0.012, 0.017, 0.026), 1.0 - exp(-tg / 120.0));
    }

    // domy z oświetlonymi oknami
    vec4 hs;
    if (-120.0 / rd.x < tg) {
        hs = houseRow(ro, rd, 120.0, 2.0);
        col = mix(col, mix(hs.rgb, haze, 0.45), hs.a);
    }
    if (-58.0 / rd.x < tg) {
        hs = houseRow(ro, rd, 58.0, 1.0);
        col = mix(col, mix(hs.rgb, haze, 0.16), hs.a);
    }

    // latarnia uliczna: słup, lampa i poświata
    float ts = (STREET_LAMP.x - ro.x) / rd.x;
    if (ts < tg) {
        vec3 h = ro + rd * ts;
        float pole = sedge(0.07 - abs(h.z - STREET_LAMP.z), 0.0016 * ts) * step(h.y, STREET_LAMP.y);
        col = mix(col, vec3(0.006, 0.007, 0.010), pole);
    }
    vec3 dl = STREET_LAMP - ro;
    float sa = sqrt(max(2.0 * (1.0 - dot(rd, normalize(dl))), 0.0));
    col += vec3(1.0, 0.62, 0.24) * (1.3 * exp(-sa * 900.0) + 0.10 * exp(-sa * 90.0) + 0.018 * exp(-sa * 14.0));

    // korona drzewa tuż za oknem
    float rim;
    float tm = treeMask(ro, rd, t, rim);
    col = mix(col, vec3(0.005, 0.008, 0.008) + vec3(0.014, 0.024, 0.022) * rim, tm);
    return col * @OUT_GAIN@;
}
"""

# Widok za oknem ze zdjęcia: panorama równoprostokątna (equirectangular)
# i tarcza księżyca na wierzchu (zgodna z kierunkiem światła księżyca).
# Filtr "malarski" dla zdjęcia (sampler `pano`). Ten sam kod uruchamia
# tools/paint_panorama.py, który raz zapisuje przemalowane zdjęcie do pliku –
# wtedy w doświadczeniu (PAINT = False) okno tylko odczytuje gotowy obraz.
PAINT_FRAG = """
uniform sampler2D pano;

// Filtr Kuwahary: średnia z tego z czterech sąsiednich kwadratów, który ma
// najmniej zróżnicowane barwy – krawędzie zostają, drobne szczegóły zlewają
// się w płaskie plamy jak pociągnięcia pędzla.
vec3 paintSample(vec2 uv)
{
    vec2 px = vec2(1.0 / 8192.0, 1.0 / 4096.0) * @PAINT_STEP@;
    vec3 m0 = vec3(0.0), m1 = vec3(0.0), m2 = vec3(0.0), m3 = vec3(0.0);
    vec3 s0 = vec3(0.0), s1 = vec3(0.0), s2 = vec3(0.0), s3 = vec3(0.0);
    vec3 c;
    for (int j = 0; j <= @PAINT_R@; j++) {
        for (int i = 0; i <= @PAINT_R@; i++) {
            vec2 o = vec2(float(i), float(j)) * px;
            c = texture2D(pano, uv + vec2(-o.x, -o.y), 1.5).rgb; m0 += c; s0 += c * c;
            c = texture2D(pano, uv + vec2( o.x, -o.y), 1.5).rgb; m1 += c; s1 += c * c;
            c = texture2D(pano, uv + vec2(-o.x,  o.y), 1.5).rgb; m2 += c; s2 += c * c;
            c = texture2D(pano, uv + vec2( o.x,  o.y), 1.5).rgb; m3 += c; s3 += c * c;
        }
    }
    float n = float((@PAINT_R@ + 1) * (@PAINT_R@ + 1));
    m0 /= n; m1 /= n; m2 /= n; m3 /= n;
    vec3 w = vec3(1.0);
    float v0 = dot(s0 / n - m0 * m0, w), v1 = dot(s1 / n - m1 * m1, w);
    float v2 = dot(s2 / n - m2 * m2, w), v3 = dot(s3 / n - m3 * m3, w);
    vec3 best = m0; float vb = v0;
    if (v1 < vb) { best = m1; vb = v1; }
    if (v2 < vb) { best = m2; vb = v2; }
    if (v3 < vb) { best = m3; }
    return best;
}

vec3 paintPano(vec2 uv)
{
    vec3 col = paintSample(uv);
    // mniej odcieni: jasność w kilku miękkich progach, barwa zostaje
    float l = max(dot(col, vec3(0.299, 0.587, 0.114)), 1e-4);
    float b = l * @PAINT_BANDS@;
    float q = (floor(b) + smoothstep(0.2, 0.8, fract(b))) / @PAINT_BANDS@;
    col *= q / l;
    // ślady pędzla: krótkie, ukośne smugi i lekki splot płótna
    vec2 g = uv * vec2(8192.0, 4096.0);
    // kierunek pociągnięć zmienia się płynnie z miejsca na miejsce
    float a = 6.2832 * vnoise(g * 0.004 + 3.0);
    vec2 sd = vec2(g.x * cos(a) + g.y * sin(a), -g.x * sin(a) + g.y * cos(a));
    float stroke = vnoise(sd * vec2(0.035, 0.11)) - 0.5;
    stroke += 0.5 * (vnoise(sd * vec2(0.08, 0.25) + 13.0) - 0.5);
    float weave = 0.5 * (sin(g.x * 1.3) * sin(g.y * 1.3)) * 0.04;
    return col * (1.0 + @PAINT_STROKES@ * stroke + weave);
}
"""

PANO_FRAG = """
vec3 outside(vec3 ro, vec3 rd)
{
    rd = normalize(vec3(min(rd.x, -0.02), rd.y, rd.z));
    float u = atan(rd.z, -rd.x) * 0.159155 + @PANO_U@;
    float v = 0.5 + asin(clamp(rd.y, -1.0, 1.0)) * 0.318310;
    vec3 col = toLinear(@PANO_READ@);
    // noc: ciemniej, cienie mniej nasycone i chłodniejsze; jasne światła zachowują barwę
    float lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
    float keep = mix(@PANO_SAT@, 1.0, smoothstep(0.35, 0.9, lum));
    float sky = smoothstep(0.04, 0.12, lum) * smoothstep(0.0, 0.08, rd.y);   // księżyc tylko na tle nieba, nie przed drzewem
    col = mix(vec3(lum) * vec3(0.80, 0.90, 1.15), col, keep) * @PANO_GAIN@;
    float mdot = dot(rd, moonDir);
    vec3 m1 = normalize(cross(moonDir, vec3(0.0, 1.0, 0.0)));
    vec3 m2 = cross(m1, moonDir);
    vec2 q = vec2(dot(rd, m1), dot(rd, m2)) / @MOON_R@;
    float qr = length(q);
    if (qr < 1.0 && mdot > 0.0) {
        vec3 n = vec3(q, sqrt(1.0 - qr * qr));
        float lit = smoothstep(-0.10, 0.25, dot(n, normalize(vec3(0.50, 0.22, 0.84))));
        float maria = smoothstep(0.38, 0.62, fbm(q * 2.4 + 7.3));
        float tx = mix(0.50, 1.0, maria) * (0.90 + 0.10 * vnoise(q * 13.0));
        col = mix(col, vec3(1.0, 0.95, 0.84) * 1.5 * tx * (0.72 + 0.28 * n.z) * lit, smoothstep(1.0, 0.93, qr) * sky);
    }
    float ang = sqrt(max(2.0 * (1.0 - mdot), 0.0));
    col += vec3(0.80, 0.86, 1.0) * (0.12 * exp(-ang * 30.0) + 0.03 * exp(-ang * 7.0)) * (0.3 + 0.7 * sky);
    return col;
}
"""

SURFACE_FRAG = """
uniform float matId;         // 0 gładki, 1 deski podłogi, 2 tynk, 3 drewno, 4 płótno/papier, 5 okno, 6 klosz
uniform vec3 tint;
uniform float emit;
uniform float gloss;

void main()
{
    vec3 N = normalize(vWorldNormal);
    vec3 V = normalize(camPos() - vWorldPos);
    if (dot(N, V) < 0.0) N = -N;
    vec3 albedo = toLinear(tint);
    float shine = gloss;
    float varnish = 0.0;
    if (matId > 5.5) {
        // klosz lampy: świeci własnym, ciepłym światłem (jaśniej u dołu, przy żarówce)
        float low = 1.0 - smoothstep(@LAMP_Y@ - 0.04, @LAMP_Y@ + 0.16, vWorldPos.y);
        gl_FragColor = vec4(tonemap(albedo * emit * (0.35 + 0.65 * low)), 1.0);
        return;
    }
    if (matId > 4.5) {
        // szyba: widok na zewnątrz + słabe odbicie oświetlonego wnętrza i lampy
        vec3 rd = -V;
        vec3 col = outside(vWorldPos, rd);
        vec3 R = vec3(-rd.x, rd.y, rd.z);
        float F = 0.04 + 0.96 * pow(1.0 - abs(rd.x), 5.0);
        float la = max(dot(R, normalize(lampPos - vWorldPos)), 0.0);
        vec3 refl = vec3(0.16, 0.11, 0.065) * (0.6 + 0.4 * R.y)
                  + lampColor * (pow(la, 900.0) * 6.0 + pow(la, 40.0) * 0.06);
        gl_FragColor = vec4(tonemap(col * (1.0 - F) + refl * F), 1.0);
        return;
    }
    if (matId > 3.5) {
        albedo *= 0.93 + 0.10 * vnoise(vUV * 210.0) + 0.04 * vnoise(vUV * 31.0);
    } else if (matId > 2.5) {
        float grain = fbm(vec2(vUV.x * 5.0, vUV.y * 70.0));
        albedo *= 0.72 + 0.56 * grain;
    } else if (matId > 1.5) {
        albedo *= 0.84 + 0.22 * fbm(vUV * 2.6) + 0.06 * vnoise(vUV * 40.0);
    } else if (matId > 0.5) {
        vec2 p = vWorldPos.xz;
        float row = floor(p.x / 0.14);
        float along = p.y + hash(vec2(row, 3.0)) * 2.0;
        float plank = floor(along / 1.9);
        float tone = hash(vec2(row, plank));
        float grain = fbm(vec2(p.x * 60.0, along * 2.4 + tone * 9.0));
        albedo *= 0.70 + 0.38 * tone + 0.26 * (grain - 0.5);
        float fx = abs(fract(p.x / 0.14) - 0.5);
        float fy = abs(fract(along / 1.9) - 0.5);
        float seam = 0.55 * smoothstep(0.465, 0.5, fx) + 0.45 * smoothstep(0.497, 0.5, fy);
        albedo *= 1.0 - seam;
        shine = 0.10 + 0.10 * tone;
        varnish = (1.0 - seam) * (0.7 + 0.3 * grain);
        // dywan pod krzesłem uczestnika: owal z jaśniejszym środkiem i obwódką
        vec2 q = (p - vec2(0.0, 0.35)) / vec2(1.25, 0.95);
        float rr = length(q);
        if (rr < 1.0) {
            float weave = 0.90 + 0.14 * vnoise(p * 160.0) + 0.08 * vnoise(p * 9.0);
            vec3 rug = mix(vec3(0.20, 0.045, 0.040), vec3(0.14, 0.030, 0.030), smoothstep(0.74, 0.78, rr));
            rug = mix(rug, vec3(0.30, 0.17, 0.09), smoothstep(0.86, 0.88, rr) * (1.0 - smoothstep(0.92, 0.94, rr)));
            float edge = smoothstep(0.985, 1.0, rr);
            albedo = mix(rug * weave, albedo, edge);
            shine *= edge;
            varnish *= edge;
        }
    }
    vec3 c = albedo * lighting(vWorldPos, N);
    if (shine > 0.0) c += shine * lampGloss(vWorldPos, N, V, 48.0);
    if (varnish > 0.0) {
        // lakier na deskach: pod płaskim kątem odbija okno i jasną ścianę
        vec3 R = reflect(-V, N);
        float F = 0.02 + 0.55 * pow(1.0 - max(dot(N, V), 0.0), 4.0);
        c += varnish * F * (vec3(0.060, 0.085, 0.150) * windowMask(vWorldPos, R, 0.03, 0.03)
                            + lampGloss(vWorldPos, N, V, 400.0) * 3.0);
    }
    c += toLinear(tint) * emit;
    gl_FragColor = vec4(tonemap(c), 1.0);
}
"""

# Jedno pociągnięcie: wstęga odsłaniana od początku do `reveal`.
# kind: 0 pędzel (smugi włosia, wysychający koniec), 1 ołówek (ziarno
# papieru), 2 szpachelka (gęsta farba z grzbietami, dwie barwy).
# wet: 1 = świeża, mokra farba (ciemniejsza, z połyskiem), 0 = sucha.
STROKE_FRAG = """
uniform vec3 tint;
uniform vec3 tint2;
uniform float reveal;
uniform float strokeLen;
uniform float strokeW;
uniform float seed;
uniform float kind;
uniform float wet;

void main()
{
    float u = vUV.x;
    if (u > reveal) discard;
    float along = u * strokeLen;
    // zaokrąglone końce: przy początku i końcu wstęga zwęża się w półkole
    float cap = max(0.5 * strokeW - min(along, strokeLen - along), 0.0) / strokeW;
    float across = length(vec2(abs(vUV.y - 0.5), cap));
    float behind = (reveal - u) * strokeLen;            // odległość od czoła pociągnięcia
    float head = (reveal < 0.999) ? smoothstep(0.0, 0.010, behind) : 1.0;
    float bead = (reveal < 0.999) ? exp(-behind / 0.025) : 0.0;
    float ends = smoothstep(0.0, 0.010, along) * smoothstep(0.0, 0.014, strokeLen - along);
    vec3 N = normalize(vWorldNormal);
    vec3 V = normalize(camPos() - vWorldPos);
    if (dot(N, V) < 0.0) N = -N;
    vec3 albedo;
    float alpha;
    float shine = 0.0;
    float power = 30.0;
    if (kind < 0.5) {
        float streak = vnoise(vec2(vUV.y * 26.0 + seed * 13.0, along * 7.0 + seed));
        float fine = vnoise(vec2(vUV.y * 90.0 + seed * 5.0, along * 40.0));
        float edge = 1.0 - smoothstep(0.30 + 0.16 * streak, 0.5, across);
        float dry = mix(1.0, smoothstep(0.18, 0.62, streak + 0.25 * fine), u * u * 0.85);
        alpha = edge * ends * head * dry * (0.88 + 0.12 * fine);
        albedo = toLinear(mix(tint2, tint, 0.35 + 0.65 * streak)) * (0.90 + 0.20 * fine);
        albedo *= 1.0 - 0.16 * wet;
        shine = 0.05 + wet * (0.40 + 0.5 * bead) * (0.5 + 0.5 * streak);
        power = 16.0;
    } else if (kind < 1.5) {
        float grain = vnoise(vec2(along * 900.0 + seed * 31.0, vUV.y * 6.0 + seed));
        float tooth = vnoise(vWorldPos.xz * 700.0 + vWorldPos.y * 300.0);
        float edge = 1.0 - smoothstep(0.15, 0.5, across);
        alpha = edge * ends * head * (0.35 + 0.55 * smoothstep(0.25, 0.75, 0.5 * (grain + tooth)));
        albedo = toLinear(tint);
    } else {
        float ridge = vnoise(vec2(vUV.y * 9.0 + seed * 3.0, along * 3.0));
        float swirl = vnoise(vec2(vUV.y * 5.0 + seed * 11.0, along * 14.0 + seed));
        float edge = 1.0 - smoothstep(0.38 + 0.10 * ridge, 0.5, across);
        alpha = edge * ends * head;
        albedo = toLinear(mix(tint, tint2, smoothstep(0.35, 0.75, swirl)));
        albedo *= 0.85 + 0.30 * ridge;
        shine = 0.35 + 0.25 * wet;
    }
    vec3 c = albedo * lighting(vWorldPos, N);
    if (shine > 0.0) c += shine * lampGloss(vWorldPos, N, V, power);
    gl_FragColor = vec4(tonemap(c), alpha);
}
"""

# Szkło słoika (jaśniejszy brzeg, odbłysk lampy) i woda, która mętnieje od farby.
# Kręgi na wodzie rozchodzą się od pędzla (stir.xy – jego położenie względem
# osi słoika), a obłoki farby obracają się razem z wodą (stir.z – kąt obrotu).
GLASS_FRAG = """
uniform vec3 tint;
uniform float tintAmt;
uniform float ripple;
uniform float isWater;
uniform vec3 stir;

const vec3 JAR = vec3(@JAR@);       // środek lustra wody

void main()
{
    vec3 N = normalize(vWorldNormal);
    vec3 V = normalize(camPos() - vWorldPos);
    if (dot(N, V) < 0.0) N = -N;
    if (isWater > 0.5) {
        float t = osg_FrameTime;
        vec2 rel = vWorldPos.xz - JAR.xz;
        float r = length(rel);
        float top = step(0.5, N.y);
        float ang = atan(rel.y, rel.x) - stir.z * (1.0 - 6.0 * r);
        float depth = JAR.y - vWorldPos.y;
        float cloud = vnoise(vec2(ang * 1.6 + r * 30.0, depth * 40.0 + t * 0.10))
                    * 0.65 + 0.35 * vnoise(vec2(ang * 3.0 - 4.0, depth * 90.0 - r * 60.0));
        float amt = clamp(tintAmt * (0.50 + 0.90 * cloud), 0.0, 1.0);
        vec3 albedo = mix(vec3(0.55, 0.68, 0.74), toLinear(tint), amt);
        // lustro wody: kręgi od pędzla + słabe odbicie od ścianek
        vec2 fromBrush = rel - stir.xy;
        float d = length(fromBrush);
        float wave = (sin(d * 300.0 - t * 12.0) * exp(-d * 20.0) + 0.30 * sin(r * 240.0 + t * 8.0)) * ripple * top;
        vec3 Nw = normalize(N + vec3(fromBrush.x, 0.0, fromBrush.y) / max(d, 0.004) * wave * 0.55);
        vec3 c = albedo * lighting(vWorldPos, Nw) * (1.0 + 0.9 * wave);
        c += lampGloss(vWorldPos, Nw, V, 70.0) * (0.30 + 0.5 * abs(wave));
        c += lampColor * (0.035 * smoothstep(0.15, 0.45, wave));          // grzbiety fal łapią światło
        float rim = pow(1.0 - max(dot(Nw, V), 0.0), 3.0);
        c += vec3(0.05, 0.06, 0.08) * rim * top;
        gl_FragColor = vec4(tonemap(c), 0.50 + 0.22 * amt);
        return;
    }
    float rim = pow(1.0 - max(dot(N, V), 0.0), 2.0);
    vec3 c = vec3(0.80, 0.90, 0.95) * lighting(vWorldPos, N) * (0.25 + rim);
    c += lampGloss(vWorldPos, N, V, 90.0) * 1.5;
    gl_FragColor = vec4(tonemap(c), 0.10 + 0.55 * rim);
}
"""

# Pyłki kurzu widać tylko tam, gdzie pada na nie światło: w smudze księżyca
# i – słabiej – tuż pod lampą.
DUST_FRAG = """
void main()
{
    float r = length(vUV - 0.5) * 2.0;
    float a = smoothstep(1.0, 0.15, r);
    vec3 P = vWorldPos;
    vec3 L = lampPos - P;
    float d2 = dot(L, L);
    vec3 light = lampColor * (lampCone(L.y * inversesqrt(d2)) / (1.0 + 6.0 * d2) * 0.07);
    light += moonColor * (windowMask(P, moonDir, 0.005, 0.008) * 0.65);
    float k = a * vWorldNormal.x * vWorldNormal.y * smoothstep(0.25, 0.70, vWorldNormal.z);
    gl_FragColor = vec4(light * (k * exposure), 1.0);
}
"""

# Poświata wokół żarówki (olśnienie): miękki krążek dodawany do obrazu.
HALO_FRAG = """
uniform vec3 tint;
uniform float emit;

void main()
{
    float r = length(vUV - 0.5) * 2.0;
    float g = (exp(-r * r * 14.0) * 0.45 + exp(-r * 4.5) * 0.10) * (1.0 - smoothstep(0.6, 1.0, r));
    gl_FragColor = vec4(toLinear(tint) * (emit * g), 1.0);
}
"""


def _vec(v):
    return '%.4f, %.4f, %.4f' % tuple(v)


def paint_keys():
    """Wartości wstawiane do PAINT_FRAG (wspólne dla sceny i tools/paint_panorama.py)."""
    return [('@PAINT_R@', '%d' % PAINT_RADIUS), ('@PAINT_STEP@', '%.2f' % PAINT_STEP),
            ('@PAINT_BANDS@', '%.1f' % PAINT_BANDS), ('@PAINT_STROKES@', '%.3f' % PAINT_STROKES)]


def _window_bars():
    """GLSL: szprosy okna w punkcie h (1 = szyba, 0 = drewno), e = miękkość krawędzi."""
    w = WINDOW
    if 'module' not in w:          # jedno okno z krzyżem pośrodku
        return ('    float bars = smoothstep(0.015, 0.015 + e, abs(h.z - %.3f))\n'
                '               * smoothstep(0.015, 0.015 + e, abs(h.y - %.3f));'
                % (.5 * (w['z0'] + w['z1']), .5 * (w['y0'] + w['y1'])))
    m, b = w['module'], w['bar']
    lines = ['    float u = mod(h.z - %.3f, %.3f);' % (w['z0'], m),
             '    float bars = smoothstep(%.3f, %.3f + e, min(u, %.3f - u));' % (w['stile'], w['stile'], m)]
    lines += ['    bars *= smoothstep(%.3f, %.3f + e, abs(u - %.3f));' % (b, b, a) for a in w['mullions']]
    lines += ['    bars *= smoothstep(%.3f, %.3f + e, abs(h.y - %.3f));' % (b, b, y) for y in w['rails']]
    return '\n'.join(lines)


class Look(object):
    """Wspólne shadery i uniformy sceny.

    Shadery powstają dopiero w compile(): wcześniej meble zgłaszają bryły,
    które rzucają cień (cast_*) i przyciemniają otoczenie (occlude)."""

    def __init__(self, work_lights):
        self.work_lights = work_lights
        self.shaders = None
        self.pending = []
        self.casters = []
        self.spheres = []
        self.jar = (0.0, 0.0, 0.0)
        self.room_effect = None     # lampa dla modeli z plików (vizfx)
        # Wszystkie cieniowane obiekty są dziećmi jednego węzła – wspólne
        # uniformy ustawiamy tylko raz, na nim.
        self.root = viz.addGroup()
        u = viz.addUniformFloat
        self.lamp_color = u('lampColor', list(LAMP_COLOR))
        self.glow = u('glow', [WORK_IDLE] * 4)
        self.exposure = u('exposure', EXPOSURE)
        self.tools = [(u('toolA%d' % i, [0.0, -9.0, 0.0]), u('toolB%d' % i, [0.0, -9.0, .01]))
                      for i in range(4)]
        shared = [self.lamp_color, self.glow, self.exposure,
                  u('lampPos', list(LAMP_POS)), u('skyColor', list(SKY_AMBIENT)),
                  u('groundColor', list(GROUND_AMBIENT)), u('moonDir', list(norm(MOON_DIR))),
                  u('moonColor', list(MOON_COLOR))]
        for pair in self.tools:
            shared += list(pair)
        # Domyślne wartości parametrów ustawianych na pojedynczych obiektach:
        # bez nich program GLSL zachowałby wartość z ostatnio rysowanego obiektu.
        shared += [u('matId', 0.0), u('tint', [1.0, 1.0, 1.0]), u('tint2', [1.0, 1.0, 1.0]),
                   u('emit', 0.0), u('gloss', 0.0), u('reveal', 1.0), u('strokeLen', 1.0),
                   u('strokeW', .01), u('wet', 0.0),
                   u('seed', 0.0), u('kind', 0.0), u('tintAmt', 0.0), u('ripple', 0.0),
                   u('isWater', 0.0), u('stir', [0.0, 0.0, 0.0])]
        for uni in shared:
            self.root.apply(uni)

    # -- bryły rzucające cień ------------------------------------------------
    def cast_rect(self, center, a, b, ha, hb):
        """Prostokąt o środku `center` i półosiach a*ha, b*hb."""
        self.casters.append((1, 'rectShadow(P, D, vec3(%s), vec3(%s), vec3(%s), vec2(%.4f, %.4f), R)'
                             % (_vec(center), _vec(norm(a)), _vec(norm(b)), ha, hb)))

    def cast_ellipse(self, center, a, b, ra, rb):
        self.casters.append((1, 'ellShadow(P, D, vec3(%s), vec3(%s), vec3(%s), vec2(%.4f, %.4f), R)'
                             % (_vec(center), _vec(norm(a)), _vec(norm(b)), ra, rb)))

    def cast_capsule(self, p0, p1, radius):
        """Cienki walec (noga mebla, kubek)."""
        self.casters.append((2, 'capShadow(P, D, vec3(%s), vec3(%s), %.4f, R)'
                             % (_vec(p0), _vec(p1), radius)))

    def occlude(self, center, radius):
        """Kula, która przyciemnia światło rozproszone w swoim sąsiedztwie."""
        self.spheres.append('    occ += sphereOcc(P, N, vec4(%s, %.4f));' % (_vec(center), radius))

    def compile(self):
        """Zbuduj shadery i nadaj je wszystkim dotąd utworzonym obiektom."""
        w = WINDOW
        casters = ['    lit *= %s;' % code for level, code in self.casters if level <= SHADOWS]
        if SHADOWS >= 2:
            radii = (.0060, .0035, .0060, .0080)       # pędzel, ołówek, pędzel w słoiku, szpachelka
            casters += ['    lit *= capShadow(P, D, toolA%d, toolB%d, %.4f, R);' % (i, i, r)
                        for i, r in enumerate(radii)]
        keys = [('@SHADOW_FUNCS@', SHADOW_FUNCS)]
        keys += [('@WL%d@' % i, _vec(p)) for i, p in enumerate(self.work_lights)]
        keys += [('@LAMP_POS@', _vec(LAMP_POS)), ('@EXPOSURE@', '%.3f' % EXPOSURE),
                 ('@SKY_C@', _vec(SKY_AMBIENT)), ('@GROUND_C@', _vec(GROUND_AMBIENT)),
                 ('@OCCLUDERS@', '\n'.join(casters)),
                 ('@SPHERES@', '\n'.join(self.spheres if SHADOWS else [])),
                 ('@LAMP_FALL@', '%.3f' % LAMP_FALLOFF), ('@LAMP_Y@', '%.3f' % LAMP_POS[1]),
                 ('@LAMP_R@', '%.3f' % LAMP_RADIUS), ('@SHADE_T@', '%.3f' % SHADE_GLOW),
                 ('@CONE0@', '%.3f' % LAMP_CONE[0]), ('@CONE1@', '%.3f' % LAMP_CONE[1]),
                 ('@BP0@', _vec(BOUNCE[0][0])), ('@BC0@', _vec(BOUNCE[0][1])),
                 ('@BP1@', _vec(BOUNCE[1][0])), ('@BC1@', _vec(BOUNCE[1][1])),
                 ('@ROOM_LO@', _vec((-ROOM_X, 0.0, ROOM_Z0))),
                 ('@ROOM_HI@', _vec((ROOM_X, ROOM_H, ROOM_Z1))),
                 ('@WIN_C@', _vec((-ROOM_X, .5 * (w['y0'] + w['y1']), .5 * (w['z0'] + w['z1'])))),
                 ('@WIN_X@', '%.3f' % -ROOM_X),
                 ('@WZ0@', '%.3f' % w['z0']), ('@WZ1@', '%.3f' % w['z1']),
                 ('@WY0@', '%.3f' % w['y0']), ('@WY1@', '%.3f' % w['y1']),
                 ('@WIN_BARS@', _window_bars()),
                 ('@GROUND@', '%.3f' % OUTSIDE_GROUND), ('@MOON_R@', '%.5f' % math.radians(MOON_SIZE * .5)),
                 ('@TREE@', '%.3f, %.3f' % TREE_CROWN), ('@OUT_GAIN@', '%.3f' % OUTSIDE_GAIN),
                 ('@JAR@', _vec(self.jar)),
                 ('@PANO_U@', '%.4f' % (.5 + PANO_YAW / 360.0)), ('@PANO_GAIN@', '%.3f' % PANO_GAIN),
                 ('@PANO_SAT@', '%.3f' % PANO_SAT),
                 ('@PANO_READ@', 'paintPano(vec2(u, v))' if PAINT else 'texture2D(pano, vec2(u, v)).rgb'),
                 ] + paint_keys()

        def src(code):
            for key, value in keys:
                code = code.replace(key, value)
            return code

        common = src(COMMON_FRAG)
        view = src(OUTSIDE_FRAG)
        if PANO_PATH:
            view = (view.replace('vec3 outside(vec3 ro, vec3 rd)', 'vec3 outsideDrawn(vec3 ro, vec3 rd)')
                    + src(PAINT_FRAG) + src(PANO_FRAG))
        self.shaders = dict(
            surface=viz.addShader(vert=WORLD_VERT, frag=common + view + src(SURFACE_FRAG)),
            stroke=viz.addShader(vert=WORLD_VERT, frag=common + STROKE_FRAG),
            glass=viz.addShader(vert=WORLD_VERT, frag=common + src(GLASS_FRAG)),
            dust=viz.addShader(vert=DUST_VERT, frag=common + DUST_FRAG),
            halo=viz.addShader(vert=WORLD_VERT, frag=common + HALO_FRAG))
        for node, shader in self.pending:
            node.apply(self.shaders[shader])
        self.pending = []
        if vizfx is not None:
            self.room_effect = viz.addEffect(src(ROOM_EFFECT))
            vizfx.getComposer().addEffect(self.room_effect)
            self.set_lamp(1.0)

    def set_lamp(self, k):
        """Jasność lampy (1 = zwykła) dla obiektów z kodu i modeli z plików."""
        self.lamp_color.set([c * k for c in LAMP_COLOR])
        if self.room_effect:
            self.room_effect.setProperty('studioLamp', [c * k * ROOM_LAMP for c in LAMP_COLOR])

    def apply(self, node, shader='surface', parent=None, **params):
        """Nadaj węzłowi materiał z parametrami (uniformy float / vec3)."""
        node.setParent(parent if parent is not None else self.root)
        if self.shaders is None:
            self.pending.append((node, shader))
        else:
            node.apply(self.shaders[shader])
        for name, value in params.items():
            node.setUniformFloat(name, list(value) if isinstance(value, (list, tuple)) else value)
        return node

    def solid(self, shape, tint, mat=0.0, parent=None, **params):
        return self.apply(shape.node(), 'surface', parent, tint=tint, matId=float(mat), **params)

    def window_view(self, node):
        """Płaszczyzna widoku za oknem: zdjęcie 360° (jeśli jest) na jednostce tekstury 0."""
        if PANO_PATH:
            tex = viz.addTexture(PANO_PATH)
            tex.wrap(viz.WRAP_S, viz.REPEAT)
            tex.wrap(viz.WRAP_T, viz.CLAMP_TO_EDGE)
            node.texture(tex)
            node.apply(viz.addUniformInt('pano', 0))
        return node

    def blend(self, node, order, additive=False):
        node.enable(viz.BLEND)
        if additive:
            node.blendFunc(viz.GL_ONE, viz.GL_ONE)
        else:
            node.blendFunc(viz.GL_SRC_ALPHA, viz.GL_ONE_MINUS_SRC_ALPHA)
        node.disable(viz.DEPTH_WRITE)
        node.drawOrder(order, bin=viz.BIN_TRANSPARENT)
        return node

    def tool_shadow(self, index, tip, end):
        """Położenie narzędzia (kapsuła od czubka do końca trzonka) dla shaderów cieni."""
        a, b = self.tools[index]
        a.set(list(tip))
        b.set(list(end))
        if self.room_effect:
            self.room_effect.setProperty('toolA%d' % index, list(tip))
            self.room_effect.setProperty('toolB%d' % index, list(end))


# ---------------------------------------------------------------------------
# Dźwięk (brak pliku nie przerywa doświadczenia)
# ---------------------------------------------------------------------------
class Sound(object):
    """Dźwięk otaczający słuchacza (2D) albo – gdy podano węzeł `at` – dochodzący
    z miejsca w scenie (3D; plik musi być mono)."""

    def __init__(self, filename, loop=False, volume=1.0, at=None):
        self.audio = None
        self.spatial = False
        self.looping = loop
        self.path = os.path.join(SOUNDS, filename)
        try:
            if not os.path.exists(self.path):
                raise IOError('brak pliku ' + self.path)
            if at is not None and SOUND_3D:
                self.audio = at.playsound(self.path, viz.STOP)
                self.audio.minmax(*SOUND_RANGE)
                self.spatial = True
            else:
                self.audio = viz.addAudio(self.path)
                if loop:
                    self.audio.loop(viz.ON)
            self.volume(volume)
        except Exception as exc:
            self.audio = None
            print('DZWIEK NIEDOSTEPNY:', filename, exc)

    def play(self):
        if self.audio is not None:
            try:
                self.audio.stop()
                if self.spatial:
                    self.audio.play(1 if self.looping else 0)
                else:
                    self.audio.play()
            except Exception as exc:
                print('BLAD DZWIEKU:', exc)

    def position(self):
        """Miejsce w nagraniu (s), w którym karta dźwiękowa jest naprawdę – albo None."""
        if self.audio is None:
            return None
        try:
            at = self.audio.getTime()
            return at if isinstance(at, float) else None
        except Exception:
            return None

    def volume(self, v):
        # Vizard odrzuca głośność równą dokładnie 0 (zostawiłby poprzednią),
        # dlatego "cisza" to -60 dB.
        if self.audio is not None:
            self.audio.volume(clamp(v, .001, 1.0))


ENV_STEP = .01           # obwiednia głośności: jedna wartość na 10 ms
LEVEL_CAP = 4.0          # najmocniejsze kręgi na wodzie: tyle razy mocniej niż średnio
SOUND_ON = .16           # od tej części typowej głośności uznajemy, że "coś słychać"
EVENT_MIN, SILENCE_MIN = .10, .07   # krótsze dźwięki i krótsze cisze (s) nie liczą się osobno
EVENT_PIECE, EVENT_DIP = .35, .62   # długi dźwięk dzielimy w "dołkach" głośności na kawałki >= .35 s
GLIDE = .40              # w krótkiej ciszy w środku pociągnięcia narzędzie sunie z taką częścią pełnej prędkości
GLIDE_OUT, GLIDE_IN = .30, .20      # jak szybko (s) to sunięcie zamiera po dźwięku / budzi się przed następnym
LOUD_CURVE = .65         # < 1 spłaszcza szczyty: najgłośniejsze chwile nie dają gwałtownych zrywów


def read_envelope(path):
    """Obwiednia głośności pliku WAV (PCM 8/16/24/32 bit): lista 0..1 i długość w s.

    Dzięki niej narzędzie porusza się wtedy, gdy w nagraniu coś słychać –
    także po podmianie pliku na inne nagranie."""
    with wave.open(path, 'rb') as f:
        channels, width, rate, frames = (f.getnchannels(), f.getsampwidth(),
                                         f.getframerate(), f.getnframes())
        raw = f.readframes(frames)
    if width == 2:
        data = array.array('h')
        data.frombytes(raw[:len(raw) // 2 * 2])
        if sys.byteorder != 'little':
            data.byteswap()
        scale = 32768.0
    elif width == 4:
        data = array.array('i')
        data.frombytes(raw[:len(raw) // 4 * 4])
        if sys.byteorder != 'little':
            data.byteswap()
        scale = 2147483648.0
    elif width == 3:
        # starszy i środkowy bajt każdej próbki wystarczą do obwiedni
        hi, mid = raw[2::3], raw[1::3]
        data = [(h - 256 if h > 127 else h) * 256 + m for h, m in zip(hi, mid)]
        scale = 32768.0
    elif width == 1:
        data = [b - 128 for b in raw]
        scale = 128.0
    else:
        raise ValueError('nieobslugiwana szerokosc probki: %d' % width)
    window = max(1, int(rate * ENV_STEP)) * channels
    stride = channels * 3                     # co trzecia próbka pierwszego kanału
    levels = []
    for start in range(0, len(data) - window + 1, window):
        levels.append(max(map(abs, data[start:start + window:stride])) / scale)
    if not levels:
        raise ValueError('pusty plik')
    # Wygładzenie symetryczne (+-30 ms): całe nagranie znamy z góry, więc obwiednia
    # nie musi się spóźniać względem dźwięku. Nagranie gra w pętli, stąd "zawijanie".
    n = len(levels)
    smooth = [sum(levels[(i + k) % n] for k in range(-3, 4)) / 7.0 for i in range(n)]
    top = sorted(smooth)[int(n * .95)] or 1e-6
    return [min(1.0, v / top) for v in smooth], frames / float(rate)


def find_events(env):
    """Odcinki nagrania, w których coś słychać: lista (pierwsza, ostatnia + 1) próbka obwiedni.

    Każdy taki odcinek to jeden "gest" – narzędzie dotyka powierzchni na jego
    początku i odrywa się na końcu. Dłuższy, nieprzerwany dźwięk dzielimy tam,
    gdzie wyraźnie cichnie."""
    n = len(env)
    on = [v > SOUND_ON for v in env]

    def runs(flag):
        out, i = [], 0
        while i < n:
            if on[i] == flag:
                j = i
                while j < n and on[j] == flag:
                    j += 1
                out.append((i, j))
                i = j
            else:
                i += 1
        return out

    for i, j in runs(False):
        if i > 0 and j < n and (j - i) * ENV_STEP < SILENCE_MIN:
            on[i:j] = [True] * (j - i)
    for i, j in runs(True):
        if (j - i) * ENV_STEP < EVENT_MIN:
            on[i:j] = [False] * (j - i)
    wide = [sum(env[max(0, i - 6):i + 7]) / len(env[max(0, i - 6):i + 7]) for i in range(n)]
    piece = int(EVENT_PIECE / ENV_STEP)

    def split(i, j):
        if j - i < 2 * piece:
            return [(i, j)]
        before, peak = [], 0.0
        for k in range(i, j):
            peak = max(peak, wide[k])
            before.append(peak)
        best, at, peak = EVENT_DIP, None, 0.0
        for k in range(j - 1, i + piece - 1, -1):
            peak = max(peak, wide[k])
            if k < j - piece:
                ratio = wide[k] / max(1e-6, min(before[k - i], peak))
                if ratio < best:
                    best, at = ratio, k
        if at is None:
            return [(i, j)]
        return split(i, at) + split(at, j)

    events = []
    for i, j in runs(True):
        events.extend(split(i, j))
    return events


class Voice(object):
    """Jedna kotwica dźwiękowa: pętla 3D przy narzędziu, jej obwiednia głośności
    i "gesty" – odcinki, w których coś słychać.

    Czas liczymy tu "bez zawijania": u = numer obiegu pętli * długość + miejsce
    w nagraniu. Dzięki temu pociągnięcie może spokojnie trwać przez koniec pętli."""

    def __init__(self, key, emitter):
        self.key = key
        self.sound = Sound(key + '.wav', True, 0.0, at=emitter)
        try:
            self.env, self.duration = read_envelope(self.sound.path)
            if sum(self.env) / len(self.env) < .01 or not find_events(self.env):
                raise ValueError('w nagraniu nic nie slychac')
        except Exception as exc:
            print('OBWIEDNIA NIEDOSTEPNA (ruch w stalym rytmie):', key, exc)
            self.duration = 12.0
            self.env = [max(0.0, math.sin(math.pi * (i * ENV_STEP % 2.0) / 1.4)) ** .6
                        for i in range(int(self.duration / ENV_STEP))]
        n = len(self.env)
        self.step = self.duration / n
        events = find_events(self.env)
        self.starts = [i * self.step for i, j in events]
        self.ends = [j * self.step for i, j in events]
        # "bliskość dźwięku": 1 w gestach, w ciszy opada po dźwięku i rośnie przed następnym
        far = 1e9
        since, until = [far] * n, [far] * n
        heard = [False] * n
        for i, j in events:
            heard[i:j] = [True] * (j - i)
        gap = far
        for i in list(range(n)) * 2:
            gap = 0.0 if heard[i] else gap + self.step
            since[i] = min(since[i], gap)
        gap = far
        for i in list(range(n - 1, -1, -1)) * 2:
            gap = 0.0 if heard[i] else gap + self.step
            until[i] = min(until[i], gap)
        self.near = [1.0 if heard[i] else max(math.exp(-since[i] / GLIDE_OUT), math.exp(-until[i] / GLIDE_IN))
                     for i in range(n)]
        # "przepływ": prędkość narzędzia względem najszybszej. W gestach idzie za
        # głośnością, w krótkiej ciszy narzędzie tylko cicho sunie, w długiej – staje.
        flow = [max(self.env[i] ** LOUD_CURVE if heard[i] else 0.0, GLIDE * self.near[i]) for i in range(n)]
        self.cum = [0.0]
        for v in flow:
            self.cum.append(self.cum[-1] + v * self.step)
        self.total = self.cum[-1]
        in_events = sum(self.cum[j] - self.cum[i] for i, j in events)
        self.energy_rate = max(1e-6, in_events / self.duration)     # "energia" gestów na sekundę nagrania
        # Poziom względem średniej (1 = typowa głośność), z ograniczeniem szczytów –
        # dla kręgów na wodzie.
        k = 1.0 / (sum(self.env) / n or 1e-6)
        for _ in range(6):
            k /= sum(min(v * k, LEVEL_CAP) for v in self.env) / n or 1e-6
        self.levels = [min(v * k, LEVEL_CAP) for v in self.env]
        self.time = 0.0
        self.laps = 0            # ukończone obiegi pętli od ostatniego rozpoczęcia
        self.epoch = 0           # rośnie przy każdym rozpoczęciu pętli od nowa
        self.skew = 0.0          # o tyle sekund nasz zegar odbiega od karty dźwiękowej
        self.check, self.heard_at, self.stuck = .5, None, 0
        self.clock = AUDIO_CLOCK
        self.sound.play()

    def restart(self):
        """Zacznij pętlę od początku – obraz i dźwięk znów idą razem."""
        self.time, self.laps = 0.0, 0
        self.epoch += 1
        self.skew, self.check, self.heard_at = 0.0, .5, None
        self.sound.play()

    def advance(self, dt, listen=False):
        """Przesuń zegar nagrania. Gdy miejsce gra (listen), zegar co ćwierć sekundy
        porównuje się z rzeczywistą pozycją odtwarzania i łagodnie do niej dociąga –
        dzięki temu obraz nie rozjeżdża się z dźwiękiem nawet po zacięciu klatek."""
        if listen and self.clock and TIME_SCALE == 1.0 and dt > 0.0:
            self.check -= dt
            if self.check <= 0.0:
                self.check = .25
                at = self.sound.position()
                if at is None:
                    self.clock = False
                else:
                    if at == self.heard_at:
                        self.stuck += 1
                        if self.stuck >= 3:      # pozycja stoi w miejscu: nie da się jej ufać
                            self.clock, self.skew = False, 0.0
                            print('ZEGAR DZWIEKU NIEDOSTEPNY:', self.key)
                    else:
                        self.stuck = 0
                        err = (at - self.time + self.duration / 2.0) % self.duration \
                            - self.duration / 2.0
                        self.skew = err if abs(err) > .015 else 0.0
                    self.heard_at = at
            fix = clamp(self.skew, -.2 * dt, .2 * dt)
            self.skew -= fix
            dt += fix
        self.time += dt
        while self.time >= self.duration:
            self.time -= self.duration
            self.laps += 1

    def now(self):
        """Czas nagrania bez zawijania (s)."""
        return self.laps * self.duration + self.time

    def level(self):
        """Chwilowa głośność względem średniej (1 = typowa)."""
        return self.levels[int(self.time / self.step) % len(self.levels)]

    def nearness(self, u):
        """1 – słychać gest; maleje do 0 w głębi dłuższej ciszy."""
        return self.near[int((u % self.duration) / self.step) % len(self.near)]

    def energy(self, u):
        """Pole pod "przepływem" od początku do chwili u."""
        lap, t = divmod(u, self.duration)
        x = clamp(t / self.step, 0.0, len(self.env))
        i = min(int(x), len(self.env) - 1)
        return lap * self.total + self.cum[i] + (self.cum[i + 1] - self.cum[i]) * (x - i)

    def when(self, energy):
        """Chwila, w której pole pod "przepływem" osiąga podaną wartość."""
        lap, rest = divmod(energy, self.total)
        i = clamp(bisect.bisect_right(self.cum, rest) - 1, 0, len(self.env) - 1)
        span = self.cum[i + 1] - self.cum[i]
        return lap * self.duration + (i + (clamp((rest - self.cum[i]) / span) if span > 0 else 0.0)) * self.step

    def span(self, m):
        """Początek i koniec gestu nr m (numeracja ciągła przez kolejne obiegi pętli)."""
        lap, j = divmod(m, len(self.starts))
        return lap * self.duration + self.starts[j], lap * self.duration + self.ends[j]

    def index(self, u, room=0.0):
        """Numer najbliższego gestu, w którym po chwili u zostaje więcej niż `room` sekund."""
        lap, t = divmod(u, self.duration)
        m = int(lap) * len(self.starts) + bisect.bisect_right(self.ends, t)
        for _ in range(2 * len(self.starts)):
            a, b = self.span(m)
            if b - max(a, u) > room:
                break
            m += 1
        return m

    def sound_until(self, u):
        """Do kiedy dźwięk, który trwa w chwili u, będzie trwał bez przerwy."""
        m = self.index(u)
        end = self.span(m)[1]
        for _ in range(len(self.starts)):
            a, b = self.span(m + 1)
            if a - end > .03:
                break
            m, end = m + 1, b
        return end

    def volume(self, gain):
        self.sound.volume(MIX.get(self.key, .8) * gain)


# ---------------------------------------------------------------------------
# Dzieła: listy pociągnięć (punkty na powierzchni, szerokość, barwy)
# ---------------------------------------------------------------------------
def _mix(a, b, w):
    return lerp3(a, b, w)


def painting_strokes(rng):
    """Obraz na płótnie: świt nad wodą. Niebo, woda i ciemny brzeg są już podmalowane;
    pędzel dodaje to, co mieszała szpachelka: pomarańcz (słońce, jego odbicie) i fiolet
    (wzgórza, obłoki) – krótkimi pociągnięciami, po jednym na każdy dźwięk pędzla
    (w nagraniu ok. 0,4 s). Zwraca (podmalówka, pociągnięcia, liczba głównych)."""
    B = []

    def band(v, color, width, x0=-.36, x1=.36, amp=.008, n=28):
        ph, k = rng.uniform(0, 6.28), rng.uniform(4.0, 8.0)
        pts = [(x0 + (x1 - x0) * i / (n - 1.0),
                v + amp * math.sin(ph + k * i / (n - 1.0)) + rng.uniform(-.002, .002))
               for i in range(n)]
        if len(B) % 2:
            pts.reverse()
        B.append((pts, width, color, _mix(color, (0, 0, 0), .25)))

    sky = [(.14, .17, .38), (.30, .25, .50), (.57, .34, .51), (.85, .48, .43),
           (.96, .68, .41), (.99, .83, .55)]
    for i, color in enumerate(sky):
        band(.385 - .07 * i, color, .098)
    water = [(.92, .66, .45), (.62, .44, .51), (.34, .33, .52), (.18, .24, .42), (.10, .16, .31)]
    for i, color in enumerate(water):
        band(-.045 - .079 * i, color, .102)

    def near(x):
        return .015 - (x + .36) * .22 + .020 * math.sin(x * 15.0)

    for j, (off, x1) in enumerate(((0.0, .14), (-.040, .03), (-.080, -.10))):
        pts = [(x, near(x) + off) for x in [-.36 + (x1 + .36) * i / 21.0 for i in range(22)]]
        B.append((pts, .058, (.09, .17, .21), (.05, .10, .14)))
    for j in range(8):                          # trzciny przy brzegach
        x = rng.uniform(-.345, -.20) if j < 5 else rng.uniform(.22, .345)
        h, lean = rng.uniform(.15, .29), rng.uniform(-.05, .05)
        pts = [(x + lean * t * t, -.43 + h * t) for t in [i / 7.0 for i in range(8)]]
        B.append((pts, .010, (.05, .09, .10), (.03, .05, .06)))

    S = []
    orange, violet = MIX_ORANGE, MIX_VIOLET
    deep_orange = _mix(orange, (.85, .30, .18), .35)
    dark_violet = _mix(violet, (.10, .10, .22), .35)

    # słońce: krążek z czterech krótkich, poziomych pociągnięć (zachodzą na siebie)
    cx, cy, r = .13, .105, .030
    for j, y in enumerate((.018, .006, -.006, -.018)):
        half = math.sqrt(r * r - y * y) + .004
        pts = [(cx - half + 2 * half * t / 4.0, cy + y) for t in range(5)]
        if j % 2:
            pts.reverse()
        S.append((pts, .018, orange, deep_orange))
    # odbicie słońca w wodzie: krótkie poziome smugi
    for j in range(6):
        half = .030 + .009 * j
        v = -.035 - .047 * j
        x = cx + rng.uniform(-.012, .012)
        pts = [(x - half, v), (x, v + .003), (x + half, v)]
        if j % 2:
            pts.reverse()
        S.append((pts, .017, orange, deep_orange))

    # dalekie wzgórza: pas po pasie, każde pociągnięcie ok. 10 cm
    def far(x):
        return .030 + .040 * math.sin(x * 5.2 + .8) + .016 * math.sin(x * 13.0)

    # (kolejne odcinki zachodzą na siebie o 2,5 cm z każdej strony – pas jest ciągły)
    xs = [-.36 + .72 * i / 7.0 for i in range(8)]

    def hill(i, off=0.0):
        a, b = max(-.36, xs[i] - .025), min(.36, xs[i + 1] + .025)
        return [(x, far(x) + off) for x in [a + (b - a) * t / 6.0 for t in range(7)]]

    for i in range(7):
        S.append((hill(i), .052, violet, dark_violet))
    # obłoki: po dwa mocno zachodzące na siebie pociągnięcia
    for v, x0, x1 in ((.33, -.30, -.04), (.27, .06, .32), (.20, -.22, .06)):
        span = x1 - x0
        for k, (a, b, dv) in enumerate(((x0, x0 + .62 * span, 0.0), (x0 + .38 * span, x1, .010))):
            pts = [(a + (b - a) * t / 6.0, v + dv + .006 * math.sin(t * 1.1)) for t in range(7)]
            if k % 2:
                pts.reverse()
            S.append((pts, .030, violet, _mix(violet, (.80, .52, .55), .3)))
    main = len(S)
    # druga warstwa: cień wzgórz, rozświetlone brzegi obłoków, błyski na wodzie
    for i in range(7):
        pts = hill(i, -.030)
        if i % 2:
            pts.reverse()
        S.append((pts, .040, dark_violet, violet))
    for v, x0, x1 in ((.318, -.28, -.10), (.255, .08, .28), (.19, -.20, -.02)):
        S.append(([(x0 + (x1 - x0) * t / 4.0, v) for t in range(5)], .012, orange, deep_orange))
    for j in range(6):
        x, v = rng.uniform(-.25, .30), rng.uniform(-.34, -.08)
        S.append(([(x - .03, v), (x + .03, v + .002)], .008, _mix(orange, (1, 1, 1), .3), orange))
    return B, S, main


def sketch_strokes(rng):
    """Szkic ołówkiem: słoik z trzema pędzlami (martwa natura z pracowni)."""
    S = []
    dark, light = GRAPHITE, (.30, .30, .32)

    def line(pts, width=.0045, color=dark, jitter=.0018):
        S.append(([(x + rng.uniform(-jitter, jitter), y + rng.uniform(-jitter, jitter))
                   for x, y in pts], width, color, color))

    def seg(a, b, n=6):
        return [(a[0] + (b[0] - a[0]) * i / (n - 1.0), a[1] + (b[1] - a[1]) * i / (n - 1.0))
                for i in range(n)]

    def arc(cx, cy, rx, ry, a0, a1, n=16):
        return [(cx + rx * math.cos(a0 + (a1 - a0) * i / (n - 1.0)),
                 cy + ry * math.sin(a0 + (a1 - a0) * i / (n - 1.0))) for i in range(n)]

    jx, top, bottom, half, ry = -.02, .025, -.105, .056, .015
    pi = math.pi
    for _ in range(2):                          # kontur rysowany dwa razy, jak w szkicu
        line(seg((jx - half, top), (jx - half, bottom), 8))
        line(arc(jx, bottom, half, ry, pi, 2 * pi))
        line(seg((jx + half, bottom), (jx + half, top), 8))
        line(arc(jx, top, half, ry, 0, 2 * pi, 26))
    line(arc(jx, -.02, half * .96, ry * .9, pi, 2 * pi), color=light)       # lustro wody
    # stół
    line(seg((-.225, -.108), (jx - half - .01, -.106), 5))
    line(seg((jx + half + .01, -.106), (.225, -.102), 6))
    # trzy pędzle wystające ze słoika
    for x0, (ex, ey) in ((-.03, (-.105, .135)), (.002, (.004, .150)), (.026, (.078, .128))):
        base = (jx + x0, -.07)
        dx, dy = ex - base[0], ey - base[1]
        m = math.hypot(dx, dy)
        px, py = -dy / m * .004, dx / m * .004
        line(seg((base[0] + px, base[1] + py), (ex + px, ey + py), 7))
        line(seg((ex - px, ey - py), (base[0] - px, base[1] - py), 7))
        for k in (-1, 0, 1):                    # włosie
            line(seg((ex, ey), (ex + dx / m * .022 + px * k * 1.6, ey + dy / m * .022 + py * k * 1.6), 3),
                 width=.004)
    # cień własny słoika (prawa strona) i cień rzucony na stół
    # kreskowanie zygzakiem (co druga kreska wraca): ołówek prawie nie odrywa się od papieru
    for i in range(12):
        y = top - .012 - i * .0095
        a, b = (jx + .020 + rng.uniform(0, .008), y), (jx + half - .004, y - .012)
        line(seg(*((b, a) if i % 2 else (a, b)), n=3), width=.0036, color=light)
    for i in range(14):
        x = jx + half + .006 + i * .0095
        a, b = (x, -.112), (x + .016, -.128 - rng.uniform(0, .006))
        line(seg(*((b, a) if i % 2 else (a, b)), n=3), width=.0036, color=light)
    main = len(S)
    # druga warstwa: tło i mocniejszy cień
    for i in range(16):
        x = -.21 + i * .011
        a, b = (x, .13), (x + .02, .095 - rng.uniform(0, .01))
        line(seg(*((b, a) if i % 2 else (a, b)), n=3), width=.0036, color=light)
    for i in range(10):
        y = top - .016 - i * .011
        a, b = (jx + .030, y), (jx + half - .006, y - .010)
        line(seg(*((b, a) if i % 2 else (a, b)), n=3), width=.004)
    return S, main


def palette_strokes(rng):
    """Mieszanie farby szpachelką – barw, którymi potem maluje pędzel. Pomarańcz: ochra,
    czerwień i biel; fiolet: błękit, czerwień i biel. Szpachelka nabiera farby z kleksa,
    kładzie ją na kupkę i rozciera; każde pociągnięcie to jeden krótki dźwięk nagrania.
    Kupki leżą tam, gdzie pędzel potem macza się w farbie (PILE_ORANGE, PILE_VIOLET)."""
    S = []
    blobs = dict(blue=(-.118, .072), red=(-.060, .092), ochre=(0.0, .098), white=(.060, .092))
    colors = dict(blue=(.12, .20, .55), red=(.62, .12, .16), ochre=(.80, .58, .18),
                  white=(.94, .93, .88))

    def curve(a, b, bend, n=8):
        pts = []
        for i in range(n):
            t = i / (n - 1.0)
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            m = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
            k = bend * math.sin(math.pi * t)
            pts.append((x - (b[1] - a[1]) / m * k, y + (b[0] - a[0]) / m * k))
        return pts

    def scoop(name, pile):
        """Nabranie farby z kleksa (krótko, w stronę kupki) i położenie jej na kupce."""
        bx, by = blobs[name]
        d = (pile[0] - bx, pile[1] - by)
        m = math.hypot(*d)
        d = (d[0] / m, d[1] / m)
        c = colors[name]
        S.append((curve((bx - d[0] * .012, by - d[1] * .012), (bx + d[0] * .010, by + d[1] * .010), .002),
                  .020, c, c))
        a = (pile[0] - d[0] * .022 + rng.uniform(-.006, .006), pile[1] - d[1] * .022 + rng.uniform(-.006, .006))
        S.append((curve(a, (a[0] + d[0] * .030, a[1] + d[1] * .030), .004), .026, c, c))

    def smears(pile, mixed, names, count, start=0.0):
        """Rozcieranie na kupce: krótkie pociągnięcia w różnych kierunkach; z każdym
        smugi poszczególnych farb coraz bardziej zlewają się w jedną barwę."""
        for i in range(count):
            w = start + (1.0 - start) * (i + 1.0) / count
            ang = rng.uniform(0, 2 * math.pi)
            half = rng.uniform(.016, .024)
            cx, cy = pile[0] + rng.uniform(-.008, .008), pile[1] + rng.uniform(-.006, .006)
            a = (cx - math.cos(ang) * half, cy - math.sin(ang) * half)
            b = (cx + math.cos(ang) * half, cy + math.sin(ang) * half)
            one, two = colors[names[i % len(names)]], colors[names[(i + 1) % len(names)]]
            S.append((curve(a, b, rng.uniform(-.008, .008)), .030,
                      _mix(one, mixed, .25 + .75 * w), _mix(two, mixed, .15 + .85 * w)))

    for name in ('ochre', 'red', 'white'):
        scoop(name, PILE_ORANGE)
    smears(PILE_ORANGE, MIX_ORANGE, ('ochre', 'red', 'white'), 14)
    for name in ('blue', 'red', 'white'):
        scoop(name, PILE_VIOLET)
    smears(PILE_VIOLET, MIX_VIOLET, ('blue', 'red', 'white'), 14)
    main = len(S)
    # druga warstwa: obie kupki jeszcze raz przemieszane (farba gotowa, bez nowych smug)
    for pile, mixed in ((PILE_ORANGE, MIX_ORANGE), (PILE_VIOLET, MIX_VIOLET)):
        colors['mix'] = mixed
        smears(pile, mixed, ('mix',), 8, start=1.0)
    return S, main


def swirl_strokes(rng):
    """Płukanie pędzla w słoiku (niczego nie rysuje – woda mętnieje): okręgi przy dnie,
    przy zmianie kierunku stuknięcie włosiem o ściankę, a na koniec warstwy
    otarcie pędzla o brzeg słoika. Punkty (x, y, wysokość nad torem przy dnie)."""
    S = []
    none = (0.0, (0, 0, 0), (0, 0, 0))

    def at(r, a, z=0.0):
        return (r * math.cos(a), r * math.sin(a), z)

    def wipe(a):
        # w górę przy ściance, przez krawędź szkła (ok. 0,148 m nad torem) i z powrotem nad środek
        S.append(([at(.030, a), at(.040, a, .05), at(.047, a, .11), at(.052, a, .142),
                   at(.059, a, .153), at(.064, a, .151), at(.050, a + .15, .19), at(.0, a, .21)],) + none)

    main = None
    for i in range(34):
        r, ph = rng.uniform(.022, .032), rng.uniform(0, 6.28)
        sign = 1 if (i // 5) % 2 == 0 else -1
        S.append(([at(r, ph + sign * 2 * math.pi * k / 15.0) for k in range(16)],) + none)
        if i % 5 == 4:                          # kierunek zaraz się zmieni: stuknięcie o szkło
            a = ph + sign * .35
            S.append(([at(r, ph), at(.046, a), at(.030, a + sign * .2)],) + none)
        if i == 23:
            wipe(ph)
            main = len(S)
    wipe(rng.uniform(0, 6.28))
    return S, main


class Stroke(object):
    """Jedno pociągnięcie: ścieżka narzędzia + (opcjonalnie) wstęga farby."""

    def __init__(self, look, frame, spec, kind, lift, order, seed):
        pts, width, color, color2 = spec
        pts = smooth_path(pts)                  # łamana -> gładka krzywa
        self.color = color
        # trzecia współrzędna (opcjonalna): wysokość nad powierzchnią, np. otarcie pędzla o brzeg słoika
        self.path = [frame.point(p[0], p[1], lift + (p[2] if len(p) > 2 else 0.0)) for p in pts]
        self.cum = [0.0]
        for i in range(1, len(self.path)):
            self.cum.append(self.cum[-1] + dist(self.path[i], self.path[i - 1]))
        self.length = self.cum[-1] or 1e-6
        self.node = None
        self.shown = None
        self.wet = None
        self.cursor = 1
        if width > 0:
            self.node, _ = ribbon(frame, pts, width, lift)
            look.apply(self.node, 'stroke', tint=color, tint2=color2, kind=float(kind),
                       strokeLen=self.length, strokeW=width, seed=float(seed), reveal=0.0)
            look.blend(self.node, order)
        self.reveal(0.0)
        self.moisten(1.0)

    def reveal(self, amount):
        if self.node is None or amount == self.shown:
            return
        self.shown = amount
        self.node.visible(amount > 0.0)
        if amount > 0.0:
            self.node.setUniformFloat('reveal', amount)

    def moisten(self, wet):
        """1 = świeża farba (połysk), 0 = sucha."""
        wet = clamp(wet)
        if self.node is not None and wet != self.wet:
            self.node.setUniformFloat('wet', wet)
        self.wet = wet

    def at(self, s):
        """Punkt i kierunek ścieżki w odległości s od początku."""
        s = clamp(s, 0.0, self.length)
        i = self.cursor if self.cum[self.cursor - 1] <= s else 1
        while i < len(self.cum) - 1 and self.cum[i] < s:
            i += 1
        self.cursor = i
        a, b = self.path[i - 1], self.path[i]
        span = (self.cum[i] - self.cum[i - 1]) or 1e-6
        w = (s - self.cum[i - 1]) / span
        # kierunek zmienia się płynnie między sąsiednimi odcinkami
        before = self.path[max(i - 2, 0)]
        after = self.path[min(i + 1, len(self.path) - 1)]
        tangent = lerp3(norm(sub(b, before)), norm(sub(after, a)), w)
        return lerp3(a, b, w), norm(tangent)


DRY_SECONDS = 10.0       # po tylu sekundach świeże pociągnięcie przestaje błyszczeć
ENGAGE_S, RELEASE_S = 1.3, 1.6   # podniesienie narzędzia z miejsca spoczynku i odłożenie
TRIP_S, DAB_S = 1.1, .7          # pędzel: droga z płótna na paletę (i z powrotem) i maczanie w farbie
HOVER, RETOUCH = .006, .0035     # uniesienie (m) w oczekiwaniu na dźwięk: przed pociągnięciem / w dłuższej ciszy w jego trakcie
TOUCH_S = .12            # tyle sekund przed dźwiękiem narzędzie zaczyna opadać na powierzchnię
ROOM_S = .08             # w krótszej resztce dźwięku nie warto już zaczynać pociągnięcia
LEAD_S, TAIL_S = .20, .25        # najdłuższy cichy "rozbieg" przed dźwiękiem i "ogon" po nim (s)
SNAP = 1.3               # pociągnięcie może skończyć się z wcześniejszym gestem, jeśli przyspieszy najwyżej tyle razy
EASE = .2                # o tyle łagodniej narzędzie rusza i staje, niż wynika z samej głośności
PACE_MIN, PACE_MAX = .6, 2.5     # granice tempa (względem równego tempa)
PACE_STEP = 1.3          # z pociągnięcia na pociągnięcie tempo rośnie najwyżej tyle razy


class Station(object):
    """Jedno z czterech miejsc: powierzchnia, narzędzie, dźwięk i powstające dzieło.

    Narzędzie prowadzi niewidzialna dłoń: podnosi je łukiem z miejsca
    spoczynku, pochyla w kierunku ruchu, między pociągnięciami przenosi
    miękką pętlą, a na początku i końcu każdego pociągnięcia zwalnia."""

    def __init__(self, index, key, label, look, frame, specs, main, kind, lift,
                 tool, bristle, work_dir, rest, active_seconds, target=None, pivot=None,
                 length=.30, lean=.30, speed=.15, bend=None, hop=(.014, .11, .05),
                 reach=.25, styles=None, gesture=None, base=None, piles=None,
                 reload_every=0, engage_s=ENGAGE_S):
        """gesture – tryb "jedno pociągnięcie na jeden dźwięk": (prędkość, najkrótsza droga)
        albo (None, 0) – całe pociągnięcie w czasie jednego gestu nagrania;
        base – pociągnięcia gotowe od początku (podmalówka, nie liczą się do postępu);
        piles – {barwa: (czubek, kierunek)}: kupki farby, w które pędzel się macza;
        reload_every – po tylu pociągnięciach pędzel wraca po farbę (0 = tylko przy zmianie barwy);
        engage_s – czas podniesienia narzędzia z miejsca spoczynku.

        speed – prędkość (m/s), przy której narzędzie pochyla się w pełni w stronę ruchu;
        bend – (ugięcie włosia w spoczynku, dodatkowe w ruchu) dla pędzla z make_brush;
        hop – (najniższe, przyrost na metr odstępu, najwyższe) uniesienie przy przelocie;
        reach – największy rozmach pętli przelotu (m); styles – lista (kierunek, obrót
        wokół osi w stopniach), po kolei dla kolejnych pociągnięć (np. szpachelka)."""
        self.index, self.key, self.label = index, key, label
        self.look, self.frame, self.tool, self.bristle = look, frame, tool, bristle
        self.work_dir, self.rest_tip, self.rest_dir = work_dir, rest[0], norm(rest[1])
        self.pivot = pivot
        self.tool_length, self.lean, self.kind = length, lean, kind
        self.speed_ref, self.bend_k, self.hop_k, self.reach = speed, bend, hop, reach
        self.styles = styles
        self.gesture, self.piles, self.reload_every, self.engage_s = gesture, piles, reload_every, engage_s
        self.base = [Stroke(look, frame, spec, kind, lift * .5, 10 + index * 100 + i, i * .53 + index)
                     for i, spec in enumerate(base or [])]
        self.target = target or frame.o          # punkt, na który patrzy uczestnik
        self.strokes = [Stroke(look, frame, spec, kind, lift, 30 + index * 100 + i, i * .37 + index)
                        for i, spec in enumerate(specs)]
        self.main = main
        self.gaps = [dist(self.strokes[i].path[-1], self.strokes[i + 1].path[0])
                     for i in range(len(self.strokes) - 1)] + [0.0]
        self.main_len = sum(s.length for s in self.strokes[:main])
        self.left = [sum(s.length for s in self.strokes[i:main]) for i in range(main)]
        # Tyle czasu grania ma zająć warstwa główna. Miejsce odzywa się dwa razy
        # (orientacja i ćwiczenie) i za każdym razem narzędzie trzeba najpierw podnieść.
        self.full = active_seconds - 2 * ENGAGE_S
        self.budget = self.full * .95
        self.emitter = viz.addGroup()
        self.emitter.setPosition(self.rest_tip)
        self.voice = Voice(key, self.emitter)
        # droga (m) na jednostkę "energii" dźwięku przy równym tempie
        self.unit = self.main_len / (self.budget * self.voice.energy_rate)
        self.fresh = []
        self.reset()

    def reset(self):
        self.i, self.s, self.hop, self.hop_len = 0, 0.0, 0.0, 0.0
        self.seg = None          # trwające pociągnięcie: (koniec, energia na początku, energia, s0, droga, początek albo None)
        self.rush = None         # tryb awaryjny: sekundy na metr (zob. _plan)
        self.rushed = 0
        self.pace = None         # tempo (m na jednostkę "energii") pierwszego planu; nim powstaje druga warstwa
        self.tempo = None        # tempo wyznaczone dla bieżącego pociągnięcia
        self.last = None         # ...i dla poprzedniego
        self.mark = None         # dokładna chwila lądowania po przelocie (czas nagrania)
        self.left_s = None
        self.epoch = self.voice.epoch
        self.drawn = 0.0
        self.worked = 0.0
        self.gain = 0.0
        self.engage = 0.0
        self.level = 0.0
        self.drive = 0.0
        self.clock = 0.0
        self.tip = self.rest_tip
        self.work_tip, self.work_tan = self.strokes[0].at(0.0)
        self.tan = self.work_tan
        self.hop_from = self.hop_to = self.work_tip
        self.hop_out = self.hop_in = (0.0, 0.0, 0.0)
        self.hop_tan = (self.work_tan, self.work_tan)
        self.hop_height = .02
        self.lift = 0.0
        self.prev = None                # poprzednie położenie czubka na torze (do prędkości)
        self.vel = (0.0, 0.0, 0.0)      # wygładzona prędkość czubka (m/s)
        self.bend = 0.0                 # wygładzone ugięcie włosia
        style = self.styles[0] if self.styles else (self.work_dir, 0.0)
        self.style_dir, self.roll = style[0], style[1]
        self.trip, self.trip_state, self.trip_wait = 0.0, None, 0.0   # wyprawa po farbę
        self.picking = self.picked = False   # podniesienie z maczaniem w farbie po drodze
        self.loaded = None              # barwa farby na pędzlu
        self.since_load = 0             # pociągnięcia od ostatniego maczania
        self.duck = 1.0                 # ściszenie dźwięku w czasie wyprawy po farbę
        for stroke in self.strokes:
            stroke.reveal(0.0)
            stroke.moisten(1.0)
        for stroke in self.base:
            stroke.reveal(1.0)
            stroke.moisten(0.0)
        self.fresh = []
        self._colour()
        self._pose(0.0, 0.0)

    def progress(self):
        return clamp(self.drawn / self.main_len)

    def _colour(self):
        if self.bristle is None:
            return
        if self.piles is not None:              # pędzel ma kolor farby, w której był maczany
            self.bristle.setUniformFloat('tint', list(self.loaded or (.9, .9, .85)))
        elif self.i < len(self.strokes):
            self.bristle.setUniformFloat('tint', list(self.strokes[self.i].color))

    def _pose(self, lift, dt):
        e = self.engage
        home_tip, home_dir, to_tip, to_dir, e = self._ends(e)
        turn = smootherstep(0.0, .75, e)        # najpierw narzędzie unosi się i obraca...
        go = smootherstep(.12, 1.0, e)          # ...potem płynie nad powierzchnię
        frame = self.frame
        n = frame.n
        # prędkość czubka na torze: od niej zależy pochylenie i ugięcie włosia
        if dt > 0 and self.prev is not None:
            v = sub(self.work_tip, self.prev)
            if math.sqrt(dot(v, v)) / dt < 3.0:     # skok (reset, pauza) to nie ruch dłoni
                v = tuple(c / dt for c in v)
                self.vel = lerp3(self.vel, v, 1.0 - math.exp(-dt * 10.0))
        self.prev = self.work_tip
        speed = math.sqrt(dot(self.vel, self.vel))
        drag = smoothstep(0.0, self.speed_ref, speed)
        # kąt trzymania: dla szpachelki inny przy rozcieraniu, inny przy zbieraniu farby
        if self.styles:
            want = self.styles[min(self.i, len(self.strokes) - 1) % len(self.styles)]
            k = 1.0 - math.exp(-dt * 4.0)
            self.style_dir = norm(lerp3(self.style_dir, want[0], k))
            self.roll += (want[1] - self.roll) * k
        # pochylenie idzie za wygładzonym kierunkiem ruchu – tym mocniej, im szybszy ruch
        self.tan = lerp3(self.tan, self.work_tan, 1.0 - math.exp(-dt * 7.0))
        if self.pivot is not None:
            work_dir = norm(sub(self.pivot, self.work_tip))
        else:
            work_dir = norm(add(self.style_dir, self.tan, self.lean * (.35 + .65 * drag)))
        # drobny, powolny, niepowtarzalny ruch dłoni – narzędzie nigdy nie jest sztywne jak maszyna
        t, k = self.clock, .022 * e
        work_dir = add(work_dir, frame.r, k * wander(t * .9, self.index * 3.0))
        work_dir = norm(add(work_dir, frame.u, k * wander(t * .8, self.index * 3.0 + 1.0)))
        self.lift += (lift - self.lift) * (1.0 - math.exp(-dt * 25.0))
        arc = math.sin(math.pi * go)
        if to_tip is None:                      # z miejsca spoczynku (albo z palety) do pracy
            tip = lerp3(home_tip, add(self.work_tip, n, self.lift), go)
            tip = add(add(tip, n, .05 * arc), UP, .035 * arc)
            direction = slerp(home_dir, work_dir, turn)
        else:                                   # z miejsca spoczynku do kupki farby na palecie
            tip = add(lerp3(home_tip, to_tip, go), UP, .08 * arc)
            direction = slerp(home_dir, to_dir, turn)
            go = 0.0
        self.tip = tip
        if self.bend_k is not None:
            self._bend(tip, direction, drag, go, dt)
        else:
            self.tool.setPosition(tip)
            self.tool.lookAt(add(tip, direction), self.roll * turn)
        self.emitter.setPosition(tip)
        self.look.tool_shadow(self.index, tip, add(tip, direction, self.tool_length))

    def _bend(self, tip, direction, drag, go, dt):
        """Pędzel z make_brush: dolna część włosia ugina się, gdy pędzel dotyka
        powierzchni (albo jest w wodzie) – mocniej w ruchu – i kładzie się w stronę,
        w którą pędzel jest ciągnięty; trzonek idzie dalej swoim kierunkiem."""
        n = self.frame.n
        if self.pivot is not None:              # słoik: włosie pracuje, póki jest pod wodą
            depth = dot(sub(tip, self.frame.o), n)
            contact = go * (1.0 - smoothstep(.09, .115, depth))
        else:                                   # płótno: dotyk = brak uniesienia
            contact = go * (1.0 - smoothstep(0.0, .004, self.lift))
        rest, more = self.bend_k
        want = contact * (rest + more * drag)
        # szybko się ugina, trochę wolniej prostuje (sprężyste włosie)
        rate = 18.0 if want > self.bend else 11.0
        self.bend += (want - self.bend) * (1.0 - math.exp(-dt * rate))
        # w płaszczyźnie powierzchni: kierunek ruchu, a bez ruchu – rzut trzonka
        flat = add(direction, n, -dot(direction, n))
        flat = norm(flat) if dot(flat, flat) > 1e-8 else self.frame.u
        v = add(self.vel, n, -dot(self.vel, n))
        if dot(v, v) > 1e-8:
            flat = norm(lerp3(flat, norm(v), drag))
        low = slerp(direction, norm(add(flat, n, .30)), self.bend)
        brush = self.tool
        knee = add(tip, low, brush.knee)
        brush.low.setPosition(tip)
        brush.low.lookAt(add(tip, low))
        brush.upper.setPosition(knee)
        brush.upper.lookAt(add(knee, direction))

    def update(self, dt, active, left=None):
        """dt – upływ czasu (ćwiczenia; w pauzie i po zakończeniu – rzeczywisty);
        active – czy to miejsce teraz gra; left – ile sekund grania zostało mu jeszcze
        na warstwę główną (None: nie dotyczy – np. etap własnej kotwicy)."""
        self.left_s = left
        step = dt / FADE_IN_S if active else -dt / FADE_OUT_S
        self.gain = clamp(self.gain + step)
        if self.piles is not None and active and self.engage <= 0.0 and dt > 0:
            self.picking, self.picked = True, False     # podnosi pędzel i po drodze macza go w farbie
        self.engage = clamp(self.engage + (dt / self.engage_s if active else -dt / RELEASE_S))
        if self.picking:
            if self.engage >= .5 and not self.picked:
                self.picked = True
                self._load()
            if self.engage >= 1.0 or self.engage <= 0.0:
                self.picking = False
        self._trip_update(dt, active)
        self.clock += dt
        # w czasie wyprawy po farbę dźwięk płótna cichnie (nagranie biegnie dalej po cichu)
        want = 0.0 if self.trip_state in ('out', 'dab') else 1.0
        self.duck += (want - self.duck) * (1.0 - math.exp(-dt * 6.0))
        self.voice.volume(self.gain * self.duck)
        self.voice.advance(dt, active)
        # kręgi na wodzie idą za głośnością nagrania (dwa stopnie wygładzania)
        target = self.voice.level() if active else 0.0
        self.level += (target - self.level) * min(1.0, dt * 22.0)
        self.drive += (self.level - self.drive) * min(1.0, dt * 16.0)
        lift = 0.0
        if active and dt > 0:
            ready = self.engage >= 1.0 and self.trip_state is None
            lift = self._work_gesture(dt, ready) if self.gesture else self._work(dt, ready)
        else:
            if self.gesture and self.seg is not None:
                self._next_stroke()             # przerwane pociągnięcie zostaje takie, jakie jest
            self.seg = self.mark = None
        self._dry(dt)
        self._pose(lift, dt)

    # -- farba na pędzlu -------------------------------------------------
    def _pile(self, color):
        """Kupka farby najbliższa barwie pociągnięcia: (barwa kupki, czubek, kierunek)."""
        best = min(self.piles, key=lambda c: sum((c[k] - color[k]) ** 2 for k in range(3)))
        return (best,) + tuple(self.piles[best])

    def _want(self):
        """Barwa pociągnięcia, które pędzel ma teraz zrobić."""
        return self.strokes[min(self.i, len(self.strokes) - 1)].color

    def _ends(self, e):
        """Między jakimi pozami płynie narzędzie: (skąd czubek, kierunek, dokąd czubek,
        kierunek, postęp). "Dokąd" = None oznacza: do pracy na powierzchni."""
        if self.piles is None:
            return self.rest_tip, self.rest_dir, None, None, e
        _, tip, direction = self._pile(self._want())
        # maczanie: czubek zatacza w farbie małe kółka
        w = .005 * smoothstep(0.0, .3, self.trip if self.trip > 0 else 1.0 - abs(e - .5) * 4.0)
        tip = add(tip, (math.cos(self.clock * 7.0) * w, 0.0, math.sin(self.clock * 7.0) * w))
        if self.trip > 0.0:
            return tip, direction, None, None, min(e, 1.0 - self.trip)
        if self.picking:
            if e < .5:
                return self.rest_tip, self.rest_dir, tip, direction, e / .5
            return tip, direction, None, None, (e - .5) / .5
        return self.rest_tip, self.rest_dir, None, None, e

    def _load(self):
        self.loaded = self._pile(self._want())[0]
        self.since_load = 0
        self._colour()

    def _needs_load(self):
        if self.piles is None or self.i >= len(self.strokes):
            return False
        if self._pile(self._want())[0] != self.loaded:
            return True
        return self.reload_every > 0 and self.since_load >= self.reload_every

    def _trip_update(self, dt, active):
        """Wyprawa po farbę: z płótna na paletę (TRIP_S), maczanie (DAB_S), z powrotem."""
        if self.trip_state is None:
            return
        if not active:                          # kotwica się skończyła: pędzel wraca od razu
            self.trip = max(0.0, self.trip - dt / TRIP_S)
            if self.trip <= 0.0:
                self.trip_state = None
            return
        if self.trip_state == 'out':
            self.trip = min(1.0, self.trip + dt / TRIP_S)
            if self.trip >= 1.0:
                self.trip_state, self.trip_wait = 'dab', DAB_S
                self._load()
                # wróci prosto na początek następnego pociągnięcia
                self.work_tip, self.work_tan = self.strokes[self.i].at(0.0)
                self.hop = 0.0
        elif self.trip_state == 'dab':
            self.trip_wait -= dt
            if self.trip_wait <= 0.0:
                self.trip_state = 'back'
        else:
            self.trip = max(0.0, self.trip - dt / TRIP_S)
            if self.trip <= 0.0:
                self.trip_state = None

    # -- tryb gestów: jedno pociągnięcie na jeden dźwięk ------------------
    def _stroke(self, i):
        """Pociągnięcie nr i; po ostatnim narzędzie dalej pracuje po wcześniejszych
        (sam ruch, bez nowej farby). Zwraca (pociągnięcie, czy nowe)."""
        n = len(self.strokes)
        if i < n:
            return self.strokes[i], True
        tail = min(12, n)
        return self.strokes[n - tail + (i - n) % tail], False

    def _next_stroke(self):
        stroke, real = self._stroke(self.i)
        if real and stroke.node is not None:
            stroke.reveal(max(self.s, 1e-4) / stroke.length if self.s < stroke.length else 1.0)
        self.seg, self.s = None, 0.0
        self.i += 1
        self.since_load += 1
        if self.piles is None:
            self._colour()

    def _begin_hop(self, u):
        """Przelot do początku następnego pociągnięcia – zdąży przed następnym dźwiękiem."""
        voice = self.voice
        start, into = self._stroke(self.i)[0].at(0.0)
        gap = dist(self.work_tip, start)
        if gap < .002:
            self.hop = 0.0
            return
        a = voice.span(voice.index(u + .01, ROOM_S))[0]
        need = clamp(.10 + gap, .12, .55)
        self.hop = self.hop_len = clamp(a - u - .03, .10, max(.12, need * 1.8))
        out = self.work_tan
        low, per_m, high = self.hop_k
        self.hop_height = clamp(low + per_m * gap, low, high)
        reach = clamp(gap, .02, max(.02, self.reach)) * .8
        self.hop_from, self.hop_to, self.hop_tan = self.work_tip, start, (out, into)
        self.hop_out, self.hop_in = add((0, 0, 0), out, reach), add((0, 0, 0), into, reach)

    def _work_gesture(self, dt, ready):
        """Każdy gest nagrania to jedno pociągnięcie: narzędzie dotyka powierzchni, gdy
        dźwięk się zaczyna, sunie tym szybciej, im głośniej, i odrywa się, gdy cichnie.
        Między gestami przelatuje do następnego pociągnięcia (albo jedzie po farbę)."""
        voice = self.voice
        if voice.epoch != self.epoch:           # pętla zaczęła się od nowa (np. po pauzie)
            self.epoch = voice.epoch
            if self.seg is not None:
                self._next_stroke()
        if not ready:
            return HOVER
        u = voice.now() + SYNC_SHIFT
        stroke, real = self._stroke(self.i)
        if self.hop > 0.0:                      # przelot do początku następnego pociągnięcia
            if dt < self.hop:
                self.hop -= dt
                k = 1.0 - self.hop / self.hop_len
                w = k + (smootherstep(0.0, 1.0, k) - k) * .7
                self.work_tip = hermite(self.hop_from, self.hop_out, self.hop_to, self.hop_in, w)
                self.work_tan = lerp3(self.hop_tan[0], self.hop_tan[1], w)
                return self.hop_height * math.sin(math.pi * k) ** 2 + HOVER * k
            self.hop = 0.0
            self.work_tip, self.work_tan = self.hop_to, self.hop_tan[1]
        if self.seg is None:
            if dist(self.work_tip, stroke.at(0.0)[0]) > .003:
                self._begin_hop(u)              # np. po przerwanej kotwicy: najpierw na początek
                return HOVER
            a, b = voice.span(voice.index(u, ROOM_S))
            if u < a:                           # czeka tuż nad powierzchnią, opada przed dźwiękiem
                return HOVER * smoothstep(0.0, TOUCH_S, a - u)
            speed, shortest = self.gesture
            length = stroke.length
            if speed is not None:
                length = clamp(speed * (b - a), min(shortest, stroke.length), stroke.length)
            if u > a + .02:                     # spóźnione wejście: krótsze pociągnięcie
                length *= clamp((b - u) / max(b - a, 1e-3), .3, 1.0)
            e0 = voice.energy(u)
            self.seg = (b, e0, max(1e-6, voice.energy(b) - e0), length)
            if real and self.kind != 1 and stroke.node is not None and stroke not in self.fresh:
                stroke.moisten(1.0)
                self.fresh.append(stroke)
        end, e0, energy, length = self.seg
        at = min(u, end)
        k = clamp((voice.energy(at) - e0) / energy)
        s = length * (k + (smoothstep(0.0, 1.0, k) - k) * EASE)
        if real:
            self.drawn += max(0.0, s - self.s)
            stroke.reveal(max(s, 1e-4) / stroke.length)
        self.s = s
        self.work_tip, self.work_tan = stroke.at(s)
        if u >= end:                            # koniec dźwięku: narzędzie się odrywa
            self._next_stroke()
            if self._needs_load():
                self.trip_state = 'out'         # po farbę na paletę
            else:
                self._begin_hop(u)
            return 0.0
        # w krótkiej ciszy w środku gestu narzędzie lekko się unosi
        return RETOUCH * (1.0 - voice.nearness(at)) ** 2

    def _dry(self, dt):
        current = self.strokes[self.i] if self.i < len(self.strokes) else None
        for stroke in self.fresh[:]:
            if stroke is current:
                continue
            stroke.moisten(stroke.wet - dt / DRY_SECONDS)
            if stroke.wet <= 0.0:
                self.fresh.remove(stroke)

    def _travel(self, i):
        """Najkrótszy spokojny przelot (s) po pociągnięciu nr i do początku następnego."""
        return clamp(.10 + self.gaps[i], .12, .55) if i + 1 < len(self.strokes) else .3

    def _start_hop(self, stroke, u):
        """Przelot od końca skończonego pociągnięcia (nr self.i, chwila u) do początku
        następnego. Narzędzie ląduje wtedy, gdy następne pociągnięcie ma się zacząć –
        nie wcześniej, niż pozwala spokojny przelot, i bez zbędnego ociągania."""
        end, out = stroke.at(stroke.length)
        self.work_tip = self.hop_from = self.hop_to = end
        need = wait = self._travel(self.i)
        if self.i + 1 < len(self.strokes):
            self.i += 1                         # plan dotyczy już następnego pociągnięcia
            self.tempo = self._plan(u)
            if self.rush is None:
                wait = self._slot(u + need, self.strokes[self.i].length, self.tempo, self.i)[0] - u
            else:
                need = wait = need * .6
            self.i -= 1
        self.hop = self.hop_len = max(need, min(wait, need * 1.8 + .1))
        self.hop_tan = (out, out)
        self.hop_out = self.hop_in = (0.0, 0.0, 0.0)
        gap = self.gaps[self.i]
        low, per_m, high = self.hop_k
        self.hop_height = clamp(low + per_m * gap, low, high)
        if self.i + 1 < len(self.strokes):
            start, into = self.strokes[self.i + 1].at(0.0)
            # pętla: narzędzie wychodzi w kierunku ruchu i wchodzi w kierunku następnego
            reach = clamp(gap, .02, max(.02, self.reach)) * .8
            self.hop_to, self.hop_tan = start, (out, into)
            self.hop_out, self.hop_in = add((0, 0, 0), out, reach), add((0, 0, 0), into, reach)

    def _window(self, u, length, pace, i):
        """Kiedy skończyć pociągnięcie zaczęte w chwili u (czas nagrania);
        zwraca też, jaka część należnej mu "energii" dźwięku się w tym zmieści.

        Pociągnięciu należy się tyle "energii", ile wynika z jego długości i tempa.
        Kończymy je tam, gdzie kończy się gest najbliższy temu przydziałowi –
        narzędzie odrywa się wtedy razem z dźwiękiem. Tylko w długim, nieprzerwanym
        dźwięku (np. szkicowanie) pociągnięcie kończy się w jego trakcie, jeśli
        zostanie go jeszcze dość na następne."""
        voice = self.voice
        need = max(1e-9, length / pace)
        e0 = voice.energy(u)
        m = voice.index(u)
        last = None
        for _ in range(24):
            end = voice.span(m)[1]
            got = voice.energy(end) - e0
            if got >= need:
                break
            last, m = (end, got), m + 1
        else:
            return end, 1.0
        travel = self._travel(i)
        if last is not None:
            # wcześniejszy koniec gestu – z cichym "ogonem": po dźwięku narzędzie jeszcze chwilę sunie
            early, part = last
            pause = voice.span(m)[0] - early
            tail = min(TAIL_S, pause - travel - TOUCH_S)
            if tail > 0.0:
                early = min(early + tail, voice.when(e0 + need))
                part = voice.energy(early) - e0
            last = (early, part)
        over = got / need                       # tyle razy wolniej, jeśli skończy z tym gestem
        under = need / max(last[1], 1e-9) if last is not None else 1e9     # tyle razy szybciej z wcześniejszym
        a, b = voice.span(m)
        cut = voice.when(e0 + need)
        if u >= a or cut - a >= max(.12, .3 * (b - a)):
            # należna "energia" kończy się w głębi gestu
            if over > 1.35 and under > SNAP and voice.sound_until(cut) - cut - travel >= ROOM_S + .07:
                return cut, 1.0                 # ...i zostanie go dość na następne pociągnięcie
            if under < over and under <= SNAP:
                end, got = last
        elif under <= SNAP + .2:
            end, got = last                     # ...albo tuż na jego początku: lepiej skończyć przed nim
        return end, got / need

    def _slot(self, u, length, pace, i):
        """Początek i koniec pociągnięcia nr i, jeśli narzędzie jest gotowe w chwili u.

        Zwykle zaczyna się ono razem z najbliższym dźwiękiem. Gdy dźwięk jest na nie
        za krótki, narzędzie dotyka powierzchni odrobinę wcześniej i rusza powoli,
        po cichu – nie musi potem gnać."""
        voice = self.voice
        onset = voice.span(voice.index(u, ROOM_S))[0]
        start = max(u, onset)
        end, share = self._window(start, length, pace, i)
        if share < .97 and onset > u:
            start = max(u, onset - LEAD_S)
            end = self._window(start, length, pace, i)[0]
        return start, end

    def _finish(self, u, pace):
        """Chwila (czas nagrania), w której przy tempie `pace` skończy się warstwa główna."""
        end = u
        for i in range(self.i, self.main):
            length = self.strokes[i].length - (self.s if i == self.i else 0.0)
            start, end = self._slot(u, length, pace, i)
            u = end + self._travel(i)
        return end

    def _solve(self, u, deadline):
        """Najspokojniejsze tempo, przy którym warstwa główna skończy się przed `deadline`."""
        lo, hi = PACE_MIN * self.unit, PACE_MAX * self.unit
        if self._finish(u, lo) <= deadline:
            return lo
        if self._finish(u, hi) <= deadline:
            for _ in range(9):
                mid = (lo + hi) * .5
                if self._finish(u, mid) <= deadline:
                    hi = mid
                else:
                    lo = mid
        return hi

    def _plan(self, u):
        """Tempo (m na jednostkę "energii") dla następnego pociągnięcia: najspokojniejsze,
        przy którym warstwa główna zdąży powstać w czasie, jaki jej został. Liczone od
        nowa przy każdym pociągnięciu – stąd łagodne nadrabianie po pauzie albo
        cichszym fragmencie."""
        self.rush = None
        if self.i >= self.main or self.left_s is None:
            return self.pace or self.unit       # druga warstwa (albo czas nieznany): bez pośpiechu
        left = self.left_s
        pace = self._solve(u, u + max(0.0, left - .05 * self.full))
        if self.last is not None and pace > self.last * PACE_STEP:
            # nagły zryw byłby gorszy niż drobne spóźnienie: do końca występu jest jeszcze zapas
            calm = self.last * PACE_STEP
            hard = u + max(0.0, left - .4)
            pace = calm if self._finish(u, calm) <= hard else min(pace, self._solve(u, hard))
        self.last = pace
        if self.pace is None:
            self.pace = pace                    # tym tempem powstanie potem druga warstwa
        # Wyjście awaryjne (np. kilka pauz pod koniec występu): gdy nawet najszybsze tempo
        # w takt dźwięku nie wystarczy, narzędzie kończy warstwę główną równym krokiem,
        # nie czekając na dźwięk – dzieło ma pierwszeństwo.
        if pace >= PACE_MAX * self.unit * .999 and self._finish(u, pace) > u + max(0.0, left - .2):
            hops = .6 * sum(self._travel(k) for k in range(self.i, self.main - 1))
            todo = self.left[self.i] - self.s
            self.rush = max(max(.3, left - .3 - hops) / max(todo, 1e-6), self.full / (4.0 * self.main_len))
            self.rushed += 1
        return pace

    def _work(self, dt, ready):
        """Posuń pracę o dt sekund; zwraca uniesienie narzędzia nad powierzchnią.

        Ruch jest przypięty do nagrania, nie do licznika klatek: narzędzie dotyka
        powierzchni, gdy zaczyna się dźwięk, sunie tym szybciej, im jest głośniej,
        i odrywa się, gdy dźwięk cichnie. ready – narzędzie jest już nad
        powierzchnią (skończyło drogę z miejsca spoczynku)."""
        voice = self.voice
        if self.i >= len(self.strokes):
            return .012                         # dzieło skończone: narzędzie czeka tuż nad nim
        if voice.epoch != self.epoch:           # pętla zaczęła się od nowa (np. po pauzie)
            self.epoch, self.seg, self.tempo, self.mark, self.rush = voice.epoch, None, None, None, None
        if ready:
            self.worked += dt
        u = voice.now() + SYNC_SHIFT
        stroke = self.strokes[self.i]
        if self.hop > 0.0:                      # przelot do początku następnego pociągnięcia
            if not ready:
                return HOVER
            hover = 0.0
            if self.rush is None:
                hover = HOVER * smoothstep(0.0, TOUCH_S, self._slot(u, stroke.length, self.tempo or self.unit, self.i)[0] - u)
            if dt < self.hop:
                self.hop -= dt
                k = 1.0 - self.hop / self.hop_len
                w = k + (smootherstep(0.0, 1.0, k) - k) * .7
                self.work_tip = hermite(self.hop_from, self.hop_out, self.hop_to, self.hop_in, w)
                self.work_tan = lerp3(self.hop_tan[0], self.hop_tan[1], w)
                return self.hop_height * math.sin(math.pi * k) ** 2 + hover * k
            # wylądowało w trakcie tej klatki: zapamiętaj dokładną chwilę (tempo nie zależy od liczby klatek)
            self.mark, self.hop = u - (dt - self.hop), 0.0
            self.work_tip, self.work_tan = self.hop_to, self.hop_tan[1]
        if self.seg is None:
            # czeka tuż nad powierzchnią; opada na nią, gdy zbliża się jego dźwięk
            if self.tempo is None:
                self.tempo = self._plan(u)
            todo = stroke.length - self.s
            base = u if self.mark is None else self.mark
            if self.rush is None:
                start, end = self._slot(base, todo, self.tempo, self.i)
            else:
                start, end = base, base + max(.06, todo * self.rush)
            if not ready or u < start:
                return HOVER * smoothstep(0.0, TOUCH_S, start - u)
            self.mark = None
            e0 = voice.energy(start)
            self.seg = (end, e0, max(1e-6, voice.energy(end) - e0), self.s, todo,
                        None if self.rush is None else start)
            if self.kind != 1 and stroke.node is not None and stroke not in self.fresh:
                stroke.moisten(1.0)
                self.fresh.append(stroke)
        end, e0, energy, s0, todo, timed = self.seg
        at = min(u, end)
        if timed is None:
            k = clamp((voice.energy(at) - e0) / energy)
        else:                                   # awaryjnie: równym krokiem, niezależnie od dźwięku
            k = clamp((at - timed) / (end - timed))
        s = min(stroke.length, s0 + todo * (k + (smoothstep(0.0, 1.0, k) - k) * EASE))
        self.drawn += max(0.0, s - self.s)
        self.s = s
        stroke.reveal(s / stroke.length)
        self.work_tip, self.work_tan = stroke.at(s)
        if u >= end:                            # koniec pociągnięcia: narzędzie się odrywa
            self.seg = self.tempo = None
            stroke.reveal(1.0)
            self.s = 0.0
            self._start_hop(stroke, end)
            self.hop = max(1e-4, self.hop - (u - end))   # przelot zaczął się dokładnie z końcem pociągnięcia
            self.i += 1
            self._colour()
            return 0.0
        # w dłuższej ciszy w środku pociągnięcia narzędzie lekko się unosi
        return RETOUCH * (1.0 - voice.nearness(at)) ** 2 if timed is None else 0.0


# ---------------------------------------------------------------------------
# Scena: pracownia
# ---------------------------------------------------------------------------
def tool_group(look):
    group = viz.addGroup()
    group.setParent(look.root)
    return group


class Brush(object):
    """Pędzel z dwóch części ustawianych osobno (zob. Station._bend): dolna połowa
    włosia (od czubka do „kolana”) i reszta – górna połowa włosia, skuwka, trzonek."""
    knee = .015                                 # długość dolnej, uginającej się części włosia

    def __init__(self, low, upper):
        self.low, self.upper = low, upper


class Uniforms(object):
    """Ustawia ten sam uniform na kilku węzłach (kolor farby na obu częściach włosia)."""

    def __init__(self, nodes):
        self.nodes = nodes

    def setUniformFloat(self, name, value):
        for node in self.nodes:
            node.setUniformFloat(name, value)


def make_brush(look, length=.30, handle=(.16, .25, .42)):
    """Pędzel wzdłuż osi +Z, czubek włosia w (0, 0, 0) dolnej części; górna część
    zaczyna się w „kolanie” (Brush.knee)."""
    low, upper = tool_group(look), tool_group(look)
    k, r = Brush.knee, lambda z: .0025 + (.0085 - .0025) * z / .028
    hair = (.9, .9, .85)
    # części zachodzą na siebie o 2 mm, żeby przy ugięciu nie było szpary
    b1 = look.solid(Shape().tube((0, 0, 0), (0, 0, k + .002), .0025, r(k + .002), 8),
                    hair, parent=low)
    b2 = look.solid(Shape().tube((0, 0, -.002), (0, 0, .028 - k), r(k - .002), .0085, 8),
                    hair, parent=upper)
    look.solid(Shape().tube((0, 0, .028 - k), (0, 0, .062 - k), .0085, .0075, 8),
               (.62, .62, .64), parent=upper, gloss=.6)
    look.solid(Shape().tube((0, 0, .062 - k), (0, 0, length - k), .0072, .0042, 8),
               handle, parent=upper, gloss=.25)
    return Brush(low, upper), Uniforms([b1, b2])


def make_pencil(look):
    group = tool_group(look)
    look.solid(Shape().tube((0, 0, 0), (0, 0, .008), .0006, .0018, 6), GRAPHITE, parent=group)
    look.solid(Shape().tube((0, 0, .008), (0, 0, .024), .0018, .0040, 6),
               (.80, .64, .44), parent=group)
    look.solid(Shape().tube((0, 0, .024), (0, 0, .175), .0040, .0040, 6),
               (.55, .14, .12), parent=group, gloss=.3)
    return group, None


def make_knife(look):
    group = tool_group(look)
    x, y, z = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
    look.solid(Shape().box((0, 0, .045), x, y, z, .024, .0016, .09),
               (.70, .71, .73), parent=group, gloss=.9)
    look.solid(Shape().tube((0, 0, .09), (0, .018, .125), .003, .004, 6),
               (.62, .62, .64), parent=group, gloss=.6)
    look.solid(Shape().tube((0, .018, .125), (0, .018, .235), .009, .0075, 8),
               WOOD, 3, parent=group)
    return group, None


def add_model(path):
    """Model z pliku, cieniowany przez vizfx. Wbudowane światło otoczenia vizfx to jasny dzień –
    w nocnej pracowni przyciemniamy je na każdym modelu."""
    model = vizfx.addChild(path)
    model.setUniformFloat('vizfx_EnvironmentScale', ROOM_ENV)
    return model


class Studio(object):
    def __init__(self):
        rng = random.Random(SEED)
        try:
            viz.MainView.getHeadLight().disable()
        except Exception as exc:
            print('Headlight:', exc)
        viz.clearcolor(.01, .01, .015)

        # Cztery powierzchnie robocze
        self.canvas = Frame(CANVAS_POSE[0], (0, 0, -1), CANVAS_POSE[1])
        toward = lambda q: (-q[0], 0.0, -q[2])          # poziomo w stronę widza
        self.board = Frame(BOARD_POSE[0], toward(BOARD_POSE[0]), BOARD_POSE[1])
        self.jar = Frame(JAR_POS, (0, 0, -1), 90.0)
        self.palette = Frame(PALETTE_POS, toward(PALETTE_POS), 68.0)
        jar_light = add(self.jar.o, (-.12, .34, -.16))
        work_lights = [self.canvas.point(0, 0, .40), self.board.point(0, 0, .36),
                       jar_light, self.palette.point(0, 0, .36)]
        self.look = look = Look(work_lights)

        self._room()
        self._easel()
        self._drawing_table()
        self._side_table()
        self._stool()
        self._lamp()
        self._props()
        self._air(rng)
        look.compile()          # meble zgłosiły już bryły rzucające cień

        guided = PREVIEW_S - 1.0 + GUIDED_S - FADE_OUT_S
        c, b, j, p = self.canvas, self.board, self.jar, self.palette
        brush, bristle = make_brush(look)
        base, specs, main = painting_strokes(rng)
        # pędzel macza się w kupkach farby zmieszanych szpachelką (trzonek ku widzowi, w górę)
        dab = p.vector(.30, -.70, .65)
        piles = {MIX_ORANGE: (p.point(PILE_ORANGE[0], PILE_ORANGE[1], .004), dab),
                 MIX_VIOLET: (p.point(PILE_VIOLET[0], PILE_VIOLET[1], .004), dab)}
        canvas = Station(0, 'pedzel', 'pędzel na płótnie', look, c, specs, main, 0, .0016,
                         brush, bristle, c.vector(.35, -.38, .86),
                         (c.point(-.24, -.452, .040), c.r), guided, length=.30, lean=.34,
                         speed=.15, bend=(.15, .45), gesture=(None, 0.0), base=base,
                         piles=piles, reload_every=10, engage_s=2.6)
        specs, main = sketch_strokes(rng)
        sketch = Station(1, 'olowek', 'ołówek na papierze', look, b, specs, main, 1, .0036,
                         make_pencil(look)[0], None, b.vector(.42, -.42, .80),
                         (b.point(-.16, -.292 if DRAWING_TABLE_PATH else -.262, .024), b.r), guided, length=.175,
                         lean=.12, speed=.08, hop=(.003, .10, .04))
        specs, main = swirl_strokes(rng)
        rinse, rinse_bristle = make_brush(look, .27, (.50, .16, .14))
        water = Station(2, 'woda', 'woda w słoiku', look, j, specs, main, 0, .012,
                        rinse, rinse_bristle, UP, self._jar_rest(), guided,
                        target=add(j.o, UP, .08), pivot=add(j.o, (.012, .30, -.008)),
                        length=.27, speed=.12, bend=(.10, .35), hop=(.004, .05, .012), reach=.05)
        specs, main = palette_strokes(rng)
        knife = Station(3, 'paleta', 'szpachelka na palecie', look, p, specs, main, 2, .0045,
                        make_knife(look)[0], None, p.vector(.50, -.62, .50),
                        (p.point(.115, -.105, .004), p.vector(-.96, .12, .05)), guided,
                        length=.235, lean=.38, speed=.10, gesture=(None, 0.0),
                        # na zmianę: rozcieranie płasko przyłożonym ostrzem i zbieranie farby pod większym kątem
                        styles=[(p.vector(.55, -.72, .20), 0.0), (p.vector(.45, -.55, .62), 30.0)])
        self.stations = [canvas, sketch, water, knife]
        self.time = 0.0
        self.pulse = 9.0        # sekundy od ostatniego zaznaczonego powrotu uwagi
        self.spin = 0.0         # prędkość kątowa wody w słoiku (rad/s)
        self.swirl = 0.0        # kąt, o jaki woda się już obróciła
        self.brush_angle = None

    # -- pokój -------------------------------------------------------------
    def _room(self):
        self.room_lights = None
        if ROOM_MODEL:
            path = os.path.join(HERE, ROOM_MODEL)
            if vizfx is not None and os.path.exists(path):
                self._room_model(path)
                return
            print('POKÓJ: brak vizfx albo pliku %s – używam pokoju z kodu' % path)
        self._room_code()

    def _room_model(self, path):
        """Pokój z pliku glTF, cieniowany przez vizfx: lampa, księżyc i światła robocze."""
        look = self.look
        room = add_model(path)
        room.setEuler([ROOM_POSE['yaw'], 0, 0])
        room.setPosition(list(ROOM_POSE['pos']))
        vizfx.setAmbientColor([0.0, 0.0, 0.0])     # światło rozproszone liczy ROOM_EFFECT
        # zestaw modułowy: zapasowe ścianki leżą obok pokoju – chowamy wszystko poza nim;
        # szyby (lambert14) nie rzucają cienia, żeby księżyc wpadał przez okna
        lo, hi = (-ROOM_X - .3, -.1, ROOM_Z0 - .3), (ROOM_X + .3, ROOM_H + .3, ROOM_Z1 + .3)
        for name in room.getNodeNames():
            if name == os.path.basename(path):
                continue
            try:
                part = room.getChild(name)
                sx, sy, sz, cx, cy, cz = part.getBoundingBox(viz.ABS_GLOBAL)
            except Exception:
                continue
            size, mid = (sx, sy, sz), (cx, cy, cz)
            if any(mid[i] + size[i] * .5 < lo[i] or mid[i] - size[i] * .5 > hi[i] for i in range(3)):
                part.visible(False)
            elif 'lambert14' in name:
                part.disable(viz.SHADOW_CASTING)
        self.room = room
        # widok za oknem: jedna płaszczyzna za całą ścianą z oknami (drewno i papier ją zasłaniają)
        zc, zh = .5 * (ROOM_Z0 + ROOM_Z1), .5 * (ROOM_Z1 - ROOM_Z0)
        outside = look.solid(Shape().rect((-ROOM_X - .12, ROOM_H * .5, zc), (0.0, 0.0, 1.0), UP,
                                          zh, ROOM_H * .5, unit=True), (1, 1, 1), 5)
        look.window_view(outside)
        outside.disable(viz.SHADOW_CASTING)
        # lampę dla modeli dodaje Look.compile() (ROOM_EFFECT)
        # księżyc: światło kierunkowe wpadające przez szyby (cień rzucają ściany i szprosy)
        d = norm(MOON_DIR)
        moon = vizfx.addDirectionalLight(shadow=viz.SHADOW_DEPTH_MAP,
                                         euler=[math.degrees(math.atan2(-d[0], -d[2])),
                                                math.degrees(math.asin(d[1])), 0])
        moon.color([c / max(MOON_COLOR) for c in MOON_COLOR])
        moon.setIntensity(ROOM_MOON)
        # światła robocze: grające miejsce jaśnieje też na podłodze
        work = []
        for p in look.work_lights:
            w = vizfx.addPointLight(pos=list(p))
            w.color([1.0, .80, .56])
            w.quadraticAttenuation(9.0)
            w.setIntensity(0.0)
            work.append(w)
        self.room_lights = work

    def _room_code(self):
        look = self.look
        x, z0, z1, h = ROOM_X, ROOM_Z0, ROOM_Z1, ROOM_H
        zc, zh = .5 * (z0 + z1), .5 * (z1 - z0)
        X, Y, Z = (1.0, 0.0, 0.0), UP, (0.0, 0.0, 1.0)
        look.solid(Shape().rect((0, 0, zc), X, Z, x, zh), (.58, .40, .24), 1)
        look.solid(Shape().rect((0, h, zc), X, Z, x, zh), (.62, .58, .52), 2)
        walls = Shape()
        walls.rect((0, h * .5, z1), X, Y, x, h * .5)
        walls.rect((0, h * .5, z0), X, Y, x, h * .5)
        walls.rect((x, h * .5, zc), Z, Y, zh, h * .5)
        # lewa ściana z otworem okiennym: cztery pasy wokół okna
        w = WINDOW
        walls.rect((-x, w['y0'] * .5, zc), Z, Y, zh, w['y0'] * .5)
        walls.rect((-x, .5 * (h + w['y1']), zc), Z, Y, zh, .5 * (h - w['y1']))
        walls.rect((-x, .5 * (w['y0'] + w['y1']), .5 * (z0 + w['z0'])), Z, Y,
                   .5 * (w['z0'] - z0), .5 * (w['y1'] - w['y0']))
        walls.rect((-x, .5 * (w['y0'] + w['y1']), .5 * (z1 + w['z1'])), Z, Y,
                   .5 * (z1 - w['z1']), .5 * (w['y1'] - w['y0']))
        look.solid(walls, (.80, .73, .64), 2)
        # okno: nocne niebo, rama ze szprosami, parapet
        wz, wy = .5 * (w['z0'] + w['z1']), .5 * (w['y0'] + w['y1'])
        hz, hy = .5 * (w['z1'] - w['z0']), .5 * (w['y1'] - w['y0'])
        look.window_view(look.solid(Shape().rect((-x - .06, wy, wz), Z, Y, hz, hy, unit=True), (1, 1, 1), 5))
        frame = Shape()
        for dz in (-hz, 0.0, hz):
            frame.box((-x - .02, wy, wz + dz), X, Y, Z, .08, 2 * hy + .05, .05 if dz else .03)
        for dy in (-hy, 0.0, hy):
            frame.box((-x - .02, wy + dy, wz), X, Y, Z, .08, .05 if dy else .03, 2 * hz + .05)
        frame.box((-x + .07, w['y0'] - .03, wz), X, Y, Z, .20, .035, 2 * hz + .16)
        look.solid(frame, (.74, .70, .63))
        # listwy przypodłogowe
        skirting = Shape()
        skirting.box((0, .05, z1 - .008), X, Y, Z, 2 * x, .10, .016)
        skirting.box((0, .05, z0 + .008), X, Y, Z, 2 * x, .10, .016)
        skirting.box((x - .008, .05, zc), X, Y, Z, .016, .10, 2 * zh)
        skirting.box((-x + .008, .05, zc), X, Y, Z, .016, .10, 2 * zh)
        look.solid(skirting, (.66, .61, .54))

    def _easel(self):
        look, c = self.look, self.canvas
        X, Y, Z = (1.0, 0.0, 0.0), UP, (0.0, 0.0, 1.0)
        look.solid(Shape().box(c.point(0, 0, -.0110), c.r, c.u, c.n, .78, .92, .02), PAPER, 4)
        look.cast_rect(c.point(0, 0, -.0110), c.r, c.u, .39, .46)
        look.cast_rect(c.point(0, -.474, .022), c.r, c.n, .44, .0425)
        look.occlude(c.point(0, 0, -.06), .42)
        path = os.path.join(HERE, EASEL_MODEL) if EASEL_MODEL else None
        if path and vizfx is not None and os.path.exists(path):
            easel = add_model(path)
            for spare in ('Easel2', 'Easel3'):       # w pliku są trzy sztalugi – zostaje pusta
                easel.getChild(spare).remove()
            easel.setPosition(list(EASEL_POS))
            # cienie (analityczne) na płótnie, stoliku i podłodze z kodu: nogi, maszt, tylna noga
            x0, z0 = EASEL_POS[0], EASEL_POS[2]
            for side in (-1, 1):
                look.cast_capsule((x0 + side * .36, 0.0, z0 - .465), (x0, .90, z0 - .32), .018)
            look.cast_capsule((x0, .40, z0 - .40), (x0, 2.0, z0 - .15), .018)
            look.cast_capsule((x0, 0.0, z0 + .30), (x0, 1.45, z0 - .14), .016)
            return
        if path:
            print('SZTALUGA: brak vizfx albo pliku %s – sztaluga z kodu' % path)
        wood = Shape()
        apex = (0.0, 1.68, 1.93)
        for side in (-1, 1):
            wood.tube((side * .38, 0.0, 1.55), add(apex, X, side * .05), .020, .017, 4)
            look.cast_capsule((side * .38, 0.0, 1.55), add(apex, X, side * .05), .016)
        wood.tube((0.0, 0.0, 2.50), apex, .020, .017, 4)
        look.cast_capsule((0.0, 0.0, 2.50), apex, .016)
        look.cast_capsule((-.36, .42, 1.66), (.36, .42, 1.66), .016)
        wood.box(c.point(0, -.474, .022), c.r, c.u, c.n, .88, .024, .085)      # półka pod płótnem
        wood.box(c.point(0, .472, .000), c.r, c.u, c.n, .20, .030, .050)       # uchwyt u góry
        wood.box((0.0, .42, 1.66), X, Y, Z, .72, .035, .030)                   # poprzeczka
        look.solid(wood, WOOD, 3)

    def _drawing_table(self):
        look, b = self.look, self.board
        if DRAWING_TABLE_PATH:
            # blat opada w stronę +x pliku: obracamy +x w kierunku widza (b.n w poziomie)
            table = add_model(DRAWING_TABLE_PATH)
            table.setScale([DRAWING_TABLE_SCALE] * 3)
            table.setEuler([math.degrees(math.atan2(-b.n[2], b.n[0])), 0, 0])
            sx, sy, sz, cx, cy, cz = table.getBoundingBox(viz.ABS_GLOBAL)
            h = norm((b.n[0], 0.0, b.n[2]))
            shift = DRAWING_TOP[0] * DRAWING_TABLE_SCALE / .0254   # środek blatu leży o tyle bliżej widza
            table.setPosition([b.o[0] - h[0] * shift - cx, -(cy - sy * .5), b.o[2] - h[2] * shift - cz])
            look.solid(Shape().rect(b.point(0, 0, .0012), b.r, b.u, .25, .18), PAPER, 4)
            look.cast_rect(b.point(0, 0, -.02), b.r, b.u, sz * .5, sx * .5)
            look.occlude(b.point(0, 0, -.08), .40)
            return
        look.solid(Shape().box(b.point(0, 0, -.017), b.r, b.u, b.n, .84, .62, .03), WOOD, 3)
        look.solid(Shape().rect(b.point(0, 0, .0012), b.r, b.u, .25, .18), PAPER, 4)
        look.cast_rect(b.point(0, 0, -.017), b.r, b.u, .42, .31)
        look.occlude(b.point(0, 0, -.08), .40)
        frame = Shape()
        frame.box(b.point(0, -.292, .012), b.r, b.u, b.n, .84, .022, .030)     # listwa na ołówki
        for su in (-1, 1):
            for sv, foot in ((-1, .30), (1, -.02)):
                top = b.point(su * .34, sv * .24, -.03)
                bottom = add((top[0], 0.0, top[2]), b.r, su * .04)
                bottom = add(bottom, (b.n[0], 0, b.n[2]), foot * .5)
                frame.tube(bottom, top, .018, .016, 4)
                look.cast_capsule(bottom, top, .015)
        look.solid(frame, WOOD_DARK, 3)

    def _side_table(self):
        look, j = self.look, self.jar
        X, Z = (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)
        cx, cz, top = j.o[0], j.o[2], j.o[1] - .005
        path = os.path.join(HERE, SIDE_TABLE_MODEL) if SIDE_TABLE_MODEL else None
        if path and vizfx is not None and os.path.exists(path):
            table = add_model(path)
            sx, sy, sz, bx, by, bz = table.getBoundingBox(viz.ABS_GLOBAL)
            k = top / sy                             # wierzch blatu na wysokości `top`
            table.setScale([k, k, k])
            table.setEuler([SIDE_TABLE_YAW, 0, 0])
            table.setPosition([cx - bx * k, -(by - sy * .5) * k, cz - bz * k])
            r = .5 * min(sx, sz) * k
            look.cast_ellipse((cx, top - .015, cz), X, Z, r, r)
            look.occlude((cx, top - .06, cz), r)
        else:
            if path:
                print('STOLIK: brak vizfx albo pliku %s – stolik z kodu' % path)
            self._side_table_code(cx, cz, top)
        self._jar(cx, cz, top)

    def _side_table_code(self, cx, cz, top):
        look = self.look
        X, Z = (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)
        table = Shape()
        table.tube((cx, top - .03, cz), (cx, top, cz), .30, .30, 32)
        table.tube((cx, .03, cz), (cx, top - .03, cz), .028, .028, 8)
        table.tube((cx, 0.0, cz), (cx, .03, cz), .20, .17, 24)
        look.solid(table, WOOD_DARK, 3)
        look.cast_ellipse((cx, top - .015, cz), X, Z, .30, .30)
        look.cast_capsule((cx, .03, cz), (cx, top - .03, cz), .026)
        look.occlude((cx, top - .06, cz), .30)

    def _jar_rest(self):
        """Pędzel odstawiony do słoika: czubek na dnie przy dalszej ściance, trzonek oparty
        o brzeg szkła od strony widza (szkło: promień 0,056 m, brzeg 0,16 m nad dnem)."""
        o = self.jar.o
        to = norm((-o[0], 0.0, -o[2]))                  # poziomo w stronę widza
        side = (to[2], 0.0, -to[0])
        tip = add(add(o, to, -.024), side, .010)
        tip = (tip[0], o[1] + .012, tip[2])
        rim = add(add(o, to, .054), side, -.012)
        rim = (rim[0], o[1] + .163, rim[2])             # tuż nad krawędzią (grubość trzonka)
        return tip, norm(sub(rim, tip))

    def _jar(self, cx, cz, top):
        look = self.look
        X, Z = (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)
        look.occlude((cx, top + .045, cz), .052)            # słoik
        look.jar = (cx, top + .115, cz)
        # słoik: woda (walec + lustro) i szkło
        water = Shape()
        water.tube((cx, top + .004, cz), (cx, top + .115, cz), .050, .050, 24, caps=False)
        water.disc((cx, top + .115, cz), X, Z, .050, .050, 24)
        self.water = look.apply(water.node(), 'glass', isWater=1.0, tint=WASH_TINT,
                                tintAmt=0.0, ripple=0.0)
        # woda i szkło są zbudowane wokół osi słoika: przesuwamy środek do (0, 0, 0)
        look.blend(self.water, 440)
        glass = Shape()
        glass.tube((cx, top, cz), (cx, top + .165, cz), .056, .056, 24, caps=False)
        glass.disc((cx, top + .002, cz), X, Z, .056, .056, 24)
        look.blend(look.apply(glass.node(), 'glass', isWater=0.0), 450)

    def _stool(self):
        look, p = self.look, self.palette
        cx, cz = p.o[0], p.o[2]
        path = os.path.join(HERE, STOOL_MODEL) if STOOL_MODEL else None
        if path and vizfx is not None and os.path.exists(path):
            stool = add_model(path)
            sx, sy, sz, bx, by, bz = stool.getBoundingBox(viz.ABS_GLOBAL)
            k = STOOL_SEAT / sy                     # góra siedziska na wysokości STOOL_SEAT
            stool.setScale([k, k, k])
            stool.setEuler([STOOL_YAW, 0, 0])
            stool.setPosition([cx - bx * k, -(by - sy * .5) * k, cz - bz * k])
            r = .5 * min(sx, sz) * k * .9           # promień siedziska (cień na palecie i podłodze z kodu)
            look.cast_ellipse((cx, STOOL_SEAT - .015, cz), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), r, r)
            look.occlude((cx, STOOL_SEAT - .06, cz), r)
        else:
            if path:
                print('STOŁEK: brak vizfx albo pliku %s – stołek z kodu' % path)
            self._stool_code()
        self._palette()

    def _stool_code(self):
        look, p = self.look, self.palette
        cx, cz = p.o[0], p.o[2]
        stool = Shape()
        stool.tube((cx, .585, cz), (cx, .615, cz), .19, .19, 28)
        for k in range(3):
            a = 2.1 * k + .5
            stool.tube((cx + .20 * math.cos(a), 0.0, cz + .20 * math.sin(a)),
                       (cx + .10 * math.cos(a), .59, cz + .10 * math.sin(a)), .017, .015, 6)
            look.cast_capsule((cx + .20 * math.cos(a), 0.0, cz + .20 * math.sin(a)),
                              (cx + .10 * math.cos(a), .59, cz + .10 * math.sin(a)), .014)
        look.solid(stool, WOOD_DARK, 3)
        look.cast_ellipse((cx, .60, cz), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), .19, .19)
        look.occlude((cx, .55, cz), .19)

    def _palette(self):
        look, p = self.look, self.palette
        look.cast_ellipse(p.point(0, 0, -.004), p.r, p.u, .20, .145)
        # paleta oparta o stołek, pochylona ku widzowi; kleksy farby na dalszym brzegu
        look.solid(Shape().disc(p.point(0, 0, 0), p.r, p.u, .20, .145, 36), (.58, .42, .27), 3)
        support = Shape()
        support.box(p.point(0, .05, -.03), p.r, p.u, p.n, .10, .12, .055)
        look.solid(support, WOOD_DARK, 3)
        blobs = ((-.118, .072, (.12, .20, .55)), (-.060, .092, (.62, .12, .16)),
                 (.0, .098, (.80, .58, .18)), (.060, .092, (.94, .93, .88)),
                 (.118, .072, (.10, .40, .30)))
        for x, y, color in blobs:
            look.solid(Shape().disc(p.point(x, y, .0025), p.r, p.u, .019, .016, 14),
                       color, gloss=.5)

    def _lamp(self):
        look = self.look
        x, y, z = LAMP_POS
        path = os.path.join(HERE, LAMP_MODEL) if LAMP_MODEL else None
        if path and vizfx is not None and os.path.exists(path):
            self._lantern(path)
            return
        if path:
            print('LAMPA: brak vizfx albo pliku %s – klosz z kodu' % path)
        look.solid(Shape().tube((x, y + .16, z), (x, ROOM_H, z), .004, .004, 6), (.08, .08, .08))
        shade = Shape().tube((x, y + .16, z), (x, y - .04, z), .035, .17, 28, caps=False)
        self.shade = look.solid(shade, (.93, .58, .27), 6, emit=.85)
        bulb = vizshape.addSphere(radius=.035, slices=14, stacks=10)
        bulb.setPosition([x, y, z])
        self.bulb = look.apply(bulb, 'surface', tint=(1.0, .86, .62), emit=6.0)
        self.halo_gain = HALO
        # poświata wokół żarówki
        halo = Shape().rect((0, 0, 0), (1.0, 0.0, 0.0), UP, .34, .34, unit=True).node()
        halo.setPosition([x, y, z])
        halo.billboard(viz.BILLBOARD_VIEW)
        halo.disable(viz.DEPTH_TEST)
        self.halo = look.blend(look.apply(halo, 'halo', tint=(1.0, .80, .52), emit=HALO), 470,
                               additive=True)

    def _lantern(self, path):
        """Papierowy lampion (chōchin) z żarówką w środku; napis zwrócony do uczestnika."""
        look = self.look
        x, y, z = LAMP_POS
        lantern = add_model(path)
        sx, sy, sz, cx, cy, cz = lantern.getBoundingBox(viz.ABS_GLOBAL)
        k = LANTERN_H / sy
        lantern.setScale([k, k, k])
        # znak na papierze patrzy w modelu w stronę -Z: obracamy go do uczestnika (0, 0, 0)
        to_user = norm((-x, 0.0, -z))
        lantern.setEuler([math.degrees(math.atan2(-to_user[0], -to_user[2])), 0, 0])
        lantern.setPosition([x - cx * k, y - cy * k, z - cz * k])
        lantern.disable(viz.SHADOW_CASTING)      # żarówka jest w środku – papier nie może jej zasłonić
        self.lantern = lantern
        top = y + LANTERN_H * .5
        look.solid(Shape().tube((x, top - .01, z), (x, ROOM_H, z), .004, .004, 6), (.08, .08, .08))
        # klosz z kodu nie istnieje – zastępcze węzły, które zmienia update()
        self.shade = self.bulb = None
        self.halo_gain = HALO * .45          # papier rozprasza blask żarówki
        halo = Shape().rect((0, 0, 0), (1.0, 0.0, 0.0), UP, .42, .42, unit=True).node()
        halo.setPosition([x, y, z])
        halo.billboard(viz.BILLBOARD_VIEW)
        halo.disable(viz.DEPTH_TEST)
        self.halo = look.blend(look.apply(halo, 'halo', tint=(1.0, .78, .50), emit=self.halo_gain), 470,
                               additive=True)

    def _air(self, rng):
        """Pyłki kurzu unoszące się w smudze księżyca i pod lampą."""
        if DUST <= 0:
            return
        w, moon = WINDOW, norm(MOON_DIR)
        viz.startLayer(viz.QUADS)
        for k in range(DUST):
            if k % 3:
                # w smudze księżyca: punkt okna przesunięty w głąb pokoju wzdłuż promieni
                p = add((-ROOM_X, rng.uniform(w['y0'], w['y1']), rng.uniform(w['z0'], w['z1'])),
                        moon, -rng.uniform(.3, 2 * ROOM_X) / -moon[0])
                if p[1] < .08 or p[2] < ROOM_Z0 + .1:
                    continue
            else:
                p = (rng.uniform(-ROOM_X + .15, ROOM_X - .3), rng.uniform(.35, 2.1),
                     rng.uniform(-.9, ROOM_Z1 - .3))
            seeds = [rng.random() for _ in range(4)]
            for corner in ((0, 0), (1, 0), (1, 1), (0, 1)):
                viz.vertexColor(*seeds)
                viz.texCoord(corner)
                viz.vertex(p)
        dust = viz.endLayer()
        dust.disable(viz.CULL_FACE)
        self.dust = self.look.blend(self.look.apply(dust, 'dust'), 480, additive=True)

    def _spare_canvases_code(self):
        look = self.look
        lean1 = Frame((ROOM_X - .14, .62, 2.35), (-1, 0, -.25), 12.0)
        lean2 = Frame((ROOM_X - .22, .50, 2.05), (-1, 0, .1), 16.0)
        for frame, w, h, tone in ((lean1, .95, 1.22, (.86, .83, .77)), (lean2, .70, .98, PAPER)):
            look.solid(Shape().box(frame.point(0, 0, 0), frame.r, frame.u, frame.n, w, h, .025),
                       tone, 4)
            look.cast_rect(frame.point(0, 0, 0), frame.r, frame.u, w * .5, h * .5)

    def _props(self):
        look = self.look
        # czyste płótna oparte o prawą ścianę
        path = os.path.join(HERE, SPARE_CANVAS_MODEL) if SPARE_CANVAS_MODEL else None
        if path and vizfx is not None and os.path.exists(path):
            wall = ROOM_X - .03
            plant = os.path.join(HERE, PLANT_MODEL) if PLANT_MODEL else None
            if plant and os.path.exists(plant):
                bamboo = add_model(plant)
                sx, sy, sz, cx, cy, cz = bamboo.getBoundingBox(viz.ABS_GLOBAL)
                k = PLANT_H / sy
                bamboo.setScale([k, k, k])
                bamboo.setEuler([PLANT_YAW, 0, 0])
                sx, sy, sz, cx, cy, cz = bamboo.getBoundingBox(viz.ABS_GLOBAL)
                bamboo.setPosition([PLANT_POS[0] - cx, -(cy - sy * .5), PLANT_POS[1] - cz])
                px, pz = PLANT_POS
                look.cast_capsule((px, .12, pz), (px, .20, pz), .11)      # koszyk
                look.occlude((px, .10, pz), .13)
            for (z, turn), tilt, k, upright, gap in SPARE_CANVASES:
                face = norm((-1.0, 0.0, turn))
                c = add_model(path)
                c.setScale([k, k, k])
                # przód modelu patrzy w -Z; pitch odchyla górę do tyłu, roll 90° stawia płótno pionowo
                c.setEuler([math.degrees(math.atan2(-face[0], -face[2])), tilt, 90.0 if upright else 0.0])
                sx, sy, sz, cx, cy, cz = c.getBoundingBox(viz.ABS_GLOBAL)
                # dolna krawędź na podłodze, górna oparta o ścianę (albo o płótno za nim)
                c.setPosition([wall - gap - (cx + sx * .5), -(cy - sy * .5), z - cz])
                # cień: prostokąt w środku grubości płótna
                f = Frame((wall - gap - sx * .5, sy * .5, z), face, tilt)
                hw, hh = (.44, .65) if upright else (.65, .44)
                look.cast_rect(f.o, f.r, f.u, hw * k, hh * k)
                look.occlude(f.point(0, -hh * k * .8, -.05), .16)
        else:
            if path:
                print('PŁÓTNA: brak vizfx albo pliku %s – płótna z kodu' % path)
            self._spare_canvases_code()

    # -- klatka --------------------------------------------------------------
    def flash(self):
        """Krótkie, miękkie rozjaśnienie lampy: zaznaczony powrót uwagi."""
        self.pulse = 0.0

    def update(self, dt, glows):
        self.time += dt
        # lampa jaśnieje łagodnie (0,3 s) i jeszcze łagodniej wraca (ok. 2 s)
        self.pulse += dt
        k = 1.0 + .16 * smoothstep(0.0, .3, self.pulse) * (1.0 - smoothstep(.3, 2.3, self.pulse))
        self.look.set_lamp(k)
        self.halo.setUniformFloat('emit', self.halo_gain * k)
        self.look.glow.set(list(glows))
        if self.room_lights:
            for light, g in zip(self.room_lights, glows):
                light.setIntensity(ROOM_WORK * g)
        # woda: kręgi rozchodzą się od pędzla, a farba wiruje razem z wodą
        # (rozpędza się od mieszania i powoli zwalnia, gdy pędzel stanie)
        water = self.stations[2]
        jar = self.look.jar
        rel = (water.tip[0] - jar[0], water.tip[2] - jar[2])
        stirring = 0.0
        if dt > 0:
            angle = math.atan2(rel[1], rel[0])
            if self.brush_angle is not None and water.engage >= 1.0:
                turn = (angle - self.brush_angle + math.pi) % (2 * math.pi) - math.pi
                stirring = clamp(turn / dt, -12.0, 12.0)
            self.brush_angle = angle
            self.spin += (stirring - self.spin) * min(1.0, dt * (.9 if stirring else .35))
            self.swirl += self.spin * dt * .5
        self.water.setUniformFloat('tintAmt', WASH_MAX * water.progress())
        # włosie płukanego pędzla: najpierw fioletowe od farby, z płukaniem coraz czystsze
        water.bristle.setUniformFloat('tint', list(_mix(MIX_VIOLET, (.9, .9, .85),
                                                        smoothstep(0.0, .8, water.progress()))))
        self.water.setUniformFloat('ripple', clamp(.10 + water.drive * .30) * water.gain)
        self.water.setUniformFloat('stir', [rel[0], rel[1], self.swirl])


# ---------------------------------------------------------------------------
# Ćwiczenie
# ---------------------------------------------------------------------------
TITLE = 'CICHA PRACOWNIA'
MSG_LOBBY = ('Usiądź wygodnie. Ćwiczenie trwa około 4,5 minuty.\n'
             'Najlepiej słuchać w słuchawkach, niezbyt głośno.')
MSG_PAUSE = ('Pauza\n'
             'Wznów, gdy zechcesz: P / B')
MSG_DONE = ('Dziękuję. Ćwiczenie zakończone.\n'
            '%s'
            'ENTER / A – od nowa     ESC – wyjście')
INTRO = [
    (0.0, 'Witaj w cichej pracowni.\n'
          'Przez kilka minut będziesz tylko słuchać.\n'
          'Niczego nie musisz poczuć ani osiągnąć.'),
    (12.0, 'Dźwięk będzie Twoją kotwicą.\n'
           'Gdy uwaga odpłynie – to naturalne.\n'
           'Zauważ to i łagodnie wróć do dźwięku.'),
]
MSG_ORIENT = ('Rozejrzyj się spokojnie.\n'
              'Cztery miejsca odezwą się po kolei: szkicownik,\n'
              'paleta, płótno i słoik z wodą.')
MSG_PREVIEW = ('%s\n'
               'Zauważ, skąd dochodzi ten dźwięk.')
PLACES = ['Płótno – pędzel.', 'Szkicownik – ołówek.', 'Słoik – woda.', 'Paleta – szpachelka.']
ANCHORS = [
    'Kotwica: pędzel na płótnie.\nSłuchaj, jak zaczyna się i kończy\nkażde pociągnięcie.',
    'Kotwica: ołówek na papierze.\nZauważ jego szorstkość, rytm i przerwy.',
    'Kotwica: pędzel płukany w wodzie.\nPosłuchaj wody i cichego stuku o szkło.',
    'Kotwica: szpachelka na palecie.\nPosłuchaj, jak farba się miesza.',
]
MSG_LISTEN = ('Po prostu słuchaj.\n'
              'Jeśli chcesz, patrz, jak powstaje dzieło.')
MSG_CHECK = ('Gdzie jest teraz Twoja uwaga?\n'
             'Jeśli odpłynęła – zauważ to\n'
             'i wróć łagodnie do dźwięku.')
MSG_CHOOSE = ('Teraz wybierz własną kotwicę.\n'
              'Zatrzymaj wzrok na jednym z czterech miejsc\n'
              'albo zostań przy ciszy pracowni.')
MSG_CHOSEN = ('Twoja kotwica: %s.\n'
              'Zostań przy tym dźwięku.\n'
              'Wracaj do niego tyle razy, ile trzeba.')
CLOSING = [
    (0.0, 'Dźwięki cichną.\n'
          'Zauważ, jak brzmi teraz cisza\n'
          'i jak czuje się Twoje ciało.'),
    (15.0, 'Każdy powrót uwagi był ćwiczeniem.\n'
           'Taką kotwicą może być każdy zwykły dźwięk\n'
           'wokół Ciebie.'),
]


class Experience(object):
    def __init__(self, studio, vr_mode):
        self.studio = studio
        self.stations = studio.stations
        self.vr = vr_mode
        self.chime = Sound('misa.wav', False, MIX['chime'])
        # celownik spojrzenia (tylko w etapie wyboru)
        dot_shape = Shape().disc((0, 0, 0), (1.0, 0.0, 0.0), UP, .5, .5, 16)
        self.reticle = dot_shape.node()
        self.reticle.billboard(viz.BILLBOARD_VIEW)
        self.reticle.disable([viz.LIGHTING, viz.DEPTH_TEST, viz.DEPTH_WRITE])
        self.reticle.color(1.0, .9, .75)
        self.reticle.setScale([.016] * 3)
        self.reticle.drawOrder(520, bin=viz.BIN_TRANSPARENT)
        # napisy przed sztalugą, nad płótnem: jasna czcionka na ciemnym, półprzezroczystym tle
        z, k = TEXT_Z, TEXT_SCALE
        self.board = viz.addTexQuad()
        self.board.disable([viz.LIGHTING, viz.DEPTH_WRITE])
        self.board.color(.03, .028, .03)
        self.board.alpha(.62)
        self.board.drawOrder(500, bin=viz.BIN_TRANSPARENT)
        self.board.setScale([2.75 * k, .78 * k, 1])
        self.board.setPosition([0, TEXT_Y, z])
        self.title = text3d(TITLE, [0, TEXT_Y + .24 * k, z - .01], .105 * k, (.96, .88, .72), FONT_TITLE)
        self.text = text3d('', [0, TEXT_Y + .06 * k, z - .01], .068 * k, (.97, .94, .86), FONT_BODY)
        self.hint = text3d('', [0, TEXT_Y - .29 * k, z - .01], .046 * k, (.78, .78, .80), FONT_BODY)
        for node in (self.title, self.text, self.hint):
            node.drawOrder(510, bin=viz.BIN_TRANSPARENT)
        self.show_text = True
        self.wanted = None          # napisy, które mają być widoczne
        self.shown = None           # napisy, które są teraz na ścianie
        self.text_alpha = 0.0
        self.reset_state()

    # -- stan ------------------------------------------------------------
    def reset_state(self):
        self.state = 'LOBBY'        # LOBBY, RUNNING, DONE
        self.paused = False
        self.elapsed = 0.0
        self.phase = -1
        self.active = None          # indeks miejsca, które teraz gra
        self.guided = -1            # ostatnia rozpoczęta kotwica prowadzona
        self.choice = None          # kotwica wybrana wzrokiem
        self.gaze = [0.0] * 4
        self.returns = 0
        for station in self.stations:
            station.reset()
        self.refresh()

    def phase_of(self, e):
        if e < T_ORIENT:
            return 0
        if e < T_EXERCISE:
            return 1
        if e < T_CHOICE:
            return 2
        if e < T_CLOSE:
            return 3
        return 4

    def preview_index(self, e):
        """Które miejsce odzywa się na chwilę w etapie orientacji (albo None)."""
        k = (e - T_ORIENT - ORIENT_TEXT_S) / PREVIEW_S
        if 0 <= k < 4 and k % 1.0 < (PREVIEW_S - 1.0) / PREVIEW_S:
            return ORDER[int(k)]
        return None

    def time_left(self, e, i):
        """Ile sekund grania zostało miejscu nr i na warstwę główną dzieła: reszta jego
        chwili w orientacji i jego kolej w ćwiczeniu. Po ćwiczeniu – None."""
        slot = GUIDED_S - FADE_OUT_S
        if e >= T_CHOICE:
            return None
        i = ORDER.index(i)                      # miejsce w kolejności kotwic
        if e >= T_EXERCISE:
            return clamp(T_EXERCISE + i * GUIDED_S + slot - e, 0.0, slot)
        ends = T_ORIENT + ORIENT_TEXT_S + (i + 1) * PREVIEW_S - 1.0
        return clamp(ends - e, 0.0, PREVIEW_S - 1.0) + slot - ENGAGE_S

    def active_at(self, e):
        phase = self.phase_of(e)
        if phase == 1:
            return self.preview_index(e)
        if phase == 2:
            k = (e - T_EXERCISE) / GUIDED_S
            return ORDER[int(k)] if (k % 1.0) * GUIDED_S < GUIDED_S - FADE_OUT_S else None
        if phase == 3:
            return self.choice
        return None

    # -- akcje -----------------------------------------------------------
    def start(self):
        if closing:
            return
        if self.state == 'DONE':
            self.reset_state()
        if self.state == 'LOBBY':
            self.state, self.phase = 'RUNNING', 0
            marker(M_START, 'START')
            self.chime.play()
            self.refresh()

    def end(self):
        if self.state == 'RUNNING':
            self.state, self.paused, self.active = 'DONE', False, None
            marker(M_END, 'END')
            self.chime.play()
            self.refresh()

    def abort(self):
        if self.state == 'RUNNING':
            marker(M_ABORT, 'ABORT')
            self.state = 'LOBBY'

    def reset(self):
        if closing:
            return
        self.abort()
        rig.home()
        marker(M_RESET, 'RESET')
        self.reset_state()

    def pause(self):
        if self.state != 'RUNNING':
            return
        self.paused = not self.paused
        marker(M_PAUSE if self.paused else M_RESUME, 'PAUZA' if self.paused else 'WZNOWIENIE')
        if not self.paused and self.active is not None:
            self.stations[self.active].voice.restart()
        self.refresh()

    def mark_return(self):
        """Uczestnik zauważył, że uwaga odpłynęła, i wrócił do dźwięku."""
        if self.state == 'RUNNING' and not self.paused and T_EXERCISE <= self.elapsed < T_CLOSE:
            self.returns += 1
            marker(M_RETURN, 'POWROT')
            self.studio.flash()

    def toggle_text(self):
        self.show_text = not self.show_text
        for node in (self.board, self.text, self.hint):
            node.visible(self.show_text)
        self.title.visible(self.show_text and bool(self.shown) and self.shown[2])

    # -- spojrzenie ------------------------------------------------------
    def update_gaze(self, dt):
        show = (self.state == 'RUNNING' and not self.paused and
                T_CHOICE <= self.elapsed < T_CLOSE)
        self.reticle.visible(show)
        if not show:
            self.gaze = [0.0] * 4
            return
        try:
            eye = viz.MainView.getPosition()
            fwd = norm(viz.MainView.getMatrix().getForward())
        except Exception:
            return
        self.reticle.setPosition([eye[0] + fwd[0] * 1.2, eye[1] + fwd[1] * 1.2,
                                  eye[2] + fwd[2] * 1.2])
        best, best_angle = None, GAZE_ANGLE
        for station in self.stations:
            to = norm(sub(station.target, eye))
            angle = math.degrees(math.acos(clamp(dot(fwd, to), -1.0, 1.0)))
            if angle < best_angle:
                best, best_angle = station.index, angle
        for i in range(4):
            if i == best and i != self.choice:
                self.gaze[i] += dt
                if self.gaze[i] >= GAZE_SECONDS:
                    self.choice, self.gaze[i] = i, 0.0
                    marker(M_CHOSEN_BASE + i + 1, 'WYBRANO_%d' % (i + 1))
            else:
                self.gaze[i] = max(0.0, self.gaze[i] - dt * .7)
        looking = smoothstep(0.0, 1.0, max(self.gaze) / GAZE_SECONDS)
        self.reticle.alpha(.40 + .60 * looking)
        self.reticle.setScale([.016 + .008 * looking] * 3)

    # -- napisy ----------------------------------------------------------
    def message_at(self, e):
        phase = self.phase_of(e)
        if phase == 0:
            return [text for start, text in INTRO if e >= start][-1]
        if phase == 1:
            i = self.preview_index(e)
            return MSG_ORIENT if e < T_ORIENT + ORIENT_TEXT_S or i is None else MSG_PREVIEW % PLACES[i]
        if phase == 2:
            k = (e - T_EXERCISE) / GUIDED_S
            local = (k % 1.0) * GUIDED_S
            if local < 8.0:
                return ANCHORS[ORDER[int(k)]]
            return MSG_LISTEN if local < 20.0 else MSG_CHECK
        if phase == 3:
            return MSG_CHOOSE if self.choice is None else MSG_CHOSEN % self.stations[self.choice].label
        return [text for start, text in CLOSING if e - T_CLOSE >= start][-1]

    def refresh(self):
        mark = 'spust' if self.vr else 'SPACJA'
        if self.state == 'LOBBY':
            message, hint = MSG_LOBBY, 'ENTER / A – start     H – napisy     ESC – wyjście'
        elif self.state == 'DONE':
            line = 'Zaznaczone powroty uwagi: %d.\n' % self.returns if self.returns else ''
            message, hint = MSG_DONE % line, ''
        elif self.paused:
            message, hint = MSG_PAUSE, ''
        else:
            message = self.message_at(self.elapsed)
            if T_EXERCISE <= self.elapsed < T_CLOSE:
                hint = '%s – zaznacz powrót uwagi     P / B – pauza     ESC – wyjście' % mark
            else:
                hint = 'P / B – pauza     ESC – wyjście'
        self.wanted = (message, hint, self.state == 'LOBBY')

    def fade_text(self, dt):
        """Napisy nie przeskakują: stary tekst gaśnie, nowy łagodnie się pojawia."""
        if self.shown != self.wanted:
            self.text_alpha = max(0.0, self.text_alpha - dt / .45)
            if self.text_alpha <= 0.0:
                message, hint, lobby = self.shown = self.wanted
                self.text.message(message)
                self.hint.message(hint)
                self.title.visible(self.show_text and lobby)
                self.text.setPosition([0, TEXT_Y + (-.03 if lobby else .06) * TEXT_SCALE, TEXT_Z - .01])
        else:
            self.text_alpha = min(1.0, self.text_alpha + dt / .8)
        alpha = smoothstep(0.0, 1.0, self.text_alpha)
        for node in (self.title, self.text, self.hint):
            node.alpha(alpha)

    # -- klatka ----------------------------------------------------------
    def update(self, dt):
        running = self.state == 'RUNNING' and not self.paused
        step = dt * TIME_SCALE if running else 0.0
        if running:
            self.elapsed = min(SESSION_SECONDS, self.elapsed + step)
            e = self.elapsed
            phase = self.phase_of(e)
            if phase != self.phase:
                self.phase = phase
                code, name = {1: (M_ORIENT, 'ORIENTACJA'), 2: (M_EXERCISE, 'CWICZENIE'),
                              3: (M_CHOICE, 'WYBOR'), 4: (M_CLOSE, 'ZAKONCZENIE')}[phase]
                marker(code, name)
            self.update_gaze(step)
            active = self.active_at(e)
            if active != self.active:
                self.active = active
                if active is not None:
                    self.stations[active].voice.restart()
                    if phase == 2 and active != self.guided:
                        self.guided = active
                        marker(M_ANCHOR_BASE + active + 1, 'KOTWICA_%d' % (active + 1))
        else:
            self.update_gaze(0.0)

        playing = self.active if running else None
        glows = []
        for station in self.stations:
            # W pauzie i po zakończeniu (także wcześniejszym, klawiszem E) dźwięk
            # cichnie, a narzędzie spokojnie wraca na miejsce; dzieło zostaje.
            station.update(step if running else dt, station.index == playing,
                           self.time_left(self.elapsed, station.index) if running else None)
            if self.state != 'RUNNING':
                base = WORK_IDLE
            elif self.phase == 3 and self.choice is None:
                base = WORK_IDLE
            else:
                base = WORK_REST
            glows.append(base + (WORK_ON - base) * smoothstep(0.0, 1.0, station.gain)
                         + .35 * clamp(self.gaze[station.index] / GAZE_SECONDS))
        self.studio.update(dt, glows)

        if running and self.elapsed >= SESSION_SECONDS:
            self.end()
        self.refresh()
        self.fade_text(dt)


# ---------------------------------------------------------------------------
# Widok (desktop: strzałki; VR: tylko śledzenie głowy, bez sztucznego ruchu)
# ---------------------------------------------------------------------------
class Rig(object):
    def __init__(self):
        self.display = start_display()
        self.mode = self.display[0]
        if self.mode == 'DESKTOP':
            try:
                viz.fov(DESKTOP_FOV)
            except Exception as exc:
                print('FOV:', exc)
        self.home()

    def home(self):
        """Wróć do widoku na wprost (płynnie, jeśli widok był obrócony)."""
        if self.mode == 'DESKTOP':
            if not hasattr(self, 'yaw'):
                self.yaw, self.pitch = HOME_VIEW
                self.turn = [0.0, 0.0]
                viz.MainView.setEuler([self.yaw, self.pitch, 0])
            self.homing = True
            viz.MainView.setPosition([0, EYE_HEIGHT, 0])

    def update(self, dt):
        if self.mode != 'DESKTOP':
            return
        keys = (int(viz.key.isDown(viz.KEY_RIGHT)) - int(viz.key.isDown(viz.KEY_LEFT)),
                int(viz.key.isDown(viz.KEY_DOWN)) - int(viz.key.isDown(viz.KEY_UP)))
        if keys != (0, 0):
            self.homing = False
        # obrót rozpędza się i wyhamowuje łagodnie, bez szarpnięć
        ease = 1.0 - math.exp(-dt * 7.0)
        self.turn[0] += (40.0 * keys[0] - self.turn[0]) * ease
        self.turn[1] += (30.0 * keys[1] - self.turn[1]) * ease
        self.yaw += self.turn[0] * dt
        self.pitch += self.turn[1] * dt
        if self.homing:
            back = 1.0 - math.exp(-dt * 4.0)
            self.yaw += (HOME_VIEW[0] - self.yaw) * back
            self.pitch += (HOME_VIEW[1] - self.pitch) * back
            if abs(self.yaw - HOME_VIEW[0]) + abs(self.pitch - HOME_VIEW[1]) < .02:
                self.homing = False
        self.yaw = max(-120, min(120, self.yaw))
        self.pitch = max(-30, min(45, self.pitch))
        viz.MainView.setEuler([self.yaw, self.pitch, 0])


# ---------------------------------------------------------------------------
# STOPKA BIOPAC (z template/main.py, XR Living Lab)
# NDT: zdarzenia sieciowe. TTL: fizyczny port LPT przez vizparallel.
# ---------------------------------------------------------------------------
from collections import deque

server = None
ttl = None
marker_failed = False
ttl_queue = deque()
ttl_state = 'IDLE'
ttl_deadline = 0.0
closing = False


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


# ---------------------------------------------------------------------------
# Uruchomienie
# ---------------------------------------------------------------------------
rig = Rig()
studio = Studio()
experience = Experience(studio, rig.mode == 'VR')


def test_marker():
    if not closing:
        marker(M_TEST, 'TEST')


vr_input = VRInput(rig.display, [
    ('CONTROLLER_A_BUTTON', experience.start),
    ('CONTROLLER_B_BUTTON', experience.pause),
    ('CONTROLLER_TRIGGER_BUTTON', experience.mark_return),
])

vizact.onkeydown(viz.KEY_RETURN, experience.start)
vizact.onkeydown(' ', experience.mark_return)
vizact.onkeydown('p', experience.pause)
vizact.onkeydown('r', experience.reset)
vizact.onkeydown('e', experience.end)
vizact.onkeydown('t', test_marker)
vizact.onkeydown('h', experience.toggle_text)
vizact.onkeydown(viz.KEY_HOME, rig.home)


def request_exit():
    global closing
    if closing:
        return
    closing = True
    experience.abort()


def on_exit():
    if not closing:
        experience.abort()
    marker_shutdown()


def update():
    ttl_tick()
    if closing:
        if marker_failed or (ttl_state == 'IDLE' and not ttl_queue):
            viz.quit()
        return
    dt = min(max(viz.getFrameElapsed(), 0.0), .1)
    rig.update(dt)
    vr_input.update()
    experience.update(dt)


vizact.onkeydown(viz.KEY_ESCAPE, request_exit)
viz.callback(viz.EXIT_EVENT, on_exit)
vizact.onupdate(0, update)
print('Cicha pracownia | ' + rig.mode)
print('ENTER/A start | SPACJA/spust: powrot uwagi | wzrok: wlasna kotwica (etap wyboru)')
print('P/B pauza | R reset | E koniec | T test | H napisy | HOME widok | ESC wyjscie')
