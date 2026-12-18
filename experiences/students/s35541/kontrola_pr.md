# Kontrola zgłoszeń studenckich – instrukcja dla prowadzącego

[Wersja angielska](../en/pr_review.md)

## Konfiguracja GitHub
W [ustawieniach gałęzi](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/settings/branches) lub Rulesets zabezpiecz `main`: wymagaj Pull Requesta oraz statusu `student-scope` dla zgłoszeń studentów, zablokuj wymuszone aktualizacje i usuwanie gałęzi. Wybierz właściwe uprawnienia prowadzącego do zmian administracyjnych i nie przyznawaj studentom możliwości obejścia reguł. Kontrola odrzuca PR z własnej gałęzi głównego repozytorium; zmiany administracyjne wymagają świadomej ścieżki dla prowadzącego. Status może być dostępny do wyboru dopiero po pierwszym uruchomieniu workflow.

## Próby kontrolne
Na testowym forku, przed przyjmowaniem projektów, sprawdź:
- [ ] PR zmieniający tylko `experiences/students/<własny-login>/` przechodzi kontrolę.
- [ ] PR zmieniający plik poza własnym katalogiem lub przenoszący plik z innego katalogu zostaje odrzucony.
- [ ] Nieaktualny lub brakujący wynik kontroli nie pozwala na scalenie studenckiego PR.

## Odbiór
Kontrola ścieżek nie uruchamia kodu ani nie sprawdza jego bezpieczeństwa. Sprawdź Files changed, najnowszy commit, prawa do zasobów, dokumentację i działanie na odizolowanym stanowisku bez sekretów lub danych uczestników. Nie scalaj zgłoszenia bez pozytywnego wyniku kontroli i oceny prowadzącego.
