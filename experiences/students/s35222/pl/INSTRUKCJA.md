[Wersja angielska](../en/README.md)

# Strumienie w świątyni

## Autorstwo i cytowanie
- Autorzy: s35222
- Rok powstania: 2026
- Tytuł projektu: Strumienie w świątyni
- Adres oryginalnego projektu: https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/s35222
- Licencja kodu: GPL-3.0
- Preferowany sposób cytowania: s35222 (2026). *Strumienie w świątyni* [Doświadczenie VR, wersja robocza 0.1]. XR Living Lab, IP PAN. https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/s35222
- Informacja o wkładzie własnym i wykorzystanych wcześniejszych pracach: techniczną bazą kodu jest przykład `examples/leaves_on_stream` z repozytorium XR-LivingLab-OpenVR; oryginalne oznaczenia autorstwa i licencji tego kodu są zachowane. Wkład własny (w trakcie realizacji): koncepcja doświadczenia i przebieg ćwiczenia, scena 3D modelowana w Blenderze, animacja płynącej wody w Vizardzie, autorska muzyka i kompozycja dźwiękowa.

Autorzy zachowują prawa autorskie do własnego wkładu. Zobacz [zasady współpracy i autorstwa](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/pl/ZASADY_WSPOLPRACY.md).

## Cel i mechanizm psychologiczny
Celem jest wyciszenie i trening uważności. Ćwiczenie łączy dwie praktyki z nurtu MBCT:
- **uważną obserwację** – uczestnik spokojnie przygląda się płynącej wodzie, grze światła i otoczeniu;
- **uważne słuchanie** – uczestnik kieruje uwagę na dźwięki: szum wody, muzykę i pojedyncze dźwięki pojawiające się w przestrzeni, zauważając, jak się pojawiają, trwają i cichną.

Mechanizmem jest regulacja uwagi i decentracja: uczestnik ćwiczy kierowanie uwagi na bieżące doznania zmysłowe, zauważanie momentów, gdy uwaga odpływa w myśli, i łagodne, nieoceniające wracanie do tego, co widzi i słyszy. Ogranicza to automatyczne zamartwianie się i ruminację.

## Źródła naukowe
- Segal, Z. V., Williams, J. M. G., & Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press.
- Kabat-Zinn, J. (1990). *Full Catastrophe Living: Using the Wisdom of Your Body and Mind to Face Stress, Pain, and Illness*. Delacorte.

(Lista robocza – do uzupełnienia.)

## Element artystyczny i jego funkcja
Uczestnik siedzi na ławce na wysepce pośrodku okrągłej sali w stylu Panteonu. Wokół wysepki jest staw, z którego wypływają trzy strumienie – każdy przez łukową bramę w ścianie, w głąb korytarza kolumn i łuków ginącego we mgle. Przez okrągły otwór w kopule wpada snop światła. Scena jest obiektem uważnej obserwacji: płynąca woda, światło i architektura dają naturalny, spokojny punkt skupienia wzroku. Autorska muzyka i przestrzenne dźwięki są obiektem uważnego słuchania – kompozycja jest zaprojektowana tak, aby kolejne warstwy dźwięku pojawiały się i wygasały, wspierając ćwiczenie zauważania i odpuszczania. Obok ławki stoi niewielki panel (np. kamienny pulpit), na którym uczestnik sam wybiera tło dźwiękowe: jeden z dwóch autorskich utworów albo całkowite wyłączenie muzyki i pozostawienie samego ambientu natury (szum wody, otoczenie). Możliwość wyboru zwiększa poczucie kontroli i komfortu, a ćwiczenie uważnego słuchania działa w każdym wariancie.

## Procedura i czas trwania
Planowany czas: ok. 5 minut. Etapy:
1. Wprowadzenie – krótka instrukcja i chwila na rozejrzenie się po scenie.
2. Ćwiczenie, część 1 – uważna obserwacja płynącej wody i otoczenia.
3. Ćwiczenie, część 2 – uważne słuchanie szumu wody i muzyki.
4. Zakończenie – krótkie podsumowanie i możliwość wyjścia.

Uczestnik pozostaje w jednym miejscu (na ławce) i może swobodnie rozglądać się dookoła, w pełnym zakresie 360°, bez przemieszczania się. W dowolnym momencie może zmienić tło dźwiękowe na panelu obok ławki.

## Stan projektu

