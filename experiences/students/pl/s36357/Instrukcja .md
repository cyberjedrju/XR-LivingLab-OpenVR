# Pustynia uważności

Spokojny świat VR inspirowany uniwersum „Diuny” Franka Herberta. Celem jest **odpoczynek**, **zanurzenie się w pustynnym klimacie** i **poprawa skupienia** dzięki prostemu ćwiczeniu oddechu.

> To środowisko do relaksu, a nie terapia. Nie zastępuje pomocy specjalisty.

## Co tu jest

- Pustynia o zmierzchu: wydmy, gwiazdy, chmury, turkusowy księżyc i zachód słońca.
- Rzeka, mały wodospad, zieleń i palmy.
- Złota ścieżka wzdłuż rzeki. Po jej bokach, w równych odstępach, stoją strony z krótkimi opisami idei Złotej Ścieżki.
- Książka „Dune” unosząca się obok kręgu oddechu i strony latające w powietrzu.
- Świecący krąg przed Tobą, który się powiększa i zmienia kolor w rytmie oddechu.
- Spokojna muzyka i szum wody.
- Latające „skrzydlate latarnie” w tle.

## Jak to pomaga

1. **Oddech.** Krąg rośnie przy wdechu (turkus) i maleje przy wydechu (bursztyn). Wystarczy oddychać razem z nim, 4 sekundy wdech i 4 sekundy wydech. Wolny oddech uspokaja.
2. **Obserwowanie myśli.** Ciemne „pyły” przesuwają się po scenie jak myśli. Możesz na nie patrzeć i pozwolić im odpłynąć. To podstawa techniki uważności MBCT.
3. **Skupienie.** Wracasz uwagą do kręgu, gdy zaczynasz błądzić myślami. Tak trenuje się koncentrację.
4. **Spacer.** Idź złotą ścieżką i czytaj strony w swoim tempie. Wolny ruch i czytanie pomagają się wyciszyć.

## Jak korzystać (około 5 minut)

1. Uruchom program i wybierz tryb Desktop lub VR.
2. Naciśnij ENTER (w VR przycisk A), żeby zacząć.
3. Przez 2–3 minuty oddychaj razem z kręgiem.
4. Potem idź złotą ścieżką, patrz na wodę i przeczytaj kilka stron.
5. Gdy poczujesz, że myśli uciekają, wróć do oddechu.

## Sterowanie

| Klawisz | Działanie |
|---|---|
| W, A, S, D | chodzenie (Shift = szybciej) |
| Strzałki | obracanie widoku |
| ENTER / przycisk A | start sesji |
| E / przycisk B | koniec sesji |
| M | wyciszenie muzyki |
| HOME | powrót na start |
| ESC | wyjście |

W VR ruch odbywa się też lewym drążkiem (jeśli Twoje gogle go obsługują). Gdy poczujesz dyskomfort, usiądź i zrób przerwę.

## Uruchomienie

1. Otwórz `main.py` w Vizard 8.3.1.
2. Trzymaj `chill_loop.wav` i `river_loop.wav` w tym samym folderze co `main.py`.
3. Jeśli brakuje plików dźwiękowych, uruchom `python gen_audio.py`.

## Pliki

- `main.py` – całe środowisko.
- `gen_audio.py` – tworzy muzykę i szum rzeki.
- `chill_loop.wav`, `river_loop.wav` – gotowe dźwięki.

## Prawa autorskie i zasoby

- Cała scena jest zbudowana w kodzie z prostych kształtów. Nie używam cudzych grafik, modeli ani zdjęć.
- Muzyka i szum rzeki powstały w moim własnym skrypcie.
- Okładka książki to mój projekt. Nie jest to oficjalna okładka.
- Strony zawierają **własne, krótkie streszczenia i myśli**, a nie fragmenty powieści Franka Herberta.
- Załączone obrazy z Diuną posłużyły tylko jako inspiracja nastrojem i kolorami.

## Stan projektu

- [x] Środowisko artystyczne
- [x] Krąg oddechu, muzyka, dźwięk wody
- [x] Chodzenie po mapie, złota ścieżka ze stronami
- [ ] Pełne ćwiczenie MBCT z narracją i fazami (następne zadanie)
- [ ] Test w goglach VR
