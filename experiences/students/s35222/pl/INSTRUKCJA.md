[Wersja angielska](../en/README.md)

# Strumienie w świątyni

## Autorstwo i cytowanie
- Autorzy: s35222
- Rok powstania: 2026
- Tytuł projektu: Strumienie w świątyni
- Adres oryginalnego projektu: https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/s35222
- Licencja kodu: GPL-3.0
- Preferowany sposób cytowania: s35222 (2026). *Strumienie w świątyni* [Doświadczenie VR, wersja robocza 0.2]. XR Living Lab, IP PAN. https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/s35222
- Informacja o wkładzie własnym i wykorzystanych wcześniejszych pracach: techniczną bazą kodu jest szablon `template/main.py` z repozytorium XR-LivingLab-OpenVR (wybór trybu Desktop/VR, obsługa kontrolera, stopka znaczników BIOPAC – logika bez zmian, oryginalne oznaczenia autorstwa i licencji zachowane). Wkład własny: koncepcja doświadczenia i przebieg ćwiczenia, scena 3D modelowana w Blenderze, animacja płynącej wody w Vizardzie, tekstura wody, panel wyboru dźwięku, drzwi wyjścia, autorska muzyka.

Autorzy zachowują prawa autorskie do własnego wkładu. Zobacz [zasady współpracy i autorstwa](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/pl/ZASADY_WSPOLPRACY.md).

## Cel i mechanizm psychologiczny
Celem jest wyciszenie i trening uważności. Ćwiczenie łączy dwie praktyki z nurtu MBCT:
- **uważną obserwację** – uczestnik spokojnie przygląda się płynącej wodzie, grze światła i otoczeniu;
- **uważne słuchanie** – uczestnik kieruje uwagę na dźwięki: muzykę albo odgłosy natury, zauważając, jak dźwięki się pojawiają, trwają i cichną.

Mechanizmem jest regulacja uwagi i decentracja: uczestnik ćwiczy kierowanie uwagi na bieżące doznania zmysłowe, zauważanie momentów, gdy uwaga odpływa w myśli, i łagodne, nieoceniające wracanie do tego, co widzi i słyszy. Ogranicza to automatyczne zamartwianie się i ruminację.

## Źródła naukowe
- Segal, Z. V., Williams, J. M. G., & Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press.
- Kabat-Zinn, J. (1990). *Full Catastrophe Living: Using the Wisdom of Your Body and Mind to Face Stress, Pain, and Illness*. Delacorte.

(Lista robocza – do uzupełnienia.)

## Element artystyczny i jego funkcja
Uczestnik siedzi na ławce na wysepce pośrodku okrągłej sali w stylu Panteonu – zaginionej rzymskiej świątyni. Wokół wysepki jest staw, z którego wypływają trzy strumienie – każdy przez bramę w ścianie, w głąb korytarza serlian (łuków wspartych na kolumnach). Przez otwór w kopule wpada światło. Scena jest obiektem uważnej obserwacji: płynąca woda, światło i architektura dają spokojny punkt skupienia wzroku. Dźwięk jest obiektem uważnego słuchania. Na panelu obok ławki uczestnik sam wybiera tło dźwiękowe: autorską, uspokajającą muzykę albo odgłosy natury. Możliwość wyboru zwiększa poczucie kontroli i komfortu, a ćwiczenie uważnego słuchania działa w obu wariantach. Za plecami uczestnika są drzwi wyjścia – uczestnik wie, że w każdej chwili może wyjść.

## Procedura i czas trwania
Czas ćwiczenia: 5 minut (`SESSION_SECONDS = 300`). Etapy:
1. **Wprowadzenie** – czarny ekran z napisem: uczestnik dowiaduje się, że jest w zaginionej rzymskiej świątyni, ma się zrelaksować, obracać i obserwować strumienie, może wybrać muzykę lub odgłosy natury na panelu, a żeby wyjść – kliknąć w drzwi. Start: ENTER / przycisk A.
2. **Ćwiczenie** – ekran płynnie się rozjaśnia (3 s), domyślnie włączają się odgłosy natury. Uczestnik obserwuje wodę i słucha; w dowolnym momencie może zmienić dźwięk (płynne przejście 2 s).
3. **Zakończenie** – po 5 minutach albo po kliknięciu w drzwi / E / B ekran płynnie się ściemnia, dźwięk cichnie i pojawia się podziękowanie.

Uczestnik pozostaje w jednym miejscu (na ławce) i rozgląda się dookoła w pełnym zakresie 360°, bez przemieszczania się i bez wymuszonego ruchu kamery. Ćwiczenie można wstrzymać (P / B), zakończyć wcześniej i uruchomić od nowa (R).

## Stan projektu

Działa:
- `main.py` uruchamia się z katalogu projektu w Vizardzie, wybór trybu Desktop / VR (OpenXR), bez BIOPAC (`MARKER_MODE = 'OFF'`).
- Własna scena z Blendera (`assets/scena.glb`): wysepka z ławką, staw, trzy strumienie, sala z kopułą, korytarze z serlianami.
- Płynąca woda: dwie przesuwane warstwy tekstury.
- Pełny przebieg: wprowadzenie → ćwiczenie (5 min) → zakończenie; pauza, wcześniejsze zakończenie, ponowne uruchomienie.
- Panel wyboru dźwięku (Muzyka / Natura) – kliknięcie myszą, klawisze 1 / 2, w VR wskazanie laserem i spust; dźwięk zapętlony, płynne przejścia.
- Drzwi wyjścia – kliknięcie kończy doświadczenie (podświetlają się po wskazaniu).
- Znaczniki zdarzeń wypisywane w konsoli (tabela niżej).

