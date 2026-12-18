[Wersja angielska](../en/README.md)

# Vaporwave Drive (tytuł roboczy)

> **Stan: wersja 0.7 (zajęcia 3).** Szybka retro jazda w stylu gier arcade z lat 80., nastawiona na pobudzenie. Auto jedzie samo, a uczestnik kieruje nim tak, żeby zbierać kryształy i kulki oraz omijać neonowe auta. Kryształy przyspieszają auto, podbijają combo i ładują pasek TURBO. W TURBO auta można rozbijać. Cztery razy w trakcie sesji na niebie pojawia się olbrzymi neonowy delfin, który strzela na drogę. Złote kryształy odpalają w niego laser. Sesja trwa 300 s.
>
> **Uwaga: dużo szybkich, jasnych efektów.** Doświadczenie nie jest przeznaczone dla osób z padaczką, zwłaszcza fotogenną (zob. „Bezpieczeństwo i ograniczenia”).

## Autorstwo i cytowanie
- Autor: s36221-arch (pseudonim)
- Rok powstania: 2026
- Tytuł projektu: Vaporwave Drive (tytuł roboczy)
- Adres oryginalnego projektu: https://github.com/s36221-arch/XR-LivingLab-OpenVR/tree/vaporwave-drive/experiences/students/s36221-arch
- Licencja kodu: GPL-3.0
- Preferowany sposób cytowania: s36221-arch (2026). *Vaporwave Drive* [Doświadczenie VR, wersja 0.7]. XR Living Lab, IP PAN. https://github.com/s36221-arch/XR-LivingLab-OpenVR/tree/vaporwave-drive/experiences/students/s36221-arch
- Wkład własny i wcześniejsze prace:
  - Koncepcja doświadczenia jest własna. Cel (pobudzenie) został ustalony po prezentacji koncepcji u prowadzącego 11.12.2026.
  - Szkielet `main.py` pochodzi z [szablonu XR Living Lab](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/template): wybór trybu wyświetlania, obsługa przycisków kontrolera i stopka BIOPAC. Zmiany w nim opisałem w sekcji „Sterowanie”.
  - Dwa fragmenty kodu technicznego pochodzą z przykładów kursu:
    - funkcja `mesh()` (budowa siatki z trójkątów) z przykładu [„Liście na strumieniu”](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/examples/leaves_on_stream);
    - obrót wektora kwaternionem i odczyt kontrolerów z przykładu [„Portal sztuki”](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/examples/art_portal).
  - Własny wkład: scena vaporwave, kokpit, droga z zakrętami, model jazdy, power-upy, losowe szlaki kulek, combo, TURBO, neonowe auta, delfin (model, ruch i atak), efekty, licznik prędkości, dźwięki, szum jazdy i muzyka (generowane skryptami `tools/make_sounds.py` i `tools/make_music.py`), kierownica chwytana w VR, dopasowanie fotela i teksty.

Autorzy zachowują prawa autorskie do własnego wkładu. Zobacz [zasady współpracy i autorstwa](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/pl/ZASADY_WSPOLPRACY.md).

## Cel i mechanizm psychologiczny
**Cel:** krótkotrwałe podniesienie pobudzenia (ang. *arousal*) uczestnika – poczucia energii i aktywizacji. Pobudzenie rozumiem jako jeden z dwóch podstawowych wymiarów stanu afektywnego, obok przyjemności (Russell, 1980).

