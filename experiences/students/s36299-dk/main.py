# -*- coding: utf-8 -*-
# Copyright (c) 2026 Davyd Kulikov
# SPDX-License-Identifier: GPL-3.0-only
"""Три голоса, одна картина — VR-опыт (примерно 5 минут).

Автор: Davyd Kulikov (s36299-DK), 2026. Лицензия: GPL-3.0 (совместима с репозиторием).
Источник: https://github.com/s36299-DK/XR-soVaa15 (каталог: experiences/students/s36299-dk)

Концепция
---------
Маленькая ночная галерея: в центре — картина «Próg» (генеративная, assets/dzielo.png),
по бокам — четыре картины public domain (Фридрих, Уистлер, Тёрнер), скрытые под вуалюшками.
Механика вдохновлена галереей The Witness: с начала этапа наблюдения над картинами
появляются пять точек света; соединение пары точек рисует постоянную линию
«созвездия» и поднимает следующую вуаль. Четыре линии — галерея открыта полностью.
Участник сначала наблюдает за картинами, затем три голоса произносят три разные
оценки одного и той же работы: печаль, надежду и безразличие. Салон медленно меняет
цвета вместе с голосами, но сами картины остаются неизменными. В конце голоса исчезают,
и последний вопрос приглашает к рефлексии.

Психологический механизм: когнитивная дефузия / деконцентрация (MBCT и ACT; задание № 6
из `docs/pl/katalog_cwiczen_psychologicznych.md`): мы воспринимаем мысли и слова как
события в сознании, а не как факты. Роль произведения здесь играет картина — стабильная
точка отсчёта: меняются только «мнения» (голоса) и настроение зала, но не само произведение.

Ход сессии (SESSION_SECONDS = 300):
  0–40    INTRO      — инструкция
  40–100  OBSERWACJA — только наблюдение за картиной
  100–190 GŁOSY      — три интерпретации (по 30 с каждая) + маркеры TTL 10/11/12
  190–250 POZOSTANIE — «мнения исчезают, картина остаётся»
  250–295 REFLEKSJA  — три вопроса
  295–300 KONIEC     — итог, маркер 2

Маркеры (см. также `pl/INSTRUKCJA.md`): 1 START, 2 KONIEC, 3 TEST, 4 PRERWANE,
5 RESET, 6 PAUZA, 7 WZNOW, 8 OBSERWACJA, 10/11/12 GŁOSY, 13 POZOSTANIE, 14 REFLEKSJA,
20/21/22 — голос вызван игроком раньше срока, 30 — galeria otwarta, 31 — nowe połączenie.

Управление: ENTER/A — старт · P/B — пауза · R — перезапуск · E — завершение досрочно
· SPACE (пробел) — тестовый маркер · HOME — вернуться в начало · ESC — выход.
Клавиши 1–5 — выбрать точку созвездия · Z/X/C — «вызвать» голос левой/средней/правой
картины · клик левой кнопкой мыши — тот же выбор точки или голоса (указатель мыши).
Перемещение: W/A/S/D — ходьба (работает при любой раскладке, включая русскую),
движение мыши — поворот взгляда (как в демо The Pit).
Комната — модель gallery.osgb из демо Vizard; освещение приглушено.

Запуск: Vizard 8 → F5 (Desktop: W/A/S/D + мышь).
XR_TIMESCALE=12 (ускорение времени симуляции), XR_SESSION_SECONDS=300.

Без внешних зависимостей, кроме Vizard и стандартной библиотеки. Картину генерирует
`assets/generuj_dzielo.py` (детерминированный, stdlib); без файла опыт работает
в усечённом режиме — холст остаётся однотонно тёмным, а в логе появляется предупреждение.
"""

import math
import os
import time

import viz
import vizact
import vizinput
import vizshape
import vizcam

# --------------------------------------------------------------------------- #
# Конфигурация
# --------------------------------------------------------------------------- #

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

MARKER_MODE = 'OFF'      # 'OFF', 'TTL', 'NDT' — см. раздел маркеров BIOPAC ниже
TTL_PORT = None          # проверенный адрес LPT
MARKER_GLOS_BASE = 20    # 20/21/22 — голос вызван игроком раньше срока (открытие картины)
MARKER_GALERIA = 30      # галерея открыта полностью (4-я линия или failsafe на T_VOICES)
MARKER_POLACZENIE = 31   # новое соединение в «созвездии» (каждая пара — один маркер)
TTL_PULSE_SECONDS = 0.2
TTL_GAP_SECONDS = 0.05
SESSION_SECONDS = int(os.environ.get('XR_SESSION_SECONDS', '300'))

# Времена этапов в секундах (симулированные)
T_OBSERVE = 40           # конец инструкции, начало наблюдения
T_VOICES = 100           # начало голосов
T_G1_END, T_G2_END, T_G3_END = 130, 160, 190
T_RESIDUE = 250          # конец «остатка», начало рефлексии
T_REFLECTION = 295       # конец вопросов (последние 5 с на затухание)

AUTOTEST = os.environ.get('XR_AUTOTEST', '0') == '1'
TIMESCALE = float(os.environ.get('XR_TIMESCALE', '1'))
LOG_PATH = os.path.join(PROJECT_DIR, 'test_log.txt')
WALL_START = time.monotonic()
AUTOSTART_AFTER = 1.0    # в автотесте старт через 1 с настенных часов
AUTODONE_AFTER = 3.0     # после KONIEC автотест завершает работу через 3 с

VIEW_POS = [0.0, 1.6, 0.0]      # старт в галерее у арки с дверями (взгляд — на полотна)

# Базовые цвета салона (ночная галерея) — картина НИКОГДА не тониров иногда
BASE = {
    'floor':   (0.130, 0.110, 0.100),
    'walls':   (0.100, 0.105, 0.140),
    'ceiling': (0.070, 0.070, 0.090),
}
COOL   = {'floor': (0.100, 0.110, 0.160), 'walls': (0.080, 0.100, 0.170), 'ceiling': (0.060, 0.070, 0.120)}
WARM   = {'floor': (0.160, 0.120, 0.090), 'walls': (0.170, 0.120, 0.080), 'ceiling': (0.100, 0.080, 0.070)}
GREY   = {'floor': (0.130, 0.120, 0.110), 'walls': (0.120, 0.120, 0.120), 'ceiling': (0.090, 0.090, 0.090)}
AFTER  = {'floor': (0.150, 0.130, 0.110), 'walls': (0.130, 0.115, 0.105), 'ceiling': (0.090, 0.085, 0.080)}


TEXT_COLOR = (0.92, 0.90, 0.84)
TEXT_DIM = (0.72, 0.72, 0.68)


