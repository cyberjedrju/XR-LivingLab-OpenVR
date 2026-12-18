import os
import math
import random
import viz
import vizact
import vizshape
import vizinfo

# ==========================================
# 1. CONFIG, TIMING, PATHS & BIOPAC
# ==========================================
viz.setMultiSample(4)
viz.go()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MOD_DIR = os.path.join(BASE_DIR, 'Modele')
AUD_DIR = os.path.join(BASE_DIR, 'Audio')
TEX_DIR = os.path.join(BASE_DIR, 'tekstury')
if not os.path.isdir(TEX_DIR) and os.path.isdir(os.path.join(BASE_DIR, 'Tekstury')):
    TEX_DIR = os.path.join(BASE_DIR, 'Tekstury')

MARKER_MODE = 'OFF'

# --- Czasowanie przemiany i przerw (~5 min cala sesja) ---
PRE_TRANSFORM_DELAY = 0.45       # krotka pauza po 5. zgieciu przed przemiana

CHIME_VOLUME = 0.22              # glosnosc muzyczki przemiany
CHIME_DURATION = 3.5             # czas trwania (zapetlanego) dzwieku przemiany (s)
CHIME_FADE = 0.70                # plynne wyciszenie koncowki dzwieku przemiany (s)

SOUND_DELAY_AFTER_CHIME = 3.20   # start dzwieku figury (lekkie nalozenie na wyciszenie chime)
ORIGAMI_SOUND_DURATION = 24.0    # czas trwania dzwieku wody/ptaka/shimmer/ryby (s)
ORIGAMI_SOUND_FADE = 1.60        # plynne wyciszenie koncowki dzwieku figury (s)
AFTER_SOUND_BUFFER = 3.50        # dodatkowa spokojna przerwa po wyciszeniu przed nowa kartka (s)

# Nowe origami pojawia sie po zakonczonym dzwieku figury i spokojnej pauzie (~30.7 s)
PAUSE_BEFORE_NEXT = SOUND_DELAY_AFTER_CHIME + ORIGAMI_SOUND_DURATION + AFTER_SOUND_BUFFER

# Rytm oddechu na ekranie (3 pelne cykle po 10 s w kazdej przerwie)
BREATH_INHALE_SEC = 4.0
BREATH_EXHALE_SEC = 6.0

# Jesli dzwiek ptakow w tle (393427__) tez za szybko sie zapetla, zmien 0.0 np. na 6.0
BIRDS_BG_GAP = 0.0
BIRDS_BG_VOLUME = 0.20
BIRDS_BG_FALLBACK_DUR = 4.0

# 'transformed' = gra dzwiek wlasnie zlozonej figury zanim pojawi sie nastepna
# 'next'        = gra dzwiek nadchodzacej figury jako zapowiedz przed jej pojawieniem
SOUND_CUE_TARGET = 'transformed'

RESERVED_AUDIO_PREFIXES = ('830335__', '393427__', '68224__', '342185__')
AUDIO_EXTS = ('.wav', '.mp3', '.ogg', '.flac', '.aiff', '.aif')

# loop_mode:
#   'continuous' = ciagla petla (dobre do szumu wody)
#   'gap'        = gra raz, potem czeka loop_gap sekund przed kolejnym odtworzeniem
ORIGAMI_SOUND_CONFIG = {
    'boat': {
        'prefix': '',
        'keywords': ('boat', 'lodka', 'water', 'woda', 'wave', 'fala', 'river', 'lake', 'jezioro', 'stream', 'strumyk'),
        'volume': 0.40,
        'loop_mode': 'continuous',
        'loop_gap': 0.0,
        'fallback_dur': 4.0,
        'label': 'dzwiek wody / lodki',
    },
    'crane': {
        'prefix': '',
        'keywords': ('crane', 'zuraw', 'wing', 'skrzyd', 'flap', 'feather', 'ptak', 'bird', 'birds', 'chirp', 'spiew'),
        'volume': 0.40,
        'loop_mode': 'gap',
        'loop_gap': 5.0,
        'fallback_dur': 3.0,
        'label': 'dzwiek ptaka / zurawia',
    },
    'lotus': {
        'prefix': '',
        'keywords': ('shimmer', 'shimmering', 'sparkle', 'glitter', 'magic', 'magia', 'migot', 'iskr', 'harp', 'lotus', 'lotos', 'flower', 'kwiat', 'bloom'),
        'volume': 0.35,
        'loop_mode': 'gap',
        'loop_gap': 7.0,
        'fallback_dur': 4.0,
        'label': 'dzwiek shimmering / lotosu',
    },
    'koi': {
        'prefix': '',
        'keywords': ('koi', 'fish', 'ryba', 'splash', 'plask', 'plusk', 'swim', 'bubble'),
        'volume': 0.18,
        'loop_mode': 'gap',
        'loop_gap': 7.0,
        'fallback_dur': 4.0,
        'label': 'delikatny plusk wody / ryby koi',
    },
}


def marker(code, name):
    print('[MARKER] %s: %s (mode=%s)' % (code, name, MARKER_MODE))


def _stop_sound(snd_obj, base_vol):
    if not snd_obj:
        return
    try:
        snd_obj.loop(viz.OFF)
        snd_obj.stop()
        snd_obj.volume(base_vol)
    except Exception:
        pass


def _get_audio_duration(snd_obj, fallback):
    if not snd_obj:
        return fallback
    try:
        d = float(snd_obj.getDuration())
        if d > 0.1:
            return d
    except Exception:
        pass
    return fallback


def _is_audio_stopped(snd_obj):
    if not snd_obj:
        return True
    try:
        return snd_obj.getState() == viz.MEDIA_STOPPED
    except Exception:
        return False


def get_breath_prompt(t_val):
    cycle = BREATH_INHALE_SEC + BREATH_EXHALE_SEC
    pos = t_val % cycle
    if pos < BREATH_INHALE_SEC:
        rem = int(math.ceil(BREATH_INHALE_SEC - pos))
        return 'WDECH... (%d s)' % rem
    rem = int(math.ceil(cycle - pos))
    return 'WYDECH... (%d s)' % rem