**Mechanizm:** pętla nagrody z natychmiastową informacją zwrotną, zbudowana z elementów znanych z gier arcade.
1. **Stały ruch i proste zadanie.** Auto jedzie samo z prędkością bazową ok. 94 km/h. Uczestnik nie dodaje gazu, tylko kieruje. Kryształy leżą w losowych odstępach (46–78 m) i w dowolnym miejscu w poprzek drogi, często daleko od poprzedniego. Między nimi biegnie szlak 3–7 kulek w losowym wzorze: slalom, fala (także w górę i w dół), późny albo wczesny skręt, objazd albo rozrzut. Szlak łączy świecąca linia na drodze. Każdy szlak da się przejechać: jego boczne nachylenie jest ograniczone tak, żeby auto zdążyło skręcić nawet przy najwyższej prędkości.
2. **Natychmiastowa nagroda.** Zebranie kryształu daje w tej samej chwili kilka sygnałów: dźwięk, którego wysokość rośnie z długością serii, rozbłysk kryształu z pierścieniami, iskry, napis z długością serii, wibrację kontrolera i podskakujący licznik „COMBO xN” w rogu deski rozdzielczej. Część iskier wpada do licznika, więc widać, skąd biorą się punkty. Co piąte combo daje większą nagrodę: akord, więcej iskier, falę światła po ziemi, fajerwerki nad miastem i napis (np. „SUPER!”, „MEGA!”, „KOSMOS!”). Kulki dają krótkie, coraz wyższe tony, więc między kryształami też stale coś się dzieje.
3. **Eskalacja.** Każdy kryształ przyspiesza auto o 4,5 m/s, aż do ok. 223 km/h po ośmiu z rzędu. Rosną też ton dźwięku, liczba na prędkościomierzu, szum silnika i wiatru, jasność neonowych bram, smugi światła obok drogi i gęstość muzyki, a na monitorze rozszerza się kadr. Wyższa prędkość oznacza mniej czasu na reakcję, więc zadanie samo staje się trudniejsze.
4. **Kulminacja: TURBO.** Kryształy, kulki i bliskie przejazdy ładują świecący pasek na desce. Pełny pasek włącza na 8 s TURBO: prędkość do ok. 281 km/h, neonowy tunel, dodatkowa warstwa muzyki, nieco łatwiejsze zbieranie i brak kary za ominięcie. Auta zmieniają wtedy kolor z czerwonego na cyjanowy i można je rozbijać (combo +2), ale trzeba w nie wcelować.
5. **Ryzyko utraty.** Ominięcie kryształu zeruje combo i obniża prędkość o dwa poziomy. Zderzenie z czerwonym autem zeruje combo i pasek TURBO oraz obniża prędkość o cztery poziomy. Hamowanie też zeruje combo. Auta jadą własną, stałą prędkością, zmieniają pasy i czasem blokują szlak kulek, więc trzeba je wyprzedzić i wrócić na tor. Przejazd tuż obok auta daje za to bonus („BLISKO!”), więc opłaca się ryzykować.
6. **Zagrożenie i zwycięstwo: delfin.** W 40., 100., 160. i 220. sekundzie z tarczy słońca wypływa olbrzymi neonowy delfin. Pływa po niebie daleko przed autem, robi skoki i co ok. 3 s odwraca się do gracza, świeci i strzela. Pocisk spada na drogę w miejscu, w którym będzie auto za ok. 1,7 s, a punkt lądowania od razu oznacza czerwony pierścień na asfalcie. Trzeba ominąć stojący tam pierścień. Trafienie zeruje combo i obniża prędkość o trzy poziomy, a przejazd tuż obok daje „BLISKO!”. Podczas ataku co kilka kryształów pojawia się złoty kryształ-laser. Jego zebranie od razu wystrzeliwuje laser z maski w delfina. Po pierwszym trafieniu delfin robi beczkę, zmienia kolor i strzela częściej, czasem salwą trzech pocisków z wolnym miejscem z boku. Po drugim trafieniu spada za miasto w wybuchu światła i fajerwerkach (combo +5 i część paska TURBO). Niezestrzelony odpływa po ok. 28 s. W TURBO pociski nie szkodzą, a trafione pękają.

Podstawy: zdarzenia nagradzające w grach wideo wywołują fazowe reakcje fizjologiczne, m.in. wzrost przewodnictwa skóry (Ravaja i in., 2006; przegląd metod: Kivikangas i in., 2011). Granie w grę wideo wiąże się z uwalnianiem dopaminy w prążkowiu (Koepp i in., 1998), a neurony dopaminowe reagują na nagrody nie w pełni przewidywalne (Schultz, Dayan i Montague, 1997). Dlatego układ kryształów i wzory szlaków są zmienne (choć dla każdego uczestnika takie same), a nagroda rośnie z serią. Atak delfina dodaje wyraźne epizody zagrożenia zakończone zwycięstwem albo ucieczką przeciwnika. Doświadczenie nie mierzy dopaminy. Pobudzenie sprawdzamy pośrednio przez EDA i HRV (zob. hipotezę).

