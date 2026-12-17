# -*- coding: utf-8 -*-
"""generuj_dzielo.py — generator obrazu „Próg” (doświadczenie „Trzy głosy, jeden obraz”).

Rysuje abstrakcyjną kompozycję: zmierzch, pas światła nad horyzontem,
dwie nieokreślone sylwetki. Zero zależności poza biblioteką standardową
(zlib + struct) — obraz powstaje w sekundę i jest w pełni odtwarzalny.

Użycie:  python generuj_dzielo.py [plik_wyjscia.png]
Domyślny wynik: dzielo.png obok skryptu.

Autor: Davyd Kulikov (s36299-DK), 2026. Licencja: GPL-3.0 (zgodna z repozytorium).
"""

import math
import os
import random
import struct
import sys
import zlib

W, H = 1200, 800
SEED = 20261217  # determinizm: ta sama kompozycja za każdym uruchomieniem


def lerp(a, b, t):
    return a + (b - a) * max(0.0, min(1.0, t))


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def main(out_path):
    rng = random.Random(SEED)

    # Paleta zmierzchu (0..1)
    top = (0.06, 0.08, 0.17)
    mid = (0.24, 0.20, 0.30)
    low = (0.09, 0.08, 0.11)
    glow = (0.92, 0.62, 0.26)

    # Szum horyzontu: suma sinusów (deterministyczny „pływający” pas)
    ph = [rng.uniform(0, math.tau) for _ in range(6)]
    fr = [rng.uniform(0.4, 2.6) for _ in range(6)]

    def horizon_noise(x, y):
        v = 0.0
        for k in range(6):
            v += math.sin(x * fr[k] * 6.0 + y * fr[k] * 2.0 + ph[k])
        return v / 6.0

    # Sylwetki: ciemne, nieokreślone kształty (ambigwalna interpretacja)
    # każdy: (cx, cy, rx, ry, rot, ciemność, poszarpanie krawędzi)
    shapes = [
        (0.50, 0.64, 0.16, 0.42, 0.05, 0.88, 0.10),   # główna, centralna
        (0.71, 0.66, 0.09, 0.30, -0.12, 0.55, 0.16),  # druga, wyblakła
        (0.30, 0.68, 0.07, 0.24, 0.20, 0.42, 0.18),   # trzecia, tliwa
    ]

    def silhouette(x, y):
        """Zwraca [0,1] — jak mocno kształt przyciemnia piksel."""
        m = 0.0
        for cx, cy, rx, ry, rot, dark, jag in shapes:
            dx, dy = x - cx, y - cy
            ca, sa = math.cos(rot), math.sin(rot)
            u = (dx * ca + dy * sa) / rx
            v = (-dx * sa + dy * ca) / ry
            r = math.sqrt(u * u + v * v)
            # krawędź rozmyta + poszarpana szumem
            edge = smoothstep(1.0 + jag, 1.0 - jag - 0.25, r)
            edge *= 0.75 + 0.25 * (0.5 + 0.5 * horizon_noise(x * 3.1 + 7.0, y * 3.1 + 3.0))
            m = max(m, edge * dark)
        return m

    rows = []
    grain_rng = random.Random(SEED + 1)
    for py in range(H):
        ty = py / (H - 1)
        row = bytearray()
        for px in range(W):
            tx = px / (W - 1)

            # Barwa tła: pionowy gradient + pas złamanego światła przy horyzoncie
            if ty < 0.55:
                t = ty / 0.55
                r = lerp(top[0], mid[0], t)
                g = lerp(top[1], mid[1], t)
                b = lerp(top[2], mid[2], t)
            else:
                t = (ty - 0.55) / 0.45
                r = lerp(mid[0], low[0], t)
                g = lerp(mid[1], low[1], t)
                b = lerp(mid[2], low[2], t)

            # pas światła: centrowany na ty=0.60, faluje wzdłuż x
            band_center = 0.60 + 0.012 * horizon_noise(tx * 2.0, 0.5)
            glow_t = math.exp(-((ty - band_center) / 0.055) ** 2)
            glow_t *= 0.75 + 0.25 * (0.5 + 0.5 * horizon_noise(tx * 4.0 + 11.0, ty * 4.0))
            r += glow[0] * glow_t * 0.85
            g += glow[1] * glow_t * 0.80
            b += glow[2] * glow_t * 0.75

            # sylwetki
            s = silhouette(tx, ty)
            r = lerp(r, 0.045, s)
            g = lerp(g, 0.045, s)
            b = lerp(b, 0.075, s)

            # ziarno (delikatne, filmowe) — amplituda w jednostjach 0..1
            n = (grain_rng.random() - 0.5) * (14.0 / 255.0)
            r += n
            g += n
            b += n

            # winieta
            vx, vy = (tx - 0.5) * 2.0, (ty - 0.5) * 2.0
            vig = 1.0 - 0.32 * (vx * vx + vy * vy) * 0.5
            r *= vig
            g *= vig
            b *= vig

            row += bytes((
                max(0, min(255, int(r * 255.0))),
                max(0, min(255, int(g * 255.0))),
                max(0, min(255, int(b * 255.0))),
            ))
        rows.append(bytes(row))

    raw = b''.join(b'\x00' + r for r in rows)  # filtr None dla każdego wiersza

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))

    with open(out_path, 'wb') as f:
        f.write(png)
    print('OK:', out_path, len(png), ' bajtow')


if __name__ == '__main__':
    dest = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dzielo.png')
    main(dest)
