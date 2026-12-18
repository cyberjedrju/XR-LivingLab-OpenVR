# --- Projekt: Plenerowa Galeria nad Strumieniem (s36206, 2026, GPL-3.0) ---
import math
import viz
import vizshape
import vizact

viz.go()

print('[MARKER] START')
vizact.onexit(lambda: print('[MARKER] END'))

# 1. Czyste niebo bez migania i oswietlenie dzienne
viz.MainWindow.clip(0.3, 1000)
viz.clearcolor(0.54, 0.79, 0.97)

slonce = viz.addLight()
slonce.enable()
slonce.position(0.4, 1.0, -0.4, 0)
slonce.color(1.0, 0.96, 0.88)

# Pozycja startowa gracza na wprost strumienia i wystawy
START_POS = [0, 1.65, -6.5]
viz.MainView.setPosition(START_POS)
viz.MainView.lookAt([0, 1.4, 2.0])

# Chmury 3D na niebie
chmury_pos = [(-18, 28, 35), (14, 31, 42), (-6, 34, 65), (26, 27, 22), (-28, 30, 15)]
for cx, cy, cz in chmury_pos:
    for dx, dy, r in [(-2.2, 0, 2.4), (0, 0.6, 3.1), (2.4, -0.1, 2.3)]:
        oblok = vizshape.addSphere(radius=r)
        oblok.setScale([1.4, 0.55, 1.0])
        oblok.setPosition([cx + dx, cy + dy, cz])
        oblok.color(0.97, 0.98, 1.0)

# 2. Trawa parkowa i wzgorza w oddali
laka = vizshape.addPlane(size=[220, 220])
laka.setPosition([0, 0.0, 0])
laka.color(0.25, 0.49, 0.21)

wzgorza = [
    (-32, 48, 20, 5.5),
    ( 34, 46, 22, 6.0),
    (  0, 64, 28, 7.5),
    (-44, 10, 18, 4.5),
    ( 44, 12, 18, 4.5),
]
for wx, wz, wr, wh in wzgorza:
    pagorek = vizshape.addSphere(radius=wr)
    pagorek.setScale([1.2, wh / float(wr), 1.2])
    pagorek.setPosition([wx, 0.0, wz])
    pagorek.color(0.20, 0.42, 0.18)

# 3. Plynacy strumien, kamienie i drewniany mostek (wyrazne odstepy wysokosci Y)
woda = vizshape.addBox(size=[3.0, 0.04, 160.0])
woda.setPosition([0, 0.04, 0])
woda.color(0.18, 0.55, 0.78)

# Kamienie wzdluz obu brzegow strumienia
for i in range(40):
    z_kam = -18.0 + i * 0.95
    for strona in (-1.62, 1.62):
        przesuniecie = math.sin(i * 1.7 + strona) * 0.14
        promien = 0.15 + (i % 3) * 0.04
        kamien = vizshape.addSphere(radius=promien)
        kamien.setScale([1.2, 0.55, 1.0])
        kamien.setPosition([strona + przesuniecie, 0.05, z_kam])
        odcien = 0.44 + (i % 4) * 0.04
        kamien.color(odcien, odcien, odcien * 1.03)

# Animowane fale na powierzchni wody (y = 0.08 - zero migania)
for i in range(18):
    fala = vizshape.addBox(size=[0.50, 0.015, 1.5])
    x_pos = -0.85 + (i % 3) * 0.85
    z_start = -15.0 + i * 1.9
    fala.setPosition([x_pos, 0.08, z_start])
    fala.color(0.76, 0.93, 1.0)
    fala.alpha(0.55)
    ruch = vizact.sequence([
        vizact.moveTo([x_pos, 0.08, 18.0], speed=0.85),
        vizact.moveTo([x_pos, 0.08, -16.0], time=0.0),
    ], viz.FOREVER)
    fala.addAction(ruch)

# Drewniany mostek nad strumieniem (z = 1.0)
mostek = vizshape.addBox(size=[4.2, 0.12, 1.7])
mostek.setPosition([0, 0.18, 1.0])
mostek.color(0.43, 0.28, 0.15)

for bx in (-1.9, 1.9):
    for bz in (0.25, 1.75):
        slupek_m = vizshape.addBox(size=[0.11, 0.90, 0.11])
        slupek_m.setPosition([bx, 0.55, bz])
        slupek_m.color(0.36, 0.22, 0.12)

for bz in (0.25, 1.75):
    porecz = vizshape.addBox(size=[4.0, 0.08, 0.08])
    porecz.setPosition([0, 0.94, bz])
    porecz.color(0.46, 0.30, 0.16)

# 4. Drzewa parkowe po obu stronach polany
drzewa_dane = [
    (-6.2, -4.5, 1.05),
    (-7.8,  2.5, 1.25),
    (-5.8,  9.5, 1.10),
    (-11.0, 6.0, 1.35),
    ( 6.2, -4.0, 1.15),
    ( 8.0,  3.0, 1.00),
    ( 6.0, 10.0, 1.30),
    (10.8,  5.5, 1.20),
]

