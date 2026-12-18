[Wersja angielska](../en/README.md)

# Leśna galeria

## Autorstwo i cytowanie
- Autorzy: Jakub Bar (s35804)
- Rok powstania: 2026
- Tytuł projektu: Leśna galeria
- Adres oryginalnego projektu: https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/s35804
- Licencja kodu: GPL-3.0
- Preferowany sposób cytowania: Jakub Bar (2026). *Leśna galeria* [Doświadczenie VR, wersja alfa 0.1]. XR Living Lab, IP PAN. https://github.com/gpVRLABippas/XR-LivingLab-OpenVR
- Informacja o wkładzie własnym i wykorzystanych wcześniejszych pracach: projekt powstał na podstawie przykładu [Liście na strumieniu – alfa 0.1](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/examples/leaves_on_stream) (XR Living Lab, IP PAN): scena proceduralna, strumień, liście, schemat uruchomienia Desktop/VR, tablica z komunikatami i obsługa kontrolera pochodzą z tego przykładu. Wkład własny (wersja alfa 0.1): chodzenie klawiszami W/A/S/D, polana na lewym brzegu strumienia (gęstszy las z wolnym miejscem i jaśniejszą trawą), granice obszaru chodzenia oraz nowe miejsce startu na brzegu; koncepcja doświadczenia.

Autorzy zachowują prawa autorskie do własnego wkładu. Zobacz [zasady współpracy i autorstwa](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/pl/ZASADY_WSPOLPRACY.md).

## Koncepcja
Uczestnik znajduje się w spokojnym lesie, na brzegu strumienia. Na leśnej polanie stoi niewielka wystawa obrazów przedstawiających przyrodę. Uczestnik w swoim tempie podchodzi do kolejnych obrazów i przy każdym spędza około minuty na uważnym oglądaniu, prowadzony krótkimi wskazówkami. Strumień, szum lasu i śpiew ptaków tworzą tło sprzyjające odprężeniu. Drugi brzeg strumienia jest tylko widokiem – obszar chodzenia ograniczono do polany, żeby przestrzeń była mała, czytelna i bezpieczna.

- Środowisko: własne, nawiązujące do propozycji nr 4 „Wystawa na leśnej polanie” z [katalogu pomysłów](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/pl/pomysly_na_srodowiska.md).
- Ćwiczenie: nr 1 **„Jedna minuta z dziełem”** z [katalogu CBT i MBCT](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/pl/katalog_cwiczen_psychologicznych.md).

## Cel i mechanizm psychologiczny
**Cel:** obniżenie napięcia i stresu oraz trening uważnej, nieoceniającej uwagi.

**Mechanizm (inspiracja MBCT):**
1. *Uważna obserwacja.* Uczestnik ogląda dzieło, zauważając szczegóły: kolor, linię, kształt.
2. *Zauważanie ocen bez podążania za nimi.* Wskazówki przypominają, że nie trzeba oceniać ani nazywać tego, co się widzi; automatyczne oceny można zauważyć i odpuścić (decentracja).
3. *Łagodny powrót uwagi.* Gdy uwaga odpłynie, uczestnik bez krytyki wraca do obrazu.
4. *Środowisko regenerujące.* Naturalne otoczenie (las, woda, dźwięki przyrody) wspiera odpoczynek uwagi i redukcję stresu.

## Źródła naukowe
- Segal, Z. V., Williams, J. M. G., Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press.
- Kaplan, S. (1995). The restorative benefits of nature: Toward an integrative framework. *Journal of Environmental Psychology, 15*(3), 169–182.
- Ulrich, R. S., Simons, R. F., Losito, B. D., Fiorito, E., Miles, M. A., Zelson, M. (1991). Stress recovery during exposure to natural and urban environments. *Journal of Environmental Psychology, 11*(3), 201–230.
- Mastandrea, S., Maricchiolo, F., Carrus, G., Giovannelli, I., Giuliani, V., Berardi, D. (2019). Visits to figurative art museums may lower blood pressure and stress. *Arts & Health, 11*(2), 123–132.