def find_color_texture(subfolder_name):
    folder = os.path.join(TEX_DIR, subfolder_name)
    if not os.path.isdir(folder):
        return None
    exts = ('.jpg', '.jpeg', '.png')
    bad_words = ('rough', 'normal', 'nor_', 'disp', 'bump', 'ao', 'metal', 'arm', 'spec', 'height', 'mask')
    files = [f for f in os.listdir(folder) if f.lower().endswith(exts)]
    for kw in ('_color', 'color', '_diff', 'diff', 'albedo', 'basecolor'):
        for f in files:
            fl = f.lower()
            if kw in fl and not any(b in fl for b in bad_words):
                return os.path.join(folder, f)
    for f in files:
        fl = f.lower()
        if not any(b in fl for b in bad_words):
            return os.path.join(folder, f)
    return None


TEX_CACHE = {}
for key, sub in [
    ('grass', 'Grass004_1K-JPG'),
    ('wood', 'weathered_plank_siding_1k'),
    ('bark', 'Bark014_1K-JPG'),
    ('paper', 'Paper002_1K-JPG'),
]:
    p = find_color_texture(sub)
    if p:
        try:
            t = viz.addTexture(p)
            t.wrap(viz.WRAP_S, viz.REPEAT)
            t.wrap(viz.WRAP_T, viz.REPEAT)
            TEX_CACHE[key] = t
            print('[OK] tex %s: %s' % (key, os.path.basename(p)))
        except Exception as e:
            print('[ERR] tex %s: %s' % (key, e))


def load_sound_by_prefix(prefix, loop=False, volume=0.5):
    if not os.path.isdir(AUD_DIR):
        return None
    for fname in os.listdir(AUD_DIR):
        if fname.startswith(prefix) and fname.lower().endswith(AUDIO_EXTS):
            try:
                snd = viz.addAudio(os.path.join(AUD_DIR, fname))
                snd.volume(volume)
                if loop:
                    snd.loop(viz.ON)
                    snd.play()
                print('[OK] audio: %s (vol=%.2f)' % (fname, volume))
                return snd
            except Exception as e:
                print('[ERR] audio %s: %s' % (fname, e))
                return None
    return None


def load_origami_sound(key, cfg):
    if not os.path.isdir(AUD_DIR):
        return None
    files = sorted(os.listdir(AUD_DIR))
    chosen = None
    pref = cfg.get('prefix', '').strip()
    if pref:
        for fname in files:
            if fname.startswith(pref) and fname.lower().endswith(AUDIO_EXTS):
                chosen = fname
                break
    if not chosen:
        kws = cfg.get('keywords', ())
        for kw in kws:
            for fname in files:
                fl = fname.lower()
                if not fl.endswith(AUDIO_EXTS):
                    continue
                if any(fname.startswith(rp) for rp in RESERVED_AUDIO_PREFIXES):
                    continue
                if kw in fl:
                    chosen = fname
                    break
            if chosen:
                break
    if not chosen:
        print('[INFO] Brak pliku dzwieku dla origami "%s" (szukano: %s)' % (key, ', '.join(cfg['keywords'][:5])))
        return None
    try:
        snd = viz.addAudio(os.path.join(AUD_DIR, chosen))
        snd.volume(cfg['volume'])
        print('[OK] origami audio (%s): %s (vol=%.2f, mode=%s)' % (key, chosen, cfg['volume'], cfg['loop_mode']))
        return snd
    except Exception as e:
        print('[ERR] origami audio (%s) %s: %s' % (key, chosen, e))
        return None


snd_bg = load_sound_by_prefix('830335__', loop=True, volume=0.30)
snd_birds = load_sound_by_prefix('393427__', loop=(BIRDS_BG_GAP <= 0.0), volume=BIRDS_BG_VOLUME)
snd_fold = load_sound_by_prefix('68224__', loop=False, volume=0.55)
snd_chime = load_sound_by_prefix('342185__', loop=False, volume=CHIME_VOLUME)

birds_bg_state = {
    'playing': False,
    'play_t': 0.0,
    'wait_t': 0.0,
    'clip_dur': _get_audio_duration(snd_birds, BIRDS_BG_FALLBACK_DUR),
}
if snd_birds and BIRDS_BG_GAP > 0.0:
    try:
        snd_birds.loop(viz.OFF)
        snd_birds.play()
        birds_bg_state['playing'] = True
    except Exception:
        pass

origami_sounds = {}
for _k, _cfg in ORIGAMI_SOUND_CONFIG.items():
    origami_sounds[_k] = load_origami_sound(_k, _cfg)

# ==========================================
# 2. SKY, LIGHTING, FOG & LOCKED MOUSE NAV
# ==========================================
viz.clearcolor(0.70, 0.80, 0.89)
try:
    viz.MainScene.fog(viz.FOG_EXP, 0.0085)
    viz.MainScene.fogcolor(0.74, 0.82, 0.89)
except Exception:
    pass

sun = viz.addLight()
sun.setEuler(48, 32, 0)
sun.color(1.0, 0.94, 0.84)
sun.intensity(1.05)

fill = viz.addLight()
fill.setEuler(-130, 25, 0)
fill.color(0.68, 0.78, 0.92)
fill.intensity(0.38)

viz.mouse(viz.OFF)

START_CAM_POS = [0.0, 1.95, -18.5]
START_CAM_YAW = 0.0
START_CAM_PITCH = 8.0

viz.MainView.setPosition(START_CAM_POS)
viz.MainView.setEuler([START_CAM_YAW, START_CAM_PITCH, 0.0])

# ==========================================
# 3. GARDEN MODEL & TEXTURES
# ==========================================
garden_path = os.path.join(MOD_DIR, 'ogrod.glb')
garden = None
if os.path.exists(garden_path):
    try:
        garden = viz.addChild(garden_path)
        print('[OK] loaded ogrod.glb')
    except Exception as e:
        print('[ERR] ogrod.glb:', e)

