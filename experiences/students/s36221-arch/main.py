# -*- coding: utf-8 -*-
# Copyright (c) 2026 s36221-arch
# SPDX-License-Identifier: GPL-3.0-only
# Project: Vaporwave Drive (working title / tytul roboczy)
# Based on XR Living Lab template/main.py (modified 2026-12-09 to 2026-12-18).
# Mesh helper pattern adapted from examples/leaves_on_stream (modified 2026-12-09).
# OpenXR grip pose / analog input pattern after examples/art_portal (2026-12-09).
"""Vaporwave Drive - arcade arousal drive / jazda arcade na pobudzenie.

WorldViz Vizard 8.3.1, Windows. Uruchom F5 i wybierz Desktop lub VR (OpenXR).
Scena proceduralna. Jedyne pliki zewnetrzne to wlasne dzwieki i muzyka w
assets/audio, wygenerowane skryptami tools/make_sounds.py i make_music.py.

Auto jedzie samo. Zebrany krysztal przyspiesza auto i podbija combo; ominiety -
auto zwalnia, a combo spada do zera. Losowy szlak kulek prowadzi do kolejnego
krysztalu i laduje pasek TURBO. Neonowe auta trzeba omijac (przejazd tuz obok
daje bonus), a w TURBO mozna je rozbijac. Cztery razy na niebie atakuje
neonowy delfin: strzela pierscieniami na droge, a zlote krysztaly odpalaja
w niego laser (dwa trafienia). Gracz skreca i moze hamowac.
Droga ma lagodne zakrety, ale punkt widzenia nigdy nie jest obracany ani
przesuwany programowo: droga wygina sie przed autem i plynie w strone gracza,
a niebo, slonce i miasto stoja w miejscu jako stabilne odniesienie.

Klawiatura: ENTER start | strzalki w bok kierownica | strzalka w dol hamulec
SPACJA marker TEST | E koniec | R reset | H tablica | HOME widok/kalibracja
ESC wyjscie
Quest: A start | B koniec | grip przy kierownicy: chwyt
lewy spust lub galka w dol hamulec | galka w bok skret

Sprawdzone zrodla API (poza szablonem i przykladami):
https://docs.worldviz.com/vizard/latest/openxr.htm  (CONTROLLER_SQUEEZE_VALUE,
    getLeftHandGrip/getRightHandGrip, getInputState: bool/float/vec2,
    <client>.setVibrationLeftHand/RightHand(duration, frequency, amplitude 0-1))
https://docs.worldviz.com/vizard/latest/commands/viz/playSound.htm
https://docs.worldviz.com/vizard/latest/commands/viz/addAudio.htm  (loop, volume,
    play, stop as in Vizard's examples/multimedia/sounds.py and duckcourt.py)
https://docs.worldviz.com/vizard/latest/commands/node3d/alpha.htm
https://docs.worldviz.com/vizard/latest/commands/node3d/blendFunc.htm
https://docs.worldviz.com/vizard/latest/commands/node3d/drawOrder.htm
https://docs.worldviz.com/vizard/latest/commands/viz/vertexColor.htm
https://docs.worldviz.com/vizard/latest/commands/viz/startLayer.htm
https://docs.worldviz.com/vizard/latest/commands/viz/lineWidth.htm
https://docs.worldviz.com/vizard/latest/commands/viz/clip.htm
https://docs.worldviz.com/vizard/latest/commands/viz/fov.htm  (vertical, degrees)
https://docs.worldviz.com/vizard/latest/commands/node3d/setEuler.htm
https://docs.worldviz.com/vizard/latest/commands/node3d/disable.htm
https://docs.worldviz.com/vizard/latest/commands/vizact/onkeydown.htm

Prototyp dydaktyczny, nie interwencja kliniczna. Nie zapisuje danych uczestnika.
"""
import math
import random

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
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AUDIO_DIR = os.path.join(BASE_DIR, 'assets', 'audio')

# Configuration / Konfiguracja
MARKER_MODE = 'OFF'     # 'OFF', 'TTL', 'NDT'
TTL_PORT = None         # Verified LPT I/O address / Sprawdzony adres LPT
TTL_PULSE_SECONDS = 0.2 # Pulse width / Szerokosc impulsu
TTL_GAP_SECONDS = 0.05  # Zero interval / Przerwa w stanie 0
SESSION_SECONDS = 300   # Never commit another value / Nie commitowac innej wartosci

# Speed from power-ups / Predkosc z power-upow
GENTLE = False          # True: slower, no streaks, tunnel, posts / wariant lagodny
BASE_SPEED = 26.0       # m/s (~94 km/h), constant cruise / stala predkosc bazowa
BOOST_STEP = 4.5        # m/s per boost level / na poziom doladowania
MAX_LEVEL = 8           # 26 + 8 * 4.5 = 62 m/s (~223 km/h)
TURBO_BOOST = 16.0      # extra m/s in turbo: 78 m/s (~281 km/h)
MISS_LEVEL_DROP = 2     # levels lost per missed power-up / spadek za ominiecie
CRASH_LEVEL_DROP = 4    # levels lost in a crash / spadek za zderzenie
SPEED_UP = 12.0         # m/s^2 towards a higher target / przyspieszanie
TURBO_SPEED_UP = 20.0
SPEED_DOWN = 6.0        # m/s^2 towards a lower target / zwalnianie
BRAKE = 12.0            # m/s^2 at full brake / pelny hamulec
END_BRAKE = 5.0         # m/s^2 automatic stop at the end / hamowanie na koncu
OFFROAD_SPEED = 14.0    # m/s limit beside the road / poza droga
OFFROAD_DRAG = 9.0      # m/s^2 smooth slow-down off the road
STEER_LATERAL = 0.26    # sideways m/s per m/s of speed at full lock
STEER_LATERAL_MAX = 15.0    # m/s: the trail stays drivable at top speed / szlak przejezdny
CENTRIFUGAL = 0.30      # outward drift in curves / znoszenie na zakretach
WHEEL_MAX_DEG = 110.0   # full lock / pelny skret kierownicy
STEER_RATE = 5.5        # keys and stick: lock fractions per second
STEER_RETURN = 5.0      # self-centering when released / powrot do srodka
GRAB_DISTANCE = 0.35    # m from the wheel centre to grab it / zasieg chwytu
STICK_DEADZONE = 0.2
EYE_HEIGHT = 1.2        # seated eye height / oczy osoby siedzacej
# Desktop only: the picture widens with the speed. In VR the lenses fix the view.
# Tylko monitor: kadr rozszerza sie z predkoscia. W goglach FOV jest staly.
FOV_TEXT = 50.0         # deg, vertical, while the text board is shown / z tablica
FOV_DRIVE = 66.0        # slow drive / wolna jazda
FOV_FAST = 86.0         # top speed in turbo / pelna predkosc w turbo
FOV_SECONDS = 0.35      # smooth, never a jump / plynnie, bez skoku
SEAT_ADJUST = 0.4       # max vertical VR calibration / max korekta wysokosci
SEED = 1986

# Gentle curves; the view never rotates / Lagodne zakrety, widok sie nie obraca
CURVE_MAX = 0.0028      # 1/m, radius >= ~360 m / promien >= ~360 m
CURVE_START = 150.0     # m of straight road first / najpierw prosta
CURVE_EASE = 200.0
CURVE_WAVE = 150.0

# Text board: explanation at the start only / tablica tylko na poczatku
TEXT_SECONDS = 6.0      # stays this long after START / tyle zostaje po starcie
BOARD_MOVE_SECONDS = 2.5
BOARD_DROP = 0.75       # hides behind the hood / chowa sie za maske

# Session phases, s after START / Fazy sesji, s od startu
POWERUPS_FROM = 6.0     # power-ups start, marker 11 / start power-upow
CLOSING_AT = 280.0      # no new power-ups, back to cruise, marker 13

# Power-ups and feedback / Power-upy i informacja zwrotna
POWERUP_POOL = 8
POWERUP_GAP = (46.0, 78.0)  # m between crystals, drawn each time / losowy odstep
POWERUP_FIRST = 80.0    # m ahead of the car for the first one / pierwszy
POWERUP_SPAWN = 200.0   # m: they appear near the horizon / pojawiaja sie daleko
POWERUP_FADE = 45.0     # m of fade-in from the horizon colour
POWERUP_LANES = (-5.1, -1.7, 1.7, 5.1)  # traffic lanes / pasy aut
CRYSTAL_HALF = 5.4      # m: crystals and orbs anywhere across the road / w poprzek drogi
CRYSTAL_JUMPS = ((.18, 0.0, 1.4), (.47, 1.6, 3.8), (.35, 4.0, 7.5))  # chance, m min, max
POWERUP_HEIGHT = 1.1
POWERUP_SIZE = 0.45
PICKUP_AHEAD = 2.6      # m: decided at the tip of the hood / rozstrzygniecie
PICKUP_RADIUS = 1.15    # m sideways tolerance / tolerancja boczna
MAGNET_RANGE = 22.0     # m: a crystal in reach leans towards the car / przyciaganie
SPAWN_FADE = 0.6        # s: nothing pops in, also right after the start
# Pickup burst: local, no camera shake or time stop. White flashes share one
# budget (FLASH_GAP), at most two per second; moving lights come on top of it.
# Efekt zebrania: lokalny, bez ruchu kamery; bialych blyskow najwyzej dwa na
# sekunde, do tego dochodza ruchome swiatla (zob. Bezpieczenstwo w dokumentacji).
FLASH_GAP = 0.5         # s between bright flashes / odstep miedzy blyskami
EFFECT_POOL = 3
EFFECT_SECONDS = 0.95
FLASH_SECONDS = 0.22    # soft glow at the crystal / miekka poswiata
FLASH_RADIUS = 0.75     # m at ~3 m from the eyes
RING_SECONDS = 0.42
SPARKS_BURST = 18       # fly outwards / rozpryskuja sie
SPARKS_HOMING = 6       # fly to the combo counter / leca do licznika combo
SPARKS_MILESTONE = (26, 10)
HOMING_DELAY = 0.16
HOMING_STEP = 0.035
HOMING_SECONDS = 0.34
POPUP_SECONDS = 0.8
MILESTONE_EVERY = 5     # bigger reward every n-th combo / wieksza nagroda
MILESTONE_WORDS = (u'SUPER!', u'MEGA!', u'ULTRA!', u'KOSMOS!', u'LEGENDA!')

# Orb trail: a random pattern to the next crystal, charges the turbo
# Szlak kulek: losowy wzor do nastepnego krysztalu, laduje turbo
ORB_COUNT = (3, 7)      # orbs between two crystals / kulek miedzy krysztalami
ORB_SOUNDS = 8          # orb_1.wav .. orb_8.wav, a rising run / rosnacy pochod
ORB_POOL = 44
TRAIL_PATTERNS = (('smooth', 1), ('slalom', 3), ('wave', 3), ('swerve', 2),
                  ('detour', 2), ('scatter', 3))    # name, weight / wzor, waga
TRAIL_SLOPE = 0.16      # m sideways per m ahead: always drivable / zawsze przejezdny
TRAIL_SWING = (1.1, 2.3)  # m: size of the weave / szerokosc wezyka
ORB_HEIGHT = 0.85
ORB_HOP = 0.55          # m: waves also go up and down / fale ida tez w gore
LINE_POOL = 52          # glowing line linking the trail / swiecaca linia szlaku
LINE_LIGHT = 0.2
LINE_NEAR = 3.0         # m: ends at the tip of the hood / konczy sie przy masce
ORB_SIZE = 0.17
ORB_NEAR = 9.0          # m: closer orbs stop growing in view / z bliska nie rosna
ORB_RADIUS = 0.95       # m sideways tolerance / tolerancja boczna
ORB_FLY_SECONDS = 0.28  # into the bar on the dashboard / lot do paska na desce

# Turbo: full bar = a few seconds of top speed, cars can be smashed
CHARGE_CRYSTAL = 0.05
CHARGE_ORB = 0.009
CHARGE_NEAR = 0.08
TURBO_SECONDS = 8.0
TURBO_GRACE = 1.0       # s after turbo without a penalty / ochrona po turbo
TURBO_RADIUS = 1.7      # m: a little easier to collect / troche latwiejsze zbieranie
ARCH_COUNT = 5          # neon tunnel in turbo / tunel w turbo
ARCH_SPACING = 50.0
ARCH_WAVE = 140.0       # m/s: the tunnel lights up from the car outwards
ARCH_ON_SECONDS = 0.5
ARCH_OFF_SECONDS = 1.5
ARCH_LIGHT = 0.42
BAR_POS = (-0.8, 0.946, 0.602)
BAR_LENGTH = 1.6

# Traffic: cars cruise at one steady speed and change lanes smoothly
# Ruch uliczny: auta jada rowno wlasna predkoscia i plynnie zmieniaja pas
TRAFFIC_AFTER = 4       # crystals before the first car / najpierw same krysztaly
TRAFFIC_CHANCE = (0.55, 0.9)    # per gap between crystals, start .. later
TRAFFIC_RAMP = 2500.0   # m until the higher chance / narastanie
TRAFFIC_GAP = 16.0      # m: never closer to each other / odstep miedzy autami
CAR_SPEED = 15.0        # m/s (~54 km/h), independent of the player / niezaleznie od gracza
CAR_SIDE_SPEED = 3.0    # m/s while changing lanes / przy zmianie pasa
CAR_SIDE_ACCEL = 6.0    # m/s^2: smooth start and end of the manoeuvre
CAR_LOOK = 36.0         # m: drives around a crystal in its lane / omija krysztal
CAR_CLEAR = 26.0        # m: not right behind a crystal either / ani tuz za nim
CAR_HOLD = 1.3          # s before the meeting: no more lane changes / trzyma pas
CAR_POOL = 10
CAR_HALF_LENGTH = 1.9
CAR_HIT = 1.45          # m sideways: collision / zderzenie
CAR_TURBO_HIT = 1.8     # in turbo the player has to aim at them / trzeba wcelowac
CAR_NEAR = 2.9          # m sideways: close pass bonus / bonus za bliski przejazd
KNOCK_SECONDS = 1.3     # a hit car is thrown aside / trafione auto odlatuje
SMASH_BONUS = 2         # combo for a smashed car / combo za rozbite auto

# Sky dolphin: attacks at fixed times, the same for every participant
# Delfin na niebie: atakuje w stalych chwilach, tak samo dla kazdego
DOLPHIN_TIMES = (40.0, 100.0, 160.0, 220.0)  # s after START, marker 25
DOLPHIN_HP = 2          # lasers needed / trafienia potrzebne do zestrzelenia
DOLPHIN_LENGTH = 16.0   # m, far ahead in the sky / daleko na niebie
DOLPHIN_STATION = (18.0, 88.0, 23.0)  # m: sideways swing, distance, height
DOLPHIN_FROM = (0.0, 74.0, 430.0)     # it comes out of the sun / wylania sie ze slonca
DOLPHIN_ENTER = 3.5     # s
DOLPHIN_STAY = 28.0     # s of attack, then it swims away (marker 28)
DOLPHIN_LEAVE = 3.0
DOLPHIN_FALL = 2.4      # s of falling after it is shot down / spadanie
DOLPHIN_LEAP = (7.0, 1.8, 9.0)  # every s, lasting s, m high / skok co 7 s
DOLPHIN_FIRE_EVERY = (2.9, 2.0)  # s between shots: healthy, hurt / miedzy strzalami
DOLPHIN_CHARGE = 0.75   # s of warning: it glows and turns to the player
SHOT_SECONDS = 0.85     # flight from the dolphin to the road / lot na droge
SHOT_LEAD = 1.7         # s of reaction time at the current speed / czas reakcji
SHOT_RANGE = (45.0, 140.0)  # m ahead where it lands / gdzie laduje
SHOT_SPREAD = 0.6       # m around the player's position / rozrzut
VOLLEY_CHANCE = 0.45    # hurt dolphin: three shots, room left at the side
VOLLEY_GAP = 3.0        # m between the shots of a volley
SHOT_POOL = 6
HAZARD_RADIUS = 1.25    # m sideways: hit / trafienie
HAZARD_NEAR = 2.7       # m: close pass bonus / bonus za bliski przejazd
HAZARD_Y = 1.15
ZAP_LEVEL_DROP = 3      # levels lost when hit / spadek po trafieniu
LASER_FIRST = 3         # gold laser crystal: n-th crystal after the dolphin comes
LASER_EVERY = 4         # then every n-th crystal / potem co n-ty krysztal
LASER_SECONDS = 0.35    # beam flight to the dolphin / lot wiazki
DOLPHIN_BONUS = 5       # combo for shooting it down / combo za zestrzelenie
DOLPHIN_CHARGE_BONUS = 0.35   # turbo bar for it / pasek turbo
DOLPHIN_TRAFFIC = 0.5   # less traffic during an attack / mniej aut podczas ataku

# Big effects / Duze efekty
WRECK_POOL = 6
WRECK_SECONDS = 1.1
WRECK_SHARDS = 18
SHOCK_SECONDS = 0.9     # light ring running over the ground / fala po ziemi
SHOCK_RADIUS = 70.0
FIREWORK_POOL = 6
FIREWORK_SECONDS = 1.5
FIREWORK_STEP = 0.28    # s between launches / odstep miedzy wystrzalami
SHOUT_SECONDS = 0.9
STREAK_TILES = 6        # light streaks beside the road / smugi swiatla
STREAK_TILE = 30.0
STREAKS_PER_TILE = 20
STREAK_SPEED = 1.6      # x car speed
STREAK_LIGHT = 0.6
RUSH_FROM = 30.0        # m/s: streaks start to show / smugi od tej predkosci
RUSH_FULL = 66.0
POSTS = True            # reflector posts by the road: speed cue / slupki przy drodze
GATE_COUNT = 5
GATE_SPACING = 50.0
NEAR_DIM = (9.0, 45.0)   # m: neon dims on the way past the eyes / przygasa z bliska
ENERGY_SECONDS = 2.0    # neon gates follow the boost over >= 2 s / plynnie
COMBO_POS = (-0.52, 0.98, 0.68)
SPEEDO_POS = (0.52, 0.985, 0.68)  # km/h on the right of the dashboard / predkosciomierz
COMBO_POP_SECONDS = 0.12 # fade-in of the counter / pojawienie sie licznika
COMBO_PUNCH = 0.55      # springy jump of the counter / sprezysty podskok
COMBO_GLOW_RISE = 0.15  # s; one smooth swell per crystal / lagodne rozjasnienie
COMBO_GLOW_HOLD = 0.7   # until the sparks have landed / az dolecia iskry
COMBO_GLOW_FALL = 0.45
COMBO_FADE_SECONDS = 0.8 # fade-out after a lost combo / wygaszanie po utracie
VIBRATION_SECONDS = 0.07
VIBRATION_BASE = 0.35   # amplitude 0..1, + VIBRATION_STEP per combo
VIBRATION_STEP = 0.06
SOUND_LEVELS = 8        # pickup_1.wav .. pickup_8.wav, rising pitch
SOUND_LOOP = (6, 7, 8, 7) # melody above level 8 / melodia powyzej 8
MILESTONE_SOUNDS = 3    # milestone_1.wav .. milestone_3.wav
EVENT_SOUNDS = ('combo_lost', 'turbo', 'smash', 'crash', 'near',
                'dolphin_in', 'dolphin_charge', 'dolphin_shot', 'hazard_land', 'zapped',
                'laser_pickup', 'laser_fire', 'dolphin_hurt', 'dolphin_down', 'dolphin_gone')

# Music: synced 150 BPM loops, fade in with the game / petle muzyki wchodza z gra
MUSIC_LAYERS = ('music_base', 'music_drive', 'music_turbo', 'music_boss')
MUSIC_VOLUME = 0.6      # leaves room for the effects / zostawia miejsce na efekty
MUSIC_FADE = 1.0        # s from silence to full / czas narastania
# Speed sound: three loops crossfaded by speed (volume only, no pitch control)
# Dzwiek predkosci: trzy petle przenikane wedlug predkosci
HUM_LAYERS = ('hum_1', 'hum_2', 'hum_3')
HUM_SPEEDS = (26.0, 48.0, 76.0)   # m/s where each loop is loudest / najglosniej
HUM_VOLUME = 0.5
HUM_FADE = 0.25

if GENTLE:
    # Calmer variant if the full speed is uncomfortable / gdy pelna za mocna.
    BASE_SPEED, BOOST_STEP, TURBO_BOOST = 12.0, 2.5, 4.0
    SPEED_UP = TURBO_SPEED_UP = 4.0
    CAR_SPEED, FOV_FAST = 7.0, 74.0
    STREAK_LIGHT, ARCH_COUNT, POSTS = 0.0, 0, False

# Scene layout (m) / Uklad sceny
ROAD_HALF = 7.0
LATERAL_LIMIT = ROAD_HALF + 2.0
SLOT_STEP = 8.0         # cross lines rarer = less flicker at speed
GRID_STEP = 4.0
SLOT_NEAR = -16.0
SLOT_FAR = 240.0
GRID_FAR = 170.0
GRID_HALF = 140.0
DASH_LENGTH = 3.4
PROFILE_STEP = 2.0
PALMS_PER_SIDE = 11
PALM_SPACING = 23.0
PALM_GAP = 3.5
PALM_FADE = 45.0
RECYCLE_BEHIND = 16.0
SKY_RADIUS = 900.0
SUN_Z = 560.0
SUN_Y = 95.0            # disc from ~-2.5 to ~22 deg elevation / od -2,5 do 22 st.
SUN_RADIUS = 120.0
CITY_Z = 440.0
BOARD_Z = 3.0
TEXT_Y = 0.99
WHEEL_CENTER = (0.0, 0.88, 0.44)
WHEEL_RADIUS = 0.19
WHEEL_TILT = 25.0       # deg, top away from the driver / gora od kierowcy

