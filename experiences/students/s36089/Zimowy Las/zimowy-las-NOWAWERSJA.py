# -*- coding: utf-8 -*-
"""Cichy zakatek — zimowy las, prototyp 0.7 — nocne niebo reagujace na spojrzenie (Vizard 8).
Kod uruchamiania Desktop/OpenXR oraz funkcje mesh i box zaadaptowano
z materialu wykladowcy: liscie_na_strumieniu_alpha_01.py.
Przed publikacja uzupelnij autora i licencje oryginalu.
Strzalki: rozgladanie; HOME: widok; H: wskazowka; M: dzwiek; ESC: wyjscie.
N/B: +/- 2 min cyklu (test); R: wschod. Mysz: lewy przycisk i przeciagnij.
Noc: patrz w kierunku gwiazdozbioru przez 1 s, aby odkryc linie.
Uklady sa stylizowane; kierunek glowy/kamery, bez sledzenia oczu.
Opcjonalne pliki: assets/wind.wav, assets/lofi.wav (wlasne lub licencjonowane).
"""
import math
import time
import os
import random
import viz
import vizact
import vizinput

def start_display():
    choice = vizinput.choose('Display mode / Tryb wyswietlania',
                             ['Desktop / Monitor', 'VR / Gogle (OpenXR)'])
    viz.setMultiSample(4)
    viz.go()
    hmd = None
    if choice == 1:
        try:
            import openxr
            openxr.config.AssignDefaultInputActions = True
            client = openxr.getClient()
            if client is None:
                raise RuntimeError('No OpenXR runtime / Brak runtime OpenXR')
            for space in (openxr.REFERENCE_SPACE_STAGE, openxr.REFERENCE_SPACE_LOCAL_FLOOR):
                if client.isReferenceSpaceSupported(space):
                    client.setReferenceSpace(space)
                    break
            else:
                raise RuntimeError('Floor tracking unavailable / Brak sledzenia podlogi')
            hmd = openxr.HMD(window=viz.MainWindow)
            head = hmd.getSensor()
            if head is None:
                raise RuntimeError('No head sensor / Brak sensora glowy')
            hmd.setMonoMirror(True)
            viz.mouse.setOverride(viz.ON)
            link = viz.link(head, viz.MainView)
            print('VR / Gogle: OpenXR')
            return ('VR', openxr, client, hmd, link)
        except Exception as exc:
            if hmd is not None:
                try:
                    hmd.remove()
                except Exception:
                    pass
            print('VR failed; desktop fallback / Blad VR; tryb desktop:', exc)
    viz.mouse.setOverride(viz.ON)
    viz.MainView.setPosition([0,1.55,0])
    print('Desktop / Monitor')
    return ('DESKTOP', None, None, None, None)


lit_nodes = []

def mesh(triangles, color):
    viz.startLayer(viz.TRIANGLES)
    for tri in triangles:
        for point in tri:
            viz.vertex(point)
    node = viz.endLayer()
    node.color(color)
    lit_nodes.append((node, color))
    node.disable(viz.LIGHTING)
    node.disable(viz.CULL_FACE)
    return node


def quad(a, b, c, d, color):
    return mesh([(a, b, c), (a, c, d)], color)


