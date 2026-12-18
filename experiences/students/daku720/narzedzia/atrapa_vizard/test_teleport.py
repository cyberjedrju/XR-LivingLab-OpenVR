# Przypadki brzegowe teleportu pod PPM (monitor). Uruchom z folderu daku720:
#   python3 narzedzia/atrapa_vizard/test_teleport.py main.py
import sys, runpy, os
sys.path.insert(0, os.path.dirname(__file__))
import viz, vizact
g = runpy.run_path(sys.argv[1], run_name='__main__')
upd = vizact._u[0]; cb = viz._cb; stan = g['stan']; gracz = g['gracz']; tp = g['teleport_mysz']
def frames(n):
    for _ in range(n): upd()
def klaw(k): cb['KEYDOWN_EVENT'](k); cb['KEYUP_EVENT'](k)
wyniki = []
def sprawdz(nazwa, warunek):
    wyniki.append(warunek); print(('OK   ' if warunek else 'BLAD ') + nazwa)
stan['tytul_od'] -= 10; frames(5); klaw('x'); frames(60); klaw('KEY_RETURN'); frames(60 * 20)
sprawdz('gra po samouczku', stan['tryb'] == 'gra')
def ppm(n=10, puszczaj=True):
    cb['MOUSEDOWN_EVENT']('MOUSEBUTTON_RIGHT'); frames(n)
    if puszczaj: cb['MOUSEUP_EVENT']('MOUSEBUTTON_RIGHT')
    frames(30)
def poz(): return (round(gracz['x'], 2), round(gracz['z'], 2))
# 1. zwykły teleport w piasek przed sobą
gracz.update(x=0.0, z=-5.5, yaw=90.0, pitch=25.0); frames(2); p0 = poz(); ppm()
sprawdz('teleport w piasek przenosi', poz() != p0)
sprawdz('zasłona zgaszona po teleporcie', tp.zaslona() == 0.0 and tp.anim is None)
# 2. patrzenie w niebo
gracz.update(pitch=-20.0); frames(30); p0 = poz(); ppm()
sprawdz('w niebo: bez ruchu', poz() == p0)
# 3. celowanie i ESC (pauza) przerywa
gracz.update(pitch=25.0); frames(30); p0 = poz()
cb['MOUSEDOWN_EVENT']('MOUSEBUTTON_RIGHT'); frames(5); klaw('KEY_ESCAPE'); frames(5)
sprawdz('ESC w trakcie celowania: pauza', stan['tryb'] == 'pauza')
cb['MOUSEUP_EVENT']('MOUSEBUTTON_RIGHT'); frames(30)
sprawdz('ESC w trakcie celowania: bez ruchu', poz() == p0 and not tp.celuje)
stan['pauza_od'] -= 1; klaw('KEY_ESCAPE'); frames(30)
sprawdz('wznowienie', stan['tryb'] == 'gra')
# 4. PPM w pauzie nic nie robi
klaw('KEY_ESCAPE'); frames(5); ppm(); sprawdz('PPM w pauzie: bez ruchu', poz() == p0 and not tp.celuje)
stan['pauza_od'] -= 1; klaw('KEY_ESCAPE'); frames(30)
# 5. LPM w trakcie celowania przerywa i nie kopie
cb['MOUSEDOWN_EVENT']('MOUSEBUTTON_RIGHT'); frames(5); cb['MOUSEDOWN_EVENT']('MOUSEBUTTON_LEFT'); frames(5)
sprawdz('LPM przerywa celowanie', not tp.celuje and not stan['lpm'])
cb['MOUSEUP_EVENT']('MOUSEBUTTON_LEFT'); cb['MOUSEUP_EVENT']('MOUSEBUTTON_RIGHT'); frames(30)
sprawdz('po LPM bez ruchu', poz() == p0)
# 6. w skoku nie da się zacząć
cb['KEYDOWN_EVENT'](' '); frames(3); cb['KEYUP_EVENT'](' '); cb['MOUSEDOWN_EVENT']('MOUSEBUTTON_RIGHT'); frames(3)
sprawdz('w skoku: brak celowania', not tp.celuje); cb['MOUSEUP_EVENT']('MOUSEBUTTON_RIGHT'); frames(90)
# 7. w wodę: przy brzegu, patrząc na morze
gracz.update(x=27.0, z=0.0, yaw=90.0, pitch=12.0); frames(5); p0 = poz(); ppm()
sprawdz('w wodę / za granicę: bez ruchu', poz() == p0)
# 8. na kopiec
f = g['ZNALEZISKA'][0]; gracz.update(x=f['x'] - 3.5, z=f['z'], yaw=90.0); frames(5)
import math
oko = viz.MainView.getPosition(); gracz['pitch'] = math.degrees(math.atan2(oko[1] - g['wysokosc'](f['x'], f['z']), 3.5)); frames(5)
p0 = poz(); ppm(); sprawdz('na kopiec: bez ruchu', poz() == p0)
# 9. trzymany przedmiot blokuje
gracz.update(x=0.0, z=-5.5, pitch=25.0); frames(5); g['podnies'](g['ZNALEZISKA'][1]); frames(5); p0 = poz(); ppm(); frames(80)
sprawdz('z przedmiotem w ręce: bez ruchu', poz() == p0)
klaw('KEY_ESCAPE'); frames(150)
# 10. puszczenie bez wciśnięcia i podwójne puszczenie
cb['MOUSEUP_EVENT']('MOUSEBUTTON_RIGHT'); cb['MOUSEUP_EVENT']('MOUSEBUTTON_RIGHT'); frames(5)
sprawdz('puszczenie bez wciśnięcia nic nie robi', not tp.celuje and tp.anim is None)
# 11. teleport w trakcie wyciemnienia nie startuje drugi raz
gracz.update(pitch=25.0, yaw=0.0); frames(5); ppm(); cb['MOUSEDOWN_EVENT']('MOUSEBUTTON_RIGHT'); frames(2)
sprawdz('blokada tuż po teleporcie', not tp.celuje); cb['MOUSEUP_EVENT']('MOUSEBUTTON_RIGHT'); frames(30)
# 12. w menu i na końcu
klaw('e'); frames(60); ppm(); sprawdz('na ekranie końca: brak celowania', stan['tryb'] == 'koniec' and not tp.celuje)
print('Wynik: %d/%d' % (sum(wyniki), len(wyniki)))
