[Wersja angielska](../en/README.md)

# Zanurzenie

## Krótki opis koncepcji
- **Środowisko:** wnętrze łodzi podwodnej z okrągłym kadłubem, wręgami, rurami, lampami i mosiężnymi oknami po lewej i prawej stronie. Na dziobie jest ekran z instrukcjami i głębokościomierzem.
- **Ćwiczenie:** własny pomysł inspirowany MBCT. Stopniowe zanurzanie jest metaforą przenoszenia uwagi ze świata zewnętrznego do wewnątrz: od obserwacji otoczenia, przez oddech i obserwację myśli, do refleksji na dnie. Na koniec następuje powrót ku światłu.
- **Cel psychologiczny:** stworzenie bezpiecznej przestrzeni do autorefleksji przez stopniowe ograniczanie bodźców zewnętrznych, przy zachowaniu poczucia kontroli.
- **Mechanizm działania:**
  - zawężanie i ponowne poszerzanie uwagi, na wzór trzyminutowej przestrzeni oddechowej z MBCT;
  - spokojny, prowadzony oddech (6 oddechów na minutę);
  - decentracja: myśli są obserwowane jak meduzy przepływające za oknem.
- **Rola sztuki:** okna działają jak ramy żywych obrazów. Barwa wody zmienia się z głębokością od jasnego błękitu do czerni, jak w malarstwie barwnych płaszczyzn. Na dnie pojawia się generatywna kompozycja świetlna: fale bioluminescencji, które są jedynym światłem i kotwicą uwagi w ciemności.
- **Aktualny stan projektu (wersja beta 0.5):**
  - pełna, około pięciominutowa sekwencja: wprowadzenie, ćwiczenie w 4 etapach, zakończenie;
  - prowadzenie oddechu z animowanym kręgiem i dźwiękiem;
  - panel z instrukcją, który pojawia się pod linią wzroku, gdy uczestnik patrzy w okno, i łagodnie podąża za jego wzrokiem;
  - dźwięki otoczenia;
  - przerwanie i restart;
  - markery początku, końca, przerwania i zdarzeń ważnych dla hipotezy.

## Autorstwo i cytowanie
- Autorzy: Antoni Kucharczyk
- Rok powstania: 2026
- Tytuł projektu: Zanurzenie
- Adres oryginalnego projektu: https://github.com/PJATK-AK/XR-LivingLab-OpenVR/tree/s35111/experiences/students/s35111
- Licencja kodu: GPL-3.0
- Preferowany sposób cytowania: Kucharczyk, A. (2026). *Zanurzenie* [Doświadczenie VR, wersja beta 0.5]. XR Living Lab, IP PAN. https://github.com/PJATK-AK/XR-LivingLab-OpenVR/tree/s35111/experiences/students/s35111
- Informacja o wkładzie własnym i wykorzystanych wcześniejszych pracach: projekt oparty na minimalnym szablonie XR Living Lab (GPL-3.0), łącznie ze stopką BIOPAC. Wkład własny:
  - scena łodzi podwodnej (`lodz_geometria.py`) i oświetlenie liczone w kodzie;
  - scenariusz ok. 5 minut i prowadzenie oddechu;
  - świat za oknami: ryby, meduzy, bąbelki, bioluminescencja;
  - dźwięki syntetyzowane programowo;
  - dodatkowe markery.

Autorzy zachowują prawa autorskie do własnego wkładu. Zobacz [zasady współpracy i autorstwa](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/pl/ZASADY_WSPOLPRACY.md).

## Cel i mechanizm psychologiczny
Projekt jest własnym pomysłem w duchu ćwiczeń uważności z katalogu, inspirowanym MBCT. Nawiązuje do ćwiczeń 5 „Powrót do kotwicy” i 6 „Dzieło pozostaje, oceny się zmieniają”. Struktura sesji odpowiada trzyminutowej przestrzeni oddechowej z MBCT, która ma kształt klepsydry: najpierw szeroka uwaga, potem zawężenie, na końcu ponowne poszerzenie.

