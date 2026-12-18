[Wersja angielska](../en/README.md)

# Wyspa nad ocenami

**Status: wersja beta 0.2 (zajęcia 3).** Pełna sekwencja około 5 minut (wprowadzenie, ćwiczenie, zakończenie), interakcja „puść opinię”, pauza, reset, dźwięk i markery. Do dopracowania na zajęciach 4: testy w goglach i z uczestnikami, poprawki tekstów.

## Autorstwo i cytowanie
- Autorzy: Maksymilian Wójcicki (GitHub: s35353-Butcher)
- Rok powstania: 2026
- Tytuł projektu: Wyspa nad ocenami
- Adres oryginalnego projektu: https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/s35353-butcher
- Licencja kodu: GPL-3.0
- Preferowany sposób cytowania: Wójcicki, M. (2026). *Wyspa nad ocenami* [Doświadczenie VR, wersja 0.2]. XR Living Lab, IP PAN. https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/s35353-butcher
- Informacja o wkładzie własnym i wykorzystanych wcześniejszych pracach: własna scena (wyspy, chmury, rzeźby, drzewa), własny proceduralny obraz „Horyzont albo oko”, karty opinii, przebieg ćwiczenia i dźwięki (generowane skryptem `sounds/generuj_dzwieki.py`). Z repozytorium XR Living Lab (GPL-3.0) przejęto: wybór trybu Desktop/OpenXR, obsługę kontrolera i stopkę markerów BIOPAC z `template/main.py` oraz funkcje `mesh`/`quad` wzorowane na `examples/leaves_on_stream`. Zmiany oznaczono w nagłówku `main.py` (2026-12-17).

Autorzy zachowują prawa autorskie do własnego wkładu. Zobacz [zasady współpracy i autorstwa](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/pl/ZASADY_WSPOLPRACY.md).

## Cel i mechanizm psychologiczny
Ćwiczenie nr 6 z katalogu: **„Dzieło pozostaje, oceny się zmieniają”**, czyli decentracja inspirowana MBCT. Uczestnik uczy się traktować oceny (cudze i własne) jako przemijające zdarzenia psychiczne, a nie jako fakty o świecie.

Obraz jest przez cały czas taki sam. Obok niego kolejno pojawiają się trzy wiarygodne i różne opinie: ciepła, niepokojąca i krytyczna. Każda opinia przypływa jak chmura. Uczestnik może ją świadomie „puścić” (O lub spust) albo poczekać, aż sama odpłynie. Puszczenie opinii to celowy akt decentracji: zauważam ocenę i pozwalam jej odejść, zamiast z nią dyskutować. Potem opinie znikają i uczestnik ogląda sam obraz. Zmienia się tylko interpretacja, a bodziec zostaje ten sam. To pozwala zauważyć różnicę między „tym, co widzę”, a „tym, co o tym myślę”.

Środowisko: *Galeria na unoszących się wyspach* (katalog środowisk przekraczających granice realizmu, nr 1). Widz stoi na nieruchomej wyspie, z której ma spokojny, stały punkt obserwacji.

## Źródła naukowe
- Segal, Z. V., Williams, J. M. G., & Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press.
- Teasdale, J. D., Moore, R. G., Hayhurst, H., Pope, M., Williams, S., & Segal, Z. V. (2002). Metacognitive awareness and prevention of relapse in depression: Empirical evidence. *Journal of Consulting and Clinical Psychology, 70*(2), 275–287.
- Fresco, D. M., Moore, M. T., van Dulmen, M. H. M., Segal, Z. V., Ma, S. H., Teasdale, J. D., & Williams, J. M. G. (2007). Initial psychometric properties of the Experiences Questionnaire: Validation of a self-report measure of decentering. *Behavior Therapy, 38*(3), 234–246.
- Leder, H., Belke, B., Oeberst, A., & Augustin, D. (2004). A model of aesthetic appreciation and aesthetic judgments. *British Journal of Psychology, 95*(4), 489–508.
- Katalog ćwiczeń psychologicznych w VR – CBT i MBCT, XR Living Lab IP PAN (ćwiczenie 6).

