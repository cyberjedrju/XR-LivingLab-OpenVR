# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-only
"""Fala w drewnie / Wave in Wood. Procedural kinetic study for Vizard 8."""
import math
from pathlib import Path

import viz
import vizact
import vizshape

TAU = 2.0 * math.pi
PERIOD = 7.0
DEFAULT_DISTANCE = 4.65
SETBACK_METERS = 4.0
PAIR_OFFSET = 1.42
EYE_HEIGHT = 1.60
BASE_BOTTOM = .23
HERE = Path(__file__).resolve().parent
GALLERY_HINT = (0.0, 1.0)

OAK = (0.31, 0.17, 0.095)
END_GRAIN = (0.47, 0.27, 0.15)
BEECH = (0.82, 0.55, 0.32)
LIGHT_WOOD = (0.89, 0.67, 0.44)
METAL = (0.29, 0.33, 0.36)
BRASS = (0.67, 0.46, 0.20)
DARK = (0.15, 0.16, 0.16)

viz.setMultiSample(4)
viz.fov(51)
viz.go()
viz.mouse.setOverride(viz.ON)
viz.clearcolor(0.16, 0.19, 0.22)


def load_gallery():
    local_paths = (
        'VizardEnvironments/worldviz_builtin/gallery.osgb',
        '../../VizardEnvironments/worldviz_builtin/gallery.osgb',
        '../art_portal/VizardEnvironments/worldviz_builtin/gallery.osgb',
        'assets/gallery.osgb',
        'gallery.osgb',
    )
    candidates = [(str((HERE / rel).resolve()), rel) for rel in local_paths
                  if (HERE / rel).is_file()]
    # The stock demo resolves through Vizard's own resource search path.
    candidates.append(('gallery.osgb', 'gallery.osgb (zasoby Vizard)'))
    try:
        install = Path(viz.res.getVizardPath())
        for rel in ('resources/gallery.osgb', 'examples/gallery/gallery.osgb'):
            if (install / rel).is_file():
                candidates.append((str(install / rel), rel + ' (instalacja Vizard)'))
    except (AttributeError, TypeError, OSError):
        pass
    for model_path, label in candidates:
        try:
            model = viz.addChild(model_path)
            if model is not None and model != viz.NULL:
                if hasattr(model, 'valid') and not model.valid():
                    continue
                print('Galeria:', label)
                return model, label
        except Exception as error:
            print('Nie mozna wczytac galerii:', label, error)
    print('Brak gallery.osgb; wyswietlam sama rzezbe, bez dobudowanej sali.')
    return None, 'bez modelu galerii'


def orient(x, z, degrees):
    a = math.radians(degrees)
    return x*math.cos(a) + z*math.sin(a), z*math.cos(a) - x*math.sin(a)


def floor_at(x, z):
    # Test the lower storey only, not a ceiling or an upper gallery.
    hit = viz.intersect((x,.45,z), (x,-.55,z))
    if hit.valid and abs(hit.normal[1]) > .8:
        return hit.point[1]
    return None


def view_clear(x, y, z, heading, distance, height=EYE_HEIGHT, target=1.25, front=0):
    dx,dz = orient(0,-distance,heading)
    ex,ez = x+dx,z+dz
    ef = floor_at(ex,ez)
    if ef is None or abs(ef-y) > .13:
        return False
    eye = (ex,y+height,ez)
    targets = [orient(u,0,front) + (h,) for u in (-PAIR_OFFSET,PAIR_OFFSET)
               for h in (target,.68)]
    return not any(viz.intersect(eye, (x+ox,y+h,z+oz)).valid
                   for ox,oz,h in targets)


