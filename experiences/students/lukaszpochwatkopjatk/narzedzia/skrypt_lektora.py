# -*- coding: utf-8 -*-
# Copyright (c) 2026 lukaszpochwatkoPJATK
# SPDX-License-Identifier: GPL-3.0-only
"""Skrypt lektora (voice over) na podstawie teksty.py.

    python narzedzia/skrypt_lektora.py            # zapisuje pl/SKRYPT_LEKTORA.md
    python narzedzia/skrypt_lektora.py --espeak   # dodatkowo robocze nagrania syntezatorem
                                                  # espeak-ng do assets/lektor/ (tylko do
                                                  # sprawdzenia synchronizacji, nie do badań)

main.py odtwarza assets/lektor/<id>.wav, jeśli plik istnieje. Nagrania
docelowe: własny głos lub głos osoby, która zgodziła się na publikację
nagrania na licencji projektu (wpisz ją do pl/LICENCJE_ZASOBOW.md).
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, ROOT)
import teksty  # noqa: E402

STAGE_START = {'intro': 0, 'exercise': 60, 'closing': 225}
STAGE_NAME = {'intro': 'Wprowadzenie', 'exercise': 'Ćwiczenie', 'closing': 'Zakończenie'}


def time_of(key):
    for k, stage, start, _cond, text in teksty.SEQUENCE:
        if k == key:
            s = STAGE_START[stage] + start
            return '%d:%02d' % (s // 60, s % 60), STAGE_NAME[stage]
    for painting, steps in teksty.CLOSING.items():
        for k, start, text in steps:
            if k == key:
                s = STAGE_START['closing'] + start
                name = 'Zakończenie (%s)' % ('„Gwiaździsta noc”' if painting else 'własny obraz bez opisu')
                return '%d:%02d' % (s // 60, s % 60), name
    return '—', 'stan'


def write_md():
    lines = [
        '[Wersja angielska](../en/README.md#voice-over)',
        '',
        '# Skrypt lektora',
        '',
        'Plik generowany przez `narzedzia/skrypt_lektora.py` z `teksty.py` – nie edytuj go ręcznie.',
        '',
        'Każdy komunikat nagraj jako osobny plik `assets/lektor/<id>.wav` (mono, 16 bit, 22–48 kHz).',
        'Mów spokojnie, w tempie wolniejszym niż zwykła rozmowa, z krótką pauzą po każdej linii.',
        'Nagranie komunikatu z osi czasu powinno trwać krócej niż odstęp do następnego (zwykle 15–45 s).',
        'Bez pliku dany komunikat jest tylko napisem. Komunikaty „czekanie”, „pauza” i „rzut” nie są czytane.',
        '',
        '| Id (plik .wav) | Czas | Etap | Tekst |',
        '|---|---|---|---|',
    ]
    for key, text in teksty.all_messages():
        if key in teksty.NO_VOICE:
            continue
        t, stage = time_of(key)
        lines.append('| `%s` | %s | %s | %s |' % (key, t, stage, text.replace('\n', ' ').replace('{obraz}', '„Gwiaździsta noc” – Vincent van Gogh (1889)')))
    path = os.path.join(ROOT, 'pl', 'SKRYPT_LEKTORA.md')
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print('zapisano', os.path.normpath(path))


def espeak():
    out = os.path.join(ROOT, 'assets', 'lektor')
    os.makedirs(out, exist_ok=True)
    for key, text in teksty.all_messages():
        if key in teksty.NO_VOICE:
            continue
        text = text.replace('\n', ' ').replace('{obraz}', 'Gwiaździsta noc, Vincent van Gogh')
        subprocess.check_call(['espeak-ng', '-v', 'pl', '-s', '135', '-w', os.path.join(out, key + '.wav'), text])
        print('robocze nagranie', key)


if __name__ == '__main__':
    write_md()
    if '--espeak' in sys.argv:
        espeak()
