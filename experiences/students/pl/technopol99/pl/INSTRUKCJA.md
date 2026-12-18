# Próg i punkt światła (Threshold and Point of Light)

## Dane projektu i autorstwo
- **Autor:** technopol99
- **Rok:** 2026
- **Tytuł:** Próg i punkt światła (*Threshold and Point of Light*)
- **Licencja:** MIT (kod i dokumentacja; szczegóły w `pl/LICENCJE_ZASOBOW.md`)
- **Adres oryginału:** `https://github.com/technopol99/XR-LivingLab-OpenVR/tree/projekt-vr-s35368/experiences/students/pl/technopol99`
- **Repozytorium bazowe:** `https://github.com/gpVRLABippas/XR-LivingLab-OpenVR`
- **Preferowany sposób cytowania:** technopol99 (2026). *Próg i punkt światła* [Oprogramowanie VR, WorldViz Vizard 8.3.1]. XR Living Lab OpenVR. `https://github.com/technopol99/XR-LivingLab-OpenVR/tree/projekt-vr-s35368/experiences/students/pl/technopol99`

## 1. Cel psychologiczny
Celem doświadczenia jest pokazanie i umożliwienie doświadczalnego porównania dwóch trybów przetwarzania uwagi: **rozproszenia przy nadmiarze bodźców** (wielozadaniowość / przeciążenie poznawcze) oraz **spokojnego, sekwencyjnego skupienia na jednym elemencie** (*single-tasking*, uważność w nurcie MBCT oraz elementy uziemienia *grounding* z CBT). Doświadczenie uczy zauważania momentu, w którym pole uwagi jest przeładowane, oraz przenoszenia jej na pojedynczy bodziec „tu i teraz” bez przymusu natychmiastowego ogarniania całości.

## 2. Rola sztuki
Estetyka *liminal space* (bezkresne pole, mgła, pojedyncze drzwi jako symboliczny próg) oraz wysoki nocny kontrast inspirowany fotografią z lampą błyskową i estetyką rastra (*dithering*) nie pełnią funkcji dekoracyjnej. Stanowią wizualną metaforę **zawężenia uwagi i emocjonalnego szumu**:
- **Dzień** eksponuje otwartą, pustą przestrzeń wypełnioną wieloma konkurującymi bodźcami.
- **Noc** gasi tło i kieruje jedną wiązkę światła na pojedynczy punkt w trawie — wizualizuje skupienie selektywne i jednocześnie pokazuje, jak w stresie lub zmęczeniu zanika szersza perspektywa.

## 3. Przebieg ćwiczenia (około 5 minut / 300 s)
| Czas | Faza (marker) | Tryb wizualny | Opis działania |
| --- | --- | --- | --- |
| 00:00–00:20 | `PHASE_0_INTRO` | Dzień | Wprowadzenie, spokojne rozejrzenie się po polu i drzwiach na horyzoncie. |
| 00:20–01:20 | `PHASE_1_DAY_OVERLOAD` | Dzień | Widać wszystkie 18 obiektów naraz. Użytkownik może zbierać najbliższy obiekt (`E`) lub obserwować rozproszenie uwagi. |
| 01:20–03:40 | `PHASE_2_NIGHT_FOCUS` | Noc | Ciemna mgła i światło punktowe wyodrębniają dokładnie jeden obiekt. Zbieranie (`E`) przenosi światło na kolejny punkt. |
| 03:40–04:30 | `PHASE_3_DAY_PERSPECTIVE` | Dzień | Powrót do pełnego horyzontu; refleksja nad kontrastem między uwagą zawężoną a szeroką. |
| 04:30–05:00 | `PHASE_4_REFLECTION` | Dzień | Wyciszenie i domknięcie sesji przed progiem (drzwiami). |

### Sterowanie (desktop)
- `S` — rozpoczęcie sesji 5-minutowej
- `Spacja` — ręczne przełączenie trybu Dzień / Noc (zapisywane jako marker)
- `E` — zebranie obiektu (w nocy: jedynego podświetlonego; w dzień: najbliższego)
- `R` — pełny restart sesji od 00:00
- `X` — bezpieczne przerwanie sesji (z ekranem podsumowania)
- `Esc` — wyjście z programu Vizard

## 4. Hipoteza
> Przejście z trybu ekspozycji na wielość bodźców (Dzień) do trybu skupienia na pojedynczym oświetlonym obiekcie (Noc), a następnie powrót do pełnego horyzontu (Dzień), będzie wiązało się u uczestników z wyższym subiektywnym poczuciem klarowności uwagi i niższym odczuwanym przeciążeniem poznawczym w fazie skupienia sekwencyjnego oraz z możliwością zaobserwowania zmiany wskaźników pobudzenia/regulacji (jeśli są mierzone).

**Zastrzeżenie:** Ewentualne zmiany parametrów fizjologicznych (SCL, RMSSD, oddech) **nie dowodzą skuteczności klinicznej** doświadczenia; projekt ma charakter edukacyjno-artystycznego prototypu badawczego.

