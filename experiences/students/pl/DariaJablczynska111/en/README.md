[Wersja polska](../pl/INSTRUKCJA.md)

# Stream of Calm (Strumień spokoju), beta 0.2

Author: Daria Jabłczyńska, 2026. Code licence: GPL-3.0. Based on `examples/leaves_on_stream` and `template/main.py` (XR Living Lab, GPL-3.0).

**Goal and mechanism (MBCT, mindful breathing / returning to an anchor):** a pulsing sphere above a forest stream paces breathing at 4 s in / 6 s out (optional; participants may breathe naturally). When the participant notices that their mind has wandered, they press SPACE or the trigger: a golden leaf drops onto the water and drifts away, and a prompt invites a gentle return to the breath. The goal is to practise noticing and returning, without judgement.

**Art:** a pastel low-poly landscape, a translucent light-sphere, the leaf as a metaphor for letting go of a thought, a sky that warms at the end, and a procedural stream soundscape with a soft bell at phase changes.

**Sequence (300 s of active time; pause stops the clock):** Introduction 0–30 s, Orientation 30–90 s, Breathing exercise 90–270 s, Closing 270–300 s, then the end screen.

**Controls:** ENTER/A start, SPACE/trigger notice a distraction, P/B pause, R abort and restart, ESC safe exit, M sound, H text, T test marker, arrows/HOME view (desktop).

**Markers:** 1 START, 2 END, 3 TEST, 4 ABORT, 5 RESET, 10–13 phase starts, 20 DISTRACTION_NOTED, 30/31 PAUSE/RESUME. `MARKER_MODE = 'OFF' | 'TTL' | 'NDT'`. Markers are also logged to `logs/*.csv` (time and code only, git-ignored).

**Tests:** flow logic passed with a mocked Vizard API. Desktop, VR and BIOPAC: NOT TESTED yet.

Research prototype, not a validated clinical intervention.
