# -*- coding: utf-8 -*-
import viz
import vizact
import viztask
import vizshape
import time
import random

# ==============================================================================
# SCENA WYSTĄPIENIA (s36461) – zajęcia 3
# Doświadczenie VR (~5 min): CBT + biofeedback (tętno z zegarka) + sztuka
# ==============================================================================

# --- Konfiguracja czasu (łącznie 300 s = 5 minut) ---
INTRO_TIME = 30        # Wprowadzenie: 0:30
EXERCISE_TIME = 240    # Ćwiczenie: 4:00
OUTRO_TIME = 30        # Zakończenie: 0:30
THOUGHT_ROTATE_SEC = 15  # Co ile sekund zmieniają się myśli nad głowami

# --- Konfiguracja biofeedbacku (tętno BPM) ---
HR_CALM_THRESHOLD = 80     # <= 80 BPM: spokój (ciepłe otoczenie, pozytywne myśli)
HR_TENSE_THRESHOLD = 95    # >= 95 BPM: napięcie (chłodne otoczenie, krytyczne myśli)

current_hr = 98
current_hr_state = None

# --- Stan doświadczenia ---
current_stage = "READY"
is_running = False
aborted = False
session_task = None
session_start_ts = None

# --- Pule myśli nad głowami widowni ---
THOUGHTS_TENSE = [
    "Co on mówi?",
    "Patrz, jak on wygląda...",
    "Chyba się stresuje.",
    "Zaraz się pomyli.",
    "Trochę to chaotyczne.",
    "Dlaczego mówi tak szybko?",
    "Wszyscy na niego patrzą."
]

THOUGHTS_NEUTRAL = [
    "Ciekawe, co będzie dalej.",
    "Słucham uważnie.",
    "Zaczyna się rozkręcać.",
    "Spokojnie, dajmy mu chwilę.",
    "Interesujący początek.",
    "Widać, że łapie rytm.",
    "Dobrze, że kontynuuje."
]

THOUGHTS_CALM = [
    "Fajnie się go słucha!",
    "Dobrze mu idzie.",
    "Ciekawy temat!",
    "Wygląda bardzo naturalnie.",
    "Świetna energia na scenie.",
    "Mówi spokojnie i pewnie.",
    "Chętnie posłucham więcej."
]

# --- Programowe znaczniki (markery) pod BIOPAC / logi ---
def send_marker(label):
    wall_time = time.strftime("%H:%M:%S")
    elapsed = 0.0 if session_start_ts is None else (time.time() - session_start_ts)
    print(f"[MARKER {wall_time} | +{elapsed:06.2f}s] {label} | HR={current_hr} BPM")

# --- Inicjalizacja sceny Vizard ---
viz.go()
viz.MainView.setPosition([0, 1.65, 0])  # Pozycja mówiącego na scenie
viz.MainView.lookAt([0, 1.5, 4.5])

# Przyciemnienie domyślnego światła kamery, aby barwy nastroju były wyraźne
head_light = viz.MainView.getHeadLight()
head_light.intensity(0.30)

# Oświetlenie sceniczne i wypełniające (zmieniają kolor zależnie od tętna)
stage_light = viz.addLight()
stage_light.position(0, 4.5, 1.5, 1)  # Światło punktowe nad sceną
stage_light.intensity(1.25)

audience_light = viz.addLight()
audience_light.position(0, 3.0, -1.0, 0)  # Światło kierunkowe w stronę widowni
audience_light.intensity(0.65)

# Minimalistyczna podłoga sceny i widowni (górna powierzchnia na y=0 pod VR)
stage_floor = vizshape.addBox(size=[9.0, 0.2, 9.0], color=[0.16, 0.15, 0.20])
stage_floor.setPosition([0, -0.1, 2.5])

# Subtelny znacznik krawędzi sceny przed użytkownikiem
stage_edge = vizshape.addBox(size=[4.5, 0.04, 0.08], color=[0.55, 0.50, 0.65])
stage_edge.setPosition([0, 0.02, 1.4])