def box(position, size, color):
    x, y, z = [s * .5 for s in size]
    p = [(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),
         (-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    faces = [(0,1,2,3),(4,7,6,5),(0,4,5,1),
             (3,2,6,7),(0,3,7,4),(1,5,6,2)]
    triangles = []
    for a,b,c,d in faces:
        triangles.extend([(p[a],p[b],p[c]), (p[a],p[c],p[d])])
    node = mesh(triangles, color)
    node.setPosition(position)
    return node


# Parametry artystyczne (metry i kolory RGB).
SEED = 2418
EYE_HEIGHT = 1.55
SNOW_COUNT = 100
INNER_RADIUS = 6.2  # odleglosc najblizszych pni
GROUND_BOUGH_FRACTION = .45  # czesc drzew z galeziami dotykajacymi sniegu
INNER_HEIGHT = (4.8, 6.5)
OUTER_HEIGHT = (5.5, 8.0)
rng = random.Random(SEED)
display = start_display()
FOG = (.27,.34,.40)
viz.clearcolor(*FOG)
try:
    viz.fogcolor(*FOG)
    viz.fog(0.042)
except Exception as exc:
    print('Mgla niedostepna:', exc)

# Grupowanie trojkatow wedlug koloru ogranicza liczbe obiektow sceny.
batches = {}
def emit(a,b,c,color):
    key=tuple(round(max(0,min(1,v)),2) for v in color)
    batches.setdefault(key,[]).append((a,b,c))

def shade(c,f):
    return tuple(v*f for v in c)

def terrain(x,z):
    r=math.hypot(x,z)
    fade=min(1,max(0,(r-1.5)/3))
    return fade*(.10*math.sin(x*.85)*math.cos(z*.73)+.08*math.sin(z*1.6+x*.4))

# Lagodne, malarskie przejscie od jasnego centrum do cienia.
for ix in range(-38,38):
    for iz in range(-38,38):
        x,z=ix*.8,iz*.8
        a=(x,terrain(x,z),z); b=(x+.8,terrain(x+.8,z),z)
        c=(x+.8,terrain(x+.8,z+.8),z+.8); d=(x,terrain(x,z+.8),z+.8)
        glow=math.exp(-(x*x+z*z)/65)
        col=(.39+.32*glow,.48+.30*glow,.55+.28*glow)
        emit(a,b,c,shade(col,rng.uniform(.97,1.03)))
        emit(a,c,d,shade(col,rng.uniform(.97,1.03)))

# Organiczne, zwezajace sie konary.
def limb(a,b,r1,r2,color):
    dx,dy,dz=[b[i]-a[i] for i in range(3)]
    length=math.sqrt(dx*dx+dy*dy+dz*dz)
    horizontal=math.hypot(dx,dz)
    u=(-dz/horizontal,0,dx/horizontal) if horizontal>1e-6 else (1,0,0)
    v=((dy*u[2]-dz*u[1])/length,(dz*u[0]-dx*u[2])/length,(dx*u[1]-dy*u[0])/length)
    def ring(p,r):
        return [tuple(p[k]+r*(u[k]*math.cos(i*math.tau/7)+v[k]*math.sin(i*math.tau/7)) for k in range(3)) for i in range(7)]
    A,B=ring(a,r1),ring(b,r2)
    for i in range(7):
        j=(i+1)%7; col=shade(color,.83+.17*(i%3)/2)
        emit(A[i],A[j],B[i],col); emit(B[i],A[j],B[j],col)

# Miekkie, zwezajace sie platy igliwia, z osobna warstwa sniegu.
def bough(a,angle,length,width,drop,green,snow,grounded=False):
    ux,uz=math.cos(angle),math.sin(angle)
    rings=[]
    centers=[]
    for i in range(7):
        t=i/6
        w=width*(.12+.88*math.sin(math.pi*t)**.75)*(1-.55*t)
        y=a[1]+.25*length*math.sin(math.pi*t)-drop*t*t
        x,z=a[0]+ux*length*t,a[2]+uz*length*t
        if grounded:
            y=max(y,terrain(x,z)+.45*w+.012)
        centers.append((x,y,z))
        rings.append([(x-uz*w,y-.12*w,z+ux*w),(x,y+.32*w,z),(x+uz*w,y-.12*w,z-ux*w),(x,y-.45*w,z)])
    for i in range(6):
        A,B=rings[i],rings[i+1]
        for j in range(4):
            k=(j+1)%4
            col=shade(green,1 if j<2 else .75)
            emit(A[j],B[j],A[k],col); emit(A[k],B[j],B[k],col)
        # Snieg na grzbiecie, nie na spodzie galezi.
        def cap(R):
            return [tuple(R[1][k]+(R[j][k]-R[1][k])*.78+((.085 if grounded else .045) if k==1 else 0) for k in range(3)) for j in range(3)]
        C,D=cap(A),cap(B)
        for j in range(2):
            col=shade(snow,1 if j==0 else .92)
            emit(C[j],D[j],C[j+1],col); emit(C[j+1],D[j],D[j+1],col)
    if grounded:
        for i in range(6):
            limb(centers[i],centers[i+1],.045-.036*i/6,.045-.036*(i+1)/6,shade(green,.65))
    else:
        limb(a,centers[-1],.045,.009,shade(green,.65))


def tree(x,z,h,near):
    base=terrain(x,z)
    bark=(.16,.19,.21); green=(.18,.27,.29); snow=(.64,.73,.79)
    leanx,leanz=rng.uniform(-.45,.45),rng.uniform(-.45,.45)
    def trunk(t): return (x+leanx*t*t,base+h*t,z+leanz*t*t)
    for i in range(7):
        t=i/7; u=(i+1)/7
        limb(trunk(t),trunk(u),h*.026*(1-t)+.025,h*.026*(1-u)+.015,bark)
    # Osobny generator: nie zmienia rozmieszczenia drzew z wersji 0.5.
    detail=random.Random(SEED+int(x*1000)*31+int(z*1000))
    if detail.random()<GROUND_BOUGH_FRACTION:
        a=trunk(.13)
        for k in range(detail.randint(2,4)):
            ang=detail.uniform(0,math.tau)
            L=h*detail.uniform(.23,.32)
            ex,ez=a[0]+math.cos(ang)*L,a[2]+math.sin(ang)*L
            if math.hypot(ex,ez)<4.0:
                continue
            drop=a[1]-terrain(ex,ez)
            bough(a,ang,L,L*.32,drop,green,snow,grounded=True)
            peak=(ex,terrain(ex,ez)+.10,ez)
            rim=[(ex+.32*math.cos(j*math.tau/12),0,ez+.24*math.sin(j*math.tau/12)) for j in range(12)]
            rim=[(px,terrain(px,pz)+.008,pz) for px,_,pz in rim]
            for j in range(12):
                emit(peak,rim[j],rim[(j+1)%12],shade(snow,.90))
    levels=9 if near else 7
    for j in range(levels):
        t=.19+j*.73/levels
        a=trunk(t)
        length=h*.29*(1-t)**.85
        count=6 if near else 5
        phase=rng.uniform(0,math.tau)
        for k in range(count):
            ang=phase+k*math.tau/count+rng.uniform(-.16,.16)
            L=length*rng.uniform(.78,1.12)
            # Zachowaj wolna przestrzen wokol glowy uczestnika.
            if a[1]<2.5 and math.hypot(x,z)<5:
                L=min(L,max(.4,math.hypot(x,z)-1.65))
            bough(a,ang,L,L*.29,L*.24,green,snow)
            if near:
                for side in (-1,1):
                    p=(a[0]+math.cos(ang)*L*.43,a[1]+L*.08,a[2]+math.sin(ang)*L*.43)
                    bough(p,ang+side*.65,L*.57,L*.14,L*.19,green,snow)
    # Waskie, miekkie wierzcholki.
    for k in range(4):
        bough(trunk(.91),k*math.tau/4,h*.065,h*.035,h*.02,green,snow)

# Luzne, nieregularne grupy w centrum; gestsze tlo.
# Brak sztucznych galezi nad glowa: otwarte, bezpieczne centrum.
for ring,(radius,count) in enumerate([(INNER_RADIUS,7),(9.5,12),(13.5,19),(18.5,25),(24,30)]):
    for i in range(count):
        angle=math.tau*(i+.43*(ring%2))/count+rng.uniform(-.13,.13)
        d=radius+rng.uniform(0,.8) if ring==0 else radius+rng.uniform(-.8,.8)
        h=rng.uniform(*(INNER_HEIGHT if ring==0 else OUTER_HEIGHT))
        tree(d*math.cos(angle),d*math.sin(angle),h,ring<2)

# Male swierki wypelniaja dalsze przeswity, nie centrum.
for i in range(14):
    a=i*math.tau/14+rng.uniform(-.18,.18); d=rng.uniform(10.5,16)
    tree(d*math.cos(a),d*math.sin(a),rng.uniform(2.4,3.8),False)

# Zaokraglone zaspy o nieregularnych obrysach.
for i in range(48):
    a=rng.uniform(0,math.tau); d=rng.uniform(3.2,14)
    x,z=d*math.cos(a),d*math.sin(a); r=rng.uniform(.4,1.25); h=rng.uniform(.09,.30)
    rings=[]
    for j in range(5):
        t=j/4; rad=r*math.cos(t*math.pi/2)
        rings.append([(x+rad*math.cos(k*math.tau/12),terrain(x+rad*math.cos(k*math.tau/12),z+rad*.7*math.sin(k*math.tau/12))+h*math.sin(t*math.pi/2)+.005,z+rad*.7*math.sin(k*math.tau/12)) for k in range(12)])
    for j in range(4):
        for k in range(12):
            n=(k+1)%12; A,B=rings[j],rings[j+1]; col=shade((.59,.68,.75),.88+j*.035)
            emit(A[k],A[n],B[k],col); emit(B[k],A[n],B[n],col)

for color,triangles in batches.items():
    # Male porcje chronia przed zbyt duzym pojedynczym meshem.
    for i in range(0,len(triangles),12000):
        mesh(triangles[i:i+12000],color)
batches.clear()

# Platki sniegu jako male obiekty 3D, bez migotania.
flakes=[]
for i in range(SNOW_COUNT):
    s=rng.uniform(.009,.018)
    node=box([0,0,0],[s,s,s],(.76,.83,.88))
    flakes.append([node,rng.uniform(-15,15),rng.uniform(.1,10),rng.uniform(-15,15),rng.uniform(.07,.17),rng.uniform(0,math.tau)])

hint=viz.addText3D('Wybierz spokojny punkt w otoczeniu.\nGdy uwaga odplynie, lagodnie do niego wroc.\nH: ukryj wskazowke')
hint.alignment(viz.ALIGN_CENTER_CENTER)
hint.setPosition([0,1.25,1.8])
hint.setScale([.035,.035,.035])
hint.color(.85,.90,.94)
hint.disable(viz.LIGHTING)
show_hint=False
hint.visible(False)

def toggle_hint():
    global show_hint
    show_hint=not show_hint
    hint.visible(show_hint)

# Dzwiek opcjonalny: brak pliku nie blokuje uruchomienia.
audio=[]
for name,volume in [('wind.wav',.30),('lofi.wav',.12)]:
    path=os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets',name)
    if os.path.isfile(path):
        try:
            sound=viz.addAudio(path)
            sound.volume(volume)
            sound.loop(viz.ON)
            sound.play()
            audio.append((sound,volume))
        except Exception as exc:
            print('Audio:',exc)
muted=False

def toggle_audio():
    global muted
    muted=not muted
    for sound,volume in audio: sound.volume(0 if muted else volume)

# Cykl artystyczny: 600 s dnia + 600 s nocy. Kolory RGB mnoza
# bazowe kolory geometrii; nie jest to fizyczna symulacja slonca.
DAY_SECONDS = 150.0
NIGHT_SECONDS = 150.0
CYCLE_SECONDS = DAY_SECONDS + NIGHT_SECONDS
# Pozycja w cyklu, tint geometrii, kolor nieba i mgly.
KEYFRAMES = [
 (0.00, (0.92,0.72,0.70), (0.40,0.32,0.36)),
 (0.10, (1.10,0.99,0.87), (0.57,0.55,0.54)),
 (0.20, (1.12,1.10,1.08), (0.65,0.73,0.80)),
 (0.30, (1.02,1.03,1.08), (0.55,0.64,0.72)),
 (0.40, (1.02,0.84,0.76), (0.46,0.39,0.40)),
 (0.50, (0.82,0.65,0.76), (0.35,0.29,0.40)),
 (0.60, (0.59,0.68,0.86), (0.20,0.26,0.37)),
 (0.70, (0.53,0.64,0.80), (0.12,0.18,0.28)),
 (0.80, (0.48,0.59,0.75), (0.09,0.14,0.23)),
 (0.90, (0.56,0.64,0.80), (0.22,0.28,0.39)),
 (1.00, (0.92,0.72,0.70), (0.40,0.32,0.36)),
]
cycle_start = time.monotonic()
cycle_offset = 0.0
last_light = -1.0
fog_available = True

def mix(a,b,u):
    return tuple(x+(y-x)*u for x,y in zip(a,b))

def update_light(force=False):
    global last_light, fog_available
    elapsed = time.monotonic()-cycle_start
    if not force and elapsed-last_light < .15:
        return
    last_light = elapsed
    phase = ((elapsed+cycle_offset)%CYCLE_SECONDS)/CYCLE_SECONDS
    for a,b in zip(KEYFRAMES,KEYFRAMES[1:]):
        if a[0] <= phase < b[0]:
            u=(phase-a[0])/(b[0]-a[0])
            u=u*u*(3-2*u)
            tint=mix(a[1],b[1],u)
            sky=mix(a[2],b[2],u)
            break
    viz.clearcolor(*sky)
    if fog_available:
        try: viz.fogcolor(*sky)
        except Exception as exc:
            fog_available=False
            print('Kolor mgly:',exc)
    for node,base in lit_nodes:
        node.color(tuple(min(1,c*f) for c,f in zip(base,tint)))

def jump_phase(minutes):
    global cycle_offset
    cycle_offset += minutes*60
    update_light(True)

def reset_cycle():
    global cycle_start,cycle_offset
    cycle_start=time.monotonic()
    cycle_offset=0.0
    update_light(True)

# --- ALFA 0.7: nocne niebo i interakcja spojrzeniem ---
# Schematy artystyczne, nie mapa nieba dla konkretnego miejsca i daty.
# Oddzielny RNG gwarantuje zachowanie geometrii i sniegu z alfa 0.6.
SKY_RADIUS = 70.0
SKY_CENTER = (0.0, EYE_HEIGHT, 0.0)
GAZE_DWELL = 1.0
GAZE_FADE_IN = 2.0
GAZE_FADE_OUT = 3.0
LINE_MAX_ALPHA = .45
GAZE_MARGIN_DEG = 2.0
sky_rng = random.Random(SEED + 701)

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])

