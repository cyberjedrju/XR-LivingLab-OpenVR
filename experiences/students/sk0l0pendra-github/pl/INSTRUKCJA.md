[Wersja angielska](../en/README.md)

# Minimalny szablon Vizarda

Otwórz [main.py](../main.py) w Vizardzie 8.3.1, naciśnij F5 i wybierz Desktop lub VR.

Scena zawiera podłogę, siatkę i trzy kolorowe punkty orientacyjne. Nie wymaga zewnętrznych plików.

| Klawiatura | Kontroler Quest | Działanie |
|---|---|---|
| Strzałki | Ruch głowy | Rozglądanie |
| ENTER | A | Uruchomienie pięciominutowego zegara |
| SPACE | Prawy spust | Znacznik testowy |
| E | B | Zakończenie |
| R | — | Przerwanie i reset |
| HOME | — | Przywrócenie widoku na monitorze |
| ESC | — | Przerwanie i zamknięcie |

Skopiuj zawartość katalogu (bez dodatkowego poziomu) do własnego katalogu `experiences/students/<login-github>`. Dodaj kod w sekcji sceny przed stopką BIOPAC.

W main.py ustaw `MARKER_MODE = 'OFF'`, `'TTL'` lub `'NDT'` (domyślnie OFF). Dla TTL ustaw sprawdzony `TTL_PORT`. Zobacz [protokół BIOPAC](../../docs/pl/protokol_biopac.md). Przypisania przycisków dotyczą Quest; operator może korzystać z klawiatury.

Status: działanie VR przez Quest Link potwierdzone. Pozostałe testy desktopu, gogli, kontrolerów i BIOPAC oczekują na wykonanie.

Uzupełnij dokumentację i rejestry licencji na podstawie [wzoru doświadczenia i nagłówka kodu](../../docs/pl/wzor_dokumentacji_doswiadczenia.md) oraz [wzoru rejestru](../../docs/pl/wzor_rejestru_licencji_zasobow.md). Skopiuj odpowiedniki PL i EN. Dodając własny kod, zachowaj oznaczenia wcześniejszych autorów i podaj własny wkład.
