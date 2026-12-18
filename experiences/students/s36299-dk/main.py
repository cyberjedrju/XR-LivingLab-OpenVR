#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Проект: галерея — четыре комнаты, панели в стиле The Witness (main.py)
================================================================================

Главный модуль (main.py) — сцена, навигация и интерфейс панелей.
Логика головоломок — блок WITNESS LOGIC внутри этого же файла (чистый Python).
---------------------------------------------------
Четыре копии квадратной комнаты 10x10 м в ряд вдоль оси Z (шаг 14 м). Модель —
`assets/vr_gallery/VR_Gallery_doors.glb`: VR_Gallery.glb с двумя настоящими
проёмами в стенах +Z и -Z (создаётся tools/make_doors.py). Между комнатами —
прямые коридоры. В каждой комнате одна картина (по порядку: рассвет, день,
лунная ночь, ночь); головоломка рисуется поверх самой картины.

Механика The Witness — головоломки прямо на картинах:
  * подойдите к картине (около 2,5 м) и нажмите E — камера встанет перед ней,
    появится курсор; на картине видна сетка;
  * щёлкните ЛКМ по большому стартовому кружку — начнёт рисоваться линия;
  * двигайте мышь: линия сама идёт по сетке, можно возвращаться назад;
  * дойдя до выхода (хвостик на краю сетки), щёлкните ЛКМ ещё раз — решение
    проверяется. Верно — линия зеленеет, сетка исчезает (остаётся чистая картина)
    и открывается дверь в следующую комнату; неверно — линия краснеет и стирается.
    Щелчок вне выхода отменяет линию;
  * E или ESC — отойти от картины.
Правила и управление написаны на табличках на гранях постамента под картиной
(assets/plaque_N.png, делает tools/make_plaques.py).
Правила: 1 — просто дойти; 2 — пройти через все чёрные точки (на узлах и рёбрах);
3 — разделить линией квадраты разных цветов; 4 — всё вместе.
Двери закрыты, пока не решена головоломка предыдущей комнаты. Внешние двери
крайних комнат закрыты навсегда.

Управление: W/A/S/D — ходьба (любая раскладка), мышь — взгляд, E — головоломка,
HOME — на старт, ESC — отойти от картины / выход.
Отладка: XR_CHEAT=1 — клавиша N решает ближайшую головоломку; XR_TOP=1 — вид сверху.
Головоломки в режиме VR пока не поддерживаются (только Desktop).

Углы Эйлера в Vizard: [yaw, pitch, roll] = поворот вокруг Y, X, Z.

