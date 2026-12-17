#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Проект: галерея — комната из демо-сцены Vizard «gallery»
================================================================================

Отдельно сохранённая комната (room1_gallery.py)
-----------------------------------------------
Копия основной сцены «галерея» на момент сохранения. Комната и светильники
над картинами сохранены без изменений; новая меньшая комната — в файле
room2_small.py.
Витрина галереи: комната из официальной демо-сцены Vizard (gallery.osgb)
с её девятью картинами. Картины галереи — экспонаты витрины.

Управление — полностью как в демо Vizard «The Pit»: W/A/S/D — ходьба
(работает при любой раскладке клавиатуры, включая русскую), движение мыши —
поворот взгляда, курсор скрыт. HOME — на стартовую точку, ESC — выход.
Аватар Steve следует за взглядом и движением (как в The Pit).

Запуск: Vizard 8 → F5.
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

VIEW_POS = [0.0, 1.6, 0.0]      # старт у арки с дверями (взгляд — в зал)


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
# Навигация (Desktop)
# --------------------------------------------------------------------------- #

# Навигация — полностью паттерн дема The Pit:
#   head_tracker = vizcam.addWalkNavigate() — скрытый вид-навигатор, которым
#   управляют мышь и клавиши; MainView каждый кадр следует за ним (как
#   PitTrackedFaller за head_tracker в pit.py). Курсор скрыт.
# Отличие от демки одно: русская раскладка — физические W/A/S/D приходят
# как ц/ф/ы/в, поэтому _checkKey вызывается с переведённым символом.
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
    # Точно как vizcam.addCameraTracker, только с нашим GalleryWalk:
    # отдельный скрытый вид + свой менеджер камер (AUTO_REGISTER выключен,
    # как в фабриках vizcam, — иначе двойная обработка событий).
    vizcam.AUTO_REGISTER = 0
    walk_view = viz.addView()
    walk_view.eyeheight(0)
    nav = GalleryWalk()
    man = vizcam.Manager(view=walk_view, handler=nav)
    walk_view.addRemoveCallback(man.remove)
    walk_view.camera = nav
    walk_view.manager = man
    walk_view.setPosition(VIEW_POS)
    viz.mouse.setVisible(False)  # как в The Pit: курсор скрыт

    # Паттерн The Pit: MainView следует за навигатором (позиция + поворот).
    tracker_view = walk_view

    def _follow_tracker():
        viz.MainView.setPosition(tracker_view.getPosition())
        viz.MainView.setQuat(tracker_view.getQuat())

    vizact.ontimer(0, _follow_tracker)
    viz.MainView.setPosition(VIEW_POS)


def home():
    """HOME — вернуться к входу в галерею: позиция и взгляд как в начале."""
    if walk_view is not None:
        walk_view.setPosition(VIEW_POS)
        walk_view.setEuler([0, 0, 0])


# --------------------------------------------------------------------------- #
# Сцена: комната галереи
# --------------------------------------------------------------------------- #

viz.clearcolor(0.02, 0.02, 0.035)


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


# Комната — модель галереи из демо Vizard (gallery.osgb): стены, паркет, свод,
# арка с дверями и девять картин уже внутри.
gallery = viz.addChild('gallery.osgb')
log('komnata / room: gallery.osgb (demo Vizard)')

# Освещение галереи: общий свет сильно приглушён (в зале темно), а над каждой
# картиной — свой тёплый светильник (spotlight), направленный на картину.
viz.MainView.getHeadLight().disable()
sky_light = viz.addLight(euler=(0, 90, 0))
sky_light.position(0, 0, -1, 0)
sky_light.color([0.10, 0.11, 0.14])
sky_light.ambient([0.045, 0.045, 0.06])