def unit(a):
    length=math.sqrt(dot(a,a))
    return tuple(x/length for x in a) if length > 1e-9 else (0.,0.,1.)

def direction(azimuth, elevation):
    az,el=math.radians(azimuth),math.radians(elevation)
    return (math.sin(az)*math.cos(el),math.sin(el),math.cos(az)*math.cos(el))

def sky_point(d):
    return tuple(SKY_CENTER[i]+SKY_RADIUS*d[i] for i in range(3))

def sky_basis(d):
    right=unit(cross((0.,1.,0.),d))
    return right,unit(cross(d,right))

def star_disc(d,radius):
    center=sky_point(d)
    right,up=sky_basis(d)
    rim=[tuple(center[k]+radius*(right[k]*math.cos(i*math.tau/8)+up[k]*math.sin(i*math.tau/8)) for k in range(3)) for i in range(8)]
    return [(center,rim[i],rim[(i+1)%8]) for i in range(8)]

def sky_node(triangles,color):
    # Osobny mesh: nie trafia do lit_nodes i nie jest barwiony przez las.
    viz.startLayer(viz.TRIANGLES)
    for tri in triangles:
        for point in tri:
            viz.vertex(point)
    node=viz.endLayer()
    node.color(color)
    for flag in (viz.LIGHTING,viz.CULL_FACE,viz.FOG,viz.INTERSECTION,viz.DEPTH_WRITE):
        node.disable(flag)
    node.enable(viz.DEPTH_TEST)
    node.enable(viz.BLEND)
    node.alpha(0)
    node.visible(False)
    return node

