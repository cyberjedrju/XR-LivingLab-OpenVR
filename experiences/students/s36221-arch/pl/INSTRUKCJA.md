[Wersja angielska](../en/README.md)

# Vaporwave Drive (tytuł roboczy)

> **Stan: wersja robocza 0.3 (zajęcia 1–2).** Retro jazda w stylu gier arcade z lat 80. Gracz sam dodaje gazu, hamuje i kręci kierownicą na łagodnych zakrętach. Mechanizm psychologiczny jest jeszcze do ustalenia: to będzie własny pomysł autora, dodany w kolejnych wersjach. Pełną pięciominutową sekwencję przygotuję na zajęcia 3.

## Autorstwo i cytowanie
- Autor: s36221-arch (pseudonim)
- Rok powstania: 2026
- Tytuł projektu: Vaporwave Drive (tytuł roboczy)
- Adres oryginalnego projektu: https://github.com/s36221-arch/XR-LivingLab-OpenVR/tree/vaporwave-drive/experiences/students/s36221-arch
- Licencja kodu: GPL-3.0
- Preferowany sposób cytowania: s36221-arch (2026). *Vaporwave Drive* [Doświadczenie VR, wersja robocza 0.3]. XR Living Lab, IP PAN. https://github.com/s36221-arch/XR-LivingLab-OpenVR/tree/vaporwave-drive/experiences/students/s36221-arch
- Wkład własny i wcześniejsze prace:
  - Koncepcja doświadczenia jest własna.
  - Szkielet `main.py` pochodzi z [szablonu XR Living Lab](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/template): wybór trybu wyświetlania, obsługa przycisków kontrolera i stopka BIOPAC. Zmiany w nim opisałem w sekcji „Sterowanie”.
  - Dwa fragmenty kodu technicznego pochodzą z przykładów kursu:
    - funkcja `mesh()` (budowa siatki z trójkątów) z przykładu [„Liście na strumieniu”](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/examples/leaves_on_stream);
    - obrót wektora kwaternionem i odczyt kontrolerów z przykładu [„Portal sztuki”](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/examples/art_portal).
  - Własny wkład: scena vaporwave, kokpit, droga z zakrętami, model jazdy, kierownica chwytana w VR, dopasowanie fotela i teksty.

Autorzy zachowują prawa autorskie do własnego wkładu. Zobacz [zasady współpracy i autorstwa](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/pl/ZASADY_WSPOLPRACY.md).

## Cel i mechanizm psychologiczny
Cel - przećwiczenie świadomego przejścia z pobudzenia do uspokojenia. Osoba widzi i czuje stres, emocje. 
Pozwala im samemu opaść. 

Mechanizm - Najpierw przez minutę osoba prowadzi samochód w dynamicznej jeździe, dużo świateł neonów i szybka muzyka.
Potem auto przechodzi w tryb self-drive, świat zwalnia i przechodzi w wolniejszy spokojniejszy tryb. Przez 3 minuty wykonuje ćwiczenia oddechowe. 

## Źródła naukowe
- Keshavarz, B., Riecke, B. E., Hettinger, L. J., Campos, J. L. (2015). Vection and visually induced motion sickness: how are they related? *Frontiers in Psychology, 6*, 472. Złudzenie ruchu i komfort.

Źródło psychologiczne dla mechanizmu dodam po jego wyborze.

## Element artystyczny i jego funkcja
Scena łączy estetykę vaporwave z formą retro gry arcade. Wszystko powstaje proceduralnie w kodzie:
- neonowa siatka podłoża i czteropasmowa droga z zakrętami;
- ogromne słońce w poziome pasy (od magenty do brzoskwini);
- siatkowe góry i sylwetka miasta ze świecącymi oknami;
- fioletowe palmy i gwiaździste niebo.

Słońce, niebo i miasto stoją w miejscu, nawet gdy droga skręca. Dzięki temu są stałym punktem odniesienia. Rolę sztuki w ćwiczeniu opiszę razem z mechanizmem.

