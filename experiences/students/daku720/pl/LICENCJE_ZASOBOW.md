[Wersja angielska](../en/ASSETS_LICENSE.md)

# Rejestr zasobów

Wszystkie pliki leżą w `assets/wyspa/`, chyba że podano inaczej. Szczegóły każdej grupy (pełne nazwy, daty pobrania, obróbka) są w plikach `LICENCJA.txt` i `*_LICENCJA.txt` obok zasobów.

## Modele, tekstury i obrazy

| Plik | Autor | Adres źródła | Dokładna licencja | Uznanie autorstwa | Czy wolno redystrybuować? | Zmiany |
|---|---|---|---|---|---|---|
| `fancy_picture_frame_02/` (glTF 1k z teksturami) | Poly Haven (autorzy na stronie modelu) | https://polyhaven.com/a/fancy_picture_frame_02 | CC0 1.0 (https://polyhaven.com/license) | niewymagane; podajemy: „Fancy Picture Frame 02”, Poly Haven | Tak | Brak zmian w plikach. W kodzie: skalowanie, płótno zastąpione obrazem „Dziewiąta fala” |
| `treasure_chest/` (glTF 1k z teksturami) | Poly Haven (autorzy na stronie modelu) | https://polyhaven.com/a/treasure_chest | CC0 1.0 | niewymagane; podajemy: „Treasure Chest”, Poly Haven | Tak | Brak zmian. Tylko ekran tytułowy i menu w przeglądarce |
| `coast_sand_01/` (tekstura 1k) | Poly Haven (autorzy na stronie tekstury) | https://polyhaven.com/a/coast_sand_01 | CC0 1.0 | niewymagane | Tak | Brak zmian. Piasek na terenie i kopcach |
| `secluded_beach_1k.hdr` | Poly Haven (autorzy na stronie HDRI) | https://polyhaven.com/a/secluded_beach | CC0 1.0 | niewymagane | Tak | Brak zmian. Tylko oświetlenie w przeglądarce |
| `otoczenie/*.glb` (16 modeli: statki `ship_pinnace` i `dutch_ship_medium`, pomost, armata, beczki, skrzynka, latarnia, wiadro, kłoda, chrust, skały, kamienie, rośliny) | Poly Haven; autorzy każdego modelu w `otoczenie/LICENCJA.txt` | https://polyhaven.com/a/<nazwa_modelu>, pełna lista w `otoczenie/LICENCJA.txt` | CC0 1.0 | niewymagane; podajemy nazwy modeli i Poly Haven | Tak | Wersja glTF 1k pobrana 15-16.12.2026; w Blenderze 5.3 uproszczone siatki (Decimate), tekstury do 512 px, zapis GLB |
| `palmy/*.glb` (7 modeli) | Nobiax (yughues); `07_lowpoly`: Julius na bazie Nobiax | https://opengameart.org/content/free-palm-treez-v3, https://opengameart.org/content/palm-tree-v2, https://opengameart.org/content/palm-tree-v2-low-poly-edition | CC0 1.0 | niewymagane; autor prosi (bez obowiązku) o link, podany w napisach końcowych | Tak | Blender 5.3: skala do 6 m, podstawa pnia w (0,0,0), tekstury do 512 px, GLB |
| `waza.glb` | Skan: Wirtualne Muzea Małopolski (RPD MIK); obiekt: Muzeum Farmacji UJ CM, nr inw. KGZ 5919 | https://sketchfab.com/3d-models/hydria-apothecary-vase-7d6938c0c0b54b06a0210a982a73023e | CC0 1.0 (zapisana też w metadanych GLB) | niewymagane; podajemy muzeum i Wirtualne Muzea Małopolski | Tak | Decimate 60 tys. → 40 tys. trójkątów, tekstury do 1024 px, GLB. Opis muzeum ma „© all rights reserved”, więc w grze tylko fakty własnymi słowami |
| `godlo.glb` | Skan: Wirtualne Muzea Małopolski; obiekt: Muzeum Farmacji UJ CM, nr inw. KGZ 5200 | https://sketchfab.com/3d-models/none-dedaa883bddd4915a5a301d30e1ead4a | CC0 1.0 | niewymagane; podajemy muzeum i Wirtualne Muzea Małopolski | Tak | Decimate 711 tys. → 40 tys. trójkątów, tekstury do 1024 px, GLB |
| Opis godła w Dzienniku odkryć (tekst, nie plik) | Katarzyna Jaworska (Muzeum Farmacji UJ CM) | https://muzea.malopolska.pl/en/objects-list/889 | CC BY 4.0 | wymagane: podane w źródle wpisu w dzienniku i w `znaleziska/03_godlo.md` | Tak | Fakty przetłumaczone i skrócone własnymi słowami |
| `stanczyk.glb` | Pedro Belthori (model ramy z obrazem) | https://sketchfab.com/3d-models/wooden-art-frame-stanczyk-1862-690aa11fdd2348e48f915b01ad2258dc | CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/) | wymagane: „Wooden art frame - Stańczyk (1862)”, Pedro Belthori, Sketchfab, CC BY 4.0; podane w napisach końcowych gry i w źródle wpisu w dzienniku | Tak | Siatka bez zmian, tekstury do 1024 px (JPEG), GLB (74,5 MB → 0,9 MB) |
| `obrazy/stanczyk.jpg` | Jan Matejko, „Stańczyk” (1862), Muzeum Narodowe w Warszawie | tekstura wyjęta z `stanczyk.glb` | domena publiczna | niewymagane; podajemy autora i rok | Tak | Odwrócona w pionie, przeskalowana do 1200 × 880 px (odbitka w dzienniku) |
| `obrazy/dziewiata_fala.jpg` | Iwan Ajwazowski, „Dziewiąta fala” (1850) | https://commons.wikimedia.org/wiki/File:Hovhannes_Aivazovsky_-_The_Ninth_Wave_-_Google_Art_Project.jpg | domena publiczna | niewymagane; podajemy autora, rok i Wikimedia Commons | Tak | Nie odnotowano zmian w pliku. W grze przycięty do środka na płótnie ramy |
| `woda_normalne.jpg` | autorzy three.js | https://github.com/mrdoob/three.js/blob/r128/examples/textures/waternormals.jpg | MIT (https://github.com/mrdoob/three.js/blob/r128/LICENSE) | informacja o licencji MIT w `woda_normalne_LICENCJA.txt` | Tak | Brak zmian. Fale na morzu w przeglądarce |