def smooth01(x):
    x=max(0.,min(1.,x))
    return x*x*(3.-2.*x)

def night_visibility(phase):
    # 10-13 min: pojawianie, 13-17 min: pelne niebo,
    # 17-20 min: zanik. W fazie dziennej gwiazdy niewidoczne.
    return smooth01((phase-.50)/.15)*smooth01((1.-phase)/.15)

# Nazwa, azymut, wysokosc, punkty schematu (w stopniach lokalnych),
# polaczenia. Rozlozone nad polana, aby mozna bylo odkrywac je w 360 stopniach.
CONSTELLATION_LAYOUT = [
    ('Orion', 0, 58, [(-7,9),(7,8),(-3,0),(0,-1),(3,-2),(-7,-12),(8,-12),(0,14)],
        [(0,1),(0,2),(1,4),(2,3),(3,4),(2,5),(4,6),(5,6),(0,7),(7,1)]),
    ('Kasjopeja', 90, 62, [(-12,5),(-6,-4),(0,3),(6,-4),(12,5)],
        [(0,1),(1,2),(2,3),(3,4)]),
    ('Wielki Woz', 180, 59, [(-14,6),(-10,3),(-5,0),(0,-1),(10,1),(11,-8),(1,-9)],
        [(0,1),(1,2),(2,3),(3,4),(4,5),(5,6),(6,3)]),
    ('Byk', 270, 58, [(-11,12),(-4,1),(0,-4),(5,0),(13,14),(-6,-5),(3,-9)],
        [(0,1),(1,2),(2,3),(3,4),(1,5),(5,6),(6,2)]),
]