# Светильники над картинами: (позиция светильника, цель — центр картины).
# Координаты сняты лучами с реальной модели gallery.osgb.
PICTURE_LIGHTS = [
    # Правая стена (x = 4.80)
    ((4.55, 2.95, 0.30), (4.80, 1.90, 0.30)),   # Магритт
    ((4.55, 2.95, 2.40), (4.80, 1.90, 2.40)),   # Раждение Венеры
    ((4.55, 2.95, 4.50), (4.80, 1.90, 4.50)),   # Уорхол, суп
    ((4.55, 2.95, 6.60), (4.80, 1.90, 6.60)),   # Монна Лиза
    # Левая стена (x = -4.90)
    ((-4.65, 2.95, 0.30), (-4.90, 1.90, 0.30)), # Пикассо
    ((-4.65, 2.95, 2.40), (-4.90, 1.90, 2.40)), # Дали, память
    ((-4.65, 2.95, 4.85), (-4.90, 1.90, 4.85)), # Ван Гог
    ((-4.65, 2.95, 6.95), (-4.90, 1.90, 6.95)), # Моне, Венеция
    # Задняя стена (с угловыми участками)
    ((-3.02, 2.95, 8.99), (-3.15, 1.90, 9.20)), # Крик
    ((0.00, 2.95, 9.62), (0.00, 1.90, 9.87)),   # Звёздная ночь
    ((3.03, 2.95, 8.88), (3.15, 1.90, 9.09)),   # Харинг, лучшие друзья
]

for _pos, _target in PICTURE_LIGHTS:
    _sl = viz.addSpotLight(spread=38.0)
    _sl.position(_pos[0], _pos[1], _pos[2])
    _dx = _target[0] - _pos[0]
    _dy = _target[1] - _pos[1]
    _dz = _target[2] - _pos[2]
    _len = math.sqrt(_dx * _dx + _dy * _dy + _dz * _dz)
    _sl.direction(_dx / _len, _dy / _len, _dz / _len)
    _sl.color([1.0, 0.93, 0.80])  # тёплый белый
    # Видимый светильник над картиной: тёплая светящаяся планка.
    # Аддитивное свечение и высокий порядок отрисовки — планка рисуется
    # после вуали темноты и остаётся яркой на тёмном фоне зала.
    _fx = vizshape.addBox([0.35, 0.05, 0.10])
    _fx.setPosition(_pos)
    _fx.disable([viz.LIGHTING, viz.INTERSECTION])
    _fx.color([0.95, 0.80, 0.55])
    _fx.blendFunc(viz.GL_ONE, viz.GL_ONE)
    _fx.drawOrder(200)

# Вуаль темноты: материалы модели gallery.osgb не реагируют на внешний свет
# (она сама по себе яркая), поэтому весь зал затемняется экранной вуалью,
# которая умножает картинку и делает зал темнее примерно вдвое.
# Комната становится тёмной, картины остаются самыми светлыми объектами,
# а светильники над ними светятся.
veil = viz.addTexQuad(size=100, pos=[0, 0, 1], color=(0.50, 0.50, 0.56))
veil.setReferenceFrame(viz.RF_EYE)
veil.disable([viz.LIGHTING, viz.INTERSECTION, viz.DEPTH_TEST, viz.SHADOW_CASTING])
veil.blendFunc(viz.GL_ZERO, viz.GL_SRC_COLOR)
veil.drawOrder(100)
log('svet: зал затемнён вуалью; светильники над картинами')

# Пыль в воздухе (слегка мерцающие точки в зоне входа)
DUST_N = 14
dust = []
_dust_rng = _random.Random(7)
for _ in range(DUST_N):
    node = vizshape.addQuad(size=[0.02, 0.02])
    node.disable(viz.LIGHTING)
    node.color(0.90, 0.82, 0.62)
    dust.append({
        'node': node,
        'x': _dust_rng.uniform(-1.6, 1.6),
        'y': _dust_rng.uniform(2.1, 3.0),
        'z': _dust_rng.uniform(3.4, 5.2),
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

# The Pit прикрепляет аватар точно к точке обзора — голова закрывает камеру.
# Здесь тот же механизм, но аватар стоит немного ПОЗАДИ наблюдателя:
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