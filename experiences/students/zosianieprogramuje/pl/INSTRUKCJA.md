[Wersja angielska](../en/README.md)

# DeadArt Simulator

## Autorstwo i cytowanie
- Autorka: zosianieprogramuje
- Rok powstania: 2026
- Tytuł projektu: DeadArt Simulator
- Adres oryginalnego projektu: https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/zosianieprogramuje
- Licencja kodu: GPL-3.0
- Preferowany sposób cytowania: zosianieprogramuje (2026). *DeadArt Simulator* [Doświadczenie VR, wersja 0.1]. XR Living Lab, IP PAN. https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/zosianieprogramuje
- Informacja o wkładzie własnym i wykorzystanych wcześniejszych pracach: kod uruchomienia (wybór Desktop/VR), obsługa kontrolera i stopka markerów BIOPAC pochodzą z [szablonu XR Living Lab](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/template) (GPL-3.0). Scena, przedmioty, interakcje, schnąca farba i dokumentacja są wkładem własnym (2026-12-18). Inspiracja artystyczna: martwe natury Paula Cézanne'a (domena publiczna); w scenie nie użyto reprodukcji obrazów.

Autorzy zachowują prawa autorskie do własnego wkładu. Zobacz [zasady współpracy i autorstwa](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/pl/ZASADY_WSPOLPRACY.md).

## Koncepcja
Uczestnik stoi w szkicowej, czarno-białej sali przed jedynym kolorowym elementem: świeżo namalowaną martwą naturą w złotej ramie. Przedmioty na obrazie (jabłka, brzoskwinia, cytryna, dzbanek, słój, filiżanka) można przekładać, wyjmować poza ramę (stają się wtedy białym szkicem na półce) i duplikować. Najpierw uczestnik układa kompozycję tak, jak lubi, także symetrycznie. Farba jednak schnie: z każdą minutą przedmioty poruszają się wolniej, aż obraz zastyga taki, jaki jest.

## Cel i mechanizm psychologiczny
**Cel:** zwiększenie tolerancji na uczucie, że „coś jest nie tak” (asymetria, niedoskonałość), oraz doświadczenie, że chęć poprawiania słabnie sama, bez wykonywania poprawki.

**Grupa docelowa:** dorośli bez diagnozy klinicznej, odczuwający silną potrzebę porządku i symetrii. Projekt nie jest terapią, ekspozycją kliniczną ani diagnozą i nie jest przeznaczony do leczenia zaburzeń obsesyjno-kompulsyjnych.

**Mechanizm (inspiracje CBT i MBCT):**
1. **Eksperyment behawioralny (CBT):** sprawdzenie w praktyce przewidywania „jeśli zostawię to nierówno, nie wytrzymam”.
2. **Akceptacja ograniczonego czasu (schnąca farba):** możliwość poprawiania stopniowo znika; obraz kończy się, gdy farba wyschnie, nie gdy jest idealny.
3. **Uważne obserwowanie impulsu / decentracja (MBCT):** chęć poprawienia jako zdarzenie psychiczne, które można zauważyć, a nie polecenie (nawiązanie do ćwiczeń 5 i 6 z katalogu).
4. **Przeramowanie przez sztukę:** nierówna kompozycja jako decyzja artystyczna, jak w asymetrycznych martwych naturach Cézanne'a.

## Źródła naukowe
- Beck, J. S. (2020). *Cognitive Behavior Therapy: Basics and Beyond* (3rd ed.). Guilford Press.
- Bennett-Levy, J. i in. (2004). *Oxford Guide to Behavioural Experiments in Cognitive Therapy*. Oxford University Press.
- Segal, Z. V., Williams, J. M. G., Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press.
- Coles, M. E., Frost, R. O., Heimberg, R. G., Rhéaume, J. (2003). „Not just right experiences”: perfectionism, obsessive–compulsive features and general psychopathology. *Behaviour Research and Therapy*, 41(6), 681–700.

## Element artystyczny i jego funkcja
- **Martwa natura jako materiał ćwiczenia:** uczestnik dosłownie komponuje obraz; kompozycja (układ, równowaga, asymetria) jest tematem dzieła.
- **Styl Cézanne'a:** przedmioty zbudowane z kul, walców i brył obrotowych („traktować naturę przez walec, kulę i stożek”, list do Émile'a Bernarda, 1904), pomięty biały obrus, ciepłe boczne światło, ciemne tło.
- **Kolor kontra szkic:** tylko obraz (a w kolejnej wersji krytyk Emil) jest kolorowy; sala jest białym szkicem z grafitowymi konturami. Przedmiot wyjęty poza ramę traci kolor – rama wyznacza granicę dzieła.
- **Schnąca farba (główny motyw):** połysk mokrej farby na przedmiotach, obrusie i kleksie w rogu ramy stopniowo gaśnie; obraz zastyga.