for x, z, skala in drzewa_dane:
    pien = vizshape.addCylinder(height=2.5 * skala, radius=0.17 * skala)
    pien.setPosition([x, 1.25 * skala, z])
    pien.color(0.35, 0.23, 0.13)

    korony = [
        (0.0,  2.8 * skala,  0.0,  1.15 * skala, (0.16, 0.41, 0.17)),
        (-0.55 * skala, 2.5 * skala, 0.35 * skala, 0.85 * skala, (0.21, 0.47, 0.20)),
        (0.55 * skala,  2.55 * skala, -0.3 * skala, 0.82 * skala, (0.14, 0.36, 0.16)),
        (0.0,  3.45 * skala, 0.0,  0.78 * skala, (0.23, 0.50, 0.22)),
    ]
    for dx, dy, dz, r, kolor_lisci in korony:
        liscie = vizshape.addSphere(radius=r)
        liscie.setPosition([x + dx, dy, z + dz])
        liscie.color(kolor_lisci)

# 5. Wystawa 4 obrazow na sztalugach (obrocone przodem do gracza)
obrazy_dane = [
    (-2.6, -2.2, -35, (0.96, 0.72, 0.50), (0.26, 0.38, 0.54), (1.0, 0.92, 0.62)),
    (-2.6,  4.5, -35, (0.58, 0.82, 0.95), (0.20, 0.50, 0.42), (0.98, 0.96, 0.80)),
    ( 2.6, -2.2,  35, (0.30, 0.38, 0.64), (0.15, 0.22, 0.40), (0.96, 0.91, 0.74)),
    ( 2.6,  4.5,  35, (0.88, 0.89, 0.70), (0.34, 0.54, 0.28), (0.98, 0.76, 0.34)),
]

for x, z, kat, c_niebo, c_ziemia, c_slonce in obrazy_dane:
    # Nogi sztalugi
    for offset in (-0.42, 0.42):
        noga = vizshape.addBox(size=[0.07, 1.85, 0.07])
        noga.setPosition([x, 0.92, z])
        noga.setEuler([kat, 0, 0])
        noga.setPosition([offset, 0, 0.03], viz.REL_LOCAL)
        noga.color(0.34, 0.21, 0.11)

    # Polka pod obrazem
    polka = vizshape.addBox(size=[1.38, 0.07, 0.16])
    polka.setPosition([x, 1.15, z])
    polka.setEuler([kat, 0, 0])
    polka.color(0.38, 0.24, 0.13)

    # Drewniana rama
    rama = vizshape.addBox(size=[1.34, 0.98, 0.06])
    rama.setPosition([x, 1.66, z])
    rama.setEuler([kat, 0, 0])
    rama.color(0.30, 0.18, 0.10)

    # Niebo na obrazie (wysuniete przed rame)
    tlo = vizshape.addBox(size=[1.18, 0.82, 0.02])
    tlo.setPosition([x, 1.66, z])
    tlo.setEuler([kat, 0, 0])
    tlo.setPosition([0, 0, -0.045], viz.REL_LOCAL)
    tlo.color(c_niebo)

    # Woda / wzgorza na obrazie
    dol = vizshape.addBox(size=[1.18, 0.35, 0.02])
    dol.setPosition([x, 1.66, z])
    dol.setEuler([kat, 0, 0])
    dol.setPosition([0, -0.23, -0.065], viz.REL_LOCAL)
    dol.color(c_ziemia)

    # Slonce / ksiezyc na obrazie
    tarcza = vizshape.addSphere(radius=0.11)
    tarcza.setScale([1.0, 1.0, 0.15])
    tarcza.setPosition([x, 1.66, z])
    tarcza.setEuler([kat, 0, 0])
    tarcza.setPosition([0.24, 0.15, -0.082], viz.REL_LOCAL)
    tarcza.color(c_slonce)

# 6. Sterowanie: WASD / Strzalki + Q/E + Mysz + R (powrot na start)
instrukcja_hud = viz.addText(
    'Ruch: WASD / Strzalki | Obrot: Q/E lub Mysz (LPM) | Start: R | Wyjscie: ESC',
    parent=viz.ORTHO
)
instrukcja_hud.setPosition([16, 16, 0])
instrukcja_hud.fontSize(15)
instrukcja_hud.color(0.1, 0.15, 0.2)

vizact.onkeydown('r', lambda: (viz.MainView.setPosition(START_POS), viz.MainView.lookAt([0, 1.4, 2.0])))

def aktualizuj_ruch():
    dt = viz.elapsed()
    predkosc = 4.8 if viz.key.isDown(viz.KEY_SHIFT_L) else 2.8
    predkosc_obrotu = 65.0

    przod = 0.0
    bok = 0.0
    obrot = 0.0

    if viz.key.isDown('w') or viz.key.isDown(viz.KEY_UP):
        przod += predkosc * dt
    if viz.key.isDown('s') or viz.key.isDown(viz.KEY_DOWN):
        przod -= predkosc * dt
    if viz.key.isDown('d') or viz.key.isDown(viz.KEY_RIGHT):
        bok += predkosc * dt
    if viz.key.isDown('a') or viz.key.isDown(viz.KEY_LEFT):
        bok -= predkosc * dt
    if viz.key.isDown('q'):
        obrot -= predkosc_obrotu * dt
    if viz.key.isDown('e'):
        obrot += predkosc_obrotu * dt

    if przod != 0.0 or bok != 0.0:
        viz.MainView.move([bok, 0, przod], viz.BODY_ORI)
        pos = viz.MainView.getPosition()
        viz.MainView.setPosition([pos[0], 1.65, pos[2]])

    if obrot != 0.0:
        yaw, pitch, roll = viz.MainView.getEuler()
        viz.MainView.setEuler([yaw + obrot, pitch, roll])

vizact.ontimer(0, aktualizuj_ruch)