# -*- coding: utf-8 -*-
# Copyright (c) 2026 Dawid K. s35108
# SPDX-License-Identifier: GPL-3.0-only
# Project: Wyspa odkryć
# Na podstawie: XR Living Lab template/main.py (GPL-3.0), zmodyfikowano 2026-12-07, 2026-12-16 i 2026-12-18.
# 2026-12-18: port wersji przeglądarkowej (web/index.html) na Vizard 1:1 tam, gdzie Vizard na to pozwala:
# ekran tytułowy ze skrzynią, menu, pauza, Sterowanie, napisy końcowe, samouczek z paskami kinowymi,
# okno podpowiedzi, HUD, powiadomienia, Dziennik odkryć jako kartka, dźwięki, kroki, skok, ślady, otoczenie.
# Interfejs na monitorze jest rysowany w pikselach (viz.ORTHO), w goglach jako tekst i panel 3D.
# Markery: 1 START, 2 END, 3 TEST, 4 ABORT, 5 RESET, 15-17 etapy, 20+n kopanie, 30+n podniesienie,
# 40+n dziennik, 50+n odłożenie, 60+n odkrycie, 70+n sekret. Stopka BIOPAC z szablonu.
"""XR Living Lab: Wyspa odkryć (Vizard 8.3.1). Desktop albo VR (OpenXR), BIOPAC niewymagany."""
# Shared startup pattern / Wspolny schemat uruchomienia (WorldViz Vizard 8.3.1).
import viz
import vizact
import vizinput
import sys
import traceback
import functools
import os
import time
import platform

# ----- Diagnostyka do testu w Vizardzie -----
# Wszystko, co ważne, idzie do konsoli i do log_vizard.txt obok main.py (plik nadpisywany przy każdym starcie).
# Pełne opisy błędów z numerami linii trafiają też do bledy_vizard.txt (dopisywane).
# Klawisze testowe (tylko z DEBUG): K stan gry, L oświetlenie modeli GLB, N teleport do kolejnego kopca.
DEBUG = True            # False wyłącza [DBG] i klawisze testowe; [KROK], [CHECK] i [BLAD] zostają
KATALOG = os.path.dirname(os.path.abspath(__file__))
PLIK_LOGU = os.path.join(KATALOG, 'log_vizard.txt')
PLIK_BLEDOW = os.path.join(KATALOG, 'bledy_vizard.txt')
_t0_logu = time.monotonic()
_nieudane_checki = []
_zgloszone = set()

try:
    with open(PLIK_LOGU, 'w', encoding='utf-8') as _plik:
        _plik.write('Wyspa odkryć, log uruchomienia %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
except Exception as _exc:
    print('Nie da się pisać log_vizard.txt:', _exc)

def _do_logu(linia):
    print(linia)
    try:
        with open(PLIK_LOGU, 'a', encoding='utf-8') as plik:
            plik.write(linia + '\n')
    except Exception:
        pass

def log(*czesci):
    if DEBUG:
        _do_logu('[DBG %7.2f] %s' % (time.monotonic() - _t0_logu, ' '.join(str(c) for c in czesci)))

def check(warunek, opis):
    # Sanity check: [CHECK FAIL] w logu mówi, co jest nie tak, ale gra działa dalej.
    if warunek:
        _do_logu('[CHECK OK] ' + opis)
    else:
        _nieudane_checki.append(opis)
        _do_logu('[CHECK FAIL] ' + opis)
    return bool(warunek)

def ladowanie(nazwa):
    # Ostatni [KROK] przed błędem pokazuje, na którym etapie ładowania gra stanęła.
    _do_logu('[KROK %7.2f] %s' % (time.monotonic() - _t0_logu, nazwa))

def zapisz_blad(typ, wartosc, tb):
    tekst = ''.join(traceback.format_exception(typ, wartosc, tb))
    if tekst in _zgloszone:
        return
    _zgloszone.add(tekst)
    _do_logu('[BLAD]\n' + tekst)
    try:
        with open(PLIK_BLEDOW, 'a', encoding='utf-8') as plik:
            plik.write(time.strftime('%Y-%m-%d %H:%M:%S ') + tekst + '\n')
    except Exception:
        pass

sys.excepthook = zapisz_blad

def zapis_bledow(fn):
    # Błąd w funkcji co klatkę albo pod klawiszem zapisuje się raz, a gra działa dalej.
    @functools.wraps(fn)
    def opakowana(*a, **k):
        try:
            return fn(*a, **k)
        except Exception:
            zapisz_blad(*sys.exc_info())
    return opakowana

def proba(opis, fn, *a, **k):
    # Polecenie Vizarda, którego nie dało się sprawdzić bez Windowsa: błąd idzie do logu raz, gra działa dalej.
    try:
        return fn(*a, **k)
    except Exception as exc:
        if opis not in _zgloszone:
            _zgloszone.add(opis)
            _do_logu('[CHECK FAIL] %s: %s' % (opis, exc))
            _nieudane_checki.append(opis)
        return None

ladowanie('start main.py')
log('Python', sys.version.split()[0], '|', platform.platform())
try:
    log('Vizard', viz.version())
except Exception as _exc:
    log('Wersja Vizarda nieznana:', _exc)
log('Folder skryptu:', KATALOG)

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
import math
import json
import random
import textwrap
import vizmat

# Configuration / Konfiguracja
MARKER_MODE = 'OFF'     # 'OFF', 'TTL', 'NDT'
TTL_PORT = None         # Verified LPT I/O address / Sprawdzony adres LPT
TTL_PULSE_SECONDS = 0.2 # Pulse width / Szerokosc impulsu
TTL_GAP_SECONDS = 0.05  # Zero interval / Przerwa w stanie 0
SESSION_SECONDS = 300   # twardy limit; przebieg wyspy kończy się sam ok. 285 s (END wcześniej)

ladowanie('wybór trybu Desktop / VR')
display = start_display()
mode = display[0]
DESK = mode == 'DESKTOP'
log('Tryb:', mode)

# =================== Konfiguracja gry (jak w web/index.html) ===================
A = os.path.join(KATALOG, 'assets', 'wyspa')
AV = os.path.join(A, 'vizard')            # zasoby tylko dla Vizarda: narzedzia/generuj_zasoby_vizard.py
R_WYSPY, OCZY, ZASIEG = 33.0, 1.6, 3.6
PREDKOSC = 2.6                            # chód (m/s), Shift x1.6 tylko do przodu
T_INTRO, T_LIMIT_CWICZENIA, T_REFLEKSJA, T_OUTRO = 25.0, 235.0, 30.0, 20.0
FOV_GRA = 70
# Materiały PBR z GLB bez mapy otoczenia potrafią wyjść w Vizardzie prawie czarne. Wtedy model rysujemy
# bez oświetlenia: tekstury skanów mają już cieniowanie. Klawisz L przełącza (z DEBUG).
GLB_BEZ_SWIATLA = True
check(os.path.isdir(A), 'folder assets/wyspa istnieje: ' + A)
check(os.path.isdir(AV), 'folder assets/wyspa/vizard istnieje (tekstury interfejsu i dźwięki WAV)')
MODELE_GLB = []

# Współrzędne: gra przeglądarkowa (Three.js) ma oś z w drugą stronę niż Vizard. Punkt (x, z) z web/index.html
# leży tu w (x, -z), a obrót wokół pionu o kąt a (radiany, Three.js) to tu yaw = -a w stopniach.
def W(x, z):
    return (x, -z)

def yaw_web(a):
    return -math.degrees(a)

def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)

def lerp(a, b, t):
    return a + (b - a) * t

def lerp3(a, b, t):
    return [a[i] + (b[i] - a[i]) * t for i in range(3)]

def wysokosc(x, z):
    # Ta sama wyspa co w przeglądarce (wysokoscBazowa): kopuła z łagodnymi wydmami, brzeg schodzi pod wodę.
    zw = -z
    d = math.hypot(x, zw) / R_WYSPY
    baza = 1.7 * (1 - smooth(.5, 1.05, d)) - 1.2 * smooth(.95, 1.4, d) - .15
    wydmy = (.28 * math.sin(x * .27) * math.cos(zw * .23) + .1 * math.sin(x * .8 + zw * .6)) * (1 - smooth(.55, .95, d))
    return baza + wydmy

def euler_na(z, do):
    # Yaw i pitch (stopnie, konwencja Vizarda: pitch dodatni = w dół) dla kamery w `z` patrzącej na `do`.
    dx, dy, dz = do[0] - z[0], do[1] - z[1], do[2] - z[2]
    return [math.degrees(math.atan2(dx, dz)), -math.degrees(math.atan2(dy, math.hypot(dx, dz))), 0]

def kat_roznica(a, b):
    return (b - a + 180) % 360 - 180

START = W(0, 5.5)
PLAZA = [W(-3.3, 3.4), W(-1.1, 2.7), W(1.1, 2.7), W(3.3, 3.4)]   # miejsca odkładania, obok startu

ZNALEZISKA = [
    dict(id=1, x=7, z=-9, typ='obraz', tytul='Dziewiąta fala', meta='Iwan Ajwazowski, 1850, olej na płótnie',
         opis='Na obrazie burza: złamany maszt, kilku ludzi uczepionych drewna, a za nimi rośnie fala. Żeglarze wierzyli, że dziewiąta z kolei jest najgroźniejsza, stąd tytuł. Wyżej słońce przebija się przez chmury i zalewa wodę złotem. To reprodukcja „Dziewiątej fali” Iwana Ajwazowskiego z 1850 roku. Oryginał wisi w Muzeum Rosyjskim w Petersburgu.',
         szkic='Odbitka wklejona do dziennika',
         sekret='Z tyłu tylko surowe płótno na krośnie. Cała ta burza mieści się w cienkiej warstwie farby.',
         zrodlo='Reprodukcja: Wikimedia Commons (Google Art Project), domena publiczna. Rama: Poly Haven, CC0.'),
    dict(id=2, x=-10, z=-3, typ='waza', tytul='Waza apteczna', meta='Hydria z Savony, koniec XVII wieku, majolika',
         opis='Niebieska waza z majoliki, apteczna hydria zrobiona w Savonie we Włoszech pod koniec XVII wieku. Na wstędze napis „Aquæ Plantag:s”, czyli trzymano w niej wodę z babki zwyczajnej. Herbarz Marcina Siennika z 1568 roku zalecał ją na rany i na ból zębów. Uchwyty kończą się głowami dziwnych zwierząt, a u dołu wystaje maszkaron. Jego pyszczek, zatkany korkiem, służył do nalewania. Oryginał jest w Muzeum Farmacji UJ CM w Krakowie, w kolekcji, którą w 1976 roku podarował muzeum londyński aptekarz Mateusz Grabowski.',
         szkic='Szkic z natury, przy wydmie',
         sekret='Z tyłu centaur zabija smoka. Z przodu tego nie widać, tam człowiek trzyma na smyczy smoka o dwóch głowach.',
         zrodlo='Model 3D: Wirtualne Muzea Małopolski, CC0. Muzeum Farmacji UJ CM, nr inw. KGZ 5919, fakty z opisu na muzea.malopolska.pl.'),
    dict(id=3, x=-13, z=9, typ='godlo', tytul='Godło Królestwa Polskiego', meta='Z apteki w Jędrzejowie, 1815-1830, żeliwo i drewno',
         opis='Godło Królestwa Polskiego, odlane z żeliwa. Po 1815 roku takie godła wieszano nad wejściem do aptek, to wisiało w Jędrzejowie. Dwugłowy orzeł trzyma w szponach berło i jabłko, a na piersi ma drewnianą tarczę z Białym Orłem. Oryginał jest w Muzeum Farmacji UJ CM w Krakowie, numer KGZ 5200.',
         szkic='Szkic z natury, plaża za palmami',
         sekret='Z tyłu sterczą żelazne haki. Na nich godło wisiało nad drzwiami apteki.',
         zrodlo='Model 3D: Wirtualne Muzea Małopolski, CC0. Opis na podstawie tekstu Katarzyny Jaworskiej (Muzeum Farmacji UJ CM), CC BY 4.0.'),
    dict(id=4, x=4, z=10, typ='stanczyk', tytul='Stańczyk', meta='Jan Matejko, 1862, olej na płótnie',
         opis='Błazen w czerwieni siedzi sam w komnacie, a za drzwiami trwa bal na dworze królowej Bony. Na stole leży list z wiadomością, że Smoleńsk został stracony. Wszyscy się bawią, a jedyny, który rozumie, co to znaczy, to ten, którego nikt nie traktuje poważnie. To „Stańczyk” Jana Matejki z 1862 roku. Oryginał jest w Muzeum Narodowym w Warszawie.',
         szkic='Odbitka wklejona do dziennika',
         sekret='Z tyłu tylko deski ramy. Wróć do przodu i spójrz w prawo: za drzwiami tańczą i nikt nie patrzy w stronę błazna.',
         zrodlo='Obraz: domena publiczna. Model ramy z obrazem: Pedro Belthori, „Wooden art frame - Stańczyk (1862)”, Sketchfab, CC BY 4.0.'),
]
for f in ZNALEZISKA:
    f['wx'], f['wz'] = f['x'], f['z']                 # współrzędne z wersji przeglądarkowej (do ujęć kamery)
    f['x'], f['z'] = W(f['x'], f['z'])
    f['plaski'] = f['typ'] in ('obraz', 'stanczyk')    # obrazy w ramach: trzymane dalej, stoją pionowo na plaży
# W goglach kopce leżą tam, gdzie na monitorze: do nich przenosi teleport (prawy kontroler, klik gałką).

# =================== Ustawienia (głośność, czułość myszy) zapamiętane między uruchomieniami ===================
PLIK_USTAWIEN = os.path.join(KATALOG, 'ustawienia_vizard.json')
ust = {'glos': 1.0, 'czulosc': 1.0}
try:
    with open(PLIK_USTAWIEN, encoding='utf-8') as _p:
        ust.update(json.load(_p))
except Exception:
    pass
ust['glos'] = max(0.0, min(1.0, float(ust['glos'])))
ust['czulosc'] = max(.2, min(2.5, float(ust['czulosc'])))

def zapisz_ustawienia():
    try:
        with open(PLIK_USTAWIEN, 'w', encoding='utf-8') as p:
            json.dump(ust, p)
    except Exception as exc:
        log('Nie zapisano ustawień:', exc)

# =================== Dźwięk ===================
# Vizard odtwarza przez DirectShow (wav, wma, mp3), nie OGG. Nagrania z wersji przeglądarkowej są w
# assets/wyspa/vizard/nagrania (WAV), dźwięki generowane w przeglądarce wyrenderowane do assets/wyspa/vizard/dzwieki.
# Głośności jak w web: tło i efekty przez master .35, interfejs .49, muzyka .35; wszystko razy suwak „Głośność”.
ladowanie('dźwięk')

class Dzwieki:
    def __init__(self):
        self.pule = {}
        self.wyciszony = False
        self.petle = {}                          # nazwa: [obiekt, głośność bazowa, kanał, aktualna, cel, tempo]

    def mnoznik(self):
        return 0.0 if self.wyciszony else ust['glos']

    def _wczytaj(self, sciezka):
        if not os.path.exists(sciezka):
            check(False, 'plik dźwięku ' + os.path.relpath(sciezka, KATALOG))
            return None
        return proba('viz.addAudio ' + os.path.basename(sciezka), viz.addAudio, sciezka)

    def pula(self, nazwa, pliki, kopie=2):
        # Kilka kopii każdego pliku: ten sam dźwięk może zagrać, zanim poprzedni się skończy (kroki, fale).
        lista = []
        for p in pliki:
            for _ in range(kopie):
                a = self._wczytaj(p)
                if a is not None:
                    lista.append(a)
        self.pule[nazwa] = [lista, 0]
        log('Dźwięk %s: %d obiektów' % (nazwa, len(lista)))

    def graj(self, nazwa, glos, kanal='master', balans=0.0, losowo=False):
        wpis = self.pule.get(nazwa)
        if not wpis or not wpis[0]:
            return
        lista = wpis[0]
        if losowo:
            a = random.choice(lista)
        else:
            a = lista[wpis[1] % len(lista)]
            wpis[1] += 1
        k = {'master': .35, 'ui': .49, 'muzyka': .35}[kanal]
        try:
            a.stop()
            a.volume(max(.001, min(1.0, glos * k * self.mnoznik())))
            a.setBalance(max(-1.0, min(1.0, balans)))
            a.play()
        except Exception as exc:
            proba('odtwarzanie ' + nazwa, lambda: (_ for _ in ()).throw(exc))

    def petla(self, nazwa, sciezki, kanal):
        for s in sciezki:
            a = self._wczytaj(s)
            if a is not None:
                proba('loop ' + nazwa, a.loop, viz.ON)
                proba('volume ' + nazwa, a.volume, .001)
                self.petle[nazwa] = [a, 1.0, kanal, 0.0, 0.0, 1.0, False, .001]
                log('Pętla %s: %s' % (nazwa, os.path.basename(s)))
                return
        log('Pętla %s: brak pliku' % nazwa)

    def petla_do(self, nazwa, cel, sek):
        p = self.petle.get(nazwa)
        if p is None:
            return
        p[4] = cel
        p[5] = abs(cel - p[3]) / max(.01, sek)
        if cel > 0 and not p[6]:
            p[6] = True
            proba('play ' + nazwa, p[0].play)

    def petla_od_poczatku(self, nazwa):
        p = self.petle.get(nazwa)
        if p is not None:
            proba('setTime ' + nazwa, p[0].setTime, 0)

    def klatka(self, dt):
        for nazwa, p in self.petle.items():
            if p[3] != p[4]:
                krok = p[5] * dt
                p[3] = p[4] if abs(p[4] - p[3]) <= krok else p[3] + math.copysign(krok, p[4] - p[3])
            k = {'master': .35, 'ui': .49, 'muzyka': .35}[p[2]]
            v = round(max(.001, min(1.0, p[3] * p[1] * k * self.mnoznik())), 3)    # 0 DirectShow odrzuca („parameter is incorrect”)
            if v != p[7]:
                p[7] = v
                proba('volume ' + nazwa, p[0].volume, v)
            if p[3] == 0 and p[4] == 0 and p[6]:
                p[6] = False
                proba('pause ' + nazwa, p[0].pause)

DZ = os.path.join(AV, 'dzwieki')
NAG = os.path.join(AV, 'nagrania')
dzw = Dzwieki()
dzw.pula('pomoc', [os.path.join(DZ, 'pomoc.wav')], 3)
dzw.pula('ciecie', [os.path.join(DZ, 'ciecie.wav')], 2)
dzw.pula('kartka', [os.path.join(DZ, 'kartka.wav')], 2)
dzw.pula('odkrycie', [os.path.join(DZ, 'odkrycie.wav')], 2)
dzw.pula('krok_suchy', [os.path.join(DZ, 'krok_suchy_%d.wav' % i) for i in range(1, 5)], 2)
dzw.pula('krok_mokry', [os.path.join(DZ, 'krok_mokry_%d.wav' % i) for i in range(1, 5)], 2)
dzw.pula('hover', [os.path.join(A, 'dzwieki', 'hover_menu.mp3')], 3)
dzw.pula('klik', [os.path.join(A, 'dzwieki', 'click_menu.mp3')], 3)
dzw.pula('fala', [os.path.join(NAG, 'fala_%d.wav' % i) for i in range(1, 7)], 1)
dzw.pula('mewa', [os.path.join(NAG, 'mewa_%d.wav' % i) for i in range(1, 6)], 1)
dzw.petla('tlo', [os.path.join(NAG, 'tlo_wyspa.wav'), os.path.join(NAG, 'tlo_fale.wav')], 'master')
dzw.petla('kopanie', [os.path.join(DZ, 'kopanie.wav')], 'master')
dzw.petla('muzyka', [os.path.join(NAG, 'menu_jaskinia.wav')], 'muzyka')
GLOS_MUZYKI = 1.0          # muzyka.volume .35 w web: kanał „muzyka” ma już .35

# =================== Świat: niebo, słońce, mgła ===================
ladowanie('niebo, światło, mgła')
SLONCE = (-.317, .375, .871)          # kierunek do słońca (web: 22° nad horyzontem, azymut 200°, z odwróconą osią z)
viz.clearcolor(.74, .86, .95)
# Moc słońca (prośba Stevena 18.12: „mocniejsze światło ze słońca”). Działa na piasek, kopce i wodę; modele GLB są bez
# oświetlenia, ich jasność ustawia narzedzia/modele_vizard.py (współczynniki w jasnosc()).
SLONCE_MOC = 1.6
proba('headlight', lambda: viz.MainView.getHeadLight().intensity(.3))
slonce = viz.addDirectionalLight()
slonce.setEuler(euler_na([0, 0, 0], [-SLONCE[0], -SLONCE[1], -SLONCE[2]]))
slonce.color([1.0, .93, .8])
slonce.intensity(SLONCE_MOC)
try:
    viz.MainScene.fogColor([.74, .86, .95])
    viz.MainScene.fog(90, 520)
except Exception as blad:
    proba('mgła', viz.fog, 90, 520)

def niebo():
    # Kopuła z gradientem jak niebo w web: biel przy horyzoncie i słońcu, nasycony błękit w zenicie.
    R, NA, NB = 1400.0, 48, 18
    def kolor(kier):
        y = max(0.0, kier[1])
        poz = [.86, .93, .97]
        sred = [.55, .76, .94]
        zen = [.20, .45, .86]
        k = lerp3(poz, sred, smooth(0, .25, y)) if y < .25 else lerp3(sred, zen, smooth(.25, 1, y))
        sl = max(0.0, sum(kier[i] * SLONCE[i] for i in range(3)))
        return lerp3(k, [1.0, .97, .9], sl ** 24 * .9 + sl ** 4 * .15)
    viz.startLayer(viz.TRIANGLES)
    def v(i, j):
        a = 2 * math.pi * i / NA
        b = (math.pi / 2) * j / NB - .08
        kier = [math.cos(b) * math.sin(a), math.sin(b), math.cos(b) * math.cos(a)]
        viz.vertexColor(*kolor(kier))
        viz.vertex(kier[0] * R, kier[1] * R, kier[2] * R)
    for i in range(NA):
        for j in range(NB):
            for (di, dj) in ((0, 0), (1, 0), (1, 1), (0, 0), (1, 1), (0, 1)):
                v(i + di, j + dj)
    kop = viz.endLayer()
    kop.disable(viz.LIGHTING)
    kop.disable(viz.CULL_FACE)
    proba('niebo bez mgły', kop.disable, viz.FOG)
    proba('niebo z tyłu', kop.drawOrder, -100)
    return kop

kopula = niebo()

def tekstura(sciezka, powtarzaj=False):
    try:
        t = viz.addTexture(sciezka)
        if powtarzaj:
            t.wrap(viz.WRAP_S, viz.REPEAT)
            t.wrap(viz.WRAP_T, viz.REPEAT)
        return t
    except Exception as exc:
        check(False, 'tekstura %s: %s' % (os.path.relpath(sciezka, KATALOG), exc))
        return None

UI = os.path.join(AV, 'ui')
TEX = {n: tekstura(os.path.join(UI, n + '.png')) for n in
       ('ekran_lewo', 'pauza', 'ciemne', 'podswietlenie', 'koniec', 'tytul', 'winieta', 'blysk', 'slad',
        'pigulka', 'lupa', 'klawisz', 'ramka_klawisza', 'kartka', 'pierscien')}
check(all(TEX.values()), 'tekstury interfejsu wczytane (%d z %d)' % (len([t for t in TEX.values() if t]), len(TEX)))
PIASEK = tekstura(os.path.join(A, 'coast_sand_01', 'coast_sand_01_diff_1k.jpg'), True)

# Tarcza słońca nisko nad horyzontem (web: słońce widać na niebie i w odbiciach).
slonce_tarcza = viz.addTexQuad()
if TEX['blysk']:
    slonce_tarcza.texture(TEX['blysk'])
slonce_tarcza.setPosition([SLONCE[0] * 1300, SLONCE[1] * 1300, SLONCE[2] * 1300])
slonce_tarcza.setScale([420, 420, 1])
slonce_tarcza.billboard(viz.BILLBOARD_VIEW)
slonce_tarcza.color([1, 1, .92])
slonce_tarcza.disable(viz.LIGHTING)
proba('słońce bez mgły', slonce_tarcza.disable, viz.FOG)
proba('słońce za sceną', slonce_tarcza.drawOrder, -99)

# =================== Teren i morze ===================
def kolor_piasku(y):
    # Suchy piasek jasny, mokry przy linii wody ciemniejszy (ten sam wzór dla terenu i kopców).
    m = 1 - smooth(-.1, .45, y)
    return (.98 * (1 - .35 * m), .93 * (1 - .32 * m), .84 * (1 - .25 * m))

def normalna_terenu(x, z):
    nx = wysokosc(x - .3, z) - wysokosc(x + .3, z)
    nz = wysokosc(x, z - .3) - wysokosc(x, z + .3)
    dl = math.sqrt(nx * nx + .36 + nz * nz)
    return (nx / dl, .6 / dl, nz / dl)

