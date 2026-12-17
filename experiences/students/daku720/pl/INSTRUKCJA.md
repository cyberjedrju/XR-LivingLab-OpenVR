[Wersja angielska](../en/README.md)

# Pawilon trzech głosów

## Autorstwo i cytowanie
- Autorzy: Dawid K. s35108
- Rok powstania: 2026
- Tytuł projektu: Pawilon trzech głosów
- Adres oryginalnego projektu: https://github.com/DaKU720/XR-LivingLab-OpenVR/tree/daku720-projekt/experiences/students/daku720
- Licencja kodu: GPL-3.0
- Preferowany sposób cytowania: Dawid K. s35108 (2026). *Pawilon trzech głosów* [Doświadczenie VR, wersja beta, zajęcia 3]. XR Living Lab, IP PAN. https://github.com/DaKU720/XR-LivingLab-OpenVR/tree/daku720-projekt/experiences/students/daku720
- Informacja o wkładzie własnym i wykorzystanych wcześniejszych pracach: `main.py` powstał na podstawie [szablonu XR Living Lab](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/template/main.py) (GPL-3.0). Z szablonu bez zmian zachowano wybór Desktop / VR (OpenXR), sterowanie, obsługę przycisków kontrolera i stopkę markerów BIOPAC. Wkład własny (2026-12-07): cała sekcja sceny, czyli pawilon nad wodą, ustawienie i wczytanie popiersia, zapasowe generatywne dzieło abstrakcyjne, odbicie w wodzie, sekwencja trzech opinii z płynnym pojawianiem się i znikaniem oraz markery zdarzeń 11-14. Wkład własny na zajęcia 3 (2026-12-07): przebieg w trzech etapach (instrukcja w aplikacji, ćwiczenie, pytanie refleksyjne i komunikat zakończenia), markery 15-17, stan końcowy z możliwością powtórzenia. Model popiersia „Marble Bust 01” jest autorstwa Rico Cilliersa (Poly Haven, CC0), zob. [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md).

Autorzy zachowują prawa autorskie do własnego wkładu. Zobacz [zasady współpracy i autorstwa](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/pl/ZASADY_WSPOLPRACY.md).

## Cel i mechanizm psychologiczny
Projekt realizuje ćwiczenie nr 6 z [katalogu ćwiczeń kursu](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/pl/katalog_cwiczen_psychologicznych.md): „Dzieło pozostaje, oceny się zmieniają”.

- **Cel:** ćwiczenie decentracji, czyli patrzenia na oceny i myśli jak na zdarzenia psychiczne, które pojawiają się i mijają, a nie jak na fakty o świecie.
- **Mechanizm:** uczestnik ogląda jedno niezmienne dzieło. Kolejno pojawiają się trzy wiarygodne, wzajemnie sprzeczne opinie o nim: lekceważąca („Zimna, martwa kopia. Nic tu nowego.”), emocjonalna („Ta twarz jest taka spokojna. Aż chce się zwolnić.”) i formalna („Proporcje i obróbka marmuru są po prostu mistrzowskie.”). Każda opinia płynnie się pojawia, trwa i znika, a dzieło pozostaje takie samo. Na końcu opinie znikają i uczestnik zostaje z samym dziełem. Kontrast „zmienna ocena wobec stałego obiektu” ma ułatwić zauważenie, że ocena jest czymś, co się pojawia w umyśle, a nie cechą dzieła.

Ćwiczenie jest inspirowane mechanizmami MBCT (decentracja). Nie jest pełnym protokołem terapii.

## Źródła naukowe
- Segal, Z. V., Williams, J. M. G., Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press.
- Beck, J. S. (2020). *Cognitive Behavior Therapy: Basics and Beyond* (3rd ed.). Guilford Press.

Obie pozycje to literatura wyjściowa katalogu ćwiczeń kursu.

