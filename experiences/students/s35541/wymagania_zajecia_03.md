# Zajęcia 3 – kompletna wersja beta doświadczenia

[Wersja angielska](../en/session_03_requirements.md) · [Plan zajęć](plan_zajec.md)

## Cel
Przekształcenie środowiska artystycznego z zajęć 2 w spójne, około pięciominutowe doświadczenie psychologiczne.

## Wymagania
- [ ] Działający `main.py`: wybór Desktop lub PC VR przy starcie, względne ścieżki, brak konieczności podłączenia BIOPAC.
- [ ] Konkretny cel psychologiczny, mechanizm i uzasadnienie funkcji sztuki; krótka instrukcja dla uczestnika.
- [ ] Pełna sekwencja: wprowadzenie, właściwe ćwiczenie, zakończenie; kontrolowany czas około 5 minut.
- [ ] Interakcje i animacje adekwatne do scenariusza, bez zbędnych bodźców i wymuszonego ruchu kamery.
- [ ] Możliwość bezpiecznego przerwania i restartu; poprawny stan początkowy po resecie.
- [ ] Markery początku, końca i przerwania oraz zdarzeń istotnych dla hipotezy; tryb OFF działa bez sprzętu. Zobacz [protokół BIOPAC](protokol_biopac.md).
- [ ] Pełna próba na monitorze; jeśli dostępne, próby gogli i BIOPAC. Zapisz wynik każdego testu, także „nie testowano”.
- [ ] Aktualizacja dokumentacji koncepcji, sterowania, zasobów i ograniczeń.

## Oddanie
Commit i push do tej samej gałęzi we własnym forku (lub uzgodniona wcześniej niepubliczna ścieżka zaliczenia); aktualizacja tego samego roboczego Pull Requesta (Draft). Wszystkie zmiany tylko w `experiences/students/<login-github>`. Opisz, co działa, wyniki testów, błędy i plan poprawek przed zajęciami 4.

Kryterium odbioru: prowadzący może przejść całą sekwencję beta od uruchomienia do zakończenia i bezpiecznie ją przerwać. Prototyp nie jest zwalidowaną interwencją kliniczną.