| Etap | Głębokość | Kierunek uwagi | Mechanizm |
|---|---|---|---|
| Wprowadzenie | 0 m | Otoczenie, światło, instrukcja | Orientacja, poczucie bezpieczeństwa i kontroli |
| Ćwiczenie 1/4 | 30 m | Kolory i ruch ryb za oknem | Uważna obserwacja |
| Ćwiczenie 2/4 | 150 m | Oddech prowadzony światłem | Spowolniony oddech (6/min) |
| Ćwiczenie 3/4 | 500 m | Myśli jak meduzy za oknem | Decentracja |
| Ćwiczenie 4/4 | 1500 m | „Co jest teraz dla mnie ważne?” | Autorefleksja w warunkach ograniczonych bodźców |
| Zakończenie | → 0 m | Powrót do światła, ciała i otoczenia | Poszerzenie uwagi, domknięcie |

Ograniczanie bodźców zewnętrznych ma ułatwić skierowanie uwagi do wewnątrz. Uczestnik sam decyduje o tempie zanurzania i w każdej chwili może wrócić na powierzchnię, co wzmacnia poczucie kontroli.

## Źródła naukowe
- Segal, Z. V., Williams, J. M. G., Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press. Trzyminutowa przestrzeń oddechowa, decentracja.
- Lehrer, P. M., Gevirtz, R. (2014). Heart rate variability biofeedback: how and why does it work? *Frontiers in Psychology, 5*, 756. Spowolniony oddech około 6/min a HRV.
- Katalog ćwiczeń psychologicznych XR Living Lab IP PAN, ćwiczenia 5 i 6.

## Element artystyczny i jego funkcja
- **Okna jako ramy obrazów:** dwa okrągłe „płótna”, w których barwa wody zmienia się płynnie z głębokością. To główny nośnik narracji; kamera się nie porusza.
- **Światło jako tworzywo:** lampy przygasają razem ze światłem dziennym, a ciemność jest zaplanowaną częścią kompozycji. Podczas ćwiczenia oddechu lampy i krąg na ekranie „oddychają” razem z uczestnikiem.
- **Ryby na płytszych poziomach:** kolorowe ławice znikają stopniowo z głębokością, a świat zewnętrzny powoli się oddala.
- **Meduzy na 500 m:** półprzezroczyste, pulsujące postacie przepływające za oknem. Są wizualną metaforą myśli w ćwiczeniu decentracji.
- **Bioluminescencja na dnie:** generatywna kompozycja punktów światła, przez którą powoli przechodzą fale. To jedyne światło w ciemności i kotwica dla refleksji.
- **Dźwięk:** szum fal na powierzchni przechodzi w niski, spokojny pomruk głębi. Przy zanurzaniu słychać syk balastu i bąbelki, a w czasie ćwiczenia oddechu miękkie dźwięki wdechu i wydechu.

## Procedura i czas trwania
Czas jest kontrolowany. Na każdym etapie SPACJA zaczyna działać dopiero po kluczowej części, więc ćwiczenia oddechu nie da się pominąć. Jeśli uczestnik nie naciśnie SPACJI, łódź po pewnym czasie zanurzy się sama.

| Faza | Co widzi i robi uczestnik | Czas [s] | Markery |
|---|---|---|---|
| Start | Ekran powitalny, ENTER / SPACJA / A | – | 1 START |
| **Wprowadzenie** (0 m) | 5 komunikatów: powitanie, „nie musisz niczego osiągać”, okna, sposób wyjścia. Potem SPACJA | 34–60 | – |
| **Ćwiczenie 1/4** (30 m) | Zanurzenie: bąbelki, ryby, zmiana koloru wody. Obserwacja | 16–38 | 10 EXERCISE_START, 11 DEPTH_30 |
| **Ćwiczenie 2/4** (150 m) | Prowadzony oddech: krąg na ekranie rośnie przy wdechu (4 s) i maleje przy wydechu (6 s), 3 cykle | 42–52 | 12 DEPTH_150, 15 BREATH_START, 16 BREATH_END |
| **Ćwiczenie 3/4** (500 m) | Światła przygasają, za oknem przepływają meduzy. Obserwacja myśli | 26–40 | 13 DEPTH_500 |
| **Ćwiczenie 4/4** (dno, 1500 m) | Ciemność i bioluminescencja. Pytania do refleksji | 80 | 14 BOTTOM_REFLECTION |
| **Zakończenie** | Łagodne wynurzenie (ok. 35 s), powrót uwagi do ciała i otoczenia, podziękowanie | 42 | 17 CLOSING_ASCENT, 2 END |
| Po zakończeniu | „Możesz zdjąć gogle. ENTER – rozpocznij ponownie” | – | – |

