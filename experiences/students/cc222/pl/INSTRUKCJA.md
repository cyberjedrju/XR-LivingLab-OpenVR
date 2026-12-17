[Wersja angielska](../en/README.md)

# Lot uwagi

## Autorstwo i cytowanie
- Autorzy: cc222
- Rok powstania: 2026
- Tytuł projektu: Lot uwagi
- Adres oryginalnego projektu: https://github.com/cc222/XR-LivingLab-OpenVR/tree/feature/newExperimetS35865/experiences/students/cc222
- Licencja kodu: GPL-3.0
- Preferowany sposób cytowania: cc222 (2026). *Lot uwagi* [Doświadczenie VR, wersja robocza 0.3]. XR Living Lab, IP PAN. URL.
- Informacja o wkładzie własnym i wykorzystanych wcześniejszych pracach: kod oparty na przykładzie [„Liście na strumieniu” – alfa 0.1](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/examples/leaves_on_stream) (XR Living Lab IP PAN, GPL-3.0); z przykładu pochodzą wybór trybu wyświetlania, obsługa kontrolera i proste bryły. Wkład własny: nieskończony, strumieniowany teren z szumu Perlina, losowany przy każdym uruchomieniu, system klimatu i biomów, styl low-poly, roślinność, miasta z wieżowcami, wsie, mosty, wyspy w chmurach, szybowiec sterowany wzrokiem, łagodne omijanie przeszkód, winieta komfortu, szklany kokpit, komunikaty i koncepcja.

Autorzy zachowują prawa autorskie do własnego wkładu. Zobacz [zasady współpracy i autorstwa](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/pl/ZASADY_WSPOLPRACY.md).

## Koncepcja
Uczestnik siedzi w szklanym kokpicie szybowca nad krainą, która nie ma końca i przy każdym uruchomieniu jest inna. Szybowiec leci tam, gdzie uczestnik patrzy. SPACJA lub spust włącza lot, a kolejne naciśnięcie łagodnie zatrzymuje szybowiec w powietrzu. Pod spodem przesuwają się kolejne krajobrazy: łąki z szachownicą pól, las jesienny, kwitnący sad, tajga, śnieżna tundra, sawanna z akacjami, pustynia z wydmami, ostańcami i palmami przy wodzie, ośnieżone góry oraz morze z wyspami. Rzeki wiją się przez ląd, nad nimi stoją mosty łukowe i wiszące, a w dolinach rosną wsie i miasta z wieżowcami. Gdzieniegdzie w powietrzu unoszą się wyspy z drzewami.

> Wersja 0.3 świadomie odchodzi od części wymagań zajęć. Nie ma kotwicy ani obrazów: sztuką jest sam krajobraz. Projekt jest eksperymentem.

## Cel i mechanizm psychologiczny
- **Cel:** spokojne, uważne oglądanie i elastyczne kierowanie uwagą.
- **Mechanizm:** ćwiczenie inspirowane „Blisko–daleko” (katalog ćwiczeń CBT i MBCT, nr 3). Komunikaty prowadzą uwagę kolejno ku temu, co tuż pod szybowcem, ku średniej odległości, ku horyzontowi i w końcu ku całemu krajobrazowi. Przy wlocie w nowy biom pojawia się krótka zachęta: „zauważ jej kolory i kształty”. Nie ma punktów, celów ani możliwości porażki.

## Źródła naukowe
- Segal, Z. V., Williams, J. M. G., Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression*, 2nd ed. Guilford Press.
- LaViola, J. J. (2000). A discussion of cybersickness in virtual environments. *ACM SIGCHI Bulletin*, 32(1), 47–56.
- Fernandes, A. S., Feiner, S. K. (2016). Combating VR sickness through subtle dynamic field-of-view modification. *IEEE Symposium on 3D User Interfaces*, 201–210.
- Perlin, K. (1985). An image synthesizer. *ACM SIGGRAPH Computer Graphics*, 19(3), 287–296.
- Katalog ćwiczeń psychologicznych CBT i MBCT, XR Living Lab IP PAN (ćwiczenie nr 3).

## Element artystyczny i jego funkcja
Sztuką jest sam generowany krajobraz, utrzymany w spójnej estetyce **low-poly**. Każda ścianka terenu ma własny płaski kolor z wypalonym światłem słońca, przez co kraina wygląda jak ilustracja złożona z barwnych faset. Paleta jest pastelowa i malarska. Kolory biomów płynnie przechodzą w siebie, a niebo ma gradient od bladego horyzontu do błękitnego zenitu.

Jak to działa:
- **Teren:** wysokości liczone są z wielooktawowego szumu Perlina (fBm). Góry powstają z szumu „grzbietowego”, a wydmy z wydłużonego szumu. Rzeki to doliny wzdłuż linii zerowych osobnego pola szumu. Morze i wyspy wynikają z mapy „kontynentalności”.
- **Biomy:** wynikają z wolnozmiennych map temperatury, wilgotności, górzystości i wariantu (sad lub las jesienny). Mapy są liczone rzadziej (co 64 m) i interpolowane.
- **Roślinność i zabudowa:** każdy biom ma własne drzewa (świerki, ośnieżone świerki, drzewa liściaste, jesienne, kwitnące, akacje, kaktusy, palmy) i własny styl domów (kolorowe z czerwonymi dachami, drewniane ze śniegiem na dachu, gliniane z płaskimi dachami).
- **Nieskończoność:** wokół szybowca utrzymywany jest pierścień fragmentów 256 × 256 m o promieniu około 1,6 km. Nowe fragmenty powstają po kawałku w każdej klatce (budżet 4 ms), dalekie są usuwane.
- **Inny świat przy każdym uruchomieniu:** ziarno szumu (`SEED`) jest losowane przy starcie i wypisywane w konsoli. Start zawsze wypada nad łąką. Aby powtórzyć ten sam świat (np. w badaniu z BIOPAC), wpisz to ziarno w `FIXED_SEED` w `main.py`.

