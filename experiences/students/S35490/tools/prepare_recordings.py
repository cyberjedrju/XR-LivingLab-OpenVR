# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-only
# Project: Cicha pracownia
"""Przygotowuje nagrania (CC0) do roli czterech kotwic dźwiękowych.

Wystarcza biblioteka standardowa:
    "C:\\Program Files\\WorldViz\\Vizard8\\bin\\python.exe" tools/prepare_recordings.py <katalog>
<katalog> zawiera oryginalne pliki WAV pobrane ze źródeł wymienionych
w pl/LICENCJE_ZASOBOW.md (nazwy jak w tabeli RECIPES poniżej). Oryginały nie
są częścią repozytorium – trafiają do niego tylko przygotowane pliki.

Z każdym nagraniem skrypt robi to samo:
  * miesza kanały do mono (dźwięk 3D w Vizardzie wymaga plików mono),
  * wycina fragment (początek i długość z RECIPES; None = najspokojniejszy,
    najbardziej "zajęty" fragment wybrany automatycznie),
  * usuwa składową stałą i dudnienie poniżej 70 Hz,
  * wyrównuje głośność i miękko spłaszcza pojedyncze głośne stuki,
  * dodaje krótkie wejście i wyjście z ciszy, żeby pętla nie miała szwu,
  * zapisuje WAV mono, 16 bitów, w katalogu sounds/.
"""
import array
import math
import os
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'sounds')

# wynik: (plik źródłowy, początek [s] albo None, długość [s] albo None = całość,
#         docelowy poziom RMS głośniejszej połowy nagrania)
# Pliki źródłowe: https://bigsoundbank.com (Joseph Sardin, CC0), wariant "BWF";
# numer w nazwie pliku to numer dźwięku w serwisie.
RECIPES = {
    'pedzel.wav': ('1106.wav', 0.0, None, .070),    # Brush on wood
    'olowek.wav': ('0221.wav', 0.0, None, .070),    # Pencil #1
    'woda.wav': ('0651.wav', 0.0, None, .070),      # Stir in water #2
    'paleta.wav': ('0686.wav', None, 30.0, .060),   # Yoghurt pot
}
MAX_GAIN = 6.0           # ciche nagranie nie jest wzmacniane bez końca (szum)
CEILING = .60            # pojedyncze stuki są miękko spłaszczane do tego poziomu


