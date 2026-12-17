[Wersja angielska](../en/README.md)

# Wyspa nad ocenami

**Status: wersja robocza 0.1 (zajęcia 1–2).** Działająca scena artystyczna i szkic sekwencji; pełne pięciominutowe ćwiczenie zostanie dopracowane na zajęciach 3.

## Autorstwo i cytowanie
- Autorzy: Maksymilian Wójcicki (GitHub: s35353-Butcher)
- Rok powstania: 2026
- Tytuł projektu: Wyspa nad ocenami
- Adres oryginalnego projektu: https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/s35353-butcher
- Licencja kodu: GPL-3.0
- Preferowany sposób cytowania: Wójcicki, M. (2026). *Wyspa nad ocenami* [Doświadczenie VR, wersja 0.1]. XR Living Lab, IP PAN. https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/s35353-butcher
- Informacja o wkładzie własnym i wykorzystanych wcześniejszych pracach: własna scena (wyspy, chmury, rzeźby, drzewa), własny proceduralny obraz „Horyzont albo oko”, karty opinii i przebieg ćwiczenia. Z repozytorium XR Living Lab (GPL-3.0) przejęto: wybór trybu Desktop/OpenXR, obsługę kontrolera i stopkę markerów BIOPAC z `template/main.py` oraz funkcje `mesh`/`quad` wzorowane na `examples/leaves_on_stream`. Zmiany oznaczono w nagłówku `main.py` (2026-12-17).

Autorzy zachowują prawa autorskie do własnego wkładu. Zobacz [zasady współpracy i autorstwa](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/pl/ZASADY_WSPOLPRACY.md).

## Cel i mechanizm psychologiczny
Ćwiczenie nr 6 z katalogu: **„Dzieło pozostaje, oceny się zmieniają”**, czyli decentracja inspirowana MBCT. Uczestnik uczy się traktować oceny (cudze i własne) jako przemijające zdarzenia psychiczne, a nie jako fakty o świecie.

Obraz jest przez cały czas taki sam. Obok niego kolejno pojawiają się trzy wiarygodne i różne opinie: ciepła, niepokojąca i krytyczna. Każda opinia przypływa, chwilę jest widoczna i odpływa jak chmura. Potem opinie znikają i uczestnik ogląda sam obraz. Zmienia się tylko interpretacja, a bodziec zostaje ten sam. To pozwala zauważyć różnicę między „tym, co widzę”, a „tym, co o tym myślę”.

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

## Procedura i czas trwania
Szkic sekwencji (około 5 minut, `SESSION_SECONDS = 300`). Czasy można zmienić na początku `main.py`.

| Czas | Etap |
|---|---|
| przed startem | Tablica powitalna, ENTER/A rozpoczyna |
| 0–20 s | Orientacja: rozejrzenie się, informacja o możliwości przerwania |
| 20–40 s | Uważne oglądanie obrazu, bez oceniania |
| 40 / 95 / 150 s | Pojawiają się opinie 1, 2 i 3. Poprzednia odpływa, gdy pojawia się następna |
| 205 s | Wszystkie opinie odpływają; patrzenie na sam obraz |
| 265 s | Refleksja: własne myśli też przychodzą i odchodzą |
| 300 s | Zakończenie |

Opinię można też wywołać wcześniej klawiszem O albo spustem, we własnym tempie lub w celach testowych.

## Sterowanie w trybie desktop i VR
| Klawiatura | Kontroler Quest | Działanie |
|---|---|---|
| Strzałki | Ruch głowy | Rozglądanie (bez przemieszczania) |
| ENTER | A | Start sesji |
| O | Prawy spust | Następna opinia |
| SPACJA | — | Marker testowy |
| E | B | Zakończenie |
| R | — | Przerwanie i reset |
| H | — | Ukryj/pokaż napisy |
| HOME | — | Przywrócenie widoku na monitorze |
| ESC | — | Przerwanie i zamknięcie |

## Instalacja, wersja Vizarda i zależności
WorldViz Vizard 8.3.1 na Windows. Otwórz `main.py` w edytorze Vizarda, naciśnij F5 i wybierz Desktop albo VR. Skrypt nie potrzebuje zewnętrznych plików, modeli ani tekstur, bo cała geometria i obraz są generowane w kodzie. VR działa przez OpenXR (Quest przez Link lub Air Link).

Uwaga: na Windows 11 Smart App Control może zablokować bibliotekę `ToolkitPro…dll` Vizarda (błąd 4551 przy starcie). Trzeba wtedy wyłączyć Smart App Control w Zabezpieczeniach Windows.

## Hipoteza dotycząca EDA i HRV
Robocza: pojawienie się opinii, zwłaszcza niepokojącej (opinia 2), wywoła krótką fazową odpowiedź EDA, czyli reakcję orientacyjną. W fazie oglądania samego obrazu po odpłynięciu opinii (od markera 20 do 21) liczba odpowiedzi EDA spadnie, a HRV (RMSSD) będzie wyższe niż w fazie opinii (markery 10–12). Markery: START 1, END 2, TEST 3, ABORT 4, RESET 5, OPINION_1–3 → 10–12, OPINIONS_CLEARED 20, REFLECTION 21.

## Testy i sprzęt
- Kod: sprawdzono składnię i logikę sekwencji poza Vizardem (atrapa modułów `viz`), z podglądem renderu sceny.
- Desktop: NIE TESTOWANO (do uzupełnienia po uruchomieniu F5)
- VR: NIE TESTOWANO
- BIOPAC: NIE TESTOWANO (domyślnie `MARKER_MODE = 'OFF'`)

## Bezpieczeństwo i ograniczenia
- Brak wymuszonego ruchu kamery. W VR działa tylko śledzenie głowy, a chmury dryfują bardzo wolno.
- W każdej chwili można przerwać (E/B, R, ESC). Napisy informują o tej możliwości.
- Ćwiczenie nie wymaga ujawniania osobistych przeżyć ani wpisywania myśli. Nie zapisuje żadnych danych uczestnika.
- Ograniczenia wersji 0.1: brak dźwięku i nagranego głosu, teksty opinii robocze, czasy etapów do dopracowania na zajęciach 3, karty opinii widoczne tylko z przodu.

## Zasoby i autorstwo
Zobacz [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md).

## Licencja
GPL-3.0 dla kodu źródłowego, z zastrzeżeniem sprawdzenia zgodności z licencją środowiska wykonawczego.

Prototyp badawczy, nie zwalidowana interwencja kliniczna.