def zbuduj_teren():
    # Siatka nad całą wyspą, wysokość z wysokosc(); mokry piasek przy linii wody jest ciemniejszy (jak w web).
    N, R = 120, R_WYSPY * 1.6
    krok = 2 * R / N
    def p(i, j):
        x, z = -R + i * krok, -R + j * krok
        y = wysokosc(x, z)
        return (x, y, z), normalna_terenu(x, z), (x / 3.0, z / 3.0), kolor_piasku(y)
    siatka = [[p(i, j) for j in range(N + 1)] for i in range(N + 1)]
    viz.startLayer(viz.TRIANGLES)
    for i in range(N):
        for j in range(N):
            a, b, c, d = siatka[i][j], siatka[i + 1][j], siatka[i + 1][j + 1], siatka[i][j + 1]
            for v in (a, c, b, a, d, c):
                viz.vertexColor(*v[3])
                viz.normal(*v[1])
                viz.texCoord(*v[2])
                viz.vertex(*v[0])
    teren = viz.endLayer()
    teren.disable(viz.CULL_FACE)
    if PIASEK:
        teren.texture(PIASEK)
    return teren

ladowanie('teren')
teren = zbuduj_teren()
check(teren is not None, 'teren zbudowany')
check(PIASEK is not None, 'tekstura piasku wczytana')

def promien_brzegu():
    suma = 0.0
    for i in range(48):
        k = i / 48.0 * math.pi * 2
        d = R_WYSPY * .6
        while d < R_WYSPY * 1.5 and wysokosc(math.cos(k) * d, math.sin(k) * d) > .05:
            d += .2
        suma += d
    return suma / 48

PROMIEN_BRZEGU = promien_brzegu()

def pierscien(r0, r1, y, n=96):
    viz.startLayer(viz.TRIANGLES)
    viz.normal(0, 1, 0)
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p = [(math.sin(a) * r0, y, math.cos(a) * r0), (math.sin(b) * r0, y, math.cos(b) * r0),
             (math.sin(b) * r1, y, math.cos(b) * r1), (math.sin(a) * r1, y, math.cos(a) * r1)]
        for k in (0, 2, 1, 0, 3, 2):
            viz.vertex(*p[k])
    w = viz.endLayer()
    w.disable(viz.CULL_FACE)
    return w

def zbuduj_morze():
    # Web: kolor od płycizny przy plaży do głębi (smoothstep od brzegu -2 m do +22 m), płycizna półprzezroczysta.
    # Vizard nie ma tu shadera wody: kolejne pierścienie mają własny kolor i przezroczystość.
    plytko, srednio, gleboko = [.36, .86, .82], [.10, .62, .72], [.03, .30, .48]
    granice = [PROMIEN_BRZEGU - 6 + i * 2.5 for i in range(14)] + [PROMIEN_BRZEGU + 35, 1500]
    pierscienie = []
    for i in range(len(granice) - 1):
        r = (granice[i] + granice[i + 1]) / 2
        g = smooth(PROMIEN_BRZEGU - 2, PROMIEN_BRZEGU + 22, r)
        k = lerp3(plytko, srednio, smooth(0, .25, g)) if g < .25 else lerp3(srednio, gleboko, smooth(.25, 1, g))
        w = pierscien(max(0.0, granice[i]), granice[i + 1], .05, 96 if i < 15 else 48)
        w.color(k)
        w.alpha(lerp(.5, .96, smooth(0, .6, g)) if i < len(granice) - 2 else 1.0)
        w.specular([.5, .5, .5])
        w.shininess(70)
        proba('morze rysowane po terenie', w.drawOrder, 1, bin=viz.BIN_TRANSPARENT)
        pierscienie.append(w)
    pierscienie[-1].disable(viz.CULL_FACE)
    # Piana: pas wzdłuż brzegu, który podchodzi i cofa się z falą.
    piana = pierscien(PROMIEN_BRZEGU - .2, PROMIEN_BRZEGU + 1.2, .07, 144)
    piana.color([.96, .98, .97])
    piana.alpha(.5)
    piana.disable(viz.LIGHTING)
    proba('piana rysowana po wodzie', piana.drawOrder, 2, bin=viz.BIN_TRANSPARENT)
    return pierscienie, piana

morze, piana = zbuduj_morze()
log('Morze gotowe, promień brzegu %.1f m' % PROMIEN_BRZEGU)

# =================== Modele ===================
def wczytaj(sciezka):
    # Wczytuje GLB/glTF z assets/wyspa; None, gdy pliku brak (program działa dalej bez tego modelu).
    # Najpierw kopia dla Vizarda (tylko tekstura koloru, narzedzia/modele_vizard.py): bez niej mapa normalnych
    # barwi modele na fioletowo. Gdy kopii brak, oryginał.
    pelna = os.path.join(A, sciezka)
    kopia = os.path.join(AV, 'modele', os.path.splitext(sciezka)[0] + '.glb')
    if os.path.exists(kopia):
        pelna = kopia
    else:
        check(False, 'kopia modelu dla Vizarda ' + os.path.relpath(kopia, KATALOG) + ' (biorę oryginał)')
    if not os.path.exists(pelna):
        check(False, 'plik modelu ' + sciezka)
        return None
    try:
        m = viz.addChild(pelna)
    except Exception as exc:
        check(False, 'wczytanie %s: %s' % (sciezka, exc))
        return None
    if GLB_BEZ_SWIATLA:
        m.disable(viz.LIGHTING, op=viz.OP_OVERRIDE)
    MODELE_GLB.append(m)
    return m

def dopasuj(model, rozmiar, yaw_modelu=0, podstawa=False):
    # Obraca model (poprawka osi skanu), skaluje do rozmiaru i centruje w nowej grupie.
    # podstawa=True: spód modelu na wysokości 0 (do stawiania na piasku), inaczej środek bryły w (0, 0, 0).
    uchwyt = viz.addGroup()
    obrot = viz.addGroup(parent=uchwyt)
    model.setParent(obrot)
    obrot.setEuler([yaw_modelu, 0, 0])
    box = obrot.getBoundingBox(viz.ABS_GLOBAL)
    s = rozmiar / max(box.width, box.height, box.depth, 1e-6) if rozmiar else 1.0
    obrot.setScale([s, s, s])
    box = obrot.getBoundingBox(viz.ABS_GLOBAL)
    cx, cy, cz = box.center
    obrot.setPosition([-cx, -box.ymin if podstawa else -cy, -cz])
    return uchwyt

def postaw(uchwyt, x, z, zanurz=0.0, obrot=0.0, skala=1.0, pochyl=(0.0, 0.0)):
    # Jak poloz() w web: stawia na piasku, obrót i pochylenie w radianach z web.
    uchwyt.setPosition([x, wysokosc(x, z) - zanurz, z])
    uchwyt.setEuler([yaw_web(obrot), math.degrees(pochyl[0]), -math.degrees(pochyl[1])])
    uchwyt.setScale([skala] * 3)
    return uchwyt

def promien_xz(uchwyt):
    b = uchwyt.getBoundingBox(viz.ABS_GLOBAL)
    return max(b.width, b.depth) / 2, b.ymax

KOLIZJE = []                # okręgi: x, z, promień (z promieniem gracza), wysokość szczytu (None: pień, nie da się przeskoczyć)
PROMIEN_GRACZA = .3

def dodaj_kolizje(uchwyt, skurcz=.75):
    r, gora = promien_xz(uchwyt)
    p = uchwyt.getPosition()
    KOLIZJE.append((p[0], p[2], r * skurcz + PROMIEN_GRACZA, gora))

def warianty(sciezka, nazwy_grup):
    # Paczki Poly Haven mają kilka wariantów obok siebie (fern_02_a, _b...). Web rozdziela je na osobne modele;
    # tu każdy wariant to osobno wczytana paczka z ukrytymi pozostałymi węzłami (getChild), wyśrodkowana na spodzie.
    wynik = []
    for grupa in nazwy_grup:
        m = wczytaj(sciezka)
        if m is None:
            return wynik
        try:
            for n in m.getNodeNames():
                if n and n not in grupa and any(n.startswith(pref) for pref in ('fern', 'anthurium', 'calathea', 'pachira', 'namaqualand', 'dry_branches')):
                    if any(n in g for g in nazwy_grup):
                        m.getChild(n).visible(viz.OFF)
            u = dopasuj(m, 0, podstawa=True)
            u.visible(viz.OFF)
            wynik.append(u)
        except Exception as exc:
            check(False, 'warianty %s: %s' % (sciezka, exc))
            return wynik
    return wynik

# ----- Palmy (te same miejsca co w przeglądarce, ziarno 11) -----
PALMY_MODELE = ['01_prosta', '02_wygieta', '03_podwojna', '04_podwojna_wygieta', '05_potrojna', '06_v2', '07_lowpoly']
BOH = W(-19.5, -22.5)                       # skrzynia z ekranu tytułowego
ROZBITEK = W(-26.5, -8.5)
OBOZ = W(13, 13)
PALMY = []

def los_ziarno(s):
    stan_los = [s]
    def los():
        stan_los[0] = (stan_los[0] * 16807) % 2147483647
        return stan_los[0] / 2147483647.0
    return los

def posadz_palmy():
    los = los_ziarno(11)
    zajete = [(f['x'], f['z'], 3.5) for f in ZNALEZISKA] + [(START[0], START[1], 4)] + [(x, z, 2.5) for x, z in PLAZA]
    zajete += [W(-7, 26) + (4,), ROZBITEK + (5,), OBOZ + (5.5,)]
    miejsca = []
    def wolne(x, z):
        return (not any(math.hypot(zx - x, zz - z) < r for zx, zz, r in zajete)
                and not any(math.hypot(m[0] - x, m[1] - z) < 3.2 for m in miejsca))
    def dodaj(x, z):
        miejsca.append((x, z, 5 + los() ** 1.4 * 5.5, los() * math.pi * 2, los() * 6, int(los() * len(PALMY_MODELE))))
    for i in range(40):
        if len(miejsca) >= 26:
            break
        a, d = los() * 2 * math.pi, R_WYSPY * (.18 + .62 * math.sqrt(los()))
        x, z = W(math.cos(a) * d, math.sin(a) * d)
        if wolne(x, z):
            dodaj(x, z)
    n = 0
    for i in range(60):
        if n >= 10:
            break
        a, d = los() * 2 * math.pi, R_WYSPY * .38 * math.sqrt(los())
        x, z = W(math.cos(a) * d, math.sin(a) * d)
        if wolne(x, z):
            dodaj(x, z)
            n += 1
    wzory = {}
    for x, z, h, kat, faza, w in miejsca:
        nazwa = PALMY_MODELE[w]
        if nazwa not in wzory:
            wzory[nazwa] = wczytaj(os.path.join('palmy', nazwa + '.glb'))
            if wzory[nazwa] is not None:
                wzory[nazwa].visible(viz.OFF)
        wzor = wzory[nazwa]
        if wzor is None:
            continue
        p = wzor.clone()
        MODELE_GLB.append(p)
        p.visible(viz.ON)
        p.setScale([h / 6.0] * 3)
        y = wysokosc(x, z) - .1
        p.setPosition([x, y, z])
        p.setEuler([yaw_web(kat), 0, 0])
        PALMY.append({'n': p, 'faza': faza, 'yaw': yaw_web(kat)})
        KOLIZJE.append((x, z, .32 + PROMIEN_GRACZA, None))
    log('Palmy:', len(PALMY))
    check(any(w is not None for w in wzory.values()), 'wczytany co najmniej jeden model palmy (%d z %d)' % (len([w for w in wzory.values() if w is not None]), len(wzory)))

ladowanie('palmy')
posadz_palmy()

# ----- Otoczenie: statki, pomost, szczątki, obóz, skały, rośliny (Poly Haven, CC0) -----
ladowanie('otoczenie')
O = 'otoczenie'
STATEK = {'x': -48, 'z': -62}
statek = statek2 = None

def zbuduj_otoczenie():
    global statek, statek2
    st = wczytaj(os.path.join(O, 'ship_pinnace.glb'))
    check(st is not None, 'statek wczytany')
    if st is not None:
        statek = dopasuj(st, 0, podstawa=True)
        sx, sz = W(STATEK['x'], STATEK['z'])
        kat = math.atan2(-STATEK['x'], -STATEK['z']) + math.pi / 2          # burtą do wyspy (web)
        statek.setPosition([sx, -2.6, sz])
        statek.setEuler([yaw_web(kat), 0, 0])
        statek.yaw = yaw_web(kat)
    hol = wczytaj(os.path.join(O, 'dutch_ship_medium.glb'))
    if hol is not None:
        statek2 = dopasuj(hol, 0, podstawa=True)
        x, z = W(170, -250)
        statek2.setPosition([x, -2.2, z])
        statek2.setEuler([yaw_web(.9), 0, 0])
        statek2.yaw = yaw_web(.9)
    # Pomost w stronę statku; pokład modelu na ok. 2,65 m (deski), u nas 0,8 m nad wodą.
    pom = wczytaj(os.path.join(O, 'modular_wooden_pier.glb'))
    if pom is not None:
        g = viz.addGroup()
        pom.setParent(g)
        b = pom.getBoundingBox(viz.ABS_GLOBAL)
        pom.setPosition([-(b.xmin + b.xmax) / 2, .8 - 2.65, -b.zmax])          # lokalne -z (w Vizardzie) w morze
        kat_pom = math.atan2(STATEK['z'], STATEK['x']) + .28
        d0 = R_WYSPY * .86
        x, z = W(math.cos(kat_pom) * d0, math.sin(kat_pom) * d0)
        g.setPosition([x, 0, z])
        g.setEuler([yaw_web(math.atan2(math.cos(kat_pom), math.sin(kat_pom))), 0, 0])
        lat = wczytaj(os.path.join(O, 'wooden_lantern_01.glb'))
        if lat is not None:
            lat.setParent(g)
            lat.setPosition([.9, .8, -1.2])
    R = ROZBITEK
    arm = wczytaj(os.path.join(O, 'cannon_01.glb'))
    if arm is not None:
        u = postaw(dopasuj(arm, 2.4, podstawa=True), R[0], R[1], zanurz=.35, obrot=.9, pochyl=(.08, -.12))
        dodaj_kolizje(u)
    bec = wczytaj(os.path.join(O, 'wooden_barrels_01.glb'))
    if bec is not None:
        x, z = R[0] + 2.6, R[1] - 2.2
        dodaj_kolizje(postaw(dopasuj(bec, 0, podstawa=True), x, z, zanurz=.05, obrot=-.6))
    skr = wczytaj(os.path.join(O, 'wooden_crate_01.glb'))
    if skr is not None:
        x, z = R[0] - .6, R[1] + 2.8
        dodaj_kolizje(postaw(dopasuj(skr, 0, podstawa=True), x, z, zanurz=.12, obrot=.4, pochyl=(0, .18), skala=1.2))

def brzeg(kat):
    for i in range(400):
        d = R_WYSPY * .6 + i * .25
        if d >= R_WYSPY * 1.4:
            break
        if wysokosc(math.cos(kat) * d, math.sin(kat) * d) < .25:
            return d
    return R_WYSPY

def zbuduj_dodatki():
    los = random.Random().random                          # co uruchomienie inny układ (jak w web)
    zajete = [(f['x'], f['z'], 3) for f in ZNALEZISKA] + [(START[0], START[1], 3)] + [(x, z, 1.6) for x, z in PLAZA]
    zajete += [BOH + (3.5,), ROZBITEK + (4.5,), OBOZ + (4,)]
    def wolne(x, z, r=0.0):
        return (not any(math.hypot(zx - x, zz - z) < zr + r for zx, zz, zr in zajete)
                and not any(math.hypot(p['n'].getPosition()[0] - x, p['n'].getPosition()[2] - z) < 1 + r for p in PALMY))
    def wzor(nazwa, rozmiar=0):
        m = wczytaj(os.path.join(O, nazwa + '.glb'))
        if m is None:
            return None
        u = dopasuj(m, rozmiar, podstawa=True)
        u.visible(viz.OFF)
        return u
    def klon(u):
        k = u.clone()
        k.visible(viz.ON)
        return k
    rafa = wzor('coast_rocks_01', 34)
    if rafa:
        x, z = W(58, 30)
        postaw(klon(rafa), x, z, zanurz=1.2, obrot=2.2)
    skala = wzor('coast_rocks_05')
    if skala:
        for i in range(7):
            a = los() * 6.28
            d = brzeg(a) - .5 - los() * 1.5
            x, z = math.cos(a) * d, math.sin(a) * d
            if wolne(x, z, 2.5):
                dodaj_kolizje(postaw(klon(skala), x, z, zanurz=.35, obrot=los() * 6.28, skala=.7 + los() * .9))
    piaskowe = wzor('sand_rocks_small_01')
    if piaskowe:
        for i in range(6):
            a, d = los() * 6.28, R_WYSPY * (.35 + los() * .45)
            x, z = math.cos(a) * d, math.sin(a) * d
            if wolne(x, z, 2.5):
                dodaj_kolizje(postaw(klon(piaskowe), x, z, zanurz=.15, obrot=los() * 6.28, skala=.5 + los() * .5))
    for nazwa, n, a0, b0 in (('rock_07', 14, .5, 1.2), ('rock_09', 12, .3, .8)):
        m = wzor(nazwa, 1.0)
        if not m:
            continue
        for i in range(n):
            k, d = los() * 6.28, R_WYSPY * (.1 + .8 * math.sqrt(los()))
            x, z = math.cos(k) * d, math.sin(k) * d
            if wolne(x, z, .5):
                dodaj_kolizje(postaw(klon(m), x, z, zanurz=.05, obrot=los() * 6.28, skala=a0 + los() * (b0 - a0),
                                     pochyl=((los() - .5) * .4, (los() - .5) * .4)))
    kamyki = warianty(os.path.join(O, 'namaqualand_stones_01.glb'), [['namaqualand_stones_01_' + c] for c in 'abcde'])
    for k in range(10 if kamyki else 0):
        a, d = los() * 6.28, R_WYSPY * (.1 + .78 * math.sqrt(los()))
        cx, cz = math.cos(a) * d, math.sin(a) * d
        for i in range(3 + int(los() * 5)):
            x, z = cx + (los() - .5) * 1.6, cz + (los() - .5) * 1.6
            if wolne(x, z):
                postaw(klon(random.choice(kamyki)), x, z, zanurz=.02, obrot=los() * 6.28, skala=2 + los() * 2.5)
    ox, oz = OBOZ
    wiadro = wzor('wooden_bucket_01')
    if wiadro:
        dodaj_kolizje(postaw(klon(wiadro), ox + 1.4, oz + .7, zanurz=.02, obrot=1.1))
    pien = wzor('dead_tree_trunk')
    if pien:
        dodaj_kolizje(postaw(klon(pien), ox - .3, oz - 1.9, zanurz=.1, obrot=.25))
        a = .6
        d = brzeg(a) - 2.5
        x, z = W(math.cos(a) * d, math.sin(a) * d)
        dodaj_kolizje(postaw(klon(pien), x, z, zanurz=.12, obrot=1.9, skala=1.3))
    galezie = warianty(os.path.join(O, 'dry_branches_medium_01.glb'), [['dry_branches_medium_01_' + c] for c in 'abc'])
    for i in range(3 if galezie else 0):
        postaw(klon(galezie[i % len(galezie)]), ox - 1.6 + i * .25, oz + 1.1 - i * .15, zanurz=.02, obrot=los() * 6.28, skala=1.2)
    # Rośliny: kępy u stóp palm i rozsiane po środku wyspy (web: zbudujOtoczenie).
    rosliny = []
    for plik, grupy, a0, b0 in (
            ('fern_02', [['fern_02_' + c] for c in 'abcd'], 1.1, 1.7),
            ('anthurium_botany_01', [['anthurium_botany_01_a'], ['anthurium_botany_01_b'], ['anthurium_botany_01_c'],
                                     ['anthurium_botany_04_d'], ['anthurium_botany_05_e'], ['anthurium_botany_06_f']], 1.6, 2.4),
            ('calathea_orbifolia_01', [['calathea_orbifolia_01_' + c] for c in 'abcde'], 1.5, 2.2),
            ('pachira_aquatica_01', [['pachira_aquatica_01_bark_' + c, 'pachira_aquatica_01_leaves_' + c] for c in 'abcd'], .9, 1.4)):
        w = warianty(os.path.join(O, plik + '.glb'), grupy)
        if w:
            rosliny.append((w, a0, b0))
    if not rosliny:
        return
    def wolne_r(x, z):
        return (not any(math.hypot(f['x'] - x, f['z'] - z) < 3.2 for f in ZNALEZISKA) and math.hypot(x - START[0], z - START[1]) > 3
                and not any(math.hypot(px - x, pz - z) < 1.6 for px, pz in PLAZA)
                and math.hypot(x - BOH[0], z - BOH[1]) > 3.5 and math.hypot(x - ROZBITEK[0], z - ROZBITEK[1]) > 4.5
                and wysokosc(x, z) > .5 and not w_kadrze_menu(x, z))
    def posadz(x, z, tylko_niskie):
        if not wolne_r(x, z):
            return
        w, a0, b0 = rosliny[int(los() * (min(3, len(rosliny)) if tylko_niskie else len(rosliny)))]
        postaw(klon(random.choice(w)), x, z, zanurz=.03, obrot=los() * 6.28, skala=(a0 + los() * (b0 - a0)) * (.65 + los() * .7),
               pochyl=((los() - .5) * .24, (los() - .5) * .24))
    for p in PALMY:
        px, _, pz = p['n'].getPosition()
        for i in range(int(los() * 6)):
            a, d = los() * 6.28, .8 + los() * 2
            posadz(px + math.cos(a) * d, pz + math.sin(a) * d, True)
    for k in range(14):
        a, d = los() * 6.28, R_WYSPY * (.12 + .72 * math.sqrt(los()))
        cx, cz = math.cos(a) * d, math.sin(a) * d
        for i in range(2 + int(los() * 6)):
            b, r = los() * 6.28, .4 + los() * 2.2
            posadz(cx + math.cos(b) * r, cz + math.sin(b) * r, False)
    for i in range(30):
        a, d = los() * 6.28, R_WYSPY * (.08 + .8 * math.sqrt(los()))
        posadz(math.cos(a) * d, math.sin(a) * d, False)

# Kadry tytułu i menu (ujęcia Stevena z 16.12 z wolnej kamery w web), przeliczone na osie Vizarda.
def P(p):
    return [p[0], p[1], -p[2]]
KAMERY = {'tytul': {'p': P([4.06, 2.42, 11.27]), 'l': P([2.22, .28, 7.14]), 'fov': 70},
          'menu': {'p': P([-11.91, 2.68, -16.55]), 'l': P([-15, 2.66, -20.48]), 'fov': 70}}

def w_kadrze_menu(x, z):
    # Krzak nie może wyrosnąć przed kamerą menu ani przy niej (zasłaniał skrzynię i tekst menu).
    m = KAMERY['menu']
    kx, kz, cx, cz = m['p'][0], m['p'][2], m['l'][0], m['l'][2]
    dx, dz = x - kx, z - kz
    d = math.hypot(dx, dz)
    if d < 2.5:
        return True
    kat = math.atan2(cx - kx, cz - kz) - math.atan2(dx, dz)
    return d < 7.7 and abs(math.atan2(math.sin(kat), math.cos(kat))) < .9

zbuduj_otoczenie()
ladowanie('dodatki i rośliny')
proba('dodatki i rośliny', zbuduj_dodatki)
log('Przeszkód z kolizją:', len(KOLIZJE))

# ----- Skrzynia z ekranu tytułowego: uchylone wieko, złota poświata pulsuje -----
bohater = None
def zbuduj_bohatera():
    global bohater
    m = wczytaj(os.path.join('treasure_chest', 'treasure_chest_1k.gltf'))
    if m is None:
        return
    wieko = proba('wieko skrzyni (getChild)', m.getChild, 'treasure_chest_lid')
    u = dopasuj(m, 1.0, podstawa=True)
    by = wysokosc(*BOH)
    boh_kat = math.atan2(-(-19.5), -(-22.5))                      # web: kierunek od skrzyni w głąb wyspy
    u.setPosition([BOH[0], by - .06, BOH[1]])
    u.setEuler([yaw_web(boh_kat + .5), math.degrees(.06), math.degrees(.05)])
    aura = viz.addTexQuad()
    if TEX['blysk']:
        aura.texture(TEX['blysk'])
    aura.setPosition([BOH[0], by + .55, BOH[1]])
    aura.setScale([1.4, 1.4, 1])
    aura.billboard(viz.BILLBOARD_VIEW)
    aura.color([1, .82, .45])
    aura.disable(viz.LIGHTING)
    proba('aura skrzyni bez zapisu głębi', aura.disable, viz.DEPTH_WRITE)
    bohater = {'u': u, 'aura': aura, 'wieko': wieko}

zbuduj_bohatera()
check(bohater is not None, 'skrzynia z ekranu tytułowego wczytana')

def bohater_widoczny(v):
    if bohater:
        bohater['u'].visible(viz.ON if v else viz.OFF)
        bohater['aura'].visible(viz.ON if v else viz.OFF)

