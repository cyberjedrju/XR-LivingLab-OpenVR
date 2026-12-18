# -*- coding: utf-8 -*-
# Copyright (c) 2026 Dawid K. s35108
# SPDX-License-Identifier: GPL-3.0-only
"""Zasoby dla wersji Vizarda (main.py), generowane z tych samych założeń co web/index.html.

Uruchomienie (macOS, Python 3 z numpy):  python3 narzedzia/generuj_zasoby_vizard.py
Wynik: assets/wyspa/vizard/
  ui/*.png      gradienty, winieta, kartka dziennika, ikony (odpowiedniki CSS z wersji przeglądarkowej)
  dzwieki/*.wav dźwięki, które przeglądarka generuje na żywo przez Web Audio (kroki, sygnał podpowiedzi,
                cięcie kamery, kartkowanie, odkrycie, kopanie), wyrenderowane do plików
  nagrania/*.wav  nagrania OGG przekonwertowane do WAV, bo Vizard 8 nie odtwarza OGG (DirectShow: wav, wma, mp3)
Konwersja OGG -> WAV używa `afconvert` (wbudowany w macOS). Na innym systemie: ffmpeg z tymi samymi parametrami.
"""
import os
import struct
import subprocess
import sys
import wave
import zlib

import numpy as np

KAT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(KAT, 'assets', 'wyspa')
WY = os.path.join(A, 'vizard')
SR = 22050
rng = np.random.default_rng(720)


