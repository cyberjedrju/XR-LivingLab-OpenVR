# ============================================================
# gallery_hands_art_hallucination_quest3_09.py
# QUEST 3 OPENXR + ART PORTAL 0.9 - PER-EYE CAPTURE
# WorldViz Vizard 8.3.1 / Quest Link or Air Link / gallery.osgb
# ============================================================

import os
import viz
import vizact
import vizshape
import math
from collections import deque

# ============================================================
# QUEST 3 / OPENXR
# ============================================================

# PC VR: Vizard runs on Windows; Quest 3 uses Link/Air Link.
# PC VR: Vizard dziala na Windows; Quest 3 przez Link/Air Link.
# Failed OpenXR initialization falls back to desktop / W razie bledu: desktop.

# Select rendering mode / Wybierz tryb wyswietlania.
import vizinput
choice = vizinput.choose('Display mode / Tryb wyswietlania', ['Desktop / Monitor', 'VR / Gogle (OpenXR)'])
USE_QUEST3_OPENXR = (choice == 1)
SHOW_XR_JOINT_MARKERS = True
CONTROLLER_FAKE_FINGER_GAP = 0.085
# Controllers: right stick Y = height (m), left stick X = width multiplier.
CONTROLLER_PORTAL_HEIGHT = 0.30
CONTROLLER_PORTAL_WIDTH_SCALE = 1.0
STICK_DEADZONE = 0.20
INPUT_MODE = 'AUTO'  # AUTO / HANDS / CONTROLLERS

# Separate full-view textures for the two eyes, not a packed stereo atlas.
# Lower to 1024 if GPU frame time is too high; 2048 gives sharper filters.
PORTAL_CAPTURE_SIZE = 1536
# Start with an unmodified view for checking binocular alignment.
# Right trigger / F then selects LENS. Key 0 returns to this test.
PORTAL_START_CLEAR = True

openxr = None
xr_client = None
xr_hmd = None
xr_head = None
xr_ready = False

if USE_QUEST3_OPENXR:
    try:
        import openxr
        openxr.config.HandTracker = True
        openxr.config.AssignDefaultInputActions = True
    except Exception as error:
        print('')
        print('NIE MOZNA ZAIMPORTOWAC MODULU OPENXR:')
        print(error)
        print('')

# ============================================================
# HAND PARAMETERS
# ============================================================

MARKER_RADIUS_INDEX = 0.025
MARKER_RADIUS_THUMB = 0.020

DEFAULT_DEPTH = 1.30
MIN_DEPTH = 0.35
MAX_DEPTH = 4.00
DEPTH_STEP = 0.10

DEFAULT_GAP = 0.085
MIN_GAP = 0.015
MAX_GAP = 0.25
GAP_STEP = 0.008

LEFT_START = [0.35, 0.52]
RIGHT_START = [0.65, 0.52]

SCREEN_SAMPLE_EPSILON = 0.01

# ============================================================
# PORTAL PARAMETERS
# ============================================================

PORTAL_MIN_OPEN = 0.025
PORTAL_FULL_OPEN = 0.080
PORTAL_MIN_WIDTH = 0.12

PORTAL_SPRING = 75.0
PORTAL_DAMPING = 13.0

MOTION_SPEED_FOR_MAX = 1.8
MOTION_SMOOTH = 0.12

DEPTH_SPEED_FOR_MAX = 2.0
DEPTH_ATTACK = 0.60
DEPTH_DECAY = 3.5

BASE_EFFECT_STRENGTH = 1.0
BOOST_EFFECT_STRENGTH = 2.20

RIPPLE_COUNT = 5

TRAIL_COUNT = 4
TRAIL_HISTORY = 22
TRAIL_SAMPLE_FRAMES = 2

DEFAULT_FLIP_CAPTURE_Y = 0

# ============================================================
# VIZARD
# ============================================================

viz.setMultiSample(4)
viz.fov(60)
viz.go()

# WorldViz zaleca uruchomienie okna graficznego przed inicjalizacja OpenXR.
if openxr is not None:
    try:
        xr_client = openxr.getClient()

        if xr_client is None:
            raise RuntimeError('Nie znaleziono aktywnego runtime OpenXR.')

        if xr_client.isReferenceSpaceSupported(openxr.REFERENCE_SPACE_STAGE):
            xr_client.setReferenceSpace(openxr.REFERENCE_SPACE_STAGE)
        elif xr_client.isReferenceSpaceSupported(openxr.REFERENCE_SPACE_LOCAL_FLOOR):
            xr_client.setReferenceSpace(openxr.REFERENCE_SPACE_LOCAL_FLOOR)

        xr_hmd = openxr.HMD(window=viz.MainWindow)
        xr_hmd.setMonoMirror(True)
        xr_head = xr_hmd.getSensor()
        if xr_head is None:
            raise RuntimeError('OpenXR nie utworzyl sensora glowy.')
        xr_head_link = viz.link(xr_head, viz.MainView)
        xr_ready = True

    except Exception as error:
        xr_ready = False
        if xr_hmd is not None:
            xr_hmd.remove()
            xr_hmd = None
        print('')
        print('QUEST 3 / OPENXR NIE URUCHOMIL SIE:')
        print(error)
        print('Uruchamiam awaryjny tryb DESKTOP.')
        print('')

if xr_ready:
    viz.mouse.setOverride(viz.ON)
    print('OpenXR aktywny - obraz wysylany do Quest 3.')
    print(('OpenXR runtime:', xr_client.getSystemInfo().runtimeName))
    print(('OpenXR device:', xr_client.getSystemInfo().systemName))
else:
    viz.MainView.move([0, 0, -1])


# ============================================================
# WYBOR SRODOWISKA
# ============================================================

ENV = 'GALLERY'

# All project paths are relative to the script, not the working directory.
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_ROOT = os.environ.get("VIZARD_ENV_ROOT") or os.path.join(PROJECT_DIR, "VizardEnvironments")
if not os.path.isabs(ENV_ROOT):
    ENV_ROOT = os.path.join(PROJECT_DIR, ENV_ROOT)

ENVIRONMENTS = {

    # --------------------------------------------------------
    # PEWNE - Z VIZARDA 6
    # --------------------------------------------------------

    'GALLERY':
        r"worldviz_builtin\gallery.osgb",

    'DOJO':
        r"worldviz_builtin\dojo.osgb",

    'LAB':
        r"worldviz_builtin\lab.osgb",

    'MAZE':
        r"worldviz_builtin\maze.osgb",

    'PIAZZA':
        r"worldviz_builtin\piazza.osgb",

    'PIT':
        r"worldviz_builtin\pit.osgb",

    'COURT':
        r"worldviz_builtin\court.ive",


    # --------------------------------------------------------
    # DEMO COLLECTION - MOGA WYMAGAC VIZARDA 8
    # --------------------------------------------------------

    'LOFT':
        r"worldviz_demo_collection\Demo Collection\Demos\living_loft\art\living_loft.osgb",

    'LOBBY':
        r"worldviz_demo_collection\Demo Collection\Demos\modern_lobby\art\modern_lobby.osgb",

    'KITCHEN':
        r"worldviz_demo_collection\Demo Collection\Demos\commercial_kitchen\art\Kitchen.osgb",

    'ROBOT_ROOM':
        r"worldviz_demo_collection\Demo Collection\Demos\box_stacker\art\models\RobotArmRoom.osgb",

    'OFFICE':
        r"worldviz_demo_collection\Demo Collection\Demos\scanned_models\art\overlays\mesh\DeckersOffice.OSGB",

    'RUINS':
        r"worldviz_demo_collection\Demo Collection\Demos\scanned_models\art\overlays\mesh\ruin_-_interiorscanchallenge.osgb",

    'HUT':
        r"worldviz_demo_collection\Demo Collection\Demos\scanned_models\art\overlays\mesh\stone_hut_scan_4k__french_countryside_photoscan.osgb",

    'BEACH':
        r"worldviz_demo_collection\Demo Collection\Demos\scanned_models\art\overlays\mesh\the_bluffs_of_ellwood_beach.osgb",
}


# ============================================================
# LADOWANIE
# ============================================================

# Prefer the existing environment collection, then project-local assets,
# then Vizard's own resource search path (including installed models).
model_parts = ENVIRONMENTS[ENV].replace('\\', '/').split('/')
model_name = model_parts[-1]
candidates = [
    os.path.join(ENV_ROOT, *model_parts),
    os.path.join(PROJECT_DIR, 'assets', model_name),
    os.path.join(PROJECT_DIR, model_name),
]
try:
    resource = viz.res.getFullPath(model_name)
    if resource:
        candidates.append(resource)