Planowane (zadanie 4):
- Docelowy model panelu, drzwi i mostka (obecnie tymczasowe bryły w kodzie), docelowa czcionka napisów.
- Upieczone oświetlenie z Blendera (obecnie scena jest oświetlona płasko), mgła w korytarzach.
- Osobne tafle wody dla stawu i każdego strumienia z kierunkiem przepływu.
- Test w goglach Meta Quest 3.

## Sterowanie w trybie desktop i VR

| Desktop | Kontroler Quest | Akcja |
|---|---|---|
| ENTER | A | Start ćwiczenia |
| klik lewym przyciskiem myszy | wskazanie laserem + spust | Przycisk na panelu / drzwi wyjścia |
| 1 / 2 | – | Muzyka / Natura |
| P | B (w pauzie) | Pauza / wznowienie |
| E | B | Zakończenie ćwiczenia |
| R | – | Od nowa (powrót do wprowadzenia) |
| SPACJA | – | Znacznik testowy |
| strzałki, HOME | ruch głowy | Rozglądanie się, reset widoku |
| ESC | – | Wyjście z programu |

## Znaczniki zdarzeń

| Kod | Nazwa | Kiedy |
|---|---|---|
| 1 | START | rozpoczęcie ćwiczenia |
| 2 | END | zakończenie (czas, drzwi, E / B) |
| 3 | TEST | znacznik testowy (SPACJA) |
| 4 | ABORT | przerwanie (reset lub wyjście w trakcie) |
| 5 | RESET | ponowne uruchomienie |
| 6 / 7 | PAUSE / RESUME | pauza / wznowienie |
| 11 / 13 | SOUND_MUZYKA / SOUND_NATURA | zmiana dźwięku przez uczestnika |
| 21 | DOOR_EXIT | kliknięcie w drzwi |

## Instalacja, wersja Vizarda i zależności
- Vizard 8 (Windows); testowano na Vizard 8 Free. Brak dodatkowych bibliotek.
- Uruchomienie: otwórz `main.py` w Vizardzie, naciśnij F5 i wybierz tryb Desktop lub VR (OpenXR).
- VR: Meta Quest 3 przez Meta Horizon Link (kabel lub Air Link).
- Zasoby wczytywane są ścieżkami względnymi:
  ```
  main.py
  assets/scena.glb
  assets/woda.png
  assets/audio/muzyka.wav
  assets/audio/natura.wav
  ```
- Dźwięk: Vizard na Windows nie odtwarza plików .ogg – używane są .wav (kod akceptuje też .mp3).

## Hipoteza dotycząca EDA i HRV
W porównaniu z pomiarem spoczynkowym przed ćwiczeniem oczekiwany jest spadek aktywności elektrodermalnej (mniej reakcji skórnych, niższy poziom przewodnictwa) oraz wzrost zmienności rytmu zatokowego (HRV) w trakcie i po ćwiczeniu, jako wskaźniki obniżenia pobudzenia i większej aktywności przywspółczulnej.

## Testy i sprzęt
- Desktop: TESTOWANO, 16.12.2026, Vizard 8 Free, Windows, monitor.
  - Pełny przebieg: wprowadzenie → start (ENTER) → wybór Muzyka / Natura kliknięciem → kliknięcie w drzwi → zakończenie → R → ponowny start → wyjście (ESC). Wszystkie etapy działają, znaczniki 1, 11, 13, 21, 2, 5, 1, 4 pojawiły się w konsoli we właściwej kolejności.
  - Scena, woda i panel wczytują się z folderu `assets`; muzyka i odgłosy natury grają w pętli.
  - Znalezione i poprawione problemy: pliki .ogg nie były odtwarzane (zmiana na .wav); drzwi były schowane w ścianie (przesunięte).
- VR: NIE TESTOWANO (Meta Quest 3 – test planowany przez Meta Horizon Link)
- BIOPAC: NIE TESTOWANO (`MARKER_MODE = 'OFF'`)

## Bezpieczeństwo i ograniczenia
- Brak ruchu kamery i przemieszczania się, aby ograniczyć ryzyko choroby symulatorowej.
- Płynne rozjaśnianie i ściemnianie oraz płynne zmiany głośności; brak migających świateł.
- Doświadczenie można w każdej chwili wstrzymać (P / B) lub zakończyć (drzwi, E / B, ESC).
- Ćwiczenie może wywoływać trudne myśli lub emocje; uczestnik może przerwać je bez podawania powodu.
- Ograniczenia obecnej wersji: płaskie oświetlenie, tymczasowe bryły panelu i drzwi, brak mostka, jedna wspólna tafla wody.

## Zasoby i autorstwo
Kod bazowy pochodzi z szablonu repozytorium XR-LivingLab-OpenVR (GPL-3.0). Scena 3D, tekstura wody i muzyka są wkładem własnym autora. Odgłosy natury pochodzą z zewnętrznego źródła opisanego w LICENCJE_ZASOBOW.md. Szczegóły: [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md).

## Licencja
GPL-3.0 dla kodu źródłowego, z zastrzeżeniem sprawdzenia zgodności z licencją środowiska wykonawczego.

Prototyp badawczy, nie zwalidowana interwencja kliniczna.
