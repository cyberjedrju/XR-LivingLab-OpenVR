# -*- coding: utf-8 -*-
# Copyright (c) 2026 lukaszpochwatkoPJATK
# SPDX-License-Identifier: GPL-3.0-only
"""Teksty sesji „Gwiaździsta noc za mgłą myśli” (napisy i skrypt lektora).

Każdy komunikat ma identyfikator. Jeśli w katalogu assets/lektor/ leży plik
<identyfikator>.wav, main.py odtwarza go jako głos lektora (voice over).
Skrypt dla lektora: pl/SKRYPT_LEKTORA.md (generuje go narzedzia/skrypt_lektora.py).

Plik nie importuje modułów Vizarda, więc można go czytać zwykłym Pythonem.
"""

# Etapy sesji (sekundy od startu, przy SESSION_SECONDS = 300):
#   Wprowadzenie   0–60 s
#   Ćwiczenie     60–240 s
#   Zakończenie  240–300 s
# Kolejność ma znaczenie: (identyfikator, etap, od której sekundy etapu, tekst).
SEQUENCE = [
    ('wstep_1', 'intro', 0,
     'Witaj na łące.\nNiebo przed Tobą zasnuwa mgła.\n'
     'W każdej chwili możesz zrobić pauzę albo wyjść.'),
    ('wstep_2', 'intro', 15,
     'W tym ćwiczeniu nie walczysz z myślami.\nGdy zauważysz myśl, nie musisz jej nazywać\n'
     'ani nikomu zdradzać. Wystarczy ją zauważyć.'),
    ('wstep_3', 'intro', 32,
     'Spróbuj teraz: przytrzymaj SPACJĘ lub spust przy głowie,\n'
     'poczuj, jak myśl staje się kulą światła,\na potem puść ją w niebo.'),
    ('cwiczenie_1', 'exercise', 0,
     'Ćwiczenie się zaczyna.\nPozwól myślom przychodzić i odchodzić.\n'
     'Gdy jedna z nich się zatrzyma – wyciągnij ją i puść.'),
    ('cwiczenie_2', 'exercise', 45,
     'Za mgłą myśli jest obraz.\nKażda myśl, którą puszczasz, odsłania jego fragment.'),
    ('cwiczenie_3', 'exercise', 95,
     'Możesz puścić kolejną myśl albo tylko patrzeć\n'
     'na to, co już widać: kolory, ruch pociągnięć pędzla.\nNie ma właściwej liczby myśli.'),
    ('cwiczenie_4', 'exercise', 140,
     'Jeśli myśl wraca, to normalne.\nMożesz ją puścić jeszcze raz.\nObraz zostaje na miejscu.'),
    ('zakonczenie_1', 'closing', 0,
     'Mgła sama się rozwiewa.\nWybierz jeden szczegół obrazu i przyjrzyj mu się.\n'
     'Gdy uwaga odpłynie, łagodnie do niego wróć.'),
    ('zakonczenie_2', 'closing', 35,
     'Popatrz teraz na cały obraz.\nZauważ kontakt stóp z podłożem\ni dźwięki w swoim pokoju.'),
]

# Komunikaty stanu (poza osią czasu). {obraz} (tytuł – autor (rok)) wstawia main.py.
STATES = {
    'czekanie': ('Łąka\nNiebo zasnuwa mgła. Stań lub usiądź wygodnie.\n'
                 'Naciśnij ENTER lub A, gdy zechcesz zacząć.'),
    'pauza': ('Pauza\nMożesz tu zostać, ile chcesz.\n'
              'P lub B – powrót   E lub A – zakończ teraz   ESC – wyjście'),
    'rzut': ('Myśl rozpływa się w mgle i znika.\nZobacz, co odsłoniło się na niebie.\n'
             'Nie musisz sprawdzać, czy myśl wróci.'),
    'proba_ok': ('Tak właśnie.\nMyśl odeszła, a na niebie coś się odsłoniło.\n'
                 'Za chwilę zacznie się ćwiczenie.'),
    'koniec': ('To jest {obraz}.\nMyśli odeszły, obraz został.\n'
               'Możesz patrzeć dalej. R – od nowa, ESC – wyjście.'),
    'przerwano': ('Ćwiczenie zakończone wcześniej – to w porządku.\n'
                  'To jest {obraz}.\nR – od nowa, ESC – wyjście.'),
}

# Komunikaty, których lektor nie czyta (pojawiają się często lub są techniczne).
NO_VOICE = {'czekanie', 'pauza', 'rzut'}

HINT = 'SPACJA/spust: przytrzymaj i puść   P/B: pauza   E: zakończ   R: od nowa   H: napisy'


def stage_message(stage, seconds_in_stage):
    """Zwraca (identyfikator, tekst) komunikatu dla danego etapu i czasu."""
    current = None
    for key, st, start, text in SEQUENCE:
        if st == stage and seconds_in_stage >= start:
            current = (key, text)
    return current


def all_messages():
    """Wszystkie komunikaty w kolejności sesji: lista (id, tekst)."""
    out = [('czekanie', STATES['czekanie'])]
    out += [(k, t) for k, s, a, t in SEQUENCE]
    out += [(k, STATES[k]) for k in ('proba_ok', 'koniec', 'przerwano')]
    return out
