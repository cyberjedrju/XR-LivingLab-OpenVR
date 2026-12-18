[English version](../en/README.md)

# Strumień spokoju

Wersja beta 0.2 (zajęcia 3). Około 5-minutowe doświadczenie VR z uważnym oddechem (MBCT) nad leśnym strumieniem.

## Autorstwo i cytowanie
- Autorka: Daria Jabłczyńska
- Rok powstania: 2026
- Tytuł projektu: Strumień spokoju
- Adres oryginalnego projektu: https://github.com/gpVRLABippas/XR-LivingLab-OpenVR
- Licencja kodu: GPL-3.0
- Preferowany sposób cytowania: Jabłczyńska, D. (2026). *Strumień spokoju* [Doświadczenie VR, beta 0.2]. XR Living Lab, IP PAN. https://github.com/DariaJablczynska111/XR-LivingLab-OpenVR/tree/daria-vr-project
- Wkład własny i wcześniejsze prace: scena (pomost, strumień, drzewa, liście) pochodzi z przykładu `examples/leaves_on_stream`, a obsługa wyświetlania i markerów BIOPAC z `template/main.py` (XR Living Lab, GPL-3.0). Wkład własny obejmuje koncepcję ćwiczenia, sekwencję trzech etapów, kulę oddechu z rytmem 4/6, notowanie rozproszeń za pomocą liścia, teksty instrukcji, zmianę koloru nieba na końcu sesji, proceduralne dźwięki, pauzę, reset i log markerów.

Autorzy zachowują prawa autorskie do własnego wkładu. Zobacz [zasady współpracy i autorstwa](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/pl/ZASADY_WSPOLPRACY.md).

## Cel i mechanizm psychologiczny
**Cel:** chwilowe wyciszenie i zmniejszenie napięcia przez ćwiczenie powracania uwagi do oddechu.

**Mechanizm (MBCT, uważny oddech i powrót do kotwicy):**
1. **Kotwica uwagi.** Pulsująca kula nad wodą to wizualna kotwica oddechu. Rośnie przez 4 s (wdech) i maleje przez 6 s (wydech), co daje około 6 oddechów na minutę. Wydłużony wydech sprzyja aktywacji przywspółczulnej. Rytm jest propozycją, a nie wymogiem: instrukcja wprost pozwala oddychać po swojemu.
2. **Zauważanie rozproszeń bez oceniania.** Gdy uczestniczka zauważy, że myśl odciągnęła jej uwagę, naciska SPACJĘ lub spust. Na wodę spada wtedy złoty liść i odpływa z nurtem, a komunikat zachęca do łagodnego powrotu do kuli. Celem jest ćwiczenie samego momentu zauważenia i powrotu (metapoznawcza świadomość, decentracja), a nie „utrzymanie skupienia”. Liczba rozproszeń nie jest pokazywana ani oceniana.
3. **Ugruntowanie na końcu.** Zakończenie kieruje uwagę na ciało, kontakt z podłożem i pomieszczenie, żeby ułatwić bezpieczny powrót.

## Źródła naukowe
- Segal, Z. V., Williams, J. M. G., Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press.
- Zaccaro, A. i in. (2018). How breath-control can change your life: a systematic review on psycho-physiological correlates of slow breathing. *Frontiers in Human Neuroscience*, 12, 353.
- Lehrer, P. M., Gevirtz, R. (2014). Heart rate variability biofeedback: how and why does it work? *Frontiers in Psychology*, 5, 756.
- Katalog ćwiczeń XR Living Lab: [katalog_cwiczen_psychologicznych.md](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/pl/katalog_cwiczen_psychologicznych.md), propozycja 5 „Powrót do kotwicy”.

## Element artystyczny i jego funkcja
- **Pastelowy, uproszczony pejzaż** (zieleń, błękit, ciepłe brązy, geometryczne drzewa low-poly) zamiast fotorealizmu. Ogranicza nadmiar bodźców i nadaje scenie charakter malowanego obrazu.
- **Kula oddechu** jako minimalistyczna forma świetlna. Jej półprzezroczystość pulsuje razem z rozmiarem, więc rytm widać nawet w peryferyjnym polu widzenia.
- **Liść jako metafora.** Złoty liść niesiony nurtem obrazuje myśl, którą można zauważyć i puścić.
- **Zmiana światła.** W zakończeniu niebo przechodzi powoli z chłodnego w ciepły odcień, co wizualnie domyka sesję.
- **Pejzaż dźwiękowy.** Szum strumienia (pętla) i cichy dzwonek przy zmianie etapu.

## Procedura i czas trwania
Łącznie **300 s czasu aktywnego** (pauza zatrzymuje licznik).

| Etap | Czas | Co widzi / słyszy uczestniczka | Co robi |
|---|---|---|---|
| Ekran startowy | dowolnie | Tytuł, krótki opis, sterowanie | Siada wygodnie, ENTER lub A |
| 1. Wprowadzenie | 0–30 s | Instrukcja: kula jako kotwica, liść przy rozproszeniu, jak przerwać | Słucha i czyta |
| 2. Orientacja | 30–90 s | Komunikaty o kolorach, dźwiękach i ułożeniu ciała; kula zaczyna lekko pulsować | Rozgląda się, zauważa otoczenie |
| 3. Ćwiczenie | 90–270 s | Kula w rytmie 4 s wdech / 6 s wydech, napis „wdech/wydech”, zmieniające się podpowiedzi | Oddycha z kulą lub po swojemu; przy rozproszeniu SPACJA lub spust, liść odpływa |
| 4. Zakończenie | 270–300 s | Kula gaśnie, niebo robi się cieplejsze, pytania refleksyjne | Wraca uwagą do ciała i pomieszczenia |
| Koniec | po 300 s | „Dziękuję. Ćwiczenie zakończone.” | R: od nowa, ESC: wyjście |

