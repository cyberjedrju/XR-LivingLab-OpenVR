[Wersja angielska](../en/ASSETS_LICENSE.md)

# Rejestr zasobów

Projekt nie zawiera zasobów zewnętrznych: modeli, tekstur, obrazów ani czcionek. Całą scenę (niebo, gwiazdy, słońce, góry, miasto, siatkę, drogę, słupki, palmy, bramy, kryształy, auta, delfina, efekty i kokpit) generuje kod w `main.py`. Jedyne pliki zasobów to własne dźwięki i muzyka w `assets/audio`, zsyntetyzowane skryptami `tools/make_sounds.py` i `tools/make_music.py` (bez sampli, nagrań i melodii innych osób).

| Plik | Autor | Adres źródła | Dokładna licencja | Uznanie autorstwa | Czy wolno redystrybuować? | Zmiany |
|---|---|---|---|---|---|---|
| `main.py` (geometria proceduralna) | s36221-arch; szablon i wzorce: XR Living Lab | ten katalog; [szablon](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/template) | GPL-3.0 | tak, w nagłówku pliku | tak | scena, kokpit i przebieg sesji dopisane 09.12.2026; power-upy, combo i efekty 11.12.2026; nowy efekt zebrania, TURBO, kulki, auta i muzyka 17.12.2026; losowe szlaki, delfin, słupki, prędkościomierz i szum jazdy 18.12.2026 |
| `tools/make_sounds.py` | s36221-arch | ten katalog | GPL-3.0 | tak, w nagłówku pliku | tak | utworzony 11.12.2026; nowe brzmienia i dźwięki zdarzeń 17.12.2026; dźwięki delfina i lasera, szum jazdy, mocniejsze dźwięki zdarzeń 18.12.2026 |
| `tools/make_music.py` | s36221-arch | ten katalog | GPL-3.0 | tak, w nagłówku pliku | tak | utworzony 17.12.2026; nowy utwór 150 BPM, 16 taktów, cztery warstwy 18.12.2026 |
| `assets/audio/pickup_1.wav` … `pickup_8.wav` | s36221-arch | wygenerowane skryptem `tools/make_sounds.py` | CC BY-SA 4.0 | s36221-arch (2026), Vaporwave Drive | tak | brak (wynik skryptu) |
| `assets/audio/milestone_1.wav` … `milestone_3.wav` | s36221-arch | wygenerowane skryptem `tools/make_sounds.py` | CC BY-SA 4.0 | s36221-arch (2026), Vaporwave Drive | tak | brak (wynik skryptu) |
| `assets/audio/combo_lost.wav` | s36221-arch | wygenerowany skryptem `tools/make_sounds.py` | CC BY-SA 4.0 | s36221-arch (2026), Vaporwave Drive | tak | brak (wynik skryptu) |
| `assets/audio/orb_1.wav` … `orb_8.wav` | s36221-arch | wygenerowane skryptem `tools/make_sounds.py` | CC BY-SA 4.0 | s36221-arch (2026), Vaporwave Drive | tak | brak (wynik skryptu) |
| `assets/audio/turbo.wav`, `smash.wav`, `crash.wav`, `near.wav` | s36221-arch | wygenerowane skryptem `tools/make_sounds.py` | CC BY-SA 4.0 | s36221-arch (2026), Vaporwave Drive | tak | brak (wynik skryptu) |
| `assets/audio/dolphin_in.wav`, `dolphin_charge.wav`, `dolphin_shot.wav`, `dolphin_hurt.wav`, `dolphin_down.wav`, `dolphin_gone.wav`, `hazard_land.wav`, `zapped.wav`, `laser_pickup.wav`, `laser_fire.wav` | s36221-arch | wygenerowane skryptem `tools/make_sounds.py` | CC BY-SA 4.0 | s36221-arch (2026), Vaporwave Drive | tak | brak (wynik skryptu) |
| `assets/audio/hum_1.wav`, `hum_2.wav`, `hum_3.wav` (szum jazdy, pętle) | s36221-arch | wygenerowane skryptem `tools/make_sounds.py` | CC BY-SA 4.0 | s36221-arch (2026), Vaporwave Drive | tak | brak (wynik skryptu) |
| `assets/audio/music_base.wav`, `music_drive.wav`, `music_turbo.wav`, `music_boss.wav` | s36221-arch | wygenerowane skryptem `tools/make_music.py` | CC BY-SA 4.0 | s36221-arch (2026), Vaporwave Drive | tak | brak (wynik skryptu) |

**Obraz referencyjny (moodboard)** to grafika vaporwave przekazana przez autora jako inspiracja. **Nie jest dołączona do repozytorium** i nie jest wczytywana przez skrypt, a jej źródło i licencja nie zostały ustalone. Z obrazu przejąłem wyłącznie paletę kolorów (próbki RGB), a scenę odtworzyłem proceduralnie.

Czcionka tekstów 3D pochodzi z instalacji Vizarda i nie jest rozpowszechniana razem z projektem.
