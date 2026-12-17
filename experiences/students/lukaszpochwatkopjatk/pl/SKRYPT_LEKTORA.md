[Wersja angielska](../en/README.md#voice-over)

# Skrypt lektora

Plik generowany przez `narzedzia/skrypt_lektora.py` z `teksty.py` – nie edytuj go ręcznie.

Każdy komunikat nagraj jako osobny plik `assets/lektor/<id>.wav` (mono, 16 bit, 22–48 kHz).
Mów spokojnie, w tempie wolniejszym niż zwykła rozmowa, z krótką pauzą po każdej linii.
Nagranie komunikatu z osi czasu powinno trwać krócej niż odstęp do następnego (zwykle 15–45 s).
Bez pliku dany komunikat jest tylko napisem. Komunikaty „czekanie”, „pauza” i „rzut” nie są czytane.

| Id (plik .wav) | Czas | Etap | Tekst |
|---|---|---|---|
| `wstep_1` | 0:00 | Wprowadzenie | Witaj. Przed Tobą ok. 5 minut ćwiczenia. Niebo zasnuwa mgła – za nią ukryty jest obraz. W każdej chwili możesz zrobić pauzę albo wyjść. |
| `wstep_2` | 0:09 | Wprowadzenie | Spróbuj: przytrzymaj spust przy głowie (na monitorze: SPACJĘ), zamachnij się i puść – myśl poleci w niebo jako kula światła. |
| `proba_ok` | — | stan | Właśnie tak. Myśl odeszła, a na niebie coś się odsłoniło. |
| `wstep_3` | 0:09 | Wprowadzenie | Tak będzie wyglądać ćwiczenie. Nie musisz nazywać myśli ani nikomu ich zdradzać. Wystarczy, że zauważysz myśl i ją puścisz. |
| `cwiczenie_1` | 1:00 | Ćwiczenie | Ćwiczenie się zaczyna. Pozwól myślom przychodzić i odchodzić. Gdy jedna z nich się zatrzyma – wyciągnij ją i puść. |
| `cwiczenie_2` | 1:45 | Ćwiczenie | Za mgłą myśli jest obraz. Każda myśl, którą puszczasz, odsłania jego fragment. |
| `cwiczenie_3` | 2:35 | Ćwiczenie | Możesz puścić kolejną myśl albo tylko patrzeć na to, co już widać: kolory, ruch pociągnięć pędzla. Nie ma właściwej liczby myśli. |
| `cwiczenie_4` | 3:20 | Ćwiczenie | Jeśli myśl wraca, to normalne. Możesz ją puścić jeszcze raz. Obraz zostaje na miejscu. |
| `zakonczenie_1` | 4:00 | Zakończenie | Mgła sama się rozwiewa. Wybierz jeden szczegół obrazu i przyjrzyj mu się. Gdy uwaga odpłynie, łagodnie do niego wróć. |
| `zakonczenie_2` | 4:35 | Zakończenie | Popatrz teraz na cały obraz. Zauważ kontakt stóp z podłożem i dźwięki w swoim pokoju. |
| `koniec` | — | stan | To jest „Gwiaździsta noc” – Vincent van Gogh (1889). Myśli odeszły, obraz został. Możesz patrzeć dalej, jak długo chcesz. |
| `przerwano` | — | stan | Ćwiczenie zakończone wcześniej – to w porządku. To jest „Gwiaździsta noc” – Vincent van Gogh (1889). Możesz jeszcze popatrzeć albo wyjść. |
