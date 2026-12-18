# Filtry Umysłu – Interaktywna Galeria Percepcji (VR)

**Autor:** s36206  
**Rok:** 2026  
**Licencja kodu:** GNU General Public License v3.0 (GPL-3.0)  
**Licencja dokumentacji:** CC BY 4.0  
**Repozytorium źródłowe:** https://github.com/gpVRLABippas/XR-LivingLab-OpenVR  
**Preferowane cytowanie:** s36206 (2026). *Filtry Umysłu – Interaktywna Galeria Percepcji (VR)*. Projekt studencki w ramach XR Living Lab – Open VR Experiences.

---

## 1. Koncepcja doświadczenia i uzasadnienie psychologiczne

* **Wybrane środowisko VR:** Interaktywna galeria sztuki z efektami percepcyjnymi (oparta na przykładzie *Portal sztuki*).
* **Wybrana technika (CBT / MBCT):** Decentryzacja i defuzja poznawcza (MBCT / CBT) – obserwowanie własnych myśli i interpretacji jako tymczasowych stanów umysłu, a nie obiektywnych faktów.
* **Cel psychologiczny:** Obniżenie fuzji poznawczej, wyciszenie natłoku automatycznych myśli oraz trening uważnej, nieoceniającej obserwacji.
* **Mechanizm działania:** W przestrzeni galerii użytkownik obserwuje centralny obiekt oraz dzieła sztuki, a następnie przełącza nakładane na obraz filtry percepcyjne (np. monochromatyczny, akwarelowy, impresjonistyczny, zniekształcony). Doświadczenie pokazuje w praktyce, że sam obiekt bazowy pozostaje niezmienny, a zmienia się wyłącznie „filtr”, przez który przetwarza go umysł.
* **Rola sztuki:** Estetyka muzeum oraz style malarskie (akwarela, impresjonizm, pop-art) budują bezpieczną, angażującą przestrzeń kontemplacji i pełnią funkcję intuicyjnej metafory wizualnej dla procesów poznawczych.

---

## 2. Instrukcja uruchomienia i sterowanie

1. Uruchom środowisko **WorldViz Vizard 8.3.1** (Windows).
2. Otwórz plik `main.py` z katalogu projektu (`File -> Open`).
3. Naciśnij **`F5`** i wybierz tryb **Desktop** (lub **VR**, jeśli podłączone są gogle PC VR).
4. **Sterowanie (Desktop):**
   * Ruch: klawisze `W`, `A`, `S`, `D` lub strzałki.
   * Rozglądanie się: przytrzymanie lewego przycisku myszy.
   * Przełączanie filtrów percepcyjnych i portalu: skróty klawiszowe wyświetlane w konsoli Vizarda (m.in. `G`, `V`, `0`).
   * Zakończenie sesji: `ESC`.

---

## 3. Wyniki testów akceptacyjnych (Etap 1)

* **Urządzenie testowe:** Laptop ASUS ZenBook (Intel Core Ultra 5, Windows 11, monitor bez gogli VR)
* **Wersja środowiska:** WorldViz Vizard 8.3.1

| Test | Oczekiwany wynik | Wynik testu |
|---|---|---|
| Desktop bez gogli | Scena i sterowanie działają poprawnie | **zaliczono** |
| VR z goglami | Obraz stereoskopowy, śledzenie głowy i kontrolerów | **nie testowano** (brak gogli na stanowisku domowym) |
| Brak środowiska OpenXR | Czytelny komunikat; uruchomienie w trybie Desktop | **zaliczono** |
| Przerwanie i restart | `ESC` zamyka, `F5` ponownie uruchamia scenę | **zaliczono** |
| Zasoby | Czysty klon działa bez ścieżek bezwzględnych | **zaliczono** |
| BIOPAC wyłączony | Szablon działa bez aparatury pomiarowej | **zaliczono** |
| BIOPAC TTL i NDT | Potwierdzenie markerów w zapisie | **nie testowano** (brak aparatury) |

---

## 4. Plan dalszych prac

1. Implementacja pełnego, pięciominutowego scenariusza ćwiczenia MBCT/CBT (300 s) podzielonego na etapy: wprowadzenie, eksploracja filtrów percepcyjnych oraz wyciszenie.
2. Dodanie komunikatów tekstowych/instrukcji prowadzących użytkownika przez kolejne kroki ćwiczenia defuzji poznawczej.
3. Implementacja programowej obsługi markerów zdarzeń (`START`, `END`, `ABORT` oraz momentów zmiany filtrów) zgodnie z protokołem BIOPAC/projektowym.
4. Przeprowadzenie pełnego testu czasowego i ewentualnych testów w goglach PC VR.