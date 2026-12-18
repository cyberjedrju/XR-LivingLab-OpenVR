[Wersja angielska](../en/README.md)

# Wyspa odkryć

## Autorstwo i cytowanie
- Autorzy: Dawid K. s35108
- Rok powstania: 2026
- Tytuł projektu: Wyspa odkryć
- Adres oryginalnego projektu: https://github.com/DaKU720/XR-LivingLab-OpenVR/tree/daku720-projekt/experiences/students/daku720
- Wersja przeglądarkowa do zagrania od razu (GitHub Pages): https://daku720.github.io/XR-LivingLab-OpenVR/experiences/students/daku720/web/index.html (potrzebny internet, najlepiej Chrome albo Edge)
- Licencja kodu: GPL-3.0
- Preferowany sposób cytowania: Dawid K. s35108 (2026). *Wyspa odkryć* [Doświadczenie VR, wersja beta]. XR Living Lab, IP PAN. https://github.com/DaKU720/XR-LivingLab-OpenVR/tree/daku720-projekt/experiences/students/daku720
- Informacja o wkładzie własnym i wykorzystanych wcześniejszych pracach: wersja przeglądarkowa (`web/index.html`) jest w całości wkładem własnym: teren wyspy, morze z falami w shaderze, kopanie, oglądanie i obracanie znalezisk, Dziennik odkryć ze szkicami rysowanymi z modeli 3D, menu, samouczek, przebieg sesji, markery, dźwięki interfejsu, kroków i kopania generowane w Web Audio. Silnik to three.js r128 (MIT), ładowany z CDN. Modele, tekstury, obraz i nagrania pochodzą od autorów wymienionych w [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md). `main.py` powstał na podstawie [szablonu XR Living Lab](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/template/main.py) (GPL-3.0): wybór Desktop / VR (OpenXR), obsługa przycisków kontrolera i stopka markerów BIOPAC są z szablonu, a scena wyspy, kopanie, oglądanie, dziennik jako panel 3D i przebieg sesji są wkładem własnym przeniesionym z wersji przeglądarkowej.

Autorzy zachowują prawa autorskie do własnego wkładu. Zobacz [zasady współpracy i autorstwa](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/pl/ZASADY_WSPOLPRACY.md).

## Jak uruchomić
**Najprościej, w przeglądarce:** otwórz https://daku720.github.io/XR-LivingLab-OpenVR/experiences/students/daku720/web/index.html (Chrome albo Edge, potrzebny internet). Nic nie trzeba instalować.

**W przeglądarce z własnego komputera:**
1. Pobierz projekt: https://github.com/DaKU720/XR-LivingLab-OpenVR/archive/refs/heads/daku720-projekt.zip i rozpakuj.
2. Otwórz terminal w folderze `experiences/students/daku720` (w Windows: wpisz `cmd` w pasku adresu Eksploratora i Enter).
3. Wpisz `python -m http.server 8765` (uruchamia prosty serwer plików na porcie 8765; na Windows może być `py` zamiast `python`).
4. W przeglądarce otwórz http://127.0.0.1:8765/web/index.html. Podwójne kliknięcie `index.html` nie zadziała, bo przeglądarka blokuje wtedy wczytywanie modeli.

**W Vizardzie (Windows, Vizard 8.3.1):**
1. Pobierz i rozpakuj projekt jak wyżej.
2. Otwórz `experiences/students/daku720/main.py` w Vizardzie i naciśnij F5. Nie przenoś `main.py` poza ten folder, bo szuka modeli w `assets/wyspa/` obok siebie.
3. Wybierz Desktop / Monitor albo VR / Gogle (OpenXR). Na monitorze przebieg jest taki sam jak w przeglądarce: ekran tytułowy (dowolny klawisz), menu (Rozpocznij, Sterowanie, Głośność, Autorzy i licencje), samouczek z paskami kinowymi, gra. „Rozpocznij” wysyła marker 1 START. W goglach menu jest pominięte: A na prawym kontrolerze albo ENTER zaczyna od razu. Poruszanie w goglach: dotknij albo wychyl gałkę prawego kontrolera, wyceluj w piasek (niebieski znacznik, czerwona linia = tam nie można) i kliknij gałką, żeby się przenieść; grip kopie, X podnosi i otwiera dziennik, Y odkłada.
4. Przy problemie wyślij `log_vizard.txt` i `bledy_vizard.txt`, które pojawią się obok `main.py`.