def read_mono(path):
    """Wczytaj WAV PCM (8/16/24/32 bit, dowolna liczba kanałów) jako mono float."""
    with wave.open(path, 'rb') as f:
        channels, width, rate, frames = (f.getnchannels(), f.getsampwidth(),
                                         f.getframerate(), f.getnframes())
        raw = f.readframes(frames)
    if width == 2:
        data = array.array('h')
        data.frombytes(raw[:len(raw) // 2 * 2])
        if sys.byteorder != 'little':
            data.byteswap()
        scale = 32768.0
    elif width == 4:
        data = array.array('i')
        data.frombytes(raw[:len(raw) // 4 * 4])
        if sys.byteorder != 'little':
            data.byteswap()
        scale = 2147483648.0
    elif width == 3:
        lo, mid, hi = raw[0::3], raw[1::3], raw[2::3]
        data = [((h - 256 if h > 127 else h) << 16) | (m << 8) | l for l, m, h in zip(lo, mid, hi)]
        scale = 8388608.0
    elif width == 1:
        data = [b - 128 for b in raw]
        scale = 128.0
    else:
        raise ValueError('nieobslugiwana szerokosc probki: %d' % width)
    n = len(data) // channels
    if channels == 1:
        mono = [v / scale for v in data]
    else:
        k = 1.0 / (scale * channels)
        mono = [sum(data[i * channels:(i + 1) * channels]) * k for i in range(n)]
    return mono, rate, dict(channels=channels, bits=width * 8, seconds=n / float(rate))


def highpass(x, rate, freq):
    """Filtr górnoprzepustowy pierwszego rzędu (usuwa dudnienie i składową stałą)."""
    rc = 1.0 / (2 * math.pi * freq)
    a = rc / (rc + 1.0 / rate)
    y = [0.0] * len(x)
    prev_x = prev_y = 0.0
    for i, v in enumerate(x):
        prev_y = a * (prev_y + v - prev_x)
        prev_x = v
        y[i] = prev_y
    return y


def block_rms(x, rate, step=.05):
    n = max(1, int(rate * step))
    return [math.sqrt(sum(v * v for v in x[i:i + n]) / n) for i in range(0, len(x) - n + 1, n)], step


def pick_window(x, rate, seconds):
    """Początek fragmentu o podanej długości: dużo dźwięku, mało nagłych szczytów."""
    levels, step = block_rms(x, rate)
    size = int(seconds / step)
    if size >= len(levels):
        return 0.0
    best, best_score = 0, None
    hop = max(1, int(.5 / step))
    for start in range(0, len(levels) - size + 1, hop):
        chunk = sorted(levels[start:start + size])
        median, top = chunk[len(chunk) // 2], chunk[-1] or 1e-9
        score = median - .25 * top          # wysoka mediana, niski najgłośniejszy blok
        if best_score is None or score > best_score:
            best, best_score = start, score
    return best * step


def prepare(source, start, seconds, target_rms, fade_in=.25, fade_out=.6):
    x, rate, info = read_mono(source)
    x = highpass(x, rate, 70.0)
    if seconds is None or seconds > info['seconds']:
        seconds = info['seconds']
    if start is None:
        start = pick_window(x, rate, seconds)
    i0 = int(start * rate)
    x = x[i0:i0 + int(seconds * rate)]
    # głośność: do docelowego RMS "aktywnych" bloków; szczyty miękko spłaszczone
    levels, _ = block_rms(x, rate)
    active = sorted(levels)[int(len(levels) * .5):] or [1e-9]
    gain = min(MAX_GAIN, target_rms / (sum(active) / len(active) or 1e-9))
    ceiling = CEILING
    x = [ceiling * math.tanh(v * gain / ceiling) for v in x]
    n, ni, no = len(x), int(fade_in * rate), int(fade_out * rate)
    for i in range(min(ni, n)):
        x[i] *= math.sin(.5 * math.pi * i / ni) ** 2
    for i in range(min(no, n)):
        x[n - 1 - i] *= math.sin(.5 * math.pi * i / no) ** 2
    peak = max(abs(v) for v in x)
    rms = math.sqrt(sum(v * v for v in x) / n)
    return x, rate, dict(info, start=start, length=n / float(rate), gain=gain, peak=peak, rms=rms)


def save(path, samples, rate):
    data = array.array('h', bytes(2 * len(samples)))
    for i, v in enumerate(samples):
        data[i] = int(max(-1.0, min(1.0, v)) * 32767)
    if sys.byteorder != 'little':
        data.byteswap()
    with wave.open(path, 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(data.tobytes())


def main(folder):
    if not RECIPES:
        print('Tabela RECIPES jest pusta – wpisz pliki źródłowe.')
        return
    for name, (source, start, seconds, target) in sorted(RECIPES.items()):
        path = os.path.join(folder, source)
        if not os.path.exists(path):
            print('BRAK   %-12s <- %s' % (name, source))
            continue
        samples, rate, info = prepare(path, start, seconds, target)
        save(os.path.join(OUT, name), samples, rate)
        print('zapisano %-11s <- %-12s %d Hz, %d bit, %d kan., %.1f s | od %.1f s, %.1f s, '
              'wzmocnienie x%.1f, szczyt %.2f, rms %.3f'
              % (name, source, rate, info['bits'], info['channels'], info['seconds'],
                 info['start'], info['length'], info['gain'], info['peak'], info['rms']))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        print(__doc__)
    else:
        main(sys.argv[1])