# ---------------------------------------------------------------- PNG
def zapisz_png(nazwa, rgba):
    rgba = np.clip(rgba, 0, 1)
    h, w, _ = rgba.shape
    dane = (rgba * 255 + .5).astype(np.uint8)
    surowe = b''.join(b'\x00' + dane[y].tobytes() for y in range(h))
    def blok(typ, tresc):
        return struct.pack('>I', len(tresc)) + typ + tresc + struct.pack('>I', zlib.crc32(typ + tresc) & 0xffffffff)
    png = b'\x89PNG\r\n\x1a\n' + blok(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
    png += blok(b'IDAT', zlib.compress(surowe, 9)) + blok(b'IEND', b'')
    sciezka = os.path.join(WY, 'ui', nazwa)
    with open(sciezka, 'wb') as p:
        p.write(png)
    print('PNG', nazwa, w, 'x', h)


def schodki(t, punkty):
    # Gradient z punktami (pozycja, wartość), liniowo między nimi, jak stopnie w CSS.
    xs = [p for p, _ in punkty]
    ys = [v for _, v in punkty]
    return np.interp(t, xs, ys)


def kolor(rgb, alfa):
    h, w = alfa.shape
    out = np.zeros((h, w, 4))
    out[..., 0], out[..., 1], out[..., 2] = [c / 255.0 for c in rgb]
    out[..., 3] = alfa
    return out


def nad(gora, dol):
    # Składanie „gora na dol” (source-over), kolory nieprzemnożone.
    a = gora[..., 3:4] + dol[..., 3:4] * (1 - gora[..., 3:4])
    c = (gora[..., :3] * gora[..., 3:4] + dol[..., :3] * dol[..., 3:4] * (1 - gora[..., 3:4])) / np.maximum(a, 1e-6)
    return np.concatenate([c, a], axis=-1)


def tekstury():
    os.makedirs(os.path.join(WY, 'ui'), exist_ok=True)
    x = np.linspace(0, 1, 512)[None, :].repeat(4, 0)
    # .ekran: linear-gradient(90deg, rgba(3,12,16,.74), rgba(3,12,16,.38) 42%, transparent 68%)
    zapisz_png('ekran_lewo.png', kolor((3, 12, 16), schodki(x, [(0, .74), (.42, .38), (.68, 0), (1, 0)])))
    # #pauza: rgba(3,12,16,.86) -> .6 45% -> .35
    zapisz_png('pauza.png', kolor((3, 12, 16), schodki(x, [(0, .86), (.45, .6), (1, .35)])))
    # #sterowanie i #napisy: rgba(2,8,11,.9) -> .8 50% -> .9
    zapisz_png('ciemne.png', kolor((2, 8, 11), schodki(x, [(0, .9), (.5, .8), (1, .9)])))
    # menu: podświetlenie linear-gradient(90deg, rgba(255,214,140,.24), transparent 85%)
    zapisz_png('podswietlenie.png', kolor((255, 214, 140), schodki(x, [(0, .24), (.85, 0), (1, 0)])))
    # .warstwa (koniec): linear-gradient(transparent 45%, rgba(4,22,30,.55)), góra -> dół
    y = np.linspace(0, 1, 512)[:, None].repeat(4, 1)
    zapisz_png('koniec.png', kolor((4, 22, 30), schodki(y, [(0, 0), (.45, 0), (1, .55)])))
    # #tytul: radial-gradient(ellipse 70% 60% at 0% 100%, .82, .45 55%, transparent 80%) + linear 0deg (.5 -> 0 40%)
    n = 512
    yy, xx = np.mgrid[0:n, 0:n] / (n - 1.0)          # yy: 0 góra, 1 dół
    r = np.sqrt((xx / .7) ** 2 + ((1 - yy) / .6) ** 2)
    rad = kolor((3, 10, 14), schodki(r, [(0, .82), (.55, .45), (.8, 0), (9, 0)]))
    lin = kolor((3, 10, 14), schodki(1 - yy, [(0, .5), (.4, 0), (1, 0)]))
    zapisz_png('tytul.png', nad(rad, lin))
    # #winieta: radial-gradient(ellipse at 50% 42%, transparent 42%, rgba(0,0,0,.58)), elipsa do najdalszego rogu
    dx, dy = xx - .5, yy - .42
    r = np.sqrt((dx / (.5 * np.sqrt(2))) ** 2 + (dy / (.58 * np.sqrt(2))) ** 2)
    zapisz_png('winieta.png', kolor((0, 0, 0), schodki(r, [(0, 0), (.42, 0), (1, .58), (9, .58)])))
    # błysk nad kopcem i poświata odkrycia: rgba(255,250,220,1) -> rgba(255,230,150,.5) 25% -> 0
    r = np.sqrt((xx - .5) ** 2 + (yy - .5) ** 2) * 2
    a = schodki(r, [(0, 1), (.25, .5), (1, 0), (9, 0)])
    # kolor wygaszany razem z alfą: przy alfie 0 piksel jest czarny, więc żaden tryb mieszania nie pokaże kwadratu
    b = kolor((255, 242, 200), a)
    b[..., :3] *= np.sqrt(a)[..., None]
    zapisz_png('blysk.png', b[::4, ::4])
    # teleport: pierścień (celownik i znacznik na piasku), biały, kolor nadaje main.py; RGB wygaszane z alfą
    p = schodki(r, [(0, 0), (.62, 0), (.7, 1), (.84, 1), (.94, 0), (9, 0)]) + schodki(r, [(0, .9), (.1, .9), (.16, 0), (9, 0)])
    pi = kolor((255, 255, 255), np.clip(p, 0, 1))
    pi[..., :3] *= np.clip(p, 0, 1)[..., None]
    zapisz_png('pierscien.png', pi[::4, ::4])
    # ślad stopy: miękki owal (kolor i przezroczystość nadaje main.py)
    zapisz_png('slad.png', kolor((255, 255, 255), schodki(r, [(0, 1), (.6, .8), (1, 0), (9, 0)]))[::8, ::8])
    # pigułka podpowiedzi ruchu: tło rgba(12,9,4,.6), obwódka rgba(243,230,200,.35), zaokrąglenie 999px
    W, H = 720, 104
    py, px = np.mgrid[0:H, 0:W] + .5
    rr = H / 2.0
    cx = np.clip(px, rr, W - rr)
    d = np.sqrt((px - cx) ** 2 + (py - rr) ** 2) - rr             # odległość od brzegu (ujemna w środku)
    tlo = kolor((12, 9, 4), np.clip(.5 - d, 0, 1) * .6)
    ramka = kolor((243, 230, 200), np.clip(1 - np.abs(d + 1.5), 0, 1) * .35)
    zapisz_png('pigulka.png', nad(ramka, tlo))
    # ikony z wersji przeglądarkowej (SVG): lupa z „F” i klawisz „ESC”; tekst dopisuje main.py
    S = 160
    py, px = np.mgrid[0:S, 0:S] + .5
    k = S / 40.0
    d_kolo = np.sqrt((px - 17 * k) ** 2 + (py - 17 * k) ** 2)
    wyp = np.clip(13 * k - d_kolo + .5, 0, 1) * .28
    obw = np.clip(1.2 * k - np.abs(d_kolo - 13 * k) + .5, 0, 1)
    t = np.clip(((px - 26.5 * k) + (py - 26.5 * k)) / 2 / (9.5 * k), 0, 1)
    lx, ly = 26.5 * k + t * 9.5 * k, 26.5 * k + t * 9.5 * k
    raczka = np.clip(1.8 * k - np.sqrt((px - lx) ** 2 + (py - ly) ** 2) + .5, 0, 1)
    lupa = nad(kolor((255, 255, 255), np.maximum(obw, raczka)), kolor((0, 0, 0), wyp))
    zapisz_png('lupa.png', lupa)
    W, H = 224, 160
    py, px = np.mgrid[0:H, 0:W] + .5
    k = W / 56.0
    qx = np.abs(px - 28 * k) - (26 * k - 7 * k)
    qy = np.abs(py - 20 * k) - (15 * k - 7 * k)
    d = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - 7 * k
    klaw = nad(kolor((255, 255, 255), np.clip(1.2 * k - np.abs(d) + .5, 0, 1)), kolor((0, 0, 0), np.clip(.5 - d, 0, 1) * .28))
    zapisz_png('klawisz.png', klaw)
    # obrys klawisza na planszy Sterowanie: ramka 2px #f3e6c8, zaokrąglenie 5px (9-slice robi main.py rozciągając)
    W, H = 128, 64
    py, px = np.mgrid[0:H, 0:W] + .5
    qx = np.abs(px - W / 2) - (W / 2 - 10)
    qy = np.abs(py - H / 2) - (H / 2 - 10)
    d = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - 10
    zapisz_png('ramka_klawisza.png', kolor((243, 230, 200), np.clip(2.4 - np.abs(d + 2), 0, 1)))
    kartka()


def kartka():
    # Kartka dziennika: tło z wersji przeglądarkowej (#dziennik .kartka), proporcje 1 : 1,06, postrzępiony brzeg.
    W, H = 600, 636
    py, px = np.mgrid[0:H, 0:W] + .5
    u, v = px / W, py / H
    # radial-gradient(ellipse at 45% 38%, #f2e3bf 35%, #e3cc98 72%, #c49f66 100%)
    r = np.sqrt(((u - .45) / (.55 * np.sqrt(2))) ** 2 + ((v - .38) / (.62 * np.sqrt(2))) ** 2)
    c1, c2, c3 = np.array([242, 227, 191]) / 255, np.array([227, 204, 152]) / 255, np.array([196, 159, 102]) / 255
    t1 = np.clip((r - .35) / (.72 - .35), 0, 1)[..., None]
    t2 = np.clip((r - .72) / (1 - .72), 0, 1)[..., None]
    rgb = np.where(r[..., None] < .72, c1 * (1 - t1) + c2 * t1, c2 * (1 - t2) + c3 * t2)
    # szum papieru (feTurbulence ~ alfa .11, kolor .35 .24 .1)
    szum = rng.random((H // 2 + 1, W // 2 + 1))
    szum = np.kron(szum, np.ones((2, 2)))[:H, :W]
    szum = (szum + np.roll(szum, 1, 0) + np.roll(szum, 1, 1)) / 3
    brud = np.array([.35, .24, .1])
    rgb = rgb * (1 - .11 * szum[..., None]) + brud * .11 * szum[..., None]
    # plamy i zagięcia (radial i linear z CSS)
    def plama(cx, cy, rx, ry, a, kol=(112, 70, 24)):
        d = np.sqrt(((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2)
        return np.clip(1 - d, 0, 1) ** 1.2 * a, np.array(kol) / 255
    for cx, cy, rx, ry, a in [(.06, .8, .075, .075, .2), (.86, .7, .011, .011, .2)]:
        al, k = plama(cx, cy, rx, ry, a)
        rgb = rgb * (1 - al[..., None]) + k * al[..., None]
    pierscien = np.sqrt(((u - .97) / .07) ** 2 + ((v - .64) / .064) ** 2)
    al = np.clip(1 - np.abs(pierscien - .8) / .12, 0, 1) * .16
    rgb = rgb * (1 - al[..., None]) + np.array([112, 70, 24]) / 255 * al[..., None]
    zag = np.abs((u * np.cos(np.radians(7)) + v * np.sin(np.radians(7))) - .42)
    al = np.clip(1 - zag / .006, 0, 1) * .12
    rgb = rgb * (1 - al[..., None]) + np.array([90, 58, 20]) / 255 * al[..., None]
    # inset box-shadow: ciemniejsze brzegi
    brzeg = np.minimum(np.minimum(u, 1 - u), np.minimum(v * 1.06, (1 - v) * 1.06))
    cien = np.clip(1 - brzeg / .09, 0, 1) ** 2 * .45 + np.clip(1 - brzeg / .02, 0, 1) * .3
    rgb = rgb * (1 - cien[..., None]) + np.array([110, 70, 22]) / 255 * cien[..., None]
    # postrzępiony brzeg (polygon z drobnymi nierównościami do .7%)
    def nierownosc(n):
        return np.interp(np.linspace(0, 1, n), np.linspace(0, 1, 35), rng.random(35) * .007)
    gora, dol = nierownosc(W)[None, :], nierownosc(W)[None, :]
    lewo, prawo = nierownosc(H)[:, None], nierownosc(H)[:, None]
    alfa = ((v > gora) & (v < 1 - dol) & (u > lewo) & (u < 1 - prawo)).astype(float)
    out = np.concatenate([rgb, alfa[..., None]], axis=-1)
    zapisz_png('kartka.png', out)


# ---------------------------------------------------------------- WAV
def zapisz_wav(nazwa, x, kanaly=1):
    x = np.asarray(x, dtype=float)
    szczyt = np.max(np.abs(x)) if x.size else 0
    if szczyt > .98:                       # bez przesterowania; głośność dobiera main.py
        x = x * (.98 / szczyt)
    dane = (np.clip(x, -1, 1) * 32767).astype('<i2')
    sciezka = os.path.join(WY, 'dzwieki', nazwa)
    with wave.open(sciezka, 'wb') as w:
        w.setnchannels(kanaly)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(dane.tobytes())
    print('WAV', nazwa, '%.2f s' % (len(dane) / kanaly / SR), 'szczyt %.2f' % szczyt)


def biquad(x, typ, f, q):
    # Filtr RBJ (jak BiquadFilterNode w Web Audio); f może być tablicą (przestrajanie w czasie).
    f = np.broadcast_to(np.asarray(f, dtype=float), x.shape)
    y = np.zeros_like(x)
    x1 = x2 = y1 = y2 = 0.0
    for i in range(len(x)):
        w0 = 2 * np.pi * min(f[i], SR * .45) / SR
        a = np.sin(w0) / (2 * q)
        c = np.cos(w0)
        if typ == 'lowpass':
            b0, b1, b2 = (1 - c) / 2, 1 - c, (1 - c) / 2
        else:                                                # bandpass, stały zysk w szczycie (0 dB)
            b0, b1, b2 = a, 0.0, -a
        a0, a1, a2 = 1 + a, -2 * c, 1 - a
        yi = (b0 * x[i] + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2) / a0
        x2, x1, y2, y1 = x1, x[i], y1, yi
        y[i] = yi
    return y


def obwiednia(n, atak, zanik, glos, od=0.0):
    t = np.arange(n) / SR - od
    g = np.where(t < 0, 0, np.where(t < atak, t / atak * glos, glos * (.001 / glos) ** ((t - atak) / max(zanik - atak, 1e-3))))
    return np.where(t > zanik, 0, g)


def szum(n):
    return (rng.random(n) * 2 - 1) * .5


def dzwieki():
    os.makedirs(os.path.join(WY, 'dzwieki'), exist_ok=True)
    # dzwiekPomocy: dwa krótkie tony trójkątne 740 i 1110 Hz
    n = int(.3 * SR)
    t = np.arange(n) / SR
    tri = lambda hz: 2 * np.abs(2 * ((t * hz) % 1) - 1) - 1
    zapisz_wav('pomoc.wav', tri(740) * obwiednia(n, .008, .16, .16) + tri(1110) * obwiednia(n, .008, .16 + .07, .16, od=.07))
    # dzwiekCiecia: świst szumu (pasmo 3200 -> 350 Hz) i głuche uderzenie 110 -> 45 Hz
    n = int(.45 * SR)
    t = np.arange(n) / SR
    f = 3200 * (350 / 3200) ** np.clip(t / .3, 0, 1)
    swist = biquad(szum(n), 'bandpass', f, 1.4) * obwiednia(n, .03, .32, .35)
    hz = 110 * (45 / 110) ** np.clip((t - .02) / .23, 0, 1)
    uderzenie = np.sin(2 * np.pi * np.cumsum(hz) / SR) * obwiednia(n, .03, .3, .45)
    zapisz_wav('ciecie.wav', swist + uderzenie)
    # krokPiasek: stąpnięcie (lowpass) i chrzęst (bandpass); suchy i mokry piasek, po 4 warianty
    for mokry in (False, True):
        for i in range(4):
            los = lambda: .85 + rng.random() * .3
            n = int(.3 * SR)
            st = biquad(szum(n), 'lowpass', (220 if mokry else 320) * los(), .7) * obwiednia(n, .012, .14, (.55 if mokry else .4) * los())
            ch = biquad(szum(n), 'bandpass', (650 if mokry else 1500) * los(), .8 if mokry else 1.1) * obwiednia(n, .02, .16 if mokry else .22, (.12 if mokry else .22) * los())
            zapisz_wav('krok_%s_%d.wav' % ('mokry' if mokry else 'suchy', i + 1), (st + ch) * 2.2)
    # dzwiekKartki: cztery krótkie szelesty
    n = int(.55 * SR)
    x = np.zeros(n)
    for i, od in enumerate([0, .09, .2, .34]):
        dl = .07 + rng.random() * .08
        x += biquad(szum(n), 'bandpass', 2200 + rng.random() * 2200, .8) * obwiednia(n, .01, od + dl, .1 if i == 3 else .2, od=od)
    zapisz_wav('kartka.wav', x * 1.6)
    # kopanie: szum w paśmie 2400 Hz, pętla 2 s
    n = 2 * SR
    k = biquad(szum(n + SR // 2), 'bandpass', 2400, 1.2)[SR // 2:]
    pocz = np.linspace(0, 1, 800)
    k[:800] = k[:800] * pocz + k[-800:] * (1 - pocz)                   # płynne zapętlenie
    zapisz_wav('kopanie.wav', k[:-800] * 2.4)
    # dzwiekOdkrycia: niski oddech, akord D-dur z filtrem, dzwoneczki, pogłos
    n = int(6.5 * SR)
    t = np.arange(n) / SR
    suchy = np.zeros(n)
    def ton(f, typ, start, atak, dl, gl, filtr=False):
        tt = t - start
        if typ == 'sine':
            fala = np.sin(2 * np.pi * f * tt)
        else:
            fala = 2 * np.abs(2 * ((tt * f) % 1) - 1) - 1
        if filtr:
            fala = biquad(np.where(tt >= 0, fala, 0), 'lowpass', 400 * (2600 / 400) ** np.clip(tt / (atak + .4), 0, 1), .707)
        return fala * obwiednia(n, atak, start + dl, gl, od=start)
    suchy += ton(73.4, 'sine', 0, .25, 2.8, .32)
    for i, f in enumerate([293.7, 370, 440, 587.3]):
        suchy += ton(f, 'triangle', .02 * i, .7, 4.8, .07, True) + ton(f * 1.004, 'sine', .02 * i, .7, 4.8, .05)
    for i, f in enumerate([880, 1174.7, 1480, 1760, 2349.3]):
        suchy += ton(f, 'sine', .35 + i * .13, .01, 1.9, .05) + ton(f * 2, 'sine', .35 + i * .13, .01, .8, .012)
    imp_n = int(3.5 * SR)
    impuls = (rng.random(imp_n) * 2 - 1) * (1 - np.arange(imp_n) / imp_n) ** 2.6
    mokry = np.convolve(suchy, impuls)[:n]
    mokry *= np.max(np.abs(suchy)) / max(np.max(np.abs(mokry)), 1e-9) * .8
    zapisz_wav('odkrycie.wav', suchy * .9 + mokry * .55)


def nagrania():
    os.makedirs(os.path.join(WY, 'nagrania'), exist_ok=True)
    pliki = [('dzwieki', n) for n in ['tlo_wyspa', 'tlo_fale'] + ['fala_%d' % i for i in range(1, 7)] + ['mewa_%d' % i for i in range(1, 6)]]
    pliki += [('muzyka', 'menu_jaskinia')]
    for folder, n in pliki:
        zrodlo = os.path.join(A, folder, n + '.ogg')
        cel = os.path.join(WY, 'nagrania', n + '.wav')
        if not os.path.exists(zrodlo):
            print('BRAK', zrodlo)
            continue
        # mono 22 kHz: mniejsze pliki; muzyka w menu też mono (spokojne tło, bez szerokiej panoramy)
        subprocess.check_call(['afconvert', '-f', 'WAVE', '-d', 'LEI16@%d' % SR, '-c', '1', zrodlo, cel])
        print('WAV', n, os.path.getsize(cel) // 1024, 'KB')


if __name__ == '__main__':
    co = sys.argv[1:] or ['tekstury', 'dzwieki', 'nagrania']
    if 'tekstury' in co:
        tekstury()
    if 'dzwieki' in co:
        dzwieki()
    if 'nagrania' in co:
        nagrania()