def stage_for(model):
    if model is None:
        return (0.,0.,0.), 0., DEFAULT_DISTANCE, (-170,170)
    try:
        bb = model.getBoundingBox()
        cx, _, cz = bb.center
        if not (math.isfinite(cx) and math.isfinite(cz)):
            raise ValueError('invalid gallery bounds')
        # Candidate points start in the middle, not at the doorway/spawn.
        grid = [(cx+dx,cz+dz) for dx in (0,-1.2,1.2,-2.4,2.4)
                for dz in (0,-1.2,1.2,-2.4,2.4)]
        grid.sort(key=lambda p: math.dist(p,(cx,cz)))
        hx,hz = GALLERY_HINT
        grid += [(hx+dx,hz+dz) for dx,dz in ((0,0),(-1.5,0),(1.5,0),(0,1.8),(0,-1.8))]
        for x,z in grid:
            y = floor_at(x,z)
            if y is None:
                continue
            for heading in (0,180,90,-90,45,-45,135,-135):
                # Full frame footprint and volume must fit on level, empty floor.
                footprint = [orient(u,v,heading) for u in (-2.67,-1.42,0,1.42,2.06)
                             for v in (-.22,.22)]
                ff = [floor_at(x+dx,z+dz) for dx,dz in footprint]
                if any(f is None or abs(f-y)>.10 for f in ff):
                    continue
                anchors = [orient(u,v,heading) for u,v in
                           ((-2.70,-.31),(2.09,-.31),(-2.70,.31),(2.09,.31))]
                if any(viz.intersect((x+ax,y+h,z+az),(x+bx,y+h,z+bz)).valid
                       for (ax,az),(bx,bz) in ((anchors[0],anchors[1]),
                                              (anchors[2],anchors[3]),
                                              (anchors[0],anchors[3]),
                                              (anchors[1],anchors[2]))
                       for h in (.28,1.1,2.15)):
                    continue
                for distance in (DEFAULT_DISTANCE,4.0,3.55,3.2,2.95):
                    if not view_clear(x,y,z,heading,distance,front=heading):
                        continue
                    # Keep only the contiguous part of the orbit with no wall/door.
                    limits = []
                    for sign in (-1,1):
                        clear = 0
                        for a in range(7,57,7):
                            if not all(view_clear(x,y,z,heading+sign*a,r,h,t,front=heading)
                                       for r,h,t in ((distance,EYE_HEIGHT,1.25),
                                                     (2.9,EYE_HEIGHT,1.25))):
                                break
                            clear = a
                        limits.append(sign*clear)
                    print('Rzezba: wolna podloga i linia widzenia.', (x,y,z), heading)
                    return (x,y,z), heading, distance, tuple(limits)
    except Exception as error:
        print('Nie mozna sprawdzic geometrii galerii:', error)
    print('Nie wykryto wolnego pola w galerii; uzywam widoku przy punkcie demonstracyjnym.')
    x,z = GALLERY_HINT
    return (x,0.,z), 0., 3.45, (-14,14)


gallery, gallery_source = load_gallery()
old_origin, stage_yaw, old_distance, orbit_limits = stage_for(gallery)
# "Back" is away from the original viewer, along the exhibit's local +Z.
shift_x,shift_z = orient(0., SETBACK_METERS, stage_yaw)
origin = (old_origin[0]+shift_x, old_origin[1], old_origin[2]+shift_z)
start_distance = old_distance + SETBACK_METERS
camera_start = (0., start_distance, EYE_HEIGHT)
if gallery is not None:
    try:
        # Keep the requested offset exact, and make any obstruction visible in the log.
        if not view_clear(*origin, stage_yaw, start_distance, front=stage_yaw):
            print('Po przesunieciu o 4 m: sprawdz w Vizardzie linie widzenia do rzezb.')
    except Exception as error:
        print('Nie mozna sprawdzic nowego ustawienia:',error)
sculpture = viz.addGroup()
left_x,left_z = orient(-PAIR_OFFSET,0,stage_yaw)
sculpture.setPosition((origin[0]+left_x, origin[1]-BASE_BOTTOM, origin[2]+left_z))
sculpture.setEuler((stage_yaw,0,0))


def box(size, pos, color, parent=sculpture):
    node = vizshape.addBox(size=size)
    node.setParent(parent)
    node.setPosition(pos)
    node.color(color)
    return node