if garden:
    try:
        terrain_node = garden.getChild('Valley_Terrain')
        if terrain_node and 'grass' in TEX_CACHE:
            terrain_node.texture(TEX_CACHE['grass'])
            terrain_node.texmat(viz.Matrix.scale(28, 28, 1))
            terrain_node.color(0.68, 0.78, 0.62)
    except Exception:
        pass

    # Pomijamy wezly 'cylinder' (usuwa bledy "Could not find child with name 'Cylinder.xxx'")
    for name in garden.getNodeNames():
        nl = name.lower()
        is_wood = 'wood' in TEX_CACHE and any(k in nl for k in ('dock', 'deck', 'rail', 'plank', 'bridge', 'boat', 'house'))
        if not is_wood:
            continue
        try:
            node = garden.getChild(name)
            if not node:
                continue
            node.texture(TEX_CACHE['wood'])
            node.texmat(viz.Matrix.scale(4, 4, 1))
            node.color(0.58, 0.43, 0.30)
        except Exception:
            pass

# ==========================================
# 4. FALLING SAKURA PETALS
# ==========================================
petals = []
for _ in range(90):
    p = vizshape.addBox(size=[0.08, 0.015, 0.05])
    p.color(0.98, 0.72, 0.82)
    px = random.uniform(-18.0, 18.0)
    py = random.uniform(1.2, 6.5)
    pz = random.uniform(-16.0, 18.0)
    p.setPosition([px, py, pz])
    petals.append({
        'node': p,
        'x': px,
        'y': py,
        'z': pz,
        'cx': px,
        'speed': random.uniform(0.55, 0.95),
        'phase': random.uniform(0.0, 6.28),
    })

# ==========================================
# 5. ORIGAMI SHEET, 2x2+DIAGONAL GRID & GUIDE LINE
# ==========================================
fold_station = viz.addGroup()
fold_station.setPosition([0.0, 1.30, -16.0])
fold_station.setEuler([0.0, -22.0, 0.0])

grid_cells = {}
cell_w, cell_h = 0.46, 0.46
hw = cell_w * 0.5
hh = cell_h * 0.5

for gx in (-1, 1):
    for gy in (-1, 1):
        cell = vizshape.addBox(size=[cell_w, cell_h, 0.012], parent=fold_station)
        cell.setPosition([gx * hw, gy * hh, 0.0])
        if 'paper' in TEX_CACHE:
            cell.texture(TEX_CACHE['paper'])
        grid_cells[(gx, gy)] = cell

for x_pos in (-cell_w, 0.0, cell_w):
    bar = vizshape.addBox(size=[0.008, cell_h * 2.0, 0.008], parent=fold_station)
    bar.setPosition([x_pos, 0.0, -0.008])
    bar.color(0.45, 0.38, 0.30)
for y_pos in (-cell_h, 0.0, cell_h):
    bar = vizshape.addBox(size=[cell_w * 2.0, 0.008, 0.008], parent=fold_station)
    bar.setPosition([0.0, y_pos, -0.008])
    bar.color(0.45, 0.38, 0.30)

diag_len = math.hypot(cell_w * 2.0, cell_h * 2.0)
diag_bar = vizshape.addBox(size=[0.006, diag_len, 0.006], parent=fold_station)
diag_bar.setPosition([0.0, 0.0, -0.009])
diag_bar.setEuler([0.0, 0.0, 135.0])
diag_bar.color(0.58, 0.50, 0.42)

step_specs = [
    (( 0.00,  0.46, -0.025), ( 0.00, -0.46, -0.025), 'Przytrzymaj LPM i przeciagnij W DOL', ( 0.000, -1.000)),
    ((-0.46,  0.00, -0.200), ( 0.46,  0.00, -0.200), 'Przytrzymaj LPM i przeciagnij W PRAWO', ( 1.000,  0.000)),
    (( 0.46,  0.00, -0.200), (-0.46,  0.00, -0.200), 'Przytrzymaj LPM i przeciagnij W LEWO', (-1.000,  0.000)),
    (( 0.00, -0.46, -0.200), ( 0.00,  0.46, -0.200), 'Przytrzymaj LPM i przeciagnij W GORE', ( 0.000,  1.000)),
    ((-0.46,  0.46, -0.240), ( 0.46, -0.46, -0.240), 'Przytrzymaj LPM i przeciagnij PO PRZEKATNEJ (w prawy dol)', ( 0.707, -0.707)),
]

DRAG_TARGET_DIST = 0.16

active_line_group = viz.addGroup(parent=fold_station)

progress_bar = vizshape.addBox(size=[0.042, 0.04, 0.022], parent=fold_station)
progress_bar.color(0.15, 0.92, 0.35)
progress_bar.emissive(0.05, 0.55, 0.15)
progress_bar.visible(viz.OFF)

grab_handle = vizshape.addSphere(radius=0.065, parent=fold_station)
grab_handle.color(1.0, 0.85, 0.15)
grab_handle.emissive(0.65, 0.50, 0.05)

dir_arrow = vizshape.addCone(radius=0.055, height=0.13, axis=vizshape.AXIS_Y, parent=fold_station)
dir_arrow.color(0.95, 0.25, 0.20)
dir_arrow.emissive(0.65, 0.12, 0.10)