Referencją była grafika w stylu vaporwave od autora (moodboard). Obraz **nie jest częścią repozytorium**. Scenę odtworzyłem w kodzie, a z obrazu przejąłem tylko paletę kolorów. Kokpit i maska są ogólne, bez cech konkretnej marki auta. Projekt nawiązuje do gatunku gier, ale nie kopiuje żadnej konkretnej gry, jej grafiki, muzyki ani tras.

## Procedura i czas trwania
| Etap | Czas | Co się dzieje |
|---|---|---|
| Ekran powitalny | poza czasem | Auto stoi. Na tablicy za maską jest wyjaśnienie sterowania. W VR fotel dopasowuje się do pozycji głowy. |
| Start | 0 s | ENTER lub A, marker START. Wyjaśnienie zostaje jeszcze 8 s, a potem tablica płynnie chowa się za maskę. |
| Jazda | 0–300 s | Swobodna jazda bez HUD-u. Pierwsze 150 m to prosta, potem łagodne zakręty przedzielone prostymi. |
| Koniec | 300 s albo E/B | Marker END. Auto samo łagodnie hamuje, a tablica wraca z komunikatem: „Koniec przejażdżki… R – od nowa, ESC – wyjście”. |

Podział na fazy (np. orientacja, ćwiczenie, zakończenie) i ewentualne kody markerów dla zdarzeń dopracuję na zajęcia 3, razem z mechanizmem.

## Sterowanie w trybie desktop i VR
| Klawiatura | Kontroler Quest | Działanie |
|---|---|---|
| ENTER | A | Start sesji (marker START) |
| Strzałka w górę | Prawy spust lub gałka do przodu | Gaz (płynnie, maks. ok. 72 km/h) |
| Strzałka w dół | Lewy spust lub gałka do tyłu | Hamulec |
| Strzałki w lewo i w prawo | Chwyt kierownicy przyciskiem grip (jedna lub dwie dłonie) albo gałka w bok | Skręt |
| SPACJA | — | Marker testowy TEST (operator) |
| E | B | Zakończenie (marker END), auto łagodnie hamuje |
| R | — | Przerwanie i reset do stanu początkowego (ABORT + RESET) |
| H | — | Ukrycie lub pokazanie tablicy (operator) |
| HOME | — | Desktop: przywrócenie widoku. VR: ponowne dopasowanie fotela (tylko na postoju). |
| ESC | — | Bezpieczne wyjście (ABORT) |

Do prowadzenia wystarczy jeden kontroler: prawa ręka trzyma kierownicę przyciskiem grip, spust daje gaz, a gałka do tyłu hamuje. W VR położenie dłoni pokazują małe kulki: cyjanowa to wolna dłoń, różowa to dłoń trzymająca kierownicę.

**Odstępstwa od szablonu:**
- Strzałki na desktopie sterują autem zamiast obracać widok. Widok na monitorze jest stały, do przodu.
- Prawy spust to gaz, więc marker TEST jest tylko pod SPACJĄ.
- HOME w VR dopasowuje fotel.

## Instalacja, wersja Vizarda i zależności
1. WorldViz Vizard 8.3.1 na Windows. Nie są potrzebne żadne pakiety z pip, modele, tekstury ani dźwięki.
2. Otwórz `main.py` w Vizardzie i naciśnij F5. Wybierz „Desktop / Monitor” albo „VR / Gogle (OpenXR)”.
3. VR: Meta Quest 2 lub 3 przez Quest Link albo Air Link, z Meta Horizon Link jako aktywnym środowiskiem OpenXR. Gdy OpenXR jest niedostępny, skrypt wypisze komunikat i przejdzie w tryb desktop.
4. Graj na siedząco, patrząc przed siebie. Fotel i kierownica ustawiają się względem głowy przy starcie skryptu, przy starcie sesji i po HOME na postoju.
5. Licencja Free kończy skrypt po 5 minutach od uruchomienia (F5). Pełne 300 s sesji trzeba więc testować na licencji pełnej lub Lite. Do krótkich testów można lokalnie zmniejszyć `SESSION_SECONDS`, ale w repozytorium musi zostać 300.

Parametry jazdy znajdziesz na górze `main.py`: `MAX_SPEED`, `ACCEL`, `BRAKE`, `CURVE_MAX`, `STEER_LATERAL`, `TEXT_SECONDS`. Można je dopasować po testach komfortu.