# =================== Znaleziska, kopce, błyski ===================
ladowanie('sprawdzanie plików z assets/wyspa')
for _sciezka in [os.path.join('fancy_picture_frame_02', 'fancy_picture_frame_02_1k.gltf'), 'waza.glb', 'stanczyk.glb', 'godlo.glb',
                 os.path.join('obrazy', 'dziewiata_fala.jpg'), os.path.join('obrazy', 'stanczyk.jpg')]:
    check(os.path.exists(os.path.join(A, _sciezka)), 'plik ' + _sciezka)

OBRAZY = {'obraz': tekstura(os.path.join(A, 'obrazy', 'dziewiata_fala.jpg')),
          'stanczyk': tekstura(os.path.join(A, 'obrazy', 'stanczyk.jpg'))}

def zbuduj_znalezisko(f):
    t = f['typ']
    u = None
    if t == 'obraz':
        rama = wczytaj(os.path.join('fancy_picture_frame_02', 'fancy_picture_frame_02_1k.gltf'))
        if rama is not None:
            u = dopasuj(rama, 1.5)
            box = u.getBoundingBox(viz.ABS_GLOBAL)
            plotno = vizshape.addQuad(size=[box.width * .62, box.height * .72])
            plotno.setParent(u)
            plotno.setPosition([0, 0, -box.depth * .12])
            if OBRAZY['obraz']:
                plotno.texture(OBRAZY['obraz'])
            plotno.disable(viz.LIGHTING)
            plotno.disable(viz.CULL_FACE)
    elif t == 'waza':
        m = wczytaj('waza.glb')
        u = dopasuj(m, .7) if m else None
    elif t == 'stanczyk':
        m = wczytaj('stanczyk.glb')
        u = dopasuj(m, 1.5, -90) if m else None      # model ma obraz zwrócony w bok
    elif t == 'godlo':
        m = wczytaj('godlo.glb')
        u = dopasuj(m, 1.0, 90) if m else None       # skan ma przód w bok
    check(u is not None, 'znalezisko %d (%s) ma model; inaczej zastępcze pudełko' % (f['id'], t))
    if u is None:
        u = viz.addGroup()
        zast = vizshape.addBox(size=[.8, .5, .6])
        zast.setParent(u)
        zast.color([.69, .5, .25])
    return u

def zakop(f):
    # Przedmiot leży w piasku pod kopcem, wystaje tylko róg. Pozy jak w przeglądarce.
    u = f['uchwyt']
    u.setParent(viz.WORLD)
    y0 = wysokosc(f['x'], f['z'])
    poza = {'obraz': [30, 70, 0], 'stanczyk': [30, 70, 0], 'waza': [40, 0, 80], 'godlo': [-35, -78, 5]}[f['typ']]
    f['y_zakop'] = y0 - (.25 if f['plaski'] else .2)
    u.setPosition([f['x'], f['y_zakop'], f['z']])
    u.setEuler(poza)
    u.setScale([1, 1, 1])
    f['kopiec_s'].setScale([1, 1, 1])
    f['kopiec'].visible(viz.ON)
    f['blysk'].setPosition([f['x'], y0 + KOPIEC_H + .6, f['z']])    # nad szczytem: kwadrat poświaty nie wchodzi w kopiec
    f['blysk'].visible(viz.ON)
    f.update(stan='zakopany', postep=0.0, odkryty=False, sekret_znany=False, przeczytany=False, ponownie=False, miejsce=None, anim=None)

KOPIEC_R, KOPIEC_H = 1.5, .38

def zbuduj_kopiec(f):
    # Wzgórek z piasku jak teren: ta sama tekstura w tej samej skali (UV ze współrzędnych świata), ten sam kolor
    # i oświetlenie. Brzeg schodzi 5 cm pod piasek, więc nie ma krawędzi. Grupa zewnętrzna jest pochylona
    # jak teren pod kopcem, wewnętrzna spłaszcza się przy kopaniu (setScale na y).
    x0, z0 = f['x'], f['z']
    y0 = wysokosc(x0, z0)
    zew = viz.addGroup()
    wew = viz.addGroup(parent=zew)
    PIER, SEG = 14, 40
    def v(i, j):
        r = KOPIEC_R * i / PIER
        a = 2 * math.pi * j / SEG
        dx, dz = r * math.sin(a), r * math.cos(a)
        y = KOPIEC_H * (.5 + .5 * math.cos(math.pi * r / KOPIEC_R)) - .05 * smooth(.7 * KOPIEC_R, KOPIEC_R, r)
        d = -KOPIEC_H * .5 * math.pi / KOPIEC_R * math.sin(math.pi * r / KOPIEC_R)
        n = (-d * math.sin(a), 1.0, -d * math.cos(a))
        dl = math.sqrt(sum(c * c for c in n))
        return (dx, y, dz), tuple(c / dl for c in n), ((x0 + dx) / 3.0, (z0 + dz) / 3.0), kolor_piasku(y0 + y)
    viz.startLayer(viz.TRIANGLES)
    for i in range(PIER):
        for j in range(SEG):
            a, b, c, d = v(i, j), v(i + 1, j), v(i + 1, j + 1), v(i, j + 1)
            for w in ((a, b, c, a, c, d) if i else (a, b, c)):
                viz.vertexColor(*w[3])
                viz.normal(*w[1])
                viz.texCoord(*w[2])
                viz.vertex(*w[0])
    k = viz.endLayer()
    k.disable(viz.CULL_FACE)
    if PIASEK:
        k.texture(PIASEK)
    k.setParent(wew)
    zew.setPosition([x0, y0, z0])
    t = vizmat.Transform()
    proba('pochylenie kopca (makeVecRotVec)', lambda: t.makeVecRotVec([0, 1, 0], list(normalna_terenu(x0, z0))))
    proba('pochylenie kopca (setQuat)', zew.setQuat, list(t.getQuat()))
    f['kopiec'], f['kopiec_s'] = zew, wew

ladowanie('znaleziska i kopce')
for f in ZNALEZISKA:
    f['uchwyt'] = zbuduj_znalezisko(f)
    zbuduj_kopiec(f)
    b = viz.addTexQuad()
    if TEX['blysk']:
        b.texture(TEX['blysk'])
    b.billboard(viz.BILLBOARD_VIEW)
    b.disable(viz.LIGHTING)
    proba('błysk bez zapisu głębi', b.disable, viz.DEPTH_WRITE)
    f['blysk'] = b
    zakop(f)
    log('Zakopany %d (%s) w x=%.1f z=%.1f' % (f['id'], f['typ'], f['x'], f['z']))

# Uchwyt trzymanego przedmiotu jedzie razem z widokiem (w VR z głową).
trzymak = viz.addGroup()
viz.link(viz.MainView, trzymak)

# ----- Piasek w powietrzu, poświata odkrycia, ślady stóp -----
ZIARNA = []
for _i in range(90):
    _z = vizshape.addBox(size=[.035, .035, .035])
    _z.color([.89, .81, .64])
    _z.visible(viz.OFF)
    ZIARNA.append({'n': _z, 'p': [0, 0, 0], 'v': [0, 0, 0], 'zycie': 0.0})
_zi = [0]

def sypnij(pkt, ile, kier):
    for _ in range(ile):
        c = ZIARNA[_zi[0] % len(ZIARNA)]
        _zi[0] += 1
        a = random.random() * math.pi * 2
        c['p'] = list(pkt)
        c['v'] = [math.cos(a) * (.6 + random.random()) + kier[0] * 1.2, 1.6 + random.random() * 1.8, math.sin(a) * (.6 + random.random()) + kier[2] * 1.2]
        c['zycie'] = 2.2
        c['n'].visible(viz.ON)

def czastki_klatka(dt):
    for c in ZIARNA:
        if c['zycie'] <= 0:
            continue
        c['zycie'] -= dt
        p, v = c['p'], c['v']
        ziemia = wysokosc(p[0], p[2])
        if p[1] > ziemia + .01:
            v[1] -= 9.8 * dt
            for i in range(3):
                v[i] *= .995
                p[i] += v[i] * dt
        else:
            p[1] = ziemia + .01
            c['v'] = [0, 0, 0]
        c['n'].setPosition(p)
        s = max(.01, min(1.0, c['zycie'] / .6))
        c['n'].setScale([s, s, s])
        if c['zycie'] <= 0:
            c['n'].visible(viz.OFF)

AURY = []
def odkrycie_efekt(f):
    srodek = f['uchwyt'].getBoundingBox(viz.ABS_GLOBAL).center
    blask = viz.addTexQuad()
    if TEX['blysk']:
        blask.texture(TEX['blysk'])
    blask.billboard(viz.BILLBOARD_VIEW)
    blask.color([1, .82, .48])
    blask.disable(viz.LIGHTING)
    proba('poświata bez zapisu głębi', blask.disable, viz.DEPTH_WRITE)
    blask.setPosition(srodek)
    iskry = []
    for i in range(24):
        s = viz.addTexQuad()
        if TEX['blysk']:
            s.texture(TEX['blysk'])
        s.billboard(viz.BILLBOARD_VIEW)
        s.color([1, .89, .63])
        s.disable(viz.LIGHTING)
        a, r = random.random() * math.pi * 2, random.random() * .8
        s.setPosition([srodek[0] + math.cos(a) * r, srodek[1] + random.random() * .3, srodek[2] + math.sin(a) * r])
        s.setScale([.09, .09, 1])
        iskry.append((s, .3 + random.random() * .9))
    AURY.append({'blask': blask, 'iskry': iskry, 't': 0.0})

def aury_klatka(dt):
    for a in AURY[:]:
        a['t'] += dt
        k = a['t'] / 3.2
        s = .6 + 3.2 * math.sin(min(1.0, k) * math.pi / 2)
        a['blask'].setScale([s, s, 1])
        a['blask'].alpha(max(0.0, 1 - k) ** 1.5)
        for s_, v in a['iskry']:
            p = s_.getPosition()
            s_.setPosition([p[0], p[1] + v * dt, p[2]])
            s_.alpha(max(0.0, 1 - k))
        if k >= 1:
            a['blask'].remove()
            for s_, _ in a['iskry']:
                s_.remove()
            AURY.remove(a)

SLADY = []
_stopa = [1]
def dodaj_slad(gracz_yaw):
    # Przy każdym kroku ciemniejszy owal w piasku, na zmianę lewa i prawa stopa; bledną po ok. 40 s, najwyżej 70.
    _stopa[0] = -_stopa[0]
    bok = .14 * _stopa[0]
    r = math.radians(gracz_yaw)
    x, z = gracz['x'] + math.cos(r) * bok, gracz['z'] - math.sin(r) * bok
    y = wysokosc(x, z)
    if y < .12:
        return
    if len(SLADY) >= 70:
        s0 = SLADY.pop(0)
        s0['n'].remove()
    q = viz.addTexQuad()
    if TEX['slad']:
        q.texture(TEX['slad'])
    q.color([.23, .16, .1])
    q.alpha(.3)
    q.setScale([.2, .52, 1])
    q.setPosition([x, y + .015, z])
    q.setEuler([gracz_yaw, 90, 0])
    proba('ślad bez zapisu głębi', q.disable, viz.DEPTH_WRITE)
    SLADY.append({'n': q, 't': time.monotonic()})

def slady_klatka():
    teraz = time.monotonic()
    for s in SLADY[:]:
        w = (teraz - s['t']) / 40.0
        if w >= 1:
            s['n'].remove()
            SLADY.remove(s)
        else:
            s['n'].alpha(.3 * (1 - w * w))

# =================== Interfejs na monitorze (viz.ORTHO, piksele) ===================
# Odpowiedniki elementów HTML/CSS z web/index.html. Pozycje liczone jak w CSS: (0, 0) w lewym górnym rogu okna,
# y w dół; przeliczenie na viz.ORTHO (początek w lewym dolnym rogu) robią funkcje prostokat() i pozycja().
ladowanie('interfejs')
FONTY_WIN = os.path.join(os.environ.get('WINDIR', r'C:\Windows'), 'Fonts')
FONTY_WLASNE = os.path.join(KATALOG, 'assets', 'fonty')

def font(*kandydaci):
    # Kroje z web (Google Fonts, OFL) wczytujemy z assets/fonty, jeśli tam są; inaczej najbliższy krój Windows.
    for k in kandydaci:
        if os.path.exists(os.path.join(FONTY_WLASNE, k)):
            return os.path.join(FONTY_WLASNE, k)
        if os.path.exists(os.path.join(FONTY_WIN, k)):
            return k
    return 'arial.ttf'

F_UI = font('RobotoCondensed-SemiBold.ttf', 'RobotoCondensed-Regular.ttf', 'bahnschrift.ttf', 'arialn.ttf', 'arial.ttf')
F_UI_B = font('RobotoCondensed-Bold.ttf', 'bahnschrift.ttf', 'arialnb.ttf', 'arialbd.ttf')
F_LOGO = font('PirataOne-Regular.ttf', 'georgiab.ttf', 'arialbd.ttf')
F_SERIF = font('Fraunces-SemiBold.ttf', 'Fraunces.ttf', 'georgia.ttf')
F_SERIF_I = font('Fraunces-Italic.ttf', 'georgiai.ttf', 'georgia.ttf')
F_KALIGR = font('GreatVibes-Regular.ttf', 'segoesc.ttf', 'georgiai.ttf')
F_ODRECZ = font('Caveat-SemiBold.ttf', 'Caveat-Regular.ttf', 'segoepr.ttf', 'Inkfree.ttf', 'georgiai.ttf')
F_GARAM = font('CormorantGaramond-SemiBoldItalic.ttf', 'georgiai.ttf')
log('Kroje:', [os.path.basename(x) for x in (F_UI, F_UI_B, F_LOGO, F_SERIF, F_SERIF_I, F_KALIGR, F_ODRECZ, F_GARAM)])

def hex_kol(h):
    h = h.lstrip('#')
    return [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]

INK, DIM, ACC = hex_kol('fbf7ee'), hex_kol('cfe0e2'), hex_kol('ffc857')
KREM = hex_kol('f3e6c8')
TUSZ = hex_kol('2b1d0e')

class Ekran:
    def __init__(self):
        self.w, self.h = 1280, 720
    def odswiez(self):
        try:
            w, h = viz.window.getSize()
            if w > 0 and h > 0 and (w, h) != (self.w, self.h):
                self.w, self.h = int(w), int(h)
                return True
        except Exception:
            pass
        return False
    def vw(self, p):
        return self.w * p / 100.0
    def vh(self, p):
        return self.h * p / 100.0

ekran = Ekran()
ekran.odswiez()

def clamp(a, v, b):
    return max(a, min(v, b))

def ustaw_alfe(el, a):
    # Przezroczystość elementu interfejsu. Po alpha() kolejność rysowania ustawiamy jeszcze raz (bin przezroczysty),
    # żeby półprzezroczyste warstwy nie pomieszały się między sobą (menu nad grą, kartka nad HUD-em).
    v = max(0.0, min(1.0, a * el.alfa_baz))
    if v == el.ost_alfa:
        return
    widoczny = v > .003
    if el.ost_alfa is None or (el.ost_alfa > .003) != widoczny:
        el.n.visible(viz.ON if widoczny else viz.OFF)
    el.ost_alfa = v
    if widoczny:
        el.n.alpha(v)
        proba('kolejność rysowania', el.n.drawOrder, el.rzad, bin=viz.BIN_TRANSPARENT)

class Kwadrat:
    # Prostokąt w pikselach (texquad na viz.ORTHO): tło, gradient, ikona, pasek.
    def __init__(self, tex=None, kolor=(1, 1, 1), alfa=1.0, rzad=0, rodzic=None):
        self.n = viz.addTexQuad(parent=rodzic or viz.ORTHO)
        if tex is not None:
            self.n.texture(tex)
        self.n.color(list(kolor))
        self.n.disable(viz.LIGHTING)
        proba('ORTHO bez testu głębi', self.n.disable, viz.DEPTH_TEST)
        self.rzad = rzad
        self.ost_alfa = None
        self.alfa_baz = alfa
        self.alfa(1.0)
        self.xywh = (0, 0, 0, 0)
    def alfa(self, a):
        ustaw_alfe(self, a)
    def prostokat(self, x, y, w, h, obrot=0.0):
        self.xywh = (x, y, w, h)
        self.n.setPosition([x + w / 2.0, ekran.h - (y + h / 2.0), 0])
        self.n.setScale([max(w, .01), max(h, .01), 1])
        if obrot:
            self.n.setEuler([0, 0, obrot])
    def kolor(self, k):
        self.n.color(list(k))
    def trafiony(self, mx, my):
        x, y, w, h = self.xywh
        return x <= mx <= x + w and y <= my <= y + h

class Tekst:
    # Tekst w pikselach. wyr: 'lg' (lewy górny), 'sg' (środek góra), 'pg', 'ld', 'sd', 'pd', 'ls', 'ss', 'ps'.
    WYR = {'lg': 'ALIGN_LEFT_TOP', 'sg': 'ALIGN_CENTER_TOP', 'pg': 'ALIGN_RIGHT_TOP', 'ld': 'ALIGN_LEFT_BOTTOM',
           'sd': 'ALIGN_CENTER_BOTTOM', 'pd': 'ALIGN_RIGHT_BOTTOM', 'ls': 'ALIGN_LEFT_CENTER', 'ss': 'ALIGN_CENTER_CENTER',
           'ps': 'ALIGN_RIGHT_CENTER'}
    def __init__(self, czcionka, px, kolor, wyr='lg', rzad=10, cien=False, rodzic=None):
        self.n = viz.addText('', parent=rodzic or viz.ORTHO)
        self.n.font(czcionka)
        self.px = px
        self.n.fontSize(px)
        self.n.color(list(kolor))
        self.n.alignment(getattr(viz, self.WYR[wyr]))
        proba('ORTHO bez testu głębi (tekst)', self.n.disable, viz.DEPTH_TEST)
        self.rzad = rzad
        self.ost_alfa = None
        if cien:
            self.n.setBackdrop(viz.BACKDROP_RIGHT_BOTTOM)
            self.n.setBackdropColor([0, 0, 0])
        self.czcionka = czcionka
        self.wiadomosc = None
        self.alfa_baz = 1.0
    def tekst(self, t):
        if t != self.wiadomosc:
            self.wiadomosc = t
            self.n.message(t)
    def rozmiar(self, px):
        if px != self.px:
            self.px = px
            self.n.fontSize(px)
    def pozycja(self, x, y):
        self.n.setPosition([x, ekran.h - y, 0])
    def alfa(self, a):
        ustaw_alfe(self, a)
    def kolor(self, k):
        self.n.color(list(k))
    def szer(self):
        try:
            b = self.n.getBoundingBox()
            return b.width
        except Exception:
            return len(self.wiadomosc or '') * self.px * .5

_miarka = {}
def szerokosc(czcionka, px, t):
    # Szerokość tekstu w pikselach (do łamania wierszy i klawiszy w tekście); wynik zapamiętany.
    klucz = (czcionka, px, t)
    if klucz in _miarka:
        return _miarka[klucz]
    m = _miarka.get(('_wezel', czcionka, px))
    if m is None:
        # Węzeł do mierzenia zostaje widoczny (ukryty mógłby mieć pustą ramkę), ale jest przezroczysty i poza oknem.
        m = Tekst(czcionka, px, (1, 1, 1))
        m.alfa(1.0)
        m.n.alpha(0.0)
        m.n.setPosition([-5000, -5000, 0])
        _miarka[('_wezel', czcionka, px)] = m
    m.tekst(t if t.strip() else 'x')
    w = m.szer() if t.strip() else m.szer() * len(t)
    if w <= 0:
        w = len(t) * px * .5            # zapas, gdyby Vizard nie podał ramki tekstu
    _miarka[klucz] = w
    return w

def zlam(czcionka, px, tekst, max_w):
    # Łamanie wierszy po słowach według zmierzonej szerokości (CSS: zwykłe zawijanie tekstu).
    wyjscie = []
    for akapit in tekst.split('\n'):
        slowa = akapit.split(' ')
        wiersz = ''
        for s in slowa:
            proba_w = (wiersz + ' ' + s) if wiersz else s
            if wiersz and szerokosc(czcionka, px, proba_w) > max_w:
                wyjscie.append(wiersz)
                wiersz = s
            else:
                wiersz = proba_w
        wyjscie.append(wiersz)
    return wyjscie

class Bogaty:
    # Tekst z klawiszami: [F] rysuje się jak <kbd> w web (jasne tło, ciemna litera). Pula węzłów, wiersze łamane.
    def __init__(self, czcionka, px, kolor, kbd_tlo, kbd_kolor, kbd_px, rzad=12, wysokosc_wiersza=1.45):
        self.f, self.px, self.kol = czcionka, px, kolor
        self.kbd_tlo, self.kbd_kol, self.kbd_px = kbd_tlo, kbd_kolor, kbd_px
        self.rzad, self.lh = rzad, wysokosc_wiersza
        self.teksty, self.klawisze = [], []
        self.alfa_v = 1.0
        self.ostatni = None
        self.wymiar = (0, 0)
    def _tekst(self, i):
        while len(self.teksty) <= i:
            self.teksty.append(Tekst(self.f, self.px, self.kol, 'lg', self.rzad + 1))
        return self.teksty[i]
    def _klawisz(self, i):
        while len(self.klawisze) <= i:
            self.klawisze.append((Kwadrat(None, self.kbd_tlo, 1.0, self.rzad + 1), Tekst(F_UI_B, self.kbd_px, self.kbd_kol, 'ss', self.rzad + 2)))
        return self.klawisze[i]
    def ustaw(self, tekst, x, y, max_w, srodek=False):
        klucz = (tekst, x, y, max_w, srodek, ekran.w, ekran.h)
        if klucz == self.ostatni:
            return self.wymiar
        self.ostatni = klucz
        # tokeny: zwykłe słowa i [klawisze]; łamanie po tokenach
        wiersze, wiersz, szer = [], [], 0.0
        spacja = szerokosc(self.f, self.px, 'a a') - szerokosc(self.f, self.px, 'aa')
        def szer_tok(tok):
            if tok.startswith('[') and tok.endswith(']') and len(tok) > 2:
                return max(self.kbd_px * 1.7, szerokosc(F_UI_B, self.kbd_px, tok[1:-1]) + 12) + 2
            return szerokosc(self.f, self.px, tok)
        for akapit in tekst.split('\n'):
            for slowo in akapit.split(' '):
                if not slowo:
                    continue
                s = szer_tok(slowo)
                if wiersz and szer + spacja + s > max_w:
                    wiersze.append((wiersz, szer))
                    wiersz, szer = [], 0.0
                szer += (spacja if wiersz else 0) + s
                wiersz.append((slowo, s))
            wiersze.append((wiersz, szer))
            wiersz, szer = [], 0.0
        it = ik = 0
        lh = self.px * self.lh
        maxw = 0
        for nr, (toks, w) in enumerate(wiersze):
            maxw = max(maxw, w)
            cx = x + ((max_w - w) / 2 if srodek else 0)
            cy = y + nr * lh
            bufor = []
            def zrzuc(bx):
                nonlocal it
                if bufor:
                    t = self._tekst(it)
                    it += 1
                    t.tekst(' '.join(bufor))
                    t.pozycja(bx, cy + (lh - self.px * 1.18) / 2)
                    t.alfa(self.alfa_v)
            start = cx
            for tok, s in toks:
                if tok.startswith('[') and tok.endswith(']') and len(tok) > 2:
                    if bufor:
                        zrzuc(start)
                        bufor[:] = []
                        cx += spacja
                    q, t = self._klawisz(ik)
                    ik += 1
                    h = self.kbd_px * 1.55
                    q.prostokat(cx + 1, cy + (lh - h) / 2, s - 2, h)
                    q.alfa(self.alfa_v)
                    t.tekst(tok[1:-1])
                    t.pozycja(cx + s / 2, cy + lh / 2)
                    t.alfa(self.alfa_v)
                    cx += s + spacja
                    start = cx
                else:
                    if not bufor:
                        start = cx
                    bufor.append(tok)
                    cx += s + spacja
            zrzuc(start)
        for t in self.teksty[it:]:
            t.alfa(0)
            t.tekst('')
        for q, t in self.klawisze[ik:]:
            q.alfa(0)
            t.alfa(0)
        self.uzyte = (it, ik)
        self.wymiar = (maxw, len(wiersze) * lh)
        return self.wymiar
    def alfa(self, a):
        if a == self.alfa_v:
            return
        self.alfa_v = a
        it, ik = getattr(self, 'uzyte', (0, 0))
        for t in self.teksty[:it]:
            t.alfa(a)
        for q, t in self.klawisze[:ik]:
            q.alfa(a)
            t.alfa(a)

class Plynnie:
    # Wartość, która dąży do celu w zadanym czasie (odpowiednik transition w CSS).
    def __init__(self, v=0.0):
        self.v = self.cel = self.od = v
        self.t = self.czas = 0.0
        self.krzywa = 'liniowo'
        self.opoz = 0.0
    def do(self, cel, czas, krzywa='wyjscie', opoz=0.0):
        if cel == self.cel and self.t < self.czas + self.opoz:
            return
        self.od, self.cel, self.czas, self.t, self.krzywa, self.opoz = self.v, cel, max(czas, 1e-3), 0.0, krzywa, opoz
    def od_razu(self, v):
        self.v = self.cel = self.od = v
        self.t = self.czas = 0.0
    def klatka(self, dt):
        if self.v == self.cel:
            return self.v
        self.t += dt
        k = clamp(0.0, (self.t - self.opoz) / self.czas, 1.0)
        if self.krzywa == 'wyjscie':        # ease (cubic-bezier .25,.1,.25,1) w przybliżeniu
            e = 1 - (1 - k) ** 3
        elif self.krzywa == 'kino':         # cubic-bezier(.6,0,.3,1)
            e = 4 * k ** 3 if k < .5 else 1 - (-2 * k + 2) ** 3 / 2
        else:
            e = k
        self.v = self.od + (self.cel - self.od) * e
        if k >= 1:
            self.v = self.cel
        return self.v