# --- Interfejs tekstowy (HUD) ---
hud_text = viz.addText(
    "SCENA WYSTĄPIENIA\n"
    "Wciśnij SPACJĘ, aby rozpocząć 5-minutowe doświadczenie.",
    parent=viz.SCREEN
)
hud_text.setPosition([0.04, 0.94])
hud_text.alignment(viz.ALIGN_LEFT_TOP)
hud_text.fontSize(20)
hud_text.color(viz.WHITE)

timer_hud = viz.addText("Etap: GOTOWY | Czas: 05:00", parent=viz.SCREEN)
timer_hud.setPosition([0.04, 0.16])
timer_hud.alignment(viz.ALIGN_LEFT_BOTTOM)
timer_hud.fontSize(17)
timer_hud.color([0.85, 0.90, 1.0])

hr_hud = viz.addText(f"Tętno (zegarek): {current_hr} BPM", parent=viz.SCREEN)
hr_hud.setPosition([0.04, 0.10])
hr_hud.alignment(viz.ALIGN_LEFT_BOTTOM)
hr_hud.fontSize(17)
hr_hud.color([1.0, 0.85, 0.55])

controls_hud = viz.addText(
    "SPACJA = Start/Restart | R = Przerwij | ESC = Wyjście | Strzałki GÓRA/DÓŁ = Symulacja tętna",
    parent=viz.SCREEN
)
controls_hud.setPosition([0.04, 0.03])
controls_hud.alignment(viz.ALIGN_LEFT_BOTTOM)
controls_hud.fontSize(13)
controls_hud.color([0.75, 0.75, 0.75])

# --- Stylizowana widownia patrząca na użytkownika + unoszące się dymki myśli ---
audience_members = []
thought_bubbles = []

def create_audience():
    positions = [
        (-2.8, 0.0, 4.9),
        (-1.4, 0.0, 4.3),
        (0.0,  0.0, 4.1),
        (1.4,  0.0, 4.3),
        (2.8,  0.0, 4.9),
    ]
    for idx, (x, y, z) in enumerate(positions):
        group = viz.addGroup()
        group.setPosition([x, y, z])

        # Rzeźbiarska sylwetka (stoi prosto w pionie)
        body = vizshape.addCylinder(height=1.1, radius=0.24, parent=group)
        body.setPosition([0, 0.55, 0])

        head = vizshape.addSphere(radius=0.18, parent=group)
        head.setPosition([0, 1.32, 0])

        # Punkty oczu po stronie +Z (kierunek lookAt) – wyraźny wzrok na użytkownika
        left_eye = vizshape.addSphere(radius=0.024, color=viz.WHITE, parent=group)
        left_eye.setPosition([-0.06, 1.35, 0.165])
        left_eye.disable(viz.LIGHTING)

        right_eye = vizshape.addSphere(radius=0.024, color=viz.WHITE, parent=group)
        right_eye.setPosition([0.06, 1.35, 0.165])
        right_eye.disable(viz.LIGHTING)

        # Obrót tylko w poziomie (y=0), żeby postacie nie odchylały się do tyłu
        group.lookAt([0, 0, 0])
        group.visible(viz.OFF)

        # Dymek myśli nad głową (płaski tekst 3D z wyłączonym cieniowaniem dla czytelności)
        bubble = viz.addText(THOUGHTS_TENSE[idx], parent=group)
        bubble.setPosition([0, 1.76, 0])
        bubble.setScale([0.15, 0.15, 0.15])
        bubble.alignment(viz.ALIGN_CENTER_BOTTOM)
        bubble.billboard(viz.BILLBOARD_VIEW)
        bubble.disable(viz.LIGHTING)
        bubble.visible(viz.OFF)

        # Subtelna animacja unoszenia się dymków w powietrzu
        float_anim = vizact.sequence(
            vizact.moveTo([0, 1.84, 0], time=1.6 + idx * 0.15),
            vizact.moveTo([0, 1.74, 0], time=1.6 + idx * 0.15),
            viz.FOREVER
        )
        bubble.addAction(float_anim)

        audience_members.append((group, body, head))
        thought_bubbles.append(bubble)

create_audience()

def set_audience_visible(show_audience, show_bubbles):
    for (group, _, _) in audience_members:
        group.visible(viz.ON if show_audience else viz.OFF)
    for bubble in thought_bubbles:
        bubble.visible(viz.ON if show_bubbles else viz.OFF)