def apply_fold_pose_for_step(completed_steps, partial_frac=0.0):
    f1 = 1.0 if completed_steps >= 1 else (partial_frac if completed_steps == 0 else 0.0)
    f2 = 1.0 if completed_steps >= 2 else (partial_frac if completed_steps == 1 else 0.0)
    f3 = 1.0 if completed_steps >= 3 else (partial_frac if completed_steps == 2 else 0.0)
    f4 = 1.0 if completed_steps >= 4 else (partial_frac if completed_steps == 3 else 0.0)
    f5 = 1.0 if completed_steps >= 5 else (partial_frac if completed_steps == 4 else 0.0)

    a1 = math.radians(55.0 * f1)
    a2 = math.radians(55.0 * f2)
    a3 = math.radians(55.0 * f3)
    a4 = math.radians(55.0 * f4)

    sc = 1.0 - 0.25 * f5
    sz = 1.0 + 0.40 * f5

    for gx in (-1, 1):
        for gy in (-1, 1):
            yaw_rad = a1 if gx == 1 else -a4
            pitch_rad = -a2 if gy == 1 else a3
            px = gx * hw * math.cos(yaw_rad)
            py = gy * hh * math.cos(pitch_rad)
            pz = -hw * math.sin(abs(yaw_rad)) - hh * math.sin(abs(pitch_rad))

            cell = grid_cells[(gx, gy)]
            cell.setPosition([px, py, pz])
            cell.setEuler([math.degrees(yaw_rad), math.degrees(pitch_rad), 0.0])
            cell.setScale([sc, sc, sz])


def update_drag_visual(frac):
    m = state['mode']
    s = state['steps'][m]
    if s >= len(step_specs):
        return
    p1, p2, _, _ = step_specs[s]
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    length = math.hypot(dx, dy)
    angle_z = math.degrees(math.atan2(dx, dy))

    if frac > 0.01:
        cur_len = max(0.03, length * frac)
        cx = p1[0] + dx * (frac * 0.5)
        cy = p1[1] + dy * (frac * 0.5)
        progress_bar.visible(viz.ON)
        progress_bar.setScale([1.0, cur_len / 0.04, 1.0])
        progress_bar.setPosition([cx, cy, p1[2] - 0.004])
        progress_bar.setEuler([0.0, 0.0, angle_z])
    else:
        progress_bar.visible(viz.OFF)

    grab_handle.setPosition([p1[0] + dx * frac, p1[1] + dy * frac, p1[2] - 0.012])
    apply_fold_pose_for_step(s, partial_frac=frac)


def build_step_guide(step_idx):
    for child in active_line_group.getChildren():
        child.remove()
    if step_idx < 0 or step_idx >= len(step_specs):
        active_line_group.visible(viz.OFF)
        progress_bar.visible(viz.OFF)
        grab_handle.visible(viz.OFF)
        dir_arrow.visible(viz.OFF)
        return

    p1, p2, _, _ = step_specs[step_idx]
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    length = math.hypot(dx, dy)
    angle_z = math.degrees(math.atan2(dx, dy))

    segments = 7
    dash_len = length / (segments * 1.8)
    for i in range(segments):
        t = (i + 0.5) / segments
        dash = vizshape.addBox(size=[0.024, dash_len, 0.014], parent=active_line_group)
        dash.setPosition([p1[0] + dx * t, p1[1] + dy * t, p1[2]])
        dash.setEuler([0.0, 0.0, angle_z])
        dash.color(0.95, 0.20, 0.20)
        dash.emissive(0.65, 0.10, 0.10)

    active_line_group.visible(viz.ON)
    grab_handle.visible(viz.ON)
    dir_arrow.visible(viz.ON)
    dir_arrow.setPosition([p2[0], p2[1], p2[2] - 0.010])
    dir_arrow.setEuler([0.0, 0.0, angle_z])
    update_drag_visual(0.0)


# ==========================================
# 6. FOUR ORIGAMI MODELS (1 -> 2 -> 3 -> 4)
# ==========================================
SEQUENCE_ORDER = ['boat', 'crane', 'lotus', 'koi']
origami_defs = {
    'boat':  ('1/4: Lodka',    (0.94, 0.86, 0.70)),
    'crane': ('2/4: Zuraw',    (0.98, 0.96, 0.92)),
    'lotus': ('3/4: Lotos',    (0.98, 0.72, 0.84)),
    'koi':   ('4/4: Ryba koi', (0.98, 0.50, 0.18)),
}


def make_crane_3d():
    g = viz.addGroup()
    b = vizshape.addCone(radius=0.32, height=0.75, axis=vizshape.AXIS_Z, parent=g); b.color(0.98, 0.96, 0.92)
    wl = vizshape.addBox(size=[0.95, 0.035, 0.45], parent=g); wl.setPosition([-0.50, 0.16, -0.04]); wl.setEuler([0, 0, 22]); wl.color(0.98, 0.96, 0.92)
    wr = vizshape.addBox(size=[0.95, 0.035, 0.45], parent=g); wr.setPosition([0.50, 0.16, -0.04]); wr.setEuler([0, 0, -22]); wr.color(0.98, 0.96, 0.92)
    nk = vizshape.addCone(radius=0.075, height=0.60, axis=vizshape.AXIS_Y, parent=g); nk.setPosition([0, 0.28, 0.38]); nk.setEuler([0, 25, 0]); nk.color(0.98, 0.96, 0.92)
    return g


def make_boat_3d():
    g = viz.addGroup()
    hull = vizshape.addBox(size=[0.62, 0.25, 1.15], parent=g); hull.setPosition([0, 0.12, 0]); hull.color(0.94, 0.86, 0.70)
    sail = vizshape.addPyramid(base=(0.50, 0.50), height=0.62, parent=g); sail.setPosition([0, 0.25, 0]); sail.color(0.98, 0.94, 0.84)
    return g


def make_lotus_3d():
    g = viz.addGroup()
    for i in range(6):
        piv = viz.addGroup(parent=g); piv.setEuler([i * 60.0, 0, 0])
        pet = vizshape.addBox(size=[0.28, 0.045, 0.55], parent=piv)
        pet.setPosition([0, 0.20, 0.30]); pet.setEuler([0, -28, 0]); pet.color(0.98, 0.72, 0.82)
    c = vizshape.addSphere(radius=0.16, parent=g); c.setPosition([0, 0.16, 0]); c.color(0.98, 0.84, 0.22)
    return g