## Element artystyczny i jego funkcja
W centrum pawilonu, na ciemnym cokole, stoi marmurowe popiersie w stylu klasycznym: skan 3D „Marble Bust 01” (Rico Cilliers, Poly Haven, CC0), przeskalowany do około 85 cm i ustawiony na wysokości oczu. Klasyczna rzeźba prowokuje skrajnie różne oceny: dla jednych jest martwą kopią, dla innych źródłem spokoju, dla jeszcze innych pokazem mistrzostwa technicznego. Dzięki temu trzy sprzeczne opinie są wiarygodne.

Gdy pliku modelu brakuje, program wyświetla zapasowe dzieło generatywne: abstrakcję z pierścieni, kul i linii, z osobnym zestawem opinii.

Dzieło jest **materiałem ćwiczenia**, nie tłem. Jest obiektem wszystkich trzech ocen, a jego niezmienność stanowi oś mechanizmu: oceny się zmieniają, dzieło nie. Dzieło jest statyczne i wygląda zawsze tak samo. Woda dookoła pawilonu i odbicie pawilonu w wodzie wspierają motyw „ten sam obiekt, różne obrazy”.

Środowisko: realistyczne nr 10 „Pawilon nad wodą” z [katalogu środowisk](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/pl/pomysly_na_srodowiska.md).

## Scenariusz: co uczestnik widzi i robi
Uczestnik siedzi w pawilonie nad spokojną wodą, przed nim na cokole stoi marmurowe popiersie. Nie musi niczego klikać ani się przemieszczać: jego zadaniem jest patrzeć na dzieło i obserwować, co dzieje się w umyśle, gdy pojawiają się kolejne oceny. Teksty wyświetlają się nad dziełem i płynnie pojawiają się i znikają.

1. **Wprowadzenie:** dwie krótkie plansze z instrukcją: usiąść wygodnie, dzieło się nie zmieni, pojawią się opinie, nie trzeba ich oceniać, tylko zauważyć, jak przychodzą i odchodzą.
2. **Ćwiczenie:** chwila samego dzieła, potem kolejno trzy sprzeczne opinie (lekceważąca, emocjonalna, formalna), a na końcu cisza: znowu samo dzieło, bez ocen.
3. **Zakończenie:** pytanie refleksyjne („Co się zmieniało: dzieło czy opinie? Która opinia przyciągnęła Cię najbardziej? Potraktuj ją jak myśl, która przyszła i odeszła.”), potem podziękowanie i informacja, jak wyjść (ESC) albo powtórzyć (R). Komunikat zakończenia zostaje na ekranie, dopóki uczestnik nie wybierze.

Mechanizm: zestawienie niezmiennego dzieła ze zmiennymi ocenami ma ułatwić decentrację. Pytanie refleksyjne przenosi tę obserwację z opinii o dziele na własne myśli.

## Procedura i czas trwania
Wersja beta (zajęcia 3) trwa 280 s, licząc od naciśnięcia ENTER:

| Czas (s) | Etap | Co widać | Marker |
|---|---|---|---|
| przed startem | | dzieło i podpowiedź „ENTER: start, R: reset, ESC: wyjście” | |
| 0 | start | | 1 START |
| 2-30 | wprowadzenie | dwie plansze instrukcji (po około 14 s, przejścia 3 s) | |
| 30-55 | ćwiczenie: orientacja | samo dzieło | 15 EXERCISE |
| 55-95 | ćwiczenie: opinia 1 | 5 s pojawiania się, 30 s widoczności, 5 s znikania | 11 OPINION_1 |
| 100-140 | ćwiczenie: opinia 2 | jak wyżej | 12 OPINION_2 |
| 145-185 | ćwiczenie: opinia 3 | jak wyżej | 13 OPINION_3 |
| 185-225 | ćwiczenie: cisza | samo dzieło, bez opinii | 14 SILENCE |
| 225-255 | zakończenie: refleksja | pytanie refleksyjne | 16 REFLECTION |
| 255-280 | zakończenie | podziękowanie, „ESC: wyjście, R: powtórzenie” | 17 OUTRO |
| 280 | koniec sesji | komunikat zakończenia zostaje do R albo ESC | 2 END |

