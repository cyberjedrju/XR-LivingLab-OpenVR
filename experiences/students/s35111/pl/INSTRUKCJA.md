[Wersja angielska](../en/README.md)

# Jedna minuta z dziełem

## Autorstwo i cytowanie
- Autorzy: Antoni Kucharczyk
- Rok powstania: 2026
- Tytuł projektu: Jedna minuta z dziełem
- Adres oryginalnego projektu: [link do Twojego forka / gałęzi]
- Licencja kodu: GPL-3.0
- Preferowany sposób cytowania: [Autor] (2026). *Jedna minuta z dziełem* [Doświadczenie VR, wersja 0.1]. XR Living Lab, IP PAN. [URL].
- Informacja o wkładzie własnym i wykorzystanych wcześniejszych pracach: projekt oparty na minimalnym szablonie XR Living Lab (GPL-3.0). Wkład własny: scena galerii, wczytywanie obrazu z katalogu `assets/`, robocze wskazówki czasowe.

Autorzy zachowują prawa autorskie do własnego wkładu. Zobacz [zasady współpracy i autorstwa](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/pl/ZASADY_WSPOLPRACY.md).

## Koncepcja
Uczestnik siedzi w jasnej, cichej galerii sztuki (środowisko realistyczne nr 2, „Jasna galeria sztuki”). Na ścianie przed nim wisi jeden obraz. Krótkie komunikaty pod obrazem zapraszają do spokojnego oglądania, zauważania szczegółów i łagodnego powracania uwagą do dzieła, bez konieczności jego oceniania.

## Cel i mechanizm psychologiczny
- **Ćwiczenie:** nr 1 z katalogu – „Jedna minuta z dziełem” (inspiracja MBCT).
- **Cel:** trening uważnej, nieoceniającej obserwacji oraz umiejętności zauważania rozproszeń i powrotu uwagi do teraźniejszości.
- **Mechanizm:** ukierunkowana uwaga i decentracja – uczestnik zauważa pojawiające się oceny („ładne”, „nudne”) jako przemijające zdarzenia psychiczne, a nie fakty, i wraca do bezpośredniego doświadczenia patrzenia.

## Źródła naukowe
- Segal, Z. V., Williams, J. M. G., Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press.
- Katalog ćwiczeń psychologicznych XR Living Lab IP PAN, ćwiczenie 1.

## Element artystyczny i jego funkcja
Obraz jest **obiektem ćwiczenia, a nie tłem** – to „kotwica” uwagi. Wybrano obraz J. Vermeera „Mleczarka” (ok. 1660, domena publiczna). Malarstwo wybrano, ponieważ bogactwo detali, światła i faktury daje wiele punktów do zauważenia, a scena przedstawiona otwiera przestrzeń na interpretacje i oceny, które uczestnik może obserwować. Neutralna, jasna sala ogranicza rozpraszające bodźce.

## Procedura i czas trwania
Stan obecny (wersja robocza): po naciśnięciu ENTER wyświetla się 5 wskazówek co 15 s (około 1 minuty), potem uczestnik może dalej oglądać. Sesja kończy się po 300 s.
Planowane (zajęcia 3): pełna ok. 5-minutowa sekwencja – instrukcja, orientacja w sali, właściwe ćwiczenie, refleksja i zakończenie.

## Sterowanie w trybie desktop i VR
| Klawiatura | Kontroler Quest | Działanie |
|---|---|---|
| Strzałki | Ruch głowy | Rozglądanie |
| ENTER | A | Rozpoczęcie ćwiczenia |
| E | B | Zakończenie |
| R | — | Przerwanie i reset |
| HOME | — | Przywrócenie widoku |
| ESC | — | Wyjście |

## Instalacja, wersja Vizarda i zależności
WorldViz Vizard 8.3.1, Windows. Otwórz `main.py`, naciśnij F5, wybierz Desktop lub VR (OpenXR). Obraz należy umieścić jako `assets/obraz.jpg`; jeśli go brak, wyświetla się zastępczy panel.


## Testy i sprzęt
- Desktop: ZALICZONE
- VR: NIE TESTOWANO
- BIOPAC: NIE TESTOWANO

## Bezpieczeństwo i ograniczenia
Scena statyczna, bez wymuszonego ruchu kamery i nagłych bodźców. Uczestnik może przerwać w każdej chwili (ESC lub zdjęcie gogli). Wersja robocza – wskazówki są tymczasowe, tekst bez polskich znaków diakrytycznych.

## Zasoby i autorstwo
Zobacz [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md).

## Licencja
GPL-3.0 dla kodu źródłowego, z zastrzeżeniem sprawdzenia zgodności z licencją środowiska wykonawczego.

Prototyp badawczy, nie zwalidowana interwencja kliniczna.
