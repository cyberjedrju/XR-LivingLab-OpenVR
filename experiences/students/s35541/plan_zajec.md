[Wersja angielska](../en/student_workflow.md)

# Cztery ćwiczenia

Projekt indywidualny: około pięciominutowe doświadczenie w Vizardzie wykorzystujące sztukę do wspierania dobrostanu psychicznego. Są to prototypy badawcze, a nie zwalidowane interwencje kliniczne.

| Zajęcia | Praca w klasie | Postęp do przesłania |
|---|---|---|
| 1. Uruchomienie | Fork, klon, własny katalog i roboczy Pull Request; szablon i przykłady na monitorze i goglach; BIOPAC, jeśli dostępny; pierwsze modyfikacje | Działająca scena, krótka koncepcja, pierwszy commit i push |
| 2. Środowisko | Budowa sceny artystycznej, modele, światło, tekstury, dźwięk i punkt widzenia; optymalizacja i próby na monitorze | Działające środowisko ze sztuką, określony cel psychologiczny i udokumentowane zasoby |
| 3. Doświadczenie | Instrukcje, sekwencja, czas, interakcje w razie potrzeby, przerwanie i restart oraz markery; próba całej sesji | Kompletna około pięciominutowa wersja beta, test desktopu i wyniki prób gogli/BIOPAC, jeśli dostępne |
| 4. Ewaluacja | Uruchomienie gotowych aplikacji na wspólnym stanowisku, próby na monitorze i goglach, ocena użyteczności i opcjonalnie psychofizjologia | Kod końcowy, dokumentacja i rejestry licencji w podfolderach pl i en, wyniki testów; Pull Request gotowy do oceny |

Co tydzień wykonaj commit i push do tej samej gałęzi projektu. W tym samym Pull Requeście opisz zmiany, co działa, problemy i kolejne kroki. Nie czekaj do ostatnich zajęć. Prowadzący decyduje o scaleniu po kontroli zakresu zmian i ocenie działania.

## Szczegółowe wymagania

- [Zajęcia 1 – uruchomienie i koncepcja](wymagania_zajecia_01.md)
- [Zajęcia 2 – środowisko artystyczne](wymagania_zajecia_02.md)
- [Zajęcia 3 – wersja beta doświadczenia](wymagania_zajecia_03.md)
- [Zajęcia 4 – gotowa aplikacja i ewaluacja](wymagania_zajecia_04.md)

## Inspiracje projektowe

Zobacz [24 propozycje środowisk](pomysly_na_srodowiska.md): realistyczne i wykraczające poza realizm.

Wybierz także [ćwiczenie psychologiczne inspirowane CBT lub MBCT](katalog_cwiczen_psychologicznych.md) albo zaproponuj własny mechanizm.

## Kontrola techniczna

Zmieniać wolno wyłącznie ścieżki w `experiences/students/<login-github-małymi-literami>/`. W Files changed sprawdzamy wszystkie zmiany i obie ścieżki przenoszonych plików. Kontrola zakresu nie uruchamia kodu studenta. [Instrukcja kontroli PR dla prowadzącego](kontrola_pr.md). Nie scalaj zgłoszenia, jeśli kontrola nie przeszła lub nie została wykonana; człowiek nadal musi sprawdzić ścieżki i kod. Przed scaleniem sprawdź najnowszy commit. Nieznany kod testuj na odpowiednio odizolowanym stanowisku bez sekretów ani danych uczestników.

## Kryteria końcowe

Powtarzalne uruchomienie przez main.py, legalne lokalne zasoby i ścieżki względne, samodzielny tryb desktop, działanie w goglach tam, gdzie sprzęt jest dostępny, określony cel psychologiczny, sztuka jako element doświadczenia, bezpieczne przerwanie i restart, programowe markery (sprzęt BIOPAC opcjonalny) oraz osobna dokumentacja polska i angielska. Uczciwie oznacz sprzęt, którego nie testowano.