## Element artystyczny i jego funkcja
- **Obraz „Horyzont albo oko”** to własna abstrakcja wygenerowana w kodzie (stały seed, więc zawsze wygląda tak samo). Jest celowo wieloznaczny: elipsa może być słońcem albo okiem, łuki falami albo rzęsami, a ciemna pionowa forma drzwiami, postacią albo cieniem. Dzięki temu każda z trzech opinii jest wiarygodna i żadna nie jest „poprawna”. Obraz pełni rolę **kotwicy uwagi**, czyli tego, co się nie zmienia.
- **Karty opinii** wyglądają jak jasne chmurki. Pojawiają się obok obrazu i nigdy go nie zasłaniają, a po pewnym czasie odpływają w górę i bledną. To wizualna metafora myśli jako przemijających zdarzeń.
- **Otoczenie** tworzą unoszące się wyspy z drzewami i małymi rzeźbami-instalacjami, morze chmur i ciepłe niebo. Daje spokojne tło i poczucie przestrzeni, ale nie odciąga uwagi od obrazu. Chmury dryfują bardzo wolno (poniżej 1°/s).
- **Dźwięk** to cichy, zapętlony szum wiatru z miękkim akordem tła oraz delikatny dzwonek przy pojawieniu się opinii. Sygnalizuje nową myśl bez nagłego bodźca. Klawisz M wycisza tło.

## Procedura i czas trwania
Sesja trwa około 5 minut (`SESSION_SECONDS = 300`). Wszystkie czasy można zmienić na początku `main.py`. Na tablicy pod obrazem widać nazwę etapu (1/3, 2/3, 3/3) i krótką instrukcję.

| Czas | Etap | Co się dzieje |
|---|---|---|
| przed startem | — | Tablica powitalna: czas trwania, ENTER/A rozpoczyna |
| 0–45 s | **1/3 Wprowadzenie** | Powitanie i informacja o przerwaniu (E/B); wyjaśnienie ćwiczenia i sposobu puszczania opinii; spokojne rozejrzenie się |
| 45–75 s | **2/3 Ćwiczenie** | Uważne oglądanie obrazu: znajdź jeden szczegół, bez oceniania |
| 75 / 120 / 165 s | | Opinie 1, 2 i 3 (z cichym dzwonkiem). Uczestnik puszcza opinię (O/spust) albo opinia odpływa sama po 35 s |
| 210–255 s | | Pozostałe opinie odpływają; oglądanie samego obrazu, „co widzisz teraz?” |
| 255–300 s | **3/3 Zakończenie** | Uogólnienie (własne oceny też przychodzą i odchodzą), powrót uwagi do ciała i miejsca |
| 300 s | Koniec | Podziękowanie; ENTER/A – jeszcze raz, ESC – wyjście |

Pauza (P) zatrzymuje czas, karty opinii i chmury. R wraca do stanu początkowego, a ENTER/A rozpoczyna od nowa.

**Szybki test:** `QUICK_TEST = True` skraca wszystkie czasy do 30% (cała sesja ok. 90 s). Przydaje się przy licencji Vizard Free, która kończy skrypt po 5 minutach działania. Przed oddaniem ustaw `False`.

## Sterowanie w trybie desktop i VR
| Klawiatura | Kontroler Quest | Działanie |
|---|---|---|
| Strzałki | Ruch głowy | Rozglądanie (bez przemieszczania) |
| ENTER | A | Start sesji |
| O | Prawy spust | Puść widoczną opinię |
| N | — | Następna opinia od razu (dla prowadzącego / testu) |
| P | — | Pauza / wznowienie |
| SPACJA | — | Marker testowy |
| E | B | Zakończenie |
| R | — | Przerwanie i powrót do początku |
| M | — | Wycisz / włącz dźwięk tła |
| H | — | Ukryj/pokaż napisy |
| HOME | — | Przywrócenie widoku na monitorze |
| ESC | — | Przerwanie i zamknięcie |

