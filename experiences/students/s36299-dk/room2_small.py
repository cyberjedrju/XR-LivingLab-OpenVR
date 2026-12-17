#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Проект: галерея — маленькая комната (room2_small.py)
================================================================================

Маленькая галерея (room2_small.py)
----------------------------------
Небольшая комната, построенная из геометрии (6 x 5 x 2.8 м) — заметно меньше
основной галереи (room1_gallery.py). Пять холстов из папки assets
(картины в общественном достоянии; лицензии — en/ASSETS_LICENSE.md).

Освещение: над каждым холстом у потолка закреплён точечный светильник и
светит прямо вниз, на холст под ним. Стены комнаты нормально реагируют на свет:
тёплые пятна света на холстах, сам зал тёмный.
Вуаль темноты, как в room1, здесь не нужна.

Управление как в room1: W/A/S/D — ходьба (любая раскладка клавиатуры),
движение мыши — поворот взгляда, HOME — на стартовую точку, ESC — выход.
Аватар Steve следует за наблюдателем (как в демо The Pit).

Запуск: Vizard 8 – открыть файл и F5.
"""

import math
import os
import random as _random
import steve
import time

import viz
import vizact
import vizcam
import vizinput
import vizshape

# --------------------------------------------------------------------------- #
# Конфигурация
# --------------------------------------------------------------------------- #

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

AUTOTEST = os.environ.get('XR_AUTOTEST', '0') == '1'
AUTOTEST_SECONDS = float(os.environ.get('XR_AUTOTEST_SECONDS', '10'))
LOG_PATH = os.path.join(PROJECT_DIR, 'test_log.txt')
WALL_START = time.monotonic()

VIEW_POS = [0.0, 1.6, 0.6]      # старт у входа, взгляд на дальнюю стену


def log(msg):
    """Лог в test_log.txt (всегда) + консоль."""
    line = '[w%6.1f] %s' % (time.monotonic() - WALL_START, msg)
    print(line)
    try:
        with open(LOG_PATH, 'a', encoding='utf-8') as fh:
            fh.write(line + '\n')
    except OSError:
        pass


# --------------------------------------------------------------------------- #
# Стартовый экран
# --------------------------------------------------------------------------- #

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

# --------------------------------------------------------------------------- #
# Навигация (Desktop) — паттерн дема The Pit
# --------------------------------------------------------------------------- #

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
if mode == 'DESKTOP':
    # Скрытый вид-навигатор; MainView каждый кадр следует за ним (The Pit).
    vizcam.AUTO_REGISTER = 0
    walk_view = viz.addView()
    walk_view.eyeheight(0)
    nav = GalleryWalk()
    man = vizcam.Manager(view=walk_view, handler=nav)
    walk_view.addRemoveCallback(man.remove)
    walk_view.camera = nav
    walk_view.manager = man
    walk_view.setPosition(VIEW_POS)
    walk_view.setEuler([0, 0, 0])  # строгий взгляд в +Z (дальняя стена)
    log('nav: старт %s' % (walk_view.getPosition(),))
    viz.mouse.setVisible(False)  # как в The Pit: курсор скрыт

    tracker_view = walk_view

    def _follow_tracker():
        # Мягкие границы комнаты: не выходим за стены.
        p = tracker_view.getPosition()
        cx = min(max(p[0], -2.60), 2.60)
        cz = min(max(p[2], 0.35), 4.65)
        if cx != p[0] or cz != p[2]:
            tracker_view.setPosition(cx, p[1], cz)
        viz.MainView.setPosition(tracker_view.getPosition())
        viz.MainView.setQuat(tracker_view.getQuat())

    vizact.ontimer(0, _follow_tracker)
    viz.MainView.setPosition(VIEW_POS)


def home():
    """HOME — вернуться к входу: позиция и взгляд как в начале."""
    if walk_view is not None:
        walk_view.setPosition(VIEW_POS)
        walk_view.setEuler([0, 0, 0])


# --------------------------------------------------------------------------- #
# Сцена: маленькая комната
# --------------------------------------------------------------------------- #

viz.clearcolor(0.012, 0.012, 0.02)
viz.MainView.getHeadLight().disable()


def _rot(node, r):
    """Поворот узла углами Эйлера: имя метода зависит от типа узла (setEuler/setRotation/...)."""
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


ROOM_W = 6.0   # ширина комнаты по X: от -3 до 3
ROOM_D = 5.0   # глубина комнаты по Z: от 0 до 5
ROOM_H = 2.8   # высота комнаты

WALL_COL = (0.100, 0.095, 0.105)   # тёмный тёпло-серый
FLOOR_COL = (0.140, 0.100, 0.075)  # тёмное дерево
CEIL_COL = (0.050, 0.050, 0.060)

# Оболочка комнаты: пол, потолок и четыре стены (тонкие ящики).
box([ROOM_W + 0.2, 0.1, ROOM_D + 0.2], [0, -0.05, ROOM_D / 2], FLOOR_COL)
box([ROOM_W + 0.2, 0.1, ROOM_D + 0.2], [0, ROOM_H + 0.05, ROOM_D / 2], CEIL_COL)
box([0.1, ROOM_H, ROOM_D + 0.2], [-(ROOM_W / 2 + 0.05), ROOM_H / 2, ROOM_D / 2], WALL_COL)
box([0.1, ROOM_H, ROOM_D + 0.2], [ROOM_W / 2 + 0.05, ROOM_H / 2, ROOM_D / 2], WALL_COL)
box([ROOM_W + 0.2, ROOM_H, 0.1], [0, ROOM_H / 2, ROOM_D + 0.05], WALL_COL)
box([ROOM_W + 0.2, ROOM_H, 0.1], [0, ROOM_H / 2, -0.05], WALL_COL)
log('room2: маленькая комната %s x %s x %s м' % (ROOM_W, ROOM_D, ROOM_H))

# Слабый свет от потолка: чтобы зал не был совсем чёрным между холстами.
fill = viz.addPointLight()
fill.position(0.0, 2.05, ROOM_D / 2)
fill.color([0.45, 0.46, 0.55])
fill.intensity(0.6)

# Холсты: (файл, ширина, высота, центр холста, поворот, направление в зал).
# Доли сторон соответствуют файлам из assets (см. en/ASSETS_LICENSE.md).
PAINTINGS = [
    ('wedrowiec.jpg', 0.90, 1.15, [-2.00, 1.55, ROOM_D - 0.055], [0, 0, 0], [0, 0, -1]),
    ('dzielo.png', 1.35, 0.90, [0.00, 1.55, ROOM_D - 0.055], [0, 0, 0], [0, 0, -1]),
    ('swit.jpg', 1.35, 1.00, [2.00, 1.55, ROOM_D - 0.055], [0, 0, 0], [0, 0, -1]),
    ('nokturn.jpg', 0.83, 1.10, [-(ROOM_W / 2 - 0.045), 1.55, 2.50], [0, -90, 0], [1, 0, 0]),
    ('ksiezyc.jpg', 1.25, 1.00, [ROOM_W / 2 - 0.045, 1.55, 2.50], [0, 90, 0], [-1, 0, 0]),
]

LIGHT_Y = 2.62       # высота светильников у самого потолка
LIGHT_INSET = 0.45   # на сколько светильник отступает от стены в зал
ASSETS = os.path.join(PROJECT_DIR, 'assets')

for _fname, _w, _h, _center, _euler, _inward in PAINTINGS:
    # Рамка позади холста.
    _fpos = [_center[0] - _inward[0] * 0.03,
             _center[1] - _inward[1] * 0.03,
             _center[2] - _inward[2] * 0.03]
    box([_w + 0.09, _h + 0.09, 0.055], _fpos, (0.10, 0.075, 0.05), rot=_euler)
    # Холст: плоский Quad с текстурой картины.
    _canvas = vizshape.addQuad(size=[_w, _h])
    _canvas.setPosition(_center)
    _rot(_canvas, _euler)
    _tex = viz.addTexture(os.path.join(ASSETS, _fname))
    _canvas.texture(_tex)
    # Светильник: высоко над холстом, у потолка; светит прямо на холст под ним.
    _lpos = [_center[0] + _inward[0] * LIGHT_INSET,
             LIGHT_Y,
             _center[2] + _inward[2] * LIGHT_INSET]
    _sl = viz.addSpotLight(spread=35.0)
    _sl.position(_lpos[0], _lpos[1], _lpos[2])
    _dx = _center[0] - _lpos[0]
    _dy = _center[1] - _lpos[1]
    _dz = _center[2] - _lpos[2]
    _len = math.sqrt(_dx * _dx + _dy * _dy + _dz * _dz)
    _sl.direction(_dx / _len, _dy / _len, _dz / _len)
    _sl.color([1.0, 0.93, 0.80])  # тёплый белый
    _sl.intensity(2.8)            # яркий тёплый луч на холст
    _sl.setSpotPenumbra(0.5)      # мягкий край пятна
    # Видимый корпус светильника над холстом.
    if _inward[2] != 0:
        box([0.36, 0.05, 0.09], _lpos, (1.0, 0.87, 0.62), lighting=False)
    else:
        box([0.09, 0.05, 0.36], _lpos, (1.0, 0.87, 0.62), lighting=False)

log('svet2: светильников над холстами: %s' % len(PAINTINGS))

# Пыль в воздухе (слегка мерцающие точки в зоне зала)
DUST_N = 14
dust = []
_dust_rng = _random.Random(7)
for _ in range(DUST_N):
    node = vizshape.addQuad(size=[0.02, 0.02])
    node.disable(viz.LIGHTING)
    node.color(0.90, 0.82, 0.62)
    dust.append({
        'node': node,
        'x': _dust_rng.uniform(-2.2, 2.2),
        'y': _dust_rng.uniform(1.9, 2.6),
        'z': _dust_rng.uniform(0.8, 4.2),
        'phase': _dust_rng.uniform(0, math.tau),
    })


def update_dust(t):
    for d in dust:
        ph = d['phase']
        d['node'].setPosition([d['x'] + 0.10 * math.sin(0.13 * t + ph),
                               d['y'] + 0.12 * math.sin(0.09 * t + 2.0 * ph),
                               d['z'] + 0.08 * math.sin(0.11 * t + ph)])


# --------------------------------------------------------------------------- #
# Аватар (как в демо The Pit: steve.Steve, следует за MainView)
# --------------------------------------------------------------------------- #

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


# --------------------------------------------------------------------------- #
# Выход и цикл
# --------------------------------------------------------------------------- #

closing = False


def request_exit():
    global closing
    if closing:
        return
    closing = True
    log('exit requested')


def update():
    if closing:
        viz.quit()
        return
    if AUTOTEST and time.monotonic() - WALL_START >= AUTOTEST_SECONDS:
        log('AUTOTEST DONE')
        viz.quit()
        return
    update_dust(time.monotonic() - WALL_START)


vizact.onkeydown(viz.KEY_ESCAPE, request_exit)
vizact.onkeydown(viz.KEY_HOME, home)
vizact.onupdate(0, update)

log('start / skrypt uruchomiony: tryb=%s, AUTOTEST=%s' % (mode, AUTOTEST))