def make_koi_3d():
    g = viz.addGroup()
    body = vizshape.addCone(radius=0.25, height=0.82, axis=vizshape.AXIS_Z, parent=g); body.color(0.98, 0.50, 0.18)
    tail = vizshape.addBox(size=[0.045, 0.38, 0.38], parent=g); tail.setPosition([0, 0.20, -0.46]); tail.color(0.98, 0.90, 0.80)
    return g


origami_live = {
    'boat': make_boat_3d(),
    'crane': make_crane_3d(),
    'lotus': make_lotus_3d(),
    'koi': make_koi_3d(),
}
origami_live['lotus'].setPosition([2.8, 0.08, -9.2])
for node in origami_live.values():
    node.visible(viz.OFF)

# ==========================================
# 7. STATE, UI, BREATHING GUIDE & SOUNDS
# ==========================================
state = {
    'mode': 'boat',
    'phase': 'folding',      # 'folding', 'pre_transform', 'transition', 'done'
    'phase_t': 0.0,
    'steps': {'boat': 0, 'crane': 0, 'lotus': 0, 'koi': 0},
    'max_steps': 5,
    'transformed': {'boat': False, 'crane': False, 'lotus': False, 'koi': False},
    'all_done': False,
    'dragging': False,
    'start_xy': (0.0, 0.0),
    'drag_frac': 0.0,
    'chime_active': False,
    'chime_t': 0.0,
    'cue_started': False,
    'cue_active': False,
    'cue_t': 0.0,
    'cue_key': None,
    'cue_playing': False,
    'cue_play_t': 0.0,
    'cue_wait_t': 0.0,
    'cue_clip_dur': 3.0,
    'cam_pos': list(START_CAM_POS),
    'cam_yaw': START_CAM_YAW,
    'cam_pitch': START_CAM_PITCH,
    'last_hud_pct': -1,
    'last_hud_step': -1,
    'last_hud_mode': '',
    'last_hud_phase': '',
    'last_hud_rem': -1,
    'last_hud_breath': '',
    'last_err': '',
    't': 0.0,
    'start_time': 0.0,
    'end_time': None,
}


def stop_transition_sounds():
    if state['chime_active'] and snd_chime:
        _stop_sound(snd_chime, CHIME_VOLUME)
    state['chime_active'] = False
    state['chime_t'] = 0.0

    ck = state['cue_key']
    if ck is not None:
        snd_obj = origami_sounds.get(ck)
        if snd_obj:
            _stop_sound(snd_obj, ORIGAMI_SOUND_CONFIG[ck]['volume'])
    state['cue_started'] = False
    state['cue_active'] = False
    state['cue_t'] = 0.0
    state['cue_key'] = None
    state['cue_playing'] = False
    state['cue_play_t'] = 0.0
    state['cue_wait_t'] = 0.0


def exit_app():
    stop_transition_sounds()
    done_cnt = sum(1 for v in state['transformed'].values() if v)
    total_folds = sum(state['steps'].values())
    print('[EXIT] Zamykanie aplikacji (origami=%d/4, zgiecia=%d/20)' % (done_cnt, total_folds))
    viz.quit()


hud = vizinfo.InfoPanel('', align=viz.ALIGN_LEFT_TOP, fontSize=13, icon=False)
top_guide = vizinfo.InfoPanel('', align=viz.ALIGN_CENTER_TOP, fontSize=16, icon=False)

exit_panel = vizinfo.InfoPanel('Wyjscie (ESC / Q)', align=viz.ALIGN_RIGHT_TOP, fontSize=13, icon=False)
btn_exit_top = viz.addButtonLabel('Wyjdz')
exit_panel.addItem(btn_exit_top)
vizact.onbuttondown(btn_exit_top, exit_app)

summary_panel = vizinfo.InfoPanel('', align=viz.ALIGN_CENTER_CENTER, fontSize=16, icon=False)
btn_summary_exit = viz.addButtonLabel('Wyjdz')
btn_summary_restart = viz.addButtonLabel('Zacznij od nowa')
summary_panel.addItem(btn_summary_exit)
summary_panel.addItem(btn_summary_restart)
summary_panel.visible(viz.OFF)


def update_hud(force=False):
    m = state['mode']
    s = state['steps'][m]
    ph = state['phase']
    pct = int(state['drag_frac'] * 100)
    rem_sec = int(math.ceil(max(0.0, PAUSE_BEFORE_NEXT - state['phase_t']))) if ph == 'transition' else -1
    breath_src_t = state['phase_t'] if ph == 'transition' else state['t']
    breath_txt = get_breath_prompt(breath_src_t)

    if (
        not force
        and pct == state['last_hud_pct']
        and s == state['last_hud_step']
        and m == state['last_hud_mode']
        and ph == state['last_hud_phase']
        and rem_sec == state['last_hud_rem']
        and breath_txt == state['last_hud_breath']
    ):
        return

    state['last_hud_pct'] = pct
    state['last_hud_step'] = s
    state['last_hud_mode'] = m
    state['last_hud_phase'] = ph
    state['last_hud_rem'] = rem_sec
    state['last_hud_breath'] = breath_txt

    done_cnt = sum(1 for v in state['transformed'].values() if v)
    hud.setText(
        'ORIGAMI VR | %d/4\n'
        'Aktualne: %s\n'
        'Krok: %d/%d'
        % (done_cnt, origami_defs[m][0], s, state['max_steps'])
    )

    if state['all_done'] or ph == 'done':
        top_guide.setText(
            'Koniec zadania! Zlozyles wszystkie 4 origami.\n'
            'Wczuj sie w muzyke i dzwieki, ktore slyszysz | Zobacz podsumowanie'
        )
    elif ph == 'pre_transform':
        top_guide.setText(
            '%s\n'
            'Wczuj sie w muzyke i dzwieki, ktore slyszysz\n'
            'Za chwile figurka przemieni sie w ogrodzie...'
            % breath_txt
        )
    elif ph == 'transition':
        idx = SEQUENCE_ORDER.index(m)
        is_last = (idx + 1 >= len(SEQUENCE_ORDER))
        next_msg = 'Podsumowanie za: %d s' % rem_sec if is_last else 'Nastepne origami za: %d s' % rem_sec
        cue_label = ''
        if state['cue_key'] in ORIGAMI_SOUND_CONFIG and origami_sounds.get(state['cue_key']):
            cue_label = ' (%s)' % ORIGAMI_SOUND_CONFIG[state['cue_key']]['label']
        top_guide.setText(
            '%s\n'
            'Wczuj sie w muzyke i dzwieki, ktore slyszysz%s\n'
            '%s | N: dalej teraz | ESC: wyjdz'
            % (breath_txt, cue_label, next_msg)
        )
    elif state['transformed'][m]:
        top_guide.setText(
            '%s | Wczuj sie w muzyke i dzwieki, ktore slyszysz\n'
            'To origami jest juz zlozone (podglad). Klawisze 1-4 | R: reset'
            % breath_txt
        )
    else:
        top_guide.setText(
            'INSTRUKCJA: %s (%d%%)\n'
            '%s | Wczuj sie w muzyke i dzwieki, ktore slyszysz\n'
            'Strzalki: ruch i obrot | R: reset | ESC: wyjdz'
            % (step_specs[s][2], pct, breath_txt)
        )


