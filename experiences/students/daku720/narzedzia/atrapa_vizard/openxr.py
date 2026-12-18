import viz
class _C:
    def __init__(s): s.p=[0,0,0]
    def __getattr__(s,n): return lambda *a,**k: None
class config: AssignDefaultInputActions=True
REFERENCE_SPACE_STAGE=1; REFERENCE_SPACE_LOCAL_FLOOR=2; SESSION_STATE_FOCUSED=5; USER_HAND_RIGHT='r'; USER_HAND_LEFT='l'
for n in 'A B X Y TRIGGER SQUEEZE THUMBSTICK MENU'.split():
    globals()['CONTROLLER_%s_BUTTON'%n]=n
CONTROLLER_THUMBSTICK_TOUCH='TT'; CONTROLLER_THUMBSTICK_UP='TU'
WCISNIETE=set()
class Reka(viz.Node):
    def getInputState(s,i): return i in WCISNIETE
_r=Reka(); _r.p=[0,1.2,0.3]; _r.e=[0,30,0]
class Client:
    def isReferenceSpaceSupported(s,x): return True
    def setReferenceSpace(s,x): pass
    def getSessionState(s): return 5
class HMD:
    def __init__(s,**k): pass
    def getSensor(s): return viz.Node()
    def setMonoMirror(s,*a): pass
_c=Client()
def getClient(): return _c
def getRightHand(): return _r
def getLeftHand(): return Reka()
def ControllerModel(u): return viz.Node()