## Dźwięki i muzyka

| Plik | Autor | Adres źródła | Dokładna licencja | Uznanie autorstwa | Czy wolno redystrybuować? | Zmiany |
|---|---|---|---|---|---|---|
| `dzwieki/tlo_fale.ogg` | RandomMind („Sea and river wave sounds”, fale na Wiśle) | https://opengameart.org/content/sea-and-river-wave-sounds | CC0 1.0 | niewymagane | Tak | Fragment 0-92 s, zapętlony przenikaniem 2 s, mono. Tło w Vizardzie i zapasowe tło w przeglądarce |
| `dzwieki/fala_1.ogg`, `fala_2.ogg` | jasinski („Beach Ocean Waves”) | https://opengameart.org/content/beach-ocean-waves | CC0 1.0 | niewymagane | Tak | FLAC → OGG |
| `dzwieki/fala_3.ogg` - `fala_6.ogg` | transitking, udostępnił qubodup („Water Waves”) | https://opengameart.org/content/water-waves | CC0 1.0 | niewymagane | Tak | FLAC → OGG |
| `dzwieki/mewa_1.ogg` - `mewa_5.ogg` | Rango Mango („Solo Seagull Sound Effects”) | https://opengameart.org/content/solo-seagull-sound-effects | CC0 1.0 | niewymagane | Tak | WAV → OGG |
| `muzyka/menu_skrzynia.ogg`, `muzyka/menu_piraci.ogg` | Eldritch Grim („Chest of Adventure”, „Pirate Adventure”) | https://opengameart.org/content/chest-of-adventure, https://opengameart.org/content/pirate-adventure | CC0 1.0 | niewymagane | Tak | Konwersja do OGG. Muzyka menu do wyboru (`#m1`-`#m4`) |
| `muzyka/menu_wioska.ogg` | KarateStudios („Sea side Village”) | https://opengameart.org/content/seaside-village | CC0 1.0 | niewymagane | Tak | Konwersja do OGG |
| `muzyka/podwodny_motyw.ogg` | Cleyton Kauffman („Underwater Theme II”) | https://opengameart.org/content/underwater-theme-ii | CC0 (readme z paczki: `muzyka/podwodny_motyw_LICENCJA.txt`) | niewymagane; autor prosi o „Music by Cleyton Kauffman” | Tak | Konwersja do OGG |
| `dzwieki/tlo_wyspa.ogg` | kanał Ollie Ambience („Tropical Island Ambience”) | https://www.youtube.com/watch?v=kkOuS-4GBlE | **NIEZNANA** (nie CC0) | podane w napisach końcowych | **Nieustalone** | Fragment 2:02:00-2:05:03, zapętlony, +12 dB. Domyślne tło w przeglądarce |
| `muzyka/menu_jaskinia.ogg` | kanał Realms of Ambience („Pirate Cave Ambience”) | https://www.youtube.com/watch?v=D6ard0kwYnE | **NIEZNANA** (nie CC0) | podane w napisach końcowych | **Nieustalone** | Fragment 0:00-3:03, zapętlony. Domyślna muzyka menu w przeglądarce (`#m0`) |
| `dzwieki/hover_menu.mp3`, `dzwieki/click_menu.mp3` | dostarczone przez autora projektu | źródło nieustalone | **NIEZNANA** | do uzupełnienia | **Nieustalone** | Brak zmian. Dźwięki menu w przeglądarce |