# Palette sampled from the reference image / Paleta z obrazu referencyjnego
SKY_TOP = '#440444'
SKY_HORIZON = '#4F0B71'
SUN_BANDS = ['#F09070', '#FC6A92', '#FB49D2', '#F52CDC']  # horizon -> top
NEON_MAGENTA = '#F030F0'
NEON_PINK = '#F03090'
NEON_DEEP = '#D01090'
NEON_CYAN = '#30E0F0'
GROUND = '#1F0526'
ROAD = '#550553'
PALM_FROND = '#7010B0'
PALM_TRUNK = '#5010B0'
DANGER = '#FF2E56'      # cars to avoid / auta do omijania
GOLD = '#FFD36E'
COMBO_TINTS = [NEON_CYAN, NEON_MAGENTA, '#FF5FA8', SUN_BANDS[0], GOLD]
CITY = '#160426'
COCKPIT = '#12031A'
HOOD = '#2A0838'
BOARD = '#1A0422'
TEXT = '#FCE6F6'

WELCOME_TEXT = (u'VAPORWAVE DRIVE\n'
                u'Zbieraj kryształy i kulki – auto przyspiesza.\n'
                u'Omijaj czerwone auta i pierścienie od delfina.\n'
                u'Złoty kryształ = laser w delfina. Dwa trafienia!\n'
                u'Pełny pasek na desce = TURBO: rozbijaj auta!\n'
                u'Skręt: strzałki w bok albo chwyć kierownicę (grip).\n'
                u'Hamulec: strzałka w dół / lewy spust (zeruje combo).\n'
                u'Dyskomfort? Hamuj, zamknij oczy lub zdejmij gogle.\n'
                u'ENTER lub A – start')
END_TEXT = (u'Koniec przejażdżki.\n'
            u'Najlepsze combo: x%d. Rozbite auta: %d\n'
            u'Zestrzelone delfiny: %d\n'
            u'R – od nowa, ESC – wyjście.')

display = start_display()
mode = display[0]
# Desktop: fixed forward view, arrows drive. VR: physical head tracking only.
# Desktop: staly widok do przodu, strzalki sluza do jazdy. VR: tylko sledzenie glowy.

def home():
    # Desktop: restore view. VR: re-align the seat with the head (when parked).
    # Desktop: przywroc widok. VR: dopasuj fotel do glowy (na postoju).
    if mode == 'DESKTOP':
        viz.MainView.setPosition([0, EYE_HEIGHT, 0])
        viz.MainView.setEuler([0, 0, 0])
    elif 'experience' in globals():
        experience.recalibrate()

# ----- YOUR SCENE / TWOJA SCENA -----