## Cel i mechanizm psychologiczny
Projekt realizuje ćwiczenie nr 4 z [katalogu ćwiczeń kursu](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/pl/katalog_cwiczen_psychologicznych.md): „Detal bez nazwy”, czyli ciekawość i zawieszenie automatycznych ocen (umysł początkującego).

- **Cel:** ćwiczenie uważnego, ciekawego patrzenia, zanim pojawi się nazwa i ocena. Uczestnik zauważa, co widzi najpierw, a potem sprawdza, czy kontekst zmienia odbiór.
- **Mechanizm:** każde znalezisko odsłania się stopniowo. Przy kopaniu najpierw spod piasku wychodzi fragment (róg ramy, ucho wazy, skrzydło orła), dopiero potem całość. Po podniesieniu uczestnik ogląda przedmiot bez podpisu: obraca go i przybliża. Z tyłu każdego przedmiotu jest coś, co widać dopiero po obróceniu (centaur zabijający smoka na wazie, haki godła, surowe płótno obrazu). Opis i historia pojawiają się dopiero w Dzienniku odkryć, gdy uczestnik sam o nie poprosi (klawisz F). Kolejność „detal, całość, kontekst” odpowiada przebiegowi z katalogu.
- **Zakończenie:** pytanie refleksyjne „Co zobaczyłeś najpierw, zanim wyłoniła się całość? Czy historia z dziennika coś w tym zmieniła?”. Odpowiedź „nie wiem” jest dopuszczalna; nie trzeba jej wypowiadać ani zapisywać.

Tło jest celowo spokojne: fale, wolne tempo, brak punktów, przeciwników i presji czasu. Licznik pokazuje tylko, ile znalezisk leży już na plaży.

Ćwiczenie jest inspirowane mechanizmami MBCT (postawa umysłu początkującego). Nie jest pełnym protokołem terapii.

## Źródła naukowe
- Segal, Z. V., Williams, J. M. G., Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press.
- Beck, J. S. (2020). *Cognitive Behavior Therapy: Basics and Beyond* (3rd ed.). Guilford Press.

Obie pozycje to literatura wyjściowa katalogu ćwiczeń kursu.

## Element artystyczny i jego funkcja
W piasku leżą cztery znaleziska:

1. **„Dziewiąta fala”**, Iwan Ajwazowski (1850), reprodukcja z domeny publicznej w złoconej ramie.
2. **Waza apteczna (hydria)** z Savony, koniec XVII wieku, skan 3D z Muzeum Farmacji UJ CM (Wirtualne Muzea Małopolski). Z tyłu malowany centaur zabija smoka.
3. **Godło Królestwa Polskiego** z apteki w Jędrzejowie (1815–1830), skan 3D z Muzeum Farmacji UJ CM. Z tyłu żelazne haki, na których wisiało nad drzwiami apteki.
4. **„Stańczyk”**, Jan Matejko (1862), obraz z domeny publicznej w drewnianej ramie (model Pedro Belthori, CC BY 4.0).

Dzieła są **materiałem ćwiczenia**, nie tłem. Uczestnik najpierw widzi fragment wystający z piasku, potem całą formę z każdej strony, a na końcu czyta opis. Przy obrazach kontrast jest najmocniejszy: w „Dziewiątej fali” najpierw widać burzę i rozbitków, dopiero potem słońce nad wodą; w „Stańczyku” najpierw samotnego błazna, potem bal za drzwiami i list na stole. Wpisy w dzienniku są pisane jak notatki podróżnika, ale podają tylko fakty (autor, rok, miejsce, materiał, to, co widać). Materiały źródłowe do każdego wpisu są w folderze `znaleziska/`.