def log(msg):
    """Лог в test_log.txt (всегда) + консоль IDE."""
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


class ControllerButtons:
    # Только новые нажатия; игнорируем удержание после возврата фокуса.
    def __init__(self, display, bindings):
        self.mode, self.xr, self.client, self.hmd, self.link = display
        self.bindings = bindings
        self.previous = None
        self.warned = False

    def update(self):
        if self.mode != 'VR':
            return
        try:
            if self.client.getSessionState() != self.xr.SESSION_STATE_FOCUSED:
                self.previous = None
                return
            right = self.xr.getRightHand()
            if right is None:
                self.previous = None
                return
            current = [bool(right.getInputState(getattr(self.xr, name)))
                       for name, callback in self.bindings]
        except Exception as exc:
            self.previous = None
            if not self.warned:
                log('Controller unavailable; use keyboard / Kontroler niedostepny: %s' % exc)
                self.warned = True
            return
        previous = self.previous
        self.previous = current
        if previous is not None:
            for i, pressed in enumerate(current):
                if pressed and not previous[i]:
                    self.bindings[i][1]()


display = start_display()
mode = display[0]

# Навигация десктопа: W/A/S/D — ходьба, движение мыши — поворот взгляда.
# Обработчик регистрируется во встроенном менеджере камеры Vizard
# (viz.cam.setHandler), поэтому двигается MainView — реально отображаемый вид.
# Клавиши сопоставляются с учётом русской раскладки (физические W/A/S/D
# при языке РУС приходят как ц/ф/ы/в), поэтому ходьба работает при любом
# языке ввода. Обзор — зажатая правая кнопка мыши (надёжно и предсказуемо).
_RU_WASD = {'\u0446': 'w', '\u0444': 'a', '\u044b': 's', '\u0432': 'd'}


class GalleryWalk(vizcam.WalkNavigate):
    """Ходьба W/A/S/D, устойчивая к раскладке клавиатуры (PL/EN/RU)."""

    def _camKeyDown(self, e):
        ch = e.key.lower()
        self._checkKey(_RU_WASD.get(ch, ch), True)

    def _camKeyUp(self, e):
        ch = e.key.lower()
        self._checkKey(_RU_WASD.get(ch, ch), False)


nav = None
if mode == 'DESKTOP':
    nav = GalleryWalk()
    viz.cam.setHandler(nav)  # явная регистрация на случай авто-регистрации
    viz.MainView.setPosition(VIEW_POS)






def home():
    """HOME — вернуться к входу в галерею: позиция и взгляд как в начале."""
    if mode == 'DESKTOP':
        viz.MainView.setPosition(VIEW_POS)
        viz.MainView.setEuler([0, 0, 0])


# --------------------------------------------------------------------------- #
# Сцена: ночная галерея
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
# арка с дверями и девять картин уже внутри. Пять наших полотен стоят в зале
# отдельными холстами на ножках — механика «созвездия» не меняется.
gallery = viz.addChild('gallery.osgb')
log('komnata / room: gallery.osgb (demo Vizard)')

# Освещение как в демо, но приглушённое: в зале темно, полотна светятся сами
viz.MainView.getHeadLight().disable()
sky_light = viz.addLight(euler=(0, 90, 0))
sky_light.position(0, 0, -1, 0)
sky_light.color(viz.WHITE)
sky_light.ambient([0.30, 0.30, 0.38])

# Тонировка пола/стен больше не нужна: комната — модель, её цвета не трогаем
tint_groups = {
    'floor': [],
    'walls': [],
    'ceiling': [],
}
TINT_CUR = {}  # узел -> текущий цвет [r,g,b] (у API Vizard нет геттеров)
for _entries in tint_groups.values():
    for _node, _base in _entries:
        TINT_CUR[_node] = list(_base)


# --- Рамы и полотна: пять холстов, стоящих на полу (механика в духе галереи The Witness) ---
FRAME = (0.12, 0.09, 0.07)   # цвет рам


def rot_y(p, deg):
    """Поворот точки вокруг оси Y (°) — раскладка деталей на дуге."""
    a = math.radians(deg)
    return [p[0] * math.cos(a) + p[2] * math.sin(a),
            p[1],
            -p[0] * math.sin(a) + p[2] * math.cos(a)]


def add_frame(center, yaw, w, h):
    """Рамa и ножки стоящего холста: мировой центр, поворот к игроку, ширина, высота."""
    t = 0.09
    for dx, dy, sw, sh in ((0.0, h / 2 + t / 2, w + 0.24, t),
                           (0.0, -h / 2 - t / 2, w + 0.24, t),
                           (-w / 2 - t / 2, 0.0, t, h + 0.18),
                           (w / 2 + t / 2, 0.0, t, h + 0.18)):
        off = rot_y([dx, dy, -0.02], yaw)
        box([sw, sh, 0.07],
            [center[0] + off[0], center[1] + off[1], center[2] + off[2]],
            FRAME, rot=[0, yaw, 0])
    # две ножки — холст стоит на полу
    for _lx in (-w / 2 + 0.10, w / 2 - 0.10):
        off = rot_y([_lx, -h / 2 - 0.05, 0.02], yaw)
        box([0.05, 0.16, 0.05],
            [center[0] + off[0], center[1] + off[1], center[2] + off[2]],
            FRAME, rot=[0, yaw, 0])


# (файл, угол дуги °, ширина, высота, роль): witness — без голоса, voice0-2 — голоса,
# anchor — «Próg» (якорь сессии, всегда открыт). Порядок = слева направо.
CANVASES = [
    ('ksiezyc.jpg',   -56, 1.495, 1.196, 'witness'),  # «Двое, созерцающие луну»
    ('nokturn.jpg',   -28, 1.196, 1.580, 'voice0'),   # ноктюрн Уистлера — голос 1 (COOL)
    ('dzielo.png',      0, 2.340, 1.560, 'anchor'),   # «Próg» — якорь сессии
    ('swit.jpg',        28, 1.430, 1.053, 'voice1'),  # рассвет Тёрнера — голос 2 (WARM)
    ('wedrowiec.jpg',  56, 1.196, 1.531, 'voice2'),   # «Странник» Фридриха — голос 3 (GREY)
]

ARC_R = 4.5                     # радиус дуги холстов в большом зале галереи
ARC_CENTER_Z = -0.5             # центр дуги — чуть впереди старта игрока
CANVAS_LIFT = 0.12              # высота ножек: низ холста над полом

