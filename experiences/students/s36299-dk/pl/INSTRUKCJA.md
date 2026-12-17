[English version](../en/README.md)

# Próg — Trzy głosy, jeden obraz

> **Stan:** pięciominutowe, odbywające się na siedząco doświadczenie sztuki o charakterze terapeutycznym. Pełny autotest na desktopie wykonano 17.12.2026 (dowód: `test_log.txt` w katalogu projektu). Nie testowano jeszcze w goglach VR ani z BIOPAC.

Uczestnik obserwuje galerię pięciu płócien. Rytuał „konstelacji” (łączenie punktów) powoli odsłania welony zakrywające cztery obrazy, a następnie trzy polskie głosy tekstowe reinterpretują centralny obraz. Finałem są trzy pytania refleksyjne. Dowolna kolejność połączeń jest poprawna — nie ma stanów porażki, a timer pełni rolę zabezpieczenia.

## Autorstwo i cytowanie
- Autor: Davyd Kulikov (oznaczenie studenckie: s36299-dk)
- Rok powstania: 2026
- Tytuł projektu: Próg — Trzy głosy, jeden obraz
- Adres oryginalnego projektu: https://github.com/s36299-DK/XR-soVaa15/tree/s36299-dk-projekt/experiences/students/s36299-dk
- Licencja kodu: GPL-3.0 (identyfikator SPDX `GPL-3.0-only` w nagłówku `main.py`)
- Preferowany sposób cytowania: Kulikov, D. (2026). *Próg — Trzy głosy, jeden obraz* [Doświadczenie VR]. XR Living Lab, IP PAN. https://github.com/s36299-DK/XR-soVaa15/tree/s36299-dk-projekt/experiences/students/s36299-dk
- Wkład własny i wcześniejsze prace:
  - Koncepcja doświadczenia (obserwacja obrazu, rytuał „konstelacji”, trzy głosy, fala refleksji) jest autorska.
  - Projekt jest forkowaniem repozytorium [gpVRLABippas/XR-LivingLab-OpenVR](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR); szkielet `main.py` pochodzi z szablonu XR Living Lab: wybór trybu wyświetlania, obsługa klawiatury, pętla sesji i stopka BIOPAC.
  - Formę rytuału connect-the-points inspirowała gra *The Witness*; przejęta została tylko sama idea bezpiecznego rytuału — żadna grafika, muzyka ani kod z gry nie został wykorzystany.
  - Centralny obraz „Próg” jest pracą autorską: generuje go własny, deterministyczny skrypt [`assets/generuj_dzielo.py`](../assets/generuj_dzielo.py) (wyłącznie biblioteka standardowa Pythona).
  - Cztery obrazy znanej sztuki pochodzą z domeny publicznej (Wikimedia Commons); ich źródła i licencje opisuje [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md).
  - Język tekstu: komentarze w kodzie `main.py` są po rosyjsku — to wybór autora; wszystkie treści widoczne dla uczestnika pozostają po polsku.

Autor zachowuje prawa autorskie do własnego wkładu. Zobacz [zasady współpracy i autorstwa](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/pl/ZASADY_WSPOLPRACY.md).

## Cel i mechanizm psychologiczny
Cel: przećwiczenie dystansu wobec interpretacji jednego obrazu — spostrzeżenie, że oceny są tylko interpretacjami, a nie faktami (poznawcza defuzja). Doświadczenie trwa około pięciu minut i odbywa się na siedząco.

Mechanizm, cztery kroki:
1. **Obserwacja zamiast oceniania.** Uczestnik najpierw po prostu patrzy: nocna galeria, pięć płócien, przygaszone i stabilne światło. Instrukcja mówi wprost: zauważaj myśli i reakcje, ale nie musisz im wierzyć ani ich odrzucać.
2. **Rytuał „konstelacji”.** Po starcie fazy obserwacji nad płótnami pojawiają się punkty światła. Połączenie dwóch punktów rysuje trwałą linię i odsłania kolejny welon. Każdy wybór jest poprawny — bez kar i punktów karnych. Jeśli uczestnik nie połączy żadnej pary, galeria otworzy się sama z początkiem fazy głosów (zabezpieczenie timerem).
3. **Trzy głosy.** Trzy kolejne interpretacje tego samego centralnego obrazu: chłodna (dystans), ciepła (nadzieja) oraz szara (obojętność — „to tylko farbki i płótno”). Barwa salonu zmienia się wraz z głosami, ale same obrazy pozostają niezmienne — zmieniają się tylko opinie. Głos można też przywołać wcześniej klawiszami Z/X/C (raz na sesję); w oknie zaplanowanego głosu skrypt uprzejmie odsyła do czekania, a po głosach pokazuje neutralne echo.
4. **Refleksja.** Na końcu sesji trzy pytania tekstowe, bez oceny odpowiedzi (patrz „Procedura”).