def ball(pos, scale, color, parent=sculpture):
    node = vizshape.addSphere(radius=1, slices=18, stacks=12)
    node.setParent(parent)
    node.setPosition(pos)
    node.setScale(scale)
    node.color(color)
    return node


def shaft(radius, pos, length=1.0, color=METAL, parent=sculpture):
    node = vizshape.addCylinder(height=length, radius=radius,
                                axis=vizshape.AXIS_Z, slices=16)
    node.setParent(parent)
    node.setPosition(pos)
    node.color(color)
    return node


def between(node, start, end):
    length = math.dist(start, end)
    if length <= 1e-6:
        return
    node.setPosition(tuple((a + b) * 0.5 for a, b in zip(start, end)))
    node.lookAt(end)
    node.setScale(1.0, 1.0, length)


# Only the sculpture and its original oak frame. The floor belongs to the gallery.
box((2.53, 0.12, 0.36), (0, 0.29, 0), OAK)
box((2.53, 0.11, 0.32), (0, 2.38, 0), OAK)
for side in (-1, 1):
    x = side * 1.21
    box((0.115, 2.07, 0.30), (x, 1.345, 0), OAK)
    box((0.021, 1.87, 0.012), (x, 1.35, -0.157), END_GRAIN)
    for y in (0.41, 2.27):
        shaft(0.018, (x, y, -0.162), 0.020, BRASS)
box((2.27, 0.09, 0.12), (0, 0.52, 0.08), DARK)

# A dense, smoothly shaded mesh with a few broad hand-cut ridges.
def unit(v):
    size = math.sqrt(sum(x * x for x in v))
    return tuple(x / size for x in v) if size > 1e-10 else (0, 1, 0)


def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def minus(a, b):
    return tuple(x-y for x, y in zip(a, b))


def profile(rows, t):
    # Catmull-Rom interpolation; profiles are hand-shaped control sections.
    p = max(0.0, min(1.0, t)) * (len(rows)-1)
    i = min(len(rows)-2, int(p))
    f = p-i
    values = (rows[max(0, i-1)], rows[i], rows[i+1], rows[min(i+2, len(rows)-1)])
    return tuple(0.5 * (2*b + (-a+c)*f + (2*a-5*b+4*c-d)*f*f
                        + (-a+3*b-3*c+d)*f*f*f) for a,b,c,d in zip(*values))


def bump(x, y, xc, yc, sx, sy):
    return math.exp(-((x-xc)/sx)**2 - ((y-yc)/sy)**2)


def carved(rows, axis='y', face=False, sections=26, sides=32, parent=sculpture,
           warm=0.0, bend=0.0):
    def sample(t, a):
        h, rx, ry, offset = profile(rows, t)
        c, d = math.cos(a), math.sin(a)
        # Long low-amplitude cuts stay legible in side light.
        cut = 1 + .0032*math.cos(11*a + 1.9*t) + .0013*math.cos(19*a - 1.4*t)
        x, y = max(.0001, rx)*c*cut, max(.0001, ry)*d*cut
        if axis == 'z':
            return (x + offset, y + bend * t*t, h)
        z = y + offset
        if face:
            front = max(0.0, -d) ** 2
            # Nose bridge/tip, brows, cheeks, recessed orbits and lips.
            lift = (.023*bump(x,h,0,.005,.023,.067)
                    + .039*bump(x,h,0,-.038,.021,.027)
                    + .011*bump(abs(x),h,.026,-.045,.013,.013)
                    + .016*bump(abs(x),h,.048,.045,.036,.016)
                    + .020*bump(abs(x),h,.061,-.018,.034,.032)
                    - .020*bump(abs(x),h,.048,.025,.025,.014)
                    + .013*bump(x,h,0,-.086,.039,.013)
                    - .006*bump(x,h,0,-.093,.040,.005)
                    + .013*bump(x,h,0,-.128,.045,.021))
            z -= front*lift
        return (x, h, z)

    rings = []
    eps = .001
    for i in range(sections+1):
        t = i/sections
        ring = []
        for j in range(sides):
            a = 2*math.pi*j/sides
            p = sample(t,a)
            long = minus(sample(min(1,t+eps),a), sample(max(0,t-eps),a))
            around = minus(sample(t,a+eps), sample(t,a-eps))
            n = unit(cross(long, around) if axis == 'y' else cross(around, long))
            streaks = (.0043*math.sin(13*a + 10*t + 1.3*math.sin(5*t))
                       + .0021*math.sin(29*a + 5*t))
            shade = (.011*math.cos(a-.8) + streaks + warm)
            if face and p[2] < -.025:
                shade -= .060*bump(abs(p[0]), p[1], .048, .025, .025, .007)
                shade -= .055*bump(p[0], p[1], 0, -.093, .041, .005)
            rgb = (.765+shade, .548+shade*.78, .363+shade*.63)
            ring.append((p,n,rgb))
        rings.append(ring)
    viz.startLayer(viz.TRIANGLES)
    for i in range(sections):
        for j in range(sides):
            k = (j+1) % sides
            a,b,c,d = rings[i][j],rings[i][k],rings[i+1][j],rings[i+1][k]
            order = (a,b,c,b,d,c) if axis == 'z' else (a,c,b,b,c,d)
            for p,n,rgb in order:
                viz.normal(*n)
                viz.vertexColor(*rgb)
                viz.vertex(*p)
    return viz.endLayer(parent=parent)