def offset_direction(center,right,up,x,y):
    # Rzut na sfere. Zachowuje ksztalt schematu przy duzej wysokosci.
    x,y=math.tan(math.radians(x)),math.tan(math.radians(y))
    return unit(tuple(center[i]+right[i]*x+up[i]*y for i in range(3)))

def line_ribbon(a,b,width):
    # Waskie wstegi 3D zamiast linii ekranowych, wspolne dla obu oczu VR.
    side=unit(cross(unit(tuple(b[i]-a[i] for i in range(3))),
                    unit(tuple((a[i]+b[i])*.5-SKY_CENTER[i] for i in range(3)))))
    p=tuple(a[i]+side[i]*width*.5 for i in range(3))
    q=tuple(a[i]-side[i]*width*.5 for i in range(3))
    r=tuple(b[i]+side[i]*width*.5 for i in range(3))
    s=tuple(b[i]-side[i]*width*.5 for i in range(3))
    return [(p,q,r),(r,q,s)]

def gaze_step(dwell,level,focused,dt):
    # Po utracie spojrzenia licznik skupienia jest zerowany.
    # Liniowy przebieg alpha: 0 -> 1 w 2 s, 1 -> 0 w 3 s.
    if focused:
        new_dwell=dwell+dt
        active=max(0.,new_dwell-GAZE_DWELL)-max(0.,dwell-GAZE_DWELL)
        if active>0:
            level=min(1.,level+active/GAZE_FADE_IN)
        elif level>0:
            level=max(0.,level-dt/GAZE_FADE_OUT)
        return new_dwell,level
    return 0.,max(0.,level-dt/GAZE_FADE_OUT)

