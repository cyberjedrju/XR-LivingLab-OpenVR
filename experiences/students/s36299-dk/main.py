# -*- coding: utf-8 -*-
"""Три голоса, одна картина — VR-опыт (примерно 5 минут).

Автор: Davyd Kulikov (s36299-DK), 2026. Лицензия: GPL-3.0 (совместима с репозиторием).
Источник: https://github.com/s36299-DK/XR-soVaa15 (каталог: experiences/students/s36299-dk)

Концепция
---------
Маленькая ночная галерея с одной картиной («Próg», генеративная, assets/dzielo.png).
Участник сначала наблюдает за картиной, затем три голоса произносят три разные
оценки одной и той же работы: печаль, надежду и безразличие. Салон медленно меняет
цвета вместе с голосами, но сама картина остаётся неизменной. В конце голоса исчезают,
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
5 RESET, 6 PAUZA, 7 WZNOW, 8 OBSERWACJA, 10/11/12 GŁOSY, 13 POZOSTANIE, 14 REFLEKSJA.

Управление: ENTER/A — старт · P/B — пауза · R — перезапуск · E — завершение досрочно
· SPACE/спуск — тестовый маркер · HOME — центр обзора · ESC — выход.

Запуск: Vizard 8 → F5 (Desktop: стрелки вращают обзор).
Переменные окружения (только для тестов): XR_AUTOTEST=1 (авто-старт + лог),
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

# --------------------------------------------------------------------------- #
# Конфигурация
# --------------------------------------------------------------------------- #

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
PAINTING_FILE = os.path.join('assets', 'dzielo.png')

MARKER_MODE = 'OFF'      # 'OFF', 'TTL', 'NDT' — см. раздел маркеров BIOPAC ниже
TTL_PORT = None          # проверенный адрес LPT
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

VIEW_POS = [0.0, 1.55, -1.2]   # позиция глаз на мониторе (VR: floor.origin)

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

# Desktop: стрелки вращают обзор. VR: отслеживание головы, без искусственного движения.
yaw = pitch = 0.0


def look():
    global yaw, pitch
    if mode != 'DESKTOP':
        return
    dt = min(viz.getFrameElapsed(), .1)
    yaw += 55 * dt * (int(viz.key.isDown(viz.KEY_RIGHT)) - int(viz.key.isDown(viz.KEY_LEFT)))
    pitch += 40 * dt * (int(viz.key.isDown(viz.KEY_DOWN)) - int(viz.key.isDown(viz.KEY_UP)))
    pitch = max(-80, min(80, pitch))
    viz.MainView.setEuler([yaw, pitch, 0])


def home():
    global yaw, pitch
    if mode == 'DESKTOP':
        yaw = pitch = 0.0
        viz.MainView.setPosition(VIEW_POS)
        viz.MainView.setEuler([0, 0, 0])


# --------------------------------------------------------------------------- #
# Сцена: ночная галерея
# --------------------------------------------------------------------------- #

viz.clearcolor(0.02, 0.02, 0.035)

def box(size, pos, color, lighting=True):
    node = vizshape.addBox(size=size)
    node.setPosition(pos)
    node.color(color)
    if not lighting:
        node.disable(viz.LIGHTING)
    return node

floor = box([7.6, 0.10, 6.0], [0, -0.05, 0], BASE['floor'])
ceiling = box([7.6, 0.10, 6.0], [0, 3.25, 0], BASE['ceiling'])
wall_front = box([7.6, 3.2, 0.12], [0, 1.6, 2.86], BASE['walls'])    # стена с картиной
wall_back = box([7.6, 3.2, 0.12], [0, 1.6, -2.86], BASE['walls'])
wall_left = box([0.12, 3.2, 5.72], [-3.74, 1.6, 0], BASE['walls'])
wall_right = box([0.12, 3.2, 5.72], [3.74, 1.6, 0], BASE['walls'])

tint_groups = {
    'floor': [(floor, BASE['floor'])],
    'walls': [(wall_front, BASE['walls']), (wall_back, BASE['walls']),
              (wall_left, BASE['walls']), (wall_right, BASE['walls'])],
    'ceiling': [(ceiling, BASE['ceiling'])],
}
TINT_CUR = {}  # узел -> текущий цвет [r,g,b] (у API Vizard нет геттеров)
for _entries in tint_groups.values():
    for _node, _base in _entries:
        TINT_CUR[_node] = list(_base)

# Скамья
box([1.7, 0.09, 0.5], [0, 0.45, 0.3], (0.16, 0.12, 0.09))
box([0.09, 0.45, 0.42], [-0.72, 0.225, 0.3], (0.13, 0.10, 0.08))
box([0.09, 0.45, 0.42], [0.72, 0.225, 0.3], (0.13, 0.10, 0.08))

# Картина «Próg»: рама + холст с текстурой (картина никогда не меняет цвета)
FRAME = (0.12, 0.09, 0.07)
box([2.04, 0.09, 0.07], [0, 2.295, 2.75], FRAME)
box([2.04, 0.09, 0.07], [0, 1.005, 2.75], FRAME)
box([0.09, 1.38, 0.07], [-0.945, 1.65, 2.75], FRAME)
box([0.09, 1.38, 0.07], [0.945, 1.65, 2.75], FRAME)

canvas = vizshape.addQuad(size=[1.8, 1.2])
canvas.setPosition([0, 1.65, 2.79])
canvas.disable(viz.LIGHTING)
try:
    painting_tex = viz.addTexture(os.path.join(PROJECT_DIR, PAINTING_FILE))
    canvas.texture(painting_tex)
    log('obraz wczytany / painting loaded: %s' % PAINTING_FILE)
except Exception as exc:
    # запасной вариант: однотонно тёмный холст (без текстуры)
    canvas.color(0.10, 0.09, 0.12)
    log('BRAK PLIKU OBRAZU / missing painting file: %s (%s) — patrz pl/INSTRUKCJA.md'
        % (os.path.join(PROJECT_DIR, PAINTING_FILE), exc))

# Лампа над картиной (слегка «дышит»)
LAMP_BASE = (0.95, 0.85, 0.62)
lamp = box([1.7, 0.06, 0.12], [0, 2.62, 2.62], LAMP_BASE, lighting=False)

# Табличка рядом с картиной
placard = box([0.46, 0.34, 0.02], [1.62, 1.45, 2.79], (0.82, 0.80, 0.75), lighting=False)


def label(text, pos, scale, color=TEXT_COLOR):
    node = viz.addText3D(text)
    node.alignment(viz.ALIGN_CENTER_CENTER)
    node.setPosition(pos)
    node.setScale([0, 0, 0])
    node.color(color)
    node.disable(viz.LIGHTING)
    return node


placard_lines = [
    label('Próg', [1.62, 1.54, 2.775], 0.030, (0.20, 0.18, 0.16)),
    label('Davyd Kulikov, 2026', [1.62, 1.46, 2.775], 0.020, (0.28, 0.26, 0.24)),
    label('obraz generatywny · GPL-3.0', [1.62, 1.38, 2.775], 0.018, (0.34, 0.32, 0.30)),
]
for node, s in zip(placard_lines, (0.030, 0.020, 0.018)):
    node.setScale([s, s, s])  # табличка статична, не анимируется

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
        'z': _dust_rng.uniform(0.6, 2.5),
        'phase': _dust_rng.uniform(0, math.tau),
    })

# --------------------------------------------------------------------------- #
# Тексты опыта
# --------------------------------------------------------------------------- #

attract_title = label('Trzy głosy, jeden obraz', [0, 2.35, 1.0], 0.100)
attract_sub = label('doświadczenie VR · ok. 5 minut', [0, 2.12, 1.0], 0.042, TEXT_DIM)
attract_hint = label('ENTER / A — start    P / B — pauza    R — restart\nHOME — widok    ESC — wyjście',
                     [0, 1.90, 1.0], 0.040, TEXT_DIM)
attract_hint2 = label('SPACJA / spust — marker testowy (3)', [0, 1.70, 1.0], 0.032, TEXT_DIM)

intro_lines = [
    label('Usiądź wygodnie i spójrz na obraz przed Tobą.', [0, 1.95, 1.3], 0.050),
    label('Zaraz pojawią się trzy głosy opisujące ten sam obraz.', [0, 1.80, 1.3], 0.050),
    label('To chwila uważności: zauważaj myśli i reakcje,\n'
          'ale nie musisz im wierzyć ani ich odrzucać.',
          [0, 1.60, 1.3], 0.044),
]

observe_prompt = label('Zostań chwilę tylko z obrazem.\nJak się czujesz, gdy na niego patrzysz?',
                       [0, 0.72, 2.78], 0.040, TEXT_DIM)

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
voice_quote = [label(v[2], [0, 2.00, 1.25], 0.072) for v in voices]
voice_obs = [label(v[3], [0, 1.70, 1.25], 0.040, TEXT_DIM) for v in voices]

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
    set_label(attract_title, 0.100, attract_on)
    set_label(attract_sub, 0.042, attract_on)
    set_label(attract_hint, 0.040, attract_on)
    set_label(attract_hint2, 0.032, attract_on)

    if state == 'RUN':
        # INTRO
        intro_windows = [(1.0, T_OBSERVE), (12.0, T_OBSERVE), (22.0, T_OBSERVE)]
        for i, node in enumerate(intro_lines):
            set_label(node, 0.050 if i < 2 else 0.044, ramp(t, *intro_windows[i]))
        # OBSERWACJA
        set_label(observe_prompt, 0.040, ramp(t, T_OBSERVE, T_VOICES, fade_in=1.2, fade_out=1.2))
        # GŁOSY
        for i, (window, _tint, _quote, _obs) in enumerate(voices):
            t0, t1 = window
            set_label(voice_quote[i], 0.072, ramp(t, t0 + 0.5, t1 - 1.0, grow=1.5))
            set_label(voice_obs[i], 0.040, ramp(t, t0 + 1.5, t1 - 1.0, grow=1.5))
        # POZOSTANIE / REFLEKSJA
        for i, node in enumerate(residue_lines):
            set_label(node, 0.058 if i == 0 else 0.052,
                      ramp(t, *residue_windows[i], fade_in=1.0, fade_out=1.0))
        for i, node in enumerate(reflex_questions):
            set_label(node, 0.050, ramp(t, *reflex_windows[i], grow=1.2))
    else:
        for node in (intro_lines + voice_quote + voice_obs + residue_lines + reflex_questions
                     + [observe_prompt]):
            set_label(node, 0.05, 0.0)

    end_on = 1.0 if state == 'END' else 0.0
    set_label(end_title, 0.060, end_on)
    set_label(end_hint, 0.040, end_on)

    # Пауза (поверх всего, только во время RUN)
    set_label(pause_label, 0.060, 1.0 if (paused and state == 'RUN') else 0.0)


def update_tint(t):
    """Медленно меняет цвета салона (картина остаётся постоянной)."""
    if state == 'ATTRACT':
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
    global elapsed
    ttl_tick()
    if closing:
        if marker_failed or (ttl_state == 'IDLE' and not ttl_queue):
            viz.quit()
        return

    dt = min(viz.getFrameElapsed(), 0.1)
    look()
    buttons.update()

    # Автотест: автоматический старт и завершение работы
    if AUTOTEST and state == 'ATTRACT' and time.monotonic() - WALL_START >= AUTOSTART_AFTER:
        log('AUTOTEST autostart')
        start()

    if state == 'RUN':
        if not paused:
            elapsed += dt * TIMESCALE
        check_phase_markers(elapsed)
        if elapsed >= SESSION_SECONDS and not paused:
            finish()

    t = elapsed
    scene_labels(t)
    update_tint(t)
    update_dust(time.monotonic() - WALL_START)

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
viz.callback(viz.EXIT_EVENT, on_exit)
vizact.onupdate(0, update)

log('start / skrypt uruchomiony: tryb=%s, AUTOTEST=%s, TIMESCALE=%s' % (mode, AUTOTEST, TIMESCALE))
print('ENTER/A: START | P/B: PAUZA | R: RESET | E: KONIEC | SPACE: TEST | HOME | ESC: exit')