Szkic w dzienniku rysuje się automatycznie z modelu 3D (krawędzie i kreskowanie), przy obrazach jest wklejona odbitka.

Środowisko: tropikalna wyspa o popołudniu, palmy, statki na kotwicy, szczątki przy brzegu, szum fal.

## Procedura i czas trwania
Czas liczony od wybrania „Rozpocznij” w menu (marker START). Sesja trwa około 285 s.

| Czas (s) | Etap | Co widać i słychać | Marker |
|---|---|---|---|
| przed startem | ekran tytułowy, menu | zbliżenie na skrzynię na brzegu, menu: Rozpocznij, Sterowanie, Głośność, Autorzy i licencje | |
| 0 | start | paski kinowe, muzyka menu cichnie | 1 START |
| 0-16 | samouczek | 2 ujęcia wyspy z krótkimi napisami (ok. 11,5 s), potem kamera płynnie zjeżdża do oczu gracza | |
| ok. 16-41 | wprowadzenie | podpowiedź „WASD, aby chodzić”, gracz rozgląda się i idzie do błysku nad kopcem | |
| ok. 41 | ćwiczenie | kopanie, podnoszenie, obracanie, dziennik, odkładanie na plażę | 15 EXERCISE |
| do 235 albo 2,5 s po odłożeniu 4. znaleziska | refleksja (30 s) | paski kinowe wracają, pytanie refleksyjne | 16 REFLECTION |
| +30 | zakończenie (20 s) | „Fale wracają na brzeg. Posłuchaj ich jeszcze przez chwilę.” | 17 OUTRO |
| ok. 285 | koniec | ekran „Zakończ / Jeszcze raz” | 2 END |

Jeśli w 235. sekundzie uczestnik trzyma przedmiot, refleksja zaczyna się dopiero po jego odłożeniu, żeby nie przerywać oglądania.

Markery zdarzeń w ćwiczeniu (n = numer znaleziska 1-4):

| Kod | Nazwa | Zdarzenie |
|---|---|---|
| 21-24 | DIG_n | pierwsze kopnięcie w kopiec |
| 61-64 | REVEAL_n | moment odkrycia przy 70% odkopania (dźwięk, złota poświata) |
| 31-34 | FOUND_n | podniesienie znaleziska |
| 71-74 | SECRET_n | uczestnik obrócił przedmiot i zobaczył ukryty szczegół |
| 41-44 | LABEL_n | otwarcie wpisu w Dzienniku odkryć |
| 51-54 | PLACED_n | odłożenie znaleziska na plażę |

Markery z szablonu: 1 START, 2 END, 3 TEST, 4 ABORT, 5 RESET.

## Sterowanie w trybie desktop i VR
| Klawisz / mysz | Działanie |
|---|---|
| W A S D | chodzenie (pierwsze naciśnięcie przechwytuje mysz) |
| Shift | szybszy chód |
| mysz | rozglądanie |
| LPM (przytrzymany przy kopcu) | kopanie |
| SPACJA | skok |
| PPM (przytrzymany) | teleport, tylko w Vizardzie: celuj celownikiem w piasek (niebieski pierścień = można, czerwony = nie), puść, żeby się przenieść. Działa tylko przy wolnym chodzeniu |
| F | podnieś znalezisko / otwórz dziennik / odłóż na plażę |
| przeciąganie LPM | obracanie trzymanego przedmiotu |
| kółko myszy | przybliżanie trzymanego przedmiotu |
| ESC | zamknij dziennik; przy oglądaniu odłóż przedmiot; w grze pauza (Wznów, Rozpocznij ponownie, głośność, czułość myszy, Sterowanie, Wyjdź do menu). Czas sesji w pauzie stoi |
| E | wcześniejsze zakończenie (marker END) |
| R | reset do menu (markery 4 i 5) |
| M | wyciszenie |
| T | marker testowy (3 TEST) |

