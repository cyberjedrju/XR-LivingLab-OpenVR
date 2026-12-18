[Wersja angielska](../en/vizard_resources.md)

# Konfiguracja i testowanie Vizarda

Zainstaluj [Vizard 8](https://www.worldviz.com/vizard) na Windows; wersja docelowa to 8.3.1. Zastrzeżone środowisko wykonawcze instalujesz osobno. Licencja Free służy wyłącznie do ewaluacji i użytku osobistego, nie do zajęć akademickich; skrypt kończy się po pięciu minutach działania. Na uprawnionym stanowisku testowym można tymczasowo skrócić `SESSION_SECONDS` do 60–120 s, a przed oddaniem przywrócić 300 s. Pełne testy wykonaj z licencją odpowiednią do zastosowania i czasu pracy. Licencja Lite pozwala na pracę ze skryptami w ramach zajęć bez tego limitu; publikowane pliki EXE w edycjach Free/Lite nadal mają limit pięciu minut. [Edycje](https://docs.worldviz.com/vizard/latest/Installation.htm) · [Warunki licencji](https://docs.worldviz.com/vizard/latest/Legal_stuff.htm) · [Publikowanie EXE](https://docs.worldviz.com/vizard/latest/Publishing_as_an_EXE.htm).

**Desktop:** otwórz skrypt w edytorze, naciśnij F5 i wybierz Desktop. Gogle i środowisko OpenXR nie są potrzebne.

**PC VR:** połącz Quest 3 przez Link lub Air Link i ustaw Meta Quest Link jako aktywne środowisko OpenXR. Dla Vive użyj odpowiedniego środowiska, np. SteamVR. Przed naciśnięciem F5 uruchom sesję PC VR wewnątrz gogli, wybierz VR i sprawdź obraz stereoskopowy oraz śledzenie. To nie jest samodzielna aplikacja Quest.

Przy błędzie inicjalizacji VR sprawdź konsolę. Błąd XR_ERROR_FORM_FACTOR_UNAVAILABLE (-35) oznacza, że środowisko OpenXR nie udostępniło wymaganych gogli; sprawdź, czy sesja PC VR jest aktywna. W razie potrzeby zamknij aplikację i uruchom ją ponownie w trybie Desktop. Awaryjne przejście nie jest gwarantowane po awarii środowiska wykonawczego.

## Testy akceptacyjne

| Test | Oczekiwany wynik |
|---|---|
| Desktop bez gogli | Scena i sterowanie działają |
| VR z goglami | Obraz stereoskopowy, poprawna skala i poziom podłogi, śledzenie głowy oraz działanie kontrolerów |
| Brak środowiska OpenXR | Czytelny komunikat; przejście do desktopu lub ręczny restart |
| Przerwanie i restart | ESC zamyka, F5 ponownie uruchamia program; sterowanie sesją działa |
| Zasoby | Czysty klon działa bez wymaganych ścieżek bezwzględnych |
| BIOPAC wyłączony | Szablon działa bez aparatury |
| BIOPAC TTL i NDT | Prowadzący potwierdza markery w rzeczywistym zapisie |

Zapisz urządzenie, wersję Vizarda i wynik: zaliczono, nie zaliczono lub nie testowano.

## Oficjalna dokumentacja

- [OpenXR](https://docs.worldviz.com/vizard/latest/openxr.htm)
- [Vizconnect](https://docs.worldviz.com/vizard/latest/vizconnect_introduction.htm)
- [Okna wyboru](https://docs.worldviz.com/vizard/latest/vizinput_dialogs.htm)
- [Kształty proceduralne](https://docs.worldviz.com/vizard/latest/Vizshape.htm)
- [Sterowanie kamerą](https://docs.worldviz.com/vizard/latest/vizcam.htm)
- [BIOPAC NDT](https://docs.worldviz.com/vizard/latest/Biopac_physiological_recording.htm)
- [Przykłady](https://docs.worldviz.com/vizard/latest/Example_scripts.htm)