## Źródła naukowe
- Russell, J. A. (1980). A circumplex model of affect. *Journal of Personality and Social Psychology, 39*(6), 1161–1178. https://doi.org/10.1037/h0077714 – pobudzenie jako wymiar afektu.
- Schultz, W., Dayan, P., Montague, P. R. (1997). A neural substrate of prediction and reward. *Science, 275*(5306), 1593–1599. https://doi.org/10.1126/science.275.5306.1593 – sygnał dopaminowy a nieprzewidywalność nagrody.
- Koepp, M. J. i in. (1998). Evidence for striatal dopamine release during a video game. *Nature, 393*, 266–268. https://doi.org/10.1038/30498 – dopamina podczas gry wideo.
- Ravaja, N., Saari, T., Salminen, M., Laarni, J., Kallinen, K. (2006). Phasic emotional reactions to video game events: A psychophysiological investigation. *Media Psychology, 8*(4), 343–367. https://doi.org/10.1207/s1532785xmep0804_2 – reakcje fazowe (m.in. EDA) na zdarzenia w grze.
- Kivikangas, J. M. i in. (2011). A review of the use of psychophysiological methods in game research. *Journal of Gaming & Virtual Worlds, 3*(3), 181–199. https://doi.org/10.1386/jgvw.3.3.181_1 – EDA i HRV w badaniach gier.
- Boucsein, W. (2012). *Electrodermal Activity* (2nd ed.). Springer. https://doi.org/10.1007/978-1-4614-1126-0 – EDA jako wskaźnik pobudzenia, artefakty ruchowe.
- Shaffer, F., Ginsberg, J. P. (2017). An overview of heart rate variability metrics and norms. *Frontiers in Public Health, 5*, 258. https://doi.org/10.3389/fpubh.2017.00258 – RMSSD.
- Keshavarz, B., Riecke, B. E., Hettinger, L. J., Campos, J. L. (2015). Vection and visually induced motion sickness: how are they related? *Frontiers in Psychology, 6*, 472. https://doi.org/10.3389/fpsyg.2015.00472 – złudzenie ruchu i komfort.

## Element artystyczny i jego funkcja
Scena łączy estetykę vaporwave z formą retro gry arcade. Wszystko powstaje proceduralnie w kodzie: neonowa siatka podłoża, droga z zakrętami i słupkami odblaskowymi, słońce w poziome pasy, siatkowe góry, sylwetka miasta, fioletowe palmy, gwiaździste niebo i delfin.

Sztuka jest tu materiałem nagrody, a nie tylko tłem:
- **Kryształy i kulki** mają barwy palety vaporwave. Wyłaniają się z koloru horyzontu, więc nie wyskakują nagle. Z bliska kryształ lekko wychyla się w stronę auta. To tylko efekt wizualny: o zebraniu decyduje miejsce w poprzek drogi, w którym kryształ leży. Złoty kryształ-laser jest większy, a jego pierścień kręci się w przeciwną stronę.
- **Delfin** to klasyczny motyw vaporwave, zbudowany w kodzie z przekrojów: fioletowy grzbiet, różowe boki, cyjanowy brzuch, świecące oko i neonowa siatka w stylu synthwave. Ogon macha, a cały delfin pochyla się i przechyla zgodnie z ruchem. Przed strzałem świeci na cyjanowo, po trafieniu jego siatka robi się czerwona.
- **Świecąca linia szlaku** na drodze łączy kulki i kryształy jak linia wyścigowa, więc losowy wzór da się odczytać przy dużej prędkości.
- **Słupki odblaskowe** co 16 m po obu stronach drogi (cyjanowe i magentowe) przemykają tuż obok i pokazują prędkość. Przygasają, zanim miną oczy.
- **Prędkościomierz** po prawej stronie deski pokazuje km/h, a jego kolor przechodzi od cyjanu przez magentę do złota w TURBO.
- **Iskry, pierścienie i odłamki** mają te same barwy neonów, a ich światło sumuje się z obrazem jak prawdziwa poświata.
- **Neonowe bramy** nad drogą świecą tym mocniej, im wyższe doładowanie. Zmiana jasności z doładowaniem trwa co najmniej 2 s. Bramy i łuki tunelu przygasają, zanim przelecą obok oczu.
- **Tunel TURBO** to neonowe łuki i strzałki na drodze, które zapalają się falą od auta w dal.
- **Neonowe auta** mają ogólny, klinowaty kształt bez cech konkretnej marki. Kolor mówi, co robić: czerwone omijaj, cyjanowe rozbijaj.
- **Fajerwerki** rozkwitają daleko nad miastem, a fala światła biegnie po siatce podłoża.
- **Licznik combo** co pięć punktów zmienia kolor na kolejną barwę sceny: cyjan, magentę, róż, brzoskwinię słońca i złoto.
- **Muzyka** to własny, mocny outrun (150 uderzeń na minutę, d-moll, 16 taktów) z czterech warstw. Podstawa gra od startu, werbel, klaskanie i arpeggio dochodzą wraz z prędkością, melodia gra w TURBO i częściowo przy najwyższej prędkości, a ciemna warstwa „boss” tylko podczas ataku delfina. Dźwięki kryształów są w tej samej tonacji, więc zbieranie brzmi jak część utworu. Szum jazdy (silnik i wiatr) to trzy pętle przenikane wraz z prędkością, więc dźwięk wyraźnie rośnie.
- **Słońce, niebo i miasto** stoją w miejscu, nawet gdy droga skręca, i są stałym punktem odniesienia.