def get_thoughts_pool_for_state(state):
    if state == "CALM":
        return THOUGHTS_CALM
    elif state == "TENSE":
        return THOUGHTS_TENSE
    return THOUGHTS_NEUTRAL

def refresh_thought_texts():
    pool = get_thoughts_pool_for_state(current_hr_state or "TENSE")
    chosen = random.sample(pool, len(thought_bubbles))
    for bubble, text in zip(thought_bubbles, chosen):
        bubble.message(text)

# --- Dynamiczna zmiana stylistyki otoczenia i myśli na podstawie tętna ---
def apply_biofeedback_visuals():
    global current_hr_state

    if current_hr <= HR_CALM_THRESHOLD:
        new_state = "CALM"
        state_pl = "SPOKÓJ"
        viz.clearcolor(0.18, 0.25, 0.28)        # Ciepłe, przyjemne tło
        stage_light.color(1.0, 0.90, 0.72)      # Złoto-bursztynowe światło
        audience_light.color(0.95, 0.92, 0.85)
        stage_floor.color(0.24, 0.26, 0.25)
        stage_edge.color(0.95, 0.82, 0.55)
        audience_color = [0.65, 0.82, 0.75]
        bubble_color = [0.82, 1.0, 0.82]
    elif current_hr >= HR_TENSE_THRESHOLD:
        new_state = "TENSE"
        state_pl = "NAPIĘCIE"
        viz.clearcolor(0.05, 0.04, 0.10)        # Ciemny, chłodny granat/fiolet
        stage_light.color(0.72, 0.76, 1.0)      # Chłodne, surowe światło
        audience_light.color(0.65, 0.65, 0.90)
        stage_floor.color(0.13, 0.12, 0.18)
        stage_edge.color(0.55, 0.35, 0.55)
        audience_color = [0.36, 0.33, 0.54]
        bubble_color = [1.0, 0.68, 0.68]
    else:
        new_state = "NEUTRAL"
        state_pl = "PRZEJŚCIOWY"
        viz.clearcolor(0.10, 0.14, 0.20)        # Neutralny niebiesko-szary
        stage_light.color(0.92, 0.92, 0.96)
        audience_light.color(0.85, 0.88, 0.92)
        stage_floor.color(0.18, 0.19, 0.22)
        stage_edge.color(0.70, 0.75, 0.85)
        audience_color = [0.52, 0.60, 0.70]
        bubble_color = [0.96, 0.96, 0.82]

    hr_hud.message(f"Tętno (zegarek): {current_hr} BPM ({state_pl})")

    for (_, body, head) in audience_members:
        body.color(audience_color)
        head.color(audience_color)

    for bubble in thought_bubbles:
        bubble.color(bubble_color)

    if new_state != current_hr_state:
        current_hr_state = new_state
        refresh_thought_texts()
        if is_running:
            send_marker(f"HR_STATE_{new_state}")

# Miejsce na docelowe pobieranie tętna z zegarka (np. BLE / UDP / OSC)
def update_hr_from_watch(new_bpm):
    global current_hr
    current_hr = max(50, min(160, int(new_bpm)))
    apply_biofeedback_visuals()

# Symulacja zmian tętna klawiaturą (do testów na monitorze bez zegarka)
def increase_hr():
    update_hr_from_watch(current_hr + 5)

def decrease_hr():
    update_hr_from_watch(current_hr - 5)

vizact.onkeydown(viz.KEY_UP, increase_hr)
vizact.onkeydown(viz.KEY_DOWN, decrease_hr)

apply_biofeedback_visuals()

# --- Pomocnicza funkcja formatowania czasu MM:SS ---
def format_time(seconds):
    mins = seconds // 60
    secs = seconds % 60
    return f"{mins:02d}:{secs:02d}"