class Przycisk:
    # Pozycja menu (button albo suwak), jak #menu li w web: wjeżdża z lewej, podświetlenie gradientem przy fokusie.
    def __init__(self, etykieta, akcja=None, suwak=None, rzad=40):
        self.etykieta, self.akcja, self.suwak = etykieta, akcja, suwak
        self.pods = Kwadrat(TEX['podswietlenie'], (1, 1, 1), 1.0, rzad)
        self.linia = Kwadrat(None, KREM, .2, rzad)
        self.t = Tekst(F_UI, 22, KREM, 'ls', rzad + 2)
        self.t.tekst(etykieta.upper())
        self.wart = Tekst(F_UI, 22, KREM, 'ps', rzad + 2) if suwak else None
        if suwak:
            self.tor = Kwadrat(None, (1, 1, 1), .25, rzad + 1)
            self.wyp = Kwadrat(None, ACC, 1.0, rzad + 1)
            self.galka = Kwadrat(TEX['blysk'], (1, 1, 1), 1.0, rzad + 2)
        self.h = 82 if suwak else 50
        self.wjazd = Plynnie(0.0)
        self.fokus = Plynnie(0.0)
        self.xywh = (0, 0, 0, 0)
    def uloz(self, x, y, w, pierwszy):
        self.xywh = (x, y, w, self.h)
        self.linia.alfa_baz = .38 if pierwszy else .2
    def rysuj(self, dt, widoczny):
        a = self.wjazd.klatka(dt)
        f = self.fokus.klatka(dt)
        x, y, w, h = self.xywh
        x += -14 * (1 - a)
        self.pods.prostokat(x, y, w, h)
        self.pods.alfa(a * f)
        self.linia.prostokat(x, y + h - 1, w, 1)
        self.linia.alfa(a)
        kol = lerp3([c * .7 + .3 * 0 for c in KREM], hex_kol('fff8e6'), f)
        self.t.kolor(kol)
        self.t.alfa(a * (.7 + .3 * f) / .7 if False else a)
        if self.suwak:
            self.t.pozycja(x + 14, y + 10 + 13)
            self.wart.kolor(kol)
            self.wart.tekst('%d%%' % round(self.suwak[0]() * 100))
            self.wart.pozycja(x + w - 14, y + 10 + 13)
            self.wart.alfa(a)
            v = (self.suwak[0]() - self.suwak[2]) / (self.suwak[3] - self.suwak[2])
            tw = w - 28
            self.tor.prostokat(x + 14, y + 56, tw, 4)
            self.tor.alfa(a)
            self.wyp.prostokat(x + 14, y + 56, tw * v, 4)
            self.wyp.alfa(a)
            self.galka.prostokat(x + 14 + tw * v - 9, y + 49, 18, 18)
            self.galka.alfa(a)
        else:
            self.t.pozycja(x + 14, y + h / 2)
    def trafiony(self, mx, my):
        x, y, w, h = self.xywh
        return x <= mx <= x + w and y <= my <= y + h
    def ukryj(self):
        for n in [self.pods, self.linia, self.t] + ([self.wart, self.tor, self.wyp, self.galka] if self.suwak else []):
            n.alfa(0)

class Lista:
    # Menu główne albo pauza: logo + pozycje, nawigacja strzałkami/W S, Enter, mysz.
    def __init__(self, tytul_logo, pozycje, tlo, logo_px, opoznienie, krok_ms, rzad=40):
        self.tlo = Kwadrat(TEX[tlo], (1, 1, 1), 1.0, rzad - 2)
        self.logo = Tekst(F_LOGO, 64, hex_kol('f6e7c1'), 'ld', rzad + 3, cien=True)
        self.logo.tekst(tytul_logo)
        self.logo_px = logo_px
        self.pozycje = pozycje
        self.wid = Plynnie(0.0)
        self.otwarta = False
        self.fokus = 0
        self.opoz, self.krok = opoznienie, krok_ms
    def otworz(self, fokus=0, czas=1.1):
        self.otwarta = True
        self.wid.do(1.0, czas)
        for i, p in enumerate(self.pozycje):
            p.wjazd.od_razu(0.0)
            p.wjazd.do(1.0, .6, 'wyjscie', opoz=self.opoz + i * self.krok)
        self.ustaw_fokus(fokus, dzwiek=False)
    def zamknij(self, czas=1.1):
        self.otwarta = False
        self.wid.do(0.0, czas)
        for p in self.pozycje:
            p.wjazd.do(0.0, .2)
    def ustaw_fokus(self, i, dzwiek=True):
        i %= len(self.pozycje)
        if i != self.fokus and dzwiek:
            dzw.graj('hover', .35, 'ui')
        self.fokus = i
        for j, p in enumerate(self.pozycje):
            p.fokus.do(1.0 if j == i else 0.0, .25)
    def rysuj(self, dt):
        a = self.wid.klatka(dt)
        self.tlo.prostokat(0, 0, ekran.w, ekran.h)
        self.tlo.alfa(a)
        px = self.logo_px()
        lewo = clamp(24, ekran.vw(8), 140)
        w = min(340, ekran.vw(84))
        wys = sum(p.h for p in self.pozycje)
        logo_h = px * .95 + 26
        gora = (ekran.h - (logo_h + wys)) / 2
        self.logo.rozmiar(px)
        self.logo.pozycja(lewo, gora + px * .95)
        self.logo.alfa(a)
        y = gora + logo_h
        for i, p in enumerate(self.pozycje):
            p.uloz(lewo, y, w, i == 0)
            p.rysuj(dt, a > 0)
            y += p.h
        if a <= .003:
            for p in self.pozycje:
                p.ukryj()
    def mysz(self, mx, my):
        for i, p in enumerate(self.pozycje):
            if p.trafiony(mx, my) and i != self.fokus:
                self.ustaw_fokus(i)
    def klik(self, mx, my):
        for i, p in enumerate(self.pozycje):
            if p.trafiony(mx, my):
                self.ustaw_fokus(i, dzwiek=False)
                if p.suwak:
                    x, y, w, h = p.xywh
                    v = clamp(0.0, (mx - x - 14) / max(1.0, w - 28), 1.0)
                    p.suwak[1](p.suwak[2] + v * (p.suwak[3] - p.suwak[2]))
                    dzw.graj('hover', .35, 'ui')
                elif p.akcja:
                    dzw.graj('klik', .8, 'ui')
                    p.akcja()
                return True
        return False
    def klawisz(self, k):
        p = self.pozycje[self.fokus]
        if k in (viz.KEY_DOWN, 's'):
            self.ustaw_fokus(self.fokus + 1)
        elif k in (viz.KEY_UP, 'w'):
            self.ustaw_fokus(self.fokus - 1)
        elif p.suwak and k in (viz.KEY_LEFT, viz.KEY_RIGHT, 'a', 'd'):
            plus = k in (viz.KEY_RIGHT, 'd')
            p.suwak[1](p.suwak[0]() + (p.suwak[4] if plus else -p.suwak[4]))
            dzw.graj('hover', .35, 'ui')
        elif k in (viz.KEY_RETURN, ' ') and p.akcja:
            dzw.graj('klik', .8, 'ui')
            p.akcja()

def ustaw_glos(v):
    ust['glos'] = clamp(0.0, round(v * 20) / 20.0, 1.0)
    zapisz_ustawienia()

def ustaw_czulosc(v):
    ust['czulosc'] = clamp(.2, round(v * 10) / 10.0, 2.5)
    zapisz_ustawienia()

class PrzyciskWyjscia:
    # „ESC Powrót” w prawym dolnym rogu (Sterowanie, napisy): ikona klawisza i napis wersalikami.
    def __init__(self, rzad):
        self.ikona = Kwadrat(TEX['klawisz'], (1, 1, 1), 1.0, rzad)
        self.esc = Tekst(F_UI_B, 15, (1, 1, 1), 'ss', rzad + 1)
        self.esc.tekst('ESC')
        self.t = Tekst(F_UI_B, 20, (1, 1, 1), 'ls', rzad + 1, cien=True)
        self.t.tekst('POWRÓT')
        self.xywh = (0, 0, 0, 0)
    def rysuj(self, a):
        w = 50 + 10 + self.t.szer() + 20
        x, y = ekran.w - 28 - w, ekran.h - 22 - 44
        self.xywh = (x, y, w, 44)
        self.ikona.prostokat(x + 10, y + 4, 50, 36)
        self.esc.pozycja(x + 35, y + 22.5)
        self.t.pozycja(x + 70, y + 23)
        for n in (self.ikona, self.esc, self.t):
            n.alfa(a)
    def trafiony(self, mx, my):
        x, y, w, h = self.xywh
        return x <= mx <= x + w and y <= my <= y + h

# ----- Elementy interfejsu z web -----
class Interfejs:
    def __init__(self):
        e = ekran
        # kolejność rysowania: 0 winieta, 10 HUD/celownik, 20 akcja, 30 paski kinowe, 34 pomoc, 40 menu/pauza,
        # 50 dziennik, 60 sterowanie/napisy, 70 koniec, 80 toast, 90 zasłona
        self.winieta = Kwadrat(TEX['winieta'], (1, 1, 1), 1.0, 0)
        self.w_wid = Plynnie(0.0)
        self.cel_cien = Kwadrat(TEX['slad'], (0, 0, 0), .35, 10)
        self.cel = Kwadrat(TEX['slad'], (1, 1, 1), .85, 11)
        # celownik teleportu: pierścień wokół kropki, niebieski = można stanąć, czerwony = nie
        self.cel_tp = Kwadrat(TEX['pierscien'], (.55, .95, 1.0), .95, 11)
        self.cel_tp_v = Plynnie(0.0)
        self.tp_zaslona = Kwadrat(None, (0, 0, 0), 1.0, 85)
        self.cel_wid = Plynnie(0.0)
        # HUD (prawy górny róg)
        self.h_et = Tekst(F_UI_B, 13, ACC, 'pg', 12, cien=True)
        self.h_et.tekst('ZNALEZISKA')
        self.h_licz = Tekst(F_UI_B, 34, (1, 1, 1), 'pg', 12, cien=True)
        self.h_z = Tekst(F_UI_B, 20, (1, 1, 1), 'pg', 12, cien=True)
        self.h_z.alfa_baz = .65
        self.h_czas = Tekst(F_UI, 14, (1, 1, 1), 'pg', 12, cien=True)
        self.h_czas.alfa_baz = .75
        self.hud_wid = Plynnie(0.0)
        # paski kinowe i napis w dolnym pasku
        self.pasek_g = Kwadrat(None, (0, 0, 0), 1.0, 30)
        self.pasek_d = Kwadrat(None, (0, 0, 0), 1.0, 30)
        self.kino_v = Plynnie(0.0)
        self.kino_napis = Bogaty(F_SERIF_I, 20, hex_kol('efe4c9'), KREM, TUSZ, 15, 32, 1.35)
        self.kino_tekst = ''
        self.kino_a = Plynnie(0.0)
        # okno podpowiedzi (lewy górny róg, czarne .8)
        self.p_tlo = Kwadrat(None, (0, 0, 0), .8, 34)
        self.p_txt = Bogaty(F_UI, 18, (1, 1, 1), (1, 1, 1), (0, 0, 0), 15, 35, 1.45)
        self.p_a = Plynnie(0.0)
        self.p_tekst = ''
        self.p_top = Plynnie(20.0)
        # podpowiedź ruchu (pigułka na dole)
        self.r_tlo = Kwadrat(TEX['pigulka'], (1, 1, 1), 1.0, 20)
        self.r_txt = Bogaty(F_UI, 19, hex_kol('fbf3df'), KREM, TUSZ, 16, 21, 1.2)
        self.r_a = Plynnie(0.0)
        # akcja przy oglądaniu: F Zbadaj, ESC Odłóż, wskazówka o obracaniu
        self.a_lupa = Kwadrat(TEX['lupa'], (1, 1, 1), 1.0, 20)
        self.a_f = Tekst(F_UI_B, 16, (1, 1, 1), 'ss', 21)
        self.a_f.tekst('F')
        self.a_zb = Tekst(F_UI_B, 20, (1, 1, 1), 'ls', 21, cien=True)
        self.a_zb.tekst('ZBADAJ')
        self.a_kl = Kwadrat(TEX['klawisz'], (1, 1, 1), 1.0, 20)
        self.a_esc = Tekst(F_UI_B, 15, (1, 1, 1), 'ss', 21)
        self.a_esc.tekst('ESC')
        self.a_od = Tekst(F_UI_B, 20, (1, 1, 1), 'ls', 21, cien=True)
        self.a_od.tekst('ODŁÓŻ')
        self.a_obr = Tekst(F_UI, 14.5, hex_kol('efe4c9'), 'sg', 21, cien=True)
        self.a_obr.tekst('Przeciągnij myszą, żeby obrócić. Kółko przybliża.')
        self.a_v = Plynnie(0.0)
        self.a_obr_v = Plynnie(1.0)
        self.a_zb_xywh = self.a_od_xywh = (0, 0, 0, 0)
        # toast
        self.t_tlo = Kwadrat(None, (0, 0, 0), .66, 80)
        self.t_maly = Tekst(F_UI_B, 13, ACC, 'sg', 81)
        self.t_duzy = Tekst(F_SERIF, 32, INK, 'sg', 81, cien=True)
        self.t_v = Plynnie(0.0)
        self.t_do = 0.0
        # ekran tytułowy
        self.ty_tlo = Kwadrat(TEX['tytul'], (1, 1, 1), 1.0, 38)
        self.ty_logo = Tekst(F_LOGO, 80, hex_kol('f6e7c1'), 'ld', 41, cien=True)
        self.ty_logo.tekst('Wyspa odkryć')
        self.ty_nac = Tekst(F_UI, 22, hex_kol('fff4da'), 'ld', 41, cien=True)
        self.ty_nac.tekst('NACIŚNIJ DOWOLNY KLAWISZ')
        self.ty_v = Plynnie(1.0)
        self.ty_nac_v = Plynnie(0.0)
        # menu i pauza
        logo_px = lambda: clamp(48, ekran.vw(6.4), 92)
        self.menu = Lista('Wyspa odkryć', [
            Przycisk('Rozpocznij', lambda: rozpocznij()),
            Przycisk('Sterowanie', lambda: pokaz_sterowanie()),
            Przycisk('Głośność', suwak=(lambda: ust['glos'], ustaw_glos, 0.0, 1.0, .05)),
            Przycisk('Autorzy i licencje', lambda: pokaz_napisy())], 'ekran_lewo', logo_px, .3, .09)
        self.pauza = Lista('Pauza', [
            Przycisk('Wznów', lambda: zamknij_pauze()),
            Przycisk('Rozpocznij ponownie', lambda: pauza_od_nowa()),
            Przycisk('Głośność', suwak=(lambda: ust['glos'], ustaw_glos, 0.0, 1.0, .05)),
            Przycisk('Czułość myszy', suwak=(lambda: ust['czulosc'], ustaw_czulosc, .2, 2.5, .1)),
            Przycisk('Sterowanie', lambda: pokaz_sterowanie()),
            Przycisk('Wyjdź do menu', lambda: pauza_wyjdz())], 'pauza', lambda: clamp(40, ekran.vw(4.6), 64), 0.0, .04)
        # Sterowanie, napisy końcowe, ekran końca
        self.sterowanie = PlanszaSterowania()
        self.napisy = Napisy()
        self.koniec = EkranKonca()
        self.dziennik = DziennikEkran()
        # zasłona przy starcie (web: #zaslona znika w 1,4 s po wczytaniu)
        self.zaslona = Kwadrat(None, hex_kol('06161c'), 1.0, 90)
        self.z_v = Plynnie(1.0)
        self.z_v.do(0.0, 1.4, 'liniowo')
    def toast(self, maly, duzy):
        self.t_maly.tekst(maly.upper())
        self.t_duzy.tekst(duzy)
        self.t_v.do(1.0, .5)
        self.t_do = time.monotonic() + 3.2
    def pomoc(self, tekst):
        tekst = tekst or ''
        if tekst:
            self.p_tekst = tekst
            self.p_a.do(1.0, .25)
        else:
            self.p_a.do(0.0, .25)
    def kino(self, wl):
        self.kino_v.do(1.0 if wl else 0.0, 1.0, 'kino')
        self.p_top.do(ekran.vh(11) + 20 if wl else 20.0, 1.0, 'kino')
    def kino_tekst_ustaw(self, t):
        if t:
            self.kino_tekst = t
            self.kino_a.do(1.0, 1.2)
        else:
            self.kino_a.do(0.0, 1.2)
    def rysuj(self, dt):
        e = ekran
        if e.odswiez():
            self.p_top.od_razu(e.vh(11) + 20 if self.kino_v.cel else 20.0)
        # winieta
        wv = self.w_wid.klatka(dt)
        self.winieta.prostokat(0, 0, e.w, e.h)
        self.winieta.alfa(wv)
        # celownik
        cv = self.cel_wid.klatka(dt)
        self.cel_cien.prostokat(e.w / 2 - 6, e.h / 2 - 6, 12, 12)
        self.cel_cien.alfa(cv)
        self.cel.prostokat(e.w / 2 - 4, e.h / 2 - 4, 8, 8)
        self.cel.alfa(cv)
        tp = teleport_mysz
        self.cel_tp_v.do(1.0 if (tp is not None and tp.celuje) else 0.0, .12)
        tv = self.cel_tp_v.klatka(dt)
        r = 17 + 5 * tv + (2 * math.sin(time.monotonic() * 6) if tv > .5 else 0)
        self.cel_tp.prostokat(e.w / 2 - r, e.h / 2 - r, 2 * r, 2 * r)
        self.cel_tp.kolor([.55, .95, 1.0] if (tp is not None and tp.ok) else [1.0, .45, .35])
        self.cel_tp.alfa(tv * cv)
        self.tp_zaslona.prostokat(0, 0, e.w, e.h)
        self.tp_zaslona.alfa(tp.zaslona() if tp is not None else 0.0)
        # HUD
        hv = self.hud_wid.klatka(dt)
        x = e.w - 28
        self.h_et.pozycja(x, 22)
        self.h_z.pozycja(x, 22 + 18 + 12)
        zw = self.h_z.szer()
        self.h_licz.pozycja(x - zw - 3, 22 + 18)
        self.h_czas.pozycja(x, 22 + 18 + 36)
        for n in (self.h_et, self.h_licz, self.h_z, self.h_czas):
            n.alfa(hv)
        # paski kinowe
        kv = self.kino_v.klatka(dt)
        ph = e.vh(11)
        self.pasek_g.prostokat(0, -ph * (1 - kv), e.w, ph)
        self.pasek_d.prostokat(0, e.h - ph * kv, e.w, ph)
        self.pasek_g.alfa(1.0 if kv > .001 else 0.0)
        self.pasek_d.alfa(1.0 if kv > .001 else 0.0)
        ka = self.kino_a.klatka(dt) * (1.0 if kv > .5 else kv * 2)
        px = clamp(16, e.vw(1.8), 21)
        self.kino_napis.px = px
        mw = min(e.w - 48, 900)
        w_, h_ = self.kino_napis.ustaw(self.kino_tekst, (e.w - mw) / 2, 0, mw, srodek=True)
        if self.kino_napis.ostatni and self.kino_napis.ostatni[2] == 0:
            self.kino_napis.ostatni = None
            self.kino_napis.ustaw(self.kino_tekst, (e.w - mw) / 2, e.h - ph / 2 - h_ / 2, mw, srodek=True)
        self.kino_napis.alfa(ka)
        # okno podpowiedzi
        pa = self.p_a.klatka(dt)
        top = self.p_top.klatka(dt)
        mw = min(460, e.w - 40) - 36
        w_, h_ = self.p_txt.ustaw(self.p_tekst, 20 + 18, top + 14, mw)
        self.p_tlo.prostokat(20, top, w_ + 36, h_ + 28)
        self.p_tlo.alfa(pa)
        self.p_txt.alfa(pa)
        # podpowiedź ruchu
        ra = self.r_a.klatka(dt)
        rw, rh = 360, 52
        self.r_tlo.prostokat(e.w / 2 - rw / 2, e.h - e.vh(8) - rh + 10 * (1 - ra), rw, rh)
        self.r_tlo.alfa(ra)
        tw, th = self.r_txt.ustaw('[W] [A] [S] [D] , aby chodzić', 0, 0, 1000)
        self.r_txt.ostatni = None
        self.r_txt.ustaw('[W] [A] [S] [D] , aby chodzić', e.w / 2 - tw / 2, e.h - e.vh(8) - rh / 2 - th / 2 + 10 * (1 - ra), 1000)
        self.r_txt.alfa(ra)
        # akcja przy oglądaniu
        av = self.a_v.klatka(dt)
        ov = self.a_obr_v.klatka(dt) * av
        gap = clamp(20, e.vw(4), 44)
        w1 = 38 + 10 + self.a_zb.szer() + 20
        w2 = 50 + 10 + self.a_od.szer() + 20
        y = e.h - e.vh(6) - 44 - 34 + 10 * (1 - av)
        x = e.w / 2 - (w1 + gap + w2) / 2
        self.a_zb_xywh = (x, y, w1, 44)
        self.a_lupa.prostokat(x + 10, y + 3, 38, 38)
        self.a_f.pozycja(x + 10 + 16, y + 3 + 16)
        self.a_zb.pozycja(x + 58, y + 22)
        x2 = x + w1 + gap
        self.a_od_xywh = (x2, y, w2, 44)
        self.a_kl.prostokat(x2 + 10, y + 4, 50, 36)
        self.a_esc.pozycja(x2 + 35, y + 22.5)
        self.a_od.pozycja(x2 + 70, y + 22)
        self.a_obr.pozycja(e.w / 2, y + 44 + 10)
        for n in (self.a_lupa, self.a_f, self.a_zb, self.a_kl, self.a_esc, self.a_od):
            n.alfa(av)
        self.a_obr.alfa(ov)
        # toast
        if self.t_v.cel > 0 and time.monotonic() > self.t_do:
            self.t_v.do(0.0, .5)
        tv = self.t_v.klatka(dt)
        dpx = clamp(26, e.vw(3.4), 38)
        self.t_duzy.rozmiar(dpx)
        tw = max(self.t_duzy.szer(), self.t_maly.szer()) + 52
        ty = e.vh(12) - 8 * (1 - tv)
        self.t_tlo.prostokat(e.w / 2 - tw / 2, ty, tw, 10 + 16 + dpx * 1.1 + 12)
        self.t_tlo.alfa(tv)
        self.t_maly.pozycja(e.w / 2, ty + 10)
        self.t_duzy.pozycja(e.w / 2, ty + 10 + 18)
        self.t_maly.alfa(tv)
        self.t_duzy.alfa(tv)
        # ekran tytułowy
        tyv = self.ty_v.klatka(dt)
        self.ty_tlo.prostokat(0, 0, e.w, e.h)
        self.ty_tlo.alfa(tyv)
        lpx = clamp(48, e.vw(6.4), 92)
        self.ty_logo.rozmiar(lpx)
        lewo = clamp(24, e.vw(8), 140)
        dol = e.h - e.vh(15)
        self.ty_nac.pozycja(lewo, dol)
        self.ty_logo.pozycja(lewo, dol - 22 * 1.5 - 14)
        self.ty_logo.alfa(tyv)
        nv = self.ty_nac_v.klatka(dt)
        puls = 1.0
        if nv >= 1 and tryb == 'tytul':
            puls = 1 - .45 * (.5 - .5 * math.cos((time.monotonic() - stan['tytul_od'] - 1.2) / 2.6 * 2 * math.pi))
        self.ty_nac.alfa(tyv * nv * puls)
        # menu, pauza, plansze
        self.menu.rysuj(dt)
        self.pauza.rysuj(dt)
        self.dziennik.rysuj(dt)
        self.sterowanie.rysuj(dt)
        self.napisy.rysuj(dt)
        self.koniec.rysuj(dt)
        zv = self.z_v.klatka(dt)
        self.zaslona.prostokat(0, 0, e.w, e.h)
        self.zaslona.alfa(zv)

