# Scena wystąpienia – symulator wystąpień publicznych w VR

**Autor:** s36461  
**Status:** Wersja zaimplementowana (zajęcia 3) – kompletny przebieg 5 min, 3 etapy, biofeedback (tętno), markery, przerwanie i restart.

## 1. Cel psychologiczny i uzasadnienie
Doświadczenie łączy elementy terapii poznawczo-behawioralnej (**CBT**) z **biofeedbackiem**:
* **Ekspozycja i praca z myślami automatycznymi:** uczestnik występuje przed widownią, nad której głowami pojawiają się typowe myśli lękowe o ocenie (np. „Co on mówi?”, „Patrz, jak on wygląda...”).
* **Regulacja pobudzenia (biofeedback tętna):** projekt pobiera tętno z zegarka. Gdy użytkownik uspokaja oddech i obniża tętno, otoczenie staje się cieplejsze i przyjemniejsze, a myśli nad głowami widowni zmieniają się na wspierające. Uczy to bezpośredniego wpływu regulacji fizjologicznej na odbiór sytuacji stresowej.

## 2. Rola sztuki i dynamika otoczenia
Przestrzeń ma charakter stylizowanej, minimalistycznej sceny z rzeźbiarskimi sylwetkami widowni patrzącymi na użytkownika oraz unoszącymi się dymkami myśli:
* **Stan napięcia (tętno >= 95 BPM):** chłodne, ciemnogranatowe tło, surowe światło, krytyczne myśli w dymkach.
* **Stan przejściowy (81–94 BPM):** neutralna kolorystyka i spokojne, wyczekujące komunikaty.
* **Stan spokoju (tętno <= 80 BPM):** ciepłe, złoto-bursztynowe światło, przyjemniejsze tło i pozytywne myśli (np. „Fajnie się go słucha!”, „Dobrze mu idzie.”).

## 3. Przebieg doświadczenia (~5 minut)
Scenariusz składa się z trzech etapów z widocznym licznikiem czasu:
1. **Wprowadzenie (0:30):** uczestnik stoi na pustej scenie, zapoznaje się z krótką instrukcją oddechową i zasadą działania tętna oraz informacją o możliwości przerwania.
2. **Ćwiczenie (4:00):** pojawia się widownia patrząca na użytkownika wraz z dymkami myśli (rotującymi co 15 sekund). Uczestnik wygłasza krótkie wystąpienie, starając się uspokoić oddech i obniżyć tętno.
3. **Zakończenie (0:30):** dymki znikają, pojawia się podsumowanie ćwiczenia oraz możliwość wyjścia lub powtórzenia sesji.

## 4. Obsługa i bezpieczeństwo
* **SPACJA:** uruchomienie lub ponowny start doświadczenia od początku.
* **R:** natychmiastowe, bezpieczne przerwanie ćwiczenia i wygaszenie widowni (z możliwością restartu).
* **ESC:** wyjście z aplikacji (z zapisaniem markera przerwania, jeśli sesja trwała).
* **Strzałki GÓRA / DÓŁ:** ręczna symulacja wzrostu/spadku tętna do testów na komputerze bez podłączonego zegarka.

## 5. Programowe znaczniki (markery)
Skrypt loguje w konsoli znaczniki czasowe gotowe pod integrację z BIOPAC:
* `SESSION_START`, `STAGE_INTRO_START`, `STAGE_EXERCISE_START`, `HR_STATE_TENSE`, `HR_STATE_NEUTRAL`, `HR_STATE_CALM`, `STAGE_OUTRO_START`, `SESSION_END`, `SESSION_ABORTED`.

## 6. Stan prac i ograniczenia
Ze względu na pracę wyłącznie na systemie macOS skrypt nie był uruchamiany lokalnie w programie Vizard. Logika etapów, animacje, zmiana kolorystyki, obsługa przerwania oraz markery zostały przygotowane w oparciu o API Vizard. W kolejnym etapie do wykonania pozostają testy pełnego przebiegu na Windowsie / w goglach VR oraz podpięcie docelowego strumienia tętna z zegarka.

