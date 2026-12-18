# Atrapa Vizarda do testu dymnego na Macu
import math
class _BB:
    def __init__(s):
        s.width=s.height=s.depth=1.0; s.center=[0,0,0]; s.xmin=s.ymin=s.zmin=-.5; s.xmax=s.ymax=s.zmax=.5
class Node:
    def __init__(s,*a,**k): s.p=[0,0,0]; s.e=[0,0,0]; s.q=[0,0,0,1]; s._msg=''
    def __getattr__(s,n):
        return lambda *a,**k: None
    def setPosition(s,p,*a,**k):
        assert len(p)==3, p; s.p=list(p)
    def getPosition(s,*a): return list(s.p)
    def setEuler(s,e,*a,**k): assert len(e)==3; s.e=list(e)
    def getEuler(s,*a): return list(s.e)
    def setQuat(s,q,*a): assert len(q)==4; s.q=list(q)
    def getQuat(s,*a): return list(s.q)
    def getBoundingBox(s,*a,**k): return _BB()
    def message(s,m): s._msg=m
    def clone(s,*a): return Node()
    def getChild(s,n): return Node()
    def getNodeNames(s): return ['fern_02_a','fern_02_b']
    def getMatrix(s,*a): return _M(s.e)
    def setMatrix(s,*a,**k): pass
class _M:
    def __init__(s,e=(0,0,0)): s.e=e
    def getForward(s):
        y,p=math.radians(s.e[0]),math.radians(s.e[1])
        return [math.sin(y)*math.cos(p),-math.sin(p),math.cos(y)*math.cos(p)]
class _Win:
    def getSize(s): return [1280,720]
    def fov(s,*a): pass
window=_Win(); MainWindow=_Win()
MainView=Node(); MainScene=Node(); WORLD=Node(); ORTHO='ORTHO'; SCREEN='SCREEN'
class _Mouse:
    def __getattr__(s,n): return lambda *a,**k: None
mouse=_Mouse()
_cb={}
def callback(ev,fn): _cb[ev]=fn
def __getattr__(n):
    if n.isupper(): return n
    raise AttributeError(n)
def go(*a,**k): pass
def setMultiSample(*a): pass
def setOption(*a): pass
def version(): return 'stub'
def clearcolor(*a): pass
def addDirectionalLight(*a,**k): return Node()
def fog(*a): pass
def startLayer(*a): pass
def vertex(*a): pass
def vertexColor(*a): assert len(a)==3
def normal(*a): pass
def texCoord(*a): pass
def endLayer(*a): return Node()
def addTexture(p): return Node()
def addTexQuad(*a,**k): return Node()
def addText(*a,**k): return Node()
def addText3D(*a,**k): return Node()
def addGroup(*a,**k): return Node()
def addChild(*a,**k): return Node()
def addAudio(*a,**k): return Node()
class _Link(Node):
    def __init__(s,src=None,dst=None): super().__init__(); s.src=src; s.dst=dst; s.off=[0,0,0]
    def setOffset(s,o):
        s.off=list(o)
        if s.dst is MainView: MainView.p=[o[0],o[1]+1.6,o[2]]
def link(a=None,b=None,*r,**k): return _Link(a,b)
_t=[0.0]
def getFrameElapsed(): return 1/60
def tick(): _t[0]+=1/60; return _t[0]
def quit(): pass