class PlanszaSterowania:
    # #sterowanie z web: ciemne tło, nagłówek, dwie kolumny (Ruch, Sesja | Znaleziska, Menu), klawisze w ramkach.
    SEKCJE = [
        [('Ruch', [(['W', 'A', 'S', 'D'], 'chodzenie', 'pierwsze naciśnięcie łapie mysz'), (['Mysz'], 'rozglądanie', ''),
                   (['Shift'], 'sprint', 'tylko do przodu'), (['Spacja'], 'skok', 'przez niskie kamienie i kłody'),
                   (['PPM'], 'teleport', 'przytrzymaj, wyceluj w piasek, puść')]),
         ('Sesja', [(['ESC'], 'pauza', 'wznów, zacznij od nowa, głośność, czułość myszy, wyjście do menu'), (['E'], 'zakończ wcześniej', ''),
                    (['R'], 'zacznij od nowa', ''), (['M'], 'wycisz dźwięk', ''), (['T'], 'marker testowy BIOPAC', '')])],
        [('Znaleziska', [(['LPM'], 'kopanie', 'przytrzymaj przy kopcu z błyskiem'), (['F'], 'podnieś znalezisko', ''),
                         (['LPM'], 'obracanie trzymanego przedmiotu', 'przeciągnij myszą, z tyłu coś bywa'), (['Kółko'], 'przybliżanie', ''),
                         (['F'], 'zbadaj: otwórz Dziennik odkryć', ''), (['F'], 'w dzienniku: odłóż na plażę', ''),
                         (['ESC'], 'odłóż od razu', 'w dzienniku: zamknij wpis')]),
         ('Menu', [(['↑', '↓'], 'wybór pozycji', 'albo W i S'), (['←', '→'], 'głośność na suwaku', 'albo A i D'), (['Enter'], 'zatwierdź', '')])]]
    def __init__(self):
        r = 60
        self.tlo = Kwadrat(TEX['ciemne'], (1, 1, 1), 1.0, r)
        self.h2 = Tekst(F_UI_B, 40, hex_kol('fff8e6'), 'lg', r + 2)
        self.h2.tekst('STEROWANIE')
        self.elem = []                  # (rodzaj, węzeł, ...)
        for kol in self.SEKCJE:
            for naglowek, wiersze in kol:
                h3 = Tekst(F_UI_B, 14, ACC, 'lg', r + 2)
                h3.tekst(naglowek.upper())
                ws = []
                for klawisze, opis, maly in wiersze:
                    ks = []
                    for k in klawisze:
                        ks.append((Kwadrat(TEX['ramka_klawisza'], (1, 1, 1), 1.0, r + 1), Tekst(F_UI_B, 14, hex_kol('fff8e6'), 'ss', r + 2)))
                        ks[-1][1].tekst(k.upper())
                    d = Tekst(F_UI, 17, hex_kol('ece1c6'), 'lg', r + 2)
                    d.tekst(opis)
                    m = Tekst(F_UI, 14, hex_kol('b9ad92'), 'lg', r + 2)
                    m.tekst(maly)
                    ws.append((ks, d, m, bool(maly)))
                self.elem.append((h3, ws))
        self.wyjscie = PrzyciskWyjscia(r + 2)
        self.v = Plynnie(0.0)
    def rysuj(self, dt):
        a = self.v.klatka(dt)
        e = ekran
        self.tlo.prostokat(0, 0, e.w, e.h)
        self.tlo.alfa(a)
        if a <= .003:
            for n in self._wszystkie():
                n.alfa(0)
            return
        szer = min(860, e.vw(92))
        x0 = (e.w - szer) / 2
        px = clamp(30, e.vw(3.4), 44)
        self.h2.rozmiar(px)
        y0 = e.vh(6)
        self.h2.pozycja(x0, y0)
        y0 += px + e.vh(4)
        dwie = szer >= 2 * 380 + 56
        kol_w = (szer - 56) / 2 if dwie else szer
        idx = 0
        y_kol = [y0, y0]
        for k, kol in enumerate(self.SEKCJE):
            for _ in kol:
                h3, ws = self.elem[idx]
                idx += 1
                kx = x0 + (k * (kol_w + 56) if dwie else 0)
                c = k if dwie else 0
                if not dwie and k == 1 and y_kol[0] > y_kol[1]:
                    y_kol[1] = y_kol[0]
                y = y_kol[c] if dwie else max(y_kol)
                h3.pozycja(kx, y)
                h3.alfa(a)
                y += 14 * 1.3 + 10
                for ks, d, m, ma_maly in ws:
                    wys = 17 * 1.35 + (14 * 1.3 if ma_maly else 0)
                    # klawisze wyrównane do prawej w kolumnie 150 px
                    szer_k = [max(28, szerokosc(F_UI_B, 14, t.wiadomosc) + 20) for _, t in ks]
                    xk = kx + 150 - (sum(szer_k) + 5 * (len(ks) - 1))
                    for (q, t), sw in zip(ks, szer_k):
                        q.prostokat(xk, y + (min(wys, 30) - 26) / 2, sw, 26)
                        t.pozycja(xk + sw / 2, y + (min(wys, 30) - 26) / 2 + 13)
                        q.alfa(a)
                        t.alfa(a)
                        xk += sw + 5
                    d.pozycja(kx + 150 + 18, y)
                    d.alfa(a)
                    m.pozycja(kx + 150 + 18, y + 17 * 1.35)
                    m.alfa(a if ma_maly else 0)
                    y += max(wys, 26) + 9
                y += e.vh(3.5)
                if dwie:
                    y_kol[c] = y
                else:
                    y_kol = [y, y]
        self.wyjscie.rysuj(a)
    def _wszystkie(self):
        out = [self.h2, self.wyjscie.ikona, self.wyjscie.esc, self.wyjscie.t]
        for h3, ws in self.elem:
            out.append(h3)
            for ks, d, m, _ in ws:
                out += [d, m] + [q for q, t in ks] + [t for q, t in ks]
        return out

class Napisy:
    # Autorzy i licencje: napisy przewijają się same (ok. 80 px/s), klawisz albo klik wraca do menu.
    BLOKI = [
        ('Pomysł, projekt i kod', [('Dawid K.', 'XR Living Lab')]),
        ('Muzyka w menu', [('„Pirate Cave Ambience with Relaxing Music”', 'Realms of Ambience, YouTube: youtube.com/watch?v=D6ard0kwYnE')]),
        ('Odgłosy wyspy', [('„Tropical Island Ambience & Optional Music”', 'Ollie Ambience, YouTube: youtube.com/watch?v=kkOuS-4GBlE'),
                           ('Fale i mewy: jasinski, transitking, RandomMind, Rango Mango', 'OpenGameArt.org, CC0 · opengameart.org/content/beach-ocean-waves, …/water-waves, …/sea-and-river-wave-sounds, …/solo-seagull-sound-effects'),
                           ('Kroki, kopanie i dźwięki interfejsu', 'generowane w kodzie (narzedzia/generuj_zasoby_vizard.py)')]),
        ('Muzyka dodatkowa', [('Eldritch Grim, KarateStudios, Cleyton Kauffman', 'OpenGameArt.org, CC0 · opengameart.org/content/chest-of-adventure, …/pirate-adventure, …/seaside-village, …/underwater-theme-ii')]),
        ('Godło Królestwa Polskiego', [('Skan 3D: Wirtualne Muzea Małopolski', 'Muzeum Farmacji UJ CM w Krakowie, nr inw. KGZ 5200 · sketchfab.com/3d-models/none-dedaa883bddd4915a5a301d30e1ead4a · CC0'),
                                       ('Opis na podstawie tekstu Katarzyny Jaworskiej', 'muzea.malopolska.pl/en/objects-list/889 · CC BY 4.0')]),
        ('Waza apteczna (hydria)', [('Skan 3D: Wirtualne Muzea Małopolski', 'Muzeum Farmacji UJ CM w Krakowie, nr inw. KGZ 5919 · sketchfab.com/3d-models/hydria-apothecary-vase-7d6938c0c0b54b06a0210a982a73023e · CC0')]),
        ('„Stańczyk”', [('Jan Matejko (1862), domena publiczna', 'Model ramy z obrazem: Pedro Belthori · sketchfab.com/3d-models/wooden-art-frame-stanczyk-1862-690aa11fdd2348e48f915b01ad2258dc · CC BY 4.0')]),
        ('Obraz', [('Iwan Ajwazowski, „Dziewiąta fala” (1850)', 'Wikimedia Commons (Google Art Project), domena publiczna · commons.wikimedia.org')]),
        ('Modele 3D · Poly Haven, CC0', [('Treasure Chest', 'Rico Cilliers · polyhaven.com/a/treasure_chest'), ('Fancy Picture Frame 02', 'Rob Tuytel, Rico Cilliers · polyhaven.com/a/fancy_picture_frame_02'),
                                         ('Ship Pinnace', 'James Ray Cock, Rico Cilliers, Nicolò Zubbini, Yann Kervran · polyhaven.com/a/ship_pinnace'), ('Modular Wooden Pier', 'Rico Cilliers · polyhaven.com/a/modular_wooden_pier'),
                                         ('Cannon 01', 'Yann Kervran, James Ray Cock · polyhaven.com/a/cannon_01'), ('Wooden Barrels 01', 'James Ray Cock · polyhaven.com/a/wooden_barrels_01'),
                                         ('Wooden Crate 01', 'James Ray Cock · polyhaven.com/a/wooden_crate_01'), ('Wooden Lantern 01', 'James Ray Cock · polyhaven.com/a/wooden_lantern_01'),
                                         ('Fern 02', 'Rob Tuytel, Rico Cilliers · polyhaven.com/a/fern_02'), ('Anthurium Botany 01', 'Rob Tuytel, Rico Cilliers · polyhaven.com/a/anthurium_botany_01'),
                                         ('Calathea Orbifolia 01', 'Rob Tuytel, Rico Cilliers · polyhaven.com/a/calathea_orbifolia_01'), ('Pachira Aquatica 01', 'Rob Tuytel, Rico Cilliers · polyhaven.com/a/pachira_aquatica_01'),
                                         ('Palmy: Free Palm TreeZ v3, Palm tree v2', 'Nobiax (yughues) · opengameart.org/content/free-palm-treez-v3, …/palm-tree-v2 · CC0'),
                                         ('Palma low poly', 'Julius · opengameart.org/content/palm-tree-v2-low-poly-edition · CC0')]),
        ('Skały, obóz i horyzont · Poly Haven, CC0', [('Coast Rocks 01', 'Rob Tuytel, Rico Cilliers · polyhaven.com/a/coast_rocks_01'), ('Coast Rocks 05', 'Rob Tuytel · polyhaven.com/a/coast_rocks_05'),
                                                      ('Sand Rocks Small 01', 'Rob Tuytel, Rico Cilliers · polyhaven.com/a/sand_rocks_small_01'), ('Rock 07', 'Jenelle van Heerden · polyhaven.com/a/rock_07'),
                                                      ('Rock 09', 'Jenelle van Heerden · polyhaven.com/a/rock_09'), ('Namaqualand Stones 01', 'Greg Zaal, Jenelle van Heerden · polyhaven.com/a/namaqualand_stones_01'),
                                                      ('Wooden Bucket 01', 'James Ray Cock · polyhaven.com/a/wooden_bucket_01'), ('Dead Tree Trunk', 'Rob Tuytel · polyhaven.com/a/dead_tree_trunk'),
                                                      ('Dry Branches Medium 01', 'Rico Cilliers · polyhaven.com/a/dry_branches_medium_01'), ('Dutch Ship Medium', 'James Ray Cock, Rico Cilliers, Nicolò Zubbini · polyhaven.com/a/dutch_ship_medium')]),
        ('Piasek i światło · Poly Haven, CC0', [('Coast Sand 01', 'Rob Tuytel · polyhaven.com/a/coast_sand_01')]),
        ('Kroje pisma', [('Roboto Condensed, Pirata One, Fraunces, Caveat', 'Google Fonts, SIL Open Font License 1.1 · fonts.google.com, pliki w assets/fonty')]),
        ('Silnik', [('WorldViz Vizard 8', 'wersja przeglądarkowa: three.js, licencja MIT · threejs.org')]),
    ]
    def __init__(self):
        r = 62
        self.tlo = Kwadrat(TEX['ciemne'], (1, 1, 1), 1.0, r - 2)
        self.wiersze = []                 # (Tekst, dy, wysokość) względem góry rolki
        self.v = Plynnie(0.0)
        self.przes = 0.0
        self.wyjscie = PrzyciskWyjscia(r + 2)
        self.zbudowane_dla = None
        self.koniec_od = None
    def _buduj(self):
        for t, _, _ in self.wiersze:
            t.alfa(0)
            t.tekst('')
        stare = [t for t, _, _ in self.wiersze]
        self.wiersze = []
        szer = min(620, ekran.vw(88))
        def dodaj(czc, px, kol, tekst, odstep_po, lh=1.45):
            for linia in zlam(czc, px, tekst, szer):
                t = stare.pop(0) if stare and stare[0].czcionka == czc else Tekst(czc, px, kol, 'sg', 62)
                t.rozmiar(px)
                t.kolor(kol)
                t.tekst(linia)
                self.wiersze.append((t, self.y, px * lh))
                self.y += px * lh
            self.y += odstep_po
        self.y = 0.0
        dodaj(F_LOGO, clamp(48, ekran.vw(6.4), 92), hex_kol('f6e7c1'), 'Wyspa odkryć', 10, 1.0)
        dodaj(F_UI, 21, hex_kol('ece1c6'), 'Dawid K. · s35108', ekran.vh(18))
        for naglowek, pozycje in self.BLOKI:
            dodaj(F_UI_B, 14, ACC, naglowek.upper(), 6, 1.3)
            for p, maly in pozycje:
                dodaj(F_UI, 19, hex_kol('ece1c6'), p, 4)
                dodaj(F_UI, 14.5, hex_kol('b9ad92'), maly, 10)
            self.y += ekran.vh(9)
        self.y += ekran.vh(22)
        dodaj(F_SERIF_I, clamp(26, ekran.vw(3), 34), hex_kol('f6e7c1'), 'Dzięki za grę', 0)
        self.wysokosc = self.y
        self.zbudowane_dla = (ekran.w, ekran.h)
    def start(self):
        self._buduj()
        self.przes = 0.0
        self.koniec_od = None
        self.v.do(1.0, 1.0)
    def rysuj(self, dt):
        a = self.v.klatka(dt)
        e = ekran
        self.tlo.prostokat(0, 0, e.w, e.h)
        self.tlo.alfa(a)
        if a <= .003:
            for t, _, _ in self.wiersze:
                t.alfa(0)
            self.wyjscie.rysuj(0)
            return
        if self.zbudowane_dla != (e.w, e.h):
            self._buduj()
        if self.v.cel > 0:
            self.przes += 80 * dt
        gora = e.h - self.przes
        for t, dy, h in self.wiersze:
            y = gora + dy
            t.pozycja(e.w / 2, y)
            t.alfa(a if -h < y < e.h + h else 0)
        self.wyjscie.rysuj(a)
        if self.v.cel > 0 and gora + self.wysokosc < -e.vh(10):
            if self.koniec_od is None:
                self.koniec_od = time.monotonic()
            elif time.monotonic() - self.koniec_od > 2.5:
                zamknij_napisy()

class EkranKonca:
    # #koniec z web: gradient na dole, nagłówek, akapit, przyciski Zakończ i Jeszcze raz.
    def __init__(self):
        r = 70
        self.tlo = Kwadrat(TEX['koniec'], (1, 1, 1), 1.0, r)
        self.h2 = Tekst(F_SERIF, 46, INK, 'sd', r + 2, cien=True)
        self.h2.tekst('Dziękuję za wspólny spacer')
        self.p = Tekst(F_UI, 17, DIM, 'sd', r + 2, cien=True)
        self.p.tekst('Odkopane rzeczy zostały na plaży. Możesz zakończyć albo przejść wyspę jeszcze raz.')
        self.b1 = Kwadrat(None, ACC, 1.0, r + 1)
        self.b1t = Tekst(F_UI_B, 19, hex_kol('2a1d00'), 'ss', r + 2)
        self.b1t.tekst('Zakończ')
        self.b2 = Kwadrat(None, (1, 1, 1), .1, r + 1)
        self.b2r = [Kwadrat(None, (1, 1, 1), .3, r + 1) for _ in range(4)]
        self.b2t = Tekst(F_UI, 17, INK, 'ss', r + 2)
        self.b2t.tekst('Jeszcze raz')
        self.fokus_r = [Kwadrat(None, ACC, 1.0, r + 3) for _ in range(4)]
        self.v = Plynnie(0.0)
        self.fokus = 0
    def rysuj(self, dt):
        a = self.v.klatka(dt)
        e = ekran
        self.tlo.prostokat(0, 0, e.w, e.h)
        self.tlo.alfa(a)
        dol = e.h - e.vh(11)
        bh = 19 * 1.5 + 24
        w1 = self.b1t.szer() + 68
        w2 = self.b2t.szer() + 36
        x = e.w / 2 - (w1 + 10 + w2) / 2
        self.b1.prostokat(x, dol - bh, w1, bh)
        self.b1t.pozycja(x + w1 / 2, dol - bh / 2)
        self.b2.prostokat(x + w1 + 10, dol - bh, w2, bh)
        bx = x + w1 + 10
        for q, (rx, ry, rw, rh) in zip(self.b2r, [(bx, dol - bh, w2, 1), (bx, dol - 1, w2, 1), (bx, dol - bh, 1, bh), (bx + w2 - 1, dol - bh, 1, bh)]):
            q.prostokat(rx, ry, rw, rh)
            q.alfa(a)
        self.b2t.pozycja(bx + w2 / 2, dol - bh / 2)
        self.xy = [(x, dol - bh, w1, bh), (bx, dol - bh, w2, bh)]
        fx, fy, fw, fh = self.xy[self.fokus]
        for q, (rx, ry, rw, rh) in zip(self.fokus_r, [(fx - 5, fy - 5, fw + 10, 3), (fx - 5, fy + fh + 2, fw + 10, 3), (fx - 5, fy - 5, 3, fh + 10), (fx + fw + 2, fy - 5, 3, fh + 10)]):
            q.prostokat(rx, ry, rw, rh)
            q.alfa(a)
        self.p.pozycja(e.w / 2, dol - bh - 22)
        hpx = clamp(30, e.vw(5), 52)
        self.h2.rozmiar(hpx)
        self.h2.pozycja(e.w / 2, dol - bh - 22 - 17 * 1.5 - 6)
        for n in (self.h2, self.p, self.b1, self.b1t, self.b2, self.b2t):
            n.alfa(a)
    def klik(self, mx, my):
        for i, (x, y, w, h) in enumerate(getattr(self, 'xy', [])):
            if x <= mx <= x + w and y <= my <= y + h:
                self.fokus = i
                self.wybierz()
                return
    def wybierz(self):
        dzw.graj('klik', .8, 'ui')
        if self.fokus == 0:
            do_menu()
        else:
            do_menu()
            stan['rozpocznij_o'] = time.monotonic() + .3

class DziennikEkran:
    # Dziennik odkryć: kartka starego notatnika po prawej (#dziennik w web), przewraca się przy otwarciu.
    def __init__(self):
        r = 50
        self.spod = Kwadrat(TEX['kartka'], (.82, .82, .82), 1.0, r)
        self.kartka = Kwadrat(TEX['kartka'], (1, 1, 1), 1.0, r + 1)
        self.n1 = Tekst(F_KALIGR, 20, hex_kol('3b2812'), 'lg', r + 3)
        self.n1.tekst('Dziennik odkryć')
        self.n1l = Kwadrat(None, hex_kol('3b2812'), .7, r + 2)
        self.n2 = Tekst(F_KALIGR, 16, hex_kol('3b2812'), 'lg', r + 3)
        self.tytul = []
        self.tytul_l = Kwadrat(None, TUSZ, .8, r + 2)
        self.meta = []
        self.foto_tlo = Kwadrat(None, hex_kol('e9dcc0'), 1.0, r + 2)
        self.foto = Kwadrat(None, (.92, .8, .62), 1.0, r + 3)
        self.tasma = Kwadrat(None, hex_kol('d6c496'), .72, r + 4)
        self.podpis = Tekst(F_ODRECZ, 18, hex_kol('5a3a1a'), 'sg', r + 3)
        self.opis = []
        self.dol_l = Kwadrat(None, hex_kol('3b2812'), .6, r + 2)
        self.dopisek = []
        self.zrodlo = []
        self.b1 = Kwadrat(None, TUSZ, 1.0, r + 2)
        self.b1k = Kwadrat(None, KREM, 1.0, r + 3)
        self.b1kt = Tekst(F_UI_B, 12, TUSZ, 'ss', r + 4)
        self.b1kt.tekst('F')
        self.b1t = Tekst(F_UI_B, 15, KREM, 'ls', r + 3)
        self.b1t.tekst('Odłóż na plażę')
        self.b2r = [Kwadrat(None, TUSZ, 1.0, r + 2) for _ in range(4)]
        self.b2k = Kwadrat(None, KREM, 1.0, r + 3)
        self.b2kt = Tekst(F_UI_B, 12, TUSZ, 'ss', r + 4)
        self.b2kt.tekst('ESC')
        self.b2t = Tekst(F_UI, 15, TUSZ, 'ls', r + 3)
        self.b2t.tekst('Obejrzyj jeszcze')
        self.v = Plynnie(0.0)
        self.f = None
        self.otwarty = False
        self.klucz = None
        self.pule = {}
        self.przyciski = [(0, 0, 0, 0), (0, 0, 0, 0)]
    def _linie(self, nazwa, czc, px, kol, tekst, x, y, max_w, lh, a):
        pula = self.pule.setdefault(nazwa, [])
        linie = zlam(czc, px, tekst, max_w) if tekst else []
        while len(pula) < len(linie):
            pula.append(Tekst(czc, px, kol, 'lg', 53))
        for i, t in enumerate(pula):
            if i < len(linie):
                t.rozmiar(px)
                t.tekst(linie[i])
                t.pozycja(x, y + i * px * lh)
                t.alfa(a)
            else:
                t.alfa(0)
        return len(linie) * px * lh
    def otworz(self, f):
        self.f = f
        self.otwarty = True
        self.v.do(1.0, .75, 'wyjscie')
        dzw.graj('kartka', 1.0, 'ui')
    def zamknij(self):
        if self.otwarty:
            dzw.graj('kartka', 1.0, 'ui')
        self.otwarty = False
        self.v.do(0.0, .55, 'liniowo')
    def rysuj(self, dt):
        a = self.v.klatka(dt)
        e = ekran
        f = self.f
        wszystkie = [self.spod, self.kartka, self.n1, self.n1l, self.n2, self.tytul_l, self.foto_tlo, self.foto, self.tasma, self.podpis,
                     self.dol_l, self.b1, self.b1k, self.b1kt, self.b1t, self.b2k, self.b2kt, self.b2t] + self.b2r
        if a <= .003 or f is None:
            for n in wszystkie:
                n.alfa(0)
            for pula in self.pule.values():
                for t in pula:
                    t.alfa(0)
            return
        W_ = min(e.vw(46), (e.h - 40) * .94, 760)
        if e.w <= 820:
            W_ = e.w - 32
        H_ = W_ * 1.06
        x0 = e.w - e.vw(3) - W_ if e.w > 820 else 16
        y0 = (e.h - H_) / 2
        cq = W_ / 100.0
        # przewracanie: kartka rozwija się od lewej krawędzi (rotateY w web)
        sx = max(.02, a)
        self.spod.prostokat(x0 + 7, y0 + 6, W_, H_, 1.4)
        self.spod.alfa(1.0 if a > .5 else a * 2)
        self.kartka.prostokat(x0, y0, W_ * sx, H_, -.4)
        self.kartka.kolor([.55 + .45 * a] * 3)
        self.kartka.alfa(min(1.0, a * 3))
        tekst_a = clamp(0.0, (a - .55) / .45, 1.0)
        px0, py0 = x0 + 6.5 * cq, y0 + 6 * cq
        szer = W_ - 13 * cq
        ma_foto = f['plaski'] and OBRAZY.get(f['typ'])
        lewa_w = szer if not ma_foto else szer * (1 / 2.25) - 2 * cq
        # nagłówek
        npx = 4.6 * cq
        self.n1.rozmiar(npx)
        self.n1.pozycja(px0, py0)
        self.n1.alfa(tekst_a)
        n1w = self.n1.szer()
        self.n1l.prostokat(px0, py0 + npx * 1.1, n1w + 3 * cq, max(1, .25 * cq))
        self.n1l.alfa(tekst_a)
        self.n2.rozmiar(3.6 * cq)
        self.n2.tekst('Wpis %d' % f['id'])
        self.n2.pozycja(px0 + 3 * cq, py0 + npx * 1.1 + .8 * cq)
        self.n2.alfa(tekst_a)
        y = py0 + npx * 1.1 + .8 * cq + 3.6 * cq * 1.05 + 2.4 * cq
        tpx = clamp(28, 8 * cq, 66)
        h = self._linie('tytul', F_KALIGR, tpx, TUSZ, f['tytul'], px0, y, lewa_w, 1.0, tekst_a)
        self.tytul_l.prostokat(px0, y + h + .2 * cq, min(lewa_w, szerokosc(F_KALIGR, tpx, f['tytul'])), max(1, .5 * cq), -1.5)
        self.tytul_l.alfa(tekst_a)
        y += h + 2.8 * cq
        mpx = clamp(14, 2.6 * cq, 20)
        h = self._linie('meta', F_GARAM, mpx, hex_kol('4e3a1f'), f['meta'], px0 + 2 * cq, y, lewa_w - 2 * cq, 1.25, tekst_a)
        y_lewa = y + h + 2 * cq
        # fotografia (obrazy): odbitka w sepii z taśmą, podpis odręczny
        if ma_foto:
            fx = px0 + lewa_w + 4 * cq
            fw = szer - lewa_w - 4 * cq
            fh = min(fw * .75, 38 * cq)
            self.foto_tlo.prostokat(fx, py0, fw, fh + 4.6 * cq, 1.6)
            self.foto.n.texture(OBRAZY[f['typ']])
            self.foto.prostokat(fx + 2 * cq, py0 + 2 * cq, fw - 4 * cq, fh, 1.6)
            self.tasma.prostokat(fx + fw * .34, py0 - 2.2 * cq, fw * .24, 5 * cq, -3)
            self.podpis.rozmiar(clamp(14, 3.2 * cq, 22))
            self.podpis.tekst(f['szkic'])
            self.podpis.pozycja(fx + fw / 2, py0 + fh + 4.6 * cq + .4 * cq)
            for n in (self.foto_tlo, self.foto, self.tasma, self.podpis):
                n.alfa(tekst_a)
            y_prawa = py0 + fh + 4.6 * cq + 3.2 * cq * 1.3
        else:
            for n in (self.foto_tlo, self.foto, self.tasma):
                n.alfa(0)
            self.podpis.rozmiar(clamp(14, 3.2 * cq, 22))
            self.podpis.tekst(f['szkic'])
            self.podpis.pozycja(px0 + szer * .7, py0 + npx * .2)
            self.podpis.alfa(tekst_a * .9)
            y_prawa = py0
        y = max(y_lewa, y_prawa) + 2 * cq
        # dół kartki liczony od spodu: przyciski, źródło, dopisek
        dol = y0 + H_ - 4.5 * cq
        bh = 15 * 1.5 + 20
        by = dol - bh
        zpx = clamp(11, 1.65 * cq, 13)
        zr = zlam(F_UI, zpx, f['zrodlo'], szer)
        y_zr = by - 2.6 * cq - len(zr) * zpx * 1.4
        dpx = clamp(17, 3.3 * cq, 26) if f['sekret_znany'] else clamp(14, 2.4 * cq, 18)
        dtekst = f['sekret'] if f['sekret_znany'] else 'Coś jeszcze? Obróć przedmiot i przyjrzyj mu się z każdej strony.'
        dl = zlam(F_ODRECZ if f['sekret_znany'] else F_GARAM, dpx, dtekst, szer)
        y_dop = y_zr - 1.4 * cq - len(dl) * dpx * 1.2
        y_kreska = y_dop - 2 * cq
        # opis: między nagłówkiem a kreską; za długi dostaje mniejszy krój (web przewija kółkiem)
        opx = clamp(14, 2.8 * cq, 22)
        while opx > 11 and len(zlam(F_GARAM, opx, f['opis'], szer)) * opx * 1.4 > y_kreska - 2.6 * cq - y:
            opx -= 1
        self._linie('opis', F_GARAM, opx, hex_kol('24180a'), f['opis'], px0, y, szer, 1.4, tekst_a)
        self.dol_l.prostokat(px0, y_kreska, szer, max(1, .25 * cq))
        self.dol_l.alfa(tekst_a)
        self._linie('dopisek', F_ODRECZ if f['sekret_znany'] else F_GARAM, dpx,
                    hex_kol('6b2a12') if f['sekret_znany'] else hex_kol('4e3a1f'), dtekst, px0, y_dop, szer, 1.2, tekst_a)
        self._linie('zrodlo', F_UI, zpx, hex_kol('4e3a1f'), f['zrodlo'], px0, y_zr, szer, 1.4, tekst_a)
        # przyciski
        w1 = 18 + 22 + 6 + self.b1t.szer() + 18
        self.b1.prostokat(px0, by, w1, bh)
        self.b1k.prostokat(px0 + 18, by + bh / 2 - 9, 22, 18)
        self.b1kt.pozycja(px0 + 18 + 11, by + bh / 2)
        self.b1t.pozycja(px0 + 18 + 28, by + bh / 2)
        x2 = px0 + w1 + 8
        w2 = 18 + 34 + 6 + self.b2t.szer() + 18
        for q, (rx, ry, rw, rh) in zip(self.b2r, [(x2, by, w2, 1), (x2, by + bh - 1, w2, 1), (x2, by, 1, bh), (x2 + w2 - 1, by, 1, bh)]):
            q.prostokat(rx, ry, rw, rh)
            q.alfa(tekst_a)
        self.b2k.prostokat(x2 + 18, by + bh / 2 - 9, 34, 18)
        self.b2kt.pozycja(x2 + 18 + 17, by + bh / 2)
        self.b2t.pozycja(x2 + 18 + 40, by + bh / 2)
        self.przyciski = [(px0, by, w1, bh), (x2, by, w2, bh)]
        for n in (self.b1, self.b1k, self.b1kt, self.b1t, self.b2k, self.b2kt, self.b2t):
            n.alfa(tekst_a)
    def klik(self, mx, my):
        for i, (x, y, w, h) in enumerate(self.przyciski):
            if x <= mx <= x + w and y <= my <= y + h:
                dzw.graj('klik', .8, 'ui')
                if i == 0:
                    odloz()
                else:
                    zamknij_dziennik()
                return True
        return False