Referencją była grafika w stylu vaporwave od autora (moodboard). Obraz **nie jest częścią repozytorium**. Scenę odtworzyłem w kodzie, a z obrazu przejąłem tylko paletę kolorów. Kokpit i maska są ogólne, bez cech konkretnej marki auta. Projekt nawiązuje do gatunku gier, ale nie kopiuje żadnej konkretnej gry, jej grafiki, muzyki ani tras.

## Procedura i czas trwania
| Faza | Czas | Co się dzieje | Marker |
|---|---|---|---|
| Ekran powitalny | poza czasem | Auto stoi. Na tablicy za maską są zasady i sterowanie. W VR fotel dopasowuje się do pozycji głowy. | — |
| Orientacja | 0–6 s | ENTER lub A. Rusza muzyka, auto płynnie rozpędza się do prędkości bazowej. Tablica zostaje 6 s, potem chowa się za maskę. | 1 START |
| Gra | 6–280 s | Pojawiają się kryształy i kulki, a po czterech kryształach także auta. Pełny pasek włącza TURBO na 8 s. W 40., 100., 160. i 220. s atakuje delfin (do ok. 31 s, krócej, jeśli zostanie zestrzelony). | 11 GAME_START, 21 POWERUP, 22 COMBO_LOST, 23 TURBO_START, 24 CRASH, 25 DOLPHIN_START, 26 DOLPHIN_HIT, 27 DOLPHIN_DOWN, 28 DOLPHIN_GONE |
| Wyciszenie | 280–300 s | Nie pojawia się nic nowego. Auto wraca do prędkości bazowej, bramy gasną, a muzyka cichnie do samej podstawy. Delfin, który jeszcze by atakował, odpływa (przy zwykłym przebiegu ostatni atak kończy się przed 252 s). | 13 CLOSING_START |
| Koniec | 300 s albo E/B | Auto łagodnie hamuje do zatrzymania, muzyka milknie. Tablica: „Koniec przejażdżki. Najlepsze combo: xN. Rozbite auta: M. Zestrzelone delfiny: K. R – od nowa, ESC – wyjście.” | 2 END |

Układ kryształów, kulek i aut powstaje ze stałego ziarna losowania, więc każdy uczestnik dostaje tę samą trasę (sprawdzone automatycznie: ta sama trasa przy różnym sterowaniu). Ataki delfina zaczynają się w tych samych sekundach, a jego ruch i losowania są dla wszystkich takie same. Od gry uczestnika zależy: ile trasy przejedzie, kiedy włączy TURBO, gdzie dogoni auta, gdzie spadną pociski (delfin celuje w auto), które kryształy podczas ataku będą złote i czy delfin zostanie zestrzelony.

**Instrukcja dla uczestnika** (wyświetlana na tablicy przed startem):
> Zbieraj kryształy i kulki – auto przyspiesza. Omijaj czerwone auta i pierścienie od delfina. Złoty kryształ = laser w delfina. Dwa trafienia! Pełny pasek na desce = TURBO: rozbijaj auta! Skręt: strzałki w bok albo chwyć kierownicę (grip). Hamulec: strzałka w dół / lewy spust (zeruje combo). Dyskomfort? Hamuj, zamknij oczy lub zdejmij gogle. ENTER lub A – start.

**Przed startem operator pyta** o padaczkę lub napady w wywiadzie, wrażliwość na migające światło i skłonność do choroby lokomocyjnej (zob. „Bezpieczeństwo i ograniczenia”).

## Sterowanie w trybie desktop i VR
| Klawiatura | Kontroler Quest | Działanie |
|---|---|---|
| ENTER | A | Start sesji (marker START) |
| Strzałki w lewo i w prawo | Chwyt kierownicy przyciskiem grip (jedna lub dwie dłonie) albo gałka w bok | Skręt |
| Strzałka w dół | Lewy spust lub gałka do tyłu | Hamulec bezpieczeństwa (zeruje combo, doładowanie i TURBO) |
| SPACJA | — | Marker testowy TEST (operator) |
| E | B | Zakończenie (marker END), auto łagodnie hamuje |
| R | — | Przerwanie i reset do stanu początkowego (ABORT + RESET) |
| H | — | Ukrycie lub pokazanie tablicy (operator) |
| HOME | — | Desktop: przywrócenie widoku. VR: ponowne dopasowanie fotela (tylko na postoju). |
| ESC | — | Bezpieczne wyjście (ABORT) |

