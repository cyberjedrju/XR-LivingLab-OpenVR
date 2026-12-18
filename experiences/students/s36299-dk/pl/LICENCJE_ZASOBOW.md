[English version](../en/ASSETS_LICENSE.md)

# Rejestr zasobów

Projekt zawiera pięć obrazów: jedno autorskie płótno generowane proceduralnie przez skrypt autora oraz cztery obrazy znanej sztuki z domeny publicznej. Nie ma modeli 3D ani zasobów audio.

| Plik | Autor | Adres źródła | Dokładna licencja | Uznanie autorstwa | Czy wolno redystrybuować? | Zmiany |
|---|---|---|---|---|---|---|
| `main.py` | Davyd Kulikov (s36299-dk); szkielet: szablon XR Living Lab | ten katalog; [szablon](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/template) | GPL-3.0 (SPDX `GPL-3.0-only` w nagłówku) | tak, w nagłówku pliku | tak | autorska, scena, rytuał, głosy i fazy napisane 17.12.2026 na podstawie szablonu XR Living Lab |
| `assets/generuj_dzielo.py` | Davyd Kulikov (s36299-dk) | ten katalog | GPL-3.0 | tak, w nagłówku skryptu | tak | autorski skrypt generujący obraz; bez zmian — napisany od zera |
| `assets/dzielo.png` | Davyd Kulikov (s36299-dk), wygenerowany przez `assets/generuj_dzielo.py` | ten katalog | GPL-3.0 (praca autorska autora) | tak, podpis autora na tabliczce w scenie | tak | deterministycznie wygenerowany obraz proceduralny; bez ręcznych edycji |
| `assets/ksiezyc.jpg` — Caspar David Friedrich, „Two Men Contemplating the Moon” (1819–1820) | Caspar David Friedrich | [File:Caspar David Friedrich - Two Men Contemplating the Moon - Google Art Project.jpg](https://commons.wikimedia.org/wiki/File:Caspar_David_Friedrich_-_Two_Men_Contemplating_the_Moon_-_Google_Art_Project.jpg) | Domena publiczna (PD-old, wierna reprodukcja) | nie jest wymagane | tak | pobrano 16.12.2026; oryginalne 4457×3571 przeskalowano do 1600×1282 (JPEG, jakość ok. 86, 415 KB) |
| `assets/nokturn.jpg` — James McNeill Whistler, „Nocturne: Blue and Gold — Old Battersea Bridge” (ok. 1872–1875) | James McNeill Whistler | [File:James Abbot McNeill Whistler 006.jpg](https://commons.wikimedia.org/wiki/File:James_Abbot_McNeill_Whistler_006.jpg) | Domena publiczna | nie jest wymagane | tak | pobrano 16.12.2026; rozmiar bez zmian 1124×1485 (266 KB), tylko ponowne zakodowanie JPEG |
| `assets/swit.jpg` — Joseph Mallord William Turner, „Norham Castle, Sunrise” (ok. 1845) | Joseph Mallord William Turner | [File:Joseph Mallord William Turner - Norham Castle, Sunrise - WGA23182.jpg](https://commons.wikimedia.org/wiki/File:Joseph_Mallord_William_Turner_-_Norham_Castle,_Sunrise_-_WGA23182.jpg) | Domena publiczna | nie jest wymagane | tak | pobrano 16.12.2026; rozmiar bez zmian 1536×1133 (132 KB), tylko ponowne zakodowanie JPEG |
| `assets/wedrowiec.jpg` — Caspar David Friedrich, „Wanderer above the Sea of Fog” (ok. 1818) | Caspar David Friedrich | [File:Caspar David Friedrich - Wanderer above the sea of fog.jpg](https://commons.wikimedia.org/wiki/File:Caspar_David_Friedrich_-_Wanderer_above_the_sea_of_fog.jpg) | Domena publiczna | nie jest wymagane | tak | pobrano 16.12.2026; oryginalne 2327×2980 przeskalowano do 1249×1600 (JPEG, jakość ok. 86, 316 KB) |

Czcionka tekstu 3D pochodzi z instalacji WorldViz Vizard i nie jest rozpowszechniana razem z projektem.

Model sali `gallery.osgb` również pochodzi z instalacji WorldViz Vizard (zasoby dema *Gallery*) i nie jest rozpowszechniany razem z projektem — doświadczenie wczytuje go z katalogu instalacyjnego Vizarda.