Działa:
- `main.py` uruchamia się z katalogu projektu w Vizardzie (tryb desktop); na razie jest to kod przykładu bazowego.
- Własna scena: wstępna bryła (blockout) przygotowana w Blenderze – wysepka z ławką, murki brzegów, trzy kanały strumieni, zieleń, ściana sali z bramami i kopuła z otworem. Wyeksportowana do formatu .glb, wczytuje się w Vizardzie i można się w niej rozglądać z pozycji ławki (osobny skrypt testowy, poza repozytorium).

Planowane:
- Włączenie własnej sceny do `main.py` w miejsce sceny przykładu bazowego.
- Kolumny i łuki, materiały i tekstury, roślinność, upieczone oświetlenie, mgła, snop światła z otworu w kopule.
- Płynąca woda (animowany materiał w Vizardzie) i dźwięk wody.
- Dwa autorskie utwory muzyczne i ambient natury.
- Panel wyboru tła dźwiękowego obok ławki: utwór 1, utwór 2, tylko ambient natury (muzyka wyłączona).
- Przebieg ćwiczenia: wprowadzenie, uważna obserwacja, uważne słuchanie, zakończenie; pauza, ponowne uruchomienie i znaczniki początku, końca i przerwania.

## Sterowanie w trybie desktop i VR
Planowane sterowanie (obecnie działa sterowanie przykładu bazowego, które zostanie dostosowane):

| Desktop | Kontroler Quest | Akcja |
|---|---|---|
| ENTER | A | Start |
| P | B | Pauza / wznowienie |
| R | – | Ponowne uruchomienie |
| 1 / 2 / 3 | Wskazanie i spust na panelu | Utwór 1 / utwór 2 / tylko ambient natury |
| Strzałki, HOME | Ruch głowy | Rozglądanie się, reset widoku |
| ESC | – | Wyjście |

## Instalacja, wersja Vizarda i zależności
- Vizard 8 (Windows); testowano na Vizard 8 Free.
- Uruchomienie: otwórz `main.py` w Vizardzie i naciśnij F5, wybierz tryb Desktop lub VR (OpenXR).
- VR: Meta Quest 3 przez Meta Horizon Link (kabel lub Air Link).
- Wszystkie zasoby wczytywane są ścieżkami względnymi z katalogu projektu.

## Hipoteza dotycząca EDA i HRV
W porównaniu z pomiarem spoczynkowym przed ćwiczeniem oczekiwany jest spadek aktywności elektrodermalnej (mniej reakcji skórnych, niższy poziom przewodnictwa) oraz wzrost zmienności rytmu zatokowego (HRV) w trakcie i po ćwiczeniu, jako wskaźniki obniżenia pobudzenia i większej aktywności przywspółczulnej.

## Testy i sprzęt
- Desktop: TESTOWANO, 7.12.2026, Vizard 8 Free, Windows, monitor.
  - `main.py` (przykład bazowy) – uruchamia się z katalogu projektu bez błędów, sterowanie klawiaturą działa.
  - Własna scena (blockout, .glb) – wczytuje się w Vizardzie, skala zgodna z Blenderem (1 jednostka = 1 m), rozglądanie się z pozycji ławki działa. Znalezione i poprawione problemy: odwrócone normalne ścian (czarne powierzchnie), brak dna pod kanałami.
- VR: NIE TESTOWANO (Meta Quest 3 – test planowany przez Meta Horizon Link)
- BIOPAC: NIE TESTOWANO

## Bezpieczeństwo i ograniczenia
- Brak ruchu kamery i przemieszczania się, aby ograniczyć ryzyko choroby symulatorowej.
- Doświadczenie można w każdej chwili wstrzymać (P / B) lub zakończyć (ESC).
- Unikanie migających świateł i gwałtownych zmian jasności oraz głośności.
- Ćwiczenie może wywoływać trudne myśli lub emocje; uczestnik może przerwać je bez podawania powodu.

## Zasoby i autorstwo
Obecnie projekt nie zawiera żadnych zewnętrznych modeli, tekstur ani dźwięków. Kod bazowy pochodzi z przykładu repozytorium XR-LivingLab-OpenVR (GPL-3.0). Scena 3D jest modelowana samodzielnie przez autora w Blenderze, a muzyka będzie autorska. Każdy zasób zewnętrzny dodany w przyszłości zostanie wpisany do LICENCJE_ZASOBOW.md przed publikacją. Szczegóły: LICENCJE_ZASOBOW.md.

## Licencja
GPL-3.0 dla kodu źródłowego, z zastrzeżeniem sprawdzenia zgodności z licencją środowiska wykonawczego.

Prototyp badawczy, nie zwalidowana interwencja kliniczna.
