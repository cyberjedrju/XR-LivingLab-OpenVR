# VR-SoundTherapy – projekt roboczy

**Autor:** Jan Klimowski (s30526)
**Platforma:** Vizard (Python), monitor lub gogle VR
**Status:** wersja robocza – działające środowisko artystyczne (wideo + muzyka + menu). Pełne pięciominutowe ćwiczenie psychologiczne będzie przedmiotem kolejnego zadania.

---

## 1. Koncepcja

Użytkownik siedzi lub leży i przez 6:30 ogląda abstrakcyjną, powolną wizualizację na dużym zakrzywionym ekranie, otoczony ciemną, spokojną przestrzenią. Muzyka (ambient, 48 BPM) i obraz są ze sobą zsynchronizowane: miękkie, świetliste formy przypominające tusz w głębokiej wodzie „oddychają” razem z dźwiękiem.

Sesja nie wymaga interakcji. Jedynym elementem sterowania jest menu ukryte za plecami użytkownika, wybierane wzrokiem.

## 2. Ćwiczenie psychologiczne

**Uważny, spowolniony oddech prowadzony przez obraz i dźwięk** (w duchu ćwiczeń uważności MBCT).

Przed startem użytkownik widzi krótki panel z opisem sesji, jej celem (wyciszenie, uspokojenie), sugestią oddechu, sterowaniem i ostrzeżeniem. W trakcie sesji nie ma już tekstu. Rytm oddechu podpowiada cykl audiowizualny: co 10 s formy powoli się rozszerzają (chłodniejsze barwy, szersza przestrzeń dźwięku), a potem skupiają (cieplejsze barwy, pełniejszy bas). Daje to ok. 6 oddechów na minutę.

## 3. Cel psychologiczny

Pomoc w wyciszeniu i zejściu z napięcia: spokojniejszy, wolniejszy oddech, skupienie uwagi na „tu i teraz”, odcięcie od bodźców zewnętrznych.

Projekt **wspiera relaksację**. Nie jest narzędziem terapeutycznym i nie leczy żadnych zaburzeń.

## 4. Mechanizm działania

- **Wolny oddech (~6/min, ok. 0,1 Hz).** Dobrze udokumentowane: oddychanie w tym tempie zwiększa zmienność rytmu serca (HRV) i wiąże się z subiektywnym spadkiem napięcia.
- **Synchronia obrazu i dźwięku.** Jeden spójny rytm ułatwia podążanie za nim bez wysiłku i skupia uwagę, co wspiera stan uważności.
- **Immersja VR.** Zakrzywiony ekran i ciemne otoczenie zasłaniają bodźce z otoczenia. Badania nad VR w relaksacji pokazują krótkoterminowy spadek stresu, ale efekt zależy od treści i osoby.
- **Struktura sesji.** Wejście (grounding), pogłębienie, plateau, łagodne wyjście, czyli stopniowe przejście zamiast nagłego początku i końca.

Elementy o słabszych dowodach (np. „synchronizacja fal mózgowych” przez rytm) **nie są** podstawą projektu.

## 5. Rola sztuki