## Procedura i czas trwania
Roboczy 5-minutowy zegar z komunikatami na półprzezroczystej tablicy:
1. Ekran startowy, ENTER lub A.
2. SPACJA lub spust: lot. Kolejne naciśnięcie: zawis. Stan „LOT” lub „ZAWIS” jest widoczny na tablicy, a w lewym górnym rogu tablicy widać nazwę krainy.
3. Kolejne wskazówki: blisko, średnio, daleko, całość, łagodny powrót uwagi.
4. Zakończenie: szybowiec się zatrzymuje, komunikat o kontakcie z otoczeniem.

## Sterowanie w trybie desktop i VR
| Desktop | Kontroler Quest | Działanie |
|---|---|---|
| ENTER | A | Rozpoczęcie |
| SPACJA | Prawy spust | Włączenie lotu w kierunku spojrzenia; kolejne naciśnięcie to łagodne zatrzymanie (zawis) |
| P | B | Pauza i wznowienie |
| R | — | Reset sesji i powrót na start (ten sam świat) |
| H | — | Przełączenie napisów |
| V | — | Winieta komfortu (domyślnie włączona w VR) |
| Klik w okno, potem ruch myszą (prawy przycisk lub TAB oddaje kursor); strzałki; HOME | Śledzenie głowy | Rozglądanie, widok na wprost |
| ESC | — | Wyjście |

Wznoszenie i opadanie: spojrzenie wyraźnie w górę lub w dół. Lekkie zerknięcie na tablicę nie zmienia wysokości.

## Instalacja, wersja Vizarda i zależności
Vizard 8.3.1, Windows. Otwórz `main.py`, naciśnij F5 i wybierz Desktop lub VR (OpenXR). Brak zewnętrznych modeli, tekstur i bibliotek. Budowa krainy startowej trwa około 3 s. Zasięg widoku i zasięg drzew ustawiają `VIEW_CHUNKS` i `DETAIL_CHUNKS`.

## Hipoteza dotycząca EDA i HRV
Robocza: w trakcie oglądania oczekujemy stabilizacji lub spadku EDA oraz wzrostu HRV względem fazy startowej. Ruch w VR może sam podnosić pobudzenie, dlatego warto porównać okresy lotu i zawisu. W badaniu warto użyć stałego ziarna (`FIXED_SEED`), aby wszyscy uczestnicy widzieli ten sam świat.

## Testy i sprzęt
- Desktop: uruchomiono w Vizardzie 8.3.1 automatycznymi skryptami.
  - Objazd wszystkich dziewięciu biomów, miasta i mostu: bez błędów.
  - Doczytywanie terenu przy przelocie 40 m/s (4 razy szybciej niż szybowiec) przez 40 s: średnio 7 ms na klatkę, 99% klatek poniżej 10 ms, pojedyncze przycięcia do około 40 ms przy wlocie w nowy pas terenu.
  - Dwa kolejne uruchomienia dały różne światy (różne ziarna), za każdym razem ze startem nad łąką.
  - Ręczny test sterowania myszą i klawiaturą: do zrobienia.
- VR: NIE TESTOWANO
- BIOPAC: NIE TESTOWANO

## Bezpieczeństwo i ograniczenia
- **Ruch tylko na polecenie uczestnika:** szybowiec rusza i zatrzymuje się wyłącznie po naciśnięciu SPACJI lub spustu, łagodnie przyspieszając i hamując. Pauza, koniec sesji i powrót do bezpiecznego miejsca zawsze wyłączają lot. Obraz nigdy nie obraca się bez ruchu głowy, bo obraca się tylko model szybowca.
- **Ograniczenie choroby symulatorowej:** niska prędkość (9 m/s), ograniczone tempo skrętu i kąt wznoszenia, nieruchoma rama kokpitu ze skrzydłami, winieta zawężająca pole widzenia przy ruchu. W VR zalecana pozycja siedząca.
- **Brak rozbić:** przed terenem, budynkiem lub mostem szybowiec zwalnia i łagodnie się wznosi. Gdyby mimo to doszło do zderzenia, obraz łagodnie się wygasza, a uczestnik wraca do ostatniego bezpiecznego miejsca.
- Pauza i przerwanie w każdej chwili. Brak dźwięku i nagłych bodźców. Brak zapisu danych uczestnika.
- Osoby z lękiem wysokości lub skłonnością do choroby lokomocyjnej powinny zrezygnować albo korzystać z wersji desktop.
- Odstępstwa od wymagań zajęć: brak dzieła sztuki jako osobnego obiektu (sztuką jest krajobraz) i ruch kamery na żądanie uczestnika.

## Zasoby i autorstwo
Zobacz [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md).

## Licencja
GPL-3.0 dla kodu źródłowego, z zastrzeżeniem sprawdzenia zgodności z licencją środowiska wykonawczego.

Prototyp badawczy, nie zwalidowana interwencja kliniczna.
