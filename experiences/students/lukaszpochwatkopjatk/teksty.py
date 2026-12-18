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
#   Ćwiczenie     60–225 s
#   Zakończenie  225–300 s (mgła rozwiewa się ok. 10 s, potem minuta uważności z obrazem)
# (identyfikator, etap, od której sekundy etapu, warunek, tekst)
# Warunek: None – zawsze; 'przed_proba' – dopóki uczestnik nie rzucił pierwszej
# myśli; 'po_probie' – po pierwszym rzucie. Instrukcja rzutu zostaje więc na
# ekranie, dopóki uczestnik jej nie wykona, i nie znika po upływie czasu.
SEQUENCE = [
    ('wstep_1', 'intro', 0, None,
     'Witaj. Przed Tobą ok. 5 minut ćwiczenia.\nNiebo zasnuwa mgła – za nią ukryty jest obraz.\n'
     'W każdej chwili możesz zrobić pauzę albo wyjść.'),
    ('wstep_2', 'intro', 9, 'przed_proba',
     'Spróbuj: przytrzymaj spust przy głowie\n(na monitorze: SPACJĘ), zamachnij się\ni puść – myśl poleci w niebo jako kula światła.'),
    ('wstep_3', 'intro', 9, 'po_probie',
     'Tak będzie wyglądać ćwiczenie.\nNie musisz nazywać myśli ani nikomu ich zdradzać.\n'
     'Wystarczy, że zauważysz myśl i ją puścisz.'),
    ('cwiczenie_1', 'exercise', 0, None,
     'Ćwiczenie się zaczyna.\nPozwól myślom przychodzić i odchodzić.\n'
     'Gdy jedna z nich się zatrzyma – wyciągnij ją i puść.'),
    ('cwiczenie_2', 'exercise', 45, None,
     'Za mgłą myśli jest obraz.\nKażda myśl, którą puszczasz, odsłania jego fragment.'),
    ('cwiczenie_3', 'exercise', 95, None,
     'Możesz puścić kolejną myśl albo tylko patrzeć\n'
     'na to, co już widać: kolory, ruch pociągnięć pędzla.\nNie ma właściwej liczby myśli.'),
    ('cwiczenie_4', 'exercise', 140, None,
     'Jeśli myśl wraca, to normalne.\nMożesz ją puścić jeszcze raz.\nObraz zostaje na miejscu.'),
]

# Etap 3: minutowe ćwiczenie uważności z odsłoniętym obrazem. Opis prowadzi
# wzrok po konkretnych częściach dzieła, więc zależy od obrazu (klucz = nazwa
# pliku bez rozszerzenia). Dla własnych obrazów bez opisu – wersja ogólna.
# (identyfikator, od której sekundy etapu, tekst)
CLOSING = {
    'gwiazdzista_noc': [
        ('zakonczenie_1', 0,
         'Mgła się rozwiewa. Obraz jest już cały.\nNie musisz już nic robić. Weź spokojny oddech.'),
        ('zakonczenie_2', 10,
         'Spójrz w lewo, na ciemny cyprys.\nWznosi się jak płomień od ziemi aż po niebo.\nPrzesuń wzrok powoli od jego podstawy po czubek.'),
        ('zakonczenie_3', 22,
         'Teraz środek nieba – wielki wir.\nPodążaj wzrokiem za jego liniami, bez pośpiechu.\nNiech oddech płynie w swoim tempie.'),
        ('zakonczenie_4', 34,
         'Po prawej, wysoko – pomarańczowy sierp księżyca w żółtej poświacie.\nWokół gwiazdy, każda w swoim kręgu światła.\nWybierz jedną i przyjrzyj się jej.'),
        ('zakonczenie_5', 46,
         'Zejdź wzrokiem w dół, do śpiącego miasteczka.\nŚwiecące okna, wieża kościoła, łagodne wzgórza.\nNiebo nad nim wiruje, a ono trwa spokojnie.'),
        ('zakonczenie_6', 58,
         'Popatrz jeszcze raz na cały obraz.\nZauważ kontakt stóp z podłożem\ni dźwięki w swoim pokoju.'),
    ],
    None: [
        ('zakonczenie_ogolne_1', 0,
         'Mgła się rozwiewa. Obraz jest już cały.\nNie musisz już nic robić. Weź spokojny oddech.'),
        ('zakonczenie_ogolne_2', 10,
         'Znajdź najjaśniejsze miejsce obrazu.\nZatrzymaj na nim wzrok przez kilka oddechów.'),
        ('zakonczenie_ogolne_3', 24,
         'Teraz najciemniejsze miejsce.\nZauważ, jak kolory przechodzą jeden w drugi.'),
        ('zakonczenie_ogolne_4', 38,
         'Poszukaj linii albo kształtu, który prowadzi wzrok.\nPodążaj za nim powoli, bez pośpiechu.'),
        ('zakonczenie_ogolne_5', 54,
         'Popatrz jeszcze raz na cały obraz.\nZauważ kontakt stóp z podłożem\ni dźwięki w swoim pokoju.'),
    ],
}