# One continuous sternum/clavicle/neck silhouette instead of stacked balls.
box((.065,.97,.07), (0,1.05,.14), DARK)
carved([
    (1.19,.001,.012,.08), (1.24,.073,.061,.05),
    (1.32,.100,.078,.045), (1.45,.135,.098,.035),
    (1.54,.180,.106,.022), (1.63,.196,.099,.011),
    (1.69,.146,.082,.009), (1.73,.074,.064,.009),
    (1.80,.061,.060,.005), (1.89,.054,.053,.001),
], sections=30, sides=36)

head = viz.addGroup(parent=sculpture)
head.setPosition((0,1.994,-.021))
carved([
    (-.155,.011,.033,-.006), (-.132,.055,.070,-.005),
    (-.095,.083,.086,.005), (-.044,.101,.092,.008),
    (.008,.113,.098,.013), (.065,.110,.097,.016),
    (.115,.089,.083,.019), (.153,.054,.060,.021),
    (.164,.001,.003,.021),
], face=True, sections=52, sides=64, parent=head, warm=.035)
for side in (-1, 1):
    ear = ball((side*.107,-.011,.020),(.020,.039,.021), BEECH, head)
    ear.setEuler((0,0,-side*11))
    ball((side*.114,-.008,.006),(.008,.022,.006), END_GRAIN, head)


def build_link(index, side):
    link = viz.addGroup(parent=sculpture)
    profiles = (
        [(0,.031,.028,0),(.18,.059,.054,.006),(.44,.063,.050,.007),
         (.70,.049,.043,.004),(.92,.032,.029,0),(1,.028,.027,0)],
        [(0,.035,.030,0),(.20,.049,.038,.002),(.46,.045,.034,.001),
         (.72,.034,.028,-.002),(1,.025,.023,0)],
        [(0,.030,.024,0),(.25,.029,.023,.001),(.54,.026,.021,.002),
         (.85,.022,.019,.001),(1,.023,.019,0)],
        [(0,.022,.019,0),(.20,.031,.019,.003),(.48,.039,.021,.003),
         (.66,.033,.016,0),(.72,.023,.012,0)],
    )
    carved(profiles[index], axis='z', sections=21, sides=24,
           parent=link, warm=.015 if index in (0,3) else 0)
    if index == 3:
        # Distinct curled fingers, a thumb kicked out at the base.
        for x, reach, width in ((-.025,.94,.009),(-.009,1.04,.010),
                                (.009,1.01,.010),(.026,.89,.008)):
            x *= side
            carved([(.52,width,.012,x),(.68,width,.011,x*1.08),
                    (reach-.10,width*.77,.008,x*1.10),
                    (reach,.0008,.001,x*1.11)],
                   axis='z', sections=14, sides=14, parent=link, bend=-.018)
        carved([(.23,.015,.013,.018*side),(.38,.014,.013,.036*side),
                (.57,.009,.009,.047*side),(.63,.001,.001,.048*side)],
               axis='z', sections=14, sides=16, parent=link, bend=-.015)
    return link