W menu i w pauzie: strzałki albo W/S przesuwają między pozycjami, ENTER wybiera, suwaki zmieniają się strzałkami ←/→ albo A/D. Pełna lista klawiszy jest w menu pod „Sterowanie”. „Wyjdź do menu” w pauzie daje marker 4 ABORT, „Rozpocznij ponownie” markery 4, 5 i nowy 1 START.

Uwaga do protokołu BIOPAC kursu: protokół przypisuje marker TEST do SPACJI. W tej wersji SPACJA to skok, a marker TEST jest pod T.

**VR:** wersja przeglądarkowa ma włączoną obsługę WebXR w silniku (w VR samouczek nie porusza kamerą), ale nie ma jeszcze przycisku wejścia w tryb VR ani sterowania kontrolerami. Tryb VR (OpenXR) ma zapewnić wersja w Vizardzie.

## Instalacja, wersja Vizarda i zależności
**Wersja przeglądarkowa (główna):**

```
cd experiences/students/daku720          # katalog projektu
python -m http.server 8765 --bind 127.0.0.1   # lokalny serwer plików na porcie 8765, tylko z tego komputera
```

Potem w przeglądarce: http://127.0.0.1:8765/web/index.html. Strona potrzebuje internetu (three.js i kroje pisma z CDN) oraz karty graficznej z WebGL. Testowano w Chromium i Firefoksie. Firefox może zablokować automatyczne odtwarzanie dźwięku: wtedy pojawia się ekran „Kliknij, żeby wejść”.

Flagi w adresie (łączone myślnikiem, np. `#debug-test`): `#test` (czas 10x szybciej), `#debug` (log w konsoli, nakładka i polecenia `gra.stan()`, `gra.markery()`).

**Vizard:** WorldViz Vizard 8.3.1 na Windows, otwarcie `main.py` i F5. `main.py` to port wersji przeglądarkowej: te same modele GLB z `assets/wyspa/`, ta sama oś czasu, markery i klawisze. Interfejs na monitorze jest rysowany w pikselach (`viz.ORTHO`) z tekstur w `assets/wyspa/vizard/ui`, dźwięki grają z plików WAV w `assets/wyspa/vizard/` (Vizard nie odtwarza OGG). Oba zestawy tworzy `narzedzia/generuj_zasoby_vizard.py` (Python 3 z numpy, na Macu także `afconvert`). Kroje z wersji przeglądarkowej (Google Fonts, OFL 1.1) leżą w `assets/fonty/`; gdyby któregoś brakowało, Vizard bierze najbliższy krój Windows (Bahnschrift, Georgia, Segoe Script, Segoe Print). Głośność i czułość myszy zapisują się w `ustawienia_vizard.json` obok `main.py`.

BIOPAC nie jest wymagany. W przeglądarce markery trafiają do konsoli i do dziennika markerów (przycisk „Kopiuj dziennik” w panelu kopiuje tabelę: czas, czas od startu, kod, nazwa).

## Hipoteza dotycząca EDA i HRV
Plan, bez wyników. Pomiary nie zostały wykonane.

- Moment odkrycia (markery 61-64 REVEAL_n), gdy spod piasku wyłania się całość, może wywołać krótką reakcję orientacyjną: przejściowy wzrost przewodnictwa skóry (SCR) w ciągu kilku sekund od markera.
- Zobaczenie ukrytego szczegółu (71-74 SECRET_n) może dać mniejszą, podobną reakcję.
- W refleksji i zakończeniu (od 16 REFLECTION do 2 END) SCL może być niższe, a RMSSD wyższe niż w czasie kopania.
- Porównanie z pięciominutowym pomiarem bazowym według [protokołu BIOPAC](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/pl/protokol_biopac.md). Zmiany HRV lub EDA nie dowodzą poprawy dobrostanu. Ruch (kopanie myszą, chodzenie) może zakłócać zapis EDA.

