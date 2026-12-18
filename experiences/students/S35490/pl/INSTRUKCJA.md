[English version](../en/README.md)

# Cicha pracownia

Doświadczenie VR/desktop w Vizardzie, ok. 4,5 minuty. Siedzisz nocą w małej pracowni malarskiej i słuchasz cichych dźwięków powstawania dzieła: pędzla na płótnie, ołówka na papierze, pędzla płukanego w słoiku i szpachelki na palecie. Dźwięk jest **kotwicą uwagi**: gdy uwaga odpłynie, zauważasz to i łagodnie do niego wracasz. Dzieła rosną w rytmie tego, co słychać.

**Stan:** wersja robocza. Scena, oś czasu i markery działają; dźwięki czekają na odsłuch. Wszystko może się jeszcze zmienić.

## Autorstwo i cytowanie
- **Autorka:** Laura · **Rok:** 2026 · **Licencja kodu:** GPL-3.0
- **Adres projektu:** https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/pull/6
- **Cytowanie:** Laura (2026). *Cicha pracownia* [Doświadczenie VR, wersja robocza]. XR Living Lab, IP PAN. https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/pull/6
- **Wykorzystane prace:** `start_display`, obsługa kontrolera (`VRInput`) i stopka BIOPAC pochodzą z `template/main.py` (XR Living Lab). Reszta to wkład własny. Zewnętrzne dźwięki i czcionki: [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md).

## Cel psychologiczny
Krótki trening **regulacji uwagi** w duchu MBCT: zauważanie rozproszenia i nieoceniający powrót do wybranej kotwicy. To ćwiczenie 5 z katalogu kursu („Powrót do kotwicy”) z kotwicą **dźwiękową**, co odpowiada praktyce uważności dźwięków w MBCT.

1. **Kotwica:** w danej chwili gra tylko jedno z czterech miejsc. Dźwięk dochodzi z miejsca pracy narzędzia (dźwięk 3D), a to miejsce jaśnieje, więc wzrok i słuch wskazują to samo.
2. **Zauważenie i powrót:** w połowie każdej kotwicy pada pytanie „Gdzie jest teraz Twoja uwaga?”. Powrót można zaznaczyć spustem/SPACJĄ i wtedy lampa miękko jaśnieje. Zaznaczanie jest dobrowolne i niczego nie ocenia: każdy powrót *jest* ćwiczeniem.
3. **Własna kotwica:** na końcu wybierasz kotwicę wzrokiem albo zostajesz przy ciszy.

Dźwięki typu ASMR są tu *materiałem*, nie techniką terapeutyczną: doświadczenie nie obiecuje „mrowienia” i ma działać jako uważne słuchanie u każdego. Dla części osób takie dźwięki są nieprzyjemne (mizofonia), stąd pauza, wyjście i swobodny wybór.

## Źródła naukowe
- Segal, Z. V., Williams, J. M. G., & Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press.
- Poerio, G. L., Blakey, E., Hostler, T. J., & Veltri, T. (2018). More than a feeling: Autonomous sensory meridian response (ASMR) is characterized by reliable changes in affect and physiology. *PLoS ONE, 13*(6), e0196645. https://doi.org/10.1371/journal.pone.0196645
- Barratt, E. L., & Davis, N. J. (2015). Autonomous Sensory Meridian Response (ASMR): a flow-like mental state. *PeerJ, 3*, e851. https://doi.org/10.7717/peerj.851

## Element artystyczny
Sztuka jest samym ćwiczeniem: kotwicą jest **dźwięk powstawania dzieła**, a dzieło rośnie tylko wtedy, gdy ten dźwięk słychać.
Kotwice idą w porządku pracy malarza: szkic, mieszanie farby, malowanie, płukanie pędzla.
- **Szkic ołówkiem:** martwa natura ze słoikiem i pędzlami, kontur prowadzony dwa razy, potem cień kreskowany zygzakiem.
- **Paleta:** szpachelka nabiera ochrę, czerwień i biel na jedną kupkę i rozciera je w pomarańcz, potem błękit, czerwień i biel w fiolet. Każde skrobnięcie w nagraniu to jedno pociągnięcie szpachelki.
- **Obraz:** „świt nad wodą”. Niebo, woda i ciemny brzeg są już podmalowane; pędzel dodaje słońce i jego odbicie zmieszanym pomarańczem, potem wzgórza i obłoki zmieszanym fioletem – jedno krótkie pociągnięcie na każdy dźwięk pędzla. Przy podniesieniu macza się w kupce farby na palecie i wraca po farbę co dziesięć pociągnięć albo przy zmianie barwy (dźwięk płótna na ten czas cichnie).
- **Słoik z wodą:** pędzel zatacza kręgi przy dnie, stuka o szkło, ociera się o brzeg, jego fioletowe włosie się domywa, a woda robi się bladoróżowa i mętna. Odstawiony opiera się o brzeg słoika.
- **Dźwięk steruje ruchem:** program czyta głośność nagrania i znajduje w nim „gesty”. Narzędzie dotyka powierzchni, gdy dźwięk się zaczyna, sunie szybciej, gdy jest głośniej, i odrywa się w ciszy. Ruch trzyma się odtwarzania, a po podmianie nagrania dopasowuje się sam.
- **Bez dłoni i postaci:** narzędzia poruszają się same, ale jak prowadzone ręką: unoszą się łukiem, pochylają w kierunku ruchu, zwalniają na końcach. Świeża farba błyszczy, potem wysycha.
- **Światło:** ciepła lampa nad sztalugą z miękkimi cieniami (także narzędzi), księżyc przez okno z pyłkami kurzu w smudze i nocny widok za oknem z paralaksą (księżyc, gwiazdy, chmury, wzgórza, domy, latarnia, drzewo).
- Cała scena powstaje w kodzie (siatki w Pythonie, shadery GLSL), bez plików modeli i tekstur.