def show_summary():
    done_cnt = sum(1 for v in state['transformed'].values() if v)
    total_folds = sum(state['steps'].values())
    max_total_folds = len(SEQUENCE_ORDER) * state['max_steps']
    end_t = state['end_time'] if state['end_time'] is not None else state['t']
    elapsed_sec = int(round(max(0.0, end_t - state['start_time'])))
    mins = elapsed_sec // 60
    secs = elapsed_sec % 60

    summary_panel.setText(
        'PODSUMOWANIE\n\n'
        'Ukonczone origami: %d/4\n'
        '(Lodka, Zuraw, Lotos, Ryba koi)\n'
        'Wykonane zgiecia: %d/%d\n'
        'Czas wykonania: %d min %02d s\n\n'
        'Dziekujemy za udzial!\n'
        'Mozesz zakonczyc (Wyjdz / ESC / Q)\n'
        'albo zaczac od nowa (R).'
        % (done_cnt, total_folds, max_total_folds, mins, secs)
    )
    summary_panel.visible(viz.ON)


def set_mode(new_mode):
    stop_transition_sounds()
    state['mode'] = new_mode
    state['dragging'] = False
    state['drag_frac'] = 0.0
    state['phase'] = 'done' if state['all_done'] else 'folding'
    state['phase_t'] = 0.0

    col = origami_defs[new_mode][1]
    for cell in grid_cells.values():
        cell.color(col)
    s = state['steps'][new_mode]
    apply_fold_pose_for_step(s, 0.0)
    if state['transformed'][new_mode]:
        fold_station.visible(viz.OFF)
        build_step_guide(-1)
    else:
        fold_station.visible(viz.ON)
        build_step_guide(s)
    update_hud(force=True)


def reset_all():
    stop_transition_sounds()
    for k in state['steps']:
        state['steps'][k] = 0
        state['transformed'][k] = False
        origami_live[k].visible(viz.OFF)
    state['all_done'] = False
    state['start_time'] = state['t']
    state['end_time'] = None
    summary_panel.visible(viz.OFF)
    state['cam_pos'] = list(START_CAM_POS)
    state['cam_yaw'] = START_CAM_YAW
    state['cam_pitch'] = START_CAM_PITCH
    viz.MainView.setPosition(state['cam_pos'])
    viz.MainView.setEuler([state['cam_yaw'], state['cam_pitch'], 0.0])
    set_mode(SEQUENCE_ORDER[0])


def advance_to_next_origami(finished_key):
    stop_transition_sounds()
    idx = SEQUENCE_ORDER.index(finished_key)
    if idx + 1 < len(SEQUENCE_ORDER):
        set_mode(SEQUENCE_ORDER[idx + 1])
    else:
        state['all_done'] = True
        state['phase'] = 'done'
        state['end_time'] = state['t']
        fold_station.visible(viz.OFF)
        build_step_guide(-1)
        update_hud(force=True)
        show_summary()


def start_origami_cue(finished_key):
    idx = SEQUENCE_ORDER.index(finished_key)
    if SOUND_CUE_TARGET == 'next':
        if idx + 1 < len(SEQUENCE_ORDER):
            cue_key = SEQUENCE_ORDER[idx + 1]
        else:
            cue_key = finished_key
    else:
        cue_key = finished_key

    cfg = ORIGAMI_SOUND_CONFIG[cue_key]
    state['cue_started'] = True
    state['cue_key'] = cue_key
    snd_obj = origami_sounds.get(cue_key)
    if snd_obj:
        try:
            snd_obj.stop()
            snd_obj.volume(cfg['volume'])
            if cfg['loop_mode'] == 'continuous':
                snd_obj.loop(viz.ON)
            else:
                snd_obj.loop(viz.OFF)
            snd_obj.play()
            state['cue_active'] = True
            state['cue_t'] = 0.0
            state['cue_playing'] = True
            state['cue_play_t'] = 0.0
            state['cue_wait_t'] = 0.0
            state['cue_clip_dur'] = _get_audio_duration(snd_obj, cfg.get('fallback_dur', 3.0))
            print('[AUDIO] Start %s (mode=%s, dur=%.1f s, okno=%.1f s)' % (
                cfg['label'], cfg['loop_mode'], state['cue_clip_dur'], ORIGAMI_SOUND_DURATION
            ))
        except Exception as e:
            print('[ERR] play origami sound (%s): %s' % (cue_key, e))
    update_hud(force=True)