## Hipoteza dotycząca EDA i HRV
Do ustalenia razem z mechanizmem. Wstępnie:
- EDA: wzrost przewodnictwa przy ruszaniu i na zakrętach, bo sterowanie angażuje, a ruch wywołuje złudzenie przemieszczania się.
- HRV (np. RMSSD): bez wyraźnej hipotezy kierunkowej. Jazda angażuje, więc nie zakładam relaksacji.
- Ograniczenie: złudzenie ruchu i ewentualny dyskomfort mogą same podnosić pobudzenie.

## Testy i sprzęt
- Wersja 0.1 (stała prędkość, bez sterowania): autor uruchomił ją 09.12.2026. Uwagi: auto ruszało za wolno, a napisy powinny znikać. Na tej podstawie powstała jazda sterowana przez gracza.
- Wersja 0.3:
  - Desktop: NIE TESTOWANO
  - VR: NIE TESTOWANO (planowane: Meta Quest 2 przez Link)
  - BIOPAC: NIE TESTOWANO (`MARKER_MODE = 'OFF'`)
- Kontrola automatyczna bez Vizarda (10.12.2026), ZALICZONO:
  - kompilacja interpreterem z Vizarda 8 (Python 3.13);
  - składnia zgodna z Pythonem 3.8;
  - symulacja na atrapach modułów `viz` i `openxr`, sprawdzone:
    - start, gaz, hamulec, toczenie i zakręty z utrzymaniem auta na drodze;
    - chowanie i powrót tablicy;
    - koniec po 300 s, reset, ESC;
    - w VR: dopasowanie fotela przy przesuniętej i obróconej głowie;
    - w VR: chwyt kierownicy jedną dłonią, spust jako gaz, gałka jako hamulec, A i B.

  Ta kontrola nie zastępuje testu w Vizardzie ani w goglach.

Do sprawdzenia w Vizardzie:
- czytelność polskich znaków na tablicy;
- płynność klatek w VR;
- zasięg i wygoda chwytania kierownicy;
- kierunek obrotu kierownicy względem ruchu dłoni;
- komfort jazdy na zakrętach i przy maksymalnej prędkości.

## Bezpieczeństwo i ograniczenia
- **Złudzenie ruchu (wekcja) jest tu silniejsze niż w spokojnych scenach**, bo auto przyspiesza, hamuje i jedzie po zakrętach. Ryzyko ograniczają:
  - **brak programowego obrotu i przesuwania widoku**: na zakrętach droga wygina się przed autem i płynie w stronę gracza, a w VR o kierunku patrzenia decyduje wyłącznie głowa;
  - nieruchome niebo, słońce, góry i miasto jako stałe odniesienie;
  - łagodne zakręty o promieniu co najmniej ok. 360 m, przedzielone prostymi;
  - prędkość i przyspieszenie zależą wyłącznie od gracza (przewidywalny ruch), z limitem ok. 72 km/h;
  - brak wstrząsów, drgań i przechyłów; wyjazd poza drogę tylko łagodnie spowalnia auto;
  - stały kokpit jako rama odniesienia;
  - tablica chowa się płynnie, bez błysków;
  - dopasowanie fotela tylko na postoju, nigdy w trakcie jazdy.

  W każdej chwili można zahamować, zamknąć oczy, zdjąć gogle lub nacisnąć ESC. Doświadczenie odbywa się na siedząco.
- Przy pierwszej próbie lepiej jechać wolniej. Osoby wrażliwe na chorobę lokomocyjną powinny zacząć od trybu desktop.
- Prototyp dydaktyczny, nie zwalidowana interwencja kliniczna. Nie zapisuje żadnych danych uczestnika.

## Zasoby i autorstwo
Zobacz [LICENCJE_ZASOBOW.md](LICENCJE_ZASOBOW.md).

## Licencja
GPL-3.0 dla kodu źródłowego, z zastrzeżeniem sprawdzenia zgodności z licencją środowiska wykonawczego.

Prototyp badawczy, nie zwalidowana interwencja kliniczna.