# ----- W goglach: tekst i dziennik 3D (ekran ORTHO nie jest widoczny w HMD) -----
class Napis3D:
    def __init__(self, dol, srodek=False):
        self.t = viz.addText3D('')
        self.t.setScale([.045] * 3)
        self.t.alignment(viz.ALIGN_CENTER_CENTER)
        self.t.disable(viz.LIGHTING)
        self.t.color([1, .98, .92])
        link = viz.link(viz.MainView, self.t)
        link.preTrans([0, dol, 1.6])
        self.biezacy = None
    def __call__(self, tekst):
        tekst = (tekst or '').replace('[', '').replace(']', '')
        if tekst != self.biezacy:
            self.biezacy = tekst
            self.t.message('\n'.join(textwrap.fill(l, 52) for l in tekst.split('\n')))

class Dziennik3D:
    # Kartka jako panel 3D przed widzem (gogle).
    def __init__(self):
        self.g = viz.addGroup()
        kartka = viz.addTexQuad(parent=self.g)
        if TEX['kartka']:
            kartka.texture(TEX['kartka'])
        kartka.setScale([1.0, 1.06, 1])
        kartka.disable(viz.LIGHTING)
        kartka.disable(viz.CULL_FACE)
        def t3(pos, skala, kolor):
            t = viz.addText3D('', parent=self.g)
            t.alignment(viz.ALIGN_LEFT_TOP)
            t.setPosition(pos)
            t.setScale([skala] * 3)
            t.color(kolor)
            t.disable(viz.LIGHTING)
            return t
        L, T = -.44, .48
        self.naglowek = t3([L, T, -.002], .028, [.35, .24, .12])
        self.tytul = t3([L, T - .06, -.002], .065, TUSZ)
        self.meta = t3([L, T - .15, -.002], .026, [.33, .25, .14])
        self.opis = t3([L, T - .3, -.002], .026, TUSZ)
        self.dopisek = t3([L, T - .76, -.002], .025, [.42, .16, .07])
        self.zrodlo = t3([L, T - .88, -.002], .018, [.33, .25, .14])
        self.przyciski = t3([L, T - .98, -.002], .026, [.25, .1, .04])
        self.g.visible(viz.OFF)
        self.otwarty = False
        self.f = None
    def otworz(self, f):
        self.f = f
        self.naglowek.message('Dziennik odkryć · Wpis %d' % f['id'])
        self.tytul.message(f['tytul'])
        self.meta.message(textwrap.fill(f['meta'], 34))
        self.opis.message(textwrap.fill(f['opis'], 56))
        self.dopisek.message(textwrap.fill(f['sekret'] if f['sekret_znany'] else 'Coś jeszcze? Obróć przedmiot i przyjrzyj mu się z każdej strony.', 56))
        self.zrodlo.message(textwrap.fill(f['zrodlo'], 80))
        self.przyciski.message('X: odłóż na plażę     Y: obejrzyj jeszcze')
        m = viz.MainView.getMatrix()
        przod = m.getForward()
        dl = math.hypot(przod[0], przod[2]) or 1
        przod = [przod[0] / dl, 0, przod[2] / dl]
        prawo = [przod[2], 0, -przod[0]]
        oko = viz.MainView.getPosition()
        self.g.setPosition([oko[0] + przod[0] * 1.25 + prawo[0] * .32, oko[1] - .05, oko[2] + przod[2] * 1.25 + prawo[2] * .32])
        self.g.setEuler([math.degrees(math.atan2(przod[0], przod[2])) - 12, 0, 0])
        self.g.visible(viz.ON)
        if not self.otwarty:
            dzw.graj('kartka', 1.0, 'ui')
        self.otwarty = True
    def zamknij(self):
        if self.otwarty:
            dzw.graj('kartka', 1.0, 'ui')
        self.g.visible(viz.OFF)
        self.otwarty = False
    def rysuj(self, dt):
        pass

ui = Interfejs() if DESK else None
if DESK:
    dziennik = ui.dziennik
    viz.MainWindow.fov(FOV_GRA)
else:
    dziennik = Dziennik3D()
    pomoc3d = Napis3D(-.35)
    kino3d = Napis3D(-.1, True)

# =================== Stan gry ===================
gracz = {'x': START[0], 'z': START[1], 'yaw': 0.0, 'pitch': 0.0}
stan = {'tryb': 'tytul', 'etap': None, 't_etapu': 0.0, 'trzymany': None, 'ogl_x': 0.0, 'ogl_y': 0.0, 'zoom': 0.0, 'auto': True,
        'anim_podn': 0.0, 'pomoc_klucz': None, 'kolejka': [], 'wskazowka': None, 'ruch_start': None, 'wszystkie_od': None,
        'przelot': None, 'pauza_od': 0.0, 'ster_powrot': 'menu', 'tytul_od': time.monotonic(), 'tytul_gotowy': False,
        'intro_k': 0.0, 'obracal': False, 'akcja_dla': None, 'rozpocznij_o': None, 'puls': -99.0, 'lpm': False,
        'lpm_nowy': False, 'mysz_xy': (0, 0), 'skok_h': 0.0, 'skok_v': 0.0, 'bieg': 0.0, 'faza': 0.0, 'pol_krok': None,
        'nast_mewa': None, 'poprz_fala': 1.0, 'czas': 0.0, 'kino_tekst': ''}
klawisze = set()

def tryb():
    return stan['tryb']

def zdarzenie(kod, nazwa):
    fn = globals().get('marker')      # stopka BIOPAC (niżej); w trybie OFF tylko konsola
    if fn is not None:
        fn(kod, nazwa)

def czas_sesji():
    s = globals().get('started')
    if s is None:
        return 0.0
    teraz = stan['pauza_od'] if stan['tryb'] == 'pauza' else time.monotonic()
    return teraz - s

def pomoc(tekst, klucz=None):
    # Okno podpowiedzi. Sygnał gra tylko przy zmianie rodzaju podpowiedzi (klucz), jak w web.
    klucz = tekst if klucz is None else klucz
    if not tekst:
        if stan['pomoc_klucz'] is not None:
            stan['pomoc_klucz'] = None
        if DESK:
            ui.pomoc('')
        else:
            pomoc3d('')
        return
    if klucz != stan['pomoc_klucz']:
        stan['pomoc_klucz'] = klucz
        dzw.graj('pomoc', 1.0, 'ui')
        log('podpowiedź:', klucz)
    if DESK:
        ui.pomoc(tekst)
    else:
        pomoc3d(tekst)

def kino_napis(t):
    # Jak w web (kinoNapis = pomoc): tekst w oknie podpowiedzi, które przy paskach zjeżdża pod górny pasek.
    # W refleksji i outro tekst zostaje na ekranie (gra_klatka go podtrzymuje).
    stan['kino_tekst'] = t or ''
    if not DESK:
        kino3d(t)
        return
    pomoc(t)

def kino(wl):
    if DESK:
        ui.kino(wl)

def toast(maly, duzy):
    if DESK:
        ui.toast(maly, duzy)
    else:
        wskaz(maly + ': ' + duzy, 3.2)

def wskaz(tekst, sek, az=None):
    stan['kolejka'].append({'tekst': tekst, 'sek': sek, 'az': az})

def wyczysc_wskazowki():
    stan['kolejka'] = []
    stan['wskazowka'] = None

def biezaca_wskazowka():
    teraz = time.monotonic()
    w = stan['wskazowka']
    if w and teraz >= w['do'] and not (w['az'] and not w['az']()):
        stan['wskazowka'] = w = None
    if not w and stan['kolejka']:
        w = stan['kolejka'].pop(0)
        w['do'] = teraz + w['sek']
        stan['wskazowka'] = w
    return w

# ----- Mysz: przechwycona w grze, widoczna w menu i przy oglądaniu -----
def mysz_gra(przechwyc):
    if not DESK:
        return
    proba('setTrap', viz.mouse.setTrap, viz.ON if przechwyc else viz.OFF)
    proba('setVisible', viz.mouse.setVisible, viz.OFF if przechwyc else viz.ON)

# =================== Kamera: tytuł, menu, samouczek ===================
def ustaw_kamere(p, eul):
    viz.MainView.setPosition(list(p))
    viz.MainView.setEuler(list(eul))

def poza_kamery(czas, k):
    # Przelot z kadru tytułu do kadru menu łukiem ponad koronami palm (web: pozaKamery).
    t, m = KAMERY['tytul'], KAMERY['menu']
    e = k * k * (3 - 2 * k)
    kolys = .05 * math.sin(czas * .3)
    odl = math.sqrt(sum((t['p'][i] - m['p'][i]) ** 2 for i in range(3)))
    luk = min(15.0, odl * .35) * math.sin(math.pi * e)
    p = lerp3(t['p'], m['p'], e)
    p[1] += kolys + luk
    l = lerp3(t['l'], m['l'], e)
    l[1] = t['l'][1] * (1 - e) + m['l'][1] * e + kolys + luk * .75
    ustaw_kamere(p, euler_na(p, l))

def kamera_intro(czas, dt):
    cel = 0.0 if stan['tryb'] == 'tytul' else 1.0
    k = stan['intro_k']
    stan['intro_k'] = k + math.copysign(min(abs(cel - k), dt / 3.2), cel - k) if cel != k else k
    poza_kamery(czas, stan['intro_k'])

def wys_web(x, zw):
    return wysokosc(x, -zw)

_f0 = ZNALEZISKA[0]
UJECIA = [
    {'sek': 5.0, 'od': P([31, 7, 20]), 'do': P([27, 6, 24]), 'cel': P([0, 1, 0]),
     'tekst': 'Witaj na Wyspie odkryć. Odpręż się i poczuj jak poszukiwacz skarbów.'},
    {'sek': 6.5, 'od': P([_f0['wx'] - 1.3, wys_web(_f0['wx'] - 1.3, _f0['wz'] + 4) + 1.9, _f0['wz'] + 4]),
     'do': P([_f0['wx'] - .8, wys_web(_f0['wx'] - .8, _f0['wz'] + 2.9) + 1.5, _f0['wz'] + 2.9]),
     'cel': P([_f0['wx'], wys_web(_f0['wx'], _f0['wz']) + .35, _f0['wz']]),
     'tekst': 'Stań przy kopcu, przytrzymaj [LPM] i kop. [F] podnosi znalezisko. Obracaj je swobodnie kontrolerem lub myszką, aby dostrzec więcej szczegółów.'},
]
WEJSCIE, ZEJSCIE = 2.6, 1.8

# =================== Przebieg: tytuł → menu → przelot → wprowadzenie → ćwiczenie → refleksja → koniec ===================
def wejdz_do_menu():
    if stan['tryb'] != 'tytul' or not stan['tytul_gotowy']:
        return
    dzw.graj('klik', .55 / .49, 'ui')
    stan['tryb'] = 'menu'
    pokaz_menu()

def pokaz_menu():
    bohater_widoczny(True)
    dzw.petla_do('muzyka', GLOS_MUZYKI, 3)
    if DESK:
        ui.ty_v.do(0.0, 1.1)
        ui.menu.otworz(0)
    mysz_gra(False)

def rozpocznij():
    if stan['tryb'] != 'menu':
        return
    dzw.graj('pomoc', 1.0, 'ui')
    dzw.petla_do('muzyka', 0.0, 3.5)
    kino(True)
    if DESK:
        ui.menu.zamknij()
    globals()['start']()                       # stopka BIOPAC: started i marker 1 START
    stan.update(etap='przelot', tryb='przelot')
    wyczysc_wskazowki()
    p = viz.MainView.getPosition()
    e = viz.MainView.getEuler()
    stan['przelot'] = {'ujecie': -1, 't': 0.0, 'od_p': list(p), 'od_e': list(e), 'napis': False}
    if not DESK:                               # w VR bez wymuszonego ruchu kamery
        stan['przelot'] = None
        wejscie_do_gry()
    mysz_gra(False)

def koniec_samouczka():
    kino_napis('')
    kino(False)
    do_p = [START[0], wysokosc(*START) + OCZY, START[1]]
    stan['przelot'] = {'zejscie': {'t': 0.0, 'od_p': list(viz.MainView.getPosition()), 'od_e': list(viz.MainView.getEuler()),
                                   'do_p': do_p, 'do_e': [0.0, 0.0, 0.0]}}
    dzw.graj('ciecie', 1.0, 'ui')

def wejscie_do_gry():
    bohater_widoczny(False)
    stan.update(przelot=None, tryb='gra', etap='wprowadzenie', t_etapu=czas_sesji())
    gracz.update(x=START[0], z=START[1], yaw=0.0, pitch=0.0)
    if DESK:
        ui.cel_wid.do(1.0, .3)
        ui.hud_wid.do(1.0, .3)
        ui.r_a.do(1.0, .6)
    pomoc('')
    dzw.graj('pomoc', 1.0, 'ui')
    stan['ruch_start'] = (gracz['x'], gracz['z'], time.monotonic())
    wskaz('Rozejrzyj się za błyskiem nad piaskiem i podejdź bliżej.', 7, lambda: not stan['ruch_start'])
    if DESK:
        wskaz('Daleko? Przytrzymaj [PPM], wyceluj w piasek i puść, żeby się przenieść.', 7)
    if not DESK:
        wskaz('Celuj prawym kontrolerem w piasek i kliknij gałką, żeby się przenieść.', 8)
        wskaz('Przy kopcu spójrz na niego i przytrzymaj grip, żeby kopać. X podnosi znalezisko, Y odkłada.', 9)
    mysz_gra(True)
    log('Wejście do gry: etap wprowadzenie')

def ruch_podp_klatka():
    rs = stan['ruch_start']
    if not rs:
        return
    if stan['tryb'] != 'gra' or math.hypot(gracz['x'] - rs[0], gracz['z'] - rs[1]) > 2.5 or time.monotonic() - rs[2] > 12:
        stan['ruch_start'] = None
        if DESK:
            ui.r_a.do(0.0, .6)

def zmien_etap(etap, kod, nazwa):
    log('Etap: %s -> %s po %.1f s sesji' % (stan['etap'], etap, czas_sesji()))
    stan['etap'], stan['t_etapu'] = etap, czas_sesji()
    zdarzenie(kod, nazwa)

def do_cwiczenia():
    zmien_etap('cwiczenie', 15, 'EXERCISE')

def do_refleksji():
    zmien_etap('refleksja', 16, 'REFLECTION')
    wyczysc_wskazowki()
    kino(True)
    kino_napis('Co zobaczyłeś najpierw, zanim wyłoniła się całość? Czy historia z dziennika coś w tym zmieniła?')

def do_outro():
    zmien_etap('outro', 17, 'OUTRO')
    kino_napis('Fale wracają na brzeg. Posłuchaj ich jeszcze przez chwilę.')

def koniec_sesji():
    if globals().get('started') is None:
        return
    globals()['end']()                         # marker 2 END
    stan.update(etap='koniec', tryb='koniec', trzymany=None)
    wyczysc_wskazowki()
    pomoc('')
    kino_napis('')
    kino(False)
    zamknij_dziennik()
    if DESK:
        for p in (ui.cel_wid, ui.hud_wid, ui.a_v, ui.w_wid, ui.r_a):
            p.do(0.0, .3)
        ui.koniec.fokus = 0
        ui.koniec.v.do(1.0, 1.2)
    else:
        kino3d('Dziękuję za wspólny spacer.\nR: jeszcze raz     ESC: wyjście')
    mysz_gra(False)
    log('Koniec sesji')

def przerwij():
    if globals().get('started') is None:
        return
    globals()['abort']()                       # marker 4 ABORT
    do_menu()

def do_menu():
    kino(False)
    kino_napis('')
    stan.update(tryb='menu', etap=None, trzymany=None, przelot=None, ruch_start=None, obracal=False, wszystkie_od=None,
                skok_h=0.0, skok_v=0.0)
    zamknij_dziennik()
    wyczysc_wskazowki()
    pomoc('')
    if DESK:
        for p in (ui.cel_wid, ui.hud_wid, ui.a_v, ui.w_wid, ui.r_a, ui.t_v):
            p.do(0.0, .3)
        ui.koniec.v.do(0.0, .6)
    else:
        kino3d('Wyspa odkryć\nA albo ENTER: start     ESC: wyjście')
    gracz.update(x=START[0], z=START[1], yaw=0.0, pitch=0.0)
    if teleport is not None:
        teleport.na_start()
    for f in ZNALEZISKA:
        zakop(f)
    pokaz_menu()
    log('Menu: znaleziska zakopane, gracz na starcie')

def reset_gry():
    # R: przerwanie i powrót do menu (stopka: 4 ABORT, 5 RESET).
    globals()['reset']()
    do_menu()

# ----- Pauza (ESC w grze): czas sesji stoi -----
def otworz_pauze():
    if stan['tryb'] != 'gra' or stan['trzymany'] or dziennik.otwarty:
        return
    stan['tryb'] = 'pauza'
    stan['pauza_od'] = time.monotonic()
    klawisze.clear()
    stan['lpm'] = False
    dzw.graj('klik', .8, 'ui')
    if DESK:
        ui.cel_wid.do(0.0, .2)
        ui.pauza.otworz(0, .25)
    mysz_gra(False)
    log('Pauza')

def ukryj_pauze():
    s = globals().get('started')
    if s is not None:
        globals()['started'] = s + (time.monotonic() - stan['pauza_od'])
    if DESK:
        ui.pauza.zamknij(.25)
        ui.cel_wid.do(1.0, .2)
    stan['tryb'] = 'gra'

def zamknij_pauze():
    if stan['tryb'] != 'pauza':
        return
    ukryj_pauze()
    mysz_gra(True)

def pauza_od_nowa():
    if stan['tryb'] != 'pauza':
        return
    ukryj_pauze()
    reset_gry()
    rozpocznij()

def pauza_wyjdz():
    if stan['tryb'] != 'pauza':
        return
    ukryj_pauze()
    przerwij()

# ----- Sterowanie i napisy -----
def pokaz_sterowanie():
    stan['ster_powrot'] = 'pauza' if stan['tryb'] == 'pauza' else 'menu'
    stan['tryb'] = 'sterowanie'
    if DESK:
        ui.menu.zamknij(.5)
        ui.pauza.zamknij(.25)
        ui.sterowanie.v.do(1.0, .5)

def zamknij_sterowanie():
    if stan['tryb'] != 'sterowanie':
        return
    ui.sterowanie.v.do(0.0, .5)
    if stan['ster_powrot'] == 'pauza':
        stan['tryb'] = 'pauza'
        ui.pauza.otworz(4, .25)
        return
    stan['tryb'] = 'menu'
    pokaz_menu()
    ui.menu.ustaw_fokus(1, dzwiek=False)

def pokaz_napisy():
    stan['tryb'] = 'napisy'
    dzw.graj('ciecie', 1.0, 'ui')
    ui.menu.zamknij(.6)
    ui.napisy.start()
    dzw.petla_od_poczatku('muzyka')
    dzw.petla_do('muzyka', GLOS_MUZYKI, 2)

def zamknij_napisy():
    if stan['tryb'] != 'napisy':
        return
    ui.napisy.v.do(0.0, 1.0)
    stan['tryb'] = 'menu'
    pokaz_menu()
    ui.menu.ustaw_fokus(3, dzwiek=False)

# =================== Kopanie, podnoszenie, oglądanie, odkładanie ===================
def cel(lista, zasieg=ZASIEG, promien=.9):
    # Najbliższy obiekt na linii wzroku (w VR wzrok głowy): odległość od promienia < promien.
    oko = viz.MainView.getPosition()
    fw = viz.MainView.getMatrix().getForward()
    naj, naj_d = None, 1e9
    for f, (px, py, pz) in lista:
        v = [px - oko[0], py - oko[1], pz - oko[2]]
        wzdluz = v[0] * fw[0] + v[1] * fw[1] + v[2] * fw[2]
        if wzdluz <= 0 or wzdluz > zasieg + promien:
            continue
        bok = math.sqrt(max(0.0, v[0] ** 2 + v[1] ** 2 + v[2] ** 2 - wzdluz ** 2))
        if bok < promien and wzdluz < naj_d:
            naj, naj_d = f, wzdluz
    return naj