## Element artystyczny i jego funkcja
Obrazy są **materiałem ćwiczenia, a nie tłem**:
- **Obiekt uważnej uwagi.** Każdy obraz jest „kotwicą”, na której uczestnik skupia wzrok i do której wraca, gdy uwaga odpłynie.
- **Ćwiczenie nieoceniania.** Wskazówki zachęcają do zauważania szczegółów bez oceniania dzieła.
- **Spójność z otoczeniem.** Obrazy przedstawiają przyrodę i przedłużają spokojny nastrój lasu.
- **Zakończenie.** Na końcu uczestnik odpowiada sobie na pytanie, jaki szczegół zapamiętał.

Obrazy zostaną dodane na zajęciach 2. Będą to wyłącznie legalne materiały: dzieła w domenie publicznej lub własne prace na licencji CC BY-SA 4.0, wpisane do rejestru zasobów.

## Procedura i czas trwania
Docelowo ok. 5 minut. Planowany przebieg (do realizacji na zajęciach 3):

| Czas | Etap |
|---|---|
| 0–30 s | Orientacja: polana, strumień, dźwięki lasu, swobodny oddech |
| 30–60 s | Spokojne podejście do pierwszego obrazu |
| 60–240 s | Trzy obrazy, przy każdym ok. 1 minuty uważnego oglądania ze wskazówkami |
| 240–300 s | Refleksja: jaki szczegół zapamiętasz; powrót do pokoju |

**Stan obecny (alfa 0.1):** działa scena lasu ze strumieniem, polana, chodzenie i granice. Tablica wyświetla jeszcze komunikaty ćwiczenia „Liście na strumieniu” z przykładu bazowego.

## Sterowanie w trybie desktop i VR
| Desktop | Kontroler Quest | Działanie |
|---|---|---|
| ENTER | A | Rozpoczęcie sesji |
| W / S | — | Chodzenie do przodu / do tyłu |
| A / D | — | Krok w lewo / w prawo |
| Strzałki | Śledzenie głowy | Rozglądanie się |
| HOME | — | Powrót na start |
| SPACJA | Prawy spust | Wypuszczenie liścia (z przykładu bazowego) |
| P | B | Pauza i wznowienie |
| R | — | Reset sesji |
| H | — | Przełączenie napisów |
| ESC | — | Wyjście |

## Instalacja, wersja Vizarda i zależności
WorldViz Vizard 8 na Windows. Otwórz `main.py` w Vizardzie, naciśnij F5 i wybierz tryb Desktop lub VR (OpenXR). Brak zewnętrznych modeli, tekstur, dźwięków i bibliotek.

## Hipoteza dotycząca EDA i HRV
Podczas uważnego oglądania obrazów oczekujemy spadku przewodnictwa skóry (EDA) i wzrostu zmienności rytmu serca (HRV) w porównaniu z pomiarem spoczynkowym przed sesją. Hipoteza robocza, niezweryfikowana.

## Testy i sprzęt
- Desktop: TESTOWANO (2026-12-11, Windows, Vizard 8) – uruchomienie, chodzenie, granice, start, HOME.
- VR: NIE TESTOWANO
- BIOPAC: NIE TESTOWANO (nie zintegrowano)

## Bezpieczeństwo i ograniczenia
- Brak wymuszonego ruchu kamery: uczestnik porusza się sam, w spokojnym tempie (1,2 m/s), w ograniczonym obszarze.
- Sesję można w każdej chwili przerwać (P – pauza, ESC – wyjście).
- Aplikacja nie zapisuje żadnych danych uczestnika.
- Znane ograniczenia alfy 0.1: brak obrazów i dźwięku; tablica z komunikatami stoi nad strumieniem i pokazuje teksty z przykładu bazowego; w goglach pozycja startowa nie została jeszcze przeniesiona na brzeg (chodzenie z klawiatury działa tylko w trybie desktop).

## Zasoby i autorstwo
Zobacz [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md).

## Licencja
GPL-3.0 dla kodu źródłowego, z zastrzeżeniem sprawdzenia zgodności z licencją środowiska wykonawczego.

Prototyp badawczy, nie zwalidowana interwencja kliniczna.