Doświadczenie nie zawiera wyników, rywalizacji ani wymogu odpowiadania. Timer (300 s) i klawisz ESC są siatką bezpieczeństwa.

## Źródła naukowe
- Hayes, S. C., Strosahl, K. D., Wilson, K. G. *Acceptance and Commitment Therapy*. Guilford Press. — ogólne odniesienie do poznawczej defuzji.
- Tradycja arteterapii: obraz jako bezpieczny „trzeci element” między osobą a emocją.

Pełną bibliografię dopracuję na kolejnych zajęciach.

## Element artystyczny i jego funkcja
Obraz jest stałym punktem odniesienia całej sesji: zmienia się barwa ścian i sufitu wraz z głosami, ale płótna nigdy nie zmieniają barwy:
- Centralne płótno „Próg” jest proceduralne (autorski skrypt `assets/generuj_dzielo.py`): zmierzch, pas światła nad horyzontem i dwie nieokreślone sylwetki. Obraz powstaje deterministycznie — to samo ziarno daje tę samą kompozycję.
- Cztery boczne płótna to obrazy znanej sztuki z domeny publicznej: Caspar David Friedrich (dwa), James McNeill Whistler oraz Joseph Mallord William Turner.
- Welony: cztery boczne płótna na starcie są zakryte; poprawne połączenie punktów odsłania kolejne płótno, powoli i za sprawą uczestnika.
- Głosy zmieniają barwę salonu: chłodny błękit (głos 1), ciepły bursztyn (głos 2), szarość (głos 3); centralny obraz nigdy nie zmienia koloru.
- Brak dźwięku: cisza jest elementem bezpiecznej przestrzeni; w projekcie nie ma żadnych zasobów audio.
- Teksty: wyłącznie polskie; pełnią funkcję wprowadzenia, interpretacji i podsumowania.

Szczegóły prawne zasobów: [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md).

## Procedura i czas trwania
Sesja trwa 300 sekund (`SESSION_SECONDS = 300`). Podział na fazy:

| Czas | Faza | Co się dzieje |
|---|---|---|
| 0–40 s | INTRO | instrukcja i powitanie |
| 40–100 s | OBSERWACJA | obserwacja galerii; punkty światła, rytuał „konstelacji” |
| 100–130 s | GŁOS 1 | interpretacja chłodna |
| 130–160 s | GŁOS 2 | interpretacja ciepła |
| 160–190 s | GŁOS 3 | interpretacja szara |
| 190–250 s | POZOSTANIE | „opinie znikają, obraz zostaje” — chwila wyciszenia |
| 250–295 s | REFLEKSJA | trzy pytania tekstowe |
| 295–300 s | WYGAŚANIE | łagodne zanikanie obrazu |

Pytania refleksyjne, wyświetlane pod koniec sesji:
- „Czy obraz zmienił się przez te trzy interpretacje?”
- „Które słowa najmocniej wpłynęły na to, co widzisz?”
- „Co z tych głosów zabierasz ze sobą?”

Sesję można przerwać klawiszem E (wczesne zakończenie), wstrzymać i wznowić klawiszem P, a w każdej chwili wyjść klawiszem ESC. Timer kończy sesję sam po 300 sekundach. Ścieżki są względne, więc katalog działa bez zmian po sklonowaniu.

### Markery (BIOPAC)
`MARKER_MODE = 'OFF'` — skrypt nie generuje sygnałów; to tryb neutralny do czasu testów z BIOPAC. Kody zdarzeń:

| Kod | Nazwa | Zdarzenie |
|---|---|---|
| 1 | START | start sesji |
| 2 | KONIEC | koniec sesji |
| 8 | OBSERWACJA | początek fazy obserwacji |
| 10 | GLOS_1 | początek głosu pierwszego |
| 11 | GLOS_2 | początek głosu drugiego |
| 12 | GLOS_3 | początek głosu trzeciego |
| 13 | POZOSTANIE | początek fazy POZOSTANIE |
| 14 | REFLEKSJA | początek fazy REFLEKSJA |
| 21 | GLOS_2_PRZYWOLANY | wcześniejsze przywołanie głosu (z testu: głos 2; analogicznie 20 i 22 dla głosów 1 i 3) — raz na sesję |
| 30 | GALERIA | wszystkie welony zdjęte, galeria otwarta — raz na sesję; także jako awaryjne otwarcie |
| 31 | POLACZENIE | każdy nowy punkt „konstelacji” — osobny marker dla każdej pary punktów |