## Testy i sprzęt
Stanowisko: Linux (CachyOS), NVIDIA GeForce RTX, Chromium (Playwright) i Firefox, grudzień 2026.

- Desktop, przeglądarka: kopanie, podniesienie, otwarcie wieka skrzyni, dziennik, odłożenie: ZALICZONO (test ręczny, 2026-12-15, skrzynia była wtedy znaleziskiem)
- Czwarte znalezisko (godło): odkopanie, podniesienie, „Znalezisko 1 / 4”, dziennik ze szkicem: ZALICZONO (Playwright, 2026-12-16)
- Waza i „Stańczyk”: kopiec, odkopanie, podniesienie, obraz przodem w dłoni, dziennik z odbitką lub szkicem: ZALICZONO (Playwright, 2026-12-16)
- Pauza pod ESC: otwarcie, czas sesji stoi, Sterowanie i powrót, wznowienie, wyjście do menu: ZALICZONO (Playwright, 2026-12-16; prawdziwe ESC przy przechwyconej myszy NIE TESTOWANO, Playwright nie przechwytuje kursora)
- Pełna sesja od START do END z kolejnością markerów: NIE TESTOWANO
- Przerwanie (ESC, R) i ponowny start z menu: NIE TESTOWANO po ostatnich zmianach
- Czysty klon na innym komputerze: NIE TESTOWANO
- Vizard (`main.py`, port wersji przeglądarkowej z 18.12.2026): NIE TESTOWANO w Vizardzie; przebieg tytuł, menu, samouczek, kopanie, dziennik, pauza, koniec, napisy i Sterowanie przeszedł test na atrapie Vizarda na Macu
- VR: NIE TESTOWANO (brak gogli, brak wejścia VR w wersji przeglądarkowej)
- BIOPAC: NIE TESTOWANO

## Plan poprawek przed zajęciami 4
- `main.py` w Vizardzie 8.3.1: wyspa, te same modele, oś czasu i markery, wybór Desktop / VR (OpenXR); test na Windowsie.
- Pełna sesja w przeglądarce z zapisem markerów, przerwanie i restart.
- VR: teleport zamiast chodzenia, dziennik jako panel 3D, wyciemnienie zamiast przelotu kamery.
- Rozstrzygnięcie licencji czterech plików audio (zob. [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md)); w razie wątpliwości wymiana na nagrania CC0, które już są w repozytorium.

## Bezpieczeństwo i ograniczenia
- Samouczek (ok. 14 s) prowadzi kamerę po wyspie na monitorze. W VR ten przelot jest pomijany: kamera od razu staje w miejscu startu. Poza samouczkiem kamerą steruje tylko uczestnik.
- Brak migotania i nagłych bodźców. Moment odkrycia ma łagodny dźwięk i poświatę trwającą ok. 3 s.
- Brak punktów, przegranej i presji czasu. Wystarczy odkopać dowolną liczbę znalezisk; po 235 s sesja sama przechodzi do refleksji.
- Pytanie refleksyjne dotyczy tego, co uczestnik zobaczył, a nie jego przeżyć. Nie wymaga odpowiedzi na głos ani zapisu.
- Przerwanie w każdej chwili: ESC otwiera pauzę (z niej „Wyjdź do menu”), R wraca od razu do menu; scena i znaleziska wracają do stanu początkowego.
- Tekst tylko po polsku. Wersja przeglądarkowa wymaga internetu (CDN). Obraz na płótnie ramy jest przycięty do środka, bo rama jest pionowa.
- Prototyp nie zapisuje danych uczestników. Ustawienie głośności zostaje w `localStorage` przeglądarki.

## Zasoby i autorstwo
Zobacz [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md).

## Licencja
GPL-3.0 dla kodu źródłowego, z zastrzeżeniem sprawdzenia zgodności z licencją środowiska wykonawczego.

Prototyp badawczy, nie zwalidowana interwencja kliniczna.