# Four links per side with the original phase delays and drive.
LENGTHS = (0.265, 0.255, 0.19, 0.132)
arm_sets = []
for side in (-1, 1):
    links, joints, rods, cam_arms, cam_tips = [], [], [], [], []
    for i, width in enumerate((0.092, 0.078, 0.058, 0.047)):
        links.append(build_link(i, side))
        if i < 3:
            joints.append(ball((0, 0, 0), (width*.38,width*.34,width*.31), END_GRAIN))
    for _ in range(2):
        rods.append(shaft(0.009, (0, 0, 0)))
        cam_arms.append(shaft(0.014, (0, 0, 0), color=BRASS))
        cam_tips.append(ball((0, 0, 0), (0.026,) * 3, BRASS))
    arm_sets.append((side, links, joints, rods, cam_arms, cam_tips))
between(shaft(0.024, (0, 0, 0)), (-1.02, .66, .075), (1.02, .66, .075))

# The exposed belt has a path of two straights and two semicircles.
PULLEY_X = 0.82
PULLEY_Y = 0.445
PULLEY_R = 0.075
SPAN = 2 * PULLEY_X
BELT_LENGTH = 2 * SPAN + TAU * PULLEY_R
pulley_spokes = []
for side in (-1, 1):
    x = side * PULLEY_X
    shaft(PULLEY_R * 0.84, (x, PULLEY_Y, -0.17), 0.042)
    shaft(0.024, (x, PULLEY_Y, -0.215), 0.045, BRASS)
    pulley_spokes.append((x, box((0.116, 0.013, 0.013),
                               (x, PULLEY_Y, -0.197), BRASS)))
belt = [box((0.030, 0.012, 0.018), (0, 0, 0), METAL) for _ in range(92)]
box((0.17, 0.17, 0.21), (1.04, 0.44, 0.02), DARK)


def belt_point(distance):
    s = distance % BELT_LENGTH
    arc = math.pi * PULLEY_R
    if s < SPAN:
        return -PULLEY_X + s, PULLEY_Y + PULLEY_R, 0.0
    s -= SPAN
    if s < arc:
        a = math.pi / 2 - s / PULLEY_R
        return PULLEY_X + PULLEY_R * math.cos(a), PULLEY_Y + PULLEY_R * math.sin(a), a - math.pi / 2
    s -= arc
    if s < SPAN:
        return PULLEY_X - s, PULLEY_Y - PULLEY_R, math.pi
    a = -math.pi / 2 - (s - SPAN) / PULLEY_R
    return -PULLEY_X + PULLEY_R * math.cos(a), PULLEY_Y + PULLEY_R * math.sin(a), a - math.pi / 2


def arm_points(side, phase):
    points = [(side * 0.155, 1.64, -0.025)]
    for i, length in enumerate(LENGTHS):
        # The delay along the links makes the tips follow the shoulders.
        delayed = phase - i * .72 + side * .56
        angle = math.radians(-9 + i * 4 + (15 + 5 * i) * math.sin(delayed))
        x, y, z = points[-1]
        points.append((x + side * length * math.cos(angle), y + length * math.sin(angle), z))
    return points


def pose(phase):
    head.setEuler((4 * math.sin(phase - .3), 0, 3 * math.sin(phase)))
    for side, links, joints, rods, cams, tips in arm_sets:
        points = arm_points(side, phase)
        for i, link in enumerate(links):
            link.setPosition(points[i])
            link.lookAt(points[i+1])
            link.setScale(1.0, 1.0, LENGTHS[i])
        for i, joint in enumerate(joints):
            joint.setPosition(points[i+1])
        for i, joint_index in enumerate((2, 4)):
            pin = (side * (0.57 + .30 * i), .66, .075)
            a = phase + side * .56 - i * 1.44
            tip = (pin[0], pin[1] + .058 * math.sin(a), pin[2] + .058 * math.cos(a))
            upper = points[joint_index]
            between(cams[i], pin, tip)
            between(rods[i], tip, upper)
            tips[i].setPosition(tip)
    offset = phase / TAU * BELT_LENGTH
    for i, piece in enumerate(belt):
        x, y, a = belt_point(i / len(belt) * BELT_LENGTH + offset)
        piece.setPosition((x, y, -0.216))
        piece.setEuler((0, 0, math.degrees(a)))
    for _, spoke in pulley_spokes:
        spoke.setEuler((0, 0, -math.degrees(8 * phase)))