## Przebieg (4 min 30 s)
| Czas | Etap | Co się dzieje |
|---|---|---|
| przed startem | Powitanie | Pracownia w półmroku, tytuł; start ENTER / A |
| 0:00–0:25 | Wprowadzenie | Tylko słuchasz, nic nie musisz poczuć; gdy uwaga odpłynie, wróć |
| 0:25–1:00 | Orientacja | Każde miejsce gra ok. 5 s, żebyś poznał(a) kierunki dźwięków |
| 1:00–3:20 | Cztery kotwice | Po 35 s: ołówek → szpachelka → pędzel na płótnie → pędzel w wodzie, w połowie pytanie o uwagę |
| 3:20–4:00 | Własna kotwica | Wybór wzrokiem (ok. 1,6 s) albo cisza |
| 4:00–4:30 | Zakończenie | Dźwięki cichną; uwaga na ciszę i ciało; ponowny start lub wyjście |

Trwa 4,5, a nie 5 minut, bo licencja Free Vizarda kończy skrypt po 5 minutach. Długości etapów ustawia się na początku `main.py`. Nic nie jest zapisywane: liczba powrotów pojawia się tylko na ekranie końcowym.

## Sterowanie
| Klawiatura | Kontroler (prawy) | Działanie |
|---|---|---|
| ENTER | A | start / od nowa |
| SPACJA | spust | zaznacz powrót uwagi |
| wzrok | wzrok | wybór własnej kotwicy (ostatni etap) |
| P | B | pauza / wznowienie |
| R | – | przerwij i wróć do początku |
| E | – | zakończ wcześniej |
| T | – | marker testowy |
| H | – | ukryj / pokaż napisy |
| strzałki, HOME | – | rozglądanie / reset widoku (tylko desktop) |
| ESC | – | wyjście |

W VR działa tylko śledzenie głowy (bez sztucznego ruchu kamery). Doświadczenie jest **na siedząco**, przodem do kierunku „do przodu” w goglach. Sztaluga stoi ok. 1,75 m przed Tobą, szkicownik po lewej, paleta nisko z lewej, słoik po prawej.

## Instalacja
- Windows, WorldViz **Vizard 8.3.1**, karta graficzna z shaderami GLSL; bez dodatkowych bibliotek.
- Otwórz `main.py`, naciśnij F5, wybierz Desktop lub VR (OpenXR). **Używaj słuchawek**: kierunek dźwięku jest częścią ćwiczenia.
- Ścieżki są względne: `sounds/` i `fonts/` muszą leżeć obok `main.py`.
- **Ustawienia** na początku `main.py`:
  - Oś czasu: długości etapów.
  - Dźwięk: `MIX` (głośność warstw) i `SOUND_3D`.
  - Spojrzenie: `GAZE_SECONDS` / `GAZE_ANGLE`.
  - Obraz: `EXPOSURE`, `SHADOWS` (2/1/0; zmniejsz na słabszej karcie), `DUST`, `MOON_DIR`, `OUTSIDE_GAIN`.
  - Synchronizacja: `SYNC_SHIFT` (ok. `-0.15` dla słuchawek Bluetooth), `GLIDE`, `AUDIO_CLOCK`.
  - `TIME_SCALE`: przyspiesza przebieg do testów; **przed oddaniem przywróć `1.0`**.