## Procedura i czas trwania
Aktualna wersja (zajęcia 1–2): działające środowisko artystyczne z interakcjami i schnięciem farby w czasie 5 minut.

| Czas od startu | Stan farby | Co się dzieje |
|---|---|---|
| 0:00–2:00 | mokra | Pełna swoboda, ruch przedmiotu 0,5 s |
| 2:00–3:30 | lepka | Ruch wolniejszy (1,2 s), połysk słabnie |
| 3:30–4:15 | zastyga | Ruch tylko o jedno pole (2 s) |
| 4:15–5:00 | sucha | Przedmiotów nie można ruszyć |
| 5:00 | koniec | Marker END, komunikat końcowy |

Planowane na zajęcia 3 (pełne ćwiczenie): etapy wprowadzenie → porządek → odpuszczenie → zakończenie, toczenie i spadanie okrągłych przedmiotów zależne od tempa działania, krytyk sztuki Emil (mim) z pytaniami o odczucia, efekty „lepkiej” farby (smugi, przytrzymanie), spękania werniksu i galeria końcowa z martwymi naturami Cézanne'a.

## Sterowanie w trybie desktop i VR

| Klawiatura / mysz | Kontroler Quest | Działanie |
|---|---|---|
| ENTER | A | Start |
| Lewy przycisk myszy | Prawy spust + spojrzenie (celownik) | Wybór przedmiotu, potem wolnego pola |
| Q | — (planowane) | Duplikuj wybrany przedmiot (maks. 3 kopie) |
| X | — | Wyjmij wybrany przedmiot poza ramę (na półkę) |
| S | — | Pokaż oś symetrii (3 s) |
| Strzałki / HOME | Ruch głowy | Rozglądanie / powrót widoku |
| SPACE | — | Marker testowy |
| E | B | Zakończ |
| R | — | Przerwij i zacznij od nowa |
| ESC | — | Przerwij i wyjdź |

Operator może korzystać z klawiatury również w trybie VR.

## Instalacja, wersja Vizarda i zależności
Windows, WorldViz Vizard 8.3.1. Otwórz `main.py` w edytorze Vizarda, naciśnij F5 i wybierz Desktop lub VR (OpenXR). Brak plików zewnętrznych i dodatkowych bibliotek – scena jest w całości proceduralna.

## Markery

| Kod | Zdarzenie |
|---|---|
| 1 / 2 / 3 / 4 / 5 | START / END / TEST / ABORT / RESET |
| 20 / 21 / 22 | Przeniesienie / wyjęcie poza ramę / duplikat |
| 40 / 41 / 42 / 43 | Farba: mokra / lepka / zastyga / sucha |

Domyślnie `MARKER_MODE = 'OFF'` (tylko konsola, bez sprzętu). Opis trybów TTL i NDT: [protokół BIOPAC](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/pl/protokol_biopac.md).

## Hipoteza dotycząca EDA i HRV
Robocza: przejścia stanów farby (markery 41–43) i ograniczenie możliwości poprawiania wywołują krótkotrwały wzrost SCL, po którym w stanie „sucha” następuje spadek; RMSSD w ostatniej minucie wyższe niż w okresie „zastyga”. Zostanie doprecyzowana po dodaniu pytań krytyka i pomiaru tempa (zajęcia 3).

## Testy i sprzęt
- Desktop: NIE TESTOWANO
- VR: NIE TESTOWANO
- BIOPAC: NIE TESTOWANO
- Przerwanie i restart: NIE TESTOWANO
- Składnia i logika sesji (bez Vizarda, symulacja): ZALICZONO

## Bezpieczeństwo i ograniczenia
- Stały punkt widzenia, brak wymuszonego ruchu kamery, brak migotania i nagłych dźwięków.
- Nierówny układ nie ma żadnych konsekwencji; brak punktów i przegranej. Schnięcie farby to łagodne zakończenie, nie kara.
- Przerwanie w każdej chwili: R (od nowa) lub ESC (wyjście).
- Nie wymaga ujawniania osobistych przeżyć; nie zapisuje danych uczestnika.
- Ograniczenia wersji 0.1: duplikowanie i wyjmowanie poza ramę tylko z klawiatury; w VR wybór spojrzeniem; wygląd tekstu i grubość linii szkicu zależą od karty graficznej i wymagają sprawdzenia.

## Zasoby i autorstwo
Zobacz [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md).

## Licencja
GPL-3.0 dla kodu źródłowego, z zastrzeżeniem sprawdzenia zgodności z licencją środowiska wykonawczego.

Prototyp badawczy, nie zwalidowana interwencja kliniczna.
