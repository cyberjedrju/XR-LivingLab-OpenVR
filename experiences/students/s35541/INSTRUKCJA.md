
# Muzyka na zywo
## Autorstwo i cytowanie
- Autor: Pola Milcarz, s35541
- Rok powstania: 2026
- Tytuł projektu: Muzyka na zywo
- Adres oryginalnego projektu: https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/template
- Licencja kodu: GPL-3.0
- Preferowany sposób cytowania: Autor (rok). *Tytuł projektu* [Doświadczenie VR, wersja]. XR Living Lab, IP PAN. URL.
- Informacja o wkładzie własnym i wykorzystanych wcześniejszych pracach:
    - Koncepcja środowiska oraz ćwiczenia psychologicznego

Autorzy zachowują prawa autorskie do własnego wkładu. Zobacz [zasady współpracy i autorstwa](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/pl/ZASADY_WSPOLPRACY.md).

## Cel i mechanizm psychologiczny
Pomoc w przystosowaniu się do środowiska z wieloma bodźcami zewnętrznymi takimi jak,
- tłum ludzi pełen rozmów
- mocne nieprzewidywalne oświetlenie
aby w pełni czerpać przyjemność z muzyki na zywo.

Uzytkownik ma mozliwość włączania i wyłączania warstw bodźców, aby móc przetestować się w takiej przestrzeni,
jak i łatwiej znaleźć rozwiązania wspomagające przebywanie w przestrzeni sztuki na zywo. 

## Źródła naukowe
"Addressing auditory processing challenges and accessibility in live music settings" Kai White, 27.09.2023 https://doi.org/10.1121/2.0001779

## Element artystyczny i jego funkcja
Muzyka na zywo, jest celem do którego dązy uzytkownik.

## Procedura i czas trwania
Czas trwania: max 5 min

## Sterowanie w trybie desktop i VR
| Klawiatura | Kontroler Quest | Działanie |
|---|---|---|
| Strzałki | Ruch głowy | Rozglądanie |
| ENTER | A | Uruchomienie pięciominutowego zegara |
| SPACE | Prawy spust | Znacznik testowy |
| E | B | Zakończenie |
| R | — | Przerwanie i reset |
| HOME | — | Przywrócenie widoku na monitorze |
| ESC | — | Przerwanie i zamknięcie |

## Instalacja, wersja Vizarda i zależności
## Hipoteza dotycząca EDA i HRV

## Testy i sprzęt
- Desktop: Działa
- VR: NIE TESTOWANO
- BIOPAC: NIE TESTOWANO

## Bezpieczeństwo i ograniczenia
Uzytkownik odpowiada za wyłączanie i włączanie konkretnych bodźców

## Zasoby i autorstwo
Zobacz LICENCJE_ZASOBOW.md.
## Licencja
GPL-3.0 dla kodu źródłowego, z zastrzeżeniem sprawdzenia zgodności z licencją środowiska wykonawczego.

Prototyp badawczy, nie zwalidowana interwencja kliniczna.

# Minimalny szablon Vizarda

Otwórz [main.py](../main.py) w Vizardzie 8.3.1, naciśnij F5 i wybierz Desktop lub VR.

Scena zawiera podłogę, siatkę i trzy kolorowe punkty orientacyjne. Nie wymaga zewnętrznych plików.

| Klawiatura | Kontroler Quest | Działanie |
|---|---|---|
| Strzałki | Ruch głowy | Rozglądanie |
| ENTER | A | Uruchomienie pięciominutowego zegara |
| SPACE | Prawy spust | Znacznik testowy |
| E | B | Zakończenie |
| R | — | Przerwanie i reset |
| HOME | — | Przywrócenie widoku na monitorze |
| ESC | — | Przerwanie i zamknięcie |

Uzupełnij dokumentację i rejestry licencji na podstawie [wzoru doświadczenia i nagłówka kodu](../../docs/pl/wzor_dokumentacji_doswiadczenia.md) oraz [wzoru rejestru](../../docs/pl/wzor_rejestru_licencji_zasobow.md). Skopiuj odpowiedniki PL i EN. Dodając własny kod, zachowaj oznaczenia wcześniejszych autorów i podaj własny wkład.

### Nagłówek kodu

```python
# Copyright (c) 2026 [Pola Milcarz]
# SPDX-License-Identifier: GPL-3.0-only
# Project: [Muzyka na zywo]
```