Do gry wystarczy jeden kontroler: dłoń trzyma kierownicę przyciskiem grip, a gałka do tyłu hamuje. W VR położenie dłoni pokazują małe kulki: cyjanowa to wolna dłoń, różowa to dłoń trzymająca kierownicę. Wibracja przy zebraniu kryształu trafia do dłoni, która trzyma kierownicę, a gdy kierownica jest wolna – do obu kontrolerów. Start TURBO, rozbicie auta, zderzenie, trafienie pociskiem delfina, strzał laserem i zestrzelenie delfina czuć w obu kontrolerach. Laser strzela sam po zebraniu złotego kryształu, więc sterowanie się nie zmienia.

**Odstępstwa od szablonu:**
- Strzałki na desktopie sterują autem zamiast obracać widok. Widok na monitorze jest stały, do przodu.
- Auto nie ma gazu: strzałka w górę i prawy spust nic nie robią. Marker TEST jest tylko pod SPACJĄ.
- HOME w VR dopasowuje fotel.

**Kąt widzenia (FOV):** na monitorze kadr rozszerza się płynnie z prędkością, od 66° do 86° w pionie (stałe `FOV_DRIVE` i `FOV_FAST`). Gdy widać tablicę z tekstem, jest węższy (50°), żeby dało się ją przeczytać. Kamera się przy tym nie przesuwa ani nie obraca. W goglach FOV wynika z soczewek i program go nie zmienia.

## Markery BIOPAC
| Kod | Nazwa | Kiedy |
|---|---|---|
| 1 | START | ENTER lub A |
| 2 | END | koniec 300 s albo E/B |
| 3 | TEST | SPACJA |
| 4 | ABORT | R lub ESC w trakcie sesji |
| 5 | RESET | po R |
| 11 | GAME_START | 6 s – pojawiają się kryształy |
| 13 | CLOSING_START | 280 s – koniec nowych kryształów, powrót do prędkości bazowej |
| 21 | POWERUP | każde zebranie kryształu |
| 22 | COMBO_LOST | utrata combo (ominięcie, zderzenie albo hamowanie), tylko gdy combo > 0 |
| 23 | TURBO_START | pełny pasek, początek TURBO (8 s) |
| 24 | CRASH | trafienie auta: rozbicie w TURBO (nagroda) albo zderzenie poza TURBO (strata) |
| 25 | DOLPHIN_START | delfin wypływa ze słońca, początek ataku |
| 26 | DOLPHIN_HIT | pocisk delfina trafia gracza (poza TURBO) |
| 27 | DOLPHIN_DOWN | drugie trafienie laserem, delfin zestrzelony |
| 28 | DOLPHIN_GONE | niezestrzelony delfin odpływa (po ok. 28 s ataku albo na początku wyciszenia) |

Kody 1–5 są ustalone przez protokół. Kody 25–28 autor zatwierdził 18.12.2026. Każdy atak delfina zaczyna się kodem 25 i kończy kodem 27 albo 28. Przy kodzie 26 zaraz potem przychodzi 22, o ile combo było większe od zera. Gdy sesja kończy się w trakcie ataku (E/B), delfin znika bez kodu 28, a koniec oznacza kod 2. Domyślny tryb to `MARKER_MODE = 'OFF'`: markery trafiają wtedy tylko do konsoli i nie jest potrzebny żaden sprzęt. Kod 24 ma dwa znaczenia. Rozbicie w TURBO przypada do ok. 9 s po kodzie 23. Przy zderzeniu poza TURBO zaraz po 24 przychodzi 22, o ile combo było większe od zera. W TURBO kryształy przychodzą co ok. 0,9 s, a auta najwyżej raz między dwoma kryształami. Daje to ok. 2 markery na sekundę. Impuls TTL z przerwą trwa 0,25 s, czyli mieszczą się 4 na sekundę, ale przy kilku zdarzeniach naraz marker może przyjść z opóźnieniem do ok. 0,5 s. Wpis w konsoli nie dowodzi odbioru. Odbiór potwierdza dopiero prowadzący w zapisie AcqKnowledge.