Czas 280 s mieści się w limicie 5 minut. Oś czasu (kolejność i czasy markerów, brak nakładania się tekstów) sprawdzono symulacją logiki etapów poza Vizardem.

## Sterowanie w trybie desktop i VR
| Klawiatura | Kontroler Quest | Działanie |
|---|---|---|
| Strzałki | ruch głowy | rozglądanie (kamera nie jest przesuwana przez program) |
| ENTER | A | start sesji (wprowadzenie, ćwiczenie, zakończenie) |
| SPACE | prawy spust | marker testowy |
| E | B | wcześniejsze zakończenie sesji (marker END, komunikat zakończenia) |
| R | brak | przerwanie i reset do stanu początkowego; po zakończeniu: powtórzenie (potem ENTER) |
| HOME | brak | przywrócenie widoku na monitorze |
| ESC | brak | przerwanie i zamknięcie |

Przy starcie program pyta o tryb: Desktop / Monitor albo VR / Gogle (OpenXR). Jeśli VR się nie uruchomi, program przechodzi do trybu desktop.

## Instalacja, wersja Vizarda i zależności
- WorldViz Vizard 8.3.1 na Windows. Do zajęć potrzebna jest licencja Lite lub wyższa (Free kończy skrypt po 5 minutach).
- Otwórz `main.py` w edytorze Vizarda, naciśnij F5 i wybierz tryb.
- Pawilon, woda i wzgórza są generowane kodem (`vizshape`, `viz.addText3D`). Jedynym plikiem zewnętrznym jest model popiersia w `assets/marble_bust_01/` (glTF z teksturami, około 0,9 MB), wczytywany ścieżką względną od położenia skryptu.
- BIOPAC nie jest wymagany (`MARKER_MODE = 'OFF'`).

## Hipoteza dotycząca EDA i HRV
Plan, bez wyników. Pomiary nie zostały wykonane.

- Pojawienie się każdej opinii (markery 11, 12, 13) może wywołać krótką reakcję orientacyjną, widoczną jako przejściowy wzrost przewodnictwa skóry (SCR lub wzrost SCL) w ciągu kilku sekund od markera.
- W fazie ciszy (od markera 14 SILENCE do markera 16 REFLECTION) SCL może być niższe, a RMSSD wyższe niż w fazie opinii.
- Porównanie z pięciominutowym pomiarem bazowym według [protokołu BIOPAC](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/pl/protokol_biopac.md). Zmiany HRV lub EDA nie dowodzą poprawy dobrostanu.

Markery zdarzeń: 1 START, 2 END, 3 TEST, 4 ABORT, 5 RESET (z szablonu) oraz 11 OPINION_1, 12 OPINION_2, 13 OPINION_3, 14 SILENCE, 15 EXERCISE, 16 REFLECTION, 17 OUTRO (nowe). W trybie OFF markery są tylko wypisywane w konsoli, bez sprzętu.

## Testy i sprzęt
Stanowisko: Windows 11 Pro (build 26300), NVIDIA GeForce RTX 5050, Vizard 8.3.1 (testy wykonano w edycji Free), 2026-12-07.