except Exception as error:
    print('Vizard resource lookup:', error)
try:
    install_dir = viz.res.getVizardPath()
    if install_dir:
        candidates.extend([
            os.path.join(install_dir, 'resources', model_name),
            os.path.join(install_dir, 'examples', 'gallery', model_name),
        ])
except Exception as error:
    print('Vizard installation lookup:', error)

print("Loading environment:", ENV)
gallery = None
MODEL_PATH = None
seen_paths = set()
for candidate in candidates:
    candidate = os.path.normpath(candidate)
    key = os.path.normcase(os.path.abspath(candidate))
    if key in seen_paths:
        continue
    seen_paths.add(key)
    if not os.path.isfile(candidate):
        continue
    try:
        model = viz.addChild(candidate)
        if model is not None and model != viz.NULL:
            gallery = model
            MODEL_PATH = candidate
            print('Model loaded / Zaladowano model:', MODEL_PATH)
            break
    except Exception as error:
        print('Model load failed / Blad ladowania:', candidate, error)

if gallery is None and ENV == 'GALLERY':
    print('Model missing / Brak modelu: procedural gallery / galeria proceduralna')
    def room_box(size, pos, color):
        obj = vizshape.addBox(size=size)
        obj.setPosition(pos)
        obj.color(color)
        return obj
    room_box([10,.1,12],[0,-.05,3],[.58,.58,.55])
    room_box([10,3.2,.12],[0,1.6,9],[.85,.85,.82])
    for side in (-1,1):
        room_box([.12,3.2,12],[side*5,1.6,3],[.85,.85,.82])
    for x, color in [(-3,[.22,.43,.65]),(0,[.72,.42,.21]),(3,[.30,.58,.40])]:
        room_box([1.7,1.25,.12],[x,1.65,8.85],[.16,.16,.16])
        room_box([1.55,1.1,.14],[x,1.65,8.76],color)
        room_box([.65,.65,.16],[x-.2,1.65,8.66],[.82,.77,.55])
elif gallery is None:
    raise RuntimeError('Missing model / Brak modelu: ' + model_name + '\nSearched / Szukano: ' + '; '.join(candidates))

# ============================================================
# HELPERS
# ============================================================

def clamp(value, minimum, maximum):
    return max(minimum, min(maximum, value))

def vec_add(a, b):
    return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]

def vec_sub(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]

def vec_mul(a, s):
    return [a[0] * s, a[1] * s, a[2] * s]

def vec_cross(a, b):
    return [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0]
    ]

def vec_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

def quat_rotate_vector(quat, vector):
    """Obraca wektor kwaternionem Vizarda [x,y,z,w]."""
    q = [quat[0], quat[1], quat[2]]
    w = quat[3]
    qq = vec_dot(q, q)
    qv = vec_dot(q, vector)
    cross = vec_cross(q, vector)

    return [
        2.0 * qv * q[0] + (w * w - qq) * vector[0] + 2.0 * w * cross[0],
        2.0 * qv * q[1] + (w * w - qq) * vector[1] + 2.0 * w * cross[1],
        2.0 * qv * q[2] + (w * w - qq) * vector[2] + 2.0 * w * cross[2]
    ]

def vec_length(a):
    return math.sqrt(a[0]*a[0] + a[1]*a[1] + a[2]*a[2])

def vec_distance(a, b):
    return vec_length(vec_sub(a, b))

def vec_lerp(a, b, t):
    return [
        a[0] + (b[0] - a[0]) * t,
        a[1] + (b[1] - a[1]) * t,
        a[2] + (b[2] - a[2]) * t
    ]

def average_points(points):
    count = float(len(points))
    return [
        sum(p[0] for p in points) / count,
        sum(p[1] for p in points) / count,
        sum(p[2] for p in points) / count
    ]

# ============================================================
# HAND CLASSES
# ============================================================

class SimulatedHand(object):

    def __init__(self, simulator, side):
        self.simulator = simulator
        self.side = side

    def get_index_tip(self):
        return list(self.simulator.joint_positions[self.side]['index_tip'])

    def get_thumb_tip(self):
        return list(self.simulator.joint_positions[self.side]['thumb_tip'])

    def get_depth(self):
        return self.simulator.state[self.side]['depth']


class DesktopHandSimulator(object):

    LEFT = 'left'
    RIGHT = 'right'

    def __init__(self):

        self.active_side = self.LEFT
        self.hand_mode = True

        self.state = {
            self.LEFT: {
                'screen': list(LEFT_START),
                'depth': DEFAULT_DEPTH,
                'gap': DEFAULT_GAP,
            },
            self.RIGHT: {
                'screen': list(RIGHT_START),
                'depth': DEFAULT_DEPTH,
                'gap': DEFAULT_GAP,
            }
        }

        self.joint_positions = {
            self.LEFT: {
                'index_tip': [0, 0, 0],
                'thumb_tip': [0, 0, 0],
            },
            self.RIGHT: {
                'index_tip': [0, 0, 0],
                'thumb_tip': [0, 0, 0],
            }
        }

        self.left_hand = SimulatedHand(self, self.LEFT)
        self.right_hand = SimulatedHand(self, self.RIGHT)

        self.markers = {
            self.LEFT: self._create_hand_markers([1.0, 0.18, 0.18]),
            self.RIGHT: self._create_hand_markers([0.15, 0.40, 1.0]),
        }

        vizact.onkeydown('1', self.set_active_hand, self.LEFT)
        vizact.onkeydown('2', self.set_active_hand, self.RIGHT)
        vizact.onkeydown('q', self.adjust_gap, -GAP_STEP)
        vizact.onkeydown('e', self.adjust_gap, GAP_STEP)
        vizact.onwheelup(self.adjust_depth, -DEPTH_STEP)
        vizact.onwheeldown(self.adjust_depth, DEPTH_STEP)
        vizact.onkeydown('h', self.toggle_hand_mode)
        vizact.onkeydown('r', self.reset)
        vizact.onkeydown('p', self.print_positions)

        vizact.ontimer(0, self.update)

        viz.mouse(viz.OFF)
        self._refresh_all()

        print('')
        print('=======================================')
        print('DesktopHandSimulator 0.5')
        print('=======================================')
        print('1 / 2   select hand')
        print('LMB     move hand')
        print('wheel   depth')
        print('Q / E   finger opening')
        print('H       hand / navigation')
        print('R       reset')
        print('P       print positions')
        print('=======================================')
        print('')

    def _create_hand_markers(self, color):

        index_marker = vizshape.addSphere(radius=MARKER_RADIUS_INDEX)
        index_marker.color(color)
        index_marker.setRenderLimit(viz.RENDER_LIMIT_EXCLUDE_RENDER_NODE)

        thumb_marker = vizshape.addSphere(radius=MARKER_RADIUS_THUMB)
        thumb_marker.color(color)
        thumb_marker.setRenderLimit(viz.RENDER_LIMIT_EXCLUDE_RENDER_NODE)

        return {
            'index_tip': index_marker,
            'thumb_tip': thumb_marker
        }

    def _screen_to_world_at_depth(self, screen_pos, depth):

        line = viz.MainWindow.screenToWorld(screen_pos)
        direction = line.dir

        length = math.sqrt(
            direction[0]**2 +
            direction[1]**2 +
            direction[2]**2
        )

        if length <= 0.000001:
            return list(line.begin)

        dx = direction[0] / length
        dy = direction[1] / length
        dz = direction[2] / length

        return [
            line.begin[0] + dx * depth,
            line.begin[1] + dy * depth,
            line.begin[2] + dz * depth
        ]

    def _world_gap_to_screen_gap(self, center, depth, world_gap):

        x = center[0]
        y = center[1]
        eps = SCREEN_SAMPLE_EPSILON

        p1 = self._screen_to_world_at_depth([x, y - eps * 0.5], depth)
        p2 = self._screen_to_world_at_depth([x, y + eps * 0.5], depth)

        world_distance = vec_distance(p1, p2)

        if world_distance < 0.000001:
            return 0.05

        world_per_screen = world_distance / eps

        return clamp(world_gap / world_per_screen, 0.004, 0.70)

    def _update_hand_joints(self, side):

        state = self.state[side]

        center_x = state['screen'][0]
        center_y = state['screen'][1]
        depth = state['depth']
        gap = state['gap']

        screen_gap = self._world_gap_to_screen_gap([center_x, center_y], depth, gap)
        half_gap = screen_gap * 0.5

        index_screen = [
            center_x,
            clamp(center_y + half_gap, 0.001, 0.999)
        ]

        thumb_screen = [
            center_x,
            clamp(center_y - half_gap, 0.001, 0.999)
        ]

        self.joint_positions[side]['index_tip'] = self._screen_to_world_at_depth(index_screen, depth)
        self.joint_positions[side]['thumb_tip'] = self._screen_to_world_at_depth(thumb_screen, depth)

    def _update_markers(self, side):

        joints = self.joint_positions[side]
        markers = self.markers[side]

        markers['index_tip'].setPosition(joints['index_tip'])
        markers['thumb_tip'].setPosition(joints['thumb_tip'])

    def _update_active_visual(self):

        for side in [self.LEFT, self.RIGHT]:

            if side == self.active_side:
                scale = 1.35
            else:
                scale = 1.0

            self.markers[side]['index_tip'].setScale(scale, scale, scale)
            self.markers[side]['thumb_tip'].setScale(scale, scale, scale)

    def update(self):

        if self.hand_mode:
            mouse_state = viz.mouse.getState()

            if mouse_state & viz.MOUSEBUTTON_LEFT:
                mouse_pos = viz.mouse.getPosition()

                state = self.state[self.active_side]
                state['screen'][0] = clamp(mouse_pos[0], 0.001, 0.999)
                state['screen'][1] = clamp(mouse_pos[1], 0.001, 0.999)

        self._refresh_all()

    def _refresh_all(self):

        self._update_hand_joints(self.LEFT)
        self._update_hand_joints(self.RIGHT)
        self._update_markers(self.LEFT)
        self._update_markers(self.RIGHT)
        self._update_active_visual()

    def set_active_hand(self, side):
        self.active_side = side
        print(('Active hand:', side.upper()))

    def adjust_depth(self, delta):
        if not self.hand_mode:
            return

        state = self.state[self.active_side]
        state['depth'] = clamp(state['depth'] + delta, MIN_DEPTH, MAX_DEPTH)

    def adjust_gap(self, delta):
        if not self.hand_mode:
            return

        state = self.state[self.active_side]
        state['gap'] = clamp(state['gap'] + delta, MIN_GAP, MAX_GAP)

    def toggle_hand_mode(self):

        self.hand_mode = not self.hand_mode

        if self.hand_mode:
            viz.mouse(viz.OFF)
            print('HAND MODE')
        else:
            viz.mouse(viz.ON)
            print('NAVIGATION MODE')

    def reset(self):

        self.state[self.LEFT] = {
            'screen': list(LEFT_START),
            'depth': DEFAULT_DEPTH,
            'gap': DEFAULT_GAP
        }

        self.state[self.RIGHT] = {
            'screen': list(RIGHT_START),
            'depth': DEFAULT_DEPTH,
            'gap': DEFAULT_GAP
        }

        self.active_side = self.LEFT
        self._refresh_all()

    def print_positions(self):

        print('')
        print(('LEFT INDEX ', self.left_hand.get_index_tip()))
        print(('LEFT THUMB ', self.left_hand.get_thumb_tip()))
        print(('RIGHT INDEX', self.right_hand.get_index_tip()))
        print(('RIGHT THUMB', self.right_hand.get_thumb_tip()))
        print('')