- **Podmiana dźwięku kotwicy:** zastąp `sounds/pedzel|olowek|woda|paleta.wav` dowolnym plikiem WAV PCM mono i wpisz go do [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md). `tools/prepare_recordings.py` przygotowuje do tego surowe nagrania, a `tools/generate_sounds.py` odtwarza syntetyczną misę. Żadne nie jest potrzebne do uruchomienia.

## Markery BIOPAC
Tryb w `MARKER_MODE`: `OFF` / `TTL` / `NDT`, jak w szablonie kursu.

| Kod | Nazwa | Moment |
|---|---|---|
| 1 / 2 | START / END | start / koniec (4:30 lub E) |
| 3 | TEST | klawisz T |
| 4 / 5 | ABORT / RESET | R lub ESC w trakcie / powrót do początku |
| 6 / 7 | PAUZA / WZNOWIENIE | P / B |
| 10 / 11 / 13 / 12 | ORIENTACJA / CWICZENIE / WYBOR / ZAKONCZENIE | 0:25 / 1:00 / 3:20 / 4:00 |
| 21–24 | KOTWICA_1…4 | początek kotwicy, według narzędzia: 21 pędzel, 22 ołówek, 23 woda, 24 paleta (padają w kolejności 22, 24, 21, 23) |
| 31–34 | WYBRANO_1…4 | kotwica wybrana wzrokiem |
| 40 | POWROT | uczestnik zaznaczył powrót uwagi |

Pauza zatrzymuje oś czasu: w analizie pomiń odcinki między kodami 6 i 7.

## Hipoteza EDA/HRV
W porównaniu z pomiarem bazowym:
- **Tętno** spadnie, a **RMSSD (HRV)** wzrośnie w trakcie ćwiczenia (spokojne, przewidywalne bodźce; Poerio i in., 2018).
- **EDA** – hipoteza dwustronna: Poerio i in. (2018) opisują u osób odczuwających ASMR niższe tętno przy *wyższym* przewodnictwie skóry. Spodziewane są krótkie reakcje orientacyjne na początku kotwic (markery 21–24).
- Marker 40 pokazuje, czy liczba powrotów zmienia się między kotwicami.

Zmiany fizjologiczne nie dowodzą poprawy dobrostanu.

## Testy
- **Desktop, sterowany skryptem (Vizard 8, RTX 2050, 10.12.2026): ZALICZONO.**
  - Shadery kompilują się.
  - Pełne przebiegi w przyspieszeniu 6× i w czasie rzeczywistym przechodzą z pauzą, powrotem, wyborem wzrokiem, resetem i wcześniejszym końcem.
  - Markery padają w kolejności 22, 24, 21, 23; wszystkie cztery dzieła kończą się w swoim czasie; ok. 60 kl./s.
  - Ruch narzędzi zaczyna się 0,02–0,06 s po dźwięku; prędkość idzie za głośnością (r = 0,76–0,85, ołówek 0,41).
- **Pliki dźwiękowe** (mono 16 bit PCM, wczytują się i sterują ruchem): ZALICZONO.
- **Reset, wcześniejszy koniec, ponowny start:** ZALICZONO.
- **Pełny przebieg prowadzony przez człowieka z klawiaturą:** NIE TESTOWANO.
- **Odsłuch** (czy dźwięk pasuje do czynności, głośność, kierunek): NIE TESTOWANO.
- **VR** (gogle, kontroler, wydajność w stereo, napisy): NIE TESTOWANO. Najpierw sprawdzić wydajność i w razie potrzeby zmniejszyć `SHADOWS`.
- **BIOPAC:** NIE TESTOWANO.

## Do zrobienia
- Odsłuch w słuchawkach. Dźwięki pędzla, wody i palety to przybliżenia (pędzel o drewno, woda mieszana dłonią, łyżeczka w plastikowym kubku); wymienić, jeśli brzmią źle.
- W goglach sprawdzić położenie miejsc, wielkość napisów i próg spojrzenia.
- Ocenić, czy dźwięk 3D Vizarda daje wystarczające wrażenie bliskości typowe dla ASMR.

## Bezpieczeństwo i ograniczenia
- Można w każdej chwili zrobić pauzę lub wyjść; niczego się nie wpisuje ani nie ujawnia.
- Brak nagłych zdarzeń, błysków i ruchu kamery; dźwięki narastają i cichną łagodnie. Przy dyskomforcie zdejmij gogle.
- Dźwięki typu ASMR bywają nieprzyjemne: uprzedź, jakie dźwięki się pojawią, i ustaw umiarkowaną głośność.
- Licencja Free Vizarda kończy skrypt po 5 minutach, więc na ekranie powitalnym nie czekaj dłużej niż ok. 30 s (albo użyj licencji Lite lub wyższej).

## Licencja
GPL-3.0 dla kodu źródłowego. Licencje zasobów: [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md).