def rgb(value):
    value = value.lstrip('#')
    return tuple(int(value[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def clamp(value, low, high):
    return max(low, min(high, value))


def ease_out_back(t):
    # Fast start, slight overshoot, settles at 1 / lekkie przestrzelenie.
    t = clamp(t, 0.0, 1.0) - 1.0
    return 1.0 + 2.9 * t * t * t + 1.9 * t * t


def light(color, k):
    # Colour of an additive node: black adds nothing / czern nic nie dodaje.
    return tuple(clamp(c * k, 0.0, 1.0) for c in color)


def v_add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def v_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_cross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def v_norm(a):
    length = math.sqrt(v_dot(a, a)) or 1.0
    return (a[0] / length, a[1] / length, a[2] / length)


def quat_rotate(q, v):
    # Vizard quaternion [x, y, z, w] (same formula as examples/art_portal).
    u, w = (q[0], q[1], q[2]), q[3]
    a = v_scale(u, 2.0 * v_dot(u, v))
    b = v_scale(v, w * w - v_dot(u, u))
    c = v_scale(v_cross(u, v), 2.0 * w)
    return v_add(v_add(a, b), c)


def wrap_angle(a):
    while a > math.pi:
        a -= 2 * math.pi
    while a < -math.pi:
        a += 2 * math.pi
    return a


def flat(node):
    # Neon look: no lighting, both faces visible / Neony: bez oswietlenia.
    node.disable(viz.LIGHTING)
    node.disable(viz.CULL_FACE)
    return node


def mesh(triangles, color):
    # One colour per node (pattern from Leaves on a Stream).
    viz.startLayer(viz.TRIANGLES)
    for tri in triangles:
        for point in tri:
            viz.vertex(point)
    node = viz.endLayer()
    node.color(color)
    return flat(node)


def glow_mesh(triangles):
    """Additive light (GL_ONE, GL_ONE as in Vizard's pit.py): fades to black.
    Swiatlo addytywne: kolor czarny = niewidoczne, wiec zanika bez alpha."""
    node = mesh(triangles, (0.0, 0.0, 0.0))
    node.enable(viz.BLEND)
    node.blendFunc(viz.GL_ONE, viz.GL_ONE)
    node.disable(viz.DEPTH_WRITE)
    node.drawOrder(100)
    node.visible(False)
    return node


def circle(radius, segments):
    return [(radius * math.cos(2 * math.pi * k / segments),
             radius * math.sin(2 * math.pi * k / segments), 0.0) for k in range(segments + 1)]


def glow_triangles(layers=24, segments=24):
    # Stacked unit discs add up to a soft radial glow, brightest in the middle.
    # Nalozone kola sumuja sie w miekka poswiate (kolor dotyczy jednej warstwy).
    triangles = []
    for i in range(1, layers + 1):
        points = circle((i / float(layers)) ** 1.7, segments)
        triangles.extend([((0.0, 0.0, 0.0), p, q) for p, q in zip(points, points[1:])])
    return triangles


def ring_triangles(widths=(.012, .03, .06, .11), segments=48):
    # Unit ring: thin bright line with a soft edge / cienka linia z poswiata.
    triangles = []
    for w in widths:
        inner, outer = circle(1.0 - w, segments), circle(1.0 + w, segments)
        for k in range(segments):
            a, b, c, d = inner[k], outer[k], outer[k + 1], inner[k + 1]
            triangles.extend([(a, b, c), (a, c, d)])
    return triangles


def arch_triangles(radius, widths=(.010, .026, .055), segments=28):
    # Half ring standing on the road, soft edge / polpierscien nad droga.
    triangles = []
    for w in widths:
        arcs = [[(r * math.cos(math.pi * k / segments), r * math.sin(math.pi * k / segments), 0.0)
                 for k in range(segments + 1)] for r in (radius * (1.0 - w), radius * (1.0 + w))]
        for k in range(segments):
            a, b, c, d = arcs[0][k], arcs[1][k], arcs[1][k + 1], arcs[0][k + 1]
            triangles.extend([(a, b, c), (a, c, d)])
    return triangles


def gem_triangles(r):
    # Small octahedron / maly osmioscian.
    x = [(r, 0, 0), (0, 0, r), (-r, 0, 0), (0, 0, -r)]
    triangles = []
    for i in range(4):
        a, b = x[i], x[(i + 1) % 4]
        triangles.extend([((0, r, 0), a, b), ((0, -r, 0), b, a)])
    return triangles


def spark_triangles():
    # Unit streak along +X, head at 0, two layers: core and glow / smuga iskry.
    triangles = []
    for half, tail in ((.05, -.8), (.13, -1.0)):
        head, back = (half * 1.6, 0.0, 0.0), (tail, 0.0, 0.0)
        up, down = (-.05, half, 0.0), (-.05, -half, 0.0)
        triangles.extend([(head, up, back), (head, back, down)])
    return triangles


def colored_mesh(kind, vertices, width=None):
    # vertices: [(point, colour), ...]; colour per vertex via viz.vertexColor.
    viz.startLayer(kind)
    if width is not None:
        viz.lineWidth(width)
    for point, color in vertices:
        viz.vertexColor(list(color))
        viz.vertex(point)
    return flat(viz.endLayer())


def add_quad(out, corners, colors):
    a, b, c, d = corners
    ca, cb, cc, cd = colors
    out.extend([(a, ca), (b, cb), (c, cc), (a, ca), (c, cc), (d, cd)])


def add_line(out, a, b, ca, cb):
    out.extend([(a, ca), (b, cb)])


def box_triangles(center, size):
    cx, cy, cz = center
    x, y, z = [s * .5 for s in size]
    p = [(cx - x, cy - y, cz - z), (cx + x, cy - y, cz - z),
         (cx + x, cy + y, cz - z), (cx - x, cy + y, cz - z),
         (cx - x, cy - y, cz + z), (cx + x, cy - y, cz + z),
         (cx + x, cy + y, cz + z), (cx - x, cy + y, cz + z)]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
             (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)]
    triangles = []
    for a, b, c, d in faces:
        triangles.extend([(p[a], p[b], p[c]), (p[a], p[c], p[d])])
    return triangles


def beam_triangles(p0, p1, thickness):
    # Square prism between two points / Belka miedzy dwoma punktami.
    axis = v_norm(v_sub(p1, p0))
    ref = (0, 1, 0) if abs(axis[1]) < .9 else (1, 0, 0)
    u = v_scale(v_norm(v_cross(axis, ref)), thickness * .5)
    v = v_scale(v_norm(v_cross(axis, u)), thickness * .5)
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ring0 = [v_add(v_add(p0, v_scale(u, a)), v_scale(v, b)) for a, b in corners]
    ring1 = [v_add(v_add(p1, v_scale(u, a)), v_scale(v, b)) for a, b in corners]
    triangles = []
    for i in range(4):
        j = (i + 1) % 4
        triangles.append((ring0[i], ring0[j], ring1[j]))
        triangles.append((ring0[i], ring1[j], ring1[i]))
    return triangles


def frame_triangles(half_w, half_h, t, z=0.0):
    # Empty rectangle outline in the XY plane / Pusta rama w plaszczyznie XY.
    bars = [(-half_w, half_h - t, half_w, half_h),
            (-half_w, -half_h, half_w, -half_h + t),
            (-half_w, -half_h, -half_w + t, half_h),
            (half_w - t, -half_h, half_w, half_h)]
    triangles = []
    for x0, y0, x1, y1 in bars:
        a, b, c, d = (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)
        triangles.extend([(a, b, c), (a, c, d)])
    return triangles


def line_mesh(segments, color, width):
    # Neon wire: one colour per node, so it can be recoloured / druty neonowe.
    viz.startLayer(viz.LINES)
    viz.lineWidth(width)
    for a, b in segments:
        viz.vertex(a)
        viz.vertex(b)
    node = viz.endLayer()
    node.color(color)
    return flat(node)


def strip_triangles(widths=(.06, .2)):
    # Unit strip on the ground from z=0 to z=1, soft edges / pasek na ziemi.
    triangles = []
    for w in widths:
        a, b, c, d = (-w, 0.0, 0.0), (w, 0.0, 0.0), (w, 0.0, 1.0), (-w, 0.0, 1.0)
        triangles.extend([(a, b, c), (a, c, d)])
    return triangles


def interp(table, t):
    # Piecewise linear lookup in ((t, value), ...) / interpolacja z tabeli.
    for (t0, v0), (t1, v1) in zip(table, table[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * clamp((t - t0) / (t1 - t0), 0.0, 1.0)
    return table[-1][1]


def forward(yaw, pitch):
    """Car-frame direction of a node's +Z (Vizard: positive pitch looks down).
    Kierunek osi +Z obiektu (w Vizardzie dodatni pitch to w dol)."""
    y, p = math.radians(yaw), math.radians(pitch)
    return (math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p))


def turn_to(angle, goal, k):
    # Smooth turn along the shorter way (degrees) / plynny obrot krotsza droga.
    delta = (goal - angle + 180.0) % 360.0 - 180.0
    return angle + delta * k


def curvature(s):
    """Road curvature (1/m) at distance s: straight start, then gentle bends.
    Krzywizna drogi: prosty poczatek, potem lagodne luki przedzielone prostymi."""
    if s < CURVE_START:
        return 0.0
    ease = smoothstep((s - CURVE_START) / CURVE_EASE)
    wave = .62 * math.sin(s / CURVE_WAVE) + .38 * math.sin(s / (CURVE_WAVE * .43) + 2.1)
    shaped = math.copysign(max(abs(wave) - .22, 0.0) / .78, wave)
    return CURVE_MAX * ease * shaped


class RoadProfile(object):
    """Centre line of the road relative to the car (car always aligned).

    Out-run-style 'curved world': the road bends ahead of the car and the
    bend flows towards the player; nothing rotates the viewpoint.
    """

    def __init__(self):
        self.back = int(math.ceil((RECYCLE_BEHIND + SLOT_STEP) / PROFILE_STEP))
        self.ahead = int(math.ceil((SLOT_FAR + SLOT_STEP) / PROFILE_STEP))
        size = self.back + self.ahead + 1
        self.x = [0.0] * size
        self.slope = [0.0] * size

    def update(self, s):
        h, b = PROFILE_STEP, self.back
        self.x[b] = self.slope[b] = 0.0
        for j in range(b, b + self.ahead):
            k = curvature(s + (j - b) * h + h * .5)
            self.slope[j + 1] = self.slope[j] + k * h
            self.x[j + 1] = self.x[j] + (self.slope[j] + self.slope[j + 1]) * .5 * h
        for j in range(b, 0, -1):
            k = curvature(s + (j - b) * h - h * .5)
            self.slope[j - 1] = self.slope[j] - k * h
            self.x[j - 1] = self.x[j] - (self.slope[j] + self.slope[j - 1]) * .5 * h

    def at(self, d):
        f = clamp(d / PROFILE_STEP + self.back, 0.0, len(self.x) - 1.0001)
        i = int(f)
        t = f - i
        return (self.x[i] + (self.x[i + 1] - self.x[i]) * t,
                self.slope[i] + (self.slope[i + 1] - self.slope[i]) * t)


class VaporwaveWorld(object):
    """Procedural vaporwave landscape in the car's frame of reference.

    Static (never move): sky, stars, sun, mountains, city, ground, cockpit.
    Flowing towards the player: road slots with grid, palms. Plus the
    steering wheel and the text board. In VR the whole frame is aligned
    once with the seated player's head (calibrate), never during driving.
    """

    def __init__(self, display):
        self.mode = display[0]
        self.head = display[3].getSensor() if display[3] is not None else None
        self.rng = random.Random(SEED)
        self.static_nodes = []
        self.offset, self.yaw0, self.cos0, self.sin0 = (0.0, 0.0, 0.0), 0.0, 1.0, 0.0
        self.calibrated = self.mode != 'VR'
        self.ground = rgb(GROUND)
        self.profile = RoadProfile()
        self.s = 0.0
        self.car_u = 0.0
        self.energy = self.rush = self.turbo = 0.0
        self.clock, self.flash_at = 0.0, -10.0
        self.fov = 0.0
        viz.clip(0.1, 3000)
        viz.clearcolor(*rgb(SKY_TOP))
        self._build_sky()
        self._build_sun()
        self._build_mountains()
        self._build_city()
        self.keep(colored_mesh(viz.TRIANGLES, self._ground_quad()))
        self._build_slots()
        self._build_palms()
        self._build_gates()
        self._build_arches()
        self._build_streaks()
        self._build_fireworks()
        self._build_cockpit()
        self._build_wheel()
        self._build_board()
        self._build_powerups()
        self._build_orbs()
        self._build_lines()
        self._build_cars()
        self._build_dolphin()
        self._build_shots()
        self._build_beams()
        self._build_effects()
        self._build_wrecks()
        self._build_shouts()
        self._build_bar()
        self._build_combo()
        self._build_speedo()
        self._build_hands()
        self.reset()

    # ---- frame of reference / uklad odniesienia ----
    def keep(self, node):
        self.static_nodes.append(node)
        return node

    def place(self, node, p, yaw=0.0, pitch=0.0, roll=0.0):
        c, s = self.cos0, self.sin0
        node.setPosition([self.offset[0] + p[0] * c + p[2] * s,
                          self.offset[1] + p[1],
                          self.offset[2] - p[0] * s + p[2] * c])
        node.setEuler([self.yaw0 + yaw, pitch, roll])

    def to_local(self, p):
        q = v_sub(p, self.offset)
        c, s = self.cos0, self.sin0
        return (q[0] * c - q[2] * s, q[1], q[0] * s + q[2] * c)

    def set_frame(self, offset, yaw):
        self.offset, self.yaw0 = tuple(offset), yaw
        self.cos0, self.sin0 = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for node in self.static_nodes:
            node.setPosition(list(self.offset))
            node.setEuler([yaw, 0, 0])
        self.update(0.0, self.s, self.car_u, self.energy, self.rush, self.turbo)

    def calibrate(self):
        """VR: put the seat where the player sits, facing where they look."""
        if self.mode != 'VR' or self.head is None:
            return False
        try:
            p = list(self.head.getPosition())
            q = list(self.head.getQuat())
        except Exception as exc:
            print('Head pose unavailable / Brak pozycji glowy:', exc)
            return False
        if p[1] < 0.3:
            return False
        forward = quat_rotate(q, (0.0, 0.0, 1.0))
        yaw = math.degrees(math.atan2(forward[0], forward[2]))
        lift = clamp(p[1] - EYE_HEIGHT, -SEAT_ADJUST, SEAT_ADJUST)
        self.set_frame((p[0], lift, p[2]), yaw)
        self.calibrated = True
        print('Seat aligned / Fotel dopasowany: yaw %.0f, lift %.2f' % (yaw, lift))
        return True

    def road_pose(self, d, u=0.0):
        """Car-frame (x, z, yaw) of a point d ahead and u beside the road centre."""
        x, slope = self.profile.at(d)
        a = math.atan(slope)
        return (x + u * math.cos(a) - self.car_u, d - u * math.sin(a), math.degrees(a))

    # ---- far layers (static) / dalekie warstwy (nieruchome) ----
    def _build_sky(self):
        top, horizon = rgb(SKY_TOP), rgb(SKY_HORIZON)
        rings = [(-30.0, horizon), (0.0, horizon), (140.0, mix(horizon, top, .55)),
                 (520.0, top), (900.0, top)]
        segments = 64
        verts = []

        def at(angle, y):
            return (SKY_RADIUS * math.sin(angle), y, SKY_RADIUS * math.cos(angle))

        for i in range(segments):
            a0 = 2 * math.pi * i / segments
            a1 = 2 * math.pi * (i + 1) / segments
            for (y0, c0), (y1, c1) in zip(rings, rings[1:]):
                add_quad(verts, (at(a0, y0), at(a1, y0), at(a1, y1), at(a0, y1)),
                         (c0, c0, c1, c1))
        self.keep(colored_mesh(viz.TRIANGLES, verts))

        # Stars: small static quads, no twinkling / gwiazdy bez migotania.
        rng = self.rng
        star = rgb('#FFD8F4')
        radius = SKY_RADIUS - 5
        verts = []
        for i in range(260):
            angle = rng.uniform(0, 2 * math.pi)
            y = radius * math.tan(math.radians(rng.uniform(9, 62)))
            if y > SKY_RADIUS - 20:
                continue
            size = rng.uniform(1.0, 2.4)
            color = mix(star, top, rng.uniform(0, .5))
            center = (radius * math.sin(angle), y, radius * math.cos(angle))
            side = (math.cos(angle) * size, 0, -math.sin(angle) * size)
            up = (0, size, 0)
            add_quad(verts, (v_sub(v_sub(center, side), up), v_sub(v_add(center, side), up),
                             v_add(v_add(center, side), up), v_add(v_sub(center, side), up)),
                     (color,) * 4)
        self.keep(colored_mesh(viz.TRIANGLES, verts))

    def _build_sun(self):
        bands = [rgb(c) for c in SUN_BANDS]
        horizon = rgb(SKY_HORIZON)

        def sun_color(t):
            # t: 0 at the bottom of the disc, 1 at the top.
            scaled = t * (len(bands) - 1)
            i = min(int(scaled), len(bands) - 2)
            return mix(bands[i], bands[i + 1], scaled - i)

        # Horizontal gaps, wider near the horizon, kept above the city skyline.
        # Poziome przerwy, szersze przy horyzoncie, widoczne nad miastem.
        gaps = [(.15, .032), (.23, .027), (.31, .022), (.39, .017), (.47, .013), (.55, .009)]

        def in_gap(t):
            for center, half in gaps:
                if abs(t - center) < half:
                    return True
            return False

        # Soft halo behind the disc / poswiata za tarcza.
        verts = []
        halo_in = mix(horizon, bands[2], .35)
        segments = 72
        for i in range(segments):
            a0 = 2 * math.pi * i / segments
            a1 = 2 * math.pi * (i + 1) / segments
            r0, r1 = SUN_RADIUS * .98, SUN_RADIUS * 1.4
            z = SUN_Z + 4

            def p(a, r):
                return (r * math.sin(a), SUN_Y + r * math.cos(a), z)

            add_quad(verts, (p(a0, r0), p(a1, r0), p(a1, r1), p(a0, r1)),
                     (halo_in, halo_in, horizon, horizon))
        self.keep(colored_mesh(viz.TRIANGLES, verts))

        # Striped disc built from horizontal slices / tarcza z poziomych pasow.
        verts = []
        slices = 96
        for i in range(slices):
            t0, t1 = i / float(slices), (i + 1) / float(slices)
            if in_gap((t0 + t1) * .5):
                continue
            y0 = -SUN_RADIUS + 2 * SUN_RADIUS * t0
            y1 = -SUN_RADIUS + 2 * SUN_RADIUS * t1
            w0 = math.sqrt(max(SUN_RADIUS ** 2 - y0 ** 2, 0.0))
            w1 = math.sqrt(max(SUN_RADIUS ** 2 - y1 ** 2, 0.0))
            c0, c1 = sun_color(t0), sun_color(t1)
            add_quad(verts, ((-w0, SUN_Y + y0, SUN_Z), (w0, SUN_Y + y0, SUN_Z),
                             (w1, SUN_Y + y1, SUN_Z), (-w1, SUN_Y + y1, SUN_Z)),
                     (c0, c0, c1, c1))
        self.keep(colored_mesh(viz.TRIANGLES, verts))

    def _build_mountains(self):
        # Wireframe silhouettes on both sides of the sun / siatkowe gory.
        rng = self.rng
        horizon = rgb(SKY_HORIZON)
        neon = rgb(NEON_MAGENTA)
        layers = [(500.0, mix(self.ground, horizon, .55), mix(neon, horizon, .55), 90.0),
                  (390.0, mix(self.ground, horizon, .25), mix(neon, horizon, .30), 60.0)]
        for z, fill, line, peak in layers:
            fill_verts, line_verts = [], []
            for side in (-1, 1):
                x = 70.0 + rng.uniform(0, 20)
                points = [(side * x, 0.0)]
                while x < 760:
                    x += rng.uniform(25, 60)
                    height = rng.uniform(.25, 1.0) * peak * min(1.0, (x - 40) / 160.0)
                    points.append((side * x, height))
                points.append((side * (x + 30), 0.0))
                for (x0, y0), (x1, y1) in zip(points, points[1:]):
                    add_quad(fill_verts, ((x0, 0, z), (x1, 0, z), (x1, y1, z), (x0, y0, z)),
                             (fill,) * 4)
                    add_line(line_verts, (x0, y0, z - .5), (x1, y1, z - .5), line, line)
                    add_line(line_verts, (x1, y1, z - .5), (x1, 0, z - .5), line, fill)
            self.keep(colored_mesh(viz.TRIANGLES, fill_verts))
            self.keep(colored_mesh(viz.LINES, line_verts, width=1.5))

    def _build_city(self):
        # Skyline in front of the sun, static lit windows / miasto, okna bez migotania.
        rng = self.rng
        city = rgb(CITY)
        lights = [(rgb(NEON_PINK), .6), (rgb(NEON_CYAN), .25), (rgb('#FFC6A0'), .15)]
        triangles, windows = [], []
        x = -150.0
        while x < 150:
            width = rng.uniform(6, 16)
            depth = rng.uniform(10, 18)
            center_x = x + width * .5
            # Max ~44 m (~6 deg): the sun stripes stay visible above the skyline.
            height = rng.uniform(6, 18) + 26 * math.exp(-(center_x / 70.0) ** 2) * rng.uniform(.3, 1.0)
            center_z = CITY_Z + rng.uniform(0, 40)
            triangles.extend(box_triangles((center_x, height * .5, center_z), (width, height, depth)))
            front = center_z - depth * .5 - .05
            row_y = 3.0
            while row_y < height - 2:
                col_x = x + 1.2
                while col_x < x + width - 1.6:
                    if rng.random() < .28:
                        pick, total = rng.random(), 0.0
                        color = lights[0][0]
                        for candidate, weight in lights:
                            total += weight
                            if pick <= total:
                                color = candidate
                                break
                        color = mix(color, city, rng.uniform(.1, .45))
                        add_quad(windows, ((col_x, row_y, front), (col_x + 1.3, row_y, front),
                                           (col_x + 1.3, row_y + .9, front), (col_x, row_y + .9, front)),
                                 (color,) * 4)
                    col_x += 2.6
                row_y += 3.2
            x += width + rng.uniform(0, 4)
        self.keep(mesh(triangles, city))
        self.keep(colored_mesh(viz.TRIANGLES, windows))

    def _ground_quad(self):
        g, far = self.ground, 880.0
        verts = []
        add_quad(verts, ((-far, 0, -far), (far, 0, -far), (far, 0, far), (-far, 0, far)), (g,) * 4)
        return verts

    # ---- road slots with grid (flowing) / odcinki drogi z siatka (plyna) ----
    def _fade(self, color, d, u=0.0, near=20.0, far=GRID_FAR):
        # Distance fade replaces fog (fog API not verified for 8.3.1).
        distance = math.sqrt(d * d + u * u)
        return mix(color, self.ground, smoothstep((distance - near) / (far - near)))

    def _build_slots(self):
        """Fixed slots along the road; each frame they shift by the distance
        modulo SLOT_STEP and follow the bend, so colours stay baked in."""
        road = rgb(ROAD)
        edge = mix(rgb(NEON_MAGENTA), self.ground, .15)
        dash = mix(rgb(NEON_PINK), self.ground, .2)
        grid = mix(rgb(NEON_MAGENTA), self.ground, .25)
        self.slots = []
        count = int(round((SLOT_FAR - SLOT_NEAR) / SLOT_STEP))
        for i in range(count):
            base = SLOT_NEAR + i * SLOT_STEP
            d0 = base - SLOT_STEP * .5         # mean distance while shifting
            d1 = d0 + SLOT_STEP
            tris = []
            c0 = self._fade(road, d0, near=60.0, far=SLOT_FAR - 10.0)
            c1 = self._fade(road, d1, near=60.0, far=SLOT_FAR - 10.0)
            add_quad(tris, ((-ROAD_HALF, .04, -.03), (ROAD_HALF, .04, -.03),
                            (ROAD_HALF, .04, SLOT_STEP + .03), (-ROAD_HALF, .04, SLOT_STEP + .03)),
                     (c0, c0, c1, c1))
            c0, c1 = self._fade(edge, d0), self._fade(edge, d1)
            for side in (-1, 1):
                x0, x1 = side * (ROAD_HALF - .35), side * (ROAD_HALF - .2)
                add_quad(tris, ((x0, .07, 0), (x1, .07, 0), (x1, .07, SLOT_STEP), (x0, .07, SLOT_STEP)),
                         (c0, c0, c1, c1))
            cd = self._fade(dash, (d0 + d1) * .5)
            for u in (-ROAD_HALF * .5, 0.0, ROAD_HALF * .5):
                add_quad(tris, ((u - .07, .07, 0), (u + .07, .07, 0),
                                (u + .07, .07, DASH_LENGTH), (u - .07, .07, DASH_LENGTH)), (cd,) * 4)
            if POSTS and i % 2 == 0:
                # Reflector posts every 16 m: close-by things rushing past show the
                # speed; they dim near the eyes like the gates (less flicker).
                # Slupki co 16 m: bliskie obiekty pokazuja predkosc; przygasaja z bliska.
                pole = self._fade(mix(rgb(COCKPIT), rgb(PALM_TRUNK), .5), d0)
                for side, neon in ((-1, rgb(NEON_CYAN)), (1, rgb(NEON_MAGENTA))):
                    cap = self._fade(mix(self.ground, neon, self._near_dim(d0, .25)), d0)
                    for tri in box_triangles((side * (ROAD_HALF + .6), .42, 0.0), (.1, .84, .1)):
                        tris.extend([(p, pole) for p in tri])
                    for tri in box_triangles((side * (ROAD_HALF + .6), .93, 0.0), (.16, .18, .16)):
                        tris.extend([(p, cap) for p in tri])
            road_node = colored_mesh(viz.TRIANGLES, tris)
            line_node = None
            if base < GRID_FAR:
                lines = []
                for side in (-1, 1):
                    u = ROAD_HALF + 1.0
                    while u < GRID_HALF:
                        c0 = self._fade(grid, d0, u)
                        add_line(lines, (side * u, .05, 0), (side * (u + GRID_STEP), .05, 0),
                                 c0, self._fade(grid, d0, u + GRID_STEP))
                        add_line(lines, (side * u, .05, 0), (side * u, .05, SLOT_STEP),
                                 c0, self._fade(grid, d1, u))
                        u += GRID_STEP
                line_node = colored_mesh(viz.LINES, lines, width=1.5)
            self.slots.append((base, road_node, line_node))

    def _update_slots(self):
        phase = self.s % SLOT_STEP
        for base, road_node, line_node in self.slots:
            x, z, yaw = self.road_pose(base - phase)
            self.place(road_node, (x, 0, z), yaw)
            if line_node is not None:
                self.place(line_node, (x, 0, z), yaw)

    # ---- palms (object pool) / palmy (pula obiektow) ----
    def _make_palm(self, height, lean):
        rng = self.rng
        trunk, previous = [], None
        steps = 6
        for i in range(steps + 1):
            t = i / float(steps)
            point = (lean * t * t, height * t, 0.0)
            if previous is not None:
                trunk.extend(beam_triangles(previous, point, .42 - .2 * t))
            previous = point
        top = previous
        fronds = []
        count = 8
        for k in range(count):
            angle = 2 * math.pi * k / count + rng.uniform(-.2, .2)
            direction = (math.cos(angle), 0.0, math.sin(angle))
            side = (-math.sin(angle), 0.0, math.cos(angle))
            length = rng.uniform(2.8, 3.6)
            pairs = []
            for i in range(7):
                t = i / 6.0
                center = v_add(top, (direction[0] * length * t,
                                     .9 * t - 2.0 * t * t,
                                     direction[2] * length * t))
                half = .5 * math.sin(math.pi * min(t + .08, 1.0))
                pairs.append((v_sub(center, v_scale(side, half)), v_add(center, v_scale(side, half))))
            for (l0, r0), (l1, r1) in zip(pairs, pairs[1:]):
                fronds.extend([(l0, r0, r1), (l0, r1, l1)])
        return mesh(trunk, rgb(PALM_TRUNK)), mesh(fronds, rgb(PALM_FROND))

    def _build_palms(self):
        rng = self.rng
        self.palm_span = PALMS_PER_SIDE * PALM_SPACING
        self.palm_far = -RECYCLE_BEHIND + self.palm_span
        self.palm_hidden = mix(self.ground, rgb(SKY_HORIZON), .5)
        self.palms = []
        for side in (-1, 1):
            for i in range(PALMS_PER_SIDE):
                offset = PALM_SPACING * (.5 if side > 0 else 0.0)
                start = -RECYCLE_BEHIND + i * PALM_SPACING + offset + rng.uniform(0, 2)
                trunk, fronds = self._make_palm(rng.uniform(7.5, 11.0), side * rng.uniform(.3, 1.2))
                self.palms.append(dict(trunk=trunk, fronds=fronds, start=start, s=start,
                                       u=side * (ROAD_HALF + PALM_GAP + rng.uniform(0, 5.0)),
                                       fade=-1.0))

    def _update_palms(self):
        trunk_color, frond_color = rgb(PALM_TRUNK), rgb(PALM_FROND)
        for palm in self.palms:
            d = palm['s'] - self.s
            while d < -RECYCLE_BEHIND:
                palm['s'] += self.palm_span
                d += self.palm_span
            x, z, yaw = self.road_pose(d, palm['u'])
            self.place(palm['trunk'], (x, 0, z))
            self.place(palm['fronds'], (x, 0, z))
            # New palms emerge from the horizon colour, no pop-in.
            fade = smoothstep((self.palm_far - d) / PALM_FADE)
            if fade != palm['fade']:
                palm['fade'] = fade
                palm['trunk'].color(mix(self.palm_hidden, trunk_color, fade))
                palm['fronds'].color(mix(self.palm_hidden, frond_color, fade))

    # ---- neon gates, glow with the boost / neonowe bramy swieca z doladowaniem ----
    def _build_gates(self):
        half, top = ROAD_HALF + .9, 6.8
        tris = []
        for side in (-1, 1):
            tris.extend(box_triangles((side * half, top * .5, 0.0), (.24, top, .24)))
        tris.extend(box_triangles((0.0, top, 0.0), (2 * half + .24, .24, .24)))
        tris.extend(box_triangles((0.0, top - .55, 0.0), (2 * half - .6, .08, .08)))
        self.gate_dim = mix(self.ground, rgb(NEON_DEEP), .3)
        self.gate_neons = [rgb(NEON_MAGENTA), rgb(NEON_CYAN)]
        self.gate_span = GATE_COUNT * GATE_SPACING
        self.gate_far = -RECYCLE_BEHIND + self.gate_span
        self.gates = []
        for i in range(GATE_COUNT):
            start = 24.0 + i * GATE_SPACING
            self.gates.append(dict(node=mesh(tris, self.gate_dim), start=start, s=start,
                                   neon=self.gate_neons[i % 2], color=None))

    def _near_dim(self, d, floor):
        """Neon is bright in the distance and dims before it sweeps past the
        eyes, so a fast row of gates flickers less.
        Neon swieci w oddali i przygasa, zanim przeleci obok oczu."""
        return floor + (1.0 - floor) * smoothstep((d - NEAR_DIM[0]) / (NEAR_DIM[1] - NEAR_DIM[0]))

    def _update_gates(self):
        for gate in self.gates:
            d = gate['s'] - self.s
            while d < -RECYCLE_BEHIND:
                gate['s'] += self.gate_span
                d += self.gate_span
            x, z, yaw = self.road_pose(d)
            self.place(gate['node'], (x, 0, z), yaw)
            lit = mix(self.gate_dim, gate['neon'], (.15 + .85 * self.energy) * self._near_dim(d, .3))
            color = mix(self.palm_hidden, lit, smoothstep((self.gate_far - d) / PALM_FADE))
            if color != gate['color']:
                gate['color'] = color
                gate['node'].color(color)

    # ---- turbo tunnel / tunel w turbo ----
    def _build_arches(self):
        tris = arch_triangles(ROAD_HALF + 1.7)
        # Arrows on the road under every arch / swiecace strzalki na drodze.
        for z in (-5.0, 0.0, 5.0):
            for w in (.5, .9):
                for side in (-1, 1):
                    a, b = (0.0, .12, z + 2.4 + w), (side * 3.4, .12, z + w)
                    c, d = (side * 3.4, .12, z - w), (0.0, .12, z + 2.4 - w)
                    tris.extend([(a, b, c), (a, c, d)])
        self.arch_span = ARCH_COUNT * ARCH_SPACING
        self.arch_far = -RECYCLE_BEHIND + self.arch_span
        self.arch_wave = 0.0
        self.arches = []
        for i in range(ARCH_COUNT):
            start = 49.0 + i * ARCH_SPACING     # halfway between the gates
            self.arches.append(dict(node=glow_mesh(tris), start=start, s=start, light=0.0,
                                    color=self.gate_neons[(i + 1) % 2]))

    def _update_arches(self, dt):
        # Lights up from the car outwards, dims everywhere at once, no blinking.
        # Zapala sie falami od auta, gasnie lagodnie, bez migania.
        self.arch_wave = self.arch_wave + ARCH_WAVE * dt if self.turbo > 0.0 else 0.0
        for arch in self.arches:
            d = arch['s'] - self.s
            while d < -RECYCLE_BEHIND:
                arch['s'] += self.arch_span
                d += self.arch_span
            if self.turbo > 0.0 and d < self.arch_wave:
                arch['light'] = min(1.0, arch['light'] + dt / ARCH_ON_SECONDS)
            elif self.turbo <= 0.0:
                arch['light'] = max(0.0, arch['light'] - dt / ARCH_OFF_SECONDS)
            k = (ARCH_LIGHT * smoothstep(arch['light']) * self._near_dim(d, .15)
                 * smoothstep((self.arch_far - d) / PALM_FADE))
            if self._show(arch['node'], arch['color'], k):
                x, z, yaw = self.road_pose(d)
                self.place(arch['node'], (x, 0, z), yaw)

    # ---- light streaks beside the road / smugi swiatla obok drogi ----
    def _build_streaks(self):
        rng = random.Random(SEED + 23)
        tints = (rgb(NEON_CYAN), rgb(NEON_MAGENTA), rgb(SUN_BANDS[0]))
        self.streak_s = 0.0
        self.streaks = []
        for i in range(STREAK_TILES):
            tris = []
            for k in range(STREAKS_PER_TILE):
                x = rng.choice((-1, 1)) * rng.uniform(ROAD_HALF + 2.0, ROAD_HALF + 12.0)
                y, w = rng.uniform(.4, 8.0), rng.uniform(.02, .045)
                z0 = rng.uniform(0.0, STREAK_TILE - 8.0)
                z1 = z0 + rng.uniform(4.0, 8.0)
                for dx, dy in ((w, 0.0), (0.0, w)):
                    a, b = (x - dx, y - dy, z0), (x + dx, y + dy, z0)
                    tris.extend([(a, b, (x, y, z1)), (a, (x, y, z1), b)])
            self.streaks.append(dict(node=glow_mesh(tris), base=i * STREAK_TILE, color=tints[i % 3]))

    def _update_streaks(self, dt, ds):
        self.streak_s += ds * STREAK_SPEED
        span = STREAK_TILES * STREAK_TILE
        for tile in self.streaks:
            d = (tile['base'] - self.streak_s) % span - STREAK_TILE
            far = smoothstep((span - STREAK_TILE - d) / 50.0)
            k = STREAK_LIGHT * self.rush * far
            if self._show(tile['node'], tile['color'], k):
                x, z, yaw = self.road_pose(d)
                self.place(tile['node'], (x, 0, z), yaw)

    # ---- fireworks over the city, shock wave on the ground / fajerwerki i fala ----
    def _build_fireworks(self):
        self.show_rng = rng = random.Random(SEED + 41)
        self.fireworks, self.firework_queue, self.firework_next = [], [], 0
        self.firework_side = 1
        for i in range(FIREWORK_POOL):
            tris = []
            for k in range(34):
                angle = 2 * math.pi * k / 34 + rng.uniform(-.06, .06)
                r1 = rng.uniform(.6, 1.0)
                r0, w = r1 * rng.uniform(.25, .5), .030
                c, n = (math.cos(angle), math.sin(angle), 0.0), (-math.sin(angle), math.cos(angle), 0.0)
                tip, tail = v_scale(c, r1), v_scale(c, r0)
                tris.append((tail, v_add(tip, v_scale(n, w)), v_sub(tip, v_scale(n, w))))
                tris.append((v_add(tip, v_scale(n, w)), v_scale(c, r1 + .04), v_sub(tip, v_scale(n, w))))
            self.fireworks.append(dict(node=glow_mesh(tris), age=None, pos=(0, 0, 0), size=1.0,
                                       color=rgb(NEON_CYAN)))
        ring = ring_triangles((.02, .05, .10), 56)
        self.shocks = [dict(node=glow_mesh(ring), age=None, color=rgb(NEON_CYAN)) for i in range(2)]
        self.shock_next = 0

    def celebrate(self, count):
        """Queue fireworks far above the city / fajerwerki daleko nad miastem."""
        rng = self.show_rng
        for i in range(count):
            self.firework_side = -self.firework_side
            self.firework_queue.append(
                (i * FIREWORK_STEP, (self.firework_side * rng.uniform(95, 260), rng.uniform(120, 215),
                                     CITY_Z - 25.0),
                 rng.uniform(50, 85), rgb(rng.choice((NEON_CYAN, NEON_MAGENTA, SUN_BANDS[0], GOLD)))))

    def shock(self, color):
        wave = self.shocks[self.shock_next]
        self.shock_next = (self.shock_next + 1) % len(self.shocks)
        wave.update(age=0.0, color=color)

    def _update_show(self, dt):
        waiting = []
        for delay, pos, size, color in self.firework_queue:
            if delay > 0.0:
                waiting.append((delay - dt, pos, size, color))
                continue
            rocket = self.fireworks[self.firework_next]
            self.firework_next = (self.firework_next + 1) % FIREWORK_POOL
            rocket.update(age=0.0, pos=pos, size=size, color=color)
        self.firework_queue = waiting
        for rocket in self.fireworks:
            if rocket['age'] is None:
                continue
            rocket['age'] += dt
            t = rocket['age'] / FIREWORK_SECONDS
            if t >= 1.0:
                rocket['age'] = None
                rocket['node'].visible(False)
                continue
            # Quick bloom, long fade / szybki rozkwit, dlugie gasniecie.
            bright = smoothstep(t / .06) * (1.0 - t) ** 1.3
            if self._show(rocket['node'], rocket['color'], bright):
                x, y, z = rocket['pos']
                self.place(rocket['node'], (x, y - 18.0 * t * t, z))
                rocket['node'].setScale([rocket['size'] * (1.0 - (1.0 - t) ** 4)] * 3)
        for wave in self.shocks:
            if wave['age'] is None:
                continue
            wave['age'] += dt
            t = wave['age'] / SHOCK_SECONDS
            if t >= 1.0:
                wave['age'] = None
                wave['node'].visible(False)
                continue
            if self._show(wave['node'], wave['color'], .3 * (1.0 - t) ** 1.4):
                radius = 4.0 + SHOCK_RADIUS * t
                self.place(wave['node'], (0.0, .16, 2.0), 0.0, 90.0)
                wave['node'].setScale([radius, radius, 1.0])

    # ---- cockpit (fixed) / kokpit (nieruchomy) ----
    def _build_cockpit(self):
        dark, hood = rgb(COCKPIT), rgb(HOOD)
        self.trim = trim = mix(rgb(NEON_PINK), dark, .35)
        # Dashboard below the windshield / deska rozdzielcza.
        self.keep(mesh(box_triangles((0, .74, .80), (1.72, .36, .38)), dark))
        self.keep(mesh(beam_triangles((-.8, .925, .615), (.8, .925, .615), .014), trim))
        # Generic hood, no brand features / ogolna maska bez cech marki.
        hood_tris = []
        a, b, c, d = (-.84, .9, .98), (.84, .9, .98), (.72, .80, 2.5), (-.72, .80, 2.5)
        hood_tris.extend([(a, b, c), (a, c, d)])
        for p, q in ((a, d), (b, c), (d, c)):
            hood_tris.extend([(p, q, (q[0], .55, q[2])), (p, (q[0], .55, q[2]), (p[0], .55, p[2]))])
        self.keep(mesh(hood_tris, hood))
        edge = []
        edge.extend(beam_triangles((-.84, .905, .98), (-.72, .805, 2.5), .02))
        edge.extend(beam_triangles((.84, .905, .98), (.72, .805, 2.5), .02))
        self.keep(mesh(edge, trim))
        # Windshield frame, doors, floor, roof, B-pillars (open at the back).
        # Rama szyby, drzwi, podloga, dach, slupki B (tyl otwarty).
        body = []
        body.extend(beam_triangles((-.86, .92, .97), (-.76, 1.62, .30), .07))
        body.extend(beam_triangles((.86, .92, .97), (.76, 1.62, .30), .07))
        body.extend(beam_triangles((-.76, 1.62, .30), (.76, 1.62, .30), .07))
        for side in (-1, 1):
            body.extend(box_triangles((side * .9, .7, .15), (.08, .5, 1.7)))
            body.extend(beam_triangles((side * .9, .95, -.65), (side * .78, 1.62, -.75), .07))
        body.extend(box_triangles((0, .35, .15), (1.8, .04, 1.7)))
        body.extend(box_triangles((0, 1.64, -.25), (1.6, .04, 1.1)))
        self.keep(mesh(body, dark))
        sills = []
        for side in (-1, 1):
            sills.extend(beam_triangles((side * .86, .955, -.7), (side * .86, .955, .98), .014))
        self.keep(mesh(sills, trim))
        # Steering column (fixed) / kolumna kierownicy (nieruchoma).
        column_end = (WHEEL_CENTER[0], WHEEL_CENTER[1] - .07, WHEEL_CENTER[2] + .24)
        self.keep(mesh(beam_triangles(WHEEL_CENTER, column_end, .05), mix(dark, rgb(PALM_TRUNK), .25)))

    def _build_wheel(self):
        # Wheel in its own XY plane, rotated by roll / kierownica obracana roll.
        tris, segments = [], 32
        points = [(WHEEL_RADIUS * math.cos(2 * math.pi * i / segments),
                   WHEEL_RADIUS * math.sin(2 * math.pi * i / segments), 0.0)
                  for i in range(segments + 1)]
        for p, q in zip(points, points[1:]):
            tris.extend(beam_triangles(p, q, .024))
        for angle in (0.0, math.pi, 1.5 * math.pi):
            tris.extend(beam_triangles((0, 0, 0), (WHEEL_RADIUS * math.cos(angle),
                                                   WHEEL_RADIUS * math.sin(angle), 0.0), .02))
        tris.extend(box_triangles((0, 0, 0), (.07, .07, .04)))
        self.wheel = mesh(tris, mix(rgb(COCKPIT), rgb(PALM_TRUNK), .3))
        # Neon mark at the top of the rim shows the wheel's rotation.
        self.wheel_mark = mesh(box_triangles((0, WHEEL_RADIUS, -.012), (.05, .03, .03)), self.trim)

    def place_wheel(self, angle_deg):
        # Clockwise for the driver = turn right = negative roll (left-handed axes).
        for node in (self.wheel, self.wheel_mark):
            self.place(node, WHEEL_CENTER, 0.0, WHEEL_TILT, -angle_deg)

    def wheel_frame(self):
        """Car-frame axes of the wheel plane: right, up (tilted), normal."""
        t = math.radians(WHEEL_TILT)
        return (1.0, 0.0, 0.0), (0.0, math.cos(t), math.sin(t))

    # ---- text board / tablica z tekstem ----
    def _build_board(self):
        board = []
        add_quad(board, ((-1.05, .70, BOARD_Z), (1.05, .70, BOARD_Z),
                         (1.05, 1.28, BOARD_Z), (-1.05, 1.28, BOARD_Z)), (rgb(BOARD),) * 4)
        self.board = colored_mesh(viz.TRIANGLES, board)
        self.board_frame = mesh([tuple((p[0], p[1] + .99, p[2]) for p in tri)
                                 for tri in frame_triangles(1.07, .3, .012, BOARD_Z - .005)],
                                mix(rgb(NEON_DEEP), rgb(BOARD), .3))
        self.text = viz.addText3D('')
        self.text.alignment(viz.ALIGN_CENTER_CENTER)
        self.text.setScale([.048, .048, .048])
        self.text.color(*rgb(TEXT))
        self.text.disable(viz.LIGHTING)
        self.board_text = None
        self.board_level = 1.0
        self.board_target = 1.0
        self.board_enabled = True

    def set_board(self, message, shown, instant=False):
        if message is not None and message != self.board_text:
            self.text.message(message)
            self.board_text = message
        self.board_target = 1.0 if shown else 0.0
        if instant:
            self.board_level = self.board_target

    def toggle_board(self):
        self.board_enabled = not self.board_enabled

    def _update_board(self, dt):
        # Slides behind the hood instead of blinking out / chowa sie za maske.
        if self.board_level < self.board_target:
            self.board_level = min(self.board_target, self.board_level + dt / BOARD_MOVE_SECONDS)
        elif self.board_level > self.board_target:
            self.board_level = max(self.board_target, self.board_level - dt / BOARD_MOVE_SECONDS)
        drop = (1.0 - smoothstep(self.board_level)) * BOARD_DROP
        visible = self.board_enabled and self.board_level > 0.001
        for node in (self.board, self.board_frame, self.text):
            node.visible(visible)
        self.place(self.board, (0, -drop, 0))
        self.place(self.board_frame, (0, -drop, 0))
        self.place(self.text, (0, TEXT_Y - drop, BOARD_Z - .02))

    # ---- field of view on the monitor / kat widzenia na monitorze ----
    def set_view(self, dt, speed):
        """Wider picture at higher speed: the road rushes past faster although
        the camera does not move. VR is skipped, the headset sets its own view.
        Szerszy kadr przy wiekszej predkosci; w goglach bez zmian."""
        if self.mode != 'DESKTOP':
            return
        top = BASE_SPEED + MAX_LEVEL * BOOST_STEP + TURBO_BOOST
        goal = FOV_DRIVE + (FOV_FAST - FOV_DRIVE) * smoothstep(speed / top)
        goal += (FOV_TEXT - goal) * smoothstep(self.board_level)
        fov = goal if dt <= 0.0 else self.fov + (goal - self.fov) * (1.0 - math.exp(-dt / FOV_SECONDS))
        if abs(fov - self.fov) > .005:
            self.fov = fov
            viz.fov(fov)

    # ---- power-ups: faceted crystals with a glow / krysztaly z poswiata ----
    def _crystal_facets(self):
        # Alternating light and dark faces glitter while the crystal spins.
        # Na przemian jasne i ciemne scianki migocza przy obrocie.
        r = POWERUP_SIZE
        top, bottom = (0.0, r, 0.0), (0.0, -r, 0.0)
        ring = [(r * .58 * math.cos(k * math.pi / 3), 0.0, r * .58 * math.sin(k * math.pi / 3))
                for k in range(6)]
        facets = ([], [])
        for i in range(6):
            a, b = ring[i], ring[(i + 1) % 6]
            facets[i % 2].append((top, a, b))
            facets[(i + 1) % 2].append((bottom, b, a))
        return facets

    def _build_powerups(self):
        bright, dark = self._crystal_facets()
        halo = [tuple(v_scale(p, POWERUP_SIZE * 1.5) for p in tri)
                for tri in ring_triangles((.02, .05), 32)]
        glow = glow_triangles(16, 20)
        self.crystal_colors = dict(
            crystal=([mix(rgb(NEON_CYAN), (1.0, 1.0, 1.0), .25),
                      mix(rgb(NEON_CYAN), rgb(PALM_TRUNK), .45), rgb(NEON_MAGENTA)], rgb(NEON_CYAN), 1.0),
            # Gold laser crystal: bigger, other colours / zloty krysztal-laser.
            laser=([mix(rgb(GOLD), (1.0, 1.0, 1.0), .35), mix(rgb(GOLD), rgb(NEON_DEEP), .35),
                    rgb(NEON_CYAN)], rgb(GOLD), 1.4))
        self.powerups = []
        for i in range(POWERUP_POOL):
            item = dict(parts=[mesh(bright, rgb(NEON_CYAN)), mesh(dark, rgb(NEON_CYAN)),
                               mesh(halo, rgb(NEON_MAGENTA))], kind='crystal',
                        glow=glow_mesh(glow), active=False, s=0.0, u=0.0, age=0.0, fade=-1.0)
            self.show_powerup(item, False)
            self.powerups.append(item)

    def show_powerup(self, item, shown):
        for node in item['parts']:
            node.visible(shown)
        item['glow'].visible(shown)

    def magnet(self, d, offset, radius=PICKUP_RADIUS):
        """0..1: how strongly a crystal within reach leans towards the car.
        Only a visual hint; the pickup test uses the real lane position."""
        reach = smoothstep((radius * 1.2 - abs(offset)) / (radius * .6))
        return reach * smoothstep((MAGNET_RANGE - d) / MAGNET_RANGE)

    def place_powerup(self, item, pose, d, spin, pull=0.0):
        colors, glow, size = self.crystal_colors[item['kind']]
        x, z, yaw = pose
        x *= 1.0 - .7 * pull
        y = POWERUP_HEIGHT + .12 * math.sin(math.radians(spin * 2.0)) * (1.0 - pull)
        scale = [size * (1.0 + .3 * pull)] * 3
        # The laser crystal's halo spins the other way / pierscien kreci sie odwrotnie.
        halo = -spin * 1.5 if item['kind'] == 'laser' else 0.0
        for node, turn in zip(item['parts'], (spin, spin, halo)):
            self.place(node, (x, y, z), yaw + turn)
            node.setScale(scale)
        self.place(item['glow'], (x, y, z + .1), yaw)
        item['glow'].setScale([size * (1.15 + .5 * pull)] * 3)
        # Crystals emerge from the horizon colour, no pop-in / bez wyskakiwania.
        fade = self.spawn_fade(item, d, POWERUP_SPAWN)
        item['glow'].color(light(glow, fade * (.024 + .02 * pull)))
        if fade != item['fade']:
            item['fade'] = fade
            for node, color in zip(item['parts'], colors):
                node.color(mix(self.palm_hidden, color, fade))

    def spawn_fade(self, item, d, far):
        # Distance and age: objects always emerge from the horizon colour.
        return smoothstep((far - d) / POWERUP_FADE) * smoothstep(item['age'] / SPAWN_FADE)

    # ---- orb trail / szlak kulek ----
    def _build_orbs(self):
        self.orb_color = mix(rgb(SUN_BANDS[0]), (1.0, 1.0, 1.0), .4)
        tris = gem_triangles(ORB_SIZE)
        self.orbs = []
        for i in range(ORB_POOL):
            orb = dict(node=mesh(tris, self.orb_color), active=False, fly=None, s=0.0, u=0.0,
                       y=ORB_HEIGHT, note=1, age=0.0, fade=-1.0, start=(0.0, 0.0, 0.0))
            orb['node'].visible(False)
            self.orbs.append(orb)

    def show_orb(self, orb, shown):
        orb['node'].visible(shown)

    def place_orb(self, orb, pose, d, spin, size=1.0):
        self.place(orb['node'], (pose[0], orb['y'], pose[1]), pose[2] + spin)
        orb['node'].setScale([max(.01, size * min(1.0, max(d, 1.0) / ORB_NEAR))] * 3)
        fade = self.spawn_fade(orb, d, POWERUP_SPAWN)
        if fade != orb['fade']:
            orb['fade'] = fade
            orb['node'].color(mix(self.palm_hidden, self.orb_color, fade))

    def fly_orb(self, orb, dt):
        """Collected orb glides into the turbo bar instead of blinking out.
        Zebrana kulka wlatuje do paska turbo, zamiast mignac."""
        orb['fly'] += dt / ORB_FLY_SECONDS
        t = orb['fly']
        if t >= 1.0:
            orb['fly'] = None
            self.show_orb(orb, False)
            return
        x0, y0, z0 = orb['start']
        x1, y1, z1 = BAR_POS[0] + BAR_LENGTH * self.bar_level, BAR_POS[1], BAR_POS[2]
        e = t * t * (3.0 - 2.0 * t)
        z = z0 + (z1 - z0) * e
        self.place(orb['node'], (x0 + (x1 - x0) * e, y0 + (y1 - y0) * e + .35 * e * (1.0 - e), z), 400.0 * t)
        orb['node'].setScale([z / ORB_NEAR * (1.0 - .45 * t)] * 3)

    # ---- glowing line along the trail / swiecaca linia wzdluz szlaku ----
    def _build_lines(self):
        strip = strip_triangles()
        self.lines = []
        for i in range(LINE_POOL):
            self.lines.append(dict(node=glow_mesh(strip), active=False, a=(0.0, 0.0), b=(0.0, 0.0),
                                   age=0.0, color=rgb((NEON_CYAN, NEON_PINK)[i % 2])))

    def place_line(self, line, d0, u0, d1, u1):
        """Segment of the racing line between two trail points on the road.
        Odcinek linii szlaku miedzy dwoma punktami na drodze."""
        x0, z0, yaw0 = self.road_pose(d0, u0)
        x1, z1, yaw1 = self.road_pose(d1, u1)
        dx, dz = x1 - x0, z1 - z0
        far = smoothstep((POWERUP_SPAWN - d1) / POWERUP_FADE) * smoothstep(line['age'] / SPAWN_FADE)
        k = LINE_LIGHT * far * (.35 + .65 * smoothstep((d0 - LINE_NEAR) / 14.0))
        if self._show(line['node'], line['color'], k):
            self.place(line['node'], (x0, .09, z0), math.degrees(math.atan2(dx, dz)))
            line['node'].setScale([1.0, 1.0, max(.01, math.hypot(dx, dz))])

    # ---- traffic: generic neon cars / ruch uliczny: ogolne neonowe auta ----
    def _build_cars(self):
        body = box_triangles((0, .56, 0), (1.74, .46, 3.8))
        body.extend(box_triangles((0, .98, .1), (1.36, .40, 1.7)))
        neon = box_triangles((0, .70, -1.93), (1.56, .12, .05))
        for side in (-1, 1):
            neon.extend(beam_triangles((side * .88, .34, -1.9), (side * .88, .34, 1.9), .06))
            neon.extend(beam_triangles((side * .68, 1.18, -.75), (side * .68, 1.18, .95), .05))
            neon.extend(beam_triangles((side * .68, 1.18, -.75), (side * .80, .80, -.95), .05))
        neon.extend(beam_triangles((-.88, .34, -1.92), (.88, .34, -1.92), .06))
        neon.extend(beam_triangles((-.68, 1.18, -.75), (.68, 1.18, -.75), .05))
        self.car_body = mix(rgb(HOOD), rgb(PALM_TRUNK), .25)
        self.cars = []
        for i in range(CAR_POOL):
            car = dict(body=mesh(body, self.car_body), neon=mesh(neon, rgb(DANGER)), active=False,
                       s=0.0, u=0.0, vu=0.0, lane=0, side=1, age=0.0, near=9.0,
                       knock=None, look=None)
            self.show_car(car, False)
            self.cars.append(car)

    def show_car(self, car, shown):
        car['body'].visible(shown)
        car['neon'].visible(shown)

    def place_car(self, car, pose, d):
        x, z, yaw = pose
        # The nose points where the car is going / przod w kierunku jazdy.
        yaw += math.degrees(math.atan2(car['vu'], CAR_SPEED))
        for node in (car['body'], car['neon']):
            self.place(node, (x, 0, z), yaw)
        self._color_car(car, self.spawn_fade(car, d, POWERUP_SPAWN))

    def _color_car(self, car, fade):
        # Red = avoid, cyan = smash it / czerwone omijaj, cyjanowe rozbijaj.
        look = (fade, self.turbo)
        if look != car['look']:
            car['look'] = look
            car['body'].color(mix(self.palm_hidden, self.car_body, fade))
            car['neon'].color(mix(self.palm_hidden, mix(rgb(DANGER), rgb(NEON_CYAN), self.turbo), fade))

    def knock_car(self, car, pos, side, launched):
        """A hit car flies off (turbo) or spins away over the road (crash),
        always ahead and to the side, never towards the player's face.
        Trafione auto wylatuje w gore (turbo) albo odjezdza bokiem, obracajac sie."""
        car.update(knock=0.0, start=pos, push=(side * 8.0, 8.5, 17.0) if launched else (side * 6.5, 0.0, 9.0),
                   spin=(side * 200.0, -380.0) if launched else (side * 300.0, 0.0))

    def fly_car(self, car, dt):
        car['knock'] += dt
        t = car['knock']
        if t >= KNOCK_SECONDS:
            car['knock'] = None
            self.show_car(car, False)
            return
        x0, y0, z0 = car['start']
        vx, vy, vz = car['push']
        drag = (1.0 - math.exp(-1.2 * t)) / 1.2
        tilt = car['spin'][1] * t
        # Turns around its middle, not around the wheels / obraca sie wokol srodka.
        y = max(0.0, y0 + vy * t - 6.5 * t * t) + .6 * (1.0 - math.cos(math.radians(tilt)))
        for node in (car['body'], car['neon']):
            self.place(node, (x0 + vx * drag, y, z0 + vz * drag), car['spin'][0] * t, tilt)
        self._color_car(car, 1.0 - smoothstep((t / KNOCK_SECONDS - .45) / .55))

    # ---- the sky dolphin: own procedural model / delfin: wlasny model proceduralny ----
    def _dolphin_ring(self, t):
        """Body cross-section at t (0 tail .. 1 snout): centre y, z and radii.
        Przekroj ciala: srodek i promienie (ogon 0 .. pysk 1)."""
        size = DOLPHIN_LENGTH
        profile = ((0.0, .022), (.12, .036), (.32, .07), (.52, .093), (.70, .086), (.80, .074),
                   (.86, .058), (.90, .036), (.96, .022), (1.0, .006))
        r = size * interp(profile, t)
        y = size * (.012 * math.sin(math.pi * t) - .022 * smoothstep((t - .86) / .1))
        return y, size * (-.40 + .90 * t), r * .82, r

    def _dolphin_point(self, t, angle, grow=1.0):
        y, z, rx, ry = self._dolphin_ring(t)
        return (rx * grow * math.sin(angle), y + ry * grow * math.cos(angle), z)

    def _build_dolphin(self):
        size = DOLPHIN_LENGTH
        back = mix(rgb(PALM_FROND), rgb(NEON_MAGENTA), .35)
        side, belly = rgb(NEON_PINK), mix(rgb(NEON_CYAN), (1.0, 1.0, 1.0), .35)

        def skin(c, t):
            # Airbrushed vaporwave gradient: violet back, pink flanks, cyan belly.
            color = mix(side, back, smoothstep(c / .7)) if c > 0 else mix(side, belly, smoothstep(-c / .6))
            return mix(color, (1.0, .9, 1.0), .25 * smoothstep((t - .8) / .2))

        rings, around = 22, 14
        grid = []
        for i in range(rings + 1):
            t = i / float(rings)
            grid.append([(self._dolphin_point(t, 2 * math.pi * k / around),
                          skin(math.cos(2 * math.pi * k / around), t)) for k in range(around)])
        verts = []
        for i in range(rings):
            for k in range(around):
                k2 = (k + 1) % around
                add_quad(verts, (grid[i][k][0], grid[i][k2][0], grid[i + 1][k2][0], grid[i + 1][k][0]),
                         (grid[i][k][1], grid[i][k2][1], grid[i + 1][k2][1], grid[i + 1][k][1]))
        for i in (0, rings):     # closed tail end and snout / zamkniete konce
            y, z = self._dolphin_ring(i / float(rings))[:2]
            for k in range(around):
                (p, c), (q, d) = grid[i][k], grid[i][(k + 1) % around]
                verts.extend([((0.0, y, z), c), (p, c), (q, d)])
        fin = mix(back, rgb(NEON_MAGENTA), .4)
        top0, top1 = self._dolphin_point(.62, 0.0), self._dolphin_point(.44, 0.0)
        tip = (0.0, top1[1] + .13 * size, self._dolphin_ring(.34)[1])
        bend = (0.0, top1[1] + .07 * size, self._dolphin_ring(.47)[1])
        verts.extend([(top0, back), (bend, fin), (top1, back), (bend, fin), (tip, rgb(NEON_MAGENTA)), (top1, back)])
        for s in (-1, 1):
            root0, root1 = self._dolphin_point(.71, s * 2.2), self._dolphin_point(.63, s * 2.2)
            y, z, rx, ry = self._dolphin_ring(.67)
            flipper = (s * (rx + .12 * size), y - ry - .03 * size, self._dolphin_ring(.57)[1])
            verts.extend([(root0, side), (root1, back), (flipper, fin)])
            # Glowing eye / swiecace oko.
            eye = self._dolphin_point(.835, s * 1.2, 1.04)
            e, h = .016 * size, .011 * size
            a, b, c, d = v_add(eye, (0, h, 0)), v_add(eye, (0, 0, e)), v_add(eye, (0, -h, 0)), v_add(eye, (0, 0, -e))
            white = mix(rgb(NEON_CYAN), (1.0, 1.0, 1.0), .7)
            verts.extend([(a, white), (b, white), (c, white), (a, white), (c, white), (d, white)])
        # Neon wireframe over the skin, synthwave style / neonowa siatka.
        wire = []
        for k in range(0, around, around // 4):
            for i in range(rings):
                wire.append((self._dolphin_point(i / float(rings), 2 * math.pi * k / around, 1.02),
                             self._dolphin_point((i + 1) / float(rings), 2 * math.pi * k / around, 1.02)))
        for i in (3, 7, 11, 15, 18):
            for k in range(around):
                wire.append((self._dolphin_point(i / float(rings), 2 * math.pi * k / around, 1.02),
                             self._dolphin_point(i / float(rings), 2 * math.pi * (k + 1) / around, 1.02)))
        wire.extend([(top0, bend), (bend, tip), (tip, top1)])
        # Tail flukes on their own node, they flap / pletwa ogonowa osobno, macha.
        flukes, fluke_wire = [], []
        for s in (-1, 1):
            a, b, c = (0.0, 0.0, .02 * size), (s * .05 * size, 0.0, -.03 * size), (s * .17 * size, 0.0, -.11 * size)
            d, e = (s * .08 * size, 0.0, -.10 * size), (0.0, 0.0, -.065 * size)
            for tri in ((a, b, c), (a, c, d), (a, d, e)):
                flukes.extend([(p, mix(back, rgb(NEON_MAGENTA), abs(p[0]) / (.17 * size))) for p in tri])
            fluke_wire.extend([(a, b), (b, c), (c, d), (d, e)])
        self.dolphin = dict(body=colored_mesh(viz.TRIANGLES, verts),
                            wire=line_mesh(wire, rgb(NEON_CYAN), 2.0),
                            tail=colored_mesh(viz.TRIANGLES, flukes),
                            tail_wire=line_mesh(fluke_wire, rgb(NEON_CYAN), 2.0),
                            aura=glow_mesh(glow_triangles()), wire_color=None)
        self.show_dolphin(False)

    def show_dolphin(self, shown):
        for key in ('body', 'wire', 'tail', 'tail_wire'):
            self.dolphin[key].visible(shown)
        if not shown:
            self.dolphin['aura'].visible(False)

    def facing(self, pos):
        """Yaw and pitch that turn a flat disc towards the driver's eyes.
        Obrot plaskiej tarczy w strone oczu kierowcy."""
        x, y, z = pos
        return (math.degrees(math.atan2(x, z)),
                -math.degrees(math.atan2(y - EYE_HEIGHT, math.hypot(x, z))))

    def place_dolphin(self, pos, yaw, pitch, roll, flap, scale, aura, wire):
        dolphin = self.dolphin
        size = [max(scale, .001)] * 3
        for key in ('body', 'wire'):
            self.place(dolphin[key], pos, yaw, pitch, roll)
            dolphin[key].setScale(size)
        # The flukes hang at the end of the body and flap up and down.
        joint = v_sub(pos, v_scale(forward(yaw, pitch), .40 * DOLPHIN_LENGTH * scale))
        for key in ('tail', 'tail_wire'):
            self.place(dolphin[key], joint, yaw, pitch + flap, roll)
            dolphin[key].setScale(size)
        color, k = aura
        if self._show(dolphin['aura'], color, k * scale):
            self.place(dolphin['aura'], pos, *self.facing(pos))
            dolphin['aura'].setScale([DOLPHIN_LENGTH * .62 * scale] * 3)
        if wire != dolphin['wire_color']:
            dolphin['wire_color'] = wire
            dolphin['wire'].color(wire)
            dolphin['tail_wire'].color(wire)

    # ---- dolphin shots: flying orb, target on the road, ring hazard ----
    # ---- strzaly delfina: lecaca kula, cel na drodze, pierscien-przeszkoda ----
    def _build_shots(self):
        glow, ring = glow_triangles(16, 20), ring_triangles((.03, .07, .13), 40)
        self.shots = []
        for i in range(SHOT_POOL):
            shot = dict(core=glow_mesh(glow), ring=glow_mesh(ring), mark=glow_mesh(ring),
                        active=False, phase='fly', age=0.0, s=0.0, u=0.0, start=(0, 0, 0),
                        decided=False, near=9.0)
            self.hide_shot(shot)
            self.shots.append(shot)

    def hide_shot(self, shot):
        shot['active'] = False
        for key in ('core', 'ring', 'mark'):
            shot[key].visible(False)

    def place_shot(self, shot, pos, t, target):
        yaw, pitch = self.facing(pos)
        if self._show(shot['core'], rgb(DANGER), .45):
            self.place(shot['core'], pos, yaw, pitch)
            shot['core'].setScale([1.4] * 3)
        if self._show(shot['ring'], rgb(NEON_PINK), .35):
            self.place(shot['ring'], pos, yaw, pitch, 420.0 * t)
            shot['ring'].setScale([1.9] * 3)
        # The landing spot is marked at once, so the player can react.
        # Miejsce ladowania widac od razu, mozna zareagowac.
        x, z, road_yaw = target
        if self._show(shot['mark'], rgb(DANGER), .12 + .22 * t):
            self.place(shot['mark'], (x, .1, z), road_yaw, 90.0)
            r = HAZARD_RADIUS * (2.3 - 1.15 * smoothstep(t))
            shot['mark'].setScale([r, r, 1.0])

    def place_hazard(self, shot, pose, age):
        x, z, yaw = pose
        k = smoothstep(age / .15)
        if self._show(shot['ring'], rgb(DANGER), .5 * k):
            self.place(shot['ring'], (x, HAZARD_Y, z), yaw, 0.0, 140.0 * age)
            shot['ring'].setScale([HAZARD_RADIUS * (1.0 + .3 * (1.0 - k))] * 3)
        if self._show(shot['core'], rgb(NEON_PINK), .08 * k):
            self.place(shot['core'], (x, HAZARD_Y, z), yaw)
            shot['core'].setScale([HAZARD_RADIUS * .95] * 3)
        if self._show(shot['mark'], rgb(DANGER), .3):
            self.place(shot['mark'], (x, .1, z), yaw, 90.0)
            shot['mark'].setScale([HAZARD_RADIUS * 1.15, HAZARD_RADIUS * 1.15, 1.0])

    # ---- the car's laser / laser auta ----
    def _build_beams(self):
        core = beam_triangles((0, 0, 0), (0, 0, 1), .1)
        halo = beam_triangles((0, 0, 0), (0, 0, 1), .4)
        self.beams = [dict(core=glow_mesh(core), halo=glow_mesh(halo)) for i in range(2)]

    def place_beam(self, i, start, end, head, tail, k):
        """Beam from the hood to the dolphin, flying away from the player.
        Wiazka od maski do delfina, leci od gracza."""
        beam = self.beams[i]
        dx, dy, dz = v_sub(end, start)
        length = math.sqrt(dx * dx + dy * dy + dz * dz)
        span = length * (head - tail)
        shown = k > .004 and span > .05
        if not shown:
            beam['core'].visible(False)
            beam['halo'].visible(False)
            return
        yaw = math.degrees(math.atan2(dx, dz))
        pitch = -math.degrees(math.atan2(dy, math.hypot(dx, dz)))
        p0 = v_add(start, v_scale((dx, dy, dz), tail))
        for key, color, kk in (('core', mix(rgb(NEON_CYAN), (1.0, 1.0, 1.0), .6), k),
                               ('halo', rgb(NEON_CYAN), .35 * k)):
            if self._show(beam[key], color, kk):
                self.place(beam[key], p0, yaw, pitch)
                beam[key].setScale([1.0, 1.0, span])

    # ---- smashed car / rozbite auto ----
    def _build_wrecks(self):
        rng = random.Random(SEED + 53)
        glow, ring = glow_triangles(), ring_triangles()
        self.wrecks, self.wreck_next = [], 0
        for i in range(WRECK_POOL):
            shards = []
            for k in range(WRECK_SHARDS):
                r = rng.uniform(.16, .42)
                points = [(r * math.cos(a), r * math.sin(a), rng.uniform(-.1, .1))
                          for a in (rng.uniform(0, 1.5), rng.uniform(2, 3.6), rng.uniform(4.2, 5.8))]
                angle = k * 2.39996
                speed = rng.uniform(2.5, 8.5)
                shards.append(dict(node=glow_mesh([tuple(points)] * 2), life=rng.uniform(.6, 1.0),
                                   v=(math.cos(angle) * speed, abs(math.sin(angle)) * speed + 1.5,
                                      rng.uniform(5.0, 24.0)),
                                   spin=(rng.uniform(-500, 500), rng.uniform(-500, 500))))
            self.wrecks.append(dict(glow=glow_mesh(glow), rings=[glow_mesh(ring) for k in range(2)],
                                    shards=shards, age=None, pos=(0, 0, 0), color=rgb(NEON_CYAN),
                                    flash=1.0, size=1.0))

    def _hide_wreck(self, wreck):
        wreck['age'] = None
        for node in [wreck['glow']] + wreck['rings'] + [x['node'] for x in wreck['shards']]:
            node.visible(False)

    def wreck(self, pos, color, size=1.0):
        """Burst of light rings and shards; size scales it for the sky.
        Wybuch z pierscieni i odlamkow; size powieksza go na niebie."""
        wreck = self.wrecks[self.wreck_next]
        self.wreck_next = (self.wreck_next + 1) % WRECK_POOL
        self._hide_wreck(wreck)
        wreck.update(age=0.0, pos=pos, color=color, flash=self._flash_budget(), size=size)
        self._update_wrecks(0.0)

    def _update_wrecks(self, dt):
        white = (1.0, 1.0, 1.0)
        for wreck in self.wrecks:
            if wreck['age'] is None:
                continue
            wreck['age'] += dt
            age, color, size = wreck['age'], wreck['color'], wreck['size']
            x0, y0, z0 = wreck['pos']
            if age >= WRECK_SECONDS:
                self._hide_wreck(wreck)
                continue
            t = clamp(age / .3, 0.0, 1.0)
            if self._show(wreck['glow'], mix(white, color, .4 + .6 * t), .07 * (1.0 - t) ** 2 * wreck['flash']):
                self.place(wreck['glow'], wreck['pos'])
                wreck['glow'].setScale([1.7 * size * (.5 + .5 * ease_out_back(t))] * 3)
            for i, node in enumerate(wreck['rings']):
                t = clamp((age - .07 * i) / .55, 0.0, 1.0)
                if self._show(node, (color, rgb(NEON_MAGENTA))[i],
                              (.08, .26)[i] * (.4 + .6 * wreck['flash']) * (1.0 - t) ** 1.6 if t > 0.0 else 0.0):
                    if size > 1.5:
                        self.place(node, wreck['pos'], *self.facing(wreck['pos']))
                    else:
                        self.place(node, wreck['pos'])
                    node.setScale([size * (.6 + (3.4, 2.5)[i] * (1.0 - (1.0 - t) ** 3))] * 3)
            # Shards fly up, aside and forward, never at the player's face.
            # Odlamki leca w gore, na boki i do przodu, nigdy w twarz gracza.
            floor = .2 if size <= 1.5 else -99.0
            for k, shard in enumerate(wreck['shards']):
                bright = (.62 * (1.0 - clamp(age / (shard['life'] * WRECK_SECONDS), 0.0, 1.0)) ** .8
                          * (.1 + .9 * smoothstep(age / .18)))
                tint = (color, rgb(NEON_MAGENTA), rgb(NEON_PINK))[k % 3]
                if self._show(shard['node'], tint, bright):
                    vx, vy, vz = shard['v']
                    drag = (1.0 - math.exp(-2.2 * age)) / 2.2
                    y = max(floor, y0 + (vy * drag - 5.0 * age * age) * size)
                    self.place(shard['node'], (x0 + vx * drag * size, y, z0 + vz * drag * size),
                               shard['spin'][0] * age, 0.0, shard['spin'][1] * age)
                    shard['node'].setScale([size] * 3)

    # ---- short words over the road / krotkie hasla nad droga ----
    def _build_shouts(self):
        self.shouts, self.shout_next = [], 0
        for i in range(4):
            text = viz.addText3D('')
            text.alignment(viz.ALIGN_CENTER_CENTER)
            text.disable(viz.LIGHTING)
            text.visible(False)
            self.shouts.append(dict(node=text, age=None, pos=(0, 0, 0), size=1.0, color=rgb(TEXT)))

    def shout(self, message, color, pos, size):
        item = self.shouts[self.shout_next]
        self.shout_next = (self.shout_next + 1) % len(self.shouts)
        item['node'].message(message)
        item.update(age=0.0, pos=pos, size=size, color=color)

    def _update_shouts(self, dt):
        for item in self.shouts:
            if item['age'] is None:
                continue
            item['age'] += dt
            t = item['age'] / SHOUT_SECONDS
            node = item['node']
            node.visible(t < 1.0)
            if t >= 1.0:
                item['age'] = None
                continue
            x, y, z = item['pos']
            self.place(node, (x, y + .3 * t, z))
            node.setScale([item['size'] * (.3 + .7 * ease_out_back(item['age'] / .22))] * 3)
            node.color(*mix((1.0, 1.0, 1.0), item['color'], .45 * smoothstep(item['age'] / .3)))
            node.alpha(1.0 - smoothstep((t - .65) / .35))

    # ---- turbo bar: the light line on the dashboard / pasek turbo na desce ----
    def _build_bar(self):
        self.bar = mesh(beam_triangles((0, 0, 0), (1, 0, 0), .018), rgb(NEON_CYAN))
        self.bar_level = self.bar_goal = 0.0

    def set_charge(self, charge):
        self.bar_goal = clamp(charge, 0.0, 1.0)

    def _update_bar(self, dt):
        self.bar_level += (self.bar_goal - self.bar_level) * (1.0 - math.exp(-9.0 * dt))
        self.bar.visible(self.bar_level > .005)
        self.place(self.bar, BAR_POS)
        self.bar.setScale([max(.001, BAR_LENGTH * self.bar_level), 1.0, 1.0])
        color = mix(rgb(NEON_CYAN), rgb(NEON_MAGENTA), self.bar_level)
        self.bar.color(mix(color, (1.0, 1.0, 1.0), .7 * self.turbo))

    def turbo_start(self):
        for effect in self.effects:
            effect['label'] = False         # one message at a time / jeden napis naraz
        self.shout(u'TURBO!', rgb(NEON_CYAN), (0.0, 3.1, 6.0), 1.3)
        self.shock(rgb(NEON_CYAN))
        self.celebrate(5)

    def _flash_budget(self):
        """1.0 if a bright flash may start now, otherwise none: colour, sparks
        and sound still answer, so white flashes stay rare.
        Najwyzej jeden jasny blysk na FLASH_GAP sekundy."""
        if self.clock - self.flash_at < FLASH_GAP:
            return 0.0
        self.flash_at = self.clock
        return 1.0

    def combo_color(self, combo):
        tiers = [rgb(c) for c in COMBO_TINTS]
        return tiers[combo // MILESTONE_EVERY % len(tiers)]

    # ---- pickup burst / efekt zebrania ----
    # 0.00 s glow, white-hot crystal, rings, sparks and "x5" at the crystal
    # 0.16 s some sparks turn towards the combo counter
    # 0.50 s they land and the counter jumps again (synced with the sound)
    def _build_effects(self):
        rng = random.Random(SEED + 11)
        bright, dark = self._crystal_facets()
        glow, ring, streak = glow_triangles(), ring_triangles(), spark_triangles()
        self.effects = []
        for i in range(EFFECT_POOL):
            text = viz.addText3D('')
            text.alignment(viz.ALIGN_CENTER_CENTER)
            text.disable(viz.LIGHTING)
            sparks = []
            for k in range(sum(SPARKS_MILESTONE)):
                sparks.append(dict(node=glow_mesh(streak), turn=rng.uniform(-.2, .2),
                                   speed=rng.uniform(4.5, 11.0), life=rng.uniform(.45, .8),
                                   size=rng.uniform(.38, .7), depth=rng.uniform(0.0, .5),
                                   landed=False))
            effect = dict(glow=glow_mesh(glow), ghost=glow_mesh(bright + dark + bright),
                          rings=[glow_mesh(ring) for k in range(3)], sparks=sparks,
                          text=text, age=None, pos=(0.0, 0.0, 0.0), combo=0, turn=0.0,
                          big=False, color=rgb(NEON_CYAN), counts=(0, 0), flash=1.0, label=True)
            self._hide_effect(effect)
            self.effects.append(effect)
        self.effect_next = 0

    def _hide_effect(self, effect):
        effect['age'] = None
        for node in [effect['glow'], effect['ghost'], effect['text']] + effect['rings']:
            node.visible(False)
        for spark in effect['sparks']:
            spark['node'].visible(False)

    def burst(self, pos, combo):
        effect = self.effects[self.effect_next]
        self.effect_next = (self.effect_next + 1) % EFFECT_POOL
        self._hide_effect(effect)
        big = combo % MILESTONE_EVERY == 0
        counts = SPARKS_MILESTONE if big else (SPARKS_BURST, SPARKS_HOMING)
        effect.update(age=0.0, pos=pos, combo=combo, big=big, counts=counts,
                      color=self.combo_color(combo), turn=combo * 2.4,
                      flash=self._flash_budget(), label=True)
        label = u'x%d' % combo
        if big:
            word = MILESTONE_WORDS[(combo // MILESTONE_EVERY - 1) % len(MILESTONE_WORDS)]
            label = word + u'\n' + label
            self.shock(effect['color'])
            self.celebrate(3)
        effect['text'].message(label)
        for spark in effect['sparks']:
            spark['landed'] = False
        self._update_effects(0.0)

    def _show(self, node, color, k):
        # Additive part: switched off when it adds no light / wylaczana w czerni.
        shown = k > .004
        node.visible(shown)
        if shown:
            node.color(light(color, k))
        return shown

    def _update_effects(self, dt):
        for effect in self.effects:
            if effect['age'] is None:
                continue
            effect['age'] += dt
            age = effect['age']
            if age >= EFFECT_SECONDS:
                self._hide_effect(effect)
                continue
            self._update_flash(effect, age)
            self._update_sparks(effect, age)
            self._update_popup(effect, age)

    def _update_flash(self, effect, age):
        pos, color, size = effect['pos'], effect['color'], 1.25 if effect['big'] else 1.0
        white = (1.0, 1.0, 1.0)
        t = clamp(age / FLASH_SECONDS, 0.0, 1.0)
        if self._show(effect['glow'], mix(white, color, .35 + .65 * t), .085 * (1.0 - t) ** 2 * effect['flash']):
            self.place(effect['glow'], pos)
            effect['glow'].setScale([FLASH_RADIUS * size * (.55 + .45 * ease_out_back(t))] * 3)
        # The crystal turns white-hot, stretches and is gone / krysztal znika w swietle.
        t = clamp(age / .16, 0.0, 1.0)
        if self._show(effect['ghost'], mix(white, color, .35 + .65 * t), .45 * (1.0 - t) * effect['flash']):
            self.place(effect['ghost'], pos, 220.0 * t)
            effect['ghost'].setScale([1.3 * (1.0 - .75 * t), 1.3 * (1.0 + 1.3 * t), 1.3 * (1.0 - .75 * t)])
        tints = (color, rgb(NEON_MAGENTA), rgb(PALM_FROND))
        for i, node in enumerate(effect['rings']):
            t = clamp((age - .06 * i) / RING_SECONDS, 0.0, 1.0)
            used = (i < 2 or effect['big']) and t > 0.0
            bright = (.12, .28, .5)[i] * (.4 + .6 * effect['flash']) * (1.0 - t) ** 1.6
            if self._show(node, tints[i], bright if used else 0.0):
                self.place(node, pos)
                grow = 1.0 - (1.0 - t) ** 4
                node.setScale([(.3 + (.95, .7, 1.2)[i] * grow) * size] * 3)

    def _update_sparks(self, effect, age):
        bursting, homing = effect['counts']
        x0, y0, z0 = effect['pos']
        white = (1.0, 1.0, 1.0)
        palette = (effect['color'], rgb(NEON_MAGENTA), rgb(NEON_CYAN), rgb(NEON_PINK))
        total = bursting + homing
        for k, spark in enumerate(effect['sparks']):
            node = spark['node']
            if k >= total:
                node.visible(False)
                continue
            # Golden-angle order spreads both groups evenly around the crystal.
            angle = effect['turn'] + k * 2.39996 + spark['turn']
            dx, dy = math.cos(angle), math.sin(angle)
            drag = math.exp(-7.0 * age)
            reach = spark['speed'] * (1.0 - drag) / 7.0
            x, y, z = x0 + dx * reach, y0 + dy * reach - 1.2 * age * age, z0 + spark['depth'] * (1.0 - drag)
            length, roll = spark['size'] * (.4 + .8 * drag), math.degrees(angle)
            tint = mix(palette[k % 4], white, .25 * drag)
            # Brighter once they spread: a pile of sparks would add up to white.
            # Jasnieja dopiero po rozproszeniu, razem dalyby bialy blysk.
            bright = (1.0 - clamp(age / spark['life'], 0.0, 1.0)) ** 1.2 * (.12 + .88 * smoothstep(age / .14))
            if k >= bursting:
                i = k - bursting
                t = (age - HOMING_DELAY - HOMING_STEP * i) / HOMING_SECONDS
                bright = 1.0
                if t >= 1.0:
                    bright = 0.0
                    if not spark['landed']:
                        spark['landed'] = True
                        self.punch_combo(.16)
                elif t > 0.0:
                    # Curve over the hood into the counter / luk nad maska do licznika.
                    e = t * t * (1.6 - .6 * t)
                    cx, cy, cz = COMBO_POS
                    mx, my, mz = x + (cx - x) * .35 + dx * .25, max(y, cy) + .25, z * .62
                    q = 1.0 - e
                    nx = q * q * x + 2 * q * e * mx + e * e * cx
                    ny = q * q * y + 2 * q * e * my + e * e * cy
                    nz = q * q * z + 2 * q * e * mz + e * e * cz
                    tx = q * (mx - x) + e * (cx - mx)
                    ty = q * (my - y) + e * (cy - my)
                    roll = math.degrees(math.atan2(ty, tx))
                    # Same apparent size while it comes closer / stala wielkosc katowa.
                    length = spark['size'] * 1.1 * nz / z0
                    x, y, z = nx, ny, nz
            if self._show(node, tint, bright):
                self.place(node, (x, y, z), 0.0, 0.0, roll)
                node.setScale([length, length * .55, length])

    def _update_popup(self, effect, age):
        t = age / POPUP_SECONDS
        node = effect['text']
        shown = t < 1.0 and effect['label']
        node.visible(shown)
        if not shown:
            return
        size = (.4 if effect['big'] else .34) * (.35 + .65 * ease_out_back(age / .2))
        x, y, z = effect['pos']
        self.place(node, (x * .8, y + (1.2 if effect['big'] else 1.05) + .25 * (1.0 - (1.0 - t) ** 3), z + .1))
        node.setScale([size] * 3)
        node.color(*mix((1.0, 1.0, 1.0), effect['color'], .3 * smoothstep(age / .25)))
        node.alpha(1.0 - smoothstep((t - .6) / .4))

    # ---- combo counter on the dashboard / licznik combo na desce ----
    def _build_combo(self):
        self.combo_text = viz.addText3D('')
        self.combo_text.alignment(viz.ALIGN_CENTER_CENTER)
        self.combo_text.disable(viz.LIGHTING)
        self.combo_text.visible(False)
        self.combo_glow = glow_mesh(glow_triangles())
        # Not cut off by the dashboard surface / deska nie ucina poswiaty.
        self.combo_glow.disable(viz.DEPTH_TEST)
        self._clear_combo()

    def _clear_combo(self):
        self.combo_value = 0
        self.combo_shown = 0
        self.combo_fade = 0.0
        self.punch = self.punch_speed = 0.0
        self.combo_light = self.combo_hold = 0.0

    def punch_combo(self, amount):
        # A push on a spring, so quick pushes add up without jitter.
        # Pchniecie sprezyny: szybkie pchniecia sumuja sie bez drgan.
        self.punch_speed += 34.0 * amount

    def set_combo(self, combo):
        if combo > self.combo_value:
            self.punch_combo(COMBO_PUNCH if combo % MILESTONE_EVERY == 0 else COMBO_PUNCH * .7)
            self.combo_hold = COMBO_GLOW_HOLD
        if combo > 0:
            self.combo_text.message(u'COMBO x%d' % combo)
            self.combo_shown = combo
        self.combo_value = combo

    def _update_combo(self, dt):
        goal = 1.0 if self.combo_value > 0 else 0.0
        step = dt / (COMBO_POP_SECONDS if goal > self.combo_fade else COMBO_FADE_SECONDS)
        self.combo_fade += clamp(goal - self.combo_fade, -step, step)
        left = dt
        while left > 0.0:
            h = min(left, .005)
            self.punch_speed -= (480.0 * self.punch + 18.0 * self.punch_speed) * h
            self.punch = clamp(self.punch + self.punch_speed * h, -.4, COMBO_PUNCH)
            left -= h
        # One slow swell per crystal, never a flicker / jedno lagodne rozjasnienie.
        self.combo_hold = max(0.0, self.combo_hold - dt)
        if self.combo_hold > 0.0:
            self.combo_light = min(1.0, self.combo_light + dt / COMBO_GLOW_RISE)
        else:
            self.combo_light = max(0.0, self.combo_light - dt / COMBO_GLOW_FALL)
        glow = smoothstep(self.combo_light)
        visible = self.combo_fade > .01
        self.combo_text.visible(visible)
        if not visible:
            self.combo_glow.visible(False)
            return
        scale = .065 * (1.0 + self.punch)
        color = self.combo_color(self.combo_shown)
        x, y, z = COMBO_POS
        if goal == 0.0:
            # Lost: the counter dims and sinks / utrata: licznik gasnie i opada.
            color = mix(rgb(PALM_TRUNK), color, self.combo_fade)
            y -= .07 * (1.0 - self.combo_fade)
        self.combo_text.setScale([scale] * 3)
        self.combo_text.color(*mix(color, (1.0, 1.0, 1.0), .55 * glow))
        self.combo_text.alpha(self.combo_fade)
        # Turned towards the driver's eyes / zwrocony w strone oczu kierowcy.
        self.place(self.combo_text, (x, y, z), -32.0, 12.0)
        if self._show(self.combo_glow, color, .035 * glow * self.combo_fade):
            self.place(self.combo_glow, (x * 1.04, y, z * 1.04), -32.0, 12.0)
            self.combo_glow.setScale([.3, .13, .3])

    # ---- speedometer on the dashboard / predkosciomierz na desce ----
    def _build_speedo(self):
        self.speedo, self.speedo_unit = viz.addText3D(''), viz.addText3D(u'km/h')
        for node in (self.speedo, self.speedo_unit):
            node.alignment(viz.ALIGN_CENTER_CENTER)
            node.disable(viz.LIGHTING)
        self.speedo_value = None

    def set_speedo(self, speed):
        """Digits climb with the speed, colour runs cyan -> magenta -> gold.
        Cyfry rosna z predkoscia, kolor przechodzi przez barwy sceny."""
        value = int(round(speed * 3.6))
        if value != self.speedo_value:
            self.speedo_value = value
            self.speedo.message(u'%d' % value)
        top = BASE_SPEED + MAX_LEVEL * BOOST_STEP
        color = mix(rgb(NEON_CYAN), rgb(NEON_MAGENTA), smoothstep(speed / top))
        color = mix(color, mix(rgb(GOLD), (1.0, 1.0, 1.0), .3), self.turbo)
        x, y, z = SPEEDO_POS
        # Turned towards the driver's eyes like the combo counter.
        self.place(self.speedo, (x, y, z), 32.0, 12.0)
        self.speedo.setScale([.072 * (1.0 + .12 * self.turbo)] * 3)
        self.speedo.color(*color)
        self.place(self.speedo_unit, (x * 1.02, y - .055, z - .01), 32.0, 12.0)
        self.speedo_unit.setScale([.03] * 3)
        self.speedo_unit.color(*mix(color, rgb(COCKPIT), .35))

    # ---- hand markers in VR / znaczniki dloni w VR ----
    def _build_hands(self):
        self.hand_nodes = []
        for i in range(2):
            node = vizshape.addSphere(radius=0.03)
            node.disable(viz.LIGHTING)
            node.color(rgb(NEON_CYAN))
            node.visible(False)
            self.hand_nodes.append(node)

    def update_hands(self, hands, grabbed):
        for i, node in enumerate(self.hand_nodes):
            hand = hands[i] if i < len(hands) else None
            if hand is None:
                node.visible(False)
                continue
            node.visible(True)
            node.setPosition(list(hand[1]))
            node.color(rgb(NEON_PINK) if grabbed[i] else rgb(NEON_CYAN))

    # ---- state / stan ----
    def reset(self):
        """Exact initial state / dokladny stan poczatkowy."""
        self.s, self.car_u, self.energy = 0.0, 0.0, 0.0
        self.rush = self.turbo = self.arch_wave = self.streak_s = 0.0
        self.clock, self.flash_at = 0.0, -10.0
        self.bar_level = self.bar_goal = 0.0
        self.show_rng.seed(SEED + 41)
        self.firework_queue, self.firework_side = [], 1
        for arch in self.arches:
            arch.update(s=arch['start'], light=0.0)
        for item in self.fireworks + self.shocks + self.shouts:
            item['age'] = None
            item['node'].visible(False)
        for wreck in self.wrecks:
            self._hide_wreck(wreck)
        for palm in self.palms:
            palm['s'] = palm['start']
            palm['fade'] = -1.0
        for gate in self.gates:
            gate['s'] = gate['start']
            gate['color'] = None
        for effect in self.effects:
            self._hide_effect(effect)
        for line in self.lines:
            line['active'] = False
            line['node'].visible(False)
        for shot in self.shots:
            self.hide_shot(shot)
        for i in range(len(self.beams)):
            self.place_beam(i, (0, 0, 0), (0, 0, 1), 0.0, 0.0, 0.0)
        self.show_dolphin(False)
        self._clear_combo()
        self.update(0.0, 0.0, 0.0, 0.0)
        self.set_speedo(0.0)

    def update(self, dt, s, car_u, energy=0.0, rush=0.0, turbo=0.0):
        ds = s - self.s
        self.s, self.car_u, self.energy = s, car_u, energy
        self.rush, self.turbo = rush, turbo
        self.clock += dt
        self.profile.update(s)
        self._update_slots()
        self._update_palms()
        self._update_gates()
        self._update_arches(dt)
        self._update_streaks(dt, ds)
        self._update_show(dt)
        self._update_effects(dt)
        self._update_wrecks(dt)
        self._update_shouts(dt)
        self._update_bar(dt)
        self._update_combo(dt)
        self._update_board(dt)


class XRControls(object):
    """Analog Quest inputs: triggers, thumbsticks, squeeze and grip poses.
    Analogowe wejscia Quest: spusty, galki, grip i pozycje dloni."""

    NEUTRAL = dict(brake=0.0, stick_x=0.0, hands=[None, None])

    def __init__(self, display):
        self.mode, self.xr, self.client = display[0], display[1], display[2]
        self.warned = False
        self.vibration_warned = False

    def _deadzone(self, value):
        return 0.0 if abs(value) < STICK_DEADZONE else value

    def read(self):
        if self.mode != 'VR':
            return self.NEUTRAL
        xr = self.xr
        try:
            if self.client.getSessionState() != xr.SESSION_STATE_FOCUSED:
                return self.NEUTRAL
            aims = (self.client.getLeftHand(), self.client.getRightHand())
            grips = (self.client.getLeftHandGrip(), self.client.getRightHandGrip())
            triggers, sticks, hands = [], [], []
            for aim, grip in zip(aims, grips):
                if aim is None:
                    triggers.append(0.0)
                    sticks.append((0.0, 0.0))
                    hands.append(None)
                    continue
                triggers.append(float(aim.getInputState(xr.CONTROLLER_TRIGGER_VALUE) or 0.0))
                stick = aim.getInputState(xr.CONTROLLER_THUMBSTICK_VALUE)
                sticks.append((float(stick[0]), float(stick[1])) if stick is not None else (0.0, 0.0))
                squeeze = float(aim.getInputState(xr.CONTROLLER_SQUEEZE_VALUE) or 0.0)
                position = grip.getPosition() if grip is not None else None
                hands.append((squeeze, tuple(position)) if position is not None else None)
        except Exception as exc:
            if not self.warned:
                print('VR inputs unavailable; use keyboard / Wejscia VR niedostepne; klawiatura:', exc)
                self.warned = True
            return self.NEUTRAL
        (lx, ly), (rx, ry) = [(self._deadzone(x), self._deadzone(y)) for x, y in sticks]
        brake = max(triggers[0], -ry, -ly, 0.0)
        return dict(brake=clamp(brake, 0.0, 1.0),
                    stick_x=clamp(rx if rx else lx, -1.0, 1.0), hands=hands)

    def vibrate(self, hands, amplitude, duration):
        """Short haptic tick on the chosen controllers [left, right].
        Krotkie tykniecie wibracji na wybranych kontrolerach."""
        if self.mode != 'VR':
            return
        amplitude = clamp(amplitude, 0.0, 1.0)
        try:
            if hands[0]:
                self.client.setVibrationLeftHand(duration=duration, amplitude=amplitude)
            if hands[1]:
                self.client.setVibrationRightHand(duration=duration, amplitude=amplitude)
        except Exception as exc:
            if not self.vibration_warned:
                print('Vibration unavailable / Wibracja niedostepna:', exc)
                self.vibration_warned = True


class Sounds(object):
    """Own synthesized sounds from assets/audio (tools/make_sounds.py).
    Wlasne syntezowane dzwieki; brak pliku nie przerywa doswiadczenia."""

    def __init__(self):
        self.files = {}
        self.ok = True
        names = (['pickup_%d' % i for i in range(1, SOUND_LEVELS + 1)] +
                 ['milestone_%d' % i for i in range(1, MILESTONE_SOUNDS + 1)] +
                 ['orb_%d' % i for i in range(1, ORB_SOUNDS + 1)] + list(EVENT_SOUNDS))
        for name in names:
            path = os.path.join(AUDIO_DIR, name + '.wav')
            if not os.path.isfile(path):
                print('Missing sound / Brak dzwieku:', path)
                continue
            self.files[name] = path
            try:
                viz.playSound(path, viz.SOUND_PRELOAD)
            except Exception as exc:
                print('Sound unavailable / Dzwiek niedostepny:', exc)
                self.ok = False
                break

    def play(self, name):
        path = self.files.get(name)
        if path is None or not self.ok:
            return
        try:
            viz.playSound(path)
        except Exception as exc:
            print('Sound error / Blad dzwieku:', exc)
            self.ok = False


class Music(object):
    """Own loops of equal length, started together; the game only changes their
    volume. Used for the music and for the speed sound (hum).
    Wlasne petle o rownej dlugosci, gra zmienia tylko glosnosc (muzyka i szum jazdy)."""

    def __init__(self, names=MUSIC_LAYERS, volume=MUSIC_VOLUME, fade=MUSIC_FADE):
        self.names, self.volume, self.fade = names, volume, fade
        self.layers = []
        self.levels = [0.0] * len(names)
        self.playing = False
        for name in names:
            path = os.path.join(AUDIO_DIR, name + '.wav')
            if not os.path.isfile(path):
                print('Missing music / Brak muzyki:', path)
                self.layers = []
                return
            try:
                self.layers.append(viz.addAudio(path, loop=viz.ON, volume=0.0))
            except Exception as exc:
                print('Music unavailable / Muzyka niedostepna:', exc)
                self.layers = []
                return

    def _each(self, action):
        try:
            for i, layer in enumerate(self.layers):
                action(i, layer)
        except Exception as exc:
            print('Music error / Blad muzyki:', exc)
            self.layers = []

    def start(self):
        self.stop()
        self.playing = True
        self._each(lambda i, layer: layer.play())

    def stop(self):
        # Stop also rewinds, so every session starts with the first bar.
        self.playing = False
        self.levels = [0.0] * len(self.names)
        self._each(lambda i, layer: layer.volume(0.0))
        self._each(lambda i, layer: layer.stop())

    def update(self, dt, goals):
        if not self.playing:
            return
        step = dt / self.fade
        for i, goal in enumerate(goals):
            level = self.levels[i] + clamp(goal - self.levels[i], -step, step)
            if level != self.levels[i]:
                self.levels[i] = level
                self._each(lambda k, layer: layer.volume(self.volume * level) if k == i else None)
        if not any(goals) and not any(self.levels):
            self.stop()


def pickup_sound(combo):
    """Rising notes, a chord every n-th combo, then a melody instead of one tone.
    Rosnace dzwieki, akord co n-te combo, potem melodia zamiast jednego tonu."""
    if combo % MILESTONE_EVERY == 0:
        return 'milestone_%d' % min(combo // MILESTONE_EVERY, MILESTONE_SOUNDS)
    level = combo - combo // MILESTONE_EVERY
    if level <= SOUND_LEVELS:
        return 'pickup_%d' % level
    return 'pickup_%d' % SOUND_LOOP[(combo % MILESTONE_EVERY - 1) % len(SOUND_LOOP)]


class PowerUpTrack(object):
    """Crystals, random orb trails and traffic from a fixed seed: the same route
    for everyone. Krysztaly, losowe szlaki kulek i auta ze stalego ziarna:
    ta sama trasa dla kazdego uczestnika."""

    def __init__(self, world):
        self.world = world
        self.reset()

    def reset(self):
        self.rng = random.Random(SEED + 7)
        self.traffic_rng = random.Random(SEED + 31)
        self.spawning = False
        self.first_s = self.next_s = self.prev_s = 0.0
        self.u = 0.0
        self.count = 0
        self.spin = 0.0
        self.laser_in = None    # crystals until the next laser / do zlotego krysztalu
        self.traffic = 1.0      # less traffic during a dolphin attack / mniej aut
        self.clear()

    def clear(self):
        world = self.world
        for item in world.powerups:
            item['active'] = False
            world.show_powerup(item, False)
        for orb in world.orbs:
            orb.update(active=False, fly=None)
            world.show_orb(orb, False)
        for car in world.cars:
            car.update(active=False, knock=None)
            world.show_car(car, False)
        for line in world.lines:
            line['active'] = False
            line['node'].visible(False)

    def start(self, s):
        self.spawning = True
        self.first_s = self.next_s = s + POWERUP_FIRST
        self.prev_s = s

    def stop(self):
        self.spawning = False

    def arm_lasers(self, on):
        """Gold laser crystals only while the dolphin attacks.
        Zlote krysztale-lasery tylko podczas ataku delfina."""
        self.laser_in = LASER_FIRST if on else None

    def _next_u(self, gap):
        """Next crystal: a random jump across the road, never more than the
        car can steer in time. Losowy skok w poprzek drogi, zawsze do przejechania."""
        rng = self.rng
        pick, total, jump = rng.random(), 0.0, 0.0
        for chance, low, high in CRYSTAL_JUMPS:
            total += chance
            if pick <= total:
                jump = rng.uniform(low, high)
                break
        jump = min(jump, TRAIL_SLOPE * gap) * rng.choice((-1, 1))
        if abs(self.u + jump) > CRYSTAL_HALF:
            jump = -jump        # bounce back from the edge / odbicie od krawedzi
        return clamp(self.u + jump, -CRYSTAL_HALF, CRYSTAL_HALF)

    def _pattern(self):
        pick = self.rng.uniform(0.0, sum(weight for name, weight in TRAIL_PATTERNS))
        for name, weight in TRAIL_PATTERNS:
            pick -= weight
            if pick <= 0.0:
                return name
        return TRAIL_PATTERNS[-1][0]

    def _trail(self, s0, u0, s1, u1):
        """Orbs between two crystals in a random pattern (slalom, wave, late or
        early swerve, detour, scatter), then limited to a drivable slope from
        both ends. Kulki w losowym wzorze, potem ograniczone tak, by szlak
        zawsze dalo sie przejechac (od poczatku i od konca)."""
        rng = self.rng
        gap = s1 - s0
        n = int(clamp(round(gap / 13.0) + rng.choice((-1, 0, 0, 1)), ORB_COUNT[0], ORB_COUNT[1]))
        kind = self._pattern()
        swing = rng.uniform(*TRAIL_SWING) * rng.choice((-1, 1))
        waves = rng.choice((1.0, 1.5, 2.0))
        late = rng.random() < .5
        points = []
        for i in range(1, n + 1):
            t = i / (n + 1.0)
            base = u0 + (u1 - u0) * smoothstep(t)
            u, y = base, ORB_HEIGHT
            if kind == 'slalom':
                u = base + swing * .6 * (1 if i % 2 else -1)
            elif kind == 'wave':
                u = base + swing * math.sin(2 * math.pi * waves * t)
                y += ORB_HOP * abs(math.sin(math.pi * waves * t))
            elif kind == 'swerve':
                e = t ** 3 if late else 1.0 - (1.0 - t) ** 3
                u = u0 + (u1 - u0) * e
            elif kind == 'detour':
                away = -1.0 if u1 > u0 else 1.0
                u = base + away * abs(swing) * 1.3 * math.sin(math.pi * t)
                y += ORB_HOP * math.sin(math.pi * t)
            elif kind == 'scatter':
                u = base + rng.uniform(-abs(swing), abs(swing))
            points.append([s0 + gap * t, u, y])
        prev_s, prev_u = s0, u0
        for p in points:
            reach = TRAIL_SLOPE * (p[0] - prev_s)
            p[1] = clamp(clamp(p[1], prev_u - reach, prev_u + reach), -CRYSTAL_HALF, CRYSTAL_HALF)
            prev_s, prev_u = p[0], p[1]
        next_s, next_u = s1, u1
        for p in reversed(points):
            reach = TRAIL_SLOPE * (next_s - p[0])
            p[1] = clamp(p[1], next_u - reach, next_u + reach)
            next_s, next_u = p[0], p[1]
        return points

    def _spawn(self):
        """One crystal, the orb trail and glowing line leading to it, often a car.
        Krysztal, prowadzacy do niego szlak z linia, czesto auto."""
        world = self.world
        free = next((p for p in world.powerups if not p['active']), None)
        if free is None:
            return False
        s0, u0, s1 = self.prev_s, self.u, self.next_s
        u1 = self._next_u(s1 - s0)
        kind = 'crystal'
        if self.laser_in is not None:
            self.laser_in -= 1
            if self.laser_in <= 0:
                kind, self.laser_in = 'laser', LASER_EVERY
        free.update(active=True, s=s1, u=u1, age=0.0, fade=-1.0, kind=kind)
        world.show_powerup(free, True)
        if self.count > 0:
            points = self._trail(s0, u0, s1, u1)
            for i, (s, u, y) in enumerate(points):
                orb = next((o for o in world.orbs if not o['active'] and o['fly'] is None), None)
                if orb is None:
                    break
                orb.update(active=True, s=s, u=u, y=y, note=min(i + 1, ORB_SOUNDS), age=0.0, fade=-1.0)
                world.show_orb(orb, True)
            path = [(s0, u0)] + [(p[0], p[1]) for p in points] + [(s1, u1)]
            for a, b in zip(path, path[1:]):
                line = next((x for x in world.lines if not x['active']), None)
                if line is None:
                    break
                line.update(active=True, a=a, b=b, age=0.0)
        self._spawn_car((s0 + s1) * .5)
        self.prev_s, self.u = s1, u1
        self.count += 1
        self.next_s = s1 + self.rng.uniform(*POWERUP_GAP)
        return True

    def _spawn_car(self, s):
        # The numbers are always drawn, so crystals and lanes stay the same for all.
        # Losowane zawsze, wiec pasy sa takie same dla kazdego uczestnika.
        rng = self.traffic_rng
        chance, lane, side = rng.random(), rng.randrange(len(POWERUP_LANES)), rng.choice((-1, 1))
        low, high = TRAFFIC_CHANCE
        limit = (low + (high - low) * clamp((self.next_s - self.first_s) / TRAFFIC_RAMP, 0.0, 1.0)) * self.traffic
        if self.count < TRAFFIC_AFTER or chance > limit:
            return
        cars = self.world.cars
        if any(c['active'] and abs(c['s'] - s) < TRAFFIC_GAP for c in cars):
            return
        car = next((c for c in cars if not c['active'] and c['knock'] is None), None)
        if car is None:
            return
        car.update(active=True, s=s, u=POWERUP_LANES[lane], vu=0.0, lane=lane, side=side,
                   age=0.0, near=9.0, look=None)
        self.world.show_car(car, True)

    def _car_lane(self, car):
        """Keeps its lane and only leaves it in good time for a crystal ahead.
        Trzyma pas; zmienia go z wyprzedzeniem tylko przed krysztalem."""
        near = [p['u'] for p in self.world.powerups
                if p['active'] and -CAR_CLEAR < p['s'] - car['s'] < CAR_LOOK]
        free = [i for i, u in enumerate(POWERUP_LANES) if all(abs(u - c) > 1.9 for c in near)]
        # The nearest one, on a tie to the car's favourite side / najblizszy wolny.
        return min(free or [car['lane']],
                   key=lambda i: abs(i - car['lane']) - .1 * car['side'] * (i - car['lane']))

    def update(self, dt, s, car_u, speed=0.0, smashing=False):
        """Move everything, spawn new objects; return events as (name, data):
        pickup pos, laser pos, miss None, orb note, near side, crash pos, smash pos."""
        events = []
        while self.spawning and self.next_s <= s + POWERUP_SPAWN:
            if not self._spawn():
                break
        self.spin = (self.spin + 170.0 * dt) % 360.0
        self._update_crystals(dt, s, car_u, smashing, events)
        self._update_orbs(dt, s, car_u, smashing, events)
        self._update_lines(dt, s)
        self._update_cars(dt, s, car_u, speed, smashing, events)
        return events

    def _update_lines(self, dt, s):
        world = self.world
        for line in world.lines:
            if not line['active']:
                continue
            line['age'] += dt
            (s0, u0), (s1, u1) = line['a'], line['b']
            d0, d1 = s0 - s, s1 - s
            if d1 <= LINE_NEAR:
                line['active'] = False
                line['node'].visible(False)
                continue
            if d0 < LINE_NEAR:
                # The part already under the hood is cut off / obciete pod maska.
                t = (LINE_NEAR - d0) / (d1 - d0)
                u0, d0 = u0 + (u1 - u0) * t, LINE_NEAR
            world.place_line(line, d0, u0, d1, u1)

    def _update_crystals(self, dt, s, car_u, smashing, events):
        world, radius = self.world, TURBO_RADIUS if smashing else PICKUP_RADIUS
        for item in world.powerups:
            if not item['active']:
                continue
            item['age'] += dt
            d = item['s'] - s
            pose = world.road_pose(d, item['u'])
            pull = world.magnet(d, car_u - item['u'], radius)
            if d <= PICKUP_AHEAD:
                item['active'] = False
                world.show_powerup(item, False)
                laser = item['kind'] == 'laser'
                if abs(car_u - item['u']) < radius:
                    events.append(('laser' if laser else 'pickup',
                                   (pose[0] * (1.0 - .7 * pull), POWERUP_HEIGHT, max(pose[1], PICKUP_AHEAD + .4))))
                elif not laser:
                    # A missed laser costs nothing, only the chance.
                    # Ominiety laser nic nie kosztuje, przepada tylko szansa.
                    events.append(('miss', None))
                continue
            world.place_powerup(item, pose, d, self.spin, pull)

    def _update_orbs(self, dt, s, car_u, smashing, events):
        world, radius = self.world, TURBO_RADIUS if smashing else ORB_RADIUS
        for orb in world.orbs:
            if orb['fly'] is not None:
                world.fly_orb(orb, dt)
            if not orb['active']:
                continue
            orb['age'] += dt
            d = orb['s'] - s
            pose = world.road_pose(d, orb['u'])
            if d <= PICKUP_AHEAD and abs(car_u - orb['u']) < radius:
                orb.update(active=False, fly=0.0, start=(pose[0], orb['y'] + .1, max(d, PICKUP_AHEAD)))
                events.append(('orb', orb['note']))
            elif d < -2.0:
                orb['active'] = False
                world.show_orb(orb, False)
            else:
                # Shrinks while a car drives over it / chowa sie pod przejezdzajacym autem.
                cover = min([abs(c['s'] - orb['s']) for c in world.cars
                             if c['active'] and abs(c['u'] - orb['u']) < 1.3] or [99.0])
                world.place_orb(orb, pose, d, self.spin * 2.0, smoothstep((cover - 1.8) / 2.5))

    def _update_cars(self, dt, s, car_u, speed, smashing, events):
        world, hit = self.world, CAR_TURBO_HIT if smashing else CAR_HIT
        for car in world.cars:
            if car['knock'] is not None:
                world.fly_car(car, dt)
                continue
            if not car['active']:
                continue
            car['age'] += dt
            d = car['s'] - s
            # Behind a slower player it brakes too / za wolniejszym graczem tez hamuje.
            behind = d < -3.0 and abs(car_u - car['u']) < 2.4
            car['s'] += (min(CAR_SPEED, speed) if behind else CAR_SPEED) * dt
            d = car['s'] - s
            # No surprise lane change right in front of the player / bez zajezdzania drogi.
            if d > max(0.0, speed - CAR_SPEED) * CAR_HOLD:
                car['lane'] = self._car_lane(car)
            want = clamp((POWERUP_LANES[car['lane']] - car['u']) * 1.6, -CAR_SIDE_SPEED, CAR_SIDE_SPEED)
            car['vu'] += clamp(want - car['vu'], -CAR_SIDE_ACCEL * dt, CAR_SIDE_ACCEL * dt)
            car['u'] += car['vu'] * dt
            pose = world.road_pose(d, car['u'])
            gap = car_u - car['u']
            if -3.0 < d <= PICKUP_AHEAD + CAR_HALF_LENGTH:
                car['near'] = min(car['near'], abs(gap))
                if abs(gap) < hit:
                    car['active'] = False
                    side = -1.0 if gap > 0 else 1.0
                    if d > 2.0:
                        pos = (pose[0], .8, max(pose[1], 4.2))
                    else:       # scraped from the side / otarcie bokiem
                        pos = (side * max(abs(pose[0]), 2.8), .8, max(pose[1], 1.0))
                    world.knock_car(car, (pos[0], 0.0, pos[2]), side, smashing)
                    events.append(('smash' if smashing else 'crash', pos))
                    continue
            elif d <= -3.0 and car['near'] < CAR_NEAR:
                car['near'] = 9.0
                events.append(('near', -1.0 if gap > 0 else 1.0))
            if d < -14.0 or d > POWERUP_SPAWN + 30.0:
                car['active'] = False
                world.show_car(car, False)
                continue
            world.place_car(car, pose, d)


class DolphinAttack(object):
    """Giant neon dolphin: comes out of the sun, swims and leaps in the sky,
    shoots rings onto the road ahead (the landing spot is marked at once) and
    falls after DOLPHIN_HP lasers; otherwise it swims away. It always stays far
    ahead, shots never fly at the player's face, the view never moves.
    Olbrzymi neonowy delfin: wylania sie ze slonca, plywa i skacze po niebie,
    strzela pierscieniami na droge przed autem (miejsce ladowania widac od razu)
    i spada po DOLPHIN_HP laserach; inaczej odplywa. Zawsze daleko z przodu,
    strzaly nie leca w twarz gracza, widok sie nie rusza."""

    HOOD = (0.0, 1.0, 2.4)      # the laser starts at the front of the hood

    def __init__(self, world):
        self.world = world
        self.rng = random.Random(SEED + 61)
        self.reset()

    def reset(self):
        self.rng.seed(SEED + 61)
        self.clear()

    def clear(self):
        """Gone at once, no marker (END or reset) / znika od razu, bez markera."""
        self.state = None
        self.age = self.clock = 0.0
        self.hp = DOLPHIN_HP
        self.pos = self.leave_from = self.down_from = DOLPHIN_FROM
        self.yaw, self.pitch, self.roll, self.spin, self.scale = 180.0, 0.0, 0.0, 0.0, 0.0
        self.fire_in, self.charging, self.face, self.hurt = 0.0, False, 0.0, 0.0
        self.queue, self.beams = [], []
        for shot in self.world.shots:
            self.world.hide_shot(shot)
        for i in range(len(self.world.beams)):
            self.world.place_beam(i, self.HOOD, (0, 0, 9), 0.0, 0.0, 0.0)
        self.world.show_dolphin(False)

    def active(self):
        return self.state in ('enter', 'fight')

    def start(self):
        if self.state is not None:
            return False
        self.state, self.age, self.clock, self.hp = 'enter', 0.0, 0.0, DOLPHIN_HP
        self.pos, self.scale, self.hurt, self.face, self.spin = DOLPHIN_FROM, 0.0, 0.0, 0.0, 0.0
        self.yaw, self.pitch, self.roll = 180.0, 0.0, 0.0
        # Counts from the end of the entrance: the first warning right away.
        # Liczone od konca wejscia: pierwsze ostrzezenie od razu.
        self.fire_in, self.charging, self.queue = DOLPHIN_CHARGE + .9, False, []
        self.world.show_dolphin(True)
        return True

    def leave(self):
        """Swims away into the sky / odplywa w niebo."""
        if not self.active():
            return False
        self.state, self.age, self.leave_from = 'leave', 0.0, self.pos
        self.charging, self.queue = False, []
        return True

    def fire_laser(self):
        if not self.active() or len(self.beams) >= len(self.world.beams):
            return False
        self.beams.append([0.0, False])
        return True

    def _swim(self, t):
        # Figure of eight with slow bobbing and a leap every few seconds.
        # Osemka, powolne kolysanie i skok co kilka sekund.
        sway, dist, height = DOLPHIN_STATION
        every, lasting, high = DOLPHIN_LEAP
        phase = t % every
        leap = high * math.sin(math.pi * phase / lasting) if phase < lasting else 0.0
        return (sway * math.sin(.42 * t), height + 4.0 * math.sin(.63 * t + 1.0) + leap,
                dist + 16.0 * math.sin(.84 * t))

    def update(self, dt, s, car_u, speed, smashing):
        """Returns events: charge, shot, land pos, zap pos, pop pos, near side,
        hurt pos, down pos, gone pos / zwraca zdarzenia."""
        events = []
        if self.state is not None:
            self._move(dt, events)
        if self.state == 'fight':
            self._attack(dt, s, car_u, speed, events)
        self._update_shots(dt, s, car_u, smashing, events)
        self._update_beams(dt, events)
        return events

    def _move(self, dt, events):
        self.age += dt
        self.clock += dt
        self.hurt = max(0.0, self.hurt - dt / .8)
        if not self.charging:
            self.face = max(0.0, self.face - dt / .6)
        old = self.pos
        if self.state == 'enter':
            k = smoothstep(self.age / DOLPHIN_ENTER)
            self.pos = tuple(a + (b - a) * k for a, b in zip(DOLPHIN_FROM, self._swim(self.clock)))
            self.scale = smoothstep(self.age / 1.2)
            if self.age >= DOLPHIN_ENTER:
                self.state, self.age = 'fight', 0.0
        elif self.state == 'fight':
            self.pos = self._swim(self.clock)
            if self.age >= DOLPHIN_STAY and self.leave():
                events.append(('gone', self.pos))
        elif self.state == 'leave':
            k = smoothstep(self.age / DOLPHIN_LEAVE)
            away = (math.copysign(150.0, self.leave_from[0] or 1.0), 140.0, 520.0)
            self.pos = tuple(a + (b - a) * k for a, b in zip(self.leave_from, away))
            self.scale = 1.0 - smoothstep((self.age - DOLPHIN_LEAVE * .55) / (DOLPHIN_LEAVE * .45))
            if self.age >= DOLPHIN_LEAVE:
                self.state = None
        elif self.state == 'down':
            # Tumbles down behind the city and fades / spada za miasto i gasnie.
            t = self.age
            x0, y0, z0 = self.down_from
            self.pos = (x0 + 6.0 * t, y0 - 7.0 * t * t, z0 + 30.0 * t)
            self.scale = 1.0 - smoothstep((t - DOLPHIN_FALL * .45) / (DOLPHIN_FALL * .55))
            self.spin += 420.0 * dt
            if t >= DOLPHIN_FALL:
                self.state = None
        if self.state is None:
            self.world.show_dolphin(False)
            return
        if dt > 0.0:
            self._pose(dt, old)

    def _pose(self, dt, old):
        vx, vy, vz = [(b - a) / dt for a, b in zip(old, self.pos)]
        level = math.hypot(vx, vz)
        k = 1.0 - math.exp(-4.0 * dt)
        yaw_goal = math.degrees(math.atan2(vx, vz)) if level > .5 else self.yaw
        pitch_goal = clamp(-math.degrees(math.atan2(vy, max(level, .5))), -45.0, 45.0)
        x, y, z = self.pos
        if self.face > 0.0:
            # Turns its head to the player before a shot / przed strzalem patrzy na gracza.
            look = smoothstep(self.face)
            yaw_goal = turn_to(yaw_goal, math.degrees(math.atan2(-x, -z)), look)
            aim = math.degrees(math.atan2(y - EYE_HEIGHT, math.hypot(x, z)))
            pitch_goal += (aim - pitch_goal) * look
        old_yaw = self.yaw
        self.yaw = turn_to(self.yaw, yaw_goal, k)
        turn = ((self.yaw - old_yaw + 180.0) % 360.0 - 180.0) / dt
        self.pitch += (pitch_goal - self.pitch) * k
        self.roll += (clamp(-turn * .35, -28.0, 28.0) - self.roll) * k
        # Hurt: one quick barrel roll / trafiony: jedna szybka beczka.
        roll = self.roll + self.spin + 360.0 * smoothstep(1.0 - self.hurt)
        swim = 2.4 * self.clock
        face = smoothstep(self.face)
        aura = mix(mix(rgb(NEON_MAGENTA), rgb(NEON_CYAN), face), (1.0, 1.0, 1.0), self.hurt)
        wire = rgb(NEON_CYAN) if self.hp >= DOLPHIN_HP else mix(rgb(DANGER), rgb(NEON_PINK), .3)
        self.world.place_dolphin(self.pos, self.yaw, self.pitch + 5.0 * math.sin(swim), roll,
                                 24.0 * math.sin(swim + 1.2), self.scale,
                                 (aura, .05 + .09 * face + .12 * self.hurt), wire)

    def _attack(self, dt, s, car_u, speed, events):
        self.fire_in -= dt
        if not self.charging and self.fire_in <= DOLPHIN_CHARGE:
            self.charging = True
            events.append(('charge', None))
        if self.charging:
            self.face = min(1.0, self.face + dt / DOLPHIN_CHARGE)
        if self.fire_in <= 0.0:
            self.charging = False
            hurt = self.hp < DOLPHIN_HP
            # Always the same draws, so the pattern is the same for everyone.
            # Zawsze te same losowania, wiec wzor jest taki sam dla kazdego.
            delay, volley = self.rng.uniform(-.35, .35), self.rng.random() < VOLLEY_CHANCE
            aim = car_u + self.rng.uniform(-SHOT_SPREAD, SHOT_SPREAD)
            self.fire_in = DOLPHIN_FIRE_EVERY[1 if hurt else 0] + delay
            offsets = (0.0, VOLLEY_GAP, -VOLLEY_GAP) if hurt and volley else (0.0,)
            for i, offset in enumerate(offsets):
                self.queue.append([.22 * i, aim + offset])
        waiting = []
        for item in self.queue:
            item[0] -= dt
            if item[0] > 0.0:
                waiting.append(item)
            elif self._fire(s, item[1], speed):
                events.append(('shot', None))
        self.queue = waiting

    def _fire(self, s, u, speed):
        world = self.world
        shot = next((x for x in world.shots if not x['active']), None)
        if shot is None:
            return False
        d = clamp(speed * SHOT_LEAD, SHOT_RANGE[0], SHOT_RANGE[1])
        u = clamp(u, -ROAD_HALF + .8, ROAD_HALF - .8)
        # Never on a crystal: the player must have a way to lose nothing.
        # Nigdy na krysztale: zawsze da sie nic nie stracic.
        for item in world.powerups:
            if item['active'] and abs(item['s'] - (s + d)) < 10.0 and abs(item['u'] - u) < 2.0:
                u = item['u'] + (2.6 if item['u'] < 0.0 else -2.6)
        snout = v_add(self.pos, v_scale(forward(self.yaw, self.pitch), .5 * DOLPHIN_LENGTH * self.scale))
        shot.update(active=True, phase='fly', age=0.0, s=s + d, u=u, start=snout, decided=False, near=9.0)
        return True

    def _update_shots(self, dt, s, car_u, smashing, events):
        world = self.world
        for shot in world.shots:
            if not shot['active']:
                continue
            shot['age'] += dt
            d = shot['s'] - s
            pose = world.road_pose(d, shot['u'])
            if shot['phase'] == 'fly':
                t = shot['age'] / SHOT_SECONDS
                if t < 1.0:
                    start, end = shot['start'], (pose[0], HAZARD_Y, pose[1])
                    top = v_add(v_scale(v_add(start, end), .5), (0.0, 6.0, 0.0))
                    q = 1.0 - t
                    pos = tuple(q * q * a + 2.0 * q * t * m + t * t * b for a, m, b in zip(start, top, end))
                    world.place_shot(shot, pos, t, pose)
                    continue
                shot['phase'], shot['age'] = 'land', 0.0
                # Landing right under the car would be unfair: it fizzles out.
                # Ladowanie tuz przy aucie byloby nieuczciwe: gasnie bez skutku.
                shot['decided'] = d < 8.0
                events.append(('land', (pose[0], .4, pose[1])))
            if not shot['decided'] and d <= PICKUP_AHEAD:
                shot['decided'] = True
                gap = car_u - shot['u']
                if abs(gap) < HAZARD_RADIUS:
                    world.hide_shot(shot)
                    events.append(('pop' if smashing else 'zap', (pose[0], HAZARD_Y, max(pose[1], 3.2))))
                    continue
                if abs(gap) < HAZARD_NEAR and not smashing:
                    events.append(('near', -1.0 if gap > 0 else 1.0))
            if d < -4.0:
                world.hide_shot(shot)
                continue
            world.place_hazard(shot, pose, shot['age'])

    def _update_beams(self, dt, events):
        world = self.world
        alive = []
        for beam in self.beams:
            beam[0] += dt
            if not beam[1] and beam[0] >= LASER_SECONDS:
                beam[1] = True
                self._hit(events)
            if beam[0] < LASER_SECONDS + .3:
                alive.append(beam)
        self.beams = alive
        target = self.pos if self.state is not None else (0.0, 40.0, 200.0)
        for i in range(len(world.beams)):
            if i >= len(self.beams):
                world.place_beam(i, self.HOOD, target, 0.0, 0.0, 0.0)
                continue
            age = self.beams[i][0]
            head = clamp(age / LASER_SECONDS, 0.0, 1.0) ** 1.4
            tail = clamp((age - .12) / LASER_SECONDS, 0.0, 1.0) ** 1.4
            world.place_beam(i, self.HOOD, target, head, tail,
                             .9 * (1.0 - smoothstep((age - LASER_SECONDS) / .3)))

    def _hit(self, events):
        if not self.active():
            return
        self.hp -= 1
        self.hurt = 1.0
        if self.hp > 0:
            events.append(('hurt', self.pos))
            self.fire_in = max(self.fire_in, DOLPHIN_CHARGE + .8)
            self.charging = False
            return
        self.state, self.age, self.down_from = 'down', 0.0, self.pos
        self.charging, self.queue = False, []
        events.append(('down', self.pos))


class SteeringWheel(object):
    """Wheel turned by keys/stick or grabbed in VR with one or two hands.
    Kierownica: klawisze/galka albo chwyt w VR jedna lub dwiema dlonmi."""

    def __init__(self, world):
        self.world = world
        self.reset()

    def reset(self):
        self.angle = 0.0
        self.grabs = [None, None]
        self.world.place_wheel(0.0)

    def update(self, dt, target, hands):
        right, up = self.world.wheel_frame()
        deltas = []
        for i in range(2):
            hand = hands[i] if i < len(hands) else None
            if hand is None:
                self.grabs[i] = None
                continue
            squeeze, position = hand
            h = v_sub(self.world.to_local(position), WHEEL_CENTER)
            hx, hy = v_dot(h, right), v_dot(h, up)
            radial = math.hypot(hx, hy)
            if self.grabs[i] is None:
                if squeeze > .6 and math.sqrt(v_dot(h, h)) < GRAB_DISTANCE and radial > .04:
                    self.grabs[i] = math.atan2(hy, hx)
            elif squeeze < .35:
                self.grabs[i] = None
            elif radial > .04:
                phi = math.atan2(hy, hx)
                deltas.append(wrap_angle(phi - self.grabs[i]))
                self.grabs[i] = phi
        held = any(g is not None for g in self.grabs)
        if deltas:
            # Hand moving clockwise lowers phi; the wheel turns right.
            self.angle -= math.degrees(sum(deltas) / len(deltas))
        elif not held:
            goal = clamp(target, -1.0, 1.0) * WHEEL_MAX_DEG
            rate = (STEER_RATE if target else STEER_RETURN) * WHEEL_MAX_DEG * dt
            self.angle += clamp(goal - self.angle, -rate, rate)
        self.angle = clamp(self.angle, -WHEEL_MAX_DEG, WHEEL_MAX_DEG)
        self.world.place_wheel(self.angle)
        return self.angle / WHEEL_MAX_DEG, [g is not None for g in self.grabs]


class Experience(object):
    """WELCOME -> RUNNING -> DONE. Arcade drive: power-ups, traffic, turbo, combo,
    dolphin attacks. Fazy w RUNNING: tablica (0-6 s), gra (od 6 s), delfin
    (DOLPHIN_TIMES), wyhamowanie (od 280 s)."""

    def __init__(self, world, controls, track, dolphin, sounds, music, hum):
        self.world = world
        self.controls = controls
        self.track = track
        self.dolphin = dolphin
        self.sounds = sounds
        self.music = music
        self.hum = hum
        self.wheel = SteeringWheel(world)
        self.emit = None        # set to marker() by the BIOPAC footer / ustawia stopka
        self.frames = 0
        self.reset()

    def _marker(self, code, name):
        if self.emit is not None:
            self.emit(code, name)

    def reset(self):
        self.state = 'WELCOME'
        self.elapsed = 0.0
        self.speed = 0.0
        self.s = 0.0
        self.car_u = 0.0
        self.level = 0
        self.combo = 0
        self.best_combo = 0
        self.smashed = 0
        self.downed = 0         # dolphins shot down / zestrzelone delfiny
        self.dolphin_next = 0
        self.energy = 0.0
        self.charge = 0.0       # turbo bar 0..1 / pasek turbo
        self.turbo_left = 0.0   # s of turbo left / pozostale sekundy turbo
        self.grace = 0.0
        self.turbo_fade = 0.0
        self.game_on = False
        self.closing = False
        self.braking = False
        self.grabbed = [False, False]
        self.music.stop()
        self.hum.stop()
        self.world.reset()
        self.track.reset()
        self.dolphin.reset()
        self.wheel.reset()
        self.world.set_combo(0)
        self.world.set_board(WELCOME_TEXT, True, instant=True)
        self.world.set_view(0.0, 0.0)
        self.world.calibrate()

    def recalibrate(self):
        # Re-align only while parked: never move the world under a driving player.
        if self.speed < 0.1:
            self.world.calibrate()

    def begin(self):
        self.state = 'RUNNING'
        self.elapsed = 0.0
        self.world.set_board(WELCOME_TEXT, True)
        self.recalibrate()
        self.music.start()
        self.hum.start()

    def finish(self):
        if self.state == 'RUNNING':
            self.state = 'DONE'
            self.track.stop()
            self.track.clear()
            self.dolphin.clear()
            self._stop_turbo()
            self.world.set_combo(0)
            self.world.set_board(END_TEXT % (self.best_combo, self.smashed, self.downed), True)

    def toggle_board(self):
        self.world.toggle_board()

    def _lose_combo(self):
        if self.combo > 0:
            self._marker(22, 'COMBO_LOST')
            self.sounds.play('combo_lost')
        self.combo = 0
        self.world.set_combo(0)

    def _vibrate(self, amplitude, seconds, both=False):
        hands = self.grabbed if any(self.grabbed) and not both else [True, True]
        self.controls.vibrate(hands, amplitude, seconds)

    def _gain(self, amount):
        self.combo += amount
        self.best_combo = max(self.best_combo, self.combo)
        if not self.closing:
            self.level = min(MAX_LEVEL, self.level + 1)
        self.world.set_combo(self.combo)

    def _pickup(self, pos):
        self._gain(1)
        self._marker(21, 'POWERUP')
        self.sounds.play(pickup_sound(self.combo))
        self._vibrate(VIBRATION_BASE + VIBRATION_STEP * (min(self.combo, 11) - 1), VIBRATION_SECONDS)
        self.world.burst(pos, self.combo)
        self._charge(CHARGE_CRYSTAL)

    def _laser(self, pos):
        """Gold crystal: a normal pickup that also fires the laser.
        Zloty krysztal: zwykle zebranie i do tego strzal laserem."""
        self._pickup(pos)
        if self.dolphin.fire_laser():
            self.sounds.play('laser_pickup')
            self.sounds.play('laser_fire')
            self._vibrate(.7, .12, both=True)
            self.world.shout(u'LASER!', rgb(GOLD), (pos[0] * .6, 2.3, 6.0), .55)

    def _miss(self):
        # Turbo forgives everything / w turbo nic nie grozi.
        if self.smashing():
            return
        self.level = max(0, self.level - MISS_LEVEL_DROP)
        self._lose_combo()

    def _orb(self, note):
        self.sounds.play('orb_%d' % note)
        self.world.punch_combo(.04)
        self._charge(CHARGE_ORB)

    def _near(self, side):
        if self.smashing():
            return
        self.sounds.play('near')
        self.world.shout(u'BLISKO!', rgb(SUN_BANDS[0]), (side * 1.9, 1.75, 4.2), .36)
        self._vibrate(.45, .05)
        self._charge(CHARGE_NEAR)

    def _smash(self, pos):
        self.smashed += 1
        self._marker(24, 'CRASH')
        self.sounds.play('smash')
        self._gain(SMASH_BONUS)
        self._vibrate(.95, .14, both=True)
        self.world.wreck(pos, rgb(NEON_CYAN))
        self.world.shout(u'BUM! +%d' % SMASH_BONUS, rgb(NEON_CYAN), (pos[0] * .8, 1.75, 5.0), .5)
        self.world.celebrate(1)

    def _crash(self, pos):
        # No shaking: the car breaks apart and the speed drops smoothly.
        # Bez wstrzasu: auto sie rozpada, predkosc spada plynnie.
        self._marker(24, 'CRASH')
        self.sounds.play('crash')
        self._vibrate(.8, .2, both=True)
        self.world.wreck(pos, rgb(DANGER))
        self.level = max(0, self.level - CRASH_LEVEL_DROP)
        self.charge = 0.0
        self._lose_combo()

    # ---- dolphin events / zdarzenia delfina ----
    def _dolphin_start(self):
        if not self.dolphin.start():
            return
        self._marker(25, 'DOLPHIN_START')
        self.sounds.play('dolphin_in')
        self.track.arm_lasers(True)
        self.track.traffic = DOLPHIN_TRAFFIC
        self.world.shout(u'UWAGA: DELFIN!', rgb(NEON_PINK), (0.0, 3.0, 6.5), .6)

    def _dolphin_over(self):
        self.track.arm_lasers(False)
        self.track.traffic = 1.0

    def _dolphin_charge(self, data):
        self.sounds.play('dolphin_charge')

    def _dolphin_shot(self, data):
        self.sounds.play('dolphin_shot')

    def _dolphin_land(self, pos):
        self.sounds.play('hazard_land')
        self.world.wreck(pos, rgb(DANGER), .7)

    def _dolphin_zap(self, pos):
        # Hit by a ring: like a crash, no shaking / trafienie: jak zderzenie, bez wstrzasu.
        self._marker(26, 'DOLPHIN_HIT')
        self.sounds.play('zapped')
        self._vibrate(.85, .22, both=True)
        self.world.wreck(pos, rgb(DANGER))
        self.world.shout(u'TRAFIONY!', rgb(DANGER), (pos[0] * .6, 2.1, 5.5), .45)
        self.level = max(0, self.level - ZAP_LEVEL_DROP)
        self._lose_combo()

    def _dolphin_pop(self, pos):
        # In turbo the ring bursts harmlessly / w turbo pierscien peka bez szkody.
        self.sounds.play('smash')
        self.world.wreck(pos, rgb(NEON_CYAN))
        self._gain(1)

    def _dolphin_near(self, side):
        self._near(side)

    def _dolphin_hurt(self, pos):
        self.sounds.play('dolphin_hurt')
        self._vibrate(.6, .12, both=True)
        self.world.wreck(pos, rgb(NEON_CYAN), 4.0)
        self.world.shout(u'TRAFIENIE!\nJESZCZE RAZ!', rgb(NEON_CYAN),
                         (pos[0], pos[1] + 9.0, pos[2]), 8.0)
        self._gain(2)

    def _dolphin_down(self, pos):
        self.downed += 1
        self._marker(27, 'DOLPHIN_DOWN')
        self.sounds.play('dolphin_down')
        self._vibrate(.95, .3, both=True)
        self.world.wreck(pos, rgb(GOLD), 7.0)
        self.world.shock(rgb(GOLD))
        self.world.celebrate(6)
        self.world.shout(u'ZESTRZELONY! +%d' % DOLPHIN_BONUS, rgb(GOLD), (0.0, 3.2, 7.0), .7)
        for i in range(DOLPHIN_BONUS):
            self._gain(1)
        self._charge(DOLPHIN_CHARGE_BONUS)
        self._dolphin_over()

    def _dolphin_gone(self, pos=None):
        self._marker(28, 'DOLPHIN_GONE')
        self.sounds.play('dolphin_gone')
        self.world.shout(u'DELFIN UCIEKA!', rgb(NEON_PINK), (0.0, 3.0, 6.5), .5)
        self._dolphin_over()

    def smashing(self):
        return self.turbo_left > 0.0 or self.grace > 0.0

    def _charge(self, amount):
        if self.turbo_left > 0.0 or self.closing:
            return
        self.charge += amount
        if self.charge >= 1.0:
            self.charge = 1.0
            self.turbo_left = TURBO_SECONDS
            self._marker(23, 'TURBO_START')
            self.sounds.play('turbo')
            self._vibrate(.9, .25, both=True)
            self.world.turbo_start()

    def _stop_turbo(self):
        self.turbo_left = self.grace = self.charge = 0.0

    def _update_turbo(self, dt):
        self.grace = max(0.0, self.grace - dt)
        if self.turbo_left > 0.0:
            self.turbo_left = max(0.0, self.turbo_left - dt)
            self.charge = self.turbo_left / TURBO_SECONDS
            if self.turbo_left == 0.0:
                self.grace = TURBO_GRACE
        goal = 1.0 if self.turbo_left > 0.0 else 0.0
        self.turbo_fade += clamp(goal - self.turbo_fade, -dt / .8, dt / .4)
        self.world.set_charge(self.charge)

    def _update_music(self, dt):
        if self.state != 'RUNNING':
            self.music.update(dt, (0.0, 0.0, 0.0, 0.0))
            return
        # Standing still is quiet; the top speed brings in part of the lead.
        # Na postoju cicho; przy najwyzszej predkosci wchodzi czesc melodii.
        base = .35 + .65 * clamp(self.speed / BASE_SPEED, 0.0, 1.0)
        drive = 0.0 if self.closing else smoothstep(self.energy * 2.0)
        lead = 1.0 if self.turbo_left > 0.0 else .55 * smoothstep((self.energy - .7) / .3)
        boss = 1.0 if self.dolphin.active() else 0.0
        self.music.update(dt, (base * (.7 if self.closing else 1.0), drive,
                               0.0 if self.closing else lead, boss))

    def _update_hum(self, dt):
        """Three speed loops crossfaded by speed (equal power): the motor and
        the wind seem to rise. Trzy petle przenikane wedlug predkosci."""
        if self.state == 'WELCOME':
            self.hum.update(dt, (0.0, 0.0, 0.0))
            return
        low, mid, high = HUM_SPEEDS
        v = self.speed
        if v <= low:
            weights = (smoothstep(v / low), 0.0, 0.0)
            if self.state == 'RUNNING':
                weights = (max(.02, weights[0]), 0.0, 0.0)   # keeps the loops running
        elif v <= mid:
            t = (v - low) / (mid - low)
            weights = (math.sqrt(1.0 - t), math.sqrt(t), 0.0)
        else:
            t = clamp((v - mid) / (high - mid), 0.0, 1.0)
            weights = (0.0, math.sqrt(1.0 - t), math.sqrt(t))
        self.hum.update(dt, weights)

    def update(self, dt):
        self.frames += 1
        if not self.world.calibrated and self.frames % 30 == 0:
            self.recalibrate()
        key = viz.key.isDown
        brake = 1.0 if key(viz.KEY_DOWN) else 0.0
        steer_key = float(int(key(viz.KEY_RIGHT)) - int(key(viz.KEY_LEFT)))
        vr = self.controls.read()
        steer, self.grabbed = self.wheel.update(dt, steer_key if steer_key else vr['stick_x'], vr['hands'])
        self.world.update_hands(vr['hands'], self.grabbed)
        target, slow_rate = 0.0, BRAKE
        if self.state == 'RUNNING':
            self.elapsed += dt
            if self.elapsed >= TEXT_SECONDS:
                self.world.set_board(None, False)
            if not self.game_on and self.elapsed >= POWERUPS_FROM:
                self.game_on = True
                self.track.start(self.s)
                self._marker(11, 'GAME_START')
            if (not self.closing and self.dolphin_next < len(DOLPHIN_TIMES)
                    and self.elapsed >= DOLPHIN_TIMES[self.dolphin_next]):
                self.dolphin_next += 1
                self._dolphin_start()
            if not self.closing and self.elapsed >= CLOSING_AT:
                self.closing = True
                self.track.stop()
                self._stop_turbo()
                self.level = 0
                self._marker(13, 'CLOSING_START')
                if self.dolphin.leave():
                    self._dolphin_gone()
            target = BASE_SPEED + self.level * BOOST_STEP
            if self.turbo_left > 0.0:
                target += TURBO_BOOST
            slow_rate = SPEED_DOWN
            brake = max(brake, vr['brake'])
            braking = brake > .05
            if braking:
                # Safety brake: always available, costs the combo / hamulec zeruje combo.
                target *= 1.0 - brake
                slow_rate = max(SPEED_DOWN, BRAKE * brake)
                if not self.braking:
                    self._stop_turbo()
                    self.level = 0
                    self._lose_combo()
            self.braking = braking
        elif self.state == 'DONE':
            slow_rate = END_BRAKE
        if abs(self.car_u) > ROAD_HALF - .6:
            # Smooth slow-down beside the road, no shaking / lagodnie, bez wstrzasow.
            target = min(target, OFFROAD_SPEED)
            slow_rate = max(slow_rate, OFFROAD_DRAG)
        if self.speed < target:
            rate = TURBO_SPEED_UP if self.turbo_left > 0.0 else SPEED_UP
            self.speed = min(target, self.speed + rate * dt)
        else:
            self.speed = max(target, self.speed - slow_rate * dt)
        lateral = (min(self.speed * STEER_LATERAL, STEER_LATERAL_MAX) * steer -
                   self.speed * self.speed * curvature(self.s) * CENTRIFUGAL)
        self.car_u = clamp(self.car_u + lateral * dt, -LATERAL_LIMIT, LATERAL_LIMIT)
        self.s += self.speed * dt
        self._update_turbo(dt)
        actions = dict(pickup=self._pickup, laser=self._laser, orb=self._orb, near=self._near,
                       smash=self._smash, crash=self._crash)
        for event, data in self.track.update(dt, self.s, self.car_u, self.speed,
                                             self.smashing()):
            if event == 'miss':
                self._miss()
            else:
                actions[event](data)
        for event, data in self.dolphin.update(dt, self.s, self.car_u, self.speed, self.smashing()):
            getattr(self, '_dolphin_' + event)(data)
        goal = self.level / float(MAX_LEVEL)
        step = dt / ENERGY_SECONDS
        self.energy += clamp(goal - self.energy, -step, step)
        self._update_music(dt)
        self._update_hum(dt)
        rush = smoothstep((self.speed - RUSH_FROM) / (RUSH_FULL - RUSH_FROM))
        self.world.update(dt, self.s, self.car_u, self.energy, rush, self.turbo_fade)
        self.world.set_view(dt, self.speed)
        self.world.set_speedo(self.speed)


world = VaporwaveWorld(display)
controls = XRControls(display)
sounds = Sounds()
music = Music()
hum = Music(HUM_LAYERS, HUM_VOLUME, HUM_FADE)
track = PowerUpTrack(world)
dolphin = DolphinAttack(world)
experience = Experience(world, controls, track, dolphin, sounds, music, hum)
home()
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

# Vaporwave Drive game events: 11 GAME_START, 13 CLOSING_START, 21 POWERUP,
# 22 COMBO_LOST, 23 TURBO_START, 24 CRASH (hit or smashed car), 25 DOLPHIN_START,
# 26 DOLPHIN_HIT (player hit by a ring), 27 DOLPHIN_DOWN, 28 DOLPHIN_GONE.
# Zdarzenia gry wysylane tym samym marker().
experience.emit = marker

started = None

def start():
    global started
    if not closing and started is None:
        started = time.monotonic()
        marker(1,'START')
        experience.begin()          # Vaporwave Drive

def end():
    global started
    if started is not None:
        started = None
        marker(2,'END')
        experience.finish()         # Vaporwave Drive: smooth stop / lagodne hamowanie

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
    experience.reset()              # Vaporwave Drive: initial state / stan poczatkowy

def test_marker():
    if not closing:
        marker(3,'TEST')

def update():
    ttl_tick()
    if closing:
        if marker_failed or (ttl_state == 'IDLE' and not ttl_queue):
            viz.quit()
        return
    buttons.update()
    # Vaporwave Drive: frame step capped like the examples / ograniczony krok klatki.
    experience.update(min(max(viz.getFrameElapsed(), 0.0), .1))
    if started is not None and time.monotonic() - started >= SESSION_SECONDS:
        end()

# Vaporwave Drive: trigger is the throttle, so TEST stays on SPACE only.
# Spust to gaz, wiec TEST zostaje tylko pod SPACJA.
buttons = ControllerButtons(display, [
    ('CONTROLLER_A_BUTTON',start),
    ('CONTROLLER_B_BUTTON',end),
])
vizact.onkeydown(viz.KEY_RETURN,start)
vizact.onkeydown(' ',test_marker)
vizact.onkeydown('e',end)
vizact.onkeydown('r',reset)
vizact.onkeydown(viz.KEY_HOME,home)
# Vaporwave Drive keys / klawisze projektu
vizact.onkeydown('h',experience.toggle_board)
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
print('Vaporwave Drive | ' + mode)
print('ENTER/A: START | LEFT/RIGHT: steer | DOWN: brake | SPACE: TEST | E/B: END | R: RESET | H: board | HOME: view | ESC: exit')