# ============================================================
# QUEST 3 HANDS / CONTROLLER FALLBACK
# ============================================================

class Quest3TrackedHand(object):
    """
    Interfejs zgodny z SimulatedHand.

    Priorytet:
      1. optyczny hand tracking Quest 3 przez XR_EXT_hand_tracking,
      2. kontroler Touch jako automatyczny fallback.

    W trybie kontrolera dwa wirtualne palce sa rozmieszczone po obu
    stronach uchwytu. Dzięki temu portal nadal ma cztery narożniki.
    """

    def __init__(self, side, hand_sensor, controller_sensor, head_sensor):
        self.side = side
        self.hand_sensor = hand_sensor
        self.controller_sensor = controller_sensor
        self.head_sensor = head_sensor
        self._using_optical = False

    def is_optical_active(self):
        if self.hand_sensor is None:
            return False

        try:
            return bool(self.hand_sensor.isHandActive())
        except Exception:
            return False

    def is_controller_active(self):
        if self.controller_sensor is None:
            return False

        try:
            return bool(self.controller_sensor.isPoseActive())
        except Exception:
            return False

    def _joint_world(self, joint):
        # Dokumentacja OpenXR/Vizard podaje jointy wzgledem nadgarstka.
        wrist_position = list(self.hand_sensor.getPosition())
        wrist_quat = list(self.hand_sensor.getQuat())
        joint_local = list(self.hand_sensor.getPosition(joint))
        joint_rotated = quat_rotate_vector(wrist_quat, joint_local)
        return vec_add(wrist_position, joint_rotated)

    def _controller_finger(self, sign):
        center = list(self.controller_sensor.getPosition())
        quat = list(self.controller_sensor.getQuat())

        local_offset = [
            0.0,
            sign * CONTROLLER_FAKE_FINGER_GAP * 0.5,
            -0.025
        ]

        return vec_add(center, quat_rotate_vector(quat, local_offset))

    def _safe_fallback(self, sign):
        # Ostatnia rezerwa: punkty przed glowa, aby skrypt nie przerwal pracy
        # przy chwilowej utracie trackingu.
        head = list(self.head_sensor.getPosition())
        x = -0.22 if self.side == 'left' else 0.22
        return [
            head[0] + x,
            head[1] + sign * 0.04 - 0.18,
            head[2] + 0.55
        ]

    def get_index_tip(self):
        self._using_optical = self.is_optical_active()

        if self._using_optical:
            return self._joint_world(self.hand_sensor.JOINT_INDEX_TIP)

        if self.is_controller_active():
            return self._controller_finger(1.0)

        return self._safe_fallback(1.0)

    def get_thumb_tip(self):
        self._using_optical = self.is_optical_active()

        if self._using_optical:
            return self._joint_world(self.hand_sensor.JOINT_THUMB_TIP)

        if self.is_controller_active():
            return self._controller_finger(-1.0)

        return self._safe_fallback(-1.0)

    def get_depth(self):
        center = vec_mul(
            vec_add(self.get_index_tip(), self.get_thumb_tip()),
            0.5
        )
        return vec_distance(center, self.head_sensor.getPosition())