paintings = []    # полотна в порядке CANVASES
CANVAS_POS = []   # мировые центры холстов
CANVAS_YAW = []   # поворот холста к игроку (°, вокруг Y)
POINTS3D = []     # мировые позиции точек «созвездия» (над каждым холстом)
veils = []        # вуали четырёх боковых картин (поднимаются по очереди)
halos = []        # свечение вокруг голосовых картин (появляется вместе с голосом)
# свечение голосов в тон соответствующей интерпретации
VOICE_HALO_COLOR = [(0.35, 0.45, 0.80), (0.85, 0.55, 0.25), (0.62, 0.62, 0.68)]

for _fname, _ang, _w, _h, _role in CANVASES:
    _pos = [ARC_R * math.sin(math.radians(_ang)),
            CANVAS_LIFT + _h / 2,
            ARC_CENTER_Z + ARC_R * math.cos(math.radians(_ang))]
    CANVAS_POS.append(_pos)
    CANVAS_YAW.append(float(_ang))
    add_frame(_pos, _ang, _w, _h)
    _node = vizshape.addQuad(size=[_w, _h])
    _node.setPosition(_pos)
    _rot(_node, [0, _ang, 0])
    _node.disable(viz.LIGHTING)
    try:
        _tex = viz.addTexture(os.path.join(PROJECT_DIR, 'assets', _fname))
        _node.texture(_tex)
        log('obraz wczytany / painting loaded: %s' % _fname)
    except Exception as exc:
        # запасной вариант: однотонно тёмный холст (без текстуры)
        _node.color(0.10, 0.09, 0.12)
        log('BRAK PLIKU OBRAZU / missing painting file: %s (%s) — patrz pl/INSTRUKCJA.md'
            % (_fname, exc))
    paintings.append(_node)
    if _role.startswith('voice'):
        _ho = rot_y([0, 0, 0.013], _ang)
        _halo = vizshape.addQuad(size=[_w + 0.45, _h + 0.45])
        _halo.setPosition([_pos[0] + _ho[0], _pos[1] + _ho[1], _pos[2] + _ho[2]])
        _rot(_halo, [0, _ang, 0])
        _halo.disable(viz.LIGHTING)
        _halo.color(*VOICE_HALO_COLOR[int(_role[-1])])
        _halo.setScale([0, 0, 0])
        _halo.alpha(0.0)
        halos.append(_halo)
    if _role != 'anchor':
        _vo = rot_y([0, 0, -0.015], _ang)
        _vpos = [_pos[0] + _vo[0], _pos[1] + _vo[1], _pos[2] + _vo[2]]
        _veil = vizshape.addQuad(size=[_w + 0.02, _h + 0.02])
        _veil.setPosition(_vpos)
        _rot(_veil, [0, _ang, 0])
        _veil.disable(viz.LIGHTING)
        _veil.color(0.025, 0.025, 0.035)
        _veil.alpha(0.96)
        # порядок подъёма вуалей: ноктюрн → рассвет → странник → луна (свидетель последней)
        _order = {'voice0': 0, 'voice1': 1, 'voice2': 2, 'witness': 3}[_role]
        veils.append({'node': _veil, 'lifted': False, 'order': _order, 'a': 0.96,
                      'pos': _vpos, 'yaw': float(_ang), 'w': _w, 'h': _h})
    # точка «созвездия»: над холстом и чуть к игроку
    _po = rot_y([0, _h / 2 + 0.30, -0.30], _ang)
    POINTS3D.append([_pos[0] + _po[0], _pos[1] + _po[1], _pos[2] + _po[2]])

# Лампа над холстом «Próg» (слегка «дышит»)
LAMP_BASE = (0.95, 0.85, 0.62)
lamp = box([1.7, 0.06, 0.12], [0, 2.50, 3.95], LAMP_BASE, lighting=False)

# Табличка с подписью автора — галерейный стенд справа от «Prógu»
PLQ = [1.30, 0.0, 3.55]
PLQ_YAW = math.degrees(math.atan2(PLQ[0], PLQ[2] - VIEW_POS[2]))
box([0.06, 0.74, 0.06], [PLQ[0], 0.37, PLQ[2]], FRAME, rot=[0, PLQ_YAW, 0])
placard = box([0.46, 0.34, 0.02], [PLQ[0], 0.88, PLQ[2]], (0.82, 0.80, 0.75),
              lighting=False, rot=[0, PLQ_YAW, 0])


def label(text, pos, scale, color=TEXT_COLOR, rot=None):
    node = viz.addText3D(text)
    node.alignment(viz.ALIGN_CENTER_CENTER)
    node.setPosition(pos)
    if rot:
        _rot(node, rot)
    node.setScale([0, 0, 0])
    node.color(color)
    node.disable(viz.LIGHTING)
    return node


_plq_n = rot_y([0, 0, -0.03], PLQ_YAW)   # нормаль таблички (в сторону игрока)
placard_lines = [
    label('Próg', [PLQ[0] + _plq_n[0], 0.97, PLQ[2] + _plq_n[2]], 0.030,
          (0.20, 0.18, 0.16), rot=[0, PLQ_YAW, 0]),
    label('Davyd Kulikov, 2026', [PLQ[0] + _plq_n[0], 0.89, PLQ[2] + _plq_n[2]], 0.020,
          (0.28, 0.26, 0.24), rot=[0, PLQ_YAW, 0]),
    label('obraz generatywny · GPL-3.0', [PLQ[0] + _plq_n[0], 0.81, PLQ[2] + _plq_n[2]], 0.018,
          (0.34, 0.32, 0.30), rot=[0, PLQ_YAW, 0]),
]
for node, s in zip(placard_lines, (0.030, 0.020, 0.018)):
    node.setScale([s, s, s])  # табличка статична, не анимируется

# --- Точки «созвездия» (механика в духе The Witness) ---
# Появляются с начала наблюдения; соединение двух точек рисует постоянную линию
# и поднимает следующую вуаль. / Punkty «konstelacji»: połączenie rysuje linię
# i odsłania kolejny welon.
points = []   # позиции точек — в POINTS3D (над каждым холстом, чуть к игроку)
for _i in range(5):
    _node = vizshape.addSphere(radius=0.025, slices=12, stacks=8)
    _node.setPosition(POINTS3D[_i])
    _node.disable(viz.LIGHTING)
    _node.setScale([0, 0, 0])
    _node.color(0.95, 0.90, 0.75)
    points.append(_node)

# Пул линий созвездия: 10 возможных пар x 14 точек; на старте всё скрыто (масштаб 0)
LINE_DOTS = 14
line_pool = []
for _ in range(10):
    _slot = []
    for _ in range(LINE_DOTS):
        _dot = vizshape.addSphere(radius=0.009, slices=8, stacks=6)
        _dot.disable(viz.LIGHTING)
        _dot.setScale([0, 0, 0])
        _dot.color(0.98, 0.94, 0.80)
        _slot.append(_dot)
    line_pool.append(_slot)

