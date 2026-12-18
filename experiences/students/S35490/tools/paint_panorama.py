# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-only
# Project: Cicha pracownia
"""Przemalowuje panoramę za oknem raz, zamiast w każdej klatce.

Uruchamia na karcie graficznej ten sam filtr "malarski" co main.py
(PAINT_FRAG: filtr Kuwahary, mniej odcieni, ślady pędzla) na całym zdjęciu
i zapisuje wynik obok oryginału. W doświadczeniu okno tylko odczytuje gotowy
obraz: jeden odczyt na piksel zamiast ok. stu.

Uruchom w Vizardzie (potrzebne okno grafiki):
    "C:\\Program Files\\WorldViz\\Vizard8\\bin\\winviz.exe" tools/paint_panorama.py
Opcjonalnie: ścieżka zdjęcia źródłowego i pliku wynikowego (względem projektu):
    winviz.exe tools/paint_panorama.py textures/preller_drive.jpg textures/preller_drive_painted.jpg

Ustawienia filtra (PAINT_RADIUS, PAINT_STEP, PAINT_BANDS, PAINT_STROKES)
skrypt czyta z main.py, więc wygląd można najpierw dobrać na żywo
(PAINT = True w main.py), a potem tu go "utrwalić".
"""
import ast
import os
import re
import sys

import viz
import vizact

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
SRC = 'textures/preller_drive.jpg'
DST = 'textures/preller_drive_painted.jpg'


def main_constants():
    """Stałe z main.py (bez uruchamiania doświadczenia)."""
    tree = ast.parse(open(os.path.join(PROJECT, 'main.py'), encoding='utf-8').read())
    names = {'COMMON_FRAG', 'PAINT_FRAG', 'PAINT_RADIUS', 'PAINT_STEP', 'PAINT_BANDS', 'PAINT_STROKES'}
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id in names:
                found[target.id] = ast.literal_eval(node.value)
    missing = names - set(found)
    if missing:
        raise SystemExit('Brak w main.py: %s' % ', '.join(sorted(missing)))
    return found


def glsl_function(code, signature):
    """Wytnij z kodu GLSL jedną funkcję (od nagłówka do domykającego nawiasu)."""
    start = code.index(signature)
    depth, i = 0, code.index('{', start)
    while True:
        depth += {'{': 1, '}': -1}.get(code[i], 0)
        i += 1
        if depth == 0:
            return code[start:i]


VERT = """
void main()
{
    gl_Position = ftransform();
}
"""


def bake():
    args = sys.argv[1:]
    src = os.path.join(PROJECT, args[0] if args else SRC)
    dst = os.path.join(PROJECT, args[1] if len(args) > 1 else DST)
    c = main_constants()
    keys = [('@PAINT_R@', '%d' % c['PAINT_RADIUS']), ('@PAINT_STEP@', '%.2f' % c['PAINT_STEP']),
            ('@PAINT_BANDS@', '%.1f' % c['PAINT_BANDS']), ('@PAINT_STROKES@', '%.3f' % c['PAINT_STROKES'])]
    paint = c['PAINT_FRAG']
    for key, value in keys:
        paint = paint.replace(key, value)
    leftover = re.findall(r'@\w+@', paint)
    if leftover:
        raise SystemExit('Niewypełnione pola w PAINT_FRAG: %s' % leftover)
    # Piksel okna -> piksel zdjęcia: (gl_FragCoord - dół pasa) + początek kafelka.
    frag = ('uniform vec2 tileOrigin;\nuniform vec2 panoSize;\nuniform float bandY;\n'
            + glsl_function(c['COMMON_FRAG'], 'float hash(vec2 p)') + '\n'
            + glsl_function(c['COMMON_FRAG'], 'float vnoise(vec2 p)') + '\n'
            + paint
            + '\nvoid main()\n{\n'
              '    vec2 px = floor(gl_FragCoord.xy) - vec2(0.0, bandY) + tileOrigin + 0.5;\n'
              '    gl_FragColor = vec4(clamp(paintPano(px / panoSize), 0.0, 1.0), 1.0);\n}\n')

    viz.go()
    viz.MainView.getHeadLight().disable()
    photo = viz.addTexture(src)
    photo.wrap(viz.WRAP_S, viz.REPEAT)
    photo.wrap(viz.WRAP_T, viz.CLAMP_TO_EDGE)
    pw, ph = photo.getSize()[:2]
    print('Zdjęcie: %s (%d x %d)' % (src, pw, ph))

    # Kafelki rysujemy na ekranie i zapisujemy zrzutem. Używamy tylko górnej
    # połowy okna – na dole Vizard Free rysuje swój znak "Powered by Vizard".
    ww, wh = [int(v) for v in viz.window.getSize()]
    band_y = wh // 2 + 8
    tw, th = ww, wh - band_y
    print('Okno %d x %d, kafelek %d x %d' % (ww, wh, tw, th))

    quad = viz.addTexQuad()
    quad.setPosition([0, 0, 2])
    quad.setScale([40, 40, 1])
    quad.texture(photo)
    quad.apply(viz.addShader(vert=VERT, frag=frag))
    quad.apply(viz.addUniformInt('pano', 0))
    quad.apply(viz.addUniformFloat('panoSize', [float(pw), float(ph)]))
    quad.apply(viz.addUniformFloat('bandY', float(band_y)))
    origin = viz.addUniformFloat('tileOrigin', [0.0, 0.0])
    quad.apply(origin)
    viz.MainView.setPosition([0, 0, 0])
    viz.MainView.setEuler([0, 0, 0])

    tiles = [(x, y) for y in range(0, ph, th) for x in range(0, pw, tw)]
    grab = viz.addBlankTexture([ww, wh], format=viz.TEX_RGB)
    image = bytearray(pw * ph * 3)
    state = dict(i=0, wait=0)

    def store(tile):
        data = grab.getImageData()
        bpp = len(data) // (ww * wh)
        x0, y0 = tile
        w, h = min(tw, pw - x0), min(th, ph - y0)
        for r in range(h):
            row = (band_y + r) * ww * bpp
            line = data[row:row + w * bpp]
            if bpp == 4:
                line = bytes(b for i, b in enumerate(line) if i % 4 != 3)
            at = ((y0 + r) * pw + x0) * 3
            image[at:at + w * 3] = line

    def step():
        i = state['i']
        if state['wait'] == 0:
            if i >= len(tiles):
                out = viz.addBlankTexture([pw, ph], format=viz.TEX_RGB)
                out.setImageData(bytes(image), [pw, ph], viz.TEX_RGB)
                out.save(dst)
                print('Zapisano: %s' % dst)
                viz.quit()
                return
            origin.set([float(tiles[i][0]), float(tiles[i][1])])
            state['wait'] = 1
        elif state['wait'] == 3:
            viz.window.screenCapture(grab)
        elif state['wait'] == 5:
            store(tiles[i])
            state['i'] = i + 1
            state['wait'] = -1
            if state['i'] % 10 == 0:
                print('kafelek %d / %d' % (state['i'], len(tiles)))
        state['wait'] += 1
    vizact.onupdate(0, step)


bake()