Запуск: Vizard 8 — открыть файл и F5.
"""

import math
import os
import random as _random
import sys
import steve
import time

import viz
import vizact
import vizcam
import vizinput
import vizshape

# Конфигурация
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

# ===== BEGIN WITNESS LOGIC (чистый Python, без Vizard; проверяется tools/test_witness.py) =====
# Линия рисуется от стартового кружка к выходу по узлам сетки. Правила:
#   * точки-шестиугольники (на узлах и рёбрах) — линия обязана через них пройти;
#   * квадраты двух цветов — линия должна разделить клетки разных цветов
#     (в каждой области между линиями — квадраты только одного цвета).
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def edge(a, b):
    """Неориентированное ребро сетки как отсортированная пара узлов."""
    return (a, b) if a <= b else (b, a)


class Puzzle(object):
    """Панель-лабиринт.

    w, h      — размер в клетках; узлы (i, j): 0<=i<=w, 0<=j<=h (j растёт вверх)
    starts    — стартовые узлы (большие кружки)
    ends      — [(узел, (dx, dy))]: выход и направление «хвостика» наружу
    hex_nodes — узлы, через которые линия ОБЯЗАНА пройти (чёрные точки)
    hex_edges — рёбра, которые линия ОБЯЗАНА пройти (точки на рёбрах)
    squares   — {(ci, cj): цвет}: клетки-квадраты; в каждой области, на которые
                линия делит панель, должен быть квадрат только одного цвета
    """

    def __init__(self, name, w, h, starts, ends, hex_nodes=(), hex_edges=(), squares=None):
        self.name = name
        self.w, self.h = w, h
        self.starts = [tuple(s) for s in starts]
        self.ends = [(tuple(n), tuple(d)) for n, d in ends]
        self.hex_nodes = set(tuple(n) for n in hex_nodes)
        self.hex_edges = set(edge(tuple(a), tuple(b)) for a, b in hex_edges)
        self.squares = dict(squares or {})

    def end_nodes(self):
        return [n for n, _d in self.ends]

    def in_grid(self, n):
        return 0 <= n[0] <= self.w and 0 <= n[1] <= self.h

    def neighbors(self, n):
        for dx, dy in DIRS:
            m = (n[0] + dx, n[1] + dy)
            if self.in_grid(m):
                yield m


def regions(p, path_edges):
    """Области клеток, на которые путь разрезает панель: список множеств клеток."""
    seen, out = set(), []
    for ci in range(p.w):
        for cj in range(p.h):
            if (ci, cj) in seen:
                continue
            comp, stack = set(), [(ci, cj)]
            seen.add((ci, cj))
            while stack:
                c = stack.pop()
                comp.add(c)
                x, y = c
                # сосед справа: разделяет вертикальное ребро (x+1,y)-(x+1,y+1)
                for nb, sep in (((x + 1, y), edge((x + 1, y), (x + 1, y + 1))),
                                ((x - 1, y), edge((x, y), (x, y + 1))),
                                ((x, y + 1), edge((x, y + 1), (x + 1, y + 1))),
                                ((x, y - 1), edge((x, y), (x + 1, y)))):
                    if 0 <= nb[0] < p.w and 0 <= nb[1] < p.h and nb not in seen \
                            and sep not in path_edges:
                        seen.add(nb)
                        stack.append(nb)
            out.append(comp)
    return out


def check(p, path):
    """Проверка решения. Возвращает (ok, причина)."""
    if len(path) < 2:
        return False, 'path too short'
    if path[0] not in p.starts:
        return False, 'not from a start'
    if path[-1] not in p.end_nodes():
        return False, 'not at an exit'
    if len(set(path)) != len(path):
        return False, 'self-crossing'
    pe = set()
    for a, b in zip(path, path[1:]):
        if abs(a[0] - b[0]) + abs(a[1] - b[1]) != 1 or not p.in_grid(b):
            return False, 'bad step'
        pe.add(edge(a, b))
    if not p.hex_nodes <= set(path):
        return False, 'missed hexagon (node)'
    if not p.hex_edges <= pe:
        return False, 'missed hexagon (edge)'
    if p.squares:
        for comp in regions(p, pe):
            cols = set(p.squares[c] for c in comp if c in p.squares)
            if len(cols) > 1:
                return False, 'squares of different colors are not separated'
    return True, 'ok'


def solve_all(p, limit=None):
    """Все решения (списки узлов). limit — остановиться после стольких решений."""
    sols = []
    ends = set(p.end_nodes())

    def dfs(path, seen):
        if limit is not None and len(sols) >= limit:
            return
        cur = path[-1]
        if cur in ends and check(p, path)[0]:
            sols.append(list(path))
        for m in p.neighbors(cur):
            if m not in seen:
                seen.add(m)
                path.append(m)
                dfs(path, seen)
                path.pop()
                seen.discard(m)

    for s in p.starts:
        dfs([s], {s})
    return sols


# --- Панели для четырёх комнат (порядок = порядок комнат) --------------------
PUZZLES = [
    # 1. Разминка: просто довести линию до выхода.
    Puzzle('1', 3, 3, [(0, 0)], [((3, 3), (0, 1))]),
    # 2. Точки на узлах и рёбрах: линию нужно провести через все.
    Puzzle('2', 4, 4, [(0, 0)], [((4, 4), (0, 1))],
           hex_nodes=[(0, 1), (1, 0), (4, 0), (4, 1), (4, 2), (4, 3)],
           hex_edges=[((0, 0), (0, 1)), ((0, 1), (1, 1)), ((2, 0), (3, 0)),
                      ((3, 1), (3, 2)), ((3, 1), (4, 1)), ((3, 3), (3, 4))]),
    # 3. Квадраты двух цветов: разделить цвета линией.
    Puzzle('3', 4, 4, [(0, 0)], [((4, 4), (0, 1))],
           squares={(3, 2): 'B', (3, 1): 'A', (1, 0): 'A', (3, 0): 'A', (2, 2): 'B',
                    (1, 1): 'B', (1, 3): 'A', (0, 1): 'B', (0, 3): 'A', (2, 3): 'A',
                    (0, 0): 'B', (2, 1): 'A'}),
    # 4. Всё вместе: точки и квадраты.
    Puzzle('4', 4, 4, [(0, 0)], [((4, 4), (0, 1))],
           hex_nodes=[(2, 4), (3, 1)],
           hex_edges=[((1, 3), (1, 4)), ((4, 1), (4, 2)), ((4, 2), (4, 3))],
           squares={(2, 2): 'B', (1, 2): 'A', (3, 1): 'A', (2, 0): 'A', (1, 3): 'A',
                    (1, 1): 'B', (3, 3): 'B'}),
]

# Эталонные решения (для чит-клавиши и тестов).
SOLUTIONS = [
    [(0, 0), (1, 0), (2, 0), (3, 0), (3, 1), (3, 2), (3, 3)],
    [(0, 0), (0, 1), (1, 1), (1, 0), (2, 0), (3, 0), (4, 0), (4, 1), (3, 1), (3, 2),
     (4, 2), (4, 3), (3, 3), (3, 4), (4, 4)],
    [(0, 0), (1, 0), (1, 1), (2, 1), (2, 2), (3, 2), (4, 2), (4, 3), (3, 3), (2, 3),
     (1, 3), (1, 2), (0, 2), (0, 3), (0, 4), (1, 4), (2, 4), (3, 4), (4, 4)],
    [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (4, 1), (4, 2), (4, 3), (3, 3), (3, 2),
     (3, 1), (2, 1), (1, 1), (0, 1), (0, 2), (0, 3), (0, 4), (1, 4), (1, 3), (1, 2),
     (2, 2), (2, 3), (2, 4), (3, 4), (4, 4)],
]
# ===== END WITNESS LOGIC =====

import types
witness = types.SimpleNamespace(DIRS=DIRS, PUZZLES=PUZZLES, SOLUTIONS=SOLUTIONS,
                                check=check, solve_all=solve_all)

AUTOTEST = os.environ.get('XR_AUTOTEST', '0') == '1'
AUTOTEST_SECONDS = float(os.environ.get('XR_AUTOTEST_SECONDS', '10'))
CHEAT = os.environ.get('XR_CHEAT', '0') == '1'
LOG_PATH = os.path.join(PROJECT_DIR, 'test_log.txt')
WALL_START = time.monotonic()

# Планировка (размеры сняты с модели VR_Gallery.glb)
ROOM_HALF = 5.0                   # комната — квадрат 10x10 м, стены на ±5 м
ROOM_H = 5.05                     # высота потолка модели
ROOM_ZS = [-21.0, -7.0, 7.0, 21.0]   # центры комнат вдоль Z (между комнатами 4 м)
N_ROOMS = len(ROOM_ZS)
DOOR_HALF = 0.648                 # половина ширины проёма (внутри рамы)
DOOR_H = 1.949                    # высота проёма
FRAME_OUT = 5.061                 # на сколько рама выступает наружу от центра комнаты
PEDESTAL_HALF = 0.68              # пьедестал в центре: квадрат 1,36 x 1,36 м
WALK_MARGIN = 0.5                 # отступ игрока от стены комнаты
PLAYER_R = 0.25                   # «радиус» игрока в проёме и коридоре
FOV = 60.0                        # вертикальный угол обзора

VIEW_POS = [0.0, 1.6, ROOM_ZS[0] - 3.5]   # старт в первой комнате, взгляд на дверь в +Z
VIEW_YAW = float(os.environ.get('XR_YAW0', '0'))  # поворот старта (для проверок)

# Состояние прохождения
solved = [False] * N_ROOMS           # панель комнаты решена
gate_open = [False] * (N_ROOMS - 1)  # дверь из комнаты i в комнату i+1 открыта


def log(msg):
    """Лог в test_log.txt (всегда) + консоль."""
    line = '[w%6.1f] %s' % (time.monotonic() - WALL_START, msg)
    print(line)
    try:
        with open(LOG_PATH, 'a', encoding='utf-8') as fh:
            fh.write(line + '\n')
    except OSError:
        pass


def _in_bounds(p):
    """Можно ли стоять в точке p: в комнате (мимо пьедестала) или в открытом коридоре."""
    x, z = p[0], p[2]
    walk = ROOM_HALF - WALK_MARGIN
    ped = PEDESTAL_HALF + 0.3
    for _zc in ROOM_ZS:
        dz = z - _zc
        if abs(x) <= walk and abs(dz) <= walk and not (abs(x) < ped and abs(dz) < ped):
            return True
    if abs(x) <= DOOR_HALF - PLAYER_R:
        for _i, (_a, _b) in enumerate(zip(ROOM_ZS, ROOM_ZS[1:])):
            # коридор заходит в комнаты на 1 м, чтобы области перекрывались;
            # пока дверь закрыта, в коридор попасть нельзя
            if gate_open[_i] and _a + ROOM_HALF - 1.0 <= z <= _b - ROOM_HALF + 1.0:
                return True
    return False


# Стартовая позиция (Desktop): XR_POS0 — переопределение для проверок.
START_POS = list(VIEW_POS)
_p0 = os.environ.get('XR_POS0')
if _p0:
    _sx, _sz = [float(v) for v in _p0.split(',')]
    START_POS = [_sx, 1.6, _sz]
if not _in_bounds(START_POS):
    log('XR_POS0 вне допустимой области, беру стандартный старт')
    START_POS = list(VIEW_POS)

# Стартовый экран
def start_display():
    if AUTOTEST:
        choice = 0  # пропускаем окно выбора в автотесте
    else:
        choice = vizinput.choose('Display mode / Tryb wyswietlania',
                                 ['Desktop / Monitor', 'VR / Gogle (OpenXR)'])
    viz.setMultiSample(4)
    viz.setOption('viz.default_key.quit', 0)
    viz.go()
    hmd = None
    if choice == 1:
        try:
            import openxr
            # действия стиков регистрируем вручную (см. VR-секцию внизу файла)
            openxr.config.AssignDefaultInputActions = False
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
            # стартовую точку в VR задаёт совмещение сцены с START_POS
            # (первый кадр vr_update): позиция камеры = голова минус сдвиг сцены
            log('VR / Gogle: OpenXR')
            return ('VR', openxr, client, hmd, link)
        except Exception as exc:
            if hmd is not None:
                try:
                    hmd.remove()
                except Exception:
                    pass
            log('VR failed; desktop fallback / Blad VR; tryb desktop: %s' % exc)
    viz.mouse.setOverride(viz.ON)
    viz.MainView.setPosition(VIEW_POS)
    log('Desktop / Monitor')
    return ('DESKTOP', None, None, None, None)


display = start_display()
mode = display[0]

# Навигация (Desktop) — паттерн дема The Pit
_RU_WASD = {'\u0446': 'w', '\u0444': 'a', '\u044b': 's', '\u0432': 'd'}

class GalleryWalk(vizcam.WalkNavigate):
    """Ходьба W/A/S/D, устойчивая к раскладке клавиатуры (PL/EN/RU)."""

    def _camKeyDown(self, e):
        ch = e.key.lower()
        self._checkKey(_RU_WASD.get(ch, ch), True)

    def _camKeyUp(self, e):
        ch = e.key.lower()
        self._checkKey(_RU_WASD.get(ch, ch), False)

walk_view = None
nav = None
man = None
_last_ok = list(START_POS)   # последняя допустимая позиция (для скольжения у стен)

# Режим панели: номер панели, с которой работает игрок (None — обычная ходьба)
puzzle_idx = None
_cam_pos = [0.0, 1.6, 0.0]   # поза камеры перед картиной
_cam_yaw = 0.0
_saved_pose = None           # поза навигатора до входа в панель


def _remove_nav():
    """Снять навигатор (на время работы с панелью мышь должна быть свободна)."""
    global man
    if man is not None:
        try:
            man.remove()
        except Exception as exc:
            log('nav remove: %s' % exc)
        man = None


def _make_nav():
    """Создать навигатор заново (как при старте)."""
    global nav, man
    nav = GalleryWalk()
    man = vizcam.Manager(view=walk_view, handler=nav)
    walk_view.camera = nav
    walk_view.manager = man


if mode == 'DESKTOP':
    # Скрытый вид-навигатор; MainView каждый кадр следует за ним (The Pit).
    vizcam.AUTO_REGISTER = 0
    walk_view = viz.addView()
    walk_view.eyeheight(0)
    _make_nav()
    walk_view.addRemoveCallback(_remove_nav)
    walk_view.setPosition(START_POS)
    walk_view.setEuler([VIEW_YAW, 0, 0])  # [yaw, pitch, roll]: взгляд в +Z
    if os.environ.get('XR_TOP') == '1':  # временный вид сверху для отладки планировки
        walk_view.setPosition([0.0, 60.0, 0.0])
        walk_view.setEuler([0.0, 90.0, 0.0])  # pitch +90 — взгляд вниз
    viz.fov(FOV)  # широкий обзор
    log('nav: старт %s' % (walk_view.getPosition(),))
    viz.mouse.setVisible(False)  # как в The Pit: курсор скрыт

    tracker_view = walk_view

    def _follow_tracker():
        global _last_ok
        if puzzle_idx is not None:
            # у панели камера неподвижна, нужен только курсор
            viz.MainView.setPosition(_cam_pos)
            viz.MainView.setEuler([_cam_yaw, 0.0, 0.0])   # взгляд на картину
            return
        # Коллизии: только комнаты и открытые коридоры. При выходе за границу
        # пробуем сохранить одну из координат — игрок скользит вдоль стены.
        p = list(tracker_view.getPosition())
        if os.environ.get('XR_TOP') != '1' and not _in_bounds(p):
            for _cand in ([p[0], p[1], _last_ok[2]], [_last_ok[0], p[1], p[2]]):
                if _in_bounds(_cand):
                    p = _cand
                    break
            else:
                p = [_last_ok[0], p[1], _last_ok[2]]
            tracker_view.setPosition(p)
        _last_ok = p
        viz.MainView.setPosition(tracker_view.getPosition())
        viz.MainView.setQuat(tracker_view.getQuat())

    vizact.ontimer(0, _follow_tracker)
    viz.MainView.setPosition(START_POS)


def home():
    """HOME — вернуться на старт: позиция и взгляд как в начале."""
    global _vr_ready
    if puzzle_idx is not None:
        leave_puzzle()
    if mode == 'VR' and vr_world is not None:
        _vr_ready = False                 # перепривязка сцены к голове на следующем кадре
        _stick_move[:] = [0.0, 0.0]
        _stick_turn[:] = [0.0, 0.0]
        log('VR: сброс на старт')
        return
    if walk_view is not None:
        walk_view.setPosition(START_POS)
        walk_view.setEuler([VIEW_YAW, 0, 0])
        _last_ok[:] = START_POS

# Сцена

viz.clearcolor(0.012, 0.012, 0.02)
viz.MainView.getHeadLight().disable()


def _rot(node, r):
    """Поворот узла углами Эйлера [yaw, pitch, roll]: имя метода зависит от типа узла."""
    for _meth in ('setEuler', 'setRotation', 'rotation'):
        _fn = getattr(node, _meth, None)
        if _fn is not None:
            _fn(r)
            return
    raise AttributeError('нет метода поворота у узла %r' % node)


def box(size, pos, color, lighting=True, rot=None):
    node = vizshape.addBox(size=size)
    node.setPosition(pos)
    if rot:
        _rot(node, rot)
    node.color(color)
    if not lighting:
        node.disable(viz.LIGHTING)
    return node


GLB_DIR = os.path.join(PROJECT_DIR, 'assets', 'vr_gallery')
GLB = os.path.join(GLB_DIR, 'VR_Gallery_doors.glb')
if not os.path.exists(GLB):
    log('НЕТ %s — беру исходную модель: двери в ней нарисованные, '
        'пройти из комнаты в комнату нельзя. Запустите tools/make_doors.py.' % GLB)
    GLB = os.path.join(GLB_DIR, 'VR_Gallery.glb')

# Копии комнаты в ряд вдоль Z, без поворотов: в каждой есть проёмы
# в стенах +Z и -Z (x = 0), поэтому двери соседних комнат смотрят друг на друга.
for _zc in ROOM_ZS:
    _room = viz.addChild(GLB)
    _room.setPosition([0.0, 0.0, _zc])
    _room.disable(viz.LIGHTING)   # свет модели запечён в текстурах
log('rooms: %s, шаг центров %s м, длина коридора %s м'
    % (N_ROOMS, ROOM_ZS[1] - ROOM_ZS[0], ROOM_ZS[1] - ROOM_ZS[0] - FRAME_OUT * 2))

# Коридоры: прямой проход от рамы одной двери до рамы другой.
FLOOR_COL = (0.140, 0.100, 0.075)
CEIL_COL = (0.050, 0.050, 0.060)
WALL_COL = (0.100, 0.095, 0.105)
CORR_W = 2 * DOOR_HALF            # внутренняя ширина коридора = ширина проёма

for _a, _b in zip(ROOM_ZS, ROOM_ZS[1:]):
    _z0 = _a + FRAME_OUT          # конец рамы первой двери
    _z1 = _b - FRAME_OUT          # начало рамы второй двери
    _zm = (_z0 + _z1) / 2
    _len = _z1 - _z0
    # пол чуть заходит под рамы, верх чуть ниже пола комнаты (без z-fighting)
    box([CORR_W + 0.15, 0.06, _len + 0.2], [0.0, -0.033, _zm], FLOOR_COL)
    box([CORR_W + 0.3, 0.06, _len], [0.0, DOOR_H + 0.021, _zm], CEIL_COL)
    for _sx in (-1, 1):
        box([0.15, DOOR_H + 0.05, _len],
            [_sx * (DOOR_HALF - 0.008 + 0.075), (DOOR_H + 0.05) / 2 - 0.003, _zm], WALL_COL)

    # Свет в коридоре + видимый светящийся плафон под потолком.
    _fill = viz.addPointLight()
    _fill.position(0.0, 1.6, _zm)
    _fill.color([0.60, 0.58, 0.62])
    _fill.intensity(1.4)
    box([0.4, 0.03, 0.9], [0.0, DOOR_H - 0.03, _zm], (1.0, 0.90, 0.70), lighting=False)

# Двери-створки. Створка повторяет вид двери из модели (светлая, с ручками).
LEAF_COL = (0.86, 0.80, 0.78)
DARK_COL = (0.04, 0.04, 0.04)


def door_leaf(zc, s):
    """Створка в проёме комнаты zc на стороне s (+1 — стена +Z, -1 — стена -Z).
    Возвращает список [(узел, базовая позиция)], чтобы створку можно было опустить."""
    parts = []

    def add(size, pos, col):
        parts.append((box(size, pos, col, lighting=False), list(pos)))

    add([2 * DOOR_HALF + 0.004, DOOR_H, 0.03], [0.0, DOOR_H / 2, zc + s * 5.02], LEAF_COL)
    add([0.012, DOOR_H, 0.02], [0.0, DOOR_H / 2, zc + s * 4.998], DARK_COL)
    for _hx in (-0.09, 0.09):
        add([0.12, 0.016, 0.014], [_hx, 1.0, zc + s * 4.964], DARK_COL)
    return parts


# Внешние двери крайних комнат закрыты навсегда.
door_leaf(ROOM_ZS[0], -1)
door_leaf(ROOM_ZS[-1], 1)

# Двери из комнаты i в комнату i+1: закрыты, пока не решена панель комнаты i.
gates = []   # {'parts': [...], 't': 0..1, 'state': 'closed'|'opening'|'open'}
for _i in range(N_ROOMS - 1):
    gates.append({'parts': door_leaf(ROOM_ZS[_i], 1), 't': 0.0, 'state': 'closed'})
GATE_OPEN_TIME = 2.0    # секунд на опускание створки в пол


def open_gate(i):
    if gates[i]['state'] == 'closed':
        gates[i]['state'] = 'opening'


def update_gates(dt):
    for i, g in enumerate(gates):
        if g['state'] != 'opening':
            continue
        g['t'] = min(1.0, g['t'] + dt / GATE_OPEN_TIME)
        e = g['t'] * g['t'] * (3.0 - 2.0 * g['t'])      # плавный старт и остановка
        dy = -(DOOR_H + 0.1) * e                        # створка уходит под пол
        for node, base in g['parts']:
            node.setPosition([base[0], base[1] + dy, base[2]])
        if g['t'] >= 1.0:
            g['state'] = 'open'
            gate_open[i] = True
            log('gate %d open' % i)

# Картины: по одной в каждой комнате, в центре, над пьедесталом. Порядок —
# рассвет, день, лунная ночь, ночь. Картина — это узел-группа: холст и
# головоломка поверх него вращаются вместе и всегда повёрнуты к игроку
# (только yaw — см. face_player ниже). Размеры: (файл, отношение сторон,
# макс. ширина, макс. высота).
ASSETS = os.path.join(PROJECT_DIR, 'assets')
LIGHT_Y = 4.30          # высота светильника: у потолка комнаты
PAINT_Y = 1.6           # высота центра картины
PAINTINGS = [
    ('swit.jpg', 1536 / 1133.0, 1.5, 1.25),       # Turner — рассвет
    ('wedrowiec.jpg', 1249 / 1600.0, 1.5, 1.25),  # Friedrich — день, туман
    ('ksiezyc.jpg', 1600 / 1282.0, 1.5, 1.25),    # Friedrich — луна
    ('nokturn.jpg', 1124 / 1485.0, 1.5, 1.25),    # Whistler — ночь
]

# Лицевая сторона vizshape.addQuad смотрит в -Z (QUAD_FRONT_Z = -1). Если картина
# видна зеркально или пропадает — поставьте +1.0: поворот картины, табличек и
# сетки головоломки пересчитается сам.
QUAD_FRONT_Z = -1.0
CANVAS_YAW_OFFSET = 180.0 if QUAD_FRONT_Z < 0 else 0.0


def _attach(node, parent):
    """Сделать node потомком parent (позицию задавать ПОСЛЕ этого вызова)."""
    try:
        node.setParent(parent)
    except AttributeError:
        node.parent(parent)


paintings = []          # {'group', 'zc', 'w', 'h'}
for _zc, (_fname, _asp, _mw, _mh) in zip(ROOM_ZS, PAINTINGS):
    _w = min(_mw, _mh * _asp)
    _h = _w / _asp
    _group = viz.addGroup()
    _group.setPosition([0.0, PAINT_Y, _zc])
    _canvas = vizshape.addQuad(size=[_w, _h])
    _attach(_canvas, _group)
    _canvas.setPosition([0.0, 0.0, 0.0])
    _canvas.texture(viz.addTexture(os.path.join(ASSETS, _fname)))
    # Картина светится сама: видна в тёмном зале и не зависит от ламп.
    _canvas.disable(viz.LIGHTING)
    # Светильник над картиной и прожектор вниз, пятном на пол.
    _sl = viz.addSpotLight(spread=35.0)
    _sl.position(0.0, LIGHT_Y, _zc)
    _sl.direction(0.0, -1.0, 0.0)
    _sl.color([1.0, 0.93, 0.80])
    _sl.intensity(2.2)
    _sl.setSpotPenumbra(0.5)
    box([0.36, 0.05, 0.09], [0.0, LIGHT_Y, _zc], (1.0, 0.87, 0.62), lighting=False)
    paintings.append({'group': _group, 'zc': _zc, 'w': _w, 'h': _h})
log('paintings: %s' % len(paintings))

# Таблички с правилами на четырёх гранях постамента под картиной
# (assets/plaque_N.png делает tools/make_plaques.py).
PED_FACE = PEDESTAL_HALF + 0.004        # табличка чуть впереди грани
PLAQUE_W, PLAQUE_H, PLAQUE_Y = 0.90, 0.45, 0.38
for _zc, _n in zip(ROOM_ZS, range(1, N_ROOMS + 1)):
    _tex_path = os.path.join(ASSETS, 'plaque_%d.png' % _n)
    if not os.path.exists(_tex_path):
        log('нет таблички %s (tools/make_plaques.py)' % _tex_path)
        continue
    _tex = viz.addTexture(_tex_path)
    for _nx, _nz in ((0, -1), (0, 1), (1, 0), (-1, 0)):     # наружная нормаль грани
        _q = vizshape.addQuad(size=[PLAQUE_W, PLAQUE_H])
        _q.texture(_tex)
        _q.disable(viz.LIGHTING)
        _q.setPosition([_nx * PED_FACE, PLAQUE_Y, _zc + _nz * PED_FACE])
        _yaw = math.degrees(math.atan2(-_nx, -_nz)) + (0.0 if QUAD_FRONT_Z < 0 else 180.0)
        _rot(_q, [_yaw, 0.0, 0.0])


def face_player(_t):
    # Разворачивает каждую картину (вместе с головоломкой) к игроку вокруг Y.
    # В Vizard yaw — ПЕРВЫЙ элемент [yaw, pitch, roll].
    px, _py, pz = player_model_pos()      # в VR — голова в координатах сцены
    for _p in paintings:
        _yaw = math.degrees(math.atan2(px, pz - _p['zc'])) + CANVAS_YAW_OFFSET
        _rot(_p['group'], [_yaw, 0.0, 0.0])

# ==============================================================================
# Головоломки в стиле The Witness — прямо на картинах
# ==============================================================================
PUZZLE_DIST = 1.3        # расстояние от камеры до картины в режиме решения
CELL_MAX = 0.22          # максимальный шаг сетки, м (по умолчанию подгоняется под картину)
EDGE_PAD = 0.14          # поле от края картины до сетки
OUTLINE = 0.010          # тёмная обводка линий — чтобы читались на любом фоне

OUTLINE_COL = (0.02, 0.02, 0.03)
MAZE_COL = (0.88, 0.91, 0.93)
PATH_COL = (0.10, 0.80, 0.95)
OK_COL = (0.35, 1.00, 0.45)
FAIL_COL = (1.00, 0.20, 0.20)
HEX_COL = (0.02, 0.02, 0.02)
SQUARE_COLS = {'A': (1.0, 0.55, 0.10), 'B': (0.60, 0.35, 1.0)}

NEAR_R = 2.6             # игрок «у картины»: ближе этого расстояния до её центра


class PanelUI(object):
    """Головоломка на картине: рисует сетку и линию игрока, принимает ввод мыши.

    Элементы — потомки группы картины, поэтому поворачиваются вместе с ней.
    Локальные координаты панели: u — вправо, v — вверх (с точки зрения игрока).
    """

    def __init__(self, idx, painting, puzzle):
        self.idx, self.zc, self.group, self.p = idx, painting['zc'], painting['group'], puzzle
        p = puzzle
        self.cell = min(CELL_MAX,
                        (painting['w'] - 2 * EDGE_PAD) / p.w,
                        (painting['h'] - 2 * EDGE_PAD) / p.h)
        self.lw = 0.2 * self.cell            # толщина линии
        self.start_r = 0.38 * self.cell      # радиус стартового кружка
        self.stub = 0.45 * self.cell         # длина хвостика выхода
        self.state = 'idle'                  # idle | drawing | failing | solved
        self.path = []
        self.pts = []
        self.cur_dir = None
        self.timer = 0.0
        self.leave_at = None
        self.start_dots = []
        self.overlay = []                    # всё, что скрывается после решения
        o, lw, c = OUTLINE, self.lw, self.cell
        # линии лабиринта: сначала тёмная обводка (ниже), потом светлая заливка
        for i in range(p.w + 1):
            for j in range(p.h + 1):
                if i < p.w:
                    u, v = self.mid((i, j), (i + 1, j))
                    self._pbox(u, v, c + lw + 2 * o, lw + 2 * o, 0.004, OUTLINE_COL)
                    self._pbox(u, v, c + lw, lw, 0.007, MAZE_COL)
                if j < p.h:
                    u, v = self.mid((i, j), (i, j + 1))
                    self._pbox(u, v, lw + 2 * o, c + lw + 2 * o, 0.004, OUTLINE_COL)
                    self._pbox(u, v, lw, c + lw, 0.007, MAZE_COL)
        # выходы: хвостики наружу
        for n, (dx, dy) in p.ends:
            u, v = self.pos(n)
            su = self.stub + lw if dx else lw
            sv = self.stub + lw if dy else lw
            cu, cv = u + dx * self.stub / 2, v + dy * self.stub / 2
            self._pbox(cu, cv, su + 2 * o if dx else lw + 2 * o,
                       sv + 2 * o if dy else lw + 2 * o, 0.004, OUTLINE_COL)
            self._pbox(cu, cv, su, sv, 0.007, MAZE_COL)
        # стартовые кружки
        for n in p.starts:
            u, v = self.pos(n)
            self._dot(self.start_r + o, u, v, 0.005, OUTLINE_COL)
            self.start_dots.append(self._dot(self.start_r, u, v, 0.008, MAZE_COL))
        # квадраты (клетки)
        for (ci, cj), col in p.squares.items():
            u, v = self.cell_pos(ci, cj)
            s = 0.38 * c
            self._pbox(u, v, s + 2 * o, s + 2 * o, 0.005, OUTLINE_COL)
            self._pbox(u, v, s, s, 0.006, SQUARE_COLS[col])
        # чёрные точки на узлах и рёбрах
        r = 0.15 * c
        for n in p.hex_nodes:
            u, v = self.pos(n)
            self._dot(r + 0.006, u, v, 0.012, MAZE_COL)
            self._dot(r, u, v, 0.014, HEX_COL)
        for a, b in p.hex_edges:
            u, v = self.mid(a, b)
            self._dot(r + 0.006, u, v, 0.012, MAZE_COL)
            self._dot(r, u, v, 0.014, HEX_COL)
        # пул отрезков для линии игрока
        self.pool = []
        for _k in range((p.w + 1) * (p.h + 1) + 3):
            seg = self._pbox(0.0, 0.0, 1.0, 1.0, 0.010, PATH_COL, track=False)
            seg.visible(viz.OFF)
            self.pool.append(seg)

    # --- геометрия ----------------------------------------------------------
    def pos(self, n):
        return ((n[0] - self.p.w / 2.0) * self.cell, (n[1] - self.p.h / 2.0) * self.cell)

    def mid(self, a, b):
        ua, va = self.pos(a)
        ub, vb = self.pos(b)
        return ((ua + ub) / 2.0, (va + vb) / 2.0)

    def cell_pos(self, ci, cj):
        return ((ci + 0.5 - self.p.w / 2.0) * self.cell, (cj + 0.5 - self.p.h / 2.0) * self.cell)

    @staticmethod
    def local(u, v, depth):
        """(u, v, глубина перед картиной) -> локальные координаты группы картины."""
        return [-QUAD_FRONT_Z * u, v, QUAD_FRONT_Z * depth]

    def _pbox(self, u, v, su, sv, depth, color, thick=0.002, track=True):
        node = vizshape.addBox(size=[su, sv, thick])
        _attach(node, self.group)
        node.setPosition(self.local(u, v, depth))
        node.color(color)
        node.disable(viz.LIGHTING)
        if track:
            self.overlay.append(node)
        return node

    def _dot(self, radius, u, v, depth, color):
        """Плоская «точка»: сфера, сплюснутая вдоль оси глубины."""
        node = vizshape.addSphere(radius=radius)
        _attach(node, self.group)
        node.setPosition(self.local(u, v, depth))
        node.setScale([1.0, 1.0, 0.1])
        node.color(color)
        node.disable(viz.LIGHTING)
        self.overlay.append(node)
        return node

    def hide_overlay(self):
        """Решённая головоломка исчезает — остаётся чистая картина."""
        for node in self.overlay + self.pool:
            node.visible(viz.OFF)

    # --- линия игрока -------------------------------------------------------
    def _set_color(self, color):
        for seg in self.pool:
            seg.color(color)
        for dot in self.start_dots:
            dot.color(color)

    def render(self, pts):
        """Рисует ломаную pts (список (u, v) вдоль осей) отрезками из пула."""
        self.pts = list(pts)
        k = 0
        for a, b in zip(pts, pts[1:]):
            if k >= len(self.pool):
                break
            su = abs(b[0] - a[0]) + self.lw
            sv = abs(b[1] - a[1]) + self.lw
            seg = self.pool[k]
            seg.setPosition(self.local((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0, 0.010))
            seg.setScale([su, sv, 1.0])
            seg.visible(viz.ON)
            k += 1
        for seg in self.pool[k:]:
            seg.visible(viz.OFF)

    def clear(self):
        self.path = []
        self.cur_dir = None
        self.state = 'idle'
        self.render([])
        for dot in self.start_dots:
            dot.color(MAZE_COL)

    def show_path(self, path, color):
        """Показать готовый путь (чит-клавиша)."""
        self._set_color(color)
        self.render([self.pos(n) for n in path])

    # --- ввод ---------------------------------------------------------------
    def click(self, mu, mv):
        p = self.p
        if self.state == 'idle':
            for n in p.starts:
                u, v = self.pos(n)
                if math.hypot(mu - u, mv - v) <= self.start_r + 0.03:
                    self.path = [n]
                    self.cur_dir = None
                    self.state = 'drawing'
                    self._set_color(PATH_COL)
                    self.update(mu, mv)
                    return
        elif self.state == 'drawing':
            cur = self.path[-1]
            if cur in p.end_nodes() and len(self.path) > 1:
                ok, why = witness.check(p, self.path)
                log('panel %d: %s (%s)' % (self.idx + 1, 'OK' if ok else 'wrong', why))
                if ok:
                    self.state = 'solved'
                    self._set_color(OK_COL)
                    self.leave_at = time.monotonic() + 1.2
                    on_solved(self.idx)
                else:
                    self.state = 'failing'
                    self.timer = 0.7
                    self._set_color(FAIL_COL)
            else:
                self.clear()    # щелчок вне выхода отменяет линию

    def update(self, mu, mv):
        """Ведёт линию за курсором (mu, mv — позиция курсора в координатах панели)."""
        if self.state != 'drawing':
            return
        p, cell = self.p, self.cell
        cur = self.path[-1]
        cu, cv = self.pos(cur)
        prev = self.path[-2] if len(self.path) > 1 else None
        du, dv = mu - cu, mv - cv
        best = None
        scores = {}
        for dx, dy in witness.DIRS:
            n = (cur[0] + dx, cur[1] + dy)
            if not p.in_grid(n) or (n in self.path and n != prev):
                continue
            d = du * dx + dv * dy
            if d > 0:
                scores[(dx, dy)] = d
                if best is None or d > best[0]:
                    best = (d, (dx, dy), n)
        # небольшой гистерезис: не дёргаться между двумя направлениями по диагонали
        if best is not None and self.cur_dir in scores and scores[self.cur_dir] >= 0.7 * best[0]:
            dd = self.cur_dir
            best = (scores[dd], dd, (cur[0] + dd[0], cur[1] + dd[1]))
        pts = [self.pos(n) for n in self.path]
        if best is None:
            self.cur_dir = None
            tip = 0.0
        else:
            d, (dx, dy), n = best
            self.cur_dir = (dx, dy)
            tip = min(d, cell)
            if tip >= cell * 0.92:           # дошли до соседнего узла — фиксируем
                if n == prev:
                    self.path.pop()          # шаг назад: линия сматывается
                else:
                    self.path.append(n)
                self.cur_dir = None
                pts = [self.pos(m) for m in self.path]
                tip = 0.0
            else:
                head = (cu + dx * tip, cv + dy * tip)
                if n == prev:
                    pts = [self.pos(m) for m in self.path[:-1]] + [head]
                else:
                    pts = pts + [head]
        # у выхода линия продолжается хвостиком наружу
        if tip < 0.02 * cell / 0.2 and self.path[-1] in p.end_nodes():
            for n, (dx, dy) in p.ends:
                if n == self.path[-1]:
                    u, v = self.pos(n)
                    pts = pts + [(u + dx * self.stub * 0.6, v + dy * self.stub * 0.6)]
        self.render(pts)

    def tick(self, dt):
        if self.state == 'failing':
            self.timer -= dt
            if self.timer <= 0:
                self.clear()


panels = [PanelUI(_i, _p, _pz) for _i, (_p, _pz) in enumerate(zip(paintings, witness.PUZZLES))]
log('panels: %d' % len(panels))

# Для решённой панели (чит-клавиша) — готовый путь из эталона
def force_solve(i):
    pan = panels[i]
    if pan.state == 'solved':
        return
    pan.state = 'solved'
    pan.show_path(witness.SOLUTIONS[i], OK_COL)
    on_solved(i)
    if puzzle_idx != i:
        pan.hide_overlay()


# --- Подсказки на экране -------------------------------------------------------
try:
    hud = viz.addText('', parent=viz.SCREEN, pos=[0.5, 0.10, 0])
    hud.alignment(viz.ALIGN_CENTER_BOTTOM)
    hud.fontSize(26)
    hud.color(viz.WHITE)
    hud.visible(viz.OFF)
except Exception as _exc:
    hud = None
    log('HUD недоступен: %s' % _exc)
hud_until = 0.0     # до какого момента показывать сообщение (monotonic)
hud_text = ''


def say(msg, seconds=3.5):
    global hud_until, hud_text
    hud_text = msg
    hud_until = time.monotonic() + seconds
    _hud_show(msg)


def _hud_show(msg):
    if hud is None:
        return
    if msg:
        hud.message(msg)
        hud.visible(viz.ON)
    else:
        hud.visible(viz.OFF)


def on_solved(i):
    """Панель i решена: открыть дверь дальше (или закончить галерею)."""
    solved[i] = True
    if i < N_ROOMS - 1:
        open_gate(i)
        say('Solved - the door is opening / Rozwiazane - drzwi sie otwieraja', 5.0)
    else:
        say('Gallery complete! / Galeria ukonczona!', 10.0)
    log('solved: %s' % solved)


# --- Вход в режим панели / выход -----------------------------------------------
def nearest_panel():
    """Номер панели (картины), около которой стоит игрок, либо None."""
    if puzzle_idx is not None:
        return None
    px, _py, pz = player_model_pos()
    for i, zc in enumerate(ROOM_ZS):
        if math.hypot(px, pz - zc) <= NEAR_R:
            return i
    return None


_trap_prev = None


def enter_puzzle(i):
    global puzzle_idx, _cam_pos, _cam_yaw, _saved_pose, _trap_prev
    if mode == 'VR':
        # в VR камера привязана к голове: камеру и навигатор не трогаем —
        # игрок рисует лучом правого контроллера прямо у картины
        puzzle_idx = i
        _hud_show('VR: trigger - draw line, stick click - back / Spust - linia')
        log('enter panel %d (VR)' % (i + 1))
        return
    _saved_pose = (list(walk_view.getPosition()), list(walk_view.getQuat()))
    # камера встаёт перед картиной на линии «картина -> игрок»
    px, _py, pz = viz.MainView.getPosition()
    dx, dz = px, pz - ROOM_ZS[i]
    n = math.hypot(dx, dz) or 1.0
    dx, dz = dx / n, dz / n
    _cam_pos = [dx * PUZZLE_DIST, PAINT_Y, ROOM_ZS[i] + dz * PUZZLE_DIST]
    _cam_yaw = math.degrees(math.atan2(-dx, -dz))
    _remove_nav()                         # навигатор не должен забирать мышь
    try:
        _trap_prev = viz.mouse.getTrap()
    except Exception:
        _trap_prev = None
    viz.mouse.setTrap(viz.OFF)
    viz.mouse.setVisible(True)
    puzzle_idx = i
    _hud_show('LMB: start circle, then exit - E / ESC: back  (LPM: start, potem wyjscie - E: wroc)')
    log('enter panel %d' % (i + 1))


def leave_puzzle():
    global puzzle_idx
    if puzzle_idx is None:
        return
    pan = panels[puzzle_idx]
    if pan.state in ('drawing', 'failing'):
        pan.clear()
    if pan.state == 'solved':
        pan.hide_overlay()                # решено — убираем сетку, остаётся картина
    pan.leave_at = None
    puzzle_idx = None
    if mode == 'DESKTOP':
        _make_nav()                       # вернуть ходьбу и мышь-взгляд
        walk_view.setPosition(_saved_pose[0])
        walk_view.setQuat(_saved_pose[1])
        if _trap_prev is not None:
            try:
                viz.mouse.setTrap(_trap_prev)
            except Exception:
                pass
        viz.mouse.setVisible(False)
    _hud_show('')
    log('leave panel')


def interact():
    """Клавиша E (Desktop) / триггер (VR): подойти к панели / отойти от неё."""
    if puzzle_idx is not None:
        leave_puzzle()
        return
    i = nearest_panel()
    if i is not None:
        enter_puzzle(i)


def cheat_solve():
    if not CHEAT:
        return
    i = puzzle_idx if puzzle_idx is not None else nearest_panel()
    if i is not None:
        force_solve(i)


# Окно -> координаты панели. Камера смотрит на панель по нормали, поэтому
# положение курсора переводится в метры на плоскости панели через FOV.
def mouse_uv():
    mx, my = viz.mouse.getPosition(viz.WINDOW_NORMALIZED)[:2]
    try:
        w, h = viz.MainWindow.getSize(viz.WINDOW_PIXELS)[:2]
        aspect = float(w) / float(h)
    except Exception:
        aspect = 16.0 / 9.0
    plane_h = 2.0 * PUZZLE_DIST * math.tan(math.radians(FOV) / 2.0)
    return (mx - 0.5) * plane_h * aspect, (my - 0.5) * plane_h


def on_left_click():
    if puzzle_idx is not None:
        mu, mv = mouse_uv()
        panels[puzzle_idx].click(mu, mv)

# Пыль в воздухе (слегка мерцающие точки) — в каждой комнате
DUST_N = 14
dust = []
_dust_rng = _random.Random(7)
for _zc in ROOM_ZS:
    for _ in range(DUST_N):
        node = vizshape.addQuad(size=[0.02, 0.02])
        node.disable(viz.LIGHTING)
        node.color(0.90, 0.82, 0.62)
        _ang = _dust_rng.uniform(0, math.tau)
        _rad = _dust_rng.uniform(0.4, 2.3)
        dust.append({
            'node': node,
            'x': _rad * math.sin(_ang),
            'y': _dust_rng.uniform(1.9, 2.6),
            'z': _zc + _rad * math.cos(_ang),
            'phase': _dust_rng.uniform(0, math.tau),
        })


def update_dust(t):
    for d in dust:
        ph = d['phase']
        d['node'].setPosition([d['x'] + 0.10 * math.sin(0.13 * t + ph),
                               d['y'] + 0.12 * math.sin(0.09 * t + 2.0 * ph),
                               d['z'] + 0.08 * math.sin(0.11 * t + ph)])

# =============================================================================
#  VR: перемещение контроллерами, якорные повороты, лучевое взаимодействие,
#  границы
#
#  Вся сцена лежит под одним узлом vr_world (сдвиг vr_pos и поворот вокруг Y:
#  vr_yaw градусов). Голова отслеживается в «пространстве отсчёта» (комната):
#  в VR MainView привязан 1:1 к шлему. Позиция камеры в сцене:
#      m = Ry(-vr_yaw) * (head - vr_pos)
#  Стикаем сцены от взгляда (шаг наоборот), якорно поворачиваем вокруг головы.
#  Физическая ходьба (room-scale) работает сама: голова меняется сама по себе.
# =============================================================================
_VR_SPEED = 1.8               # скорость ходьбы, м/с
_VR_SNAP_DEG = 30.0           # угол якорного поворота, градусы
_VR_SNAP_THRESHOLD = 0.7      # отклонение правого стика для якоря
_VR_SNAP_COOLDOWN = 0.35      # секунды между якорями
_VR_DEADZONE = 0.15           # мёртвая зона стиков
_VR_STICK_FWD = -1.0          # если ходьба в VR инвертирована — поставь 1.0
_VR_STICK_RIGHT = 1.0         # если стрейф инвертирован — поставь -1.0
_VR_RAY_U_NEGATE = True       # если рисование на панели зеркалит — поставь False

vr_world = None               # узел переноса сцены (только VR)
vr_rhand = None               # зонд: поза правого контроллера
vr_pos = [0.0, 0.0]           # сдвиг vr_world (x, z)
vr_yaw = 0.0                  # поворот vr_world вокруг Y, градусы
_vr_ready = False             # сцена привязана к START_POS
_stick_move = [0.0, 0.0]      # левый стик [x, y]
_stick_turn = [0.0, 0.0]      # правый стик [x, y]
_fire_prev = False
_menu_prev = False
_snap_cool = 0.0


def _ry(v, deg):
    """Поворот вектора вокруг Y (соглашение Vizard: +yaw разворачивает +Z к +X)."""
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    x, y, z = v
    return (ca * x + sa * z, y, -sa * x + ca * z)


def _to_model(p):
    """Точка из пространства отсчёта (комната) в координаты сцены (модели)."""
    return _ry((p[0] - vr_pos[0], p[1], p[2] - vr_pos[1]), -vr_yaw)


def player_model_pos():
    """Позиция игрока в координатах сцены: в VR — голова, Desktop — камера."""
    if mode == 'VR' and vr_world is not None:
        return _to_model(viz.MainView.getPosition())
    p = viz.MainView.getPosition()
    return (p[0], p[1], p[2])


def _apply_vr_transform():
    if vr_world is not None:
        vr_world.setPosition(vr_pos[0], 0.0, vr_pos[1])
        _rot(vr_world, [vr_yaw, 0.0, 0.0])


def _vr_clamp(m):
    """Точка вне границ -> ближайшая законная точка (скольжение вдоль стен)."""
    if _in_bounds(m):
        return m
    walk = ROOM_HALF - WALK_MARGIN
    ped = PEDESTAL_HALF + 0.3
    x, z = m[0], m[2]
    best, best_d = None, 1e18
    # комнаты: зажим к стенам, если на пьедестале — выталкивание по ближней оси
    for zc in ROOM_ZS:
        cx = min(max(x, -walk), walk)
        cz = min(max(z, zc - walk), zc + walk)
        if abs(cx) < ped and abs(cz - zc) < ped:
            if ped - abs(cx) <= ped - abs(cz - zc):
                cx = math.copysign(ped, cx if cx else 1.0)
            else:
                cz = zc + math.copysign(ped, (cz - zc) if (cz - zc) else 1.0)
        d = (cx - x) ** 2 + (cz - z) ** 2
        if d < best_d:
            best, best_d = (cx, cz), d
    # коридор между комнатами (только если ворота открыты, как в _in_bounds)
    corr = DOOR_HALF - PLAYER_R
    corr_x = min(max(x, -corr), corr)
    for _gi, (_a, _b) in enumerate(zip(ROOM_ZS, ROOM_ZS[1:])):
        if _gi < len(gate_open) and gate_open[_gi]:
            if _a + ROOM_HALF - 1.0 <= z <= _b - ROOM_HALF + 1.0:
                d = (corr_x - x) ** 2
                if d < best_d:
                    best, best_d = (corr_x, z), d
    if best is None:
        return m
    return (best[0], m[1], best[1])


def _on_move_action(e):
    v = e.value
    if v is not None and len(v) >= 2:
        _stick_move[0], _stick_move[1] = float(v[0]), float(v[1])


def _on_turn_action(e):
    v = e.value
    if v is not None and len(v) >= 2:
        _stick_turn[0], _stick_turn[1] = float(v[0]), float(v[1])


def _on_fire_action(e):
    global _fire_prev
    v = bool(e.value)
    if v and not _fire_prev:
        vr_fire()
    _fire_prev = v


def _on_menu_action(e):
    global _menu_prev
    v = bool(e.value)
    if v and not _menu_prev:
        vr_menu()
    _menu_prev = v


def vr_fire():
    """Правый триггер: у картины — войти в панель; у панели — один шаг линии."""
    if puzzle_idx is not None:
        uv = vr_ray_uv()
        if uv is not None:
            panels[puzzle_idx].click(uv[0], uv[1])
        return
    i = nearest_panel()
    if i is not None:
        enter_puzzle(i)
    else:
        _hud_show('VR: stand closer to a painting / Podeszdz blizej do obrazu')


def vr_menu():
    """Клик правым стиком: выйти из панели."""
    if puzzle_idx is not None:
        leave_puzzle()


def vr_ray_uv():
    """Луч правого контроллера -> (u, v) на текущей панели, иначе None.

    Пробуем оба возможных направления «вперёд» (±Z): какой оси сенсора
    соответствует вперёд не гарантируется. Засчитывается попадание только с
    лицевой стороны картины (игрок стоит при локальном z < 0, луч идёт к +z).
    Знак u совпадает с мышью Desktop: правая часть картины с точки зрения
    игрока даёт тот же u.
    """
    if vr_rhand is None or puzzle_idx is None:
        return None
    pan = panels[puzzle_idx]
    paint = None
    for _pp in paintings:
        if _pp['zc'] == pan.zc:
            paint = _pp
            break
    if paint is None:
        return None
    o = _to_model(vr_rhand.getPosition())
    yaw_c = vr_rhand.getEuler()[0]
    phi = pan.group.getEuler()[0]         # текущий поворот картины (лицом к игроку)
    cx, cy, cz = 0.0, PAINT_Y, pan.zc
    w2, h2 = paint['w'] * 0.75, paint['h'] * 0.75   # небольшой запас для ворот
    for sgn in (-1.0, 1.0):
        d = _ry((0.0, 0.0, sgn), yaw_c)   # кандидат направления
        d = _ry(d, -vr_yaw)               # в координаты сцены
        ol = _ry((o[0] - cx, o[1] - cy, o[2] - cz), -phi)   # в локальные картины
        dl = _ry(d, -phi)
        if dl[2] <= 1e-6:                 # луч обязан идти к лицевой стороне
            continue
        s = -ol[2] / dl[2]
        if s <= 0.02 or s > 30.0:
            continue
        hu = ol[0] + s * dl[0]
        hv = ol[1] + s * dl[1]
        if abs(hu) > w2 or abs(hv) > h2:
            continue
        return ((-hu if _VR_RAY_U_NEGATE else hu), hv)
    return None


def vr_update(dt):
    """Один кадр VR-движения: привязка старта, ходьба стиком, якоря, границы."""
    global _vr_ready, vr_yaw, _snap_cool
    if vr_world is None:
        return
    dt = min(dt, 0.1)
    head = viz.MainView.getPosition()     # голова в пространстве отсчёта

    # 1) первый кадр: сдвигаем сцену так, чтобы камера стояла на START_POS
    if not _vr_ready:
        vr_pos[0] = head[0] - START_POS[0]
        vr_pos[1] = head[2] - START_POS[2]
        vr_yaw = 0.0
        _apply_vr_transform()
        _vr_ready = True
        log('VR: привязка к старту (голова %s)' % ([round(head[0], 2), round(head[2], 2)],))
        return

    # 2) ходьба: левый стик
    sx, sy = _stick_move
    if abs(sx) > _VR_DEADZONE or abs(sy) > _VR_DEADZONE:
        yaw_deg = viz.MainView.getEuler()[0]      # взгляд головы
        fwd = _ry((0.0, 0.0, 1.0), yaw_deg)       # вперёд в пространстве отсчёта
        right = _ry((1.0, 0.0, 0.0), yaw_deg)     # вправо
        f = _VR_STICK_FWD * sy
        r = _VR_STICK_RIGHT * sx
        dx = fwd[0] * f + right[0] * r
        dz = fwd[2] * f + right[2] * r
        n = math.hypot(dx, dz)
        if n > 1.0:
            dx, dz = dx / n, dz / n
        # сцена скользит против взгляда: игрок чувствует себя движущимся вперёд
        vr_pos[0] -= dx * _VR_SPEED * dt
        vr_pos[1] -= dz * _VR_SPEED * dt

    # 3) якорные повороты: правый стик влево/вправо вокруг головы
    _snap_cool = max(0.0, _snap_cool - dt)
    tx = _stick_turn[0]
    if abs(tx) > _VR_SNAP_THRESHOLD and _snap_cool == 0.0:
        step = _VR_SNAP_DEG if tx > 0 else -_VR_SNAP_DEG
        vr_yaw -= step                    # поворот вправо -> сцена крутится влево вокруг головы
        _snap_cool = _VR_SNAP_COOLDOWN
        hx, hz = head[0], head[2]
        rot = _ry((vr_pos[0] - hx, 0.0, vr_pos[1] - hz), -step)
        vr_pos[0] = hx + rot[0]
        vr_pos[1] = hz + rot[2]

    # 4) границы: камера не должна выходить из галереи (скольжение)
    m = _to_model(head)
    m2 = _vr_clamp(m)
    if m2 is not m:
        dm = _ry((m2[0] - m[0], 0.0, m2[2] - m[2]), vr_yaw)
        vr_pos[0] -= dm[0]
        vr_pos[1] -= dm[2]

    _apply_vr_transform()


# --- Сборка VR-системы (только при наличии шлема) ----------------------------
if mode == 'VR' and display[1] is not None:
    _xrmod = display[1]
    # 1) всю сцену под узел переноса. Делается до создания аватара: его связь
    #    с MainView остаётся внешней и не ломается.
    try:
        _vr_kids = viz.MainScene.getChildren()
        vr_world = viz.addGroup()         # создан после снимка, в список не попал
        _vr_moved = 0
        for _vn in _vr_kids:
            try:
                _vn.setParent(vr_world)
                _vr_moved += 1
            except Exception:
                pass
        log('VR: сцена под узлом переноса (%d объектов)' % _vr_moved)
    except Exception as exc:
        log('VR: узел переноса не создан: %s' % exc)
        vr_world = None

    if vr_world is not None:
        # 2) зонд правого контроллера (для луча) и видимые модели контроллеров
        try:
            vr_rhand = viz.addGroup()
            viz.link(_xrmod.getRightHand(), vr_rhand)
        except Exception as exc:
            log('VR: правый контроллер не отслеживается: %s' % exc)
        try:
            _xrmod.ControllerModel(_xrmod.USER_HAND_LEFT)
            _xrmod.ControllerModel(_xrmod.USER_HAND_RIGHT)
        except Exception as exc:
            log('VR: модели контроллеров не созданы: %s' % exc)

        # 3) действия стиков и триггеров (паттерн из примера xrActions.py)
        def _stick_bindings(left):
            hand = _xrmod.USER_HAND_LEFT if left else _xrmod.USER_HAND_RIGHT
            return [
                _xrmod.ActionBinding(hand + '/input/thumbstick',
                                     _xrmod.PROFILE_OCULUS_TOUCH_CONTROLLER),
                _xrmod.ActionBinding(hand + '/input/thumbstick',
                                     _xrmod.PROFILE_META_QUEST_PRO_CONTROLLER),
                _xrmod.ActionBinding(hand + '/input/thumbstick',
                                     _xrmod.PROFILE_VALVE_INDEX_CONTROLLER),
                _xrmod.ActionBinding(hand + '/input/trackpad',
                                     _xrmod.PROFILE_HTC_VIVE_CONTROLLER),
            ]

        try:
            _xrc = _xrmod.getClient()
            _xrc.addVec2Action('locomotion', binding=_stick_bindings(True))
            _xrc.addVec2Action('turn', binding=_stick_bindings(False))
            _xrmod.onActionChange('locomotion', _on_move_action)
            _xrmod.onActionChange('turn', _on_turn_action)
            log('VR: стики зарегистрированы')
        except Exception as exc:
            log('VR: стики не зарегистрированы: %s' % exc)

        try:
            _xrc = _xrmod.getClient()
            _xrc.addBoolAction('fire', binding=[
                _xrmod.ActionBinding('/user/hand/right/input/trigger/value',
                                     _xrmod.PROFILE_OCULUS_TOUCH_CONTROLLER),
                _xrmod.ActionBinding('/user/hand/right/input/trigger/value',
                                     _xrmod.PROFILE_META_QUEST_PRO_CONTROLLER),
                _xrmod.ActionBinding('/user/hand/right/input/trigger/value',
                                     _xrmod.PROFILE_VALVE_INDEX_CONTROLLER),
                _xrmod.ActionBinding('/user/hand/right/input/trigger/click',
                                     _xrmod.PROFILE_HTC_VIVE_CONTROLLER)])
            _xrmod.onActionChange('fire', _on_fire_action)
            log('VR: триггер зарегистрирован')
        except Exception as exc:
            log('VR: триггер не зарегистрирован: %s' % exc)

        try:
            _xrc = _xrmod.getClient()
            _xrc.addBoolAction('menu', binding=[
                _xrmod.ActionBinding('/user/hand/right/input/thumbstick/click',
                                     _xrmod.PROFILE_OCULUS_TOUCH_CONTROLLER),
                _xrmod.ActionBinding('/user/hand/right/input/thumbstick/click',
                                     _xrmod.PROFILE_META_QUEST_PRO_CONTROLLER),
                _xrmod.ActionBinding('/user/hand/right/input/thumbstick/click',
                                     _xrmod.PROFILE_VALVE_INDEX_CONTROLLER),
                _xrmod.ActionBinding('/user/hand/right/input/trackpad/click',
                                     _xrmod.PROFILE_HTC_VIVE_CONTROLLER)])
            _xrmod.onActionChange('menu', _on_menu_action)
            log('VR: клик стиком зарегистрирован')
        except Exception as exc:
            log('VR: клик стиком не зарегистрирован: %s' % exc)

# Аватар стоит немного позади наблюдателя и не закрывает камеру:
# якорь-узел следует за MainView (viz.link), аватар следит за якорем.
BACK_OFFSET = 0.5  # метров назад от наблюдателя

avatar = steve.Steve()
avatar_rig = viz.addGroup()
viz.link(viz.MainView, avatar_rig)
avatar_anchor = viz.addGroup(parent=avatar_rig)
# Взгляд в Vizard направлен в +Z, поэтому «назад от наблюдателя» — это −Z.
avatar_anchor.setPosition([0, 0, -BACK_OFFSET])
avatar.setTracker(avatar_anchor)
avatar.disable(viz.INTERSECTION)

# Выход и цикл
closing = False

def request_exit():
    global closing
    if puzzle_idx is not None:       # ESC у панели — только отойти от неё
        leave_puzzle()
        return
    if closing:
        return
    closing = True
    log('exit requested')

_last_t = time.monotonic()

def update():
    global _last_t
    now = time.monotonic()
    dt = min(0.1, now - _last_t)
    _last_t = now
    if closing:
        viz.quit()
        return
    if AUTOTEST and now - WALL_START >= AUTOTEST_SECONDS:
        log('AUTOTEST DONE')
        viz.quit()
        return
    if mode == 'VR':
        vr_update(dt)                     # стики, повороты и границы (VR)
    update_dust(now - WALL_START)
    face_player(now - WALL_START)
    update_gates(dt)
    for pan in panels:
        pan.tick(dt)
    if puzzle_idx is not None:
        pan = panels[puzzle_idx]
        if mode == 'VR':
            uv = vr_ray_uv()              # луч правого контроллера по панели
            if uv is not None:
                pan.update(uv[0], uv[1])
        else:
            mu, mv = mouse_uv()
            pan.update(mu, mv)
        if pan.leave_at is not None and now >= pan.leave_at:
            leave_puzzle()
    # подсказка у панели / сообщения
    if now >= hud_until and puzzle_idx is None:
        i = nearest_panel()
        if i is None:
            _hud_show('')
        elif solved[i]:
            _hud_show('Painting solved / Obraz rozwiazany')
        elif mode == 'VR':
            _hud_show('VR: pull the trigger at the panel / Ciagnij spust przy panelu')
        else:
            _hud_show('[E] Solve the puzzle on the painting / Rozwiaz zagadke na obrazie')

vizact.onkeydown(viz.KEY_ESCAPE, request_exit)
vizact.onkeydown(viz.KEY_HOME, home)
for _k in ('e', 'E', '\u0443', '\u0423'):      # E в латинице и кириллице
    vizact.onkeydown(_k, interact)
for _k in ('n', 'N', '\u0442', '\u0422'):      # N — чит (только XR_CHEAT=1)
    vizact.onkeydown(_k, cheat_solve)
vizact.onmousedown(viz.MOUSEBUTTON_LEFT, on_left_click)
vizact.onupdate(0, update)

log('start / skrypt uruchomiony: tryb=%s, AUTOTEST=%s, CHEAT=%s' % (mode, AUTOTEST, CHEAT))