## Sterowanie w trybie desktop i VR
Scena rozgrywa się w sali galerii (model `gallery.osgb` z instalacji WorldViz Vizard, demo *Gallery*; oświetlenie celowo przygaszone). Na desktopie poruszasz się natywną nawigacją Vizard — jak w demo *The Pit*: W/A/S/D idziesz po sali, a ruch myszy obraca wzrokiem. **Nie ma jeszcze przypisań kontrolera Quest** — są planowane na kolejne zajęcia i nie należy zakładać, że VR obsługuje kontrolery.

| Klawisz / mysz | Działanie |
|---|---|
| W / A / S / D | poruszanie się po sali (tylko desktop) |
| Ruch myszy | rozglądanie się (tylko desktop) |
| ENTER | start sesji |
| P | pauza / wznowienie |
| R | powrót do ekranu startowego (reset) |
| E | zakończenie sesji przed czasem |
| SPACJA | marker testowy TEST (3) — dla operatora |
| HOME | powrót na start sali — pozycja i wzrok jak na początku (desktop) |
| ESC | przerwanie i wyjście |
| 1–5 | wybór punktu „konstelacji” (powtórne naciśnięcie tego samego punktu anuluje wybór) |
| Z, X, C | przywołanie głosu 1, 2 lub 3 (płótna: nokturn, świt, wędrowiec) |
| Lewy przycisk myszy | klikanie punktów i płócien — to samo, co klawisze |

## Instalacja, wersja Vizarda i zależności
1. WorldViz Vizard 8.3.1 na Windows. Brak pakietów z pip i innych zależności zewnętrznych — kod używa wyłącznie standardowej biblioteki Pythona i modułów Vizarda.
2. Otwórz `main.py` w Vizardzie i naciśnij F5. Wybierz „Desktop / Monitor” albo „VR / Gogle (OpenXR)”.
3. Wszystkie obrazy znajdują się w katalogu `assets/`. Jeżeli pliku obrazu zabraknie, doświadczenie uruchomi się w trybie ograniczonym: płótno pozostanie jednolicie ciemne, a w logu pojawi się ostrzeżenie.
4. Zmienne środowiskowe (tylko do testów): `XR_AUTOTEST=1` (auto-start i logowanie), `XR_TIMESCALE` (przyśpieszenie czasu symulacji), `XR_SESSION_SECONDS` (długość sesji; w repozytorium zostaw 300).

## Hipoteza dotycząca EDA i HRV
Poniższe punkty to wyłącznie hipotezy projektowe — w tym sprincie nie wykonano żadnych pomiarów fizjologicznych (brak sprzętu).
- EDA: oczekiwany spadek przewodnictwa tonicznego w fazie OBSERWACJA (spokojna obserwacja bez lokomocji).
- HRV (RMSSD): oczekiwany wzrost w kierunku fazy REFLEKSJI (wyciszenie i integracja).
- Ograniczenie: bez pomiarów hipotezy pozostają niepotwierdzone.

## Testy i sprzęt
- 17.12.2026, desktop (Vizard 8.3.1, `winviz.exe`, bez headsetu):
  - pełny autotest `XR_AUTOTEST=1 XR_TIMESCALE=25`: sesja doszła do KONIEC po około 300 sekundach czasu symulacji; sekwencja markerów: 1 → 8 → 31 (cztery razy) → 30 → 21 → 10 → 11 → 12 → 13 → 14 → 2;
  - przywołanie głosu w oknie zaplanowanego głosu = uprzejme odesłanie („poczekaj na swoje okno”); po głosach = neutralne echo;
  - dowód: plik `test_log.txt` w katalogu projektu.
- Klawisze P (pauza/wznowienie), R (reset), E (wczesne zakończenie) i ESC (wyjście) sprawdzone ręcznie na desktopie.
- **Nie testowano** (brak sprzętu lub czasu w tym sprincie):
  - VR na Meta Quest 3 i przez Quest Link;
  - markery BIOPAC (`MARKER_MODE = 'TTL'` lub `'NDT'`);
  - pomiary EDA i HRV.

## Bezpieczeństwo i ograniczenia
- brak lokomocji, brak automatycznych ruchów kamery, stała pozycja oczu;
- przyciemnione, stabilne światło, płynne przejścia barw, brak błysków i strobów;
- brak dźwięku;
- ESC przerywa w każdej chwili; timer kończy sesję sam po 300 sekundach;
- doświadczenie nie zbiera i nie zapisuje żadnych danych uczestnika;
- to prototyp badawczy, nie narzędzie medyczne.

## Zasoby i autorstwo
Zobacz [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md). Projekt nie zawiera zasobów audio; czcionka tekstu pochodzi z instalacji Vizarda i nie jest rozpowszechniana razem z projektem.

## Licencja
GPL-3.0 dla kodu źródłowego, z zastrzeżeniem sprawdzenia zgodności z licencją środowiska wykonawczego.

Prototyp badawczy, nie narzędzie medyczne ani zwalidowana interwencja kliniczna.