# -*- coding: utf-8 -*-
# Copyright (c) 2026 Dawid K. s35108
# SPDX-License-Identifier: GPL-3.0-only
"""Kopie modeli GLB/glTF dla Vizarda: tylko tekstura koloru (baseColor), rozjaśniona.

Po co: Vizard bez shaderów PBR nakłada na model wszystkie jego tekstury naraz, więc mapa normalnych
(niebiesko-fioletowa) barwi kamienie i wazę na fioletowo, a mapa chropowatości przyciemnia. Przeglądarka
liczy z nich oświetlenie. Tu zostaje sama tekstura koloru, mnożona przez współczynnik jasności, bo przeglądarka
dodaje światło słońca, nieba i ekspozycję, a model bez oświetlenia w Vizardzie pokazuje tylko teksturę.

Wynik: assets/wyspa/vizard/modele/<ta sama ścieżka>.glb (glTF zamienione na GLB). Oryginały bez zmian.
Uruchomienie z folderu daku720: python3 narzedzia/modele_vizard.py  (wymaga Pillow)
"""
import io
import json
import os
import struct
import sys
from PIL import Image

KATALOG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(KATALOG, 'assets', 'wyspa')
WYJ = os.path.join(A, 'vizard', 'modele')
MAKS_PX = 1024

# Rozjaśnienie tekstury koloru według rodzaju modelu (dobrane do zrzutów z Vizarda z 18.12.2026,
# podniesione razem z mocniejszym słońcem).
def jasnosc(sciezka):
    if sciezka.startswith('palmy'):
        return 1.6
    if any(n in sciezka for n in ('fern', 'anthurium', 'calathea', 'pachira')):
        return 1.5
    if sciezka.startswith('otoczenie'):
        return 1.3
    return 1.15


def wczytaj(sciezka):
    # Zwraca (json, funkcja zwracająca bajty bufferView, funkcja zwracająca bajty obrazu).
    if sciezka.endswith('.glb'):
        d = open(sciezka, 'rb').read()
        n = struct.unpack('<I', d[12:16])[0]
        j = json.loads(d[20:20 + n])
        p = 20 + n
        bin_ = b''
        if p < len(d):
            m = struct.unpack('<I', d[p:p + 4])[0]
            bin_ = d[p + 8:p + 8 + m]
        bufory = [bin_]
    else:
        j = json.load(open(sciezka, encoding='utf-8'))
        folder = os.path.dirname(sciezka)
        bufory = [open(os.path.join(folder, b['uri']), 'rb').read() for b in j.get('buffers', [])]

    def widok(i):
        bv = j['bufferViews'][i]
        b = bufory[bv.get('buffer', 0)]
        o = bv.get('byteOffset', 0)
        return b[o:o + bv['byteLength']]

    def obraz(i):
        im = j['images'][i]
        if 'bufferView' in im:
            return widok(im['bufferView'])
        return open(os.path.join(os.path.dirname(sciezka), im['uri']), 'rb').read()
    return j, widok, obraz


def przetworz_obraz(dane, gain, ma_alfe):
    im = Image.open(io.BytesIO(dane))
    im.load()
    alfa = None
    if im.mode in ('RGBA', 'LA') or (im.mode == 'P' and 'transparency' in im.info):
        im = im.convert('RGBA')
        alfa = im.getchannel('A')
    rgb = im.convert('RGB')
    if max(rgb.size) > MAKS_PX:
        s = MAKS_PX / max(rgb.size)
        nowy = (max(1, round(rgb.size[0] * s)), max(1, round(rgb.size[1] * s)))
        rgb = rgb.resize(nowy, Image.LANCZOS)
        if alfa is not None:
            alfa = alfa.resize(nowy, Image.LANCZOS)
    if gain != 1.0:
        rgb = rgb.point(lambda v: min(255, int(v * gain + .5)))
    out = io.BytesIO()
    if alfa is not None and ma_alfe:
        rgb.putalpha(alfa)
        rgb.save(out, 'PNG', optimize=True)
        return out.getvalue(), 'image/png'
    rgb.save(out, 'JPEG', quality=90)
    return out.getvalue(), 'image/jpeg'


