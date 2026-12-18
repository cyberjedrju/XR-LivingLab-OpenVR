import viz
import vizact
import vizshape
import math
import time
import os

# =========================================================
# 1. USTAWIENIA GŁÓWNE I INICJALIZACJA
# =========================================================
viz.setMultiSample(4)
viz.go()

# Pozycja leżąca/półleżąca na polanie, wzrok skierowany w górę na niebo
viz.MainView.setPosition([0, 0.4, 0])
viz.MainView.setEuler([0, -45, 0])
viz.clearcolor(0.02, 0.03, 0.08)

# Czasy etapów w sekundach (łącznie 5 min = 300 s)
INTRO_DURATION = 45.0
EXERCISE_DURATION = 225.0  # 3 min 45 s
END_DURATION = 30.0

current_stage = 'idle'
session_active = False
timers = []

# =========================================================
# 2. PROGRAMOWE ZNACZNIKI (MARKERY) BIOPAC
# =========================================================
MARKER_LOG = 'markers_log.csv'

def send_marker(label, code):
    """Zapisuje znacznik do konsoli i pliku CSV (bez fizycznego BIOPAC)."""
    timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
    line = f'{timestamp},{code},{label}\n'
    print(f'[BIOPAC MARKER] {code} - {label} ({timestamp})')
    try:
        header_needed = not os.path.exists(MARKER_LOG)
        with open(MARKER_LOG, 'a', encoding='utf-8') as f:
            if header_needed:
                f.write('timestamp,code,label\n')
            f.write(line)
    except Exception as e:
        print('Błąd zapisu markera:', e)

# =========================================================
# 3. SCENA 3D: NIEBO 360° (HDRI), POLANA I 3 KONSTELACJE
# =========================================================
# Podłoże (ciemna polana)
ground = vizshape.addPlane(size=(100, 100), axis=vizshape.AXIS_Y)
ground.color(0.03, 0.09, 0.04)

# Kopuła nocnego nieba z Twojej tekstury (ambientCG, CC0)
sky_path = 'assets/NightSkyHDRI003_4K_TONEMAPPED.jpg'
if os.path.exists(sky_path):
    sky_dome = vizshape.addSphere(radius=60, slices=48, stacks=48, flipFaces=True)
    sky_tex = viz.addTexture(sky_path)
    sky_dome.texture(sky_tex)
    sky_dome.disable(viz.LIGHTING)
else:
    print(f'UWAGA: Nie znaleziono pliku {sky_path} – używam ciemnego tła.')

def create_constellation(points, edges, color=(0.65, 0.85, 1.0)):
    """Tworzy gładkie, świecące gwiazdy z delikatną poświatą i linie łączące konstelację."""
    group = viz.addGroup()
    lines = []

    # Gwiazdy konstelacji (małe jądro + jedna wewnętrzna poświata)
    for p in points:
        # 1. Jasne, małe jądro gwiazdy
        core = vizshape.addSphere(radius=0.07, slices=24, stacks=24, parent=group)
        core.setPosition(p)
        core.color(1.0, 1.0, 0.96)
        core.emissive(1.0, 1.0, 0.96)
        core.disable(viz.LIGHTING)

        # 2. Wewnętrzna poświata
        glow1 = vizshape.addSphere(radius=0.15, slices=24, stacks=24, parent=group)
        glow1.setPosition(p)
        glow1.color(0.8, 0.9, 1.0)
        glow1.emissive(0.8, 0.9, 1.0)
        glow1.alpha(0.28)
        glow1.disable(viz.LIGHTING)
        glow1.blendFunc(viz.GL_SRC_ALPHA, viz.GL_ONE)

    # Linie łączące gwiazdy
    for i, j in edges:
        viz.startLayer(viz.LINES)
        viz.lineWidth(2.0)
        viz.vertexColor(*color)
        viz.vertex(points[i])
        viz.vertex(points[j])
        line_node = viz.endLayer(parent=group)
        line_node.disable(viz.LIGHTING)
        line_node.alpha(0.0)
        lines.append(line_node)

    return group, lines

# Współrzędne 3 konstelacji na niebie nad użytkownikiem
wielki_woz_pts = [(-6, 14, 12), (-4, 15, 12), (-2, 14.5, 12), (0, 14, 12), (0.5, 12.2, 12), (3, 12.5, 12), (3.2, 14.5, 12)]
wielki_woz_edges = [(0,1), (1,2), (2,3), (3,4), (4,5), (5,6), (6,3)]

kasjopeja_pts = [(-10, 16, 10), (-8.5, 14, 10), (-7, 15.5, 10), (-5.5, 13.8, 10), (-4, 16, 10)]
kasjopeja_edges = [(0,1), (1,2), (2,3), (3,4)]

orion_pts = [(5, 17, 11), (8, 17.5, 11), (5.8, 14.5, 11), (6.5, 14.6, 11), (7.2, 14.7, 11), (5.2, 11.5, 11), (8.2, 12, 11)]
orion_edges = [(0,2), (1,4), (2,3), (3,4), (2,5), (4,6), (0,1), (5,6)]

group_c1, lines_c1 = create_constellation(wielki_woz_pts, wielki_woz_edges)
group_c2, lines_c2 = create_constellation(kasjopeja_pts, kasjopeja_edges)
group_c3, lines_c3 = create_constellation(orion_pts, orion_edges)

def fade_lines(line_list, target_alpha, duration=4.0):
    for node in line_list:
        node.addAction(vizact.fadeTo(target_alpha, time=duration))