# пыль в воздухе (слегка мерцающие точки над лампой)
DUST_N = 14
dust = []
import random as _random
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

# --------------------------------------------------------------------------- #
# Тексты опыта
# --------------------------------------------------------------------------- #

# Инструкция attract-экрана — прямо на экране (2D-оверлей, parent=ORTHO).
# Пиксельные координаты с началом в левом верхнем углу (как у worldToScreen);
# размеры берём из реального окна, поэтому раскладка подстраивается под него.
_WIN_W, _WIN_H = viz.MainWindow.getSize(viz.WINDOW_PIXELS)
_HUD_X = _WIN_W / 2.0


def hud_text(text, y_frac, size, color):
    """Строка инструкции на экране; y_frac — доля высоты окна (сверху вниз)."""
    return viz.addText(text, parent=viz.ORTHO, fontSize=size,
                       pos=[_HUD_X, y_frac * _WIN_H, 0], color=color,
                       align=viz.ALIGN_CENTER_CENTER)


hud_title = hud_text('Trzy głosy, jeden obraz', 0.13, 44, TEXT_COLOR)
hud_sub = hud_text('doświadczenie VR · ok. 5 minut', 0.21, 22, TEXT_DIM)
hud_hint = hud_text('ENTER / A — start · P / B — pauza · R — restart', 0.43, 26, TEXT_DIM)
hud_hint2 = hud_text('WASD + mysz — ruch i rozglądanie · HOME — powrót na start · ESC — wyjście',
                     0.495, 24, TEXT_DIM)
hud_hint3 = hud_text('SPACJA / spust — marker testowy (3) · 1–5 — punkty · '
                     'Z/X/C — głos · klik — interakcja', 0.78, 22, TEXT_DIM)
hud_nodes = [hud_title, hud_sub, hud_hint, hud_hint2, hud_hint3]

intro_lines = [
    label('Usiądź wygodnie i spójrz na obraz przed Tobą.', [0, 1.95, 3.95], 0.050),
    label('Zaraz pojawią się trzy głosy opisujące ten sam obraz.', [0, 1.80, 3.95], 0.050),
    label('To chwila uważności: zauważaj myśli i reakcje,\n'
          'ale nie musisz im wierzyć ani ich odrzucać.',
          [0, 1.60, 3.95], 0.044),
    label('Połącz punkty światła, aby odkryć zakryte obrazy.', [0, 1.44, 3.95], 0.040),
]

observe_prompt = label('Zostań chwilę tylko z obrazem.\nJak się czujesz, gdy na niego patrzysz?',
                       [0, 1.98, 3.45], 0.040, TEXT_DIM)

# Счётчик «Odkryto X / 4» — виден только во время наблюдения, по числу снятых вуалей
progress_labels = [label('Odkryto obrazy: %d / 4' % k, [0, 1.82, 3.45], 0.032, TEXT_DIM)
                   for k in range(5)]

voices = [
    # (окно, тон, цитата, наблюдение)
    ((T_VOICES, T_G1_END), COOL,
     'To jest po prostu smutny obraz.',
     'Zauważ, co teraz czujesz, gdy tak myślisz.'),
    ((T_G1_END, T_G2_END), WARM,
     'Albo inaczej: ten obraz daje nadzieję.',
     'To też tylko zdanie — zauważ, jak je odbierasz inaczej.'),
    ((T_G2_END, T_G3_END), GREY,
     'A może wcale: to tylko farbki i płótno.',
     'Nawet to zdanie jest tylko interpretacją.'),
]
# Цитаты голосов появятся «у своего» холста (слева направо: голос 1, 2, 3)
def _under_canvas(ci, y):
    """Точка у пола перед холстом #ci — под цитату голоса."""
    off = rot_y([0, 0, -0.35], CANVAS_YAW[ci])
    return [CANVAS_POS[ci][0] + off[0], y, CANVAS_POS[ci][2] + off[2]]

QUOTE_CANVAS = [1, 3, 4]   # номера холстов для голосов 1–3
voice_quote = [label(v[2], _under_canvas(_ci, 0.34), 0.072, rot=[0, CANVAS_YAW[_ci], 0])
               for v, _ci in zip(voices, QUOTE_CANVAS)]
voice_obs = [label(v[3], _under_canvas(_ci, 0.20), 0.040, TEXT_DIM, rot=[0, CANVAS_YAW[_ci], 0])
             for v, _ci in zip(voices, QUOTE_CANVAS)]

# --------------------------------------------------------------------------- #
# Состояние механики «созвездия» (вдохновлено галереей The Witness)
# --------------------------------------------------------------------------- #

selected_point = -1        # выбранная точка (-1 = нет)
connections = set()        # уже соединённые пары точек
line_used = [False] * 10   # какие слоты пула линий заняты
open_count = 0             # поднято вуалей (0..4)
climax_until = -1.0        # вспышка полного открытия (симуляционное время)
active_voice = -1          # вызванный раньше срока / эхо-голос (-1 = нет)
active_until = 0.0         # конец раннего/эхо-показа (симуляционное время)
active_kind = ''           # 'early' (подцветка + маркер) | 'replay' (нейтрально)
active_start = 0.0
HALO_A = [0.0, 0.0, 0.0]   # текущие альфы свечений голосов


def open_next_veil():
    """Поднять следующую вуаль по порядку (ноктюрн → рассвет → странник → луна)."""
    global open_count
    if open_count >= 4:
        return
    for v in veils:
        if not v['lifted'] and v['order'] == open_count:
            v['lifted'] = True
            break
    open_count += 1
    log('ODSŁANIAM WELON %d / 4 (t=%.1f)' % (open_count, elapsed))


def open_gallery(failsafe=False):
    """Открыть всю галерею: снять оставшиеся вуали, маркер 30 (один раз за сессию)."""
    global climax_until
    while open_count < 4:
        open_next_veil()
    if MARKER_GALERIA not in fired:
        fired.add(MARKER_GALERIA)
        marker(MARKER_GALERIA, 'GALERIA' + (' (AWARYJNA)' if failsafe else ''))
    if failsafe:
        log('OTWARCIE AWARYJNE GALERII / awaryjne otwarcie galerii @ t=%.1f' % elapsed)
    climax_until = elapsed + 1.5


def select_point(i):
    """Выбрать/снять выбор точки; выбор второй точки — попытка соединения."""
    global selected_point
    if state != 'RUN' or paused or closing or elapsed < T_OBSERVE:
        return
    if selected_point == i:
        selected_point = -1                       # повторный клик — снять выбор
    elif selected_point < 0:
        selected_point = i
        log('PUNKT %d wybrany / punkt wybrany (t=%.1f)' % (i + 1, elapsed))
    else:
        a, b = selected_point, i
        selected_point = -1
        try_connect(a, b)