# --- Główny przebieg 5-minutowego doświadczenia (3 etapy) ---
def run_experience():
    global current_stage, is_running, aborted, session_task, session_start_ts
    is_running = True
    aborted = False
    session_start_ts = time.time()

    send_marker("SESSION_START")

    # 1. WPROWADZENIE (30 s)
    current_stage = "INTRO"
    send_marker("STAGE_INTRO_START")
    set_audience_visible(show_audience=False, show_bubbles=False)
    hud_text.message(
        "ETAP 1/3: WPROWADZENIE\n"
        "Stoisz na scenie. Za chwilę pojawi się widownia.\n"
        "Zwolnij oddech – im niższe Twoje tętno, tym przyjaźniejsze otoczenie i myśli.\n"
        "W każdej chwili możesz przerwać klawiszem R."
    )
    for sec in range(INTRO_TIME, 0, -1):
        if aborted:
            return
        timer_hud.message(f"Etap 1/3: Wprowadzenie | Pozostało: {format_time(sec)}")
        yield viztask.waitTime(1.0)

    # 2. ĆWICZENIE (4:00)
    current_stage = "EXERCISE"
    send_marker("STAGE_EXERCISE_START")
    set_audience_visible(show_audience=True, show_bubbles=True)
    refresh_thought_texts()
    apply_biofeedback_visuals()
    hud_text.message(
        "ETAP 2/3: ĆWICZENIE\n"
        "Rozpocznij wystąpienie na wybrany temat i utrzymuj spokojny oddech.\n"
        "Obserwuj dymki nad widownią – gdy obniżysz tętno, zmienią się na wspierające."
    )
    for elapsed in range(EXERCISE_TIME):
        if aborted:
            return
        remaining = EXERCISE_TIME - elapsed
        timer_hud.message(f"Etap 2/3: Ćwiczenie | Pozostało: {format_time(remaining)}")
        if elapsed > 0 and elapsed % THOUGHT_ROTATE_SEC == 0:
            refresh_thought_texts()
        yield viztask.waitTime(1.0)

    # 3. ZAKOŃCZENIE (30 s)
    current_stage = "OUTRO"
    send_marker("STAGE_OUTRO_START")
    set_audience_visible(show_audience=True, show_bubbles=False)
    hud_text.message(
        "ETAP 3/3: ZAKOŃCZENIE\n"
        "Świetna robota – przeszedłeś pełne wystąpienie.\n"
        "Zauważ, jak regulacja oddechu i tętna zmienia atmosferę wokół Ciebie.\n"
        "Możesz wyjść (ESC) lub wcisnąć SPACJĘ, aby powtórzyć."
    )
    for sec in range(OUTRO_TIME, 0, -1):
        if aborted:
            return
        timer_hud.message(f"Etap 3/3: Zakończenie | Pozostało: {format_time(sec)}")
        yield viztask.waitTime(1.0)

    send_marker("SESSION_END")
    current_stage = "FINISHED"
    is_running = False
    session_task = None
    timer_hud.message("Etap: ZAKOŃCZONO | Wciśnij SPACJĘ (restart) lub ESC (wyjście)")

# --- Bezpieczne uruchamianie, przerwanie i restart ---
def stop_current_task():
    global session_task
    if session_task is not None:
        try:
            session_task.remove()
        except Exception:
            pass
        session_task = None

def start_or_restart():
    global session_task, aborted, current_hr_state
    stop_current_task()
    aborted = False
    current_hr_state = None
    update_hr_from_watch(98)  # Reset startowego tętna (stan napięcia)
    session_task = viztask.schedule(run_experience())

def abort_experience():
    global aborted, is_running, current_stage
    if is_running:
        aborted = True
        is_running = False
        current_stage = "ABORTED"
        stop_current_task()
        set_audience_visible(show_audience=False, show_bubbles=False)
        send_marker("SESSION_ABORTED")
        timer_hud.message("Etap: PRZERWANO | Wciśnij SPACJĘ, aby uruchomić ponownie")
        hud_text.message(
            "Doświadczenie zostało bezpiecznie przerwane.\n"
            "Wciśnij SPACJĘ, aby zacząć od nowa, lub ESC, aby wyjść."
        )

def on_exit():
    if is_running:
        send_marker("SESSION_ABORTED")

vizact.onkeydown(' ', start_or_restart)
vizact.onkeydown('r', abort_experience)
vizact.onkeydown('R', abort_experience)
viz.callback(viz.EXIT_EVENT, on_exit)