def set_sky_alpha(node,alpha):
    node.alpha(alpha)
    node.visible(alpha>0.0001)

# Budujemy gwiazdozbiory jako stale uklady na sferze.
constellations=[]
for name,az,el,points,edges in CONSTELLATION_LAYOUT:
    center=direction(az,el)
    right,up=sky_basis(center)
    dirs=[offset_direction(center,right,up,x,y) for x,y in points]
    world=[sky_point(d) for d in dirs]
    stars=[]
    for i,d in enumerate(dirs):
        stars.extend(star_disc(d,.115 if i%3 else .155))
    ribbons=[]
    for a,b in edges:
        ribbons.extend(line_ribbon(world[a],world[b],.045))
    radius=max(math.acos(max(-1.,min(1.,dot(center,d)))) for d in dirs)
    constellations.append(dict(name=name,center=sky_point(center),
        dirs=dirs,angle=radius+math.radians(GAZE_MARGIN_DEG),
        stars=sky_node(stars,(.91,.96,1.)),
        lines=sky_node(ribbons,(.66,.82,.98)),dwell=0.,level=0.))

# Rozproszone gwiazdy, bez zaslaniania jasnych punktow schematow.
background_stars=[]
for size,brightness,count in [(.048,.48,280),(.078,.65,140),(.105,.85,40)]:
    tris=[]
    for i in range(count):
        d=direction(sky_rng.uniform(0,360),math.degrees(math.asin(sky_rng.uniform(.10,.999))))
        if any(dot(d,p)>math.cos(math.radians(.8)) for c in constellations for p in c['dirs']):
            continue
        tris.extend(star_disc(d,size*sky_rng.uniform(.8,1.2)))
    background_stars.append((sky_node(tris,(.83,.90,1.)),brightness))

# Gwiazdy musza byc za drzewami i wewnatrz zakresu renderowania.
viz.clip(.05,120.)
# Snieg i wskazowka nie przerywaja skupienia wzroku na gwiazdach.
for flake in flakes:
    flake[0].disable(viz.INTERSECTION)
hint.disable(viz.INTERSECTION)

# Test zasloniecia maksymalnie co 0.12 s przy stabilnym spojrzeniu,
# aby nie przeciazac renderowania gestej geometrii lasu.
occlusion = dict(target=None, look=None, eye=None, wait=0., blocked=False)