def cel_kopiec():
    return cel([(f, (f['x'], wysokosc(f['x'], f['z']) + .1, f['z'])) for f in ZNALEZISKA if f['stan'] in ('zakopany', 'odkopywany')])

def cel_odlozony():
    return cel([(f, f['uchwyt'].getPosition(viz.ABS_GLOBAL)) for f in ZNALEZISKA if f['stan'] == 'odlozony' and f['anim'] is None], promien=.7)

def kop(f, dt):
    if f['stan'] == 'zakopany':
        f['stan'] = 'odkopywany'
        zdarzenie(20 + f['id'], 'DIG_%d' % f['id'])
        log('Start kopania', f['tytul'])
    przed = f['postep']
    f['postep'] = min(1.0, f['postep'] + dt / 3.2)
    if int(przed * 10 / 7 * 4) != int(f['postep'] * 10 / 7 * 4):
        log('Kopanie %d: %d%%' % (f['id'], min(100, int(f['postep'] / .7 * 100))))
    e = min(1.0, f['postep'] / .7)
    f['kopiec_s'].setScale([1, max(.03, 1 - e), 1])
    y0 = wysokosc(f['x'], f['z'])
    f['uchwyt'].setPosition([f['x'], f['y_zakop'] + (y0 + .05 - f['y_zakop']) * e * .6, f['z']])
    oko = viz.MainView.getPosition()
    kier = [f['x'] - oko[0], 0, f['z'] - oko[2]]
    dl = math.hypot(kier[0], kier[2]) or 1
    if random.random() < .5:
        sypnij([f['x'] + (random.random() - .5) * .6, y0 + .05, f['z'] + (random.random() - .5) * .6], 2, [-kier[0] / dl, 0, -kier[2] / dl])
    if przed < .7 <= f['postep'] and not f['odkryty']:
        f['odkryty'] = True
        log('ODKRYTO', f['tytul'])
        zdarzenie(60 + f['id'], 'REVEAL_%d' % f['id'])
        dzw.graj('odkrycie', 1.0, 'master')
        odkrycie_efekt(f)

def podnies(f):
    ponownie = f['stan'] == 'odlozony'
    f['ponownie'] = ponownie
    f['stan'] = 'podniesiony'
    f['blysk'].visible(viz.OFF)
    f['kopiec'].visible(viz.OFF)
    f['anim'] = None
    u = f['uchwyt']
    m = u.getMatrix(viz.ABS_GLOBAL)
    u.setParent(trzymak)
    u.setMatrix(m, viz.ABS_GLOBAL)
    f['start_p'] = list(u.getPosition())
    f['start_q'] = list(u.getQuat())
    f['start_pitch'] = gracz['pitch']
    stan.update(trzymany=f, ogl_x=0.0, ogl_y=0.0, zoom=0.0, auto=True, anim_podn=0.0)
    mysz_gra(False)
    if DESK:
        ui.cel_wid.do(0.0, .2)
        ui.w_wid.do(1.0, .8)
    log('Podniesione %d (%s), ponownie: %s' % (f['id'], f['typ'], ponownie))
    if ponownie:
        return
    zdarzenie(30 + f['id'], 'FOUND_%d' % f['id'])
    nr = len([z for z in ZNALEZISKA if z['stan'] == 'odlozony']) + 1
    toast('Znalezisko %d / %d' % (nr, len(ZNALEZISKA)), f['tytul'])

def otworz_dziennik():
    f = stan['trzymany']
    if not f or dziennik.otwarty or stan['anim_podn'] < .6:
        return
    dziennik.otworz(f)
    if not f['przeczytany']:
        f['przeczytany'] = True
        zdarzenie(40 + f['id'], 'LABEL_%d' % f['id'])
    log('Dziennik otwarty: wpis %d, sekret znany: %s' % (f['id'], f['sekret_znany']))

def zamknij_dziennik():
    dziennik.zamknij()

def odloz():
    f = stan['trzymany']
    if f is None:
        return
    zamknij_dziennik()
    stan['trzymany'] = None
    ponownie, f['ponownie'] = f['ponownie'], False
    if not ponownie:
        f['miejsce'] = PLAZA[len([z for z in ZNALEZISKA if z['stan'] == 'odlozony'])]
    f['stan'] = 'odlozony'
    if not ponownie:
        zdarzenie(50 + f['id'], 'PLACED_%d' % f['id'])
    u = f['uchwyt']
    m = u.getMatrix(viz.ABS_GLOBAL)
    u.setParent(viz.WORLD)
    u.setMatrix(m, viz.ABS_GLOBAL)
    x, z = f['miejsce']
    # Przodem do miejsca startu; wysokość z ramki bryły, żeby przedmiot stał spodem na piasku.
    kat = math.degrees(math.atan2(START[0] - x, (START[1] - 3) - z))
    od_p, od_q = u.getPosition(viz.ABS_GLOBAL), u.getQuat(viz.ABS_GLOBAL)
    u.setEuler([kat + 180, -7 if f['plaski'] else 0, 0])
    u.setPosition([x, 0, z])
    box = u.getBoundingBox(viz.ABS_GLOBAL)
    do_p = [x, wysokosc(x, z) - box.ymin + .03, z]
    do_q = u.getQuat(viz.ABS_GLOBAL)
    u.setPosition(od_p, viz.ABS_GLOBAL)
    u.setQuat(od_q, viz.ABS_GLOBAL)
    f['anim'] = {'od_p': list(od_p), 'od_q': list(od_q), 'do_p': do_p, 'do_q': list(do_q), 't': 0.0}
    if stan['tryb'] == 'gra':
        mysz_gra(True)
    if DESK:
        ui.cel_wid.do(1.0, .3)
        ui.w_wid.do(0.0, .8)
    log('Odłożone %d na plażę, ponownie: %s' % (f['id'], ponownie))
    if ponownie:
        return
    zostalo = len([z for z in ZNALEZISKA if z['stan'] != 'odlozony'])
    if zostalo:
        wskaz('Zostało jeszcze jedno znalezisko. Szukaj błysku.' if zostalo == 1 else
              'Zostały jeszcze %d znaleziska. Szukaj błysków.' % zostalo, 6)
    else:
        stan['wszystkie_od'] = time.monotonic()

def slerp(a, b, t):
    a, b = list(a), list(b)
    d = sum(x * y for x, y in zip(a, b))
    if d < 0:
        b, d = [-x for x in b], -d
    if d > .9995:
        q = [x + (y - x) * t for x, y in zip(a, b)]
    else:
        th = math.acos(d)
        s = math.sin(th)
        q = [(math.sin((1 - t) * th) * x + math.sin(t * th) * y) / s for x, y in zip(a, b)]
    n = math.sqrt(sum(x * x for x in q)) or 1
    return [x / n for x in q]

def euler_quat(yaw_d, pitch_d, roll_d=0.0):
    t = vizmat.Transform()
    t.setEuler([yaw_d, pitch_d, roll_d])
    return list(t.getQuat())

def znajdz_sekret(f):
    f['sekret_znany'] = True
    zdarzenie(70 + f['id'], 'SECRET_%d' % f['id'])
    log('Sekret %d odkryty' % f['id'])
    toast('Ukryty szczegół', 'Zapisano w dzienniku')
    dzw.graj('pomoc', 1.0, 'ui')
    if not DESK and dziennik.otwarty:
        dziennik.otworz(f)

def trzymany_klatka(dt, czas):
    f = stan['trzymany']
    if f is None:
        return
    stan['anim_podn'] = min(1.0, stan['anim_podn'] + dt / 1.6)
    e = 1 - (1 - stan['anim_podn']) ** 3
    if DESK:
        # widok sam unosi się na wprost, żeby przedmiot nie wchodził w piasek (web: pitch -> -0,06 rad)
        gracz['pitch'] = lerp(f['start_pitch'], 3.4, e)
        viz.MainView.setEuler([gracz['yaw'], gracz['pitch'], 0])
    if not DESK and stan['auto']:
        stan['ogl_y'] += dt * 20
    dyst = (1.9 if f['plaski'] else 1.3) * (1 - stan['zoom'])
    przes = -.6 * dyst if (dziennik.otwarty and DESK) else 0.0
    if stan['auto'] and not f['plaski']:
        stan['ogl_y'] += math.degrees(dt * .35)
    kolys = math.degrees(.05 * math.sin(czas * .7)) if stan['auto'] else 0.0
    oy = stan['ogl_y'] + (math.degrees(.1 * math.sin(czas * .4)) if f['plaski'] and stan['auto'] else 0.0)
    cel_p = [przes, -.05, dyst]
    cel_q = euler_quat(oy, stan['ogl_x'] + kolys)
    if stan['anim_podn'] >= 1 and not f['sekret_znany'] and not stan['auto'] and \
            (math.cos(math.radians(stan['ogl_y'])) < -.6 or abs(stan['ogl_x']) > 63):
        znajdz_sekret(f)
    u = f['uchwyt']
    if stan['anim_podn'] < 1:
        p = lerp3(f['start_p'], cel_p, e)
        p[1] += .8 * math.sin(math.pi * e) * (1 - e)          # wyskakuje z dołu łukiem
        u.setPosition(p)
        u.setQuat(slerp(f['start_q'], cel_q, e))
    else:
        k = 1 - math.exp(-dt * 10)
        p = list(u.getPosition())
        u.setPosition([p[i] + (cel_p[i] - p[i]) * k for i in range(3)])
        u.setQuat(slerp(list(u.getQuat()), cel_q, k))

def animacje_klatka(dt):
    for f in ZNALEZISKA:
        a = f['anim']
        if a is None:
            continue
        a['t'] = min(1.0, a['t'] + dt / 1.8)
        e = a['t'] * a['t'] * (3 - 2 * a['t'])
        f['uchwyt'].setPosition(lerp3(a['od_p'], a['do_p'], e), viz.ABS_GLOBAL)
        f['uchwyt'].setQuat(slerp(a['od_q'], a['do_q'], e), viz.ABS_GLOBAL)
        if a['t'] >= 1:
            f['anim'] = None

def akcja():
    # F (albo X w goglach): podnieś, otwórz dziennik, odłóż. Tylko w grze.
    if stan['tryb'] != 'gra':
        return
    f = stan['trzymany']
    if f is not None:
        if dziennik.otwarty:
            odloz()
        else:
            otworz_dziennik()
        return
    c = cel_kopiec()
    if c is not None and c['postep'] >= .7:
        podnies(c)
        return
    o = cel_odlozony()
    if o is not None:
        podnies(o)

def wstecz():
    # ESC przy oglądaniu (albo Y w goglach): z dziennika wraca do oglądania, przy oglądaniu odkłada przedmiot.
    if dziennik.otwarty:
        zamknij_dziennik()
    elif stan['trzymany'] is not None and stan['anim_podn'] >= .6:
        odloz()