W odróżnieniu od szablonu prawy spust nie wysyła markera testowego, tylko puszcza opinię. Marker testowy jest pod SPACJĄ.

## Instalacja, wersja Vizarda i zależności
WorldViz Vizard 8.3.1 na Windows. Otwórz `main.py` w edytorze Vizarda, naciśnij F5 i wybierz Desktop albo VR. Geometria i obraz są generowane w kodzie. Jedyne pliki zewnętrzne to własne dźwięki w `sounds/` (ładowane ścieżką względną do skryptu). Jeśli ich zabraknie, program działa dalej bez dźwięku. VR działa przez OpenXR (Quest przez Link lub Air Link).

Uwaga: na Windows 11 Smart App Control może zablokować bibliotekę `ToolkitPro…dll` Vizarda (błąd 4551 przy starcie). Trzeba wtedy wyłączyć Smart App Control w Zabezpieczeniach Windows.

## Hipoteza dotycząca EDA i HRV
Robocza: pojawienie się opinii, zwłaszcza niepokojącej (opinia 2), wywoła krótką fazową odpowiedź EDA, czyli reakcję orientacyjną. Po puszczeniu opinii przez uczestnika i w fazie oglądania samego obrazu (od markera 20 do 40) liczba odpowiedzi EDA spadnie, a HRV (RMSSD) będzie wyższe niż w fazie opinii (markery 10–15).

| Kod | Zdarzenie |
|---|---|
| 1 | START – początek sesji (wprowadzenie) |
| 2 | END – koniec |
| 3 | TEST |
| 4 | ABORT – przerwanie |
| 5 | RESET |
| 6 / 7 | PAUSE / RESUME |
| 30 | EXERCISE_START – początek ćwiczenia |
| 10 / 11 / 12 | Pojawienie się opinii 1 / 2 / 3 |
| 13 / 14 / 15 | Uczestnik puścił opinię 1 / 2 / 3 |
| 20 | OPINIONS_CLEARED – opinie odpłynęły, sam obraz |
| 40 | CLOSING_START – początek zakończenia |

## Testy i sprzęt
- Logika: cała sekwencja 300 s, pauza, puszczanie opinii, reset, ponowny start i wyjście sprawdzone poza Vizardem (atrapa modułów `viz`), z podglądem renderu sceny.
- Desktop: NIE TESTOWANO (do uzupełnienia po uruchomieniu F5)
- VR: NIE TESTOWANO
- BIOPAC: NIE TESTOWANO (domyślnie `MARKER_MODE = 'OFF'`)

## Bezpieczeństwo i ograniczenia
- Brak wymuszonego ruchu kamery. W VR działa tylko śledzenie głowy, a chmury dryfują bardzo wolno.
- W każdej chwili można przerwać (E/B, R, ESC). Napisy informują o tej możliwości.
- Pauza (P) w dowolnym momencie; brak nagłych dźwięków (dzwonek jest cichy, z łagodnym narastaniem).
- Ćwiczenie nie wymaga ujawniania osobistych przeżyć ani wpisywania myśli. Nie zapisuje żadnych danych uczestnika.
- Ograniczenia wersji beta: brak nagranego głosu (instrukcje tylko jako tekst), teksty opinii wymagają oceny przez uczestników, karty opinii czytelne tylko z przodu, brak testów w goglach i z BIOPAC, dźwięk zależy od obsługi WAV w danej instalacji Vizarda.

## Zasoby i autorstwo
Zobacz [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md).

## Licencja
GPL-3.0 dla kodu źródłowego, z zastrzeżeniem sprawdzenia zgodności z licencją środowiska wykonawczego.

Prototyp badawczy, nie zwalidowana interwencja kliniczna.