def przerob(wzgl):
    sciezka = os.path.join(A, wzgl)
    j, widok, obraz = wczytaj(sciezka)
    gain = jasnosc(wzgl)
    tekstury = j.get('textures', [])
    nowe_tex, mapa_tex = [], {}
    obrazy_alfa = {}
    for m in j.get('materials', []):
        pbr = m.get('pbrMetallicRoughness', {})
        nowy_pbr = {}
        if 'baseColorFactor' in pbr:
            nowy_pbr['baseColorFactor'] = pbr['baseColorFactor']
        if 'baseColorTexture' in pbr:
            t = pbr['baseColorTexture']['index']
            if t not in mapa_tex:
                mapa_tex[t] = len(nowe_tex)
                nowe_tex.append(dict(tekstury[t]))
            nowy_pbr['baseColorTexture'] = {'index': mapa_tex[t]}
            zrodlo = tekstury[t].get('source')
            if zrodlo is not None:
                obrazy_alfa[zrodlo] = obrazy_alfa.get(zrodlo, False) or m.get('alphaMode', 'OPAQUE') != 'OPAQUE'
        nowy_pbr['metallicFactor'] = 0.0
        nowy_pbr['roughnessFactor'] = 1.0
        for k in [k for k in m if k not in ('name', 'alphaMode', 'alphaCutoff', 'doubleSided')]:
            del m[k]
        m['pbrMetallicRoughness'] = nowy_pbr
        if wzgl.startswith('palmy') and m.get('alphaMode') == 'BLEND':
            m['alphaMode'] = 'MASK'          # jak w przeglądarce: liście z progiem alfy, bez sortowania
            m['alphaCutoff'] = .5
    # obrazy: tylko te, których używają tekstury koloru
    nowe_obrazy, mapa_obr = [], {}
    for t in nowe_tex:
        s = t.get('source')
        if s is None:
            continue
        if s not in mapa_obr:
            mapa_obr[s] = len(nowe_obrazy)
            dane, mime = przetworz_obraz(obraz(s), gain, obrazy_alfa.get(s, False))
            nowe_obrazy.append({'dane': dane, 'mimeType': mime, 'name': j['images'][s].get('name', 'kolor%d' % s)})
        t['source'] = mapa_obr[s]
        t.pop('extensions', None)
    # nowy bufor: wszystkie bufferView poza obrazami, potem nowe obrazy
    obrazowe = {im['bufferView'] for im in j.get('images', []) if 'bufferView' in im}
    bin_, nowe_bv, mapa_bv = bytearray(), [], {}
    for i, bv in enumerate(j.get('bufferViews', [])):
        if i in obrazowe:
            continue
        while len(bin_) % 4:
            bin_ += b'\0'
        dane = widok(i)
        nb = {k: v for k, v in bv.items() if k not in ('buffer', 'byteOffset')}
        nb.update(buffer=0, byteOffset=len(bin_), byteLength=len(dane))
        mapa_bv[i] = len(nowe_bv)
        nowe_bv.append(nb)
        bin_ += dane
    for a in j.get('accessors', []):
        if 'bufferView' in a:
            a['bufferView'] = mapa_bv[a['bufferView']]
        sp = a.get('sparse')
        if sp:
            sp['indices']['bufferView'] = mapa_bv[sp['indices']['bufferView']]
            sp['values']['bufferView'] = mapa_bv[sp['values']['bufferView']]
    obrazy_json = []
    for o in nowe_obrazy:
        while len(bin_) % 4:
            bin_ += b'\0'
        nowe_bv.append({'buffer': 0, 'byteOffset': len(bin_), 'byteLength': len(o['dane'])})
        obrazy_json.append({'bufferView': len(nowe_bv) - 1, 'mimeType': o['mimeType'], 'name': o['name']})
        bin_ += o['dane']
    while len(bin_) % 4:
        bin_ += b'\0'
    j['bufferViews'] = nowe_bv
    j['buffers'] = [{'byteLength': len(bin_)}]
    j['images'] = obrazy_json
    j['textures'] = nowe_tex
    if not nowe_tex:
        j.pop('textures', None)
        j.pop('images', None)
    for k in ('extensionsUsed', 'extensionsRequired'):
        if k in j:
            j[k] = [e for e in j[k] if not e.startswith('KHR_materials')]
            if not j[k]:
                del j[k]
    tekst = json.dumps(j, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    while len(tekst) % 4:
        tekst += b' '
    calosc = 12 + 8 + len(tekst) + 8 + len(bin_)
    glb = struct.pack('<III', 0x46546C67, 2, calosc) + struct.pack('<II', len(tekst), 0x4E4F534A) + tekst \
        + struct.pack('<II', len(bin_), 0x004E4942) + bytes(bin_)
    cel = os.path.join(WYJ, os.path.splitext(wzgl)[0] + '.glb')
    os.makedirs(os.path.dirname(cel), exist_ok=True)
    open(cel, 'wb').write(glb)
    return cel, os.path.getsize(sciezka), len(glb)


def main():
    lista = []
    for folder, _, pliki in os.walk(A):
        if os.path.join('wyspa', 'vizard') in folder:
            continue
        for p in pliki:
            if p.endswith(('.glb', '.gltf')):
                lista.append(os.path.relpath(os.path.join(folder, p), A))
    razem = 0
    for wzgl in sorted(lista):
        cel, przed, po = przerob(wzgl)
        razem += po
        print('%-55s %6.2f MB -> %5.2f MB  (jasność x%.2f)' % (wzgl, przed / 1e6, po / 1e6, jasnosc(wzgl)))
    print('Razem: %.1f MB w %s' % (razem / 1e6, os.path.relpath(WYJ, KATALOG)))


if __name__ == '__main__':
    sys.exit(main())