# Counterpoint: the dancer transfers weight with the feet planted.
dancer = viz.addGroup()
right_x,right_z = orient(PAIR_OFFSET,0,stage_yaw)
dancer.setPosition((origin[0]+right_x,origin[1],origin[2]+right_z))
dancer.setEuler((stage_yaw,0,0))
box((1.22,.10,.53),(0,.05,.05),OAK,parent=dancer)
box((.034,.92,.034),(0,.52,.225),DARK,parent=dancer)

pelvis = viz.addGroup(parent=dancer)
bodice = viz.addGroup(parent=pelvis)
bodice.setPosition((0,.085,0))
# Plain varnished-wood lay figure: no clothes, hair or facial features.
MANNEQUIN = (.79,.61,.41)
JOINTS = (.66,.45,.27)
PEGS = (.46,.30,.18)
ball((0,-.025,0),(.137,.124,.090),MANNEQUIN,pelvis)
ball((0,.018,0),(.069,.052,.059),JOINTS,bodice)
carved([(-.040,.041,.046,0),(.011,.078,.073,.005),
        (.113,.108,.086,.005),(.230,.144,.082,.002),
        (.305,.143,.066,.002),(.335,.104,.049,.004),
        (.346,.052,.039,.005),(.348,.001,.001,.005)],
       parent=bodice, sections=24, sides=32, warm=.051)
ball((0,.380,.004),(.048,.061,.047),JOINTS,bodice)
d_head = viz.addGroup(parent=bodice)
d_head.setPosition((0,.503,0))
ball((0,.010,-.002),(.081,.112,.077),MANNEQUIN,d_head)

short_limb = [(0,.020,.020,0),(.14,.035,.034,.002),
              (.40,.042,.037,.002),(.69,.032,.030,.002),
              (.91,.026,.025,0),(1,.015,.015,0)]
shin_profile = [(0,.016,.017,0),(.18,.033,.031,.002),
                (.47,.035,.029,.002),(.79,.024,.021,0),
                (.93,.019,.018,0),(1,.012,.013,0)]
dancer_arms, dancer_legs = [], []
for side in (-1,1):
    for body, profiles, coll in ((bodice,(short_limb,shin_profile),dancer_arms),
                                 (dancer,(short_limb,shin_profile),dancer_legs)):
        pair = [carved(p,axis='z',parent=body,sections=15,sides=20,warm=.055)
                for p in profiles]
        joint_sizes = (.043,.033,.024) if body is bodice else (.046,.038,.024)
        joints = [(ball((0,0,0),(w,w,w),JOINTS,body),
                   ball((0,0,0),(w*.48,w*.48,.009),PEGS,body),w)
                  for w in joint_sizes]
        if body is bodice:
            hand = carved([(0,.011,.013,0),(.26,.021,.015,0),
                           (.66,.022,.012,0),(.91,.011,.009,0),(1,.001,.001,0)],
                          axis='z',parent=body,sections=12,sides=20,warm=.055)
            pair.append(hand)
        coll.append((side,pair,joints))
    ball((side*.137,.130,-.047),(.044,.030,.081),MANNEQUIN,dancer)


def move_joints(joints, points):
    for (joint,peg,width),(x,y,z) in zip(joints,points):
        joint.setPosition((x,y,z))
        peg.setPosition((x,y,z-width*.93))