Łączny czas wynosi od około 4 minut (uczestnik naciska SPACJĘ od razu, gdy to możliwe) do około 5 minut 15 sekund (uczestnik czeka na automatyczne przejścia). Limit bezpieczeństwa to 420 s (`SESSION_SECONDS`). Wszystkie czasy i teksty można zmienić w słowniku `PHASES` na początku sceny w `main.py`.

## Sterowanie w trybie desktop i VR
| Klawiatura | Kontroler Quest | Działanie |
|---|---|---|
| ENTER | A | Start / ponowne uruchomienie po zakończeniu |
| SPACJA | Prawy spust | Start z ekranu powitalnego; w trakcie: zanurzenie o jeden poziom (gdy na ekranie widać „SPACJA”) |
| E | B | Łagodne wynurzenie i zakończenie (marker 18 EARLY_SURFACE, jeśli przed czasem); ponowne naciśnięcie podczas wynurzania kończy od razu |
| R | — | Przerwanie i reset do stanu początkowego (markery 4 ABORT, 5 RESET) |
| T | — | Marker testowy BIOPAC (3 TEST) |
| Strzałki | Ruch głowy | Rozglądanie (okna po lewej i prawej) |
| HOME | — | Przywrócenie widoku |
| ESC | — | Wyjście (najpierw kończy kolejkę TTL) |

**Zmiana względem szablonu:** w szablonie SPACJA i spust wysyłają marker testowy, a E i B kończą sesję. Tutaj SPACJA i spust są główną interakcją (zanurzanie), marker testowy jest pod klawiszem T, a E i B rozpoczynają łagodne wynurzenie zamiast natychmiastowego końca.

## Przerwanie i ponowne uruchomienie
- **E / B:** bezpieczne zakończenie. Łódź powoli wraca do światła, wyświetla się krótkie zakończenie i wysyłany jest marker END. Drugie naciśnięcie kończy od razu.
- **R:** natychmiastowe przerwanie. Wysyłane są markery ABORT i RESET, łódź od razu wraca na jasną powierzchnię, gasną komunikaty lektora i pojawia się ekran powitalny. Po resecie stan jest identyczny jak po uruchomieniu programu.
- **ESC lub zdjęcie gogli:** wyjście w dowolnym momencie.
- Ekran z instrukcjami nigdy nie gaśnie całkowicie, więc uczestnik zawsze widzi, jak wyjść. Gdy patrzy w okno, ta sama instrukcja pojawia się na panelu podążającym za wzrokiem (`FOLLOW_PANEL`, `FOLLOW_ANGLE`, `FOLLOW_DISTANCE`, `FOLLOW_DROP`).

## Markery (BIOPAC)
| Kod | Nazwa | Moment |
|---|---|---|
| 1 | START | Rozpoczęcie sesji |
| 2 | END | Koniec sesji (po wynurzeniu albo po drugim E) |
| 3 | TEST | Klawisz T |
| 4 | ABORT | Przerwanie (R, ESC) |
| 5 | RESET | Reset (R) |
| 10 | EXERCISE_START | Koniec wprowadzenia, początek ćwiczenia |
| 11–13 | DEPTH_30 / DEPTH_150 / DEPTH_500 | Rozpoczęcie zanurzania na dany poziom |
| 14 | BOTTOM_REFLECTION | Dno, początek refleksji |
| 15 / 16 | BREATH_START / BREATH_END | Prowadzony oddech |
| 17 | CLOSING_ASCENT | Początek zakończenia (wynurzenia) |
| 18 | EARLY_SURFACE | Uczestnik sam przerwał ćwiczenie klawiszem E / B |

Domyślnie `MARKER_MODE = 'OFF'`: markery są tylko wypisywane w konsoli, bez sprzętu. Tryby TTL i NDT konfiguruje się zgodnie z [protokołem BIOPAC](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/pl/protokol_biopac.md).