- Desktop: ZALICZONO. Scena wyświetla się, strzałki działają, START uruchamia sekwencję, R przerywa i resetuje (markery 4 i 5). Opinia 1 pojawiła się 30 s po START (marker 11) w wersji z dziełem abstrakcyjnym; kod sekwencji jest ten sam.
- Popiersie: ZALICZONO. Model wczytany ze ścieżki względnej (komunikat „Popiersie wczytane” w konsoli), widoczny na cokole, zwrócony do widza, z teksturą marmuru.
- Opinie w wersji z popiersiem: ZALICZONO dla opinii 1 (marker 11 równo 30,0 s po START). Opinie 2 i 3 oraz pełna sekwencja 300 s: NIE TESTOWANO
- Czysty klon na innym komputerze: NIE TESTOWANO
- Pełna sekwencja 300 s: NIE TESTOWANO (wymaga licencji Lite)
- ESC zamyka: ZALICZONO
- F5 ponowne uruchomienie: ZALICZONO (Relaunch w edytorze, scena startuje od nowa)
- VR: NIE TESTOWANO (brak gogli)
- BIOPAC: NIE TESTOWANO (tryb OFF działa bez aparatury, rejestracji nie wykonano)

Wersja beta (zajęcia 3):
- Symulacja osi czasu poza Vizardem (Python 3.13 z Vizarda, logika etapów wycięta z `main.py`): ZALICZONO. Markery 15, 11, 12, 13, 14, 16, 17 w czasach z tabeli, teksty nie nakładają się, komunikat zakończenia w pełni widoczny przy END.
- Pełna sekwencja 280 s w Vizardzie na monitorze (2026-12-07, wersja z popiersiem): ZALICZONO. Markery względem START: 15 EXERCISE 30,0 s, 11 OPINION_1 55,0 s, 12 OPINION_2 100,0 s, 13 OPINION_3 145,0 s, 14 SILENCE 185,0 s, 16 REFLECTION 225,0 s, 17 OUTRO 255,0 s, 2 END 280,0 s (odchyłki do 6 ms). Skrypt nie został przerwany przez limit edycji Free.
- Komunikat zakończenia po END: ZALICZONO (napis z „ESC: wyjście, R: powtórzenie” został na ekranie po markerze END)
- Powtórzenie po zakończeniu (R, potem ENTER): NIE TESTOWANO
- Przerwanie w trakcie (R: markery 4 i 5; ESC: marker 4 i zamknięcie): NIE TESTOWANO w wersji beta
- VR: NIE TESTOWANO (brak gogli)

## Plan poprawek przed zajęciami 4
- Pełna próba na monitorze i poprawa czytelności tekstów (wielkość, wysokość nad dziełem).
- Próba w goglach na wspólnym stanowisku, w tym wygoda czytania tekstu 3D.
- Rozważenie cichego dźwięku wody (tylko zasób CC0 ze sprawdzonym źródłem).
- Ocena użyteczności i ewentualnie pomiar BIOPAC według protokołu kursu.

## Bezpieczeństwo i ograniczenia
- Kamera nie jest przesuwana przez program. W VR ruch wynika tylko ze śledzenia głowy. Zalecana pozycja siedząca.
- Brak migotania i nagłych bodźców. Tekst pojawia się i znika płynnie w ciągu 5 s.
- Opinie są neutralne i dotyczą dzieła, a nie uczestnika. Ćwiczenie nie wymaga ujawniania osobistych przeżyć.
- Uczestnik może w każdej chwili przerwać (ESC, R). Po resecie scena wraca do stanu początkowego (brak tekstów, podpowiedź startowa, widok na wprost).
- Pytanie refleksyjne dotyczy opinii o dziele i nie wymaga odpowiedzi na głos ani zapisu.
- Odbicie w wodzie jest uproszczone (lustrzana kopia geometrii), bez dźwięku. Popiersie jest wyświetlane bez oświetlenia sceny (sama tekstura skanu), bo materiał PBR z glTF renderował się w Vizardzie prawie na czarno. Tekst jest tylko po polsku.
- Prototyp nie zapisuje żadnych danych uczestników.

## Zasoby i autorstwo
Zobacz [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md).

## Licencja
GPL-3.0 dla kodu źródłowego, z zastrzeżeniem sprawdzenia zgodności z licencją środowiska wykonawczego.

Prototyp badawczy, nie zwalidowana interwencja kliniczna.