def try_connect(a, b):
    """Соединить две точки: линия, следующая вуаль, маркер 31 (пара — один маркер)."""
    pair = (min(a, b), max(a, b))
    if pair in connections:
        log('POŁĄCZENIE już istnieje / już połączone: %d-%d (t=%.1f)' % (a + 1, b + 1, elapsed))
        return
    if len(connections) >= 10:
        log('KONSTELACJA PEŁNA / konstelacja pełna (t=%.1f)' % elapsed)
        return
    connections.add(pair)
    slot = line_used.index(False)
    line_used[slot] = True
    pa = points[a].getPosition()
    pb = points[b].getPosition()
    for k, dot in enumerate(line_pool[slot]):
        f = k / float(LINE_DOTS - 1)
        dot.setPosition([pa[0] + (pb[0] - pa[0]) * f,
                         pa[1] + (pb[1] - pa[1]) * f,
                         pa[2] + (pb[2] - pa[2]) * f])
    log('POŁĄCZENIE %d-%d / nowa linia (t=%.1f)' % (a + 1, b + 1, elapsed))
    marker(MARKER_POLACZENIE, 'POLACZENIE %d_%d' % (a + 1, b + 1))
    open_next_veil()
    if open_count >= 4:
        open_gallery()


def canvas_clicked(i):
    """Клавиша/клик по голосовой картине i (0=nokturn COOL, 1=swit WARM, 2=wedrowiec GREY).
    До голосов — ранний вызов: 15 с цитаты, подцветка зала, маркер 20+i
    (один раз за сессию). Во время голосов — вежливый отказ (расписание в силе).
    После голосов — нейтральное эхо (8 с, без маркера и подцветки)."""
    global active_voice, active_until, active_kind, active_start
    if state != 'RUN' or paused or closing:
        return
    t = elapsed
    if not veils[i]['lifted']:
        log('WELON JESZCZE ZAKRYTY / welon jeszcze zakryty (t=%.1f)' % t)
        return
    t0, t1 = voices[i][0]
    if t0 <= t < t1:
        log('GŁOS %d już mówi / głos już mówi (t=%.1f)' % (i + 1, t))
        return
    if t < T_VOICES:
        active_voice, active_kind, active_start = i, 'early', t
        active_until = t + 15.0
        if MARKER_GLOS_BASE + i not in fired:
            fired.add(MARKER_GLOS_BASE + i)
            marker(MARKER_GLOS_BASE + i, 'GLOS_%d_PRZYWOLANY' % (i + 1))
        log('GŁOS %d PRZYWOŁANY WCZEŚNIE / głos przywołany wcześniej (t=%.1f)' % (i + 1, t))
    elif t < T_G3_END:
        log('GŁOSY W TRAKCIE / głosy trwają — poczekaj na swoje okno (t=%.1f)' % t)
    else:
        active_voice, active_kind, active_start = i, 'replay', t
        active_until = t + 8.0
        log('ECHO GŁOSU %d / echo głosu (t=%.1f)' % (i + 1, t))


def gameplay_reset():
    """Полный сброс механики «созвездия» (старт/рестарт/прерывание)."""
    global selected_point, open_count, climax_until
    global active_voice, active_until, active_kind, active_start
    selected_point = -1
    connections.clear()
    for i in range(len(line_used)):
        line_used[i] = False
    open_count = 0
    climax_until = -1.0
    active_voice = -1
    active_until = 0.0
    active_kind = ''
    active_start = 0.0
    for v in veils:
        v['lifted'] = False
        v['a'] = 0.96
        v['node'].setScale([1, 1, 1])
        v['node'].alpha(0.96)
    for slot in range(10):
        for dot in line_pool[slot]:
            dot.setScale([0, 0, 0])
    for i in range(len(HALO_A)):
        HALO_A[i] = 0.0
        halos[i].setScale([0, 0, 0])
        halos[i].alpha(0.0)


residue_lines = [
    label('Opinie znikają. Obraz zostaje.', [0, 1.85, 1.25], 0.058),
    label('Co z Tobą zostaje, gdy głosy ucichną?', [0, 1.85, 1.25], 0.052),
]
residue_windows = [(T_G3_END, 220), (220, T_RESIDUE)]

reflex_questions = [
    label('Czy obraz zmienił się przez te trzy interpretacje?', [0, 1.95, 1.25], 0.050),
    label('Które słowa najmocniej wpłynęły na to, co widzisz?', [0, 1.95, 1.25], 0.050),
    label('Co z tych głosów zabierasz ze sobą?', [0, 1.95, 1.25], 0.050),
]
reflex_windows = [(T_RESIDUE, 265), (265, 280), (280, T_REFLECTION)]

end_title = label('Koniec. Dziękuję, że byłeś/aś z tym obrazem.', [0, 1.85, 1.0], 0.060)
end_hint = label('R — jeszcze raz · P — pauza · ESC — wyjście · SPACJA — marker testowy',
                 [0, 1.60, 1.0], 0.040, TEXT_DIM)

pause_label = label('Pauza — naciśnij P lub B, aby kontynuować', [0, 1.10, 0.9], 0.060, TEXT_DIM)


def ramp(t, t0, t1, fade_in=0.8, fade_out=0.8, grow=0.0, grow_from=0.25):
    """Коэффициент видимости 0..1 для временного окна (с анимацией роста)."""
    if t < t0 or t >= t1:
        return 0.0
    f = min(min(1.0, (t - t0) / fade_in), min(1.0, (t1 - t) / fade_out))
    if grow > 0:
        f *= grow_from + (1.0 - grow_from) * min(1.0, (t - t0) / grow)
    return f


def set_label(node, scale_target, factor):
    s = scale_target * factor
    node.setScale([s, s, s])