## Instalacja, wersja Vizarda i zależności
- WorldViz Vizard 8.3.1, Windows.
- Uruchomienie: otwórz `main.py`, naciśnij F5 i wybierz Desktop albo VR (OpenXR).
- Plik `lodz_geometria.py` musi leżeć obok `main.py`.
- Dźwięki są w `assets/sounds/` (wygenerowane skryptem `narzedzia/generuj_dzwieki.py`). Ich brak nie zatrzymuje programu, tylko pojawia się komunikat w konsoli.
- Opcjonalne nagrania lektora umieszcza się w `assets/voice/` (lista plików i tekstów: [assets/voice/SKRYPT_NAGRAN.md](../assets/voice/SKRYPT_NAGRAN.md)). Bez nagrań wyświetlany jest sam tekst.
- Jeśli czcionka nie pokazuje polskich znaków, ustaw `POLISH_CHARS = False`.

## Hipoteza dotycząca EDA i HRV
- **EDA (SCL):** spadek przy przejściu od wprowadzenia (markery 1–10) do etapów 12–14, co oznacza mniejsze pobudzenie. Możliwy jest krótkotrwały wzrost przy wejściu w ciemność (marker 13 lub 14).
- **HRV (RMSSD):** wzrost w czasie prowadzonego oddechu (markery 15–16) i na dnie (14–17) względem wprowadzenia.
- **Oddech (jeśli rejestrowany):** częstość zbliżona do 6/min między markerami 15 i 16.

Zmiany fizjologiczne nie dowodzą poprawy dobrostanu. To prototyp badawczy.

## Testy i sprzęt
| Test | Wynik |
|---|---|
| Automatyczny test logiki scenariusza poza Vizardem: pełny przebieg, szybkie przejście, wcześniejsze wynurzenie, reset i ponowny start, kolejność markerów, czas 4:05–5:13 | ZALICZONO |
| Desktop (pełna sesja w Vizardzie) | NIE TESTOWANO – do uzupełnienia |
| Przerwanie (R) i ponowny start w Vizardzie | NIE TESTOWANO – do uzupełnienia |
| VR (gogle) | NIE TESTOWANO |
| BIOPAC (TTL/NDT) | NIE TESTOWANO |

## Bezpieczeństwo i ograniczenia
- Kamera się nie porusza. Zanurzenie pokazane jest wyłącznie zmianą światła, koloru i ruchem obiektów za oknami, co ogranicza chorobę symulatorową.
- Ciemność i zamknięta przestrzeń mogą być nieprzyjemne dla osób z klaustrofobią lub lękiem przed ciemnością. Uczestnika należy uprzedzić przed startem. Wyjście (E / B, R, ESC) jest możliwe w każdej chwili, a ekran z instrukcją pozostaje widoczny.
- Brak nagłych bodźców: dźwięki są ciche i łagodne, a sygnał sonaru jest miękki i odległy.
- Doświadczenie nie wymaga ujawniania osobistych przeżyć. Pytania na dnie są zaproszeniem do refleksji, a odpowiedzi nie są zapisywane.
- Ograniczenia wersji beta:
  - oświetlenie wnętrza jest liczone w kodzie, bez dynamicznych cieni;
  - brak nagrań lektora (tylko tekst);
  - nie sprawdzono wydajności w goglach. Jeśli obraz się przycina, zmniejsz `CHUNK` w `main.py`.

## Plan poprawek przed zajęciami 4
1. Pełny test na monitorze i w goglach oraz uzupełnienie tabeli testów.
2. Nagranie głosu lektora według `assets/voice/SKRYPT_NAGRAN.md`.
3. Dopracowanie czasów etapów po próbach z użytkownikami.
4. Test markerów w zapisie BIOPAC, jeśli sprzęt będzie dostępny.

## Zasoby i autorstwo
Zobacz [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md).

## Licencja
GPL-3.0 dla kodu źródłowego, z zastrzeżeniem sprawdzenia zgodności z licencją środowiska wykonawczego.

Prototyp badawczy, nie zwalidowana interwencja kliniczna.
