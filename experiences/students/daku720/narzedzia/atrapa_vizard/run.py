import sys, runpy, os, time
sys.path.insert(0, os.path.dirname(__file__))
import viz, vizact
g = runpy.run_path(sys.argv[1], run_name='__main__')
upd = vizact._u[0]
cb = viz._cb
def frames(n):
    for _ in range(n): upd()
frames(200)                          # tytuł
g['stan']['tytul_od'] -= 10; frames(5)
cb['KEYDOWN_EVENT']('x'); cb['KEYUP_EVENT']('x'); frames(100)   # menu
print('tryb', g['stan']['tryb'])
cb['KEYDOWN_EVENT']('KEY_DOWN'); cb['KEYUP_EVENT']('KEY_DOWN')
cb['KEYDOWN_EVENT']('KEY_UP'); cb['KEYUP_EVENT']('KEY_UP')
cb['KEYDOWN_EVENT']('KEY_RETURN'); cb['KEYUP_EVENT']('KEY_RETURN')
print('tryb', g['stan']['tryb'])
frames(60*20)
print('tryb po samouczku', g['stan']['tryb'], g['stan']['etap'])
class E: pass
e=E(); e.x=.5; e.y=.5; e.dx=5; e.dy=-3
cb['MOUSE_MOVE_EVENT'](e)
cb['KEYDOWN_EVENT']('w'); frames(60); cb['KEYUP_EVENT']('w')
cb['KEYDOWN_EVENT'](' '); frames(60); cb['KEYUP_EVENT'](' ')
# teleport i kopanie
cb['KEYDOWN_EVENT']('n'); cb['KEYUP_EVENT']('n')
f = g['ZNALEZISKA'][0]
cb['MOUSEDOWN_EVENT']('MOUSEBUTTON_LEFT'); frames(250); cb['MOUSEUP_EVENT']('MOUSEBUTTON_LEFT')
print('postęp', f['postep'], f['stan'])
cb['KEYDOWN_EVENT']('f'); cb['KEYUP_EVENT']('f'); frames(120)
print('trzymany', g['stan']['trzymany'] and g['stan']['trzymany']['id'])
cb['MOUSEDOWN_EVENT']('MOUSEBUTTON_LEFT'); e.dx=300; cb['MOUSE_MOVE_EVENT'](e); frames(10); cb['MOUSEUP_EVENT']('MOUSEBUTTON_LEFT')
cb['MOUSEWHEEL_EVENT'](1)
cb['KEYDOWN_EVENT']('f'); cb['KEYUP_EVENT']('f'); frames(60)
print('dziennik', g['dziennik'].otwarty, 'sekret', f['sekret_znany'])
cb['KEYDOWN_EVENT']('f'); cb['KEYUP_EVENT']('f'); frames(150)
print('stan po odłożeniu', f['stan'])
cb['KEYDOWN_EVENT']('KEY_ESCAPE'); cb['KEYUP_EVENT']('KEY_ESCAPE'); frames(30)
print('tryb', g['stan']['tryb'])
cb['KEYDOWN_EVENT']('KEY_ESCAPE'); cb['KEYUP_EVENT']('KEY_ESCAPE'); frames(30)
g['stan']['pauza_od'] -= 1
cb['KEYDOWN_EVENT']('KEY_ESCAPE'); cb['KEYUP_EVENT']('KEY_ESCAPE'); frames(30)
print('tryb', g['stan']['tryb'])
cb['KEYDOWN_EVENT']('e'); cb['KEYUP_EVENT']('e'); frames(100)
print('tryb', g['stan']['tryb'])
cb['KEYDOWN_EVENT']('KEY_ESCAPE'); cb['KEYUP_EVENT']('KEY_ESCAPE'); frames(60)
print('tryb', g['stan']['tryb'])
for k,fok in (('napisy',3),('sterowanie',1)):
    g['ui'].menu.ustaw_fokus(fok); cb['KEYDOWN_EVENT']('KEY_RETURN'); cb['KEYUP_EVENT']('KEY_RETURN'); frames(400)
    print('tryb', g['stan']['tryb']); cb['KEYDOWN_EVENT']('KEY_ESCAPE'); cb['KEYUP_EVENT']('KEY_ESCAPE'); frames(60); print('tryb', g['stan']['tryb'])
print('nieudane', g['_nieudane_checki'][:8])
