# Rejestr licencji zasobów

- **Projekt:** Próg i punkt światła 
- **Autor:** technopol99 (2026)
- **Licencja kodu i dokumentacji:** MIT
- **Adres oryginału:** `https://github.com/technopol99/XR-LivingLab-OpenVR/tree/projekt-vr-s35368/experiences/students/pl/technopol99`
- **Repozytorium bazowe:** `https://github.com/gpVRLABippas/XR-LivingLab-OpenVR`

## Tabela zasobów
| Zasób / element | Typ | Autor / Źródło | Licencja | Redystrybucja / zgoda | Lokalizacja |
| --- | --- | --- | --- | --- | --- |
| `main.py` | Kod Python (Vizard 8.3.1) | technopol99 | MIT | Własne dzieło autora | `main.py` |
| Podłoże, drzwi, kępki trawy, obiekty do zbierania | Geometria proceduralna | Wbudowane prymitywy `vizshape` (WorldViz Vizard) | Generowane w czasie uruchomienia przez silnik użytkownika | Nie zawiera redystrybuowanych plików modeli 3D | generowane w `main.py` |
| Światła, mgła, HUD tekstowy | Elementy sceny | Wbudowane API `viz` / `vizact` | Generowane w czasie uruchomienia | Brak zewnętrznych czcionek i tekstur | generowane w `main.py` |
| `pl/INSTRUKCJA.md`, `en/README.md`, `pl/LICENCJE_ZASOBOW.md`, `en/ASSETS_LICENSE.md` | Dokumentacja | technopol99 | MIT | Własne dzieło autora | `pl/`, `en/` |

## Uwagi dot. inspiracji wizualnych i zasobów firm trzecich
- W katalogu repozytorium **nie umieszczono żadnych zewnętrznych obrazów, tekstur, modeli 3D ani nagrań audio**.
- Wspomniana w dokumentacji inspiracja fotografią z lampą błyskową oraz rastrem (*dithering*) odnosi się wyłącznie do koncepcji artystycznej — żaden referencyjny plik graficzny z internetu nie został dołączony ani redystrybuowany w projekcie.
- Przed pierwszym publicznym pushem potwierdzono, że cały kod i dokumentacja powstały jako materiał własny (bez niezweryfikowanych plików osób trzecich). Jeśli w kolejnej iteracji zostaną dodane tekstury lub dźwięki, przed pushem wymagana będzie weryfikacja licencji (np. CC0 / własne wykonanie) oraz dopisanie ich do powyższej tabeli.