# =================== Ruch gracza (monitor) ===================
def ruch(dt):
    f = int('w' in klawisze) - int('s' in klawisze)
    b = int('d' in klawisze) - int('a' in klawisze)
    sprint = 1.0 if (('shift' in klawisze) and f > 0) else 0.0
    stan['bieg'] += (sprint - stan['bieg']) * min(1.0, dt * 6)
    sp = PREDKOSC * (1 + .6 * stan['bieg']) * dt
    r = math.radians(gracz['yaw'])
    gracz['x'] += (math.sin(r) * f + math.cos(r) * b) * sp
    gracz['z'] += (math.cos(r) * f - math.sin(r) * b) * sp
    d = math.hypot(gracz['x'], gracz['z'])
    mx = R_WYSPY * .93
    if d > mx:
        gracz['x'] *= mx / d
        gracz['z'] *= mx / d
    stopy = max(wysokosc(gracz['x'], gracz['z']), .2) + stan['skok_h']
    for kx, kz, kr, gora in KOLIZJE:                           # pnie i przeszkody: wypychamy gracza na brzeg okręgu
        if gora is not None and stopy > gora - .05:
            continue                                            # nad niską przeszkodą przelatujemy w skoku
        dx, dz = gracz['x'] - kx, gracz['z'] - kz
        dd = math.hypot(dx, dz)
        if 1e-4 < dd < kr:
            gracz['x'], gracz['z'] = kx + dx / dd * kr, kz + dz / dd * kr
    for z in ZNALEZISKA:                                        # nie wchodzimy do dołu, stoimy na brzegu
        if z['stan'] in ('zakopany', 'odkopywany'):
            dd = math.hypot(gracz['x'] - z['x'], gracz['z'] - z['z'])
            if 1e-4 < dd < 1.1:
                gracz['x'] = z['x'] + (gracz['x'] - z['x']) / dd * 1.1
                gracz['z'] = z['z'] + (gracz['z'] - z['z']) / dd * 1.1
    # Krok przy każdym przejściu fazy przez zero (co ok. 0,57 s, w sprincie ok. 0,39 s); wtedy kamera jest najniżej.
    idzie = bool(f or b)
    stan['faza'] += dt * (1000 / 180.0) * (1 + .45 * stan['bieg'])
    kolysanie = abs(math.sin(stan['faza'])) * (.03 + .018 * stan['bieg']) - .015 if idzie else 0.0
    pol = int(stan['faza'] // math.pi)
    grunt = wysokosc(gracz['x'], gracz['z'])
    if idzie and not stan['skok_h'] and stan['pol_krok'] is not None and pol != stan['pol_krok']:
        dzw.graj('krok_mokry' if grunt < .45 else 'krok_suchy', 1.0, 'master', .12 if pol % 2 else -.12, losowo=True)
        dodaj_slad(gracz['yaw'])
    stan['pol_krok'] = pol if idzie and not stan['skok_h'] else None
    if stan['skok_h'] > 0 or stan['skok_v'] > 0:                # lot: grawitacja, przy lądowaniu stąpnięcie i dwa ślady
        stan['skok_v'] -= 13 * dt
        stan['skok_h'] += stan['skok_v'] * dt
        if stan['skok_h'] <= 0:
            v = -stan['skok_v']
            stan['skok_h'] = stan['skok_v'] = 0.0
            sila = min(1.0, v / 5.5)
            dzw.graj('krok_mokry' if grunt < .45 else 'krok_suchy', 1.6 * sila + .5, 'master', 0, losowo=True)
            dodaj_slad(gracz['yaw'])
            dodaj_slad(gracz['yaw'])
    if stan['ruch_start'] is None and idzie:
        pass
    y = max(grunt, .2) + OCZY + (0 if stan['skok_h'] else kolysanie) + stan['skok_h']
    viz.MainView.setPosition([gracz['x'], y, gracz['z']])
    viz.MainView.setEuler([gracz['yaw'], gracz['pitch'], 0])

def home():
    # HOME z szablonu: widok wraca na start (w grze), w menu nic nie zmienia.
    if DESK and stan['tryb'] == 'gra' and not stan['trzymany']:
        gracz.update(x=START[0], z=START[1], yaw=0.0, pitch=0.0)

# =================== Wejście: klawiatura i mysz ===================
def nazwa_klawisza(k):
    if k in (viz.KEY_SHIFT_L, viz.KEY_SHIFT_R):
        return 'shift'
    return k.lower() if isinstance(k, str) and len(k) == 1 else k

@zapis_bledow
def klawisz_wcisniety(k):
    k = nazwa_klawisza(k)
    powtorzony = k in klawisze
    klawisze.add(k)
    if powtorzony:
        return
    t = stan['tryb']
    if DEBUG and k in ('k', 'l', 'n') and t in ('gra', 'menu'):
        {'k': stan_gry, 'l': przelacz_swiatlo_glb, 'n': teleport_do_kopca}[k]()
        return
    if not DESK:
        klawisz_vr(k)
        return
    if t == 'tytul':
        wejdz_do_menu()
        return
    if t == 'napisy':
        zamknij_napisy()
        return
    if t == 'sterowanie':
        if k in (viz.KEY_ESCAPE, viz.KEY_RETURN, viz.KEY_BACKSPACE):
            dzw.graj('klik', .8, 'ui')
            zamknij_sterowanie()
        return
    if t == 'pauza':
        if k == viz.KEY_ESCAPE:
            if time.monotonic() - stan['pauza_od'] > .3:
                zamknij_pauze()
            return
        ui.pauza.klawisz(k)
        return
    if t == 'menu':
        if k == viz.KEY_ESCAPE:
            request_exit()
            return
        ui.menu.klawisz(k)
        return
    if t == 'koniec':
        if k in (viz.KEY_LEFT, viz.KEY_RIGHT, 'a', 'd', viz.KEY_TAB):
            ui.koniec.fokus = 1 - ui.koniec.fokus
            dzw.graj('hover', .35, 'ui')
        elif k in (viz.KEY_RETURN, ' '):
            ui.koniec.wybierz()
        elif k == viz.KEY_ESCAPE:
            do_menu()
        elif k == 'r':
            reset_gry()
        return
    if k == viz.KEY_ESCAPE:
        if dziennik.otwarty or stan['trzymany']:
            wstecz()
        elif t == 'gra':
            otworz_pauze()
        else:
            przerwij()
        return
    if k == ' ':
        if t == 'gra' and not stan['trzymany'] and not dziennik.otwarty and not stan['skok_h'] and not stan['skok_v']:
            stan['skok_v'] = 4.3                       # skok (ok. 70 cm)
    elif k == 't':
        if globals().get('started') is not None:
            test_marker()
    elif k == 'e':
        if not stan['trzymany']:
            koniec_sesji()
    elif k == 'r':
        reset_gry()
    elif k == 'm':
        dzw.wyciszony = not dzw.wyciszony
        log('Dźwięk:', 'wyciszony' if dzw.wyciszony else 'włączony')
    elif k == 'f':
        akcja()
    elif k == viz.KEY_HOME:
        home()

def klawisz_vr(k):
    t = stan['tryb']
    if k in (viz.KEY_RETURN,) and t in ('tytul', 'menu'):
        stan['tryb'] = 'menu'
        rozpocznij()
    elif k == viz.KEY_ESCAPE:
        if dziennik.otwarty or stan['trzymany']:
            wstecz()
        elif t in ('gra', 'koniec'):
            request_exit() if t == 'koniec' else przerwij()
        else:
            request_exit()
    elif k == 'f':
        akcja()
    elif k == 'q':
        wstecz()
    elif k == 'e':
        koniec_sesji()
    elif k == 'r':
        reset_gry()
    elif k == 't' and globals().get('started') is not None:
        test_marker()
    elif k == 'm':
        dzw.wyciszony = not dzw.wyciszony

@zapis_bledow
def klawisz_puszczony(k):
    klawisze.discard(nazwa_klawisza(k))

@zapis_bledow
def mysz_ruch(e):
    if not stan.get('mysz_ok'):
        stan['mysz_ok'] = True
        check(hasattr(e, 'dx') and hasattr(e, 'dy'), 'zdarzenie myszy ma dx i dy')
    stan['mysz_xy'] = (getattr(e, 'x', 0.0) * ekran.w, ekran.h - getattr(e, 'y', 0.0) * ekran.h)
    dx, dy = getattr(e, 'dx', 0.0), getattr(e, 'dy', 0.0)
    if not DESK:
        return
    t = stan['tryb']
    if t in ('menu', 'pauza'):
        (ui.menu if t == 'menu' else ui.pauza).mysz(*stan['mysz_xy'])
        if stan['lpm']:                             # przeciąganie suwaka
            lista = ui.menu if t == 'menu' else ui.pauza
            p = lista.pozycje[lista.fokus]
            if p.suwak and p.trafiony(*stan['mysz_xy']):
                lista.klik(*stan['mysz_xy'])
        return
    if t != 'gra':
        return
    # Dokumentacja Vizarda: dx i dy są w surowych jednostkach myszy. Web: .0022 rad na piksel x czułość.
    f = stan['trzymany']
    if f is not None:
        if stan['lpm'] and stan['anim_podn'] >= 1 and not dziennik.otwarty:
            stan['auto'] = False
            stan['obracal'] = True
            stan['ogl_y'] += math.degrees(dx * .01)
            stan['ogl_x'] = clamp(-86, stan['ogl_x'] - math.degrees(dy * .01), 86)
        return
    k = .126 * ust['czulosc']
    gracz['yaw'] = (gracz['yaw'] + clamp(-40, dx, 40) * k + 180) % 360 - 180
    gracz['pitch'] = clamp(-77, gracz['pitch'] - clamp(-40, dy, 40) * k, 77)

@zapis_bledow
def mysz_wcisnieta(przycisk):
    if przycisk == viz.MOUSEBUTTON_RIGHT:
        if teleport_mysz is not None:
            teleport_mysz.start()
        return
    if przycisk != viz.MOUSEBUTTON_LEFT:
        return
    if teleport_mysz is not None and teleport_mysz.celuje:
        teleport_mysz.anuluj('LPM')                   # klik lewym w trakcie celowania przerywa, nie kopie
        return
    stan['lpm'] = True
    stan['lpm_nowy'] = True
    if not DESK:
        return
    mx, my = stan['mysz_xy']
    t = stan['tryb']
    if t == 'tytul':
        wejdz_do_menu()
    elif t == 'menu':
        ui.menu.klik(mx, my)
    elif t == 'pauza':
        ui.pauza.klik(mx, my)
    elif t == 'napisy':
        zamknij_napisy()
    elif t == 'sterowanie':
        dzw.graj('klik', .8, 'ui')
        zamknij_sterowanie()
    elif t == 'koniec':
        ui.koniec.klik(mx, my)
    elif t == 'gra':
        if dziennik.otwarty:
            ui.dziennik.klik(mx, my)
        elif stan['trzymany'] is not None:
            x, y, w, h = ui.a_zb_xywh
            if x <= mx <= x + w and y <= my <= y + h:
                otworz_dziennik()
            x, y, w, h = ui.a_od_xywh
            if x <= mx <= x + w and y <= my <= y + h and stan['anim_podn'] >= .6:
                odloz()

@zapis_bledow
def mysz_puszczona(przycisk):
    if przycisk == viz.MOUSEBUTTON_LEFT:
        stan['lpm'] = False
    elif przycisk == viz.MOUSEBUTTON_RIGHT and teleport_mysz is not None:
        teleport_mysz.pusc()

@zapis_bledow
def kolko(kier):
    if stan['trzymany'] is not None and not dziennik.otwarty:
        stan['zoom'] = clamp(-.4, stan['zoom'] + (.08 if kier > 0 else -.08), .55)

viz.callback(viz.KEYDOWN_EVENT, klawisz_wcisniety)
viz.callback(viz.KEYUP_EVENT, klawisz_puszczony)
viz.callback(viz.MOUSE_MOVE_EVENT, mysz_ruch)
viz.callback(viz.MOUSEDOWN_EVENT, mysz_wcisnieta)
viz.callback(viz.MOUSEUP_EVENT, mysz_puszczona)
viz.callback(viz.MOUSEWHEEL_EVENT, kolko)

# ----- Gogle: kontroler (grip kopie, X akcja, Y wstecz; A, B, spust w stopce) -----
class WejscieVR:
    def __init__(self):
        self.poprz = {}
        self.ostrzezono = set()
    def stan_przycisku(self, reka, nazwa):
        try:
            r = display[1].getRightHand() if reka == 'P' else display[1].getLeftHand()
            return bool(r is not None and r.getInputState(getattr(display[1], nazwa)))
        except Exception as exc:
            if nazwa not in self.ostrzezono:
                self.ostrzezono.add(nazwa)
                print('Przycisk niedostępny / Button unavailable:', nazwa, exc)
            return False
    def nowe(self, reka, nazwa):
        teraz = self.stan_przycisku(reka, nazwa)
        bylo = self.poprz.get(nazwa, True)
        self.poprz[nazwa] = teraz
        return teraz and not bylo

vr_wejscie = WejscieVR() if not DESK else None

def miejsce_ok(x, z):
    # Czy da się tu stanąć po teleporcie (mysz i gogle): na wyspie i nie w wodzie, z dala od granicy, przy której
    # ruch() zawraca gracza, nie w przeszkodzie (okręgi KOLIZJE mają już promień gracza), nie w kopcu ani w dole,
    # nie na odłożonym znalezisku.
    if math.hypot(x, z) > R_WYSPY * .93 - .3 or wysokosc(x, z) <= .15:
        return False
    if any(math.hypot(kx - x, kz - z) < kr for kx, kz, kr, _ in KOLIZJE):
        return False
    for f in ZNALEZISKA:
        if f['stan'] in ('zakopany', 'odkopywany') and math.hypot(f['x'] - x, f['z'] - z) < 1.3:
            return False
        if f['stan'] == 'odlozony' and f['miejsce'] and math.hypot(f['miejsce'][0] - x, f['miejsce'][1] - z) < .8:
            return False
    return True

class Teleport:
    # Teleport w goglach (prośba prowadzącego): wychyl gałkę prawego kontrolera albo jej dotknij, celuj w piasek,
    # klik gałką (THUMBSTICK_BUTTON) przenosi w miejsce znacznika. Obracasz się fizycznie, w goglach.
    # Przesunięcie świata względem pokoju trzyma `self.p`; nakładamy je na link głowy i kontrolerów.
    ZASIEG = 14.0
    def __init__(self):
        self.xr = display[1]
        self.p = [START[0], wysokosc(*START), START[1]]
        self.linki = [display[4]]
        self.reka = proba('sensor prawej ręki', self.xr.getRightHand)
        for uzytkownik, sensor in (('USER_HAND_RIGHT', self.reka), ('USER_HAND_LEFT', proba('sensor lewej ręki', self.xr.getLeftHand))):
            if sensor is None or not hasattr(self.xr, uzytkownik):
                continue
            m = proba('model kontrolera ' + uzytkownik, self.xr.ControllerModel, getattr(self.xr, uzytkownik))
            if m is not None:
                l = proba('link kontrolera', viz.link, sensor, m)
                if l is not None:
                    self.linki.append(l)
        self.znacznik = viz.addTexQuad()
        if TEX['blysk']:
            self.znacznik.texture(TEX['blysk'])
        self.znacznik.color([.55, .95, 1.0])
        self.znacznik.setScale([.9, .9, 1])
        self.znacznik.disable(viz.LIGHTING)
        proba('znacznik bez zapisu głębi', self.znacznik.disable, viz.DEPTH_WRITE)
        self.znacznik.visible(viz.OFF)
        viz.startLayer(viz.LINES)
        viz.vertexColor(.55, .95, 1.0)
        viz.vertex(0, 0, 0)
        viz.vertex(0, 0, 1)
        self.promien = viz.endLayer()
        self.promien.disable(viz.LIGHTING)
        proba('grubość promienia', self.promien.lineWidth, 3)
        self.promien.visible(viz.OFF)
        self.cel = None
        self.zrzut = False
        self.zastosuj()
    def zastosuj(self):
        for l in self.linki:
            proba('przesunięcie linku VR', l.setOffset, list(self.p))
        log('Teleport: świat przesunięty do (%.1f, %.1f, %.1f)' % tuple(self.p))
    def do_swiata(self, lok):
        return [lok[0] + self.p[0], lok[1] + self.p[1], lok[2] + self.p[2]]
    def celuj(self):
        # Promień z prawej ręki w dół do piasku: krok 10 cm, aż punkt zejdzie pod teren.
        if self.reka is None:
            return None
        try:
            start = self.do_swiata(self.reka.getPosition())
            fw = self.reka.getMatrix().getForward()
        except Exception as exc:
            proba('pozycja prawej ręki', lambda: (_ for _ in ()).throw(exc))
            return None
        k = [fw[0], fw[1] - .25, fw[2]]                    # lekki łuk w dół, łatwiej trafić w piasek
        dl = math.sqrt(sum(v * v for v in k)) or 1
        k = [v / dl for v in k]
        for i in range(1, int(self.ZASIEG / .1)):
            t = i * .1
            x, y, z = start[0] + k[0] * t, start[1] + k[1] * t, start[2] + k[2] * t
            g = wysokosc(x, z)
            if y <= g:
                return start, [x, g, z], miejsce_ok(x, z)
        return start, [start[0] + k[0] * self.ZASIEG, start[1] + k[1] * self.ZASIEG, start[2] + k[2] * self.ZASIEG], False
    def klatka(self):
        if stan['tryb'] != 'gra' or stan['trzymany'] is not None or dziennik.otwarty:
            self.znacznik.visible(viz.OFF)
            self.promien.visible(viz.OFF)
            return
        celuje = (vr_wejscie.stan_przycisku('P', 'CONTROLLER_THUMBSTICK_TOUCH') or vr_wejscie.stan_przycisku('P', 'CONTROLLER_THUMBSTICK_UP'))
        klik = vr_wejscie.nowe('P', 'CONTROLLER_THUMBSTICK_BUTTON')
        wynik = self.celuj() if (celuje or klik) else None
        if wynik is None:
            self.znacznik.visible(viz.OFF)
            self.promien.visible(viz.OFF)
            return
        start, pkt, ok = wynik
        kol = [.55, .95, 1.0] if ok else [1.0, .45, .35]
        self.promien.visible(viz.ON)
        proba('promień: początek', self.promien.setVertex, 0, start)
        proba('promień: koniec', self.promien.setVertex, 1, pkt)
        self.promien.color(kol)
        self.znacznik.visible(viz.ON if ok else viz.OFF)
        self.znacznik.setPosition([pkt[0], pkt[1] + .03, pkt[2]])
        self.znacznik.setEuler([0, 90, 0])
        if klik and ok:
            self.skocz(pkt)
    def skocz(self, pkt):
        # Głowa ma zostać nad wskazanym punktem: odejmujemy jej położenie w pokoju (x, z).
        glowa = proba('pozycja głowy', viz.MainView.getPosition) or self.p
        dx, dz = glowa[0] - self.p[0], glowa[2] - self.p[2]
        self.p = [pkt[0] - dx, pkt[1], pkt[2] - dz]
        self.zastosuj()
        dzw.graj('krok_suchy', 1.2, 'master', 0, losowo=True)
        log('Teleport do (%.1f, %.1f)' % (pkt[0], pkt[2]))
    def na_start(self):
        self.p = [START[0], wysokosc(*START), START[1]]
        self.zastosuj()

teleport = None
if not DESK:
    for _nazwa in ('CONTROLLER_SQUEEZE_BUTTON', 'CONTROLLER_X_BUTTON', 'CONTROLLER_Y_BUTTON', 'CONTROLLER_A_BUTTON', 'CONTROLLER_B_BUTTON',
                   'CONTROLLER_TRIGGER_BUTTON', 'CONTROLLER_THUMBSTICK_BUTTON', 'CONTROLLER_THUMBSTICK_TOUCH', 'CONTROLLER_THUMBSTICK_UP'):
        check(hasattr(display[1], _nazwa), 'OpenXR zna przycisk ' + _nazwa)
    teleport = Teleport()

class TeleportMysz:
    # Teleport na monitorze: przytrzymaj prawy przycisk myszy (PPM), celuj celownikiem w piasek, puść.
    # Działa tylko przy wolnym chodzeniu (mozna()); każda zmiana stanu w trakcie celowania przerywa celowanie,
    # a przeniesienie robi krótkie wyciemnienie, w którego połowie zmienia się pozycja.
    ZASIEG = 12.0
    CZAS = .32
    def __init__(self):
        self.celuje = False
        self.ok = False
        self.cel = None
        self.anim = None
        self.blokada_do = 0.0
        self.znacznik = viz.addTexQuad()
        if TEX['pierscien']:
            self.znacznik.texture(TEX['pierscien'])
        self.znacznik.disable(viz.LIGHTING)
        self.znacznik.disable(viz.CULL_FACE)
        proba('znacznik teleportu bez zapisu głębi', self.znacznik.disable, viz.DEPTH_WRITE)
        self.znacznik.visible(viz.OFF)
    def mozna(self):
        return (stan['tryb'] == 'gra' and stan['przelot'] is None and stan['etap'] not in (None, 'koniec')
                and stan['trzymany'] is None and not dziennik.otwarty and not stan['lpm']
                and stan['skok_h'] == 0 and stan['skok_v'] == 0 and self.anim is None)
    def start(self):
        if not self.mozna() or stan['czas'] < self.blokada_do:
            return
        self.celuje = True
        self.ok, self.cel = False, None
        log('Teleport: celowanie')
    def anuluj(self, powod):
        if self.celuje:
            log('Teleport: celowanie przerwane (%s)' % powod)
        self.celuje = False
        self.ok, self.cel = False, None
        self.znacznik.visible(viz.OFF)
    def pusc(self):
        if not self.celuje:
            return
        ok, cel = self.ok and self.mozna(), self.cel
        self.celuje = False
        self.znacznik.visible(viz.OFF)
        if not ok or cel is None:
            log('Teleport: nie tutaj')
            return
        self.anim = {'t': 0.0, 'cel': cel, 'przeniesiony': False}
    def trafienie(self):
        # Promień z oczu w stronę celownika, krok 10 cm, do pierwszego punktu pod piaskiem.
        oko = viz.MainView.getPosition()
        fw = viz.MainView.getMatrix().getForward()
        if fw[1] > -.02:
            return None                                   # patrzysz w niebo albo w horyzont
        for i in range(8, int(self.ZASIEG / .1) + 1):
            t = i * .1
            x, y, z = oko[0] + fw[0] * t, oko[1] + fw[1] * t, oko[2] + fw[2] * t
            if y <= wysokosc(x, z):
                return x, z
        return None
    def zaslona(self):
        if self.anim is None:
            return 0.0
        return .8 * math.sin(math.pi * min(1.0, self.anim['t'] / self.CZAS))
    def klatka(self, dt):
        a = self.anim
        if a is not None:
            a['t'] += dt
            if not a['przeniesiony'] and a['t'] >= self.CZAS / 2:
                a['przeniesiony'] = True
                x, z = a['cel']
                if stan['tryb'] == 'gra' and miejsce_ok(x, z):          # stan mógł się zmienić w trakcie wyciemnienia
                    gracz['x'], gracz['z'] = x, z
                    stan['skok_h'] = stan['skok_v'] = 0.0
                    stan['pol_krok'] = None
                    dzw.graj('krok_suchy', 1.3, 'master', 0, losowo=True)
                    dodaj_slad(gracz['yaw'])
                    log('Teleport do (%.1f, %.1f)' % (x, z))
            if a['t'] >= self.CZAS:
                self.anim = None
                self.blokada_do = stan['czas'] + .25           # czas gry (viz.tick), jak reszta animacji
        if not self.celuje:
            return
        if not self.mozna():
            self.anuluj('zmiana stanu gry')
            return
        pkt = self.trafienie()
        if pkt is None:
            self.ok, self.cel = False, None
            self.znacznik.visible(viz.OFF)
            return
        x, z = pkt
        self.ok, self.cel = miejsce_ok(x, z), (x, z)
        s = .9 + .08 * math.sin(time.monotonic() * 6)
        self.znacznik.setPosition([x, wysokosc(x, z) + .04, z])
        self.znacznik.setEuler([0, 90, 0])
        self.znacznik.setScale([s, s, 1])
        self.znacznik.color([.55, .95, 1.0] if self.ok else [1.0, .45, .35])
        self.znacznik.visible(viz.ON)

teleport_mysz = TeleportMysz() if DESK else None

def kopanie_wcisniete():
    if not DESK:
        return vr_wejscie.stan_przycisku('P', 'CONTROLLER_SQUEEZE_BUTTON')
    return stan['lpm']

# =================== Diagnostyka (K, L, N z DEBUG) ===================
def puls_stanu():
    oko = viz.MainView.getPosition()
    fps = '%.0f' % (1.0 / max(viz.getFrameElapsed(), 1e-6))
    znal = ' '.join('%d:%s%s' % (f['id'], f['stan'][:4], ' %d%%' % int(f['postep'] / .7 * 100) if f['stan'] == 'odkopywany' else '') for f in ZNALEZISKA)
    log('STAN tryb=%s etap=%s t=%.0fs oko=(%.1f, %.1f, %.1f) yaw=%.0f pitch=%.0f trzymany=%s dziennik=%s fps=%s | %s' % (
        stan['tryb'], stan['etap'], czas_sesji(), oko[0], oko[1], oko[2], gracz['yaw'], gracz['pitch'],
        stan['trzymany'] and stan['trzymany']['id'], dziennik.otwarty, fps, znal))

def stan_gry():
    puls_stanu()
    for f in ZNALEZISKA:
        log('  znalezisko %d %s: stan=%s postep=%.2f sekret=%s czytane=%s miejsce=%s poz=%s' % (
            f['id'], f['typ'], f['stan'], f['postep'], f['sekret_znany'], f['przeczytany'], f['miejsce'],
            [round(v, 2) for v in f['uchwyt'].getPosition(viz.ABS_GLOBAL)]))
    log('  modele GLB: %d, bez oświetlenia: %s, przeszkód: %d, nieudane checki: %d' % (len(MODELE_GLB), GLB_BEZ_SWIATLA, len(KOLIZJE), len(_nieudane_checki)))

def przelacz_swiatlo_glb():
    global GLB_BEZ_SWIATLA
    GLB_BEZ_SWIATLA = not GLB_BEZ_SWIATLA
    for m in MODELE_GLB:
        if GLB_BEZ_SWIATLA:
            m.disable(viz.LIGHTING, op=viz.OP_OVERRIDE)
        else:
            m.enable(viz.LIGHTING, op=viz.OP_OVERRIDE)
    log('L: modele GLB %s oświetlenia (%d modeli)' % ('BEZ' if GLB_BEZ_SWIATLA else 'Z', len(MODELE_GLB)))

def teleport_do_kopca():
    if not DESK or stan['tryb'] != 'gra':
        return
    zostale = [f for f in ZNALEZISKA if f['stan'] in ('zakopany', 'odkopywany')]
    if not zostale:
        log('N: wszystkie znaleziska wykopane')
        return
    f = zostale[0]
    gracz.update(x=f['x'], z=f['z'] - 1.8, yaw=0.0, pitch=35.0)
    log('N: teleport do kopca %d (%s)' % (f['id'], f['typ']))

# =================== Klatka gry ===================
def przebieg(dt):
    p = stan['przelot']
    if stan['tryb'] == 'przelot' and p and 'zejscie' in p:
        z = p['zejscie']
        z['t'] = min(1.0, z['t'] + dt / ZEJSCIE)
        g = 1 - (1 - z['t']) ** 3
        e = [z['od_e'][0] + kat_roznica(z['od_e'][0], z['do_e'][0]) * g, lerp(z['od_e'][1], z['do_e'][1], g), 0]
        ustaw_kamere(lerp3(z['od_p'], z['do_p'], g), e)
        if z['t'] >= 1:
            wejscie_do_gry()
        return
    if stan['tryb'] == 'przelot' and p:
        p['t'] += dt
        if p['ujecie'] < 0 and p['t'] < WEJSCIE:                 # płynny przelot z menu do pierwszego ujęcia
            u = UJECIA[0]
            e = p['t'] / WEJSCIE
            g = 4 * e ** 3 if e < .5 else 1 - (-2 * e + 2) ** 3 / 2
            do_e = euler_na(u['od'], u['cel'])
            ustaw_kamere(lerp3(p['od_p'], u['od'], g), [p['od_e'][0] + kat_roznica(p['od_e'][0], do_e[0]) * g, lerp(p['od_e'][1], do_e[1], g), 0])
            if p['t'] > WEJSCIE * .55 and not p['napis']:
                p['napis'] = True
                kino_napis(u['tekst'])
            return
        if p['ujecie'] < 0 or p['t'] >= UJECIA[p['ujecie']]['sek']:
            z_menu = p['ujecie'] < 0
            p['ujecie'] += 1
            p['t'] = 0.0
            if p['ujecie'] >= len(UJECIA):
                koniec_samouczka()
                return
            if not z_menu:
                dzw.graj('ciecie', 1.0, 'ui')
                kino_napis(UJECIA[p['ujecie']]['tekst'])
            log('Ujęcie samouczka', p['ujecie'] + 1)
        u = UJECIA[p['ujecie']]
        poz = lerp3(u['od'], u['do'], p['t'] / u['sek'])
        ustaw_kamere(poz, euler_na(poz, u['cel']))
        return
    if stan['tryb'] != 'gra':
        return
    t = czas_sesji()
    te = t - stan['t_etapu']
    etap = stan['etap']
    if etap == 'wprowadzenie':
        if te >= T_INTRO:
            do_cwiczenia()
    elif etap == 'cwiczenie' and not stan['trzymany'] and (t >= T_LIMIT_CWICZENIA or (stan['wszystkie_od'] and time.monotonic() - stan['wszystkie_od'] > 2.5)):
        do_refleksji()
    elif etap == 'refleksja' and te >= T_REFLEKSJA and not stan['trzymany']:
        do_outro()
    elif etap == 'outro' and te >= T_OUTRO and not stan['trzymany']:
        koniec_sesji()
        return
    if DESK:
        znal = len([f for f in ZNALEZISKA if f['stan'] == 'odlozony'])
        ui.h_licz.tekst(str(znal))
        ui.h_z.tekst('/ %d' % len(ZNALEZISKA))
        ui.h_czas.tekst('%d:%02d' % (int(t // 60), int(t % 60)))

def gra_klatka(dt, czas):
    # Kopanie, cel, podpowiedzi (web: pętla renderera, część „tryb === gra”).
    kopie = False
    kontekst = None
    f = stan['trzymany']
    if f is None and not dziennik.otwarty:
        if DESK:
            ruch(dt)
        if stan['etap'] in ('wprowadzenie', 'cwiczenie'):
            c = cel_kopiec()
            if c is not None:
                if c['postep'] < .7 and kopanie_wcisniete():
                    kop(c, dt)
                    kopie = True
                if c['postep'] >= .7:
                    kontekst = ('Coś tu jest. [F] albo kliknięcie podnosi znalezisko.' if DESK else 'Coś tu jest. X podnosi znalezisko.', 'odkopane')
                    if DESK and stan['lpm_nowy']:
                        podnies(c)
                        kontekst = None
                elif kopanie_wcisniete():
                    kontekst = ('Kopiesz… %d%%' % int(c['postep'] / .7 * 100), 'kopanie')
                else:
                    kontekst = ('Przytrzymaj [LPM], żeby kopać.' if DESK else 'Przytrzymaj grip, żeby kopać.', 'kopiec')
        if stan['trzymany'] is None and kontekst is None:
            o = cel_odlozony()
            if o is not None:
                kontekst = ('%s. %s weź do ręki i obejrzyj jeszcze raz.' % (o['tytul'], '[F]' if DESK else 'X:'), 'odlozony%d' % o['id'])
    elif DESK:
        viz.MainView.setEuler([gracz['yaw'], gracz['pitch'], 0])
    stan['lpm_nowy'] = False
    dzw.petla_do('kopanie', .25 / .35 if kopie else 0.0, .08)
    if dziennik.otwarty or stan['trzymany']:
        pomoc('')
    elif teleport_mysz is not None and teleport_mysz.celuje:
        pomoc('Puść [PPM], żeby się przenieść.' if teleport_mysz.ok else 'Tu nie można stanąć. Wyceluj w piasek.', 'teleport')
    elif stan['etap'] in ('refleksja', 'outro') and stan.get('kino_tekst'):
        pomoc(stan['kino_tekst'])
    elif kontekst:
        pomoc(*kontekst)
    else:
        w = biezaca_wskazowka()
        pomoc(w['tekst'] if w else '')
    return kopie

def akcja_klatka():
    if not DESK:
        return
    f = stan['trzymany']
    on = stan['tryb'] == 'gra' and f is not None and not dziennik.otwarty and stan['anim_podn'] >= .6
    if on and stan['akcja_dla'] is not f:
        stan['akcja_dla'] = f
        dzw.graj('pomoc', 1.0, 'ui')
    if f is None:
        stan['akcja_dla'] = None
    ui.a_v.do(1.0 if on else 0.0, .5)
    ui.a_obr_v.do(0.0 if stan['obracal'] else 1.0, .5)

def dzwiek_klatka(czas, dt):
    # Fale co ok. 8 s: szczyt generowanej fali = uderzenie nagranej; mewy co 12-37 s (web: dzwiekKlatka).
    if stan['nast_mewa'] is None:
        stan['nast_mewa'] = czas + 10 + random.random() * 15
    fala = .5 + .5 * math.sin(czas * .78)
    blisko = smooth(.45, .9, math.hypot(gracz['x'], gracz['z']) / R_WYSPY) if stan['tryb'] == 'gra' else .7
    if stan['poprz_fala'] < .97 <= fala:
        dzw.graj('fala', .25 + .45 * blisko, 'master', (random.random() - .5) * .8, losowo=True)
    stan['poprz_fala'] = fala
    if czas > stan['nast_mewa']:
        stan['nast_mewa'] = czas + 12 + random.random() * 25
        dzw.graj('mewa', .12 + random.random() * .14, 'master', (random.random() - .5) * 1.6, losowo=True)
    tlo = dzw.petle.get('tlo')
    if tlo is not None:
        tlo[1] = .55 + .25 * fala ** 2                           # tło lekko oddycha razem z falą
    dzw.klatka(dt)

def swiat_klatka(czas, dt):
    for p in PALMY:                                             # wiatr: palma lekko się kołysze
        w = math.sin(czas * .6 + p['faza']) * .5 + math.sin(czas * 1.7 + p['faza'] * 2) * .2
        p['n'].setEuler([p['yaw'], math.degrees(math.sin(czas * .9 + p['faza']) * .006), math.degrees(w * .012)])
    if statek2 is not None:
        p = statek2.getPosition()
        statek2.setPosition([p[0], -2.2 + .25 * math.sin(czas * .4), p[2]])
        statek2.setEuler([statek2.yaw, 0, math.degrees(.02 * math.sin(czas * .33))])
    if statek is not None:
        p = statek.getPosition()
        statek.setPosition([p[0], -2.6 + .18 * math.sin(czas * .55), p[2]])
        statek.setEuler([statek.yaw, math.degrees(.01 * math.sin(czas * .31 + 1)), math.degrees(.025 * math.sin(czas * .42))])
    for f in ZNALEZISKA:                                        # błysk nad kopcem pulsuje
        if f['stan'] in ('zakopany', 'odkopywany'):
            s = .35 + .3 * max(0.0, math.sin(czas * 2 + f['id'] * 2)) ** 4
            f['blysk'].setScale([s * 1.6, s * 1.6, 1])
    pf = .5 + .5 * math.sin(czas * .8)                          # piana podchodzi i cofa się
    piana.setScale([1 + .012 * pf, 1, 1 + .012 * pf])
    piana.alpha(.25 + .35 * pf)
    if bohater:
        oddech = .5 + .5 * math.sin(czas * 1.3)
        bohater['aura'].alpha(.45 + .35 * oddech)
        if bohater['wieko'] is not None:
            proba('wieko skrzyni', bohater['wieko'].setEuler, [0, -math.degrees(-.32 - .05 * math.sin(czas * .9)), 0])

@zapis_bledow
def klatka():
    dt = min(viz.getFrameElapsed(), .1)
    czas = viz.tick()
    stan['czas'] = czas
    t = stan['tryb']
    if t == 'tytul' and not stan['tytul_gotowy'] and time.monotonic() - stan['tytul_od'] > 1.4 + 1.2:
        stan['tytul_gotowy'] = True
        if DESK:
            ui.ty_nac_v.do(1.0, 1.2)
        log('Ekran tytułowy gotowy: naciśnij dowolny klawisz')
    if stan['rozpocznij_o'] and time.monotonic() >= stan['rozpocznij_o']:
        stan['rozpocznij_o'] = None
        rozpocznij()
    przebieg(dt)
    if DESK and t in ('tytul', 'menu', 'napisy', 'koniec') or (t == 'sterowanie' and stan['ster_powrot'] == 'menu'):
        if DESK:
            kamera_intro(czas, dt)
    if t == 'gra' or (t == 'koniec' and False):
        gra_klatka(dt, czas)
    trzymany_klatka(dt, czas)
    if teleport is not None:
        teleport.klatka()
    if teleport_mysz is not None:
        teleport_mysz.klatka(dt)
    if not DESK and t == 'gra':
        if vr_wejscie.nowe('L', 'CONTROLLER_X_BUTTON'):
            akcja()
        if vr_wejscie.nowe('L', 'CONTROLLER_Y_BUTTON'):
            wstecz()
    akcja_klatka()
    ruch_podp_klatka()
    animacje_klatka(dt)
    czastki_klatka(dt)
    aury_klatka(dt)
    slady_klatka()
    swiat_klatka(czas, dt)
    dzwiek_klatka(czas, dt)
    if DESK:
        ui.rysuj(dt)
    if czas - stan['puls'] >= 5:
        stan['puls'] = czas
        puls_stanu()

# Start: muzyka od ekranu tytułowego, tło wyspy cały czas (web: bramka() po wczytaniu).
dzw.petla_do('muzyka', GLOS_MUZYKI, 4)
dzw.petla_do('tlo', 1.0, 2.5)
if DESK:
    mysz_gra(False)
    poza_kamery(0, 0)
else:
    stan['tryb'] = 'menu'
    kino3d('Wyspa odkryć\nA albo ENTER: start     ESC: wyjście')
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
    klatka()
    buttons.update()
    if started is not None and stan['tryb'] != 'pauza' and time.monotonic() - started >= SESSION_SECONDS:
        koniec_sesji()

def vr_start():
    if stan['tryb'] in ('tytul', 'menu'):
        stan['tryb'] = 'menu'
        rozpocznij()

buttons = ControllerButtons(display, [
    ('CONTROLLER_A_BUTTON',vr_start),
    ('CONTROLLER_TRIGGER_BUTTON',test_marker),
    ('CONTROLLER_B_BUTTON',koniec_sesji),
])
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

viz.callback(viz.EXIT_EVENT,on_exit)
vizact.onupdate(0,update)
print('Tytuł: dowolny klawisz | Menu: strzałki, ENTER, ESC wyjście | Gra: WASD, mysz, LPM kop, F, SPACJA skok, T TEST, E END, R RESET, ESC pauza')
ladowanie('koniec ładowania, ekran tytułowy')
if _nieudane_checki:
    _do_logu('[PODSUMOWANIE] nieudane checki: %d\n  - %s' % (len(_nieudane_checki), '\n  - '.join(_nieudane_checki)))
else:
    _do_logu('[PODSUMOWANIE] wszystkie checki przy ładowaniu OK')