def scene_labels(t):
    """Управляет видимостью всех надписей (состояние + симулированное время)."""
    attract_on = 1.0 if state == 'ATTRACT' else 0.0
    for _n in hud_nodes:
        _n.setCompositeAlpha(attract_on)

    if state == 'RUN':
        # INTRO
        intro_windows = [(1.0, T_OBSERVE), (12.0, T_OBSERVE), (22.0, T_OBSERVE),
                         (30.0, T_OBSERVE)]
        intro_scales = (0.050, 0.050, 0.044, 0.040)
        for i, node in enumerate(intro_lines):
            set_label(node, intro_scales[i], ramp(t, *intro_windows[i]))
        # Счётчик «Odkryto X / 4» — совпадает с числом поднятых вуалей
        prog_on = ramp(t, T_OBSERVE + 1.0, T_VOICES, fade_in=0.8, fade_out=0.8)
        for k, node in enumerate(progress_labels):
            set_label(node, 0.032, prog_on if k == open_count else 0.0)
        # OBSERWACJA
        set_label(observe_prompt, 0.040, ramp(t, T_OBSERVE, T_VOICES, fade_in=1.2, fade_out=1.2))
        # GŁOSY (запланированные окна + ранние вызовы/эхо игрока)
        for i, (window, _tint, _quote, _obs) in enumerate(voices):
            t0, t1 = window
            fq = ramp(t, t0 + 0.5, t1 - 1.0, grow=1.5)
            fo = ramp(t, t0 + 1.5, t1 - 1.0, grow=1.5)
            # Ранний вызов/эхо вне запланированного окна — показ быстрее
            if fq <= 0.0 and active_voice == i and t < active_until:
                fq = ramp(t, active_start + 0.3, active_until, fade_in=0.6, fade_out=0.9)
                fo = ramp(t, active_start + 1.2, active_until, fade_in=0.6, fade_out=0.9)
            set_label(voice_quote[i], 0.072, fq)
            set_label(voice_obs[i], 0.040, fo)
        # POZOSTANIE / REFLEKSJA
        for i, node in enumerate(residue_lines):
            set_label(node, 0.058 if i == 0 else 0.052,
                      ramp(t, *residue_windows[i], fade_in=1.0, fade_out=1.0))
        for i, node in enumerate(reflex_questions):
            set_label(node, 0.050, ramp(t, *reflex_windows[i], grow=1.2))
    else:
        for node in (intro_lines + voice_quote + voice_obs + residue_lines + reflex_questions
                     + [observe_prompt] + progress_labels):
            set_label(node, 0.05, 0.0)

    end_on = 1.0 if state == 'END' else 0.0
    set_label(end_title, 0.060, end_on)
    set_label(end_hint, 0.040, end_on)

    # Пауза (поверх всего, только во время RUN)
    set_label(pause_label, 0.060, 1.0 if (paused and state == 'RUN') else 0.0)


def update_tint(t):
    """Медленно меняет цвета салона (картины остаются постоянными)."""
    if active_voice >= 0 and active_kind == 'early' and t < active_until:
        # Игрок вызвал голос раньше срока — зал принимает его тон
        target = voices[active_voice][1]
    elif state == 'ATTRACT':
        target = BASE
    elif state == 'END':
        target = AFTER
    elif t < T_VOICES:
        target = BASE
    elif t < T_G1_END:
        target = COOL
    elif t < T_G2_END:
        target = WARM
    elif t < T_G3_END:
        target = GREY
    else:
        target = AFTER
    dt = min(viz.getFrameElapsed(), 0.1)
    k = min(1.0, dt / 1.2)
    for group, entries in tint_groups.items():
        tr, tg, tb = target[group]
        for node, _base in entries:
            c = TINT_CUR[node]
            c[0] += (tr - c[0]) * k
            c[1] += (tg - c[1]) * k
            c[2] += (tb - c[2]) * k
            node.color(c[0], c[1], c[2])


def update_dust(t):
    for d in dust:
        ph = d['phase']
        d['node'].setPosition([d['x'] + 0.10 * math.sin(0.13 * t + ph),
                               d['y'] + 0.12 * math.sin(0.09 * t + 2.0 * ph),
                               d['z'] + 0.08 * math.sin(0.11 * t + ph)])
    # лампа «дышит»
    breath = 1.0 + 0.06 * math.sin(0.9 * t)
    lamp.color(LAMP_BASE[0] * breath, LAMP_BASE[1] * breath, LAMP_BASE[2] * breath)


def update_visuals(t):
    """Состояние «созвездия»: точки, линии, вуали, свечения, вспышка финала."""
    wall = time.monotonic() - WALL_START
    dt = min(viz.getFrameElapsed(), 0.1)

    # Видимость точек: от начала наблюдения, затухание через 3 с после голосов
    vis = 0.0
    if state == 'RUN':
        vis = min(1.0, max(0.0, (t - T_OBSERVE) / 1.5))
        vis = min(vis, max(0.0, (T_G3_END + 3.0 - t) / 3.0))

    # Вспышка полного открытия галереи (1.5 симуляционных секунды)
    flash = 0.0
    if t < climax_until:
        flash = max(0.0, (climax_until - t) / 1.5) * (0.6 + 0.4 * math.sin(wall * 20.0))

    for i, node in enumerate(points):
        pulse = 1.0 + 0.06 * math.sin(wall * 2.0 + i * 1.3)
        if i == selected_point:
            node.setScale([vis * pulse * (1.0 + flash) * 1.6] * 3)
            node.color(1.00, 0.97, 0.85)
        else:
            node.setScale([vis * pulse * (1.0 + flash)] * 3)
            node.color(0.95, 0.90, 0.75)

    for slot in range(10):
        if not line_used[slot]:
            continue
        for dot in line_pool[slot]:
            dot.setScale([vis * (1.0 + 0.6 * flash)] * 3)

    for v in veils:
        target_a = 0.0 if v['lifted'] else 0.96
        v['a'] += (target_a - v['a']) * min(1.0, dt / 1.2)
        if v['lifted'] and v['a'] < 0.02:
            v['node'].setScale([0, 0, 0])   # полностью скрыт — без артефактов глубины
        else:
            v['node'].setScale([1, 1, 1])
            v['node'].alpha(v['a'])

    for i, halo in enumerate(halos):
        t0, t1 = voices[i][0]
        glow = (t0 <= t < t1) or (active_voice == i and t < active_until)
        target = (0.26 + 0.08 * math.sin(wall * 1.7 + i)) if glow else 0.0
        HALO_A[i] += (target - HALO_A[i]) * min(1.0, dt / 0.8)
        if HALO_A[i] < 0.01:
            halo.setScale([0, 0, 0])
        else:
            halo.setScale([1, 1, 1])
            halo.alpha(HALO_A[i])


# Автотест: «руки», симулирующие игрока (соединения + вызовы голосов)
AUTOTEST_EVENTS = [
    (45.0, 'AE0', lambda: select_point(0)),
    (47.0, 'AE1', lambda: select_point(1)),      # линия 1-2 → вуаль 1
    (55.0, 'AE2', lambda: select_point(2)),
    (57.0, 'AE3', lambda: select_point(3)),      # линия 3-4 → вуаль 2
    (65.0, 'AE4', lambda: select_point(0)),
    (67.0, 'AE5', lambda: select_point(2)),      # линия 1-3 → вуаль 3
    (75.0, 'AE6', lambda: select_point(1)),
    (77.0, 'AE7', lambda: select_point(4)),      # линия 2-5 → вуаль 4 + вспышка
    (88.0, 'AE8', lambda: canvas_clicked(1)),    # ранний вызов голоса 2 (срежется на 100)
    (135.0, 'AE9', lambda: canvas_clicked(2)),   # клик во время голосов — отказ
    (200.0, 'AE10', lambda: canvas_clicked(0)),  # эхо голоса 1 (нейтрально)
]


