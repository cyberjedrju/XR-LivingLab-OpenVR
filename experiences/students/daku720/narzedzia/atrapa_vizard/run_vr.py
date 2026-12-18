import sys, runpy, os
sys.path.insert(0, os.path.dirname(__file__))
import viz, vizact, openxr
g = runpy.run_path(sys.argv[1], run_name='__main__')
upd = vizact._u[0]; cb=viz._cb
def frames(n):
    for _ in range(n): upd()
frames(30); print('tryb', g['stan']['tryb'])
cb['KEYDOWN_EVENT']('KEY_RETURN'); cb['KEYUP_EVENT']('KEY_RETURN'); frames(30)
print('tryb', g['stan']['tryb'], 'oko', viz.MainView.p)
openxr.WCISNIETE.add('TT'); frames(5)
t=g['teleport']; print('znacznik wynik', t.celuj())
openxr.WCISNIETE.add('THUMBSTICK'); frames(2); openxr.WCISNIETE.discard('THUMBSTICK'); frames(2)
print('offset po teleporcie', [round(v,2) for v in t.p])