## Instalacja, wersja Vizarda i zależności
1. WorldViz Vizard 8.3.1 na Windows. Nie są potrzebne żadne pakiety z pip.
2. Otwórz `main.py` w Vizardzie i naciśnij F5. Wybierz „Desktop / Monitor” albo „VR / Gogle (OpenXR)”.
3. Dźwięki i muzyka leżą w `assets/audio` (pliki WAV, razem ok. 25 MB). Brak pliku nie przerywa doświadczenia: skrypt wypisze ostrzeżenie i zagra bez dźwięku. Pliki można odtworzyć dowolnym Pythonem 3: `python tools/make_sounds.py` i `python tools/make_music.py`.
4. VR: Meta Quest 2 lub 3 przez Quest Link albo Air Link, z Meta Horizon Link jako aktywnym środowiskiem OpenXR. Gdy OpenXR jest niedostępny, skrypt wypisze komunikat i przejdzie w tryb desktop.
5. Graj na siedząco, patrząc przed siebie. Fotel i kierownica ustawiają się względem głowy przy starcie skryptu, przy starcie sesji i po HOME na postoju.
6. Licencja Free kończy skrypt po 5 minutach od uruchomienia (F5). Pełne 300 s sesji trzeba więc testować na licencji pełnej lub Lite. Do krótkich testów można lokalnie zmniejszyć `SESSION_SECONDS`, ale w repozytorium musi zostać 300.

Parametry gry są na górze `main.py`, m.in. `BASE_SPEED`, `BOOST_STEP`, `MAX_LEVEL`, `TURBO_BOOST`, `TURBO_SECONDS`, `FOV_DRIVE`, `FOV_FAST`, `POWERUP_GAP`, `CRYSTAL_JUMPS`, `TRAIL_PATTERNS`, `TRAIL_SLOPE`, `PICKUP_RADIUS`, `TRAFFIC_CHANCE`, `CAR_SPEED`, `CURVE_MAX`, `MUSIC_VOLUME`, `HUM_VOLUME`, `POSTS`, a dla delfina `DOLPHIN_TIMES`, `DOLPHIN_HP`, `DOLPHIN_STAY`, `DOLPHIN_FIRE_EVERY`, `SHOT_LEAD`, `HAZARD_RADIUS`, `LASER_FIRST`, `LASER_EVERY`. Trudność najłatwiej zmienić przez `PICKUP_RADIUS` (większy = łatwiej), `HAZARD_RADIUS` (mniejszy = łatwiej) i `SHOT_LEAD` (więcej = więcej czasu na unik).

**Wariant łagodny:** `GENTLE = True` obniża prędkość bazową do ok. 43 km/h, a najwyższą do ok. 130 km/h w TURBO, przyspiesza najwyżej o 4 m/s², spowalnia inne auta, mniej rozszerza kadr oraz wyłącza smugi światła, tunel i słupki odblaskowe. Delfin zostaje. Zasady gry zostają te same. Tego wariantu jeszcze nie testowano.

## Hipoteza dotycząca EDA i HRV
Porównanie z 5-minutową linią bazową z protokołu BIOPAC:
- **EDA (SCL):** średni poziom przewodnictwa skóry w fazie gry (marker 11 → 13) będzie wyższy niż w linii bazowej. W fazie wyciszenia (13 → 2) zacznie spadać.
- **EDA (SCR):** po zdarzeniach 21–24 wystąpią reakcje fazowe w typowym oknie 1–3 s. Hipoteza dodatkowa: reakcje po 22 (utrata combo) i 23 (start TURBO) będą większe niż po 21, bo te zdarzenia są rzadsze i mniej przewidywalne.
- **EDA w TURBO:** w ciągu 8 s po 23 poziom przewodnictwa będzie wyższy niż w 8 s przed nim.
- **EDA a delfin:** po 25 (pojawienie się zagrożenia) wystąpi wyraźna reakcja fazowa, a średni poziom przewodnictwa od 25 do 27/28 będzie wyższy niż w 20 s przed 25. Reakcje po 26 (trafienie) i 27 (zestrzelenie) będą większe niż po 21, bo to zdarzenia rzadkie i ważne.
- **HRV (RMSSD):** RMSSD w fazie gry będzie niższe niż w linii bazowej, co odpowiada wycofaniu aktywności przywspółczulnej przy zaangażowaniu w zadanie.

Ograniczenia:
- złudzenie ruchu, szybka muzyka i ewentualny dyskomfort mogą same podnosić pobudzenie, niezależnie od nagród;
- ruch dłoni na kierownicy może dawać artefakty EDA. Proponuję elektrody EDA na dłoni, która nie steruje (do gry wystarczy jeden kontroler), do uzgodnienia z prowadzącym;
- zdarzenia 21 następują gęsto (przy najwyższej prędkości co ok. 0,6–1,3 s), więc pojedyncze SCR się nałożą. Lepiej analizować uśrednione okna albo rzadsze zdarzenia 22, 23 i 25–28;
- ataki delfina zawsze zaczynają się w tych samych sekundach, więc ich efekt nakłada się na upływ czasu sesji. Porównanie z oknem tuż przed 25 częściowo to kontroluje.