class Quest3InputRig(object):

    def __init__(self, client):
        self.client = client
        self.portal = None
        self.height = CONTROLLER_PORTAL_HEIGHT
        self.width_scale = CONTROLLER_PORTAL_WIDTH_SCALE
        self.source = None
        self.valid = False
        self._latches = {}
        self._input_error_reported = False
        # Only default aim sensors support getInputState; grip poses are
        # used separately for geometry.
        self.inputs = [client.getLeftHand(), client.getRightHand()]
        self._snapshot = None
        self.hand_tracker = client.getHandTracker()

        left_optical = None
        right_optical = None

        if self.hand_tracker is not None:
            left_optical = self.hand_tracker.getLeftHand()
            right_optical = self.hand_tracker.getRightHand()

        # Grip pose daje stabilniejsze położenie kontrolera niz promien aim.
        left_controller = client.getLeftHandGrip()
        right_controller = client.getRightHandGrip()
        head = client.getHead()

        self.left_hand = Quest3TrackedHand(
            'left', left_optical, left_controller, head
        )
        self.right_hand = Quest3TrackedHand(
            'right', right_optical, right_controller, head
        )

        self.markers = []
        self.hand_models = []
        self._last_mode = None

        if SHOW_XR_JOINT_MARKERS:
            self._create_visuals(left_optical, right_optical)
            vizact.ontimer(0, self._update_markers)

        vizact.ontimer(0.5, self._report_mode_change)

        print('')
        print('=======================================')
        print('QUEST 3 INPUT RIG 0.9')
        print('=======================================')
        print(('XR_EXT_hand_tracking:', self.hand_tracker is not None))
        print(('Runtime exposes XR_EXT_hand_tracking:',
               client.isExtensionSupported('XR_EXT_hand_tracking')))
        if self.hand_tracker is None:
            print('Hands unavailable: check Link Settings > Beta > Developer Runtime Features,')
            print('enable hand tracking in headset, then restart Link and this script.')
        print('Right stick Y: height; left stick X: width')
        print('Right trigger: next; left trigger: previous; A: portal; B: boost; X: size reset')
        print('Optical hands: thumb + middle finger pinch, right/left = next/previous')
        print('Priorytet: HAND TRACKING -> TOUCH CONTROLLERS')
        print('Filtry nadal: F/G, boost: B, portal: V, flip: Y')
        print('=======================================')
        print('')

    def _create_marker(self, color):
        marker = vizshape.addSphere(radius=0.010)
        marker.color(color)
        marker.disable(viz.LIGHTING)
        marker.setRenderLimit(viz.RENDER_LIMIT_EXCLUDE_RENDER_NODE)
        self.markers.append(marker)
        return marker

    def _create_visuals(self, left_optical, right_optical):
        self.left_index_marker = self._create_marker([1.0, 0.18, 0.18])
        self.left_thumb_marker = self._create_marker([1.0, 0.55, 0.20])
        self.right_index_marker = self._create_marker([0.15, 0.40, 1.0])
        self.right_thumb_marker = self._create_marker([0.20, 0.90, 1.0])

        if left_optical is not None:
            try:
                model = openxr.HandTrackerJointModel(left_optical)
                model.setRenderLimit(viz.RENDER_LIMIT_EXCLUDE_RENDER_NODE)
                self.hand_models.append(model)
            except Exception as error:
                print(('Left hand joint model:', error))

        if right_optical is not None:
            try:
                model = openxr.HandTrackerJointModel(right_optical)
                model.setRenderLimit(viz.RENDER_LIMIT_EXCLUDE_RENDER_NODE)
                self.hand_models.append(model)
            except Exception as error:
                print(('Right hand joint model:', error))

    def _update_markers(self):
        for marker in self.markers:
            marker.visible(self.valid)
        if not self.valid:
            return
        if self._snapshot is not None:
            tl, tr, br, bl = self._snapshot
            self.left_index_marker.setPosition(tl)
            self.left_thumb_marker.setPosition(bl)
            self.right_index_marker.setPosition(tr)
            self.right_thumb_marker.setPosition(br)

    def _report_mode_change(self):
        mode = self.source or 'WAITING FOR TRACKING / SESSION FOCUS'

        if mode != self._last_mode:
            print(('Quest input mode:', mode))
            self._last_mode = mode

    def attach_portal(self, portal):
        self.portal = portal
        portal.input_rig = self

    @staticmethod
    def axis(value):
        value = clamp(float(value), -1.0, 1.0)
        if abs(value) <= STICK_DEADZONE:
            return 0.0
        return math.copysign((abs(value)-STICK_DEADZONE)/(1.0-STICK_DEADZONE), value)

    def press(self, name, value, callback):
        # First sample after focus/source change primes the latch. Holding
        # a trigger through a tracking outage never causes an extra click.
        value = float(value)
        if name not in self._latches:
            self._latches[name] = value > 0.30
        elif self._latches[name]:
            if value < 0.30:
                self._latches[name] = False
        elif value > 0.75:
            self._latches[name] = True
            callback()

    def reset_size(self):
        self.height = CONTROLLER_PORTAL_HEIGHT
        self.width_scale = CONTROLLER_PORTAL_WIDTH_SCALE
        print('Portal size reset')

    def _controller_inputs(self, dt):
        left, right = self.inputs
        try:
            ls = left.getInputState(openxr.CONTROLLER_THUMBSTICK_VALUE)
            rs = right.getInputState(openxr.CONTROLLER_THUMBSTICK_VALUE)
            self.height = clamp(self.height + self.axis(rs[1])*0.60*dt, 0.08, 1.50)
            self.width_scale = clamp(self.width_scale + self.axis(ls[0])*1.2*dt, 0.35, 3.0)
            bindings = [
                ('next', right, openxr.CONTROLLER_TRIGGER_VALUE, self.portal.next_style),
                ('prev', left, openxr.CONTROLLER_TRIGGER_VALUE, self.portal.previous_style),
                ('toggle', right, openxr.CONTROLLER_A_BUTTON, self.portal.toggle),
                ('boost', right, openxr.CONTROLLER_B_BUTTON, self.portal.toggle_boost),
                ('reset', left, openxr.CONTROLLER_X_BUTTON, self.reset_size),
            ]
            for name, sensor, control, callback in bindings:
                self.press(name, sensor.getInputState(control), callback)
        except Exception as error:
            if not self._input_error_reported:
                print('Controller input error (keyboard F/G/B/V still available):', error)
                self._input_error_reported = True

    def sample(self, dt):
        focused = self.client.getSessionState() == openxr.SESSION_STATE_FOCUSED
        optical = self.left_hand.is_optical_active() and self.right_hand.is_optical_active()
        controllers = self.left_hand.is_controller_active() and self.right_hand.is_controller_active()
        source = None
        if focused:
            if INPUT_MODE != 'CONTROLLERS' and optical:
                source = 'HAND TRACKING'
            elif INPUT_MODE != 'HANDS' and controllers:
                source = 'TOUCH CONTROLLERS'
        if source != self.source:
            self._latches.clear()
            self.portal.current_points = None
            self.portal.previous_targets = None
            self.portal.previous_depths = None
            self.portal.velocities = [[0,0,0] for _ in range(4)]
            self.portal.motion_energy = self.portal.depth_energy = 0.0
            self.portal.history.clear()
        self.source = source
        self.valid = source is not None
        if not self.valid:
            self._snapshot = None
            return None
        if source == 'HAND TRACKING':
            lh, rh = self.left_hand, self.right_hand
            points = [lh._joint_world(lh.hand_sensor.JOINT_INDEX_TIP),
                      rh._joint_world(rh.hand_sensor.JOINT_INDEX_TIP),
                      rh._joint_world(rh.hand_sensor.JOINT_THUMB_TIP),
                      lh._joint_world(lh.hand_sensor.JOINT_THUMB_TIP)]
            for name, hand, thumb, callback in [
                ('prev', lh, points[3], self.portal.previous_style),
                ('next', rh, points[2], self.portal.next_style)]:
                middle = hand._joint_world(hand.hand_sensor.JOINT_MIDDLE_TIP)
                distance = vec_distance(middle, thumb)
                self.press(name, clamp((0.055-distance)/0.04,0.0,1.0), callback)
        else:
            self._controller_inputs(min(max(dt,0.0),0.05))
            left = list(self.left_hand.controller_sensor.getPosition())
            right = list(self.right_hand.controller_sensor.getPosition())
            center = vec_mul(vec_add(left,right),0.5)
            half = vec_mul(vec_sub(right,left),self.width_scale*0.5)
            # Stabilize the height axis with the head's up direction,
            # orthogonalized to the controller baseline: no twisted quad.
            length = vec_length(half)
            if length < 0.015:
                self.valid = False
                return None
            side = vec_mul(half,1.0/length)
            up = quat_rotate_vector(xr_head.getQuat(),[0,1,0])
            up = vec_sub(up,vec_mul(side,vec_dot(up,side)))
            if vec_length(up) < 0.05:
                self.valid = False
                return None
            up = vec_mul(up,self.height*0.5/vec_length(up))
            l = vec_sub(center,half)
            r = vec_add(center,half)
            points = [vec_add(l,up),vec_add(r,up),vec_sub(r,up),vec_sub(l,up)]
        self._snapshot = points
        return points


# ============================================================
# PERCEPTUAL PORTAL FX
# ============================================================