Sztuka jest tu głównym nośnikiem ćwiczenia, a nie dekoracją:
- **Muzyka:** kompozycja własna (FL Studio), ambient w tonacji D (pentatonika), 48 BPM, cykl 10 s dopasowany do tempa oddechu, miękkie „swelle” co 2,5 s zamiast perkusji.
- **Obraz:** abstrakcyjne, półprzezroczyste formy w pastelach na tle głębokiego indygo (#0A0E1A). Niski kontrast, brak ostrych krawędzi i błysków.
- Obraz i dźwięk zaprojektowane razem: każda zmiana w muzyce (wejście basu w 0:40, sekcje kameralne, plateau 4:00–6:00, wyciszenie po 6:00) ma swój odpowiednik wizualny.

### Przebieg sesji (6:30)

| Czas | Faza | Co się dzieje |
|---|---|---|
| 0:00–0:40 | Grounding | ciche wejście, drone na D, jedna mała forma w ciemności |
| 0:40–1:20 | Settling | wchodzi bas, pojawia się główna forma, rusza cykl oddechu |
| 1:20–4:00 | Pogłębienie | na zmianę sekcje kameralne i otwarte, subtelna zmiana harmonii |
| 4:00–6:00 | Plateau | najpełniejsza, stabilna część |
| 6:00–6:30 | Wyjście | muzyka wygasa, obraz rozjaśnia się łagodnie, powrót do „tu i teraz” |

## 6. Struktura plików

```
ProjektVR-terapia/
├── main.py              # skrypt Vizarda
├── README.md            # ta dokumentacja
├── video/sfera360.wmv   # wideo 1280x720, WMV, bez dźwięku (~84 MB)
└── audio/muzyka.wav     # muzyka, WAV 48 kHz / 16 bit (~75 MB)
```

Formaty WMV i WAV wybrane, bo Vizard na Windowsie odtwarza je bez dodatkowych kodeków (MP4 i OGG nie działały). Oryginały (WAV 48 kHz/24 bit i wideo w pełnej jakości) przekraczają limit 100 MB GitHuba, dlatego są w `.gitignore` i zostają lokalnie. Wszystkie ścieżki w kodzie są względne.

## 7. Uruchomienie i sterowanie

1. Otwórz `main.py` w Vizardzie i uruchom z tego folderu. Jeśli działa SteamVR z goglami, skrypt sam je wykryje (moduł `openvr`); w przeciwnym razie uruchomi się w trybie monitora.
2. Przed sesją pojawia się panel z instrukcją. **Start sesji:** patrz ok. 1,5 s na przycisk *Rozpocznij* albo naciśnij Spację.

**Menu za plecami:** odwróć się o 180°. Przyciski: **Start, Pauza, Restart, Exit**. Wybór wzrokiem: patrz na przycisk ok. 1,5 s (napełnia się pasek). Celownik pojawia się tylko przy patrzeniu do tyłu.

**Klawiatura:** Spacja = start/pauza, R = restart, C = wyśrodkuj obraz przed sobą, Esc = wyjście.

**Rozglądanie się:** w goglach pełny obrót głowy (na boki, w górę i w dół). Na monitorze myszą, również w pionie (do ±85°).

Wideo jest wyświetlane na zakrzywionym ekranie (90° × ok. 51°, promień 20 m) przed użytkownikiem. Ekran podąża za pozycją głowy, ale nie za jej obrotem.

## 8. Bezpieczeństwo i komfort

- Brak migotania i błysków (w muzyce brak modulacji w zakresie 3–30 Hz; obraz bez nagłych zmian jasności) – ważne przy padaczce fotogennej.
- Statyczna kamera, brak sztucznego ruchu – ograniczenie choroby symulatorowej.
- Muzyka z łagodnym wejściem i wyjściem (fade 4 s), bez nagłych transjentów; głośność umiarkowana.
- Wyjście z sesji w każdej chwili (menu *Exit* lub Esc, albo zdjęcie gogli).
- **Ostrzeżenie dla użytkownika:** nie zaleca się korzystania przy padaczce, zawrotach głowy, w ciąży lub przy poważnych zaburzeniach psychicznych bez konsultacji.

## 9. Legalność zasobów

- **Muzyka:** kompozycja własna autora, wykonana w FL Studio.
- **Wideo:** wygenerowane w gemini
- **Kod:** własny, oparty na API Vizarda.

## 10. Stan projektu i dalsze kroki

**Gotowe:** środowisko z wideo i muzyką, panel z instrukcją przed startem, menu za plecami (Start/Pauza/Restart/Exit), płynne wejście i wyjście dźwięku, obsługa gogli przez OpenVR (pełny obrót głowy), ekran odsunięty dalej (20 m, 90°).

**Do zrobienia:**
- test w goglach VR,
- pełne ćwiczenie psychologiczne (kolejne zadanie), np. krótka instrukcja głosowa na początku i na końcu,
- ewentualnie wersja wideo 360° (3840×1920) zamiast ekranu panoramicznego,
- opcjonalnie: prosty kwestionariusz relaksacji przed/po sesji.