## Testy i sprzęt
- Wersja 0.1 (stała prędkość, bez sterowania): autor uruchomił ją 09.12.2026. Uwagi: auto ruszało za wolno, a napisy powinny znikać. Na tej podstawie powstała jazda sterowana przez gracza.
- Wersja 0.5: autor uruchomił ją 17.12.2026. Uwagi: ogólnie dobrze, ale zbieranie było za łatwe, obiekty leżały za blisko siebie, jazda mogła być dynamiczniejsza, a auta zachowywały się nienaturalnie. Na tej podstawie powstała wersja 0.6.
- Wersja 0.6: autor uruchomił ją 17.12.2026. Uwagi: ogólnie dobrze, ale nadal za mało dynamicznie, a szlak kulek był zbyt przewidywalny (prowadził prosto do kolejnego kryształu). Na tej podstawie powstała wersja 0.7 (losowe szlaki, delfin, szybsza jazda, nowa muzyka, dźwięki i efekty).
- Wersja 0.7: autor uruchomił ją 18.12.2026 przed wysłaniem na gałąź projektu.
  - Desktop i VR: uruchomione przez autora 18.12.2026; urządzenie i wynik do uzupełnienia (bez raportu nie wpisuję „zaliczono”)
  - BIOPAC: NIE TESTOWANO (`MARKER_MODE = 'OFF'`)
  - Pełne 300 s: NIE TESTOWANO (wymaga licencji pełnej lub Lite)
- Kontrola automatyczna bez Vizarda (18.12.2026):
  - wersja 0.7, kompilacja interpreterem z Vizarda 8 (Python 3.13) i składnia zgodna z Pythonem 3.8: ZALICZONO;
  - wersja 0.7, symulacja całej sesji na atrapach modułów `viz` i `openxr`, desktop i VR: ZALICZONO. Objęła pełne 300 s z automatycznym graczem: prędkości do 78 m/s, combo, kulki, TURBO, rozbijanie i zderzenia, cztery ataki delfina z laserami i zestrzeleniem, markery 1, 2, 4, 5, 11, 13 i 21–28 (28 w osobnym przebiegu, w którym gracz omija lasery, oraz przy ucieczce delfina na początku wyciszenia), muzykę i szum jazdy, brak resztek efektów po końcu, reset w trakcie ataku, przejezdność wszystkich 281 szlaków (największe nachylenie 0,160 przy limicie 0,16) i tę samą trasę przy różnym sterowaniu;
  - wersja 0.5, migotanie w podglądzie komputerowym, próg 3 błysków na sekundę (WCAG 2.3.1): NIE ZALICZONO. Wersji 0.6 i 0.7 nie mierzono. Szczegóły są w sekcji „Bezpieczeństwo i ograniczenia”.

  Ta kontrola nie zastępuje testu w Vizardzie ani w goglach.

Do sprawdzenia w Vizardzie:
- czy auta jadą i zmieniają pasy naturalnie, a trafione odlatują na bok, nie w stronę gracza;
- czy rozszerzający się kadr na monitorze pomaga, a nie męczy;
- czy delfin jest dobrze widoczny i czytelny, czy ostrzeżenie przed strzałem i czerwony pierścień na drodze dają dość czasu na unik oraz czy laser i zestrzelenie wyglądają dobrze;
- czy losowe szlaki dają się przejechać przy najwyższej prędkości i czy świecąca linia nie razi;
- czy słupki odblaskowe nie migoczą nieprzyjemnie;
- czy cztery warstwy muzyki grają równo i bez przerwy na końcu pętli (ok. 25,6 s) oraz czy szum jazdy nie ma trzasku na końcu pętli (2 s);
- czytelność prędkościomierza;
- czy `viz.playSound` odtwarza nakładające się dźwięki bez przerywania (dokumentacja tego nie opisuje) i czy całość nie jest za głośna;
- czy efekty są wyraźne, ale nie zasłaniają drogi i nie rażą w goglach;
- płynność klatek w VR, zwłaszcza w TURBO;
- trudność: czy przy najwyższej prędkości da się zbierać kryształy i omijać auta;
- czytelność polskich znaków na tablicy i licznika combo w goglach;
- komfort przy 223–281 km/h i na zakrętach.