def trigger_transform(m):
    if state['transformed'][m] or state['steps'][m] < state['max_steps']:
        return
    stop_transition_sounds()

    if snd_chime:
        try:
            snd_chime.stop()
            snd_chime.volume(CHIME_VOLUME)
            snd_chime.loop(viz.ON)
            snd_chime.play()
            state['chime_active'] = True
            state['chime_t'] = 0.0
            print('[AUDIO] Zapetlam dzwiek przemiany (%.1f s)' % CHIME_DURATION)
        except Exception as e:
            print('[ERR] play chime:', e)

    state['transformed'][m] = True
    state['dragging'] = False
    state['drag_frac'] = 0.0
    state['phase'] = 'transition'
    state['phase_t'] = 0.0
    origami_live[m].visible(viz.ON)
    fold_station.visible(viz.OFF)
    build_step_guide(-1)
    update_hud(force=True)


def skip_transition():
    if state['phase'] not in ('pre_transform', 'transition'):
        return
    m = state['mode']
    if not state['transformed'][m]:
        state['transformed'][m] = True
        origami_live[m].visible(viz.ON)
        fold_station.visible(viz.OFF)
        build_step_guide(-1)
    advance_to_next_origami(m)


def complete_current_step():
    m = state['mode']
    if state['phase'] != 'folding' or state['transformed'][m] or state['steps'][m] >= state['max_steps']:
        return
    state['dragging'] = False
    state['steps'][m] += 1
    state['drag_frac'] = 0.0
    new_s = state['steps'][m]
    apply_fold_pose_for_step(new_s, 0.0)
    print('[ORIGAMI] %s completed step %d/%d' % (m, new_s, state['max_steps']))
    if new_s < state['max_steps']:
        build_step_guide(new_s)
    else:
        build_step_guide(-1)
        state['phase'] = 'pre_transform'
        state['phase_t'] = 0.0
    update_hud(force=True)


def on_mouse_down():
    m = state['mode']
    s = state['steps'][m]
    if state['all_done'] or state['phase'] != 'folding' or state['transformed'][m] or s >= state['max_steps']:
        return
    mx, my = viz.mouse.getPosition()
    if float(my) > 0.85:
        return
    state['dragging'] = True
    state['start_xy'] = (float(mx), float(my))
    state['drag_frac'] = 0.0
    if snd_fold:
        snd_fold.play()
    update_drag_visual(0.0)
    update_hud(force=True)
    print('[ORIGAMI] drag start %s step %d at (%.3f, %.3f)' % (m, s + 1, mx, my))


def on_mouse_up():
    if not state['dragging']:
        return
    state['dragging'] = False
    if state['drag_frac'] >= 0.65:
        complete_current_step()
    else:
        state['drag_frac'] = 0.0
        update_drag_visual(0.0)
        update_hud(force=True)


vizact.onbuttondown(btn_summary_exit, exit_app)
vizact.onbuttondown(btn_summary_restart, reset_all)

vizact.onmousedown(viz.MOUSEBUTTON_LEFT, on_mouse_down)
vizact.onmouseup(viz.MOUSEBUTTON_LEFT, on_mouse_up)
vizact.onkeydown('1', set_mode, 'boat')
vizact.onkeydown('2', set_mode, 'crane')
vizact.onkeydown('3', set_mode, 'lotus')
vizact.onkeydown('4', set_mode, 'koi')
vizact.onkeydown('n', skip_transition)
vizact.onkeydown(viz.KEY_RETURN, lambda: marker(1, 'START'))
vizact.onkeydown('e', lambda: marker(2, 'END'))
vizact.onkeydown(' ', lambda: marker(3, 'TEST'))
vizact.onkeydown('r', lambda: (marker(4, 'ABORT'), marker(5, 'RESET'), reset_all()))
vizact.onkeydown(viz.KEY_ESCAPE, exit_app)
vizact.onkeydown('q', exit_app)

set_mode(SEQUENCE_ORDER[0])