Przy każdej zmianie etapu rozbrzmiewa cichy dzwonek.

## Sterowanie w trybie desktop i VR
| Akcja | Klawiatura | Kontroler (prawy) |
|---|---|---|
| Start sesji | ENTER | A |
| Zauważam rozproszenie (liść) | SPACJA | spust |
| Pauza / wznowienie | P | B |
| Przerwij i zacznij od nowa | R | – |
| Bezpieczne wyjście | ESC | – |
| Dźwięk wł./wył. | M | – |
| Napisy wł./wył. | H | – |
| Marker testowy | T | – |
| Rozglądanie / reset widoku (desktop) | strzałki / HOME | ruch głowy |

**Bezpieczne przerwanie:** P lub B zatrzymuje czas, animacje i dźwięk. R w dowolnym momencie wysyła ABORT i RESET, a potem przywraca stan początkowy: ekran startowy, zresetowane niebo, kulę i liście oraz widok. ESC wysyła ABORT (jeśli sesja trwa), czeka na wysłanie zaległych impulsów TTL i zamyka program.

## Instalacja, wersja Vizarda i zależności
- WorldViz Vizard 8 (testowane z API zgodnym z 8.3.1), Windows.
- Brak zewnętrznych bibliotek i modeli. Dźwięki leżą w `audio/` i są wczytywane ścieżką względną do `main.py`. Jeśli ich brakuje, program działa bez dźwięku.
- Uruchomienie: otwórz `main.py` w Vizardzie, F5, wybierz *Desktop / Monitor* albo *VR / Gogle (OpenXR)*. Quest 3 łączy się przez Link lub Air Link. Jeśli VR się nie uruchomi, program automatycznie przechodzi w tryb desktop.

## Markery (BIOPAC)
Ustawienie `MARKER_MODE` na początku `main.py`: `'OFF'` (domyślnie, bez sprzętu, markery w konsoli), `'TTL'` (port LPT, ustaw `TTL_PORT`) lub `'NDT'` (AcqKnowledge przez sieć). Zobacz [protokół BIOPAC](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/pl/protokol_biopac.md).

| Kod | Nazwa | Kiedy |
|---|---|---|
| 1 | START | start sesji (ENTER lub A) |
| 2 | END | koniec po 300 s czasu aktywnego |
| 3 | TEST | klawisz T |
| 4 | ABORT | przerwanie: R lub ESC w trakcie sesji |
| 5 | RESET | po R |
| 10 | PHASE_WPROWADZENIE | początek etapu 1 |
| 11 | PHASE_ORIENTACJA | początek etapu 2 |
| 12 | PHASE_CWICZENIE | początek etapu 3 |
| 13 | PHASE_ZAKONCZENIE | początek etapu 4 |
| 20 | DISTRACTION_NOTED | uczestniczka zgłosiła rozproszenie (liść) |
| 30 / 31 | PAUSE / RESUME | pauza i wznowienie |

Gdy `LOG_MARKERS = True`, każdy marker trafia też do pliku `logs/markery_RRRRMMDD_GGMMSS.csv`, który zawiera tylko czas, tryb, kod i nazwę. Folder `logs/` jest w `.gitignore` i nie trafia na GitHub.

## Hipoteza dotycząca EDA i HRV
W porównaniu z 5-minutowym spoczynkiem (baseline) w etapie ćwiczenia (markery 12→13) spodziewamy się wzrostu RMSSD oraz spadku SCL, zgodnie z efektami wolnego oddychania z wydłużonym wydechem. Markery 20 pozwalają sprawdzić lokalne zmiany EDA wokół momentów zauważenia rozproszenia. Zmiany HRV i EDA nie dowodzą poprawy dobrostanu; to tylko korelaty fizjologiczne.

## Testy i sprzęt
- Logika przebiegu (atrapa API Vizarda, symulacja czasu): **zaliczono**. Sprawdzono kolejność etapów 30/60/180/30 s, zatrzymanie licznika w pauzie, przerwę między liśćmi (1,5 s), ignorowanie ENTER po zakończeniu, reset do stanu początkowego oraz markery START, fazy, END, ABORT, RESET i PAUSE/RESUME.
- Desktop (Vizard): NIE TESTOWANO (do wykonania)
- VR (Quest 3, OpenXR): NIE TESTOWANO
- BIOPAC (TTL/NDT): NIE TESTOWANO, testowano tylko tryb OFF

## Bezpieczeństwo i ograniczenia
- Brak wymuszonego ruchu kamery: w VR widok zależy wyłącznie od ruchu głowy. Doświadczenie wykonuje się na siedząco.
- Rytm oddechu jest dobrowolny. Przy zawrotach głowy lub dyskomforcie należy wrócić do naturalnego oddechu albo przerwać (P, R lub ESC).
- Nie zapisuje danych osobowych ani treści myśli.
- Prototyp badawczy, nie zwalidowana interwencja kliniczna. Nie zastępuje terapii.
- Znane ograniczenia: polskie znaki w `addText3D` zależą od czcionki Vizarda (do sprawdzenia na stanowisku); brak nagrania głosu lektora; teksty są na tablicy w świecie 3D.

## Zasoby i autorstwo
Zobacz [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md).

## Licencja
GPL-3.0 dla kodu źródłowego, z zastrzeżeniem sprawdzenia zgodności z licencją środowiska wykonawczego.

Prototyp badawczy, nie zwalidowana interwencja kliniczna.