def closing_steps(painting=None):
    return CLOSING.get(painting, CLOSING[None])


# Komunikaty stanu (poza osią czasu). {obraz} (tytuł – autor (rok)) wstawia main.py.
STATES = {
    'czekanie': ('Łąka pod zamglonym niebem\nStań lub usiądź wygodnie.\n'
                 'Gdy będziesz gotowy lub gotowa – zacznij.'),
    'pauza': 'Pauza\nMożesz tu zostać, ile chcesz.\nĆwiczenie poczeka.',
    'proba_ok': 'Właśnie tak.\nMyśl odeszła, a na niebie coś się odsłoniło.',
    'rzut': 'Myśl rozpływa się w mgle i znika.\nZobacz, co odsłoniło się na niebie.',
    'koniec': ('To jest {obraz}.\nMyśli odeszły, obraz został.\n'
               'Możesz patrzeć dalej, jak długo chcesz.'),
    'przerwano': ('Ćwiczenie zakończone wcześniej – to w porządku.\n'
                  'To jest {obraz}.\nMożesz jeszcze popatrzeć albo wyjść.'),
}

# Komunikaty, których lektor nie czyta (techniczne albo bardzo krótkie).
NO_VOICE = {'czekanie', 'pauza', 'rzut'}

# Linia ze sterowaniem pod napisem – osobna i zależna od stanu, żeby główny
# napis mówił, co robić, a nie którym klawiszem.
HINTS = {
    'czekanie': 'ENTER / A – start      ESC / B – wyjdź',
    'trwa': 'SPACJA / spust: przytrzymaj i puść      P / B – pauza',
    'pauza': 'P / B – wróć      E / A – zakończ teraz      ESC – wyjdź',
    'koniec': 'R / A – od nowa      ESC / B – wyjdź',
}


def stage_message(stage, seconds_in_stage, trial_done=False, painting=None):
    """Zwraca (identyfikator, tekst) komunikatu dla danego etapu i czasu.
    painting – nazwa pliku obrazu bez rozszerzenia (dla etapu zakończenia)."""
    current = None
    if stage == 'closing':
        for key, start, text in closing_steps(painting):
            if seconds_in_stage >= start:
                current = (key, text)
        return current
    for key, st, start, cond, text in SEQUENCE:
        if st != stage or seconds_in_stage < start:
            continue
        if (cond == 'przed_proba' and trial_done) or (cond == 'po_probie' and not trial_done):
            continue
        current = (key, text)
    return current


def all_messages():
    """Wszystkie komunikaty w kolejności sesji: lista (id, tekst)."""
    out = [('czekanie', STATES['czekanie'])]
    out += [(k, t) for k, s, a, c, t in SEQUENCE[:2]]
    out += [('proba_ok', STATES['proba_ok'])]
    out += [(k, t) for k, s, a, c, t in SEQUENCE[2:]]
    out += [(k, t) for k, a, t in CLOSING['gwiazdzista_noc']]
    out += [(k, STATES[k]) for k in ('koniec', 'przerwano')]
    out += [(k, t) for k, a, t in CLOSING[None]]
    return out