def autotest_events():
    """Выполняет события автотеста по одному (в порядке времени)."""
    if not AUTOTEST or state != 'RUN' or paused:
        return
    for at, key, fn in AUTOTEST_EVENTS:
        if key not in fired and elapsed >= at:
            fired.add(key)
            fn()


# --------------------------------------------------------------------------- #
# Маркеры BIOPAC (по умолчанию OFF; TTL/NDT как в шаблоне)
# --------------------------------------------------------------------------- #

from collections import deque

server = None
ttl = None
marker_failed = False
ttl_queue = deque()
ttl_state = 'IDLE'
ttl_deadline = 0.0


def marker_error(exc):
    global marker_failed, ttl_state
    marker_failed = True
    ttl_queue.clear()
    ttl_state = 'IDLE'
    log('MARKER ERROR / BLAD MARKERA: %s %s' % (MARKER_MODE, exc))
    if ttl is not None:
        try:
            ttl.write(0, TTL_PORT)
        except Exception as reset_error:
            log('TTL ZERO FAILED / BLAD ZEROWANIA: %s' % reset_error)


if MARKER_MODE not in ('OFF', 'TTL', 'NDT'):
    raise ValueError('MARKER_MODE must be OFF, TTL or NDT')

try:
    if MARKER_MODE == 'NDT':
        import biopacndt
        server = biopacndt.AcqNdtQuickConnect()
        if server is None:
            raise RuntimeError('No AcqKnowledge server / Brak serwera')
    elif MARKER_MODE == 'TTL':
        if type(TTL_PORT) is not int or TTL_PORT <= 0:
            raise ValueError('Set verified TTL_PORT / Ustaw sprawdzony TTL_PORT')
        if TTL_PULSE_SECONDS <= 0 or TTL_GAP_SECONDS <= 0:
            raise ValueError('TTL times must be positive / Czasy TTL musza byc dodatnie')
        import vizparallel
        ttl = vizparallel
        ttl.write(0, TTL_PORT)
    log('MARKER MODE / TRYB: %s' % MARKER_MODE)
except Exception as exc:
    marker_error(exc)


def ttl_tick():
    global ttl_state, ttl_deadline
    if MARKER_MODE != 'TTL' or marker_failed:
        return
    now = time.monotonic()
    try:
        if ttl_state == 'HIGH' and now >= ttl_deadline:
            ttl.write(0, TTL_PORT)
            ttl_state = 'GAP'
            ttl_deadline = time.monotonic() + TTL_GAP_SECONDS
        elif ttl_state == 'GAP' and now >= ttl_deadline:
            ttl_state = 'IDLE'
        if ttl_state == 'IDLE' and ttl_queue:
            code, name = ttl_queue.popleft()
            ttl.write(code, TTL_PORT)
            sent = time.monotonic()
            ttl_state = 'HIGH'
            ttl_deadline = sent + TTL_PULSE_SECONDS
            log('TTL WRITE / ZAPIS %.3f %s %s' % (sent, code, name))
    except Exception as exc:
        marker_error(exc)


def marker(code, name):
    if type(code) is not int or not 1 <= code <= 255:
        raise ValueError('Marker code must be 1..255 / Kod musi byc 1..255')
    log('MARKER REQUEST / ZADANIE %s %.3f %s %s' % (MARKER_MODE, time.monotonic(), code, name))
    if MARKER_MODE == 'OFF':
        return
    if marker_failed:
        log('NOT SENT / NIE WYSLANO: %s %s' % (code, name))
        return
    if MARKER_MODE == 'NDT':
        try:
            server.insertGlobalEvent('stimulus', str(code), name)
        except Exception as exc:
            marker_error(exc)
    else:
        ttl_queue.append((code, name))
        if ttl_state == 'IDLE':
            ttl_tick()
        else:
            log('TTL QUEUED / W KOLEJCE: %s %s' % (code, name))


def marker_shutdown():
    if MARKER_MODE == 'TTL' and ttl is not None:
        if ttl_state == 'HIGH' or ttl_queue:
            log('TTL interrupted / Przerwany impuls lub kolejka: %s' % len(ttl_queue))
        ttl_queue.clear()
        try:
            ttl.write(0, TTL_PORT)
        except Exception as exc:
            marker_error(exc)


# --------------------------------------------------------------------------- #
# Машина состояний опыта
# --------------------------------------------------------------------------- #

state = 'ATTRACT'          # ATTRACT -> RUN -> END
paused = False
elapsed = 0.0              # симулированное время (секунды)
fired = set()              # коды маркеров, уже отправленные в этой сессии
wall_end = None            # настенное время конца (автотест)

PHASE_MARKERS = [
    (T_OBSERVE, 8, 'OBSERWACJA'),
    (T_VOICES, 10, 'GLOS_1'),
    (T_G1_END, 11, 'GLOS_2'),
    (T_G2_END, 12, 'GLOS_3'),
    (T_G3_END, 13, 'POZOSTANIE'),
    (T_RESIDUE, 14, 'REFLEKSJA'),
]


def start():
    global state, paused, elapsed
    if closing or state != 'ATTRACT':
        return
    state = 'RUN'
    paused = False
    elapsed = 0.0
    fired.clear()
    gameplay_reset()
    marker(1, 'START')
    log('START sesji / session start (SESSION_SECONDS=%s)' % SESSION_SECONDS)


def finish():
    global state, elapsed, wall_end
    if state != 'RUN':
        return
    state = 'END'
    elapsed = max(elapsed, T_REFLECTION)
    marker(2, 'KONIEC')
    wall_end = time.monotonic()
    log('KONIEC / session end (elapsed=%.1f)' % elapsed)


def end_early():
    if state == 'RUN':
        finish()


def pause_toggle():
    global paused
    if state != 'RUN':
        return
    paused = not paused
    marker(6 if paused else 7, 'PAUZA' if paused else 'WZNOW')
    log('PAUZA / paused=%s (elapsed=%.1f)' % (paused, elapsed))


def abort():
    global state, paused, elapsed
    if state == 'RUN' and 'ABORTED' not in fired:
        fired.add('ABORTED')
        marker(4, 'PRERWANE')
        log('PRERWANIE / aborted (elapsed=%.1f)' % elapsed)
    state = 'ATTRACT'
    paused = False
    elapsed = 0.0
    gameplay_reset()