def update_sky(dt):
    phase=((time.monotonic()-cycle_start+cycle_offset)%CYCLE_SECONDS)/CYCLE_SECONDS
    night=night_visibility(phase)
    for node,brightness in background_stars:
        set_sky_alpha(node,night*brightness)
    chosen=None
    if night>.01:
        # Z kamery odczytujemy rzeczywista orientacje widoku, rowniez OpenXR.
        eye=viz.MainView.getPosition()
        look=unit(viz.MainView.getMatrix().getForward())
        best=-1.
        for c in constellations:
            target=unit(tuple(c['center'][i]-eye[i] for i in range(3)))
            alignment=dot(look,target)
            if alignment>=math.cos(c['angle']) and alignment>best:
                chosen=c
                best=alignment
        if chosen is not None:
            # Nie odkrywaj ukladu podczas patrzenia w zaslaniajace go drzewo.
            occlusion['wait']-=dt
            changed=(occlusion['target'] is not chosen or
                     occlusion['look'] is None or
                     dot(look,occlusion['look'])<math.cos(math.radians(2.)) or
                     math.dist(eye,occlusion['eye'])>.10)
            if changed or occlusion['wait']<=0.:
                end=tuple(eye[i]+look[i]*(SKY_RADIUS-2.) for i in range(3))
                occlusion.update(target=chosen,look=tuple(look),eye=tuple(eye),
                                 wait=.12,blocked=viz.intersect(eye,end).valid)
            if occlusion['blocked']:
                chosen=None
        else:
            occlusion['target']=None
    else:
        occlusion['target']=None
    for c in constellations:
        if night<=.0001:
            c['dwell'],c['level']=0.,0.
        else:
            c['dwell'],c['level']=gaze_step(c['dwell'],c['level'],c is chosen,dt)
        set_sky_alpha(c['stars'],night)
        set_sky_alpha(c['lines'],night*LINE_MAX_ALPHA*c['level'])



yaw,pitch,t=0.,0.,0.
def home():
    global yaw,pitch
    yaw,pitch=0.,0.
    if display[0]=='DESKTOP':
        viz.MainView.setPosition([0,EYE_HEIGHT,0])
        viz.MainView.setEuler([0,0,0])

def update():
    global yaw,pitch,t
    dt=min(max(viz.getFrameElapsed(),0),.1)
    t+=dt
    update_light()
    if display[0]=='DESKTOP':
        yaw+=35*dt*(int(viz.key.isDown(viz.KEY_RIGHT))-int(viz.key.isDown(viz.KEY_LEFT)))
        pitch+=25*dt*(int(viz.key.isDown(viz.KEY_DOWN))-int(viz.key.isDown(viz.KEY_UP)))
        yaw %= 360
        pitch=max(-90,min(90,pitch))
        viz.MainView.setEuler([yaw,pitch,0])
    update_sky(dt)
    for f in flakes:
        f[2]-=f[4]*dt
        if f[2]<.03: f[2]=10.
        f[0].setPosition([f[1]+.25*math.sin(t*.35+f[5]),f[2],f[3]+.15*math.cos(t*.25+f[5])])

# Mysz: przytrzymaj lewy przycisk i przeciagnij (tylko Desktop).
def mouse_look(e):
    global yaw,pitch
    if display[0] != 'DESKTOP' or not viz.mouse.getState() & viz.MOUSEBUTTON_LEFT:
        return
    yaw=(yaw+e.dx*.20)%360
    pitch=max(-90,min(90,pitch-e.dy*.20))
    viz.MainView.setEuler([yaw,pitch,0])

if display[0]=='DESKTOP':
    viz.callback(viz.MOUSE_MOVE_EVENT,mouse_look)
home()
update_light(True)
vizact.onkeydown('n',lambda: jump_phase(2))
vizact.onkeydown('b',lambda: jump_phase(-2))
vizact.onkeydown('r',reset_cycle)
vizact.onkeydown(viz.KEY_HOME,home)
vizact.onkeydown('h',toggle_hint)
vizact.onkeydown('m',toggle_audio)
vizact.onkeydown(viz.KEY_ESCAPE,viz.quit)
vizact.onupdate(0,update)
print('Cichy zakatek | alfa 0.7 | '+display[0])
