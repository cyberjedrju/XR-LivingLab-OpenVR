# Reguły dla agenta: projekt daku720 (XR Living Lab, zajęcia 3-4)

## Najpierw (także na innym komputerze, np. szkolnym laptopie)
- Uruchamiaj Claude w tym folderze (`experiences/students/daku720`), żeby ten plik się wczytał.
- Gałąź robocza: `daku720-projekt` w forku `DaKU720/XR-LivingLab-OpenVR`. Przed pracą: `git pull origin daku720-projekt`.
- Odpowiedzi, commity i komentarze po polsku. Bez em-dashów. Każdą komendę terminala dla Stevena tłumacz (co robi, co znaczą flagi). Steven pisze szybko i skrótami; gdy coś niejasne, krótko dopytaj.
- Nigdy nie dodawaj Claude jako współautora (żadnych `Co-Authored-By`, stopek „Generated with”).
- Push tylko na `daku720-projekt` i tylko na wyraźne polecenie Stevena. Nigdy push, merge ani PR do `main`, nigdy force push.
- Skille z zestawu `/og` (niżej) mogą nie być zainstalowane na innym komputerze: wtedy pisz zgodnie z ich duchem (bez slopu, bez em-dashów, konkretnie) i nie instaluj nic bez zgody Stevena.

## Test w Vizardzie (szkoła, Windows, Vizard 8)
- Steven otwiera `main.py` w Vizardzie, F5, wybiera Desktop (potem ewentualnie VR). ENTER startuje sesję.
- Diagnostyka jest wbudowana w `main.py` (`DEBUG = True`): wszystko idzie do konsoli Vizarda i do `log_vizard.txt` obok `main.py` (nadpisywany przy każdym starcie). Pełne błędy z numerami linii dopisują się do `bledy_vizard.txt`. Oba pliki są w `.gitignore`.
- Jak czytać log:
  - `[KROK]` to etapy ładowania. Ostatni `[KROK]` przed błędem pokazuje, gdzie ładowanie stanęło.
  - `[CHECK FAIL]` to sanity check, który nie przeszedł (brak pliku, model o zerowym rozmiarze, brak przycisku OpenXR, zła długość wektora z Vizarda). Gra działa dalej. `[PODSUMOWANIE]` na końcu ładowania zbiera wszystkie nieudane checki.
  - `[BLAD]` to wyjątek z pełnym tracebackiem. Błąd w funkcji co klatkę albo pod klawiszem zapisuje się raz, a gra działa dalej (dekorator `@zapis_bledow`).
  - `[DBG]` to przebieg gry: etapy, akcje F/Q, kopanie co 25%, podniesienie, dziennik, odłożenie, sekret, a co 5 s linia `STAN` (etap, czas, pozycja oka, trzymany przedmiot, fps, stan każdego znaleziska).
  - `MARKER REQUEST` to markery BIOPAC (w trybie OFF tylko konsola).
- Klawisze testowe na monitorze: K pełny stan gry do logu, L przełącza oświetlenie modeli GLB (gdy są czarne), N teleport przed kolejny niewykopany kopiec.
- Pracując z logiem: poproś Stevena o cały `log_vizard.txt` i `bledy_vizard.txt` (wklejone albo jako plik), znajdź pierwszy `[BLAD]` albo `[CHECK FAIL]`, popraw `main.py`, sprawdź składnię (`python -m py_compile main.py`), commit, a push dopiero po zgodzie Stevena. Steven ściąga poprawkę na szkolnym komputerze (zip gałęzi albo `git pull`).
- Znane ryzyka do sprawdzenia: czarne modele GLB (`GLB_BEZ_SWIATLA`, klawisz L), liście palm bez przezroczystości, nazwy przycisków OpenXR (X/Y/grip), rozmiar tekstu w dzienniku 3D, `IndexError` przy trzymanym przedmiocie z 17.12 (teraz łapany przez `wektor()` i zgłaszany jako `[CHECK FAIL]`).
- Bez Windowsa: przed każdym pushem `python -m py_compile main.py` i atrapa Vizarda (`narzedzia/atrapa_vizard/README.md`: `run.py` monitor, `TRYB=1 run_vr.py` gogle, `test_teleport.py` teleport). Dokumentację Vizarda czytaj przez spis `https://docs.worldviz.com/vizard/latest/Data/Toc.js` (i `Toc_Chunk*.js`), strony pobieraj curl. Zasoby dla Vizarda: `narzedzia/generuj_zasoby_vizard.py`, `narzedzia/modele_vizard.py`.
- Zip do pobrania: https://github.com/DaKU720/XR-LivingLab-OpenVR/archive/refs/heads/daku720-projekt.zip. Wersja przeglądarkowa: https://daku720.github.io/XR-LivingLab-OpenVR/experiences/students/daku720/web/index.html

## Backlog jest obowiązkowy
- Przed pracą przeczytaj `BACKLOG.md` w tym katalogu: tam jest stan, decyzje i następne kroki.
- Po każdym zakończonym kroku (zmiana w kodzie, pobrany zasób, decyzja Stevena) dopisz wpis do `BACKLOG.md`: data, co zrobiono, gdzie (ścieżki), co dalej.
- Gdy kończy się kontekst albo sesja: najpierw zaktualizuj `BACKLOG.md`, potem kończ.

## Granice
- Zmiany tylko w `experiences/students/daku720/` (wymóg kursu).
- Każdy zasób zewnętrzny: źródło, autor, licencja w `pl/LICENCJE_ZASOBOW.md` i w sekcji Zasoby w `BACKLOG.md`. Tylko CC0, CC BY albo domena publiczna.
- Push i PR tylko na wyraźne polecenie Stevena.

## Jakość (polecenie Stevena: /og „pamiętaj o tym”, 2026-12-15)
- Przy każdej pracy nad UI gry, tekstami w grze, dokumentacją i komentarzami w kodzie stosuj zestaw `/og`: antislop (rdzeń), antislop-code, antislop-copywriting, antislop-ui, antislop-layoutmobile, antislop-human, humanizer, impeccable.
- Rozstrzyganie konfliktów: UI → impeccable; dostępność (kontrast, klawiatura, fokus) → antislop-human ponad wszystkim; proza → humanizer; komentarze → antislop-code.
- Przed oddaniem zmiany UI uruchom Delivery Gate z antislop i podaj raport PASS/FAIL z dowodami.

## Uruchamianie podglądu
- `cd experiences/students/daku720 && python -m http.server 8765 --bind 127.0.0.1`
- Gra: http://127.0.0.1:8765/web/index.html (`#test` = czas 10x szybciej).

## Znaleziska: dźwięki i dziennik
- Dźwięki per znalezisko (po wykopaniu, tło strony w dzienniku) ustalamy ze Stevenem osobno dla każdego przedmiotu. Agent proponuje, nie wybiera sam. Zasady i stan: `znaleziska/README.md` oraz sekcja „Dźwięki” w pliku znaleziska.