hip_rods = []
for side in (-1,1):
    wheel_x = side*.375
    shaft(.081,(wheel_x,.205,-.102),.043,BRASS,dancer)
    axle = box((.124,.016,.025),(wheel_x,.205,-.132),METAL,parent=dancer)
    drive = shaft(.009,(0,0,0),color=BRASS,parent=dancer)
    hip_rods.append((side,wheel_x,axle,drive))
between(shaft(.015,(0,0,0),parent=dancer),(-.443,.206,-.055),(.443,.206,-.055))


def place_link(node,a,b):
    node.setPosition(a)
    node.lookAt(b)
    node.setScale(1,1,math.dist(a,b))


def dance_points(phase, side):
    # Hip travel, rack and torso counter-rotation are phase-linked; ankles stay fixed.
    cx = .116*math.sin(phase)
    cy = 1.027-.035*math.cos(2*phase)
    roll = .155*math.sin(phase+.38)
    cz = .043*math.sin(phase+.62)
    hip = (cx+side*.083*math.cos(roll),cy-.137+side*.083*math.sin(roll),cz)
    ankle = (side*.137,.165,-.005)
    knee = ((hip[0]+ankle[0])*.5+side*.018,
            (hip[1]+ankle[1])*.5-.028,
            (hip[2]+ankle[2])*.5-.091-.023*math.cos(phase+side*1.1))
    return (cx,cy,cz,roll), (hip,knee,ankle)


def dance_pose(phase):
    cx,cy,cz,roll = dance_points(phase,1)[0]
    pelvis.setPosition((cx,cy,cz))
    pelvis.setEuler((6*math.cos(phase+.35),0,math.degrees(roll)))
    bodice.setEuler((-9*math.cos(phase+.12),3*math.sin(phase),-12*math.sin(phase+.28)))
    d_head.setEuler((5*math.sin(phase-.30),-2,-3*math.sin(phase)))
    for side,(thigh,shin),joints in dancer_legs:
        _,(hip,knee,ankle) = dance_points(phase,side)
        place_link(thigh,hip,knee)
        place_link(shin,knee,ankle)
        move_joints(joints,(hip,knee,ankle))
    for side,(upper,fore,hand),joints in dancer_arms:
        sweep = math.sin(phase-.58+side*.42)
        shoulder = (side*.132,.296,0)
        elbow = (side*(.258+.038*sweep),.107+.025*sweep,-.050-side*.011)
        wrist = (side*(.302+.060*sweep),-.073+.037*sweep,-.093)
        tip = (wrist[0]+side*.023,wrist[1]-.078,wrist[2]-.019)
        for node,a,b in ((upper,shoulder,elbow),(fore,elbow,wrist),(hand,wrist,tip)):
            place_link(node,a,b)
        move_joints(joints,(shoulder,elbow,wrist))
    for side,x,arm,rod in hip_rods:
        a = phase+side*.52
        arm.setEuler((0,0,math.degrees(a)))
        lower = (x+.061*math.cos(a),.205+.061*math.sin(a),-.154)
        upper = (cx+side*.135*math.cos(roll),cy+side*.135*math.sin(roll)-.06,cz-.083)
        between(rod,lower,upper)


state = dict(t=0.0, yaw=camera_start[0], radius=camera_start[1],
             height=camera_start[2], focus=1.25, feature=0, paused=False, speed=1.0)
hud = viz.addText('Fala w drewnie / Tancerka | SPACJA: pauza | strzalki: widok | F/G: detale | R: reset',
                  parent=viz.SCREEN)
hud.setPosition(.025, .94)
hud.fontSize(18)


def view():
    angle = math.radians(stage_yaw + state['yaw'])
    radius = state['radius']
    tx,tz = orient(state['feature']*PAIR_OFFSET,0,stage_yaw)
    eye = (origin[0] + tx + radius * math.sin(angle),
           origin[1] + state['height'],
           origin[2] + tz - radius * math.cos(angle))
    target = (origin[0]+tx,origin[1]+state['focus'],origin[2]+tz)
    viz.MainView.setPosition(eye)
    viz.MainView.lookAt(target)


