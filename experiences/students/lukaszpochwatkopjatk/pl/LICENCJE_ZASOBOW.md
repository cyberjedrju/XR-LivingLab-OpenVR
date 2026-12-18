[Wersja angielska](../en/ASSETS_LICENSE.md)

# Zasoby

Geometria sceny (łąka, trawa, las, gwiazdy tła, świetliki, dłoń, kule myśli i mgła) jest generowana proceduralnie w `main.py`. Dźwięki są syntezowane skryptem `narzedzia/generuj_dzwieki.py` (bez nagrań i cudzych próbek). Jedynym zasobem zewnętrznym jest reprodukcja obrazu.

| Plik | Autor | Adres źródła | Dokładna licencja | Uznanie autorstwa | Czy wolno redystrybuować? | Zmiany |
|---|---|---|---|---|---|---|
| `assets/gwiazdzista_noc.jpg` | Vincent van Gogh, „Gwiaździsta noc” (1889), olej na płótnie, Museum of Modern Art, Nowy Jork; reprodukcja z Wikimedia Commons | https://commons.wikimedia.org/wiki/File:VanGogh-starry_night_ballance1.jpg | Domena publiczna (autor zm. 1890; wierna reprodukcja dzieła dwuwymiarowego z domeny publicznej – PD-Art, art. 14 dyrektywy 2019/790, art. 33³ ustawy o prawie autorskim) | Vincent van Gogh, *Gwiaździsta noc*, 1889, MoMA; via Wikimedia Commons | Tak | Brak (plik użyty w oryginalnej postaci, zmiana nazwy) |
| `assets/dzwieki/ambient_noc.wav`, `ambient_dzien.wav`, `wyciaganie.wav`, `rzut.wav`, `rozplyniecie.wav` | lukaszpochwatkoPJATK (2026) | wygenerowane skryptem `narzedzia/generuj_dzwieki.py` w tym katalogu | GPL-3.0 (jak kod; wynik działania własnego skryptu, bez cudzych próbek) | lukaszpochwatkoPJATK, *Gwiaździsta noc za mgłą myśli*, 2026 | Tak | — (każde uruchomienie skryptu odtwarza identyczne pliki) |

## Jak pobrać plik obrazu
1. Otwórz stronę pliku z tabeli powyżej.
2. Kliknij „Pobierz” / „Download” (oryginalny rozmiar).
3. Zapisz plik jako `assets/gwiazdzista_noc.jpg` w katalogu projektu (obok `main.py`).

Bez tego pliku program działa, ale niebo jest jednolicie granatowe.

## Własne obrazy i nagrania lektora
Pliki dodane do `assets/wlasne/` (własne obrazy) i `assets/lektor/` (nagrania lektora) dopisz do tabeli powyżej: autor, źródło, licencja i zgoda na publikację. Robocze nagrania syntezatorem espeak-ng (`narzedzia/skrypt_lektora.py --espeak`) służą tylko do testów i nie są częścią repozytorium.
