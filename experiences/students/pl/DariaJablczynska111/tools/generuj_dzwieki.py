# Copyright (c) 2026 Daria Jabłczyńska
# SPDX-License-Identifier: GPL-3.0-only
# Generuje audio/strumien.wav i audio/dzwonek.wav (wymaga numpy; nie jest potrzebny do uruchomienia main.py).
# Użycie: python tools/generuj_dzwieki.py audio
# Generates original procedural audio (CC0) for Strumien spokoju.
import numpy as np, wave, sys, os
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
SR = 22050; rng = np.random.default_rng(2418)
def save(name, x):
    x = np.clip(x, -1, 1); d = (x*32767).astype('<i2')
    with wave.open(os.path.join(out, name), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(d.tobytes())
def lp(x, a):  # one-pole lowpass
    y = np.empty_like(x); s = 0.0
    for i, v in enumerate(x): s += a*(v-s); y[i] = s
    return y
# stream: 40 s seamless loop
L = 40*SR; F = 2*SR
n = rng.standard_normal(L+F)
base = lp(n, 0.08) - lp(n, 0.008)          # band-limited rush
mod = 0.75 + 0.25*np.sin(2*np.pi*np.arange(L+F)/SR*0.11)
x = base*mod*2.2
t = np.arange(int(0.09*SR))/SR
for _ in range(260):                        # small bubbles / gurgles
    p = rng.integers(0, L+F-len(t)); f0 = rng.uniform(450, 1300)
    b = np.sin(2*np.pi*(f0*t + 900*t*t))*np.exp(-t*rng.uniform(35, 70))
    x[p:p+len(t)] += b*rng.uniform(.015, .05)
fade = np.linspace(0, 1, F)
loop = x[:L].copy(); loop[:F] = x[:F]*fade + x[L:L+F]*(1-fade)
loop *= 0.55/np.max(np.abs(loop))
save('strumien.wav', loop)
# soft bell for phase changes
t = np.arange(int(3.5*SR))/SR
bell = sum(a*np.sin(2*np.pi*f*t)*np.exp(-t*d) for f, a, d in [(528,1,1.3),(792,.4,1.9),(1056,.25,2.6),(1584,.1,3.5)])
bell *= np.minimum(1, t/0.01); bell *= 0.35/np.max(np.abs(bell))
save('dzwonek.wav', bell)
print('ok')