def status():
    label = 'PAUZA' if state['paused'] else 'RUCH'
    hud.message('Fala w drewnie / Tancerka | %s %.2fx | SPACJA: pauza | 1/2/3: tempo | strzalki: widok | R: reset'
                % (label, state['speed']))


def pause():
    state['paused'] = not state['paused']
    status()


def speed(value):
    state['speed'] = value
    status()


def reset_camera():
    state['yaw'], state['radius'], state['height'] = camera_start
    state.update(focus=1.25,feature=0)
    view()


def close_up(feature):
    if state['feature'] == feature:
        reset_camera()
        return
    tx,tz = orient(feature*PAIR_OFFSET,0,stage_yaw)
    distance = 1.47 if feature < 0 else 1.82
    height = 1.88 if feature < 0 else 1.54
    target = 1.71 if feature < 0 else 1.15
    if gallery is not None:
        dx,dz = orient(0,-distance,stage_yaw)
        ex,ez = origin[0]+tx+dx, origin[2]+tz+dz
        try:
            hit = gallery.intersect((ex,origin[1]+height,ez),
                                    (origin[0]+tx,origin[1]+target,origin[2]+tz))
            ground = gallery.intersect((ex,.45,ez),(ex,-.55,ez))
            if hit.valid or not ground.valid:
                print('Detal zasloniety przez geometrie galerii; zostawiam plan ogolny.')
                return
        except Exception as error:
            print('Nie mozna sprawdzic punktu detalu:',error)
            return
    state.update(yaw=0,radius=distance,height=height,focus=target,feature=feature)
    view()

def reset():
    state.update(t=0.0, paused=False, speed=1.0)
    reset_camera()
    pose(0)
    dance_pose(.58)
    status()


def update():
    dt = min(max(viz.getFrameElapsed(), 0.0), 0.05)
    pressed = viz.key.isDown
    old_yaw,old_radius = state['yaw'],state['radius']
    state['yaw'] += 40 * dt * (int(pressed(viz.KEY_RIGHT)) - int(pressed(viz.KEY_LEFT)))
    if state['feature']:
        state['yaw'] = 0
    elif gallery is not None:
        state['yaw'] = max(orbit_limits[0], min(orbit_limits[1], state['yaw']))
    zoom = int(pressed(viz.KEY_DOWN)) - int(pressed(viz.KEY_UP))
    if not state['feature']:
        state['radius'] = min(start_distance,
                              max(2.90, state['radius'] + zoom * dt * 1.25))
    if (gallery is not None and not state['feature']
            and (state['yaw'],state['radius']) != (old_yaw,old_radius)):
        a = stage_yaw + state['yaw']
        dx,dz = orient(0,-state['radius'],a)
        ex,ez = origin[0]+dx,origin[2]+dz
        try:
            eye = (ex,origin[1]+state['height'],ez)
            ground = gallery.intersect((ex,.45,ez),(ex,-.55,ez))
            clear = (ground.valid and abs(ground.point[1]-origin[1]) < .13
                     and all(not gallery.intersect(eye,
                                  (origin[0]+x,origin[1]+1.25,origin[2]+z)).valid
                             for x,z in ((left_x,left_z),(right_x,right_z))))
        except Exception:
            clear = False
        if not clear:
            state['yaw'],state['radius'] = old_yaw,old_radius
    view()
    if not state['paused']:
        state['t'] = (state['t'] + dt * state['speed']) % PERIOD
        phase = TAU * state['t'] / PERIOD
        pose(phase)
        dance_pose(phase + .58)


reset()
vizact.onkeydown(' ', pause)
vizact.onkeydown('1', speed, .5)
vizact.onkeydown('2', speed, 1.0)
vizact.onkeydown('3', speed, 1.5)
vizact.onkeydown('r', reset)
vizact.onkeydown(viz.KEY_HOME, reset_camera)
vizact.onkeydown('f', close_up, -1)
vizact.onkeydown('g', close_up, 1)
vizact.onkeydown(viz.KEY_ESCAPE, viz.quit)
vizact.onupdate(0, update)