def focus_constellation(group, line_list, active=True, duration=4.0):
    """Rozjaśnia i delikatnie powiększa aktywną konstelację (bez ruszania kamery)."""
    if active:
        fade_lines(line_list, 1.0, duration)
        group.addAction(vizact.sizeTo([1.08, 1.08, 1.08], time=duration))
    else:
        fade_lines(line_list, 0.25, duration)
        group.addAction(vizact.sizeTo([1.0, 1.0, 1.0], time=duration))

# =========================================================
# 4. AUDIO I INTERFEJS (TEKST NA EKRANIE)
# =========================================================
def load_audio_safe(path, volume=1.0, loop=False):
    if os.path.exists(path):
        audio = viz.addAudio(path)
        audio.volume(volume)
        audio.loop(viz.ON if loop else viz.OFF)
        return audio
    return None

# Balans: muzyka cicho w tle (25%), lektor wyraźnie głośniej (100%)
music = load_audio_safe('assets/clair_de_lune.mp3', volume=0.25, loop=True)


voice_intro = load_audio_safe('assets/instrukcja_etap1.wav', volume=1.0)
voice_ex = load_audio_safe('assets/instrukcja_etap2.wav', volume=1.0)
voice_end = load_audio_safe('assets/instrukcja_etap3.wav', volume=1.0)

hud_text = viz.addText('', parent=viz.SCREEN)
hud_text.setPosition(0.5, 0.18)
hud_text.alignment(viz.ALIGN_CENTER_BOTTOM)
hud_text.fontSize(22)
hud_text.color(0.95, 0.95, 1.0)

def stop_all_audio():
    for a in (music, voice_intro, voice_ex, voice_end):
        if a:
            a.stop()

# =========================================================
# 5. LOGIKA 3 ETAPÓW I TIMERY
# =========================================================
def clear_timers():
    for t in timers:
        t.remove()
    timers.clear()


def schedule(delay, func):
    t = vizact.ontimer2(delay, 0, func)
    timers.append(t)

def reset_constellations():
    for g, l in ((group_c1, lines_c1), (group_c2, lines_c2), (group_c3, lines_c3)):
        g.setScale([1.0, 1.0, 1.0])
        fade_lines(l, 0.0, 0.5)

def start_experience():
    """Etap 1: Wprowadzenie (0:00 - 0:45)."""
    global current_stage, session_active
    clear_timers()
    stop_all_audio()
    reset_constellations()

    current_stage = 'intro'
    session_active = True

    send_marker('START_EXPERIENCE', 1)

    hud_text.message(
        'NOCNE NIEBO – UWAŻNOŚĆ POD GWIAZDAMI\n\n'
        'Znajdź wygodną pozycję i skieruj wzrok w stronę nieba.\n'
        'W każdej chwili możesz przerwać (ESC) lub zrestartować (R).\n'
        'SPACJA – przejdź od razu do ćwiczenia.'
    )

    if music:
        music.play()
    if voice_intro:
        voice_intro.play()

    schedule(INTRO_DURATION, start_exercise)

def start_exercise():
    """Etap 2: Ćwiczenie właściwe (0:45 - 4:30)."""
    global current_stage
    if not session_active:
        return
    clear_timers()
    current_stage = 'exercise'
    hud_text.message('')

    if voice_intro:
        voice_intro.stop()
    if voice_ex:
        voice_ex.play()

    # Sekwencyjne podświetlanie konstelacji (3 x 75 s = 225 s)
    focus_constellation(group_c1, lines_c1, True, 4.0)                    # Wielki Wóz
    schedule(70.0, lambda: focus_constellation(group_c1, lines_c1, False, 4.0))
    schedule(75.0, lambda: focus_constellation(group_c2, lines_c2, True, 4.0))   # Kasjopeja
    schedule(145.0, lambda: focus_constellation(group_c2, lines_c2, False, 4.0))
    schedule(150.0, lambda: focus_constellation(group_c3, lines_c3, True, 4.0))  # Orion

    # Ostatnie 25 sekund: wszystkie konstelacje delikatnie widoczne razem
    schedule(200.0, lambda: (
        fade_lines(lines_c1, 0.65, 4.0),
        fade_lines(lines_c2, 0.65, 4.0),
        fade_lines(lines_c3, 0.65, 4.0),
    ))
    schedule(EXERCISE_DURATION, start_end)

def start_end():
    """Etap 3: Zakończenie (4:30 - 5:00)."""
    global current_stage, session_active
    clear_timers()
    current_stage = 'end'
    session_active = False

    for g, l in ((group_c1, lines_c1), (group_c2, lines_c2), (group_c3, lines_c3)):
        g.addAction(vizact.sizeTo([1.0, 1.0, 1.0], time=4.0))
        fade_lines(l, 0.0, 5.0)

    if voice_end:
        voice_end.play()

    send_marker('END_EXPERIENCE', 2)

    hud_text.message(
        'Dziękujemy za chwilę uważności.\n\n'
        'R – uruchom ponownie    |    ESC – wyjdź'
    )

def abort_experience():
    """Bezpieczne przerwanie w dowolnym momencie."""
    global current_stage, session_active
    if session_active:
        send_marker('ABORT_EXPERIENCE', 9)
    clear_timers()
    stop_all_audio()
    current_stage = 'aborted'
    session_active = False
    viz.quit()

# =========================================================
# 6. STEROWANIE KLAWIATURĄ I START
# =========================================================
def on_key_down(key):
    if key == ' ' and current_stage == 'intro':
        start_exercise()
    elif key in ('r', 'R'):
        start_experience()
    elif key == viz.KEY_ESCAPE:
        abort_experience()

viz.callback(viz.KEYDOWN_EVENT, on_key_down)

start_experience()