## 5. Uruchomienie z czystego klonu (Vizard 8.3.1, Windows)
1. Sklonuj repozytorium i przejdź do `experiences/students/pl/technopol99/`.
2. Uruchom plik `main.py` w **WorldViz Vizard 8.3.1** (Windows).
3. Projekt nie wykorzystuje ścieżek bezwzględnych ani zewnętrznych plików graficznych/dźwiękowych — wszystkie elementy są generowane proceduralnie z wbudowanych modułów Vizarda.
4. Opcjonalne logi markerów zapisują się wyłącznie lokalnie w `local_logs/session_markers_<data>.csv` (folder wykluczony w `.gitignore`).

## 6. Testy akceptacyjne
Wyniki w dniu złożenia wersji roboczej (brak dostępu do komputera z systemem Windows oraz brak Vizarda 8.3.1 na uczelnianym pulpicie Horizon):

| Kryterium | Status | Uwagi |
| --- | --- | --- |
| Brak lokalnych ścieżek bezwzględnych w `main.py` | **Zaliczono** | Przegląd kodu; użyto `os.path.dirname(os.path.abspath(__file__))`. |
| Legalność i udokumentowanie zasobów | **Zaliczono** | Wyłącznie prymitywy wbudowane w Vizarda; brak plików firm trzecich. |
| Struktura katalogu i dokumentacja PL/EN | **Zaliczono** | Utworzono `main.py`, `pl/INSTRUKCJA.md`, `en/README.md`, `pl/LICENCJE_ZASOBOW.md`, `en/ASSETS_LICENSE.md`. |
| Uruchomienie z czystego klonu w Vizardzie 8.3.1 (Windows) | **Nie testowano** | Oczekuje na dostęp do systemu Windows z Vizardem 8.3.1. |
| Test desktopu i sterowania (`S`, `Spacja`, `E`, `R`, `X`) | **Nie testowano** | Oczekuje na uruchomienie w Vizardzie 8.3.1. |
| Test gogli VR | **Nie testowano** | Brak dostępu do gogli w dniu oddania. |
| Test pełnej sesji (05:00) | **Nie testowano** | Oczekuje na uruchomienie w Vizardzie 8.3.1. |
| Test przerwania (`X`) i restartu (`R`) | **Nie testowano** | Oczekuje na uruchomienie w Vizardzie 8.3.1. |
| Weryfikacja zapisu markerów w lokalnym pliku CSV | **Nie testowano** | Oczekuje na uruchomienie w Vizardzie 8.3.1. |

## 7. Czytelność instrukcji, użyteczność, komfort, spójność i obserwacje użytkowników
Sekcja przygotowana do uzupełnienia po uruchomieniu na Windows / testach pilotażowych:
- **Czytelność instrukcji (skala 1–5):** *nie testowano*
- **Użyteczność i intuicyjność sterowania (skala 1–5):** *nie testowano*
- **Komfort wizualny i brak dyskomfortu / mdłości (skala 1–5):** *nie testowano*
- **Spójność koncepcji artystycznej i ćwiczenia (skala 1–5):** *nie testowano*
- **Obserwacje użytkowników:** *brak danych (do zebrania po pierwszym uruchomieniu)*

## 8. VR Wellbeing Challenge (opcjonalnie — gdy sprzęt jest dostępny)
- Udział jest **dobrowolny**.
- Protokół zakłada **5-minutowy pomiar bazowy** oraz **5-minutowe doświadczenie** (05:00).
- Emitowane markery zapisywane lokalnie w CSV: `SESSION_START`, `PHASE_0_INTRO`, `PHASE_1_DAY_OVERLOAD`, `PHASE_2_NIGHT_FOCUS`, `PHASE_3_DAY_PERSPECTIVE`, `PHASE_4_REFLECTION`, `MODE_TOGGLE_DAY`, `MODE_TOGGLE_NIGHT`, `ITEM_COLLECTED`, `SESSION_ABORT`, `SESSION_RESTART`, `SESSION_END`.
- Planowane miary (jeśli sprzęt dostępny): **SCL**, **RMSSD** oraz **oddech** (jeśli dostępny).
- **W repozytorium nie umieszczono żadnych danych uczestników.**
- Zmiany fizjologiczne nie dowodzą skuteczności klinicznej.
- Status pomiaru: **Nie testowano** (brak dostępu do sprzętu / Windows w dniu oddania).

## 9. Znane ograniczenia
- Kod nie został jeszcze uruchomiony ani zweryfikowany wizualnie w Vizardzie 8.3.1 na systemie Windows.
- Brak obsługi dedykowanej konfiguracji `vizconnect` (sterowanie w goglach wymaga spięcia z profilem laboratorium po testach desktopowych).
- Efekt estetyczny rastra (*dithering*/halftone) oraz dźwięk ambientowy nie zostały jeszcze dodane w postaci shaderów/tekstur/audio, aby zachować pełną czystość licencyjną i działanie bez zależności zewnętrznych.
- Nawigacja i wielkość czcionki HUD wymagają kalibracji po pierwszych testach na monitorze i ewentualnych goglach.
