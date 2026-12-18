# Atrapa Vizarda (test bez Windowsa)

Udawane moduły `viz`, `vizact`, `vizinput`, `vizshape`, `vizmat`, `openxr`, żeby uruchomić `main.py` na Macu
albo Linuksie bez Vizarda. Nic nie rysują: sprawdzają, czy kod przechodzi cały przebieg gry bez wyjątku
(m.in. czy `setPosition` dostaje 3 współrzędne, a `vertexColor` RGB). Nie zastąpią testu w Vizardzie:
wygląd, światło, dźwięk i prawdziwe zachowanie API trzeba dalej sprawdzić na Windowsie.

Z folderu `daku720`:

    python3 -m py_compile main.py
    python3 narzedzia/atrapa_vizard/run.py main.py                 # monitor: tytuł, menu, samouczek, kopanie, dziennik, pauza, koniec, napisy, Sterowanie
    TRYB=1 python3 narzedzia/atrapa_vizard/run_vr.py main.py       # gogle: start, teleport gałką
    python3 narzedzia/atrapa_vizard/test_teleport.py main.py       # teleport pod PPM: 17 przypadków brzegowych (pauza, LPM, skok, woda, kopiec, przedmiot w ręce, koniec)

Wynik: linie `tryb ...` w konsoli i `log_vizard.txt` (szukaj `[BLAD]`). `[CHECK FAIL] headlight` to brak
reflektora w atrapie, nie błąd gry.

Zasoby dla Vizarda tworzą `narzedzia/generuj_zasoby_vizard.py` (tekstury UI, dźwięki WAV) i
`narzedzia/modele_vizard.py` (modele z samą teksturą koloru).