# ==========================================
# 8. MAIN LOOP
# ==========================================
def on_timer():
    try:
        dt = viz.getFrameElapsed()
        if dt <= 0.0 or dt > 0.25:
            dt = 0.016
        state['t'] += dt
        t = state['t']

        # Optional gap between replays of background birds (393427__)
        if snd_birds and BIRDS_BG_GAP > 0.0:
            if birds_bg_state['playing']:
                birds_bg_state['play_t'] += dt
                if birds_bg_state['play_t'] >= birds_bg_state['clip_dur'] or (
                    birds_bg_state['play_t'] > 0.25 and _is_audio_stopped(snd_birds)
                ):
                    birds_bg_state['playing'] = False
                    birds_bg_state['wait_t'] = 0.0
            else:
                birds_bg_state['wait_t'] += dt
                if birds_bg_state['wait_t'] >= BIRDS_BG_GAP:
                    try:
                        snd_birds.stop()
                        snd_birds.loop(viz.OFF)
                        snd_birds.volume(BIRDS_BG_VOLUME)
                        snd_birds.play()
                        birds_bg_state['playing'] = True
                        birds_bg_state['play_t'] = 0.0
                    except Exception:
                        pass

        # Looped chime duration + smooth fade out
        if state['chime_active'] and snd_chime:
            state['chime_t'] += dt
            if state['chime_t'] >= CHIME_DURATION:
                _stop_sound(snd_chime, CHIME_VOLUME)
                state['chime_active'] = False
            elif CHIME_FADE > 0.0 and state['chime_t'] > CHIME_DURATION - CHIME_FADE:
                frac_left = max(0.0, (CHIME_DURATION - state['chime_t']) / CHIME_FADE)
                snd_chime.volume(CHIME_VOLUME * frac_left)

        # Thematic origami sound ('continuous' loop or 'gap' replay) + fade out
        if state['cue_active'] and state['cue_key'] is not None:
            ck = state['cue_key']
            cfg = ORIGAMI_SOUND_CONFIG[ck]
            snd_obj = origami_sounds.get(ck)
            base_vol = cfg['volume']
            if snd_obj:
                state['cue_t'] += dt
                fading = (ORIGAMI_SOUND_FADE > 0.0 and state['cue_t'] > ORIGAMI_SOUND_DURATION - ORIGAMI_SOUND_FADE)
                if fading:
                    frac_left = max(0.0, (ORIGAMI_SOUND_DURATION - state['cue_t']) / ORIGAMI_SOUND_FADE)
                    cur_vol = base_vol * frac_left
                else:
                    cur_vol = base_vol

                if state['cue_t'] >= ORIGAMI_SOUND_DURATION:
                    _stop_sound(snd_obj, base_vol)
                    state['cue_active'] = False
                    state['cue_playing'] = False
                elif cfg['loop_mode'] == 'continuous':
                    if fading:
                        snd_obj.volume(cur_vol)
                else:
                    if state['cue_playing']:
                        state['cue_play_t'] += dt
                        if fading:
                            snd_obj.volume(cur_vol)
                        if state['cue_play_t'] >= state['cue_clip_dur'] or (
                            state['cue_play_t'] > 0.25 and _is_audio_stopped(snd_obj)
                        ):
                            state['cue_playing'] = False
                            state['cue_wait_t'] = 0.0
                    else:
                        state['cue_wait_t'] += dt
                        time_left = ORIGAMI_SOUND_DURATION - state['cue_t']
                        if state['cue_wait_t'] >= cfg['loop_gap'] and time_left > 1.5:
                            try:
                                snd_obj.stop()
                                snd_obj.loop(viz.OFF)
                                snd_obj.volume(cur_vol)
                                snd_obj.play()
                                state['cue_playing'] = True
                                state['cue_play_t'] = 0.0
                            except Exception:
                                pass
            else:
                state['cue_active'] = False

        # Transition phase timers
        if state['phase'] == 'pre_transform':
            state['phase_t'] += dt
            if state['phase_t'] >= PRE_TRANSFORM_DELAY:
                trigger_transform(state['mode'])
        elif state['phase'] == 'transition':
            state['phase_t'] += dt
            if not state['cue_started'] and state['phase_t'] >= SOUND_DELAY_AFTER_CHIME:
                start_origami_cue(state['mode'])
            if state['phase_t'] >= PAUSE_BEFORE_NEXT:
                advance_to_next_origami(state['mode'])

        # Keep WDECH/WYDECH countdown ticking smoothly once per second
        update_hud()

        # Arrow-key movement & turning
        move_speed = 4.5 * dt
        turn_speed = 65.0 * dt
        rad = math.radians(state['cam_yaw'])
        fwd_x = math.sin(rad)
        fwd_z = math.cos(rad)

        if viz.key.isDown(viz.KEY_UP):
            state['cam_pos'][0] += fwd_x * move_speed
            state['cam_pos'][2] += fwd_z * move_speed
        if viz.key.isDown(viz.KEY_DOWN):
            state['cam_pos'][0] -= fwd_x * move_speed
            state['cam_pos'][2] -= fwd_z * move_speed
        if viz.key.isDown(viz.KEY_LEFT):
            state['cam_yaw'] -= turn_speed
        if viz.key.isDown(viz.KEY_RIGHT):
            state['cam_yaw'] += turn_speed

        viz.MainView.setPosition(state['cam_pos'])
        viz.MainView.setEuler([state['cam_yaw'], state['cam_pitch'], 0.0])

        # Drag handling
        if state['dragging']:
            try:
                if not (viz.mouse.getState() & viz.MOUSEBUTTON_LEFT):
                    on_mouse_up()
            except Exception:
                pass

        if state['dragging']:
            m = state['mode']
            s = state['steps'][m]
            if s < len(step_specs):
                mx, my = viz.mouse.getPosition()
                dx = float(mx) - state['start_xy'][0]
                dy = float(my) - state['start_xy'][1]
                ux, uy = step_specs[s][3]
                proj = dx * ux + dy * uy
                new_frac = max(state['drag_frac'], min(1.0, proj / DRAG_TARGET_DIST))
                if new_frac > state['drag_frac']:
                    state['drag_frac'] = new_frac
                    update_drag_visual(new_frac)
                    if int(new_frac * 100) % 5 == 0 or new_frac >= 1.0:
                        update_hud()
                    if new_frac >= 1.0:
                        complete_current_step()

        # Sakura petals
        for p in petals:
            p['y'] -= p['speed'] * dt
            p['x'] = p['cx'] + math.sin(t * 1.4 + p['phase']) * 0.45
            if p['y'] < 0.05:
                p['y'] = random.uniform(4.5, 7.5)
                p['cx'] = random.uniform(-18.0, 18.0)
                p['z'] = random.uniform(-16.0, 18.0)
                p['x'] = p['cx']
            p['node'].setPosition([p['x'], p['y'], p['z']])

        # Live 3D animations
        if state['transformed']['boat']:
            bx = math.sin(t * 0.25) * 4.5
            bz = -5.5 + math.cos(t * 0.25) * 2.0
            origami_live['boat'].setPosition([bx, 0.06 + math.sin(t * 1.8) * 0.03, bz])
            origami_live['boat'].setEuler([90.0 + math.cos(t * 0.25) * 14.0, 0.0, math.sin(t * 1.4) * 2.0])

        if state['transformed']['crane']:
            ang = t * 0.45
            origami_live['crane'].setPosition([6.5 + math.cos(ang) * 5.0, 4.2 + math.sin(t * 1.5) * 0.4, 16.5 + math.sin(ang) * 3.5])
            origami_live['crane'].setEuler([math.degrees(-ang) + 90.0, 0.0, 0.0])

        if state['transformed']['koi']:
            ang = t * 0.75
            origami_live['koi'].setPosition([-3.2 + math.cos(ang) * 2.0, -0.02, -9.8 + math.sin(ang) * 1.8])
            origami_live['koi'].setEuler([math.degrees(-ang) + 90.0, 0.0, 0.0])

    except Exception as e:
        msg = str(e)
        if msg != state['last_err']:
            state['last_err'] = msg
            print('[ERR on_timer]:', msg)


vizact.ontimer(0, on_timer)