def reset():
    if closing:
        return
    abort()
    home()
    marker(5, 'RESET')
    log('RESET / powrot do ekranu startowego')


def test_marker():
    if not closing:
        marker(3, 'TEST')


def check_phase_markers(t):
    for at, code, name in PHASE_MARKERS:
        if t >= at and code not in fired:
            fired.add(code)
            marker(code, name)
            log('ETAPA / phase %s @ t=%.1f' % (name, at))


def update():
    global elapsed, active_voice
    ttl_tick()
    if closing:
        if marker_failed or (ttl_state == 'IDLE' and not ttl_queue):
            viz.quit()
        return

    dt = min(viz.getFrameElapsed(), 0.1)
    buttons.update()

    # Автотест: автоматический старт и завершение работы
    if AUTOTEST and state == 'ATTRACT' and time.monotonic() - WALL_START >= AUTOSTART_AFTER:
        log('AUTOTEST autostart')
        start()

    if state == 'RUN':
        if not paused:
            elapsed += dt * TIMESCALE
        check_phase_markers(elapsed)
        # Аварийный вариант: если игрок не соединил линии — галерея открывается
        # сама с началом голосов (маркер 30, один раз за сессию)
        if open_count < 4 and elapsed >= T_VOICES:
            open_gallery(failsafe=True)
        # Запланированные голоса берут зал — ранний вызов уступает место
        if active_kind == 'early' and elapsed >= T_VOICES:
            active_voice = -1
        # Очистка истёкших показов раннего вызова / эха
        if active_voice >= 0 and elapsed >= active_until:
            active_voice = -1
        if elapsed >= SESSION_SECONDS and not paused:
            finish()

    t = elapsed
    scene_labels(t)
    update_tint(t)
    update_dust(time.monotonic() - WALL_START)
    update_visuals(t)
    autotest_events()

    # Автотест: завершить процесс через несколько секунд после KONIEC
    if AUTOTEST and wall_end is not None and time.monotonic() - wall_end >= AUTODONE_AFTER:
        log('AUTOTEST DONE')
        marker_shutdown()
        viz.quit()


closing = False


def request_exit():
    global closing
    if closing:
        return
    closing = True
    abort()
    # update() досылает TTL-импульсы перед выходом
    log('WYJSCIE / exit requested')


def on_exit():
    if not closing:
        abort()
    marker_shutdown()


buttons = ControllerButtons(display, [
    ('CONTROLLER_A_BUTTON', start),
    ('CONTROLLER_TRIGGER_BUTTON', test_marker),
    ('CONTROLLER_B_BUTTON', pause_toggle),
])
vizact.onkeydown(viz.KEY_RETURN, start)
vizact.onkeydown(viz.KEY_ESCAPE, request_exit)
vizact.onkeydown(' ', test_marker)
vizact.onkeydown('e', end_early)
vizact.onkeydown('p', pause_toggle)
vizact.onkeydown('r', reset)
vizact.onkeydown(viz.KEY_HOME, home)

# --- Механика «созвездия»: клавиши 1–5 (точки), Z/X/C (голоса), клик мыши ---
for _i in range(5):
    vizact.onkeydown(str(_i + 1), lambda _i=_i: select_point(_i))
vizact.onkeydown('z', lambda: canvas_clicked(0))
vizact.onkeydown('x', lambda: canvas_clicked(1))
vizact.onkeydown('c', lambda: canvas_clicked(2))


def on_mouse_click(*_args):
    """Клик левой кнопкой: точка — выбрать, голосовое полотно — вызов/эхо,
    вуаль — подсказка. Работает и на десктопе (мышь), и в VR (указатель
    контроллера — эмуляция мыши)."""
    if state != 'RUN' or paused or closing:
        return
    try:
        hit = viz.pick()
    except Exception:
        return
    if hit is None:
        return
    pos = hit.getPosition()

    # Локальные координаты точки относительно холста/вуали (дуга + поворот)
    def _loc(center, yaw, p):
        dx, dy, dz = p[0] - center[0], p[1] - center[1], p[2] - center[2]
        a = math.radians(-yaw)
        return (dx * math.cos(a) + dz * math.sin(a), dy,
                -dx * math.sin(a) + dz * math.cos(a))

    # Точки (сферы над холстами): расстояние до центра
    for i in range(5):
        pp = POINTS3D[i]
        if ((pos[0] - pp[0]) ** 2 + (pos[1] - pp[1]) ** 2
                + (pos[2] - pp[2]) ** 2) < 0.18 ** 2:
            select_point(i)
            return
    # Вуали (ткань поверх картины) — до открытия
    for v in veils:
        if v['lifted']:
            continue
        lx, ly, lz = _loc(v['pos'], v['yaw'], pos)
        if (abs(lz) < 0.30 and abs(lx) < v['w'] / 2 + 0.10
                and abs(ly) < v['h'] / 2 + 0.10):
            log('WELON JESZCZE ZAKRYTY / welon jeszcze zakryty — połącz punkty')
            return
    # Полотна: голосовые (ноктюрн, Рассвет, Странник) и якорь/свидетель
    for i in (1, 3, 4):
        w, h = CANVASES[i][2], CANVASES[i][3]
        lx, ly, lz = _loc(CANVAS_POS[i], CANVAS_YAW[i], pos)
        if (abs(lz) < 0.35 and abs(lx) < w / 2 + 0.10
                and abs(ly) < h / 2 + 0.10):
            canvas_clicked({1: 0, 3: 1, 4: 2}[i])
            return
    for i in (0, 2):
        w, h = CANVASES[i][2], CANVASES[i][3]
        lx, ly, lz = _loc(CANVAS_POS[i], CANVAS_YAW[i], pos)
        if (abs(lz) < 0.35 and abs(lx) < w / 2 + 0.10
                and abs(ly) < h / 2 + 0.10):
            log('KLIK: %s (%s) — bez akcji / no action' % (CANVASES[i][0], CANVASES[i][4]))
            return


vizact.onmousedown(viz.MOUSEBUTTON_LEFT, on_mouse_click)
viz.callback(viz.EXIT_EVENT, on_exit)
vizact.onupdate(0, update)

log('start / skrypt uruchomiony: tryb=%s, AUTOTEST=%s, TIMESCALE=%s' % (mode, AUTOTEST, TIMESCALE))
print('ENTER/A: START | P/B: PAUZA | R: RESET | E: KONIEC | SPACE: TEST | HOME | ESC: exit')
print('RUN: 1-5 — punkty konstelacji | Z/X/C — głos | klik LPM — interakcja | PPM+ruch — obrót')