## Bezpieczeństwo i ograniczenia
- **Migające światło: ryzyko przy padaczce fotogennej.** W grze nakłada się wiele szybkich, jasnych efektów. W pomiarze wersji 0.5 na podglądzie komputerowym (17.12.2026) środek obrazu przekraczał zalecany próg 3 błysków na sekundę: zwykle było to 3,5–5, a w pojedynczych miejscach do 7,5. Dotyczyło to ok. 3–6% badanych pól obrazu. Po pomiarze ściszyłem pierścienie, odłamki i bramy, a w wersji 0.6 rozsunąłem kryształy, bramy i łuki, ale wzrosła też prędkość. W wersji 0.7 doszły słupki odblaskowe co 16 m, linia szlaku, pociski i wybuchy delfina, a prędkość jeszcze wzrosła. Pomiaru nie powtórzyłem, więc nie wiadomo, czy wersja 0.7 mieści się w progu. Dlatego **osoby z padaczką, z napadami w wywiadzie lub wrażliwe na migające światło nie powinny brać udziału.** Migotanie ograniczają:
  - wspólny limit białych rozbłysków: najwyżej dwa na sekundę, kolejne zdarzenia sygnalizuje kolor, ruch i dźwięk;
  - bramy i łuki tunelu przygasają, zanim przelecą obok oczu;
  - iskry i odłamki jaśnieją dopiero, gdy się rozlecą, a kulki z bliska nie rosną w polu widzenia;
  - brak rozbłysków całego obrazu i stroboskopu.
- **Złudzenie ruchu (wekcja) jest tu bardzo silne**, bo auto przyspiesza do ok. 223 km/h, a w TURBO do ok. 281 km/h, a słupki przy drodze dodatkowo wzmacniają wrażenie prędkości. Przyspieszenia sięgają 12 m/s² (20 m/s² w TURBO, 12 m/s² przy pełnym hamowaniu), więc choroba symulatorowa jest bardziej prawdopodobna niż przy spokojnej jeździe. Ryzyko ograniczają:
  - **brak programowego obrotu i przesuwania widoku**: na zakrętach droga wygina się przed autem i płynie w stronę gracza, a w VR o kierunku patrzenia decyduje wyłącznie głowa;
  - nieruchome niebo, słońce, góry i miasto jako stałe odniesienie oraz stały kokpit jako rama;
  - łagodne zakręty o promieniu co najmniej ok. 360 m, przedzielone prostymi;
  - płynne zmiany prędkości, bez skoków;
  - brak wstrząsów, drgań i przechyłów, także przy zderzeniu: trafione auto i odłamki lecą do przodu i na bok, a prędkość spada płynnie;
  - hamulec działa zawsze i zatrzymuje auto. Kosztuje combo, ale nigdy nie kończy sesji;
  - dopasowanie fotela tylko na postoju, nigdy w trakcie jazdy;
  - wariant `GENTLE` dla osób, którym pełna prędkość nie odpowiada;
  - delfin zawsze pływa daleko z przodu (ok. 70–105 m), a jego pociski spadają na drogę co najmniej kilkadziesiąt metrów przed autem, nigdy nie lecą w twarz gracza. Trafienie nie potrząsa obrazem: działa jak zderzenie (dźwięk, wibracja, iskry przy masce, płynny spadek prędkości).
- **Dźwięk:** muzyka narasta płynnie przez sekundę i cichnie po zatrzymaniu auta. Pojedyncze dźwięki są krótkie (szczyt ok. 30% skali) i wynikają z działania uczestnika albo z ataku delfina, który zawsze poprzedza ostrzeżenie. Szum jazdy jest cichy (szczyt ok. 14% skali) i milknie po zatrzymaniu. Głośność w goglach trzeba ustawić przed sesją.

W każdej chwili można zahamować, zamknąć oczy, zdjąć gogle lub nacisnąć ESC. Doświadczenie odbywa się na siedząco.

- Doświadczenie celowo podnosi pobudzenie. Nie jest przeznaczone dla osób, którym silne bodźce lub rywalizacja mogą szkodzić. Osoby wrażliwe na chorobę lokomocyjną powinny zacząć od trybu desktop i wariantu `GENTLE`.
- Prototyp dydaktyczny, nie zwalidowana interwencja kliniczna. Nie zapisuje żadnych danych uczestnika, także wyników combo.

## Zasoby i autorstwo
Zobacz [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md).

## Licencja
GPL-3.0 dla kodu źródłowego, z zastrzeżeniem sprawdzenia zgodności z licencją środowiska wykonawczego. Wygenerowane dźwięki i muzyka w `assets/audio`: CC BY-SA 4.0.

Prototyp badawczy, nie zwalidowana interwencja kliniczna.