class PerceptualPortalFX(object):

    LENS = 0
    LIQUID = 1
    CHROMA = 2
    PIXEL = 3
    XRAY = 4
    VOID = 5
    MONO = 6
    SOLAR = 7
    CRT = 8
    VHS = 9
    COMIC = 10
    AHA_SKETCH = 11
    WATERCOLOR = 12
    IMPRESSION = 13
    POP_ART = 14
    HALLUCINATION_SOFT = 15
    HALLUCINATION_ORGANIC = 16
    HALLUCINATION_GEOMETRIC = 17
    CLEAR_STEREO_TEST = 18

    STYLE_NAMES = [
        'LENS',
        'LIQUID',
        'CHROMA',
        'PIXEL',
        'XRAY',
        'VOID',
        'MONO',
        'SOLAR',
        'CRT',
        'VHS',
        'COMIC',
        'AHA_SKETCH',
        'WATERCOLOR',
        'IMPRESSION',
        'POP_ART',
        'HALLUCINATION_SOFT',
        'HALLUCINATION_ORGANIC',
        'HALLUCINATION_GEOMETRIC',
        'CLEAR_STEREO_TEST'
    ]

    VERTEX_SHADER = """
    uniform vec3 portalWorldCenter;
    varying vec4 captureClip;
    varying vec4 centerClip;
    varying float eyeAspect;

    void main()
    {
        // The quad vertices are world coordinates with an identity transform.
        // These matrices belong to the eye currently rendering this surface.
        gl_Position = gl_ModelViewProjectionMatrix * gl_Vertex;
        captureClip = gl_Position;
        centerClip = gl_ModelViewProjectionMatrix * vec4(portalWorldCenter, 1.0);
        eyeAspect = abs(gl_ProjectionMatrix[1][1] / gl_ProjectionMatrix[0][0]);
    }
    """

    FRAGMENT_SHADER = """
    uniform sampler2D sceneTex;

    uniform float effectStrength;
    uniform float motionEnergy;
    uniform float depthEnergy;
    uniform float depthDirection;
    uniform float portalAlpha;
    varying vec4 captureClip;
    varying vec4 centerClip;
    varying float eyeAspect;
    uniform int effectMode;
    uniform int flipY;

    uniform float osg_FrameTime;
    uniform vec2 captureSize;

    vec2 fixUV(vec2 uv)
    {
        if(flipY == 1)
            uv.y = 1.0 - uv.y;

        return clamp(uv, vec2(0.001), vec2(0.999));
    }

    vec3 sampleScene(vec2 uv)
    {
        return texture2D(sceneTex, fixUV(uv)).rgb;
    }

    float luminance(vec3 c)
    {
        return dot(c, vec3(0.299,0.587,0.114));
    }

    float hash(vec2 p)
    {
        return fract(sin(dot(p, vec2(127.1,311.7))) * 43758.5453123);
    }

    float noise(vec2 p)
    {
        vec2 i = floor(p);
        vec2 f = fract(p);

        float a = hash(i);
        float b = hash(i + vec2(1.0,0.0));
        float c = hash(i + vec2(0.0,1.0));
        float d = hash(i + vec2(1.0,1.0));

        vec2 u = f*f*(3.0-2.0*f);

        return mix(a,b,u.x) + (c-a)*u.y*(1.0-u.x) + (d-b)*u.x*u.y;
    }

    vec3 posterize(vec3 c, float levels)
    {
        return floor(c * levels) / levels;
    }

    void main()
    {
        vec2 screenSize = captureSize;
        // Projective sampling remains correct with asymmetric eye frusta,
        // different mirror sizes, and non-zero eye viewport origins.
        vec2 uv = (captureClip.xy / captureClip.w) * 0.5 + 0.5;
        vec2 pixelCoord = uv * screenSize;
        vec2 portalCenter = (centerClip.xy / centerClip.w) * 0.5 + 0.5;
        float aspect = eyeAspect;

        // Bypass ALL warping, motion flashes and artistic effects.
        if(effectMode == 18)
        {
            gl_FragColor = vec4(sampleScene(uv), portalAlpha);
            return;
        }

        vec2 p = uv - portalCenter;
        p.x *= aspect;

        float radius = length(p);

        vec2 radialDir = normalize(p + vec2(0.00001));
        radialDir.x /= aspect;

        float strength = effectStrength;

        // wspólna fala od ruchu w Z
        float depthWave = sin(radius * 95.0 - osg_FrameTime * 13.0);
        uv += radialDir * depthWave * depthEnergy * depthDirection * 0.018;

        vec3 color = sampleScene(uv);

        // ====================================================
        // 0 - LENS
        // ====================================================
        if(effectMode == 0)
        {
            float breathing = sin(osg_FrameTime * 2.2) * 0.025;
            float zoom = 1.0 - 0.17 * strength - breathing;

            vec2 q = p;
            q *= zoom;

            float barrel = 1.0 - radius * radius * 0.95 * strength;
            q *= barrel;

            q.x /= aspect;
            vec2 warpedUV = portalCenter + q;

            color = sampleScene(warpedUV);
            color *= 1.0 + 0.14 * strength;
        }

        // ====================================================
        // 1 - LIQUID
        // ====================================================
        else if(effectMode == 1)
        {
            vec2 q = uv;

            float wave1 = sin(uv.y * 42.0 + osg_FrameTime * 4.1);
            float wave2 = sin(uv.x * 31.0 - osg_FrameTime * 3.3);
            float wave3 = sin((uv.x + uv.y) * 55.0 + osg_FrameTime * 2.0);

            q.x += (wave1 + 0.45 * wave3) * 0.010 * strength;
            q.y += (wave2 + 0.35 * wave3) * 0.010 * strength;

            q += radialDir * sin(radius * 70.0 - osg_FrameTime * 6.0) * 0.008 * strength;

            color = sampleScene(q);
            color = pow(color, vec3(0.88));
        }

        // ====================================================
        // 2 - CHROMA
        // ====================================================
        else if(effectMode == 2)
        {
            vec2 dir = radialDir * (0.010 + motionEnergy * 0.014 + depthEnergy * 0.018) * strength;

            vec3 cr = sampleScene(uv + dir);
            vec3 cg = sampleScene(uv);
            vec3 cb = sampleScene(uv - dir);

            color = vec3(cr.r, cg.g, cb.b);
            color = (color - 0.5) * (1.20 + 0.22 * strength) + 0.5;
        }

        // ====================================================
        // 3 - PIXEL
        // ====================================================
        else if(effectMode == 3)
        {
            float px = mix(120.0, 24.0, clamp(strength / 2.2, 0.0, 1.0));
            vec2 blocks = vec2(px, px / aspect);
            vec2 q = (floor(uv * blocks) + 0.5) / blocks;

            color = sampleScene(q);

            float levels = mix(7.0, 3.0, clamp(strength / 2.2, 0.0, 1.0));
            color = posterize(color, levels);
        }

        // ====================================================
        // 4 - XRAY
        // ====================================================
        else if(effectMode == 4)
        {
            vec2 dx = vec2(2.0 / screenSize.x, 0.0);
            vec2 dy = vec2(0.0, 2.0 / screenSize.y);

            vec3 c = sampleScene(uv);
            vec3 cx1 = sampleScene(uv + dx * 2.0);
            vec3 cx2 = sampleScene(uv - dx * 2.0);
            vec3 cy1 = sampleScene(uv + dy * 2.0);
            vec3 cy2 = sampleScene(uv - dy * 2.0);

            float edge = length(cx1 - cx2) + length(cy1 - cy2);
            float lum = luminance(c);
            float xray = 1.0 - lum;

            color = vec3(0.04,0.18,0.22) + vec3(0.10,0.90,1.00) * xray * 0.75;
            color += vec3(0.85,1.00,1.00) * edge * (1.4 + strength);
        }

        // ====================================================
        // 5 - VOID
        // ====================================================
        else if(effectMode == 5)
        {
            float angle = (0.65 * strength * exp(-radius * 3.8)) + sin(osg_FrameTime * 1.8) * 0.08;
            float cs = cos(angle);
            float sn = sin(angle);

            vec2 q;
            q.x = p.x * cs - p.y * sn;
            q.y = p.x * sn + p.y * cs;

            q *= 1.0 - 0.10 * strength;
            q.x /= aspect;

            vec2 warpedUV = portalCenter + q;

            vec3 original = sampleScene(warpedUV);
            vec3 inverted = 1.0 - original;

            float pulse = 0.5 + 0.5 * sin(osg_FrameTime * 3.4 + radius * 25.0);

            color = mix(original, inverted, 0.58 + pulse * 0.30);
            color = abs(color * 2.0 - 1.0);
            color = (color - 0.5) * 1.45 + 0.5;
        }

        // ====================================================
        // 6 - MONO
        // ====================================================
        else if(effectMode == 6)
        {
            vec3 c = sampleScene(uv);
            float lum = luminance(c);

            // kontrast
            lum = (lum - 0.5) * (1.25 + 0.35 * strength) + 0.5;

            // lekka winieta
            float vignette = 1.0 - smoothstep(0.18, 0.95, radius);
            lum *= mix(0.82, 1.0, vignette);

            // ziarno
            float grain = noise(pixelCoord.xy * 0.75 + osg_FrameTime * 30.0) - 0.5;
            lum += grain * (0.10 + 0.10 * strength);

            color = vec3(lum);
        }

        // ====================================================
        // 7 - SOLAR
        // ====================================================
        else if(effectMode == 7)
        {
            vec3 base = sampleScene(uv);

            vec3 solar;
            solar.r = base.r < 0.5 ? base.r : 1.0 - base.r;
            solar.g = base.g < 0.5 ? base.g : 1.0 - base.g;
            solar.b = base.b < 0.5 ? base.b : 1.0 - base.b;

            solar = abs(solar * 2.0 - 1.0);

            float lum = luminance(base);
            float edge = abs(dFdx(lum)) + abs(dFdy(lum));

            color = mix(base, solar, 0.80 + 0.15 * sin(osg_FrameTime * 2.5));
            color += edge * vec3(0.5, 0.35, 0.0) * (1.4 + strength);
            color = posterize(color, 5.0);
        }

        // ====================================================
        // 8 - CRT
        // ====================================================
        else if(effectMode == 8)
        {
            vec2 q = uv - portalCenter;
            q.x *= aspect;

            float warp = 1.0 + radius * radius * (0.18 + 0.12 * strength);
            q *= warp;
            q.x /= aspect;
            q += portalCenter;

            vec3 c = sampleScene(q);

            // scanlines
            float scan = 0.92 + 0.08 * sin(pixelCoord.y * 1.15);

            // pionowe maski subpikseli
            float sub = mod(pixelCoord.x, 3.0);
            vec3 mask = vec3(0.95);

            if(sub < 1.0)
                mask = vec3(1.0, 0.92, 0.92);
            else if(sub < 2.0)
                mask = vec3(0.92, 1.0, 0.92);
            else
                mask = vec3(0.92, 0.92, 1.0);

            // lekkie RGB shift
            vec2 rgbShift = vec2(0.0025 + 0.002 * strength, 0.0);
            vec3 cr = sampleScene(q + rgbShift);
            vec3 cb = sampleScene(q - rgbShift);
            c = vec3(cr.r, c.g, cb.b);

            // flicker
            float flicker = 0.97 + 0.03 * sin(osg_FrameTime * 38.0);

            // vignette
            float vig = 1.0 - smoothstep(0.55, 1.05, radius);

            color = c * scan * mask * flicker;
            color *= mix(0.65, 1.0, vig);
            color = (color - 0.5) * 1.18 + 0.5;
        }

        // ====================================================
        // 9 - VHS
        // ====================================================
        else if(effectMode == 9)
        {
            vec2 q = uv;

            float line = floor(uv.y * 260.0);
            float jitter = (noise(vec2(line * 0.1, osg_FrameTime * 6.0)) - 0.5) * (0.025 + 0.03 * strength);

            q.x += jitter;

            // tracking band
            float band = smoothstep(0.0, 0.03, abs(fract(uv.y * 4.0 - osg_FrameTime * 0.7) - 0.5));
            q.x += (band - 0.5) * 0.02 * strength;

            vec2 shift = vec2(0.004 + 0.004 * strength, 0.0);

            vec3 cr = sampleScene(q + shift);
            vec3 cg = sampleScene(q);
            vec3 cb = sampleScene(q - shift);

            color = vec3(cr.r, cg.g, cb.b);

            // szum taśmy
            float tapeNoise = noise(vec2(uv.x * 220.0, uv.y * 320.0 + osg_FrameTime * 22.0));
            color += (tapeNoise - 0.5) * 0.18;

            // poziome zakłócenie
            float tear = step(0.985, noise(vec2(osg_FrameTime * 3.5, floor(uv.y * 80.0))));
            color += tear * vec3(0.20, 0.20, 0.20);

            // odbarwienie
            float lum = luminance(color);
            color = mix(vec3(lum), color, 0.72);

            // scanlines
            color *= 0.94 + 0.06 * sin(pixelCoord.y * 1.3 + osg_FrameTime * 15.0);

            // tracking line
            float trackY = fract(osg_FrameTime * 0.22);
            float trackLine = 1.0 - smoothstep(0.0, 0.015, abs(uv.y - trackY));
            color += trackLine * vec3(0.20, 0.20, 0.20);
        }

        // ====================================================
        // 10 - COMIC: plaskie kolory + czarne kontury
        // ====================================================
        else if(effectMode == 10)
        {
            vec2 px = vec2(1.8 / screenSize.x, 1.8 / screenSize.y);
            vec3 c = sampleScene(uv);
            float l = luminance(c);
            float edge = abs(luminance(sampleScene(uv + vec2(px.x,0.0))) -
                             luminance(sampleScene(uv - vec2(px.x,0.0)))) +
                         abs(luminance(sampleScene(uv + vec2(0.0,px.y))) -
                             luminance(sampleScene(uv - vec2(0.0,px.y))));
            c = posterize(pow(c, vec3(0.82)), 5.0);
            c = (c - 0.5) * 1.35 + 0.5;
            color = mix(c, vec3(0.015), smoothstep(0.10, 0.28, edge));
            float dots = step(0.76, sin(pixelCoord.x * 0.42) * sin(pixelCoord.y * 0.42));
            color *= 1.0 - dots * 0.10 * (1.0 - l);
        }

        // ====================================================
        // 11 - AHA_SKETCH: animowany czarno-bialy rotoszkic
        // ====================================================
        else if(effectMode == 11)
        {
            float wobble = (noise(vec2(floor(uv.y * 180.0), floor(osg_FrameTime * 9.0))) - 0.5)
                           * 0.0028 * strength;
            vec2 q = uv + vec2(wobble, -wobble * 0.35);
            vec2 px = vec2(2.2 / screenSize.x, 2.2 / screenSize.y);
            float l = luminance(sampleScene(q));
            float gx = luminance(sampleScene(q + vec2(px.x,0.0))) -
                       luminance(sampleScene(q - vec2(px.x,0.0)));
            float gy = luminance(sampleScene(q + vec2(0.0,px.y))) -
                       luminance(sampleScene(q - vec2(0.0,px.y)));
            float edge = length(vec2(gx,gy));
            float paper = 0.94 + (noise(pixelCoord.xy * 0.16) - 0.5) * 0.12;
            float hatch1 = smoothstep(0.72, 0.92, sin((pixelCoord.x + pixelCoord.y) * 0.31));
            float hatch2 = smoothstep(0.76, 0.94, sin((pixelCoord.x - pixelCoord.y) * 0.23));
            float shade = (1.0-l) * (0.16*hatch1 + 0.10*hatch2);
            float ink = smoothstep(0.055, 0.22, edge);
            color = vec3(clamp(paper - shade - ink * 0.95, 0.0, 1.0));
        }

        // ====================================================
        // 12 - WATERCOLOR: miekkie plamy + papier
        // ====================================================
        else if(effectMode == 12)
        {
            vec2 px = vec2(3.5 / screenSize.x, 3.5 / screenSize.y);
            float drift = (noise(uv * 18.0 + osg_FrameTime * 0.12) - 0.5) * 0.004;
            vec2 q = uv + vec2(drift, -drift);
            vec3 c = sampleScene(q) * 0.40;
            c += sampleScene(q + vec2(px.x,0.0)) * 0.15;
            c += sampleScene(q - vec2(px.x,0.0)) * 0.15;
            c += sampleScene(q + vec2(0.0,px.y)) * 0.15;
            c += sampleScene(q - vec2(0.0,px.y)) * 0.15;
            c = posterize(pow(c, vec3(0.82)), 9.0);
            float paper = (noise(pixelCoord.xy * 0.11) - 0.5) * 0.09;
            color = mix(vec3(0.96,0.94,0.88), c, 0.83) + paper;
        }

        // ====================================================
        // 13 - IMPRESSION: ruchome plamy i cieple swiatlo
        // ====================================================
        else if(effectMode == 13)
        {
            vec2 cells = vec2(125.0, 75.0);
            vec2 cell = (floor(uv * cells) + 0.5) / cells;
            float n = noise(floor(uv*cells) + floor(osg_FrameTime*2.0));
            vec2 stroke = vec2(cos(n*6.283), sin(n*6.283)) * 0.006 * strength;
            vec3 a = sampleScene(cell + stroke);
            vec3 b = sampleScene(cell - stroke * 0.7);
            color = posterize(mix(a,b,0.42), 11.0);
            color.r *= 1.10;
            color.b *= 0.92;
            color = pow(color, vec3(0.86));
        }

        // ====================================================
        // 14 - POP_ART: agresywna paleta + raster
        // ====================================================
        else if(effectMode == 14)
        {
            float l = luminance(sampleScene(uv));
            if(l < 0.22) color = vec3(0.03,0.02,0.12);
            else if(l < 0.45) color = vec3(0.95,0.08,0.35);
            else if(l < 0.68) color = vec3(1.00,0.72,0.02);
            else color = vec3(0.08,0.88,0.95);
            float dotMask = smoothstep(0.15,0.75,
                sin(pixelCoord.x*0.46)*sin(pixelCoord.y*0.46));
            color *= mix(0.73,1.0,dotMask);
        }

        // ====================================================
        // 15 - HALLUCINATION_SOFT: oddychanie i echo kolorow
        // ====================================================
        else if(effectMode == 15)
        {
            float breath = sin(osg_FrameTime*1.25 + radius*10.0);
            vec2 q = portalCenter + (uv-portalCenter) * (1.0 + breath*0.035*strength);
            q += vec2(sin(uv.y*24.0+osg_FrameTime*1.3),
                      cos(uv.x*20.0-osg_FrameTime*1.1)) * 0.006*strength;
            vec2 echo = radialDir * (0.006 + 0.005*breath) * strength;
            vec3 c0 = sampleScene(q);
            vec3 c1 = sampleScene(q + echo);
            vec3 c2 = sampleScene(q - echo);
            color = vec3(c1.r, c0.g, c2.b);
            color = mix(color, 1.0-color, 0.10 + 0.08*sin(osg_FrameTime*0.7));
        }

        // ====================================================
        // 16 - HALLUCINATION_ORGANIC: falujace zywe powierzchnie
        // ====================================================
        else if(effectMode == 16)
        {
            float n1 = noise(uv*7.0 + vec2(osg_FrameTime*0.18,-osg_FrameTime*0.13));
            float n2 = noise(uv*19.0 + vec2(-osg_FrameTime*0.25,osg_FrameTime*0.21));
            vec2 q = uv + vec2(sin((uv.y+n1)*31.0+osg_FrameTime),
                                cos((uv.x+n2)*27.0-osg_FrameTime*0.8))
                                * (0.010 + 0.012*n1) * strength;
            vec3 c = sampleScene(q);
            float veins = smoothstep(0.43,0.50,abs(n1-n2));
            vec3 tint = vec3(0.70+0.30*sin(osg_FrameTime+n1*5.0),
                             0.55+0.35*sin(osg_FrameTime*0.7+n2*7.0+2.0),
                             0.75+0.25*sin(osg_FrameTime*0.9+n1*8.0+4.0));
            color = mix(c, c*tint*1.35, 0.48);
            color += veins * vec3(0.10,0.03,0.14);
        }

        // ====================================================
        // 17 - HALLUCINATION_GEOMETRIC: kalejdoskop lokalny
        // ====================================================
        else if(effectMode == 17)
        {
            vec2 k = uv - portalCenter;
            k.x *= aspect;
            float r = length(k);
            float a = atan(k.y,k.x) + osg_FrameTime*0.16;
            float sectors = 8.0;
            a = mod(a, 6.283185/sectors);
            a = abs(a - 3.141592/sectors);
            r *= 1.0 + 0.07*sin(osg_FrameTime*1.4+r*32.0);
            vec2 q = vec2(cos(a),sin(a))*r;
            q.x /= aspect;
            q += portalCenter;
            vec3 c = sampleScene(q);
            float rings = 0.90 + 0.10*sin(r*85.0-osg_FrameTime*2.1);
            color = posterize(c*rings, 8.0);
            color = color.brg * vec3(1.18,1.05,1.22);
        }

        // wspólne podbicie
        float flash = motionEnergy * 0.08 + depthEnergy * 0.16;
        color += flash;

        color = clamp(color, 0.0, 1.0);
        gl_FragColor = vec4(color, portalAlpha);
    }
    """

    def __init__(self, left_hand, right_hand):

        self.left_hand = left_hand
        self.right_hand = right_hand

        self.enabled = True
        self.style = self.CLEAR_STEREO_TEST if PORTAL_START_CLEAR else self.LENS
        self.boost = False
        self.flip_y = DEFAULT_FLIP_CAPTURE_Y

        self.current_points = None
        self.velocities = [[0,0,0],[0,0,0],[0,0,0],[0,0,0]]

        self.previous_targets = None
        self.motion_energy = 0.0

        self.previous_depths = None
        self.depth_energy = 0.0
        self.depth_direction = 1.0

        # ----------------------------------------------------
        # render texture
        # ----------------------------------------------------

        self.scene_textures = []
        self.render_nodes = []
        self.surfaces = []
        eyes = [viz.LEFT_EYE, viz.RIGHT_EYE] if xr_ready else [viz.BOTH_EYE]
        for eye in eyes:
            texture = viz.addRenderTexture()
            capture = viz.addRenderNode()
            capture.setInheritView(True)
            capture.setSize(PORTAL_CAPTURE_SIZE, PORTAL_CAPTURE_SIZE)
            capture.setRenderTexture(texture)
            capture.renderToEye(eye)
            # Never reuse the first eye/mirror capture for another main pass.
            capture.setRenderLimit(viz.RENDER_LIMIT_NONE)

            surface = self._create_surface()
            surface.renderToEye(eye)
            surface.texture(texture)
            surface.disable(viz.LIGHTING)
            surface.disable(viz.CULL_FACE)
            surface.disable(viz.DEPTH_WRITE)
            surface.enable(viz.BLEND)
            surface.setRenderLimit(viz.RENDER_LIMIT_EXCLUDE_RENDER_NODE)
            self.scene_textures.append(texture)
            self.render_nodes.append(capture)
            self.surfaces.append(surface)

        # ----------------------------------------------------
        # shader
        # ----------------------------------------------------

        self.shader = viz.addShader(vert=self.VERTEX_SHADER, frag=self.FRAGMENT_SHADER)
        for surface in self.surfaces:
            surface.apply(self.shader)

        self.u_scene = viz.addUniformInt('sceneTex', 0)
        self.u_strength = viz.addUniformFloat('effectStrength', BASE_EFFECT_STRENGTH)
        self.u_motion = viz.addUniformFloat('motionEnergy', 0.0)
        self.u_depth = viz.addUniformFloat('depthEnergy', 0.0)
        self.u_depth_direction = viz.addUniformFloat('depthDirection', 1.0)
        self.u_center = viz.addUniformFloat('portalWorldCenter', [0.0, 0.0, 0.0])
        self.u_capture_size = viz.addUniformFloat(
            'captureSize', [float(PORTAL_CAPTURE_SIZE), float(PORTAL_CAPTURE_SIZE)])
        self.u_alpha = viz.addUniformFloat('portalAlpha', 1.0)
        self.u_mode = viz.addUniformInt('effectMode', self.style)
        self.u_flip_y = viz.addUniformInt('flipY', self.flip_y)

        for uniform in [
            self.u_scene,
            self.u_strength,
            self.u_motion,
            self.u_depth,
            self.u_depth_direction,
            self.u_center,
            self.u_capture_size,
            self.u_alpha,
            self.u_mode,
            self.u_flip_y
        ]:
            for surface in self.surfaces:
                surface.apply(uniform)

        # ----------------------------------------------------
        # visual extras
        # ----------------------------------------------------

        self.border = self._create_border(4.0)

        self.ripples = []
        for i in range(RIPPLE_COUNT):
            self.ripples.append(self._create_border(1.5))

        self.trails = []
        for i in range(TRAIL_COUNT):
            self.trails.append(self._create_border(1.0))

        self.history = deque(maxlen=TRAIL_HISTORY)
        self.frame_counter = 0

        vizact.onkeydown('f', self.next_style)
        vizact.onkeydown('g', self.previous_style)
        vizact.onkeydown('v', self.toggle)
        vizact.onkeydown('b', self.toggle_boost)
        vizact.onkeydown('y', self.toggle_flip_y)
        vizact.onkeydown('0', self.stereo_test)

        vizact.ontimer(0, self.update)

        self._apply_style()

        print('')
        print('=======================================')
        print('ART + PSEUDO-HALLUCINATION PORTAL 0.9 - PER-EYE CAPTURE')
        print('=======================================')
        print('F = next effect')
        print('G = previous effect')
        print('B = BOOST')
        print('V = portal on/off')
        print('Y = flip capture vertically')
        print('0 = CLEAR_STEREO_TEST (no distortion)')
        print(('Portal capture targets:', len(self.scene_textures)))
        print('')
        for name in self.STYLE_NAMES:
            print(name)
        print('=======================================')
        print('')

    def _create_surface(self):

        viz.startLayer(viz.QUADS)
        for i in range(4):
            viz.vertex([0, 0, 0])
        node = viz.endLayer()
        node.dynamic()
        return node

    def _create_border(self, width):

        viz.startLayer(viz.LINE_LOOP)
        viz.lineWidth(width)
        for i in range(4):
            viz.vertex([0, 0, 0])
        node = viz.endLayer()
        node.dynamic()
        node.disable(viz.DEPTH_WRITE)
        node.setRenderLimit(viz.RENDER_LIMIT_EXCLUDE_RENDER_NODE)
        return node

    def _get_targets(self):
        return [
            self.left_hand.get_index_tip(),
            self.right_hand.get_index_tip(),
            self.right_hand.get_thumb_tip(),
            self.left_hand.get_thumb_tip()
        ]

    def _spring_update(self, targets, dt):

        if self.current_points is None:
            self.current_points = [list(p) for p in targets]
            return

        dt = min(dt, 0.035)

        for i in range(4):

            current = self.current_points[i]
            velocity = self.velocities[i]
            target = targets[i]

            displacement = vec_sub(target, current)

            acceleration = vec_sub(
                vec_mul(displacement, PORTAL_SPRING),
                vec_mul(velocity, PORTAL_DAMPING)
            )

            velocity = vec_add(
                velocity,
                vec_mul(acceleration, dt)
            )

            current = vec_add(
                current,
                vec_mul(velocity, dt)
            )

            self.velocities[i] = velocity
            self.current_points[i] = current

    def _update_motion(self, targets, dt):

        if self.previous_targets is None:
            self.previous_targets = [list(p) for p in targets]
            return

        total_speed = 0.0

        for i in range(4):
            total_speed += vec_distance(targets[i], self.previous_targets[i]) / max(dt, 0.0001)

        average_speed = total_speed / 4.0
        raw = clamp(average_speed / MOTION_SPEED_FOR_MAX, 0.0, 1.0)

        self.motion_energy += (raw - self.motion_energy) * MOTION_SMOOTH
        self.previous_targets = [list(p) for p in targets]

    def _update_depth(self, dt):

        depths = [
            self.left_hand.get_depth(),
            self.right_hand.get_depth()
        ]

        if self.previous_depths is None:
            self.previous_depths = depths
            return

        dl = depths[0] - self.previous_depths[0]
        dr = depths[1] - self.previous_depths[1]

        avg_delta = (dl + dr) * 0.5
        absolute = (abs(dl) + abs(dr)) * 0.5
        speed = absolute / max(dt, 0.0001)

        target_energy = clamp(speed / DEPTH_SPEED_FOR_MAX, 0.0, 1.0)

        if target_energy > self.depth_energy:
            self.depth_energy += (target_energy - self.depth_energy) * DEPTH_ATTACK
        else:
            self.depth_energy *= max(0.0, 1.0 - DEPTH_DECAY * dt)

        if abs(avg_delta) > 0.00001:
            if avg_delta > 0:
                self.depth_direction = 1.0
            else:
                self.depth_direction = -1.0

        self.previous_depths = depths

    def _activation(self, points):

        tl, tr, br, bl = points

        left_gap = vec_distance(tl, bl)
        right_gap = vec_distance(tr, br)

        width = (vec_distance(tl, tr) + vec_distance(bl, br)) * 0.5
        finger_open = min(left_gap, right_gap)

        open_factor = clamp(
            (finger_open - PORTAL_MIN_OPEN) / (PORTAL_FULL_OPEN - PORTAL_MIN_OPEN),
            0.0,
            1.0
        )

        width_factor = clamp(
            (width - PORTAL_MIN_WIDTH) / 0.15,
            0.0,
            1.0
        )

        return open_factor * width_factor

    def _update_quad(self, node, points):
        for i in range(4):
            node.setVertex(i, points[i], viz.ABS_GLOBAL)

    def _update_ripples(self, points, time_value):

        center = average_points(points)

        for i, ripple in enumerate(self.ripples):

            base_scale = 0.25 + i * 0.15
            pulse = 0.5 + 0.5 * math.sin(time_value * 4.0 - i * 0.9)

            scale = base_scale + pulse * (0.04 + self.depth_energy * 0.10)

            ripple_points = []
            for p in points:
                ripple_points.append(vec_lerp(center, p, scale))

            self._update_quad(ripple, ripple_points)

            ripple.alpha(
                clamp(
                    0.08 +
                    self.motion_energy * 0.18 +
                    self.depth_energy * 0.45,
                    0.0,
                    0.75
                )
            )

    def _update_trails(self, points):

        self.frame_counter += 1

        if self.frame_counter % TRAIL_SAMPLE_FRAMES == 0:
            self.history.append([list(p) for p in points])

        history = list(self.history)

        for i, trail in enumerate(self.trails):

            index = len(history) - 2 - i * 2

            if index >= 0:
                self._update_quad(trail, history[index])
                trail.visible(viz.ON)
                trail.alpha(
                    (self.motion_energy + self.depth_energy) * 0.20 / float(i + 1)
                )
            else:
                trail.visible(viz.OFF)

    def _apply_style(self):

        colors = [
            [0.60, 0.90, 1.00],  # LENS
            [0.10, 0.95, 1.00],  # LIQUID
            [1.00, 0.15, 0.80],  # CHROMA
            [1.00, 0.55, 0.05],  # PIXEL
            [0.15, 1.00, 0.90],  # XRAY
            [0.75, 0.10, 1.00],  # VOID
            [0.95, 0.95, 0.95],  # MONO
            [1.00, 0.72, 0.18],  # SOLAR
            [0.35, 1.00, 0.35],  # CRT
            [1.00, 0.25, 0.25],  # VHS
            [1.00, 0.65, 0.05],  # COMIC
            [0.92, 0.92, 0.88],  # AHA_SKETCH
            [0.35, 0.75, 1.00],  # WATERCOLOR
            [1.00, 0.55, 0.20],  # IMPRESSION
            [1.00, 0.05, 0.55],  # POP_ART
            [0.65, 0.35, 1.00],  # HALLUCINATION_SOFT
            [0.20, 1.00, 0.55],  # HALLUCINATION_ORGANIC
            [0.95, 0.25, 1.00],  # HALLUCINATION_GEOMETRIC
            [1.00, 1.00, 1.00],  # CLEAR_STEREO_TEST
        ]

        color = colors[self.style]

        self.border.color(color)

        for ripple in self.ripples:
            ripple.color(color)

        for trail in self.trails:
            trail.color(color)

        self.u_mode.set(self.style)

        print(('Effect:', self.STYLE_NAMES[self.style]))

    def stereo_test(self):
        self.style = self.CLEAR_STEREO_TEST
        self._apply_style()

    def next_style(self):

        self.style += 1

        if self.style >= len(self.STYLE_NAMES):
            self.style = 0

        self._apply_style()

    def previous_style(self):

        self.style -= 1

        if self.style < 0:
            self.style = len(self.STYLE_NAMES) - 1

        self._apply_style()

    def toggle_boost(self):

        self.boost = not self.boost

        print(('BOOST:', 'ON' if self.boost else 'OFF'))

    def toggle_flip_y(self):

        self.flip_y = 0 if self.flip_y else 1
        self.u_flip_y.set(self.flip_y)

        print(('Capture flip Y:', self.flip_y))

    def toggle(self):
        self.enabled = not self.enabled

    def _hide(self):

        for surface in self.surfaces:
            surface.visible(viz.OFF)
        self.border.visible(viz.OFF)

        for ripple in self.ripples:
            ripple.visible(viz.OFF)

        for trail in self.trails:
            trail.visible(viz.OFF)

    def _show(self):

        for surface in self.surfaces:
            surface.visible(viz.ON)
        self.border.visible(viz.ON)

        for ripple in self.ripples:
            ripple.visible(viz.ON)

    def update(self):

        # Poll input even when the portal is disabled so A can reopen it.
        rig = getattr(self, 'input_rig', None)
        xr_targets = rig.sample(viz.getFrameElapsed()) if rig is not None else None
        if rig is not None and not rig.valid:
            self._hide()
            return

        if not self.enabled:
            self._hide()
            return

        dt = viz.getFrameElapsed()

        if dt <= 0:
            return

        targets = xr_targets if rig is not None else self._get_targets()
        activation = self._activation(targets)

        self._spring_update(targets, dt)
        self._update_motion(targets, dt)
        self._update_depth(dt)

        points = self.current_points

        if points is None:
            return

        for surface in self.surfaces:
            self._update_quad(surface, points)
        self._update_quad(self.border, points)

        center_world = average_points(points)
        self.u_center.set(center_world)

        strength = BASE_EFFECT_STRENGTH

        if self.boost:
            strength *= BOOST_EFFECT_STRENGTH

        strength *= (
            1.0 +
            self.motion_energy * 0.30 +
            self.depth_energy * 0.85
        )

        self.u_strength.set(strength)
        self.u_motion.set(self.motion_energy)
        self.u_depth.set(self.depth_energy)
        self.u_depth_direction.set(self.depth_direction)
        self.u_alpha.set(activation)

        self._update_ripples(points, viz.getFrameTime())
        self._update_trails(points)

        self.border.alpha(
            clamp(
                0.45 +
                activation * 0.40 +
                self.motion_energy * 0.30 +
                self.depth_energy * 0.40,
                0.0,
                1.0
            )
        )

        if activation < 0.015:
            self._hide()
        else:
            self._show()


# ============================================================
# START
# ============================================================

if xr_ready:
    hands = Quest3InputRig(xr_client)
else:
    hands = DesktopHandSimulator()

left_hand = hands.left_hand
right_hand = hands.right_hand

portal = PerceptualPortalFX(left_hand, right_hand)
if xr_ready:
    hands.attach_portal(portal)

# ESC closes the script; restart with F5 / ESC zamyka, F5 uruchamia ponownie.