**Uwaga:** cztery ostatnie pliki audio nie spełniają wymogu kursu (CC0, CC BY albo domena publiczna). Dodano je na decyzję autora projektu 16.12.2026. Przed włączeniem do repozytorium kursu trzeba ustalić ich licencję albo wymienić je na nagrania CC0, które już są w repozytorium (`tlo_fale.ogg`, `menu_skrzynia.ogg`, `menu_piraci.ogg`, `menu_wioska.ogg`, `podwodny_motyw.ogg`). Wersja w Vizardzie (`main.py`) od 18.12.2026 gra to samo co przeglądarka, więc też `tlo_wyspa` i `menu_jaskinia` (kopie WAV w `assets/wyspa/vizard/nagrania`) oraz oba dźwięki menu; `tlo_fale` (CC0) zostaje jako zapasowe tło. Ta sama uwaga o licencji dotyczy więc obu wersji.

| Plik | Źródło | Licencja | Zmiany |
|---|---|---|---|
| `vizard/nagrania/*.wav` | kopie nagrań z `dzwieki/` i `muzyka/` (wiersze wyżej) | jak oryginał | OGG → WAV 22 kHz mono (`afconvert`), bo Vizard 8 nie odtwarza OGG |
| `vizard/dzwieki/*.wav` | wygenerowane kodem (`narzedzia/generuj_zasoby_vizard.py`) na wzór dźwięków z Web Audio w `web/index.html` | własne, GPL-3.0 jak kod | brak |
| `../fonty/*.ttf` (8 plików: Roboto Condensed SemiBold i Bold, Pirata One, Fraunces SemiBold i Italic, Caveat SemiBold, Great Vibes, Cormorant Garamond SemiBold Italic) | Google Fonts (fonts.gstatic.com), autorzy w `assets/fonty/LICENCJA.txt` | SIL OFL 1.1 (teksty `assets/fonty/OFL_*.txt`) | brak, pobrane 18.12.2026 |
| `vizard/modele/**/*.glb` | kopie modeli z `assets/wyspa/` (autorzy i licencje jak oryginały w tym rejestrze) | jak oryginał (CC0 albo CC BY 4.0) | tylko tekstura koloru, rozjaśniona ×1,1-1,45, max 1024 px, palmy z progiem alfy (`narzedzia/modele_vizard.py`), bo Vizard bez shaderów PBR mieszał mapę normalnych z kolorem |
| `vizard/ui/*.png` | wygenerowane kodem (`narzedzia/generuj_zasoby_vizard.py`): gradienty, winieta, kartka dziennika, ikony klawiszy | własne, GPL-3.0 jak kod | brak |

## Zasoby ładowane z internetu (nie w repozytorium)

| Zasób | Autor | Adres źródła | Dokładna licencja | Uwagi |
|---|---|---|---|---|
| three.js r128 oraz `GLTFLoader.js`, `RGBELoader.js`, `Sky.js` | autorzy three.js | https://github.com/mrdoob/three.js (CDN: cdnjs, jsDelivr) | MIT | Silnik wersji przeglądarkowej |
| Kroje: Roboto Condensed, Pirata One, Fraunces, Caveat, Great Vibes, Cormorant Garamond | autorzy na stronach krojów w Google Fonts | https://fonts.google.com | SIL Open Font License 1.1 | Interfejs, logo i Dziennik odkryć w przeglądarce |

## Nieużywane pliki

`assets/marble_bust_01/` (Rico Cilliers, Poly Haven, https://polyhaven.com/a/marble_bust_01, CC0 1.0) został po poprzednim koncepcie („Pawilon trzech głosów”). Gra go nie wczytuje; do usunięcia przed oddaniem.

## Elementy własne

Teren wyspy, morze z falami w shaderze, niebo, kopce, błyski, szkice w dzienniku rysowane z modeli 3D, ikona lupy (SVG), dźwięki kopania, kroków, odkrycia i interfejsu generowane w Web Audio, w Vizardzie teren, kartka dziennika i napisy (`vizshape`, `viz.addText3D`) oraz wszystkie teksty w grze są autorstwa Dawid K. s35108 (2026) i są częścią kodu na licencji GPL-3.0.

Nie dołączono modeli ani plików z biblioteki zasobów WorldViz.
