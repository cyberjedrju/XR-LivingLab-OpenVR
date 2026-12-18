[Wersja angielska](../en/README.md)

# Portal sztuki 0.9

Prototyp percepcji i interakcji z września 2026 r. Vizard 8.3.1, Windows, Quest 3 w trybie PC VR przez Link lub Air Link.

Otwórz [gallery_hands_art_hallucination_quest3_09.py](../gallery_hands_art_hallucination_quest3_09.py), naciśnij F5 i wybierz Desktop lub VR (OpenXR). Jeśli brakuje domyślnego modelu galerii, zostanie utworzone proceduralne pomieszczenie z geometrycznymi panelami.

## Automatyczne ładowanie galerii

Po sklonowaniu repozytorium i uruchomieniu skryptu w Vizardzie nie musisz ustawiać ścieżek do własnej instalacji. Program najpierw sprawdza `VizardEnvironments/worldviz_builtin/gallery.osgb` (lub opcjonalny `VIZARD_ENV_ROOT`), następnie `assets/gallery.osgb` i `gallery.osgb` obok skryptu, a później bibliotekę zasobów zainstalowanego Vizarda. W konsoli pojawi się ścieżka wczytanego modelu. Jeśli model nie jest dostępny, zostanie utworzona galeria proceduralna.

Własne modele i ich zależności umieszczaj w katalogu `assets/` lub zachowaj dotychczasową strukturę `VizardEnvironments/`. Nie publikuj modeli WorldViz bez sprawdzenia praw do redystrybucji. Inne środowiska wybierane przez `ENV` wymagają odpowiednich modeli.

## Sterowanie

| Desktop | Działanie |
|---|---|
| 1/2, lewy przycisk myszy | Wybór i ruch dłoni |
| Kółko myszy, Q/E | Głębia i rozstaw palców |
| H, R | Przełączenie trybu dłoni i nawigacji; reset symulowanych dłoni |
| F/G, V, B, 0 | Następny/poprzedni efekt, przełączenie portalu, wzmocnienie, czysty test stereoskopii |
| ESC, F5 | Wyjście i ponowne uruchomienie |

VR: śledzenie optyczne dłoni, jeśli jest dostępne, w przeciwnym razie kontrolery w trybie AUTO. Spusty zmieniają efekt, A przełącza portal, B wzmacnia efekt, X resetuje rozmiar. Operator może korzystać z klawiatury.

To demonstracja techniczna, nie kompletne pięciominutowe doświadczenie. Efekty obejmują migotanie, deformacje obrazu i intensywne zmiany percepcyjne. Nie stosuj ich u osób z nadwrażliwością na takie bodźce; uczestnik może natychmiast przerwać w razie dyskomfortu. To nie jest zwalidowana interwencja kliniczna. BIOPAC nie został zintegrowany; zobacz [szablon](../../../template/pl/INSTRUKCJA.md).

Działanie tej demonstracji w trybie desktop i VR nie zostało przetestowane. Efekty stereoskopowe wymagają testów GPU.
