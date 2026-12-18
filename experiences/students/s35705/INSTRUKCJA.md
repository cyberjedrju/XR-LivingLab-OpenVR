# Wystawa na leśnej polanie – Blisko–daleko (MBCT)

* **Autor:** Mateusz Małolepszy (`s35705`)
* **Rok:** 2026
* **Licencja kodu:** GPL-3.0
* **Baza:** minimalny szablon XR Living Lab IP PAN (Vizard 8.3.1)

## Koncepcja psychologiczna
* **Wybrane środowisko VR:** Wystawa na leśnej polanie.
* **Wybrane ćwiczenie (MBCT):** Blisko–daleko – elastyczne kierowanie uwagą.
* **Cel psychologiczny:** poszerzanie pola uwagi i wychodzenie z „tunelowego” skupienia na pojedynczym bodźcu lub napięciu.
* **Mechanizm działania:** świadome przenoszenie uwagi między trzema planami głębi (blisko → średnio → daleko → cała polana), bez wymuszania ruchu kamery.
* **Rola sztuki:** obiekty artystyczne na trzech dystansach porządkują skalę głębi i służą jako konkretne punkty odniesienia dla uwagi (bliski detal, rzeźba w średnim planie, monumentalna rama z kulą w głębi).

## Założenia z zajęć 1–2 (uruchomienie, koncepcja i środowisko artystyczne).
* **Środowisko i repozytorium:** praca w jednym katalogu `experiences/students/s35705/` na własnej gałęzi w forku repozytorium `XR-LivingLab-OpenVR`, z głównym skryptem `main.py` oraz dokumentacją i rejestrami zasobów w wersjach PL i EN.
* **Scena artystyczna:** proceduralna leśna polana ze ścieżką, drzewami i trzema planami głębi, z zachowaniem okna wyboru `Desktop / Monitor` oraz `VR / Gogle (OpenXR)` przy starcie.
* **Bezpieczeństwo i zasoby:** brak wymuszonego ruchu kamery, możliwość przerwania, wyłącznie względne odwołania i geometria proceduralna bez zewnętrznych plików lub danych uczestników..

## Przebieg 5-minutowego ćwiczenia (wersja beta – zajęcia 3)
Doświadczenie trwa 5:00 minut (300 s) i składa się z trzech etapów:
1. **Wprowadzenie (0:00–0:45):** spokojna orientacja na leśnej polanie oraz instrukcja obserwacji bez oceniania.
2. **Ćwiczenie właściwe – Blisko–daleko (0:45–4:15):**
   * *Blisko (0:45–1:30)* – uwaga na najbliższej rzeźbie po lewej.
   * *Średnio (1:30–2:25)* – przeniesienie uwagi na kompozycję po prawej.
   * *Daleko (2:25–3:20)* – skupienie na monumentalnej ramie i kuli w głębi.
   * *Cała polana (3:20–4:15)* – objęcie uwagą wszystkich trzech planów jednocześnie.
3. **Zakończenie (4:15–5:00):** krótkie podsumowanie i możliwość spokojnego zakończenia lub wyjścia.

## Uruchomienie i sterowanie
Otwórz `main.py` w WorldViz Vizard 8.3.1, naciśnij **F5** i wybierz `Desktop / Monitor` lub `VR / Gogle (OpenXR)`.

| Klawiatura | Kontroler Quest | Działanie |
|---|---|---|
| Strzałki | Ruch głowy | Rozglądanie |
| ENTER | A | Start sesji (marker `START`) |
| P | — | Pauza / wznowienie |
| H | — | Ukrycie / pokazanie tablicy z tekstem |
| SPACE | Prawy spust | Znacznik testowy (marker `TEST`) |
| E | B | Zakończenie (marker `END`) |
| R | — | Reset do stanu początkowego (marker `RESET`) |
| HOME | — | Przywrócenie widoku na monitorze |
| ESC | — | Bezpieczne przerwanie (marker `ABORT`) i zamknięcie |

## Markery zdarzeń (BIOPAC: tryb `OFF`)
* Wspólne markery: `1` (`START`), `2` (`END`), `3` (`TEST`), `4` (`ABORT`), `5` (`RESET`).
* Markery etapów: `10` (`STAGE_INTRO`), `11` (`STAGE_NEAR`), `12` (`STAGE_MID`), `13` (`STAGE_FAR`), `14` (`STAGE_WIDE`), `15` (`STAGE_CLOSING`).

## Wyniki testów i ograniczenia
* **Desktop (monitor):** przetestowano uruchomienie, sterowanie, przebieg sekwencji, pauzę, reset i przerwanie.
* **Gogle VR (OpenXR):** nie testowano (brak dostępu do gogli; wybór trybu przy starcie zachowany).
* **BIOPAC:** nie testowano (domyślnie `MARKER_MODE = 'OFF'`, bez podłączonego sprzętu).
* **Uwaga:** prototyp badawczo-dydaktyczny, nie jest zwalidowaną interwencją kliniczną.
