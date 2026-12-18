[Polish version](../pl/INSTRUKCJA.md)

# Descent (Zanurzenie)

## Short concept description
- **Environment:** the interior of a submarine with a round hull, ribs, pipes, lamps and brass portholes on the left and right. A screen on the bow shows instructions and a depth gauge.
- **Exercise:** own MBCT-inspired idea. A gradual descent is a metaphor for moving attention from the outside world inward: observing the surroundings, then the breath, then thoughts, and finally reflecting on the sea floor. The session ends with a return to the light.
- **Psychological goal:** a safe space for self-reflection, created by gradually reducing external stimuli while keeping a sense of control.
- **Mechanism:**
  - attention narrows and then widens again, following the MBCT three-minute breathing space;
  - slow, paced breathing (6 breaths per minute);
  - decentring: thoughts are observed like jellyfish drifting past the window.
- **Role of art:** the portholes are frames for living paintings. The water colour shifts with depth from bright blue to black, like colour-field painting. At the bottom a generative light composition appears: waves of bioluminescence, the only light in the dark and an anchor for attention.
- **Current status (beta 0.5):**
  - full ~5-minute sequence: introduction, a 4-stage exercise, closing;
  - paced breathing with an animated circle and sound;
  - an instruction panel that appears below the line of sight when the participant looks at a window and gently follows their gaze;
  - ambient sounds;
  - abort and restart;
  - markers for start, end, abort and events relevant to the hypothesis.

## Authorship and citation
- Authors: Antoni Kucharczyk
- Year: 2026
- Project title: Descent (Zanurzenie)
- Original project URL: https://github.com/PJATK-AK/XR-LivingLab-OpenVR/tree/s35111/experiences/students/s35111
- Code licence: GPL-3.0
- Preferred citation: Kucharczyk, A. (2026). *Descent (Zanurzenie)* [VR experience, beta 0.5]. XR Living Lab, IP PAN. https://github.com/PJATK-AK/XR-LivingLab-OpenVR/tree/s35111/experiences/students/s35111
- Own contribution and prior work: based on the XR Living Lab minimal template (GPL-3.0), including the BIOPAC footer. Own contribution:
  - submarine scene (`lodz_geometria.py`) and lighting computed in code;
  - ~5-minute script and paced breathing;
  - the world outside the windows: fish, jellyfish, bubbles, bioluminescence;
  - procedurally synthesised sounds;
  - additional markers.

Authors retain copyright in their contributions. See the [collaboration and authorship rules](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/en/CONTRIBUTING.md).

## Psychological goal and mechanism
An own idea in the spirit of the catalogue's mindfulness exercises, inspired by MBCT. It draws on exercises 5 "Return to the anchor" and 6 "The artwork stays, judgements change". The session follows the shape of the MBCT three-minute breathing space, an hourglass: wide attention first, then narrowing, then widening again.

| Stage | Depth | Focus of attention | Mechanism |
|---|---|---|---|
| Introduction | 0 m | Surroundings, light, instructions | Orientation, safety, control |
| Exercise 1/4 | 30 m | Colours and moving fish | Mindful observation |
| Exercise 2/4 | 150 m | Breath paced by light | Slow breathing (6/min) |
| Exercise 3/4 | 500 m | Thoughts as jellyfish | Decentring |
| Exercise 4/4 | 1500 m | "What matters to me right now?" | Self-reflection with reduced stimuli |
| Closing | → 0 m | Back to light, body and surroundings | Widening attention, closure |

## Scientific sources
- Segal, Z. V., Williams, J. M. G., Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press. Three-minute breathing space, decentring.
- Lehrer, P. M., Gevirtz, R. (2014). Heart rate variability biofeedback: how and why does it work? *Frontiers in Psychology, 5*, 756. Slow breathing at about 6/min and HRV.
- XR Living Lab IP PAN psychological exercise catalogue, exercises 5 and 6.

## Art element and its function
- **Portholes as frames:** two round "canvases" whose water colour changes smoothly with depth. They carry the narrative; the camera does not move.
- **Light as material:** lamps dim together with daylight, and darkness is a deliberate part of the composition. During the breathing exercise the lamps and the circle on the screen "breathe" with the participant.
- **Fish at shallow depths:** colourful schools fade out with depth, and the outside world slowly recedes.
- **Jellyfish at 500 m:** translucent, pulsing figures drifting past. They are a visual metaphor for thoughts in the decentring exercise.
- **Bioluminescence at the bottom:** a generative composition of light points with slow waves passing through it. It is the only light in the dark and an anchor for reflection.
- **Sound:** waves at the surface turn into a calm, low hum in the deep. Descending plays a ballast hiss and bubbles, and the breathing exercise has soft inhale and exhale sounds.

## Procedure and duration
Time is controlled. At each stage SPACE starts working only after the key part, so the breathing exercise cannot be skipped. If the participant does not press SPACE, the submarine descends on its own after a while.

| Phase | What the participant sees and does | Time [s] | Markers |
|---|---|---|---|
| Start | Welcome screen, ENTER / SPACE / A | – | 1 START |
| **Introduction** (0 m) | 5 messages: welcome, "nothing to achieve", windows, how to exit. Then SPACE | 34–60 | – |
| **Exercise 1/4** (30 m) | Descent: bubbles, fish, changing water colour. Observation | 16–38 | 10 EXERCISE_START, 11 DEPTH_30 |
| **Exercise 2/4** (150 m) | Paced breathing: the circle grows on inhale (4 s) and shrinks on exhale (6 s), 3 cycles | 42–52 | 12 DEPTH_150, 15 BREATH_START, 16 BREATH_END |
| **Exercise 3/4** (500 m) | Lights dim, jellyfish drift past. Observing thoughts | 26–40 | 13 DEPTH_500 |
| **Exercise 4/4** (sea floor, 1500 m) | Darkness and bioluminescence. Reflection questions | 80 | 14 BOTTOM_REFLECTION |
| **Closing** | Gentle ascent (~35 s), attention back to the body and surroundings, thanks | 42 | 17 CLOSING_ASCENT, 2 END |
| After the end | "You can take off the headset. ENTER – start again" | – | – |

Total time ranges from about 4 minutes (SPACE pressed as soon as possible) to about 5 minutes 15 seconds (waiting for the automatic transitions). The safety limit is 420 s (`SESSION_SECONDS`). All times and texts can be changed in the `PHASES` dictionary at the top of the scene in `main.py`.

## Desktop and VR controls
| Keyboard | Quest controller | Action |
|---|---|---|
| ENTER | A | Start / restart after the end |
| SPACE | Right trigger | Start from the welcome screen; during the session: descend one level (when the screen says "SPACJA") |
| E | B | Gentle ascent and end (marker 18 EARLY_SURFACE if early); pressing again during the ascent ends immediately |
| R | — | Abort and reset to the initial state (markers 4 ABORT, 5 RESET) |
| T | — | BIOPAC test marker (3 TEST) |
| Arrows | Head movement | Look around (portholes left and right) |
| HOME | — | Reset view |
| ESC | — | Exit (drains the TTL queue first) |

**Change from the template:** in the template, SPACE and the trigger send the test marker, and E and B end the session. Here SPACE and the trigger are the main interaction (descending), the test marker is on T, and E and B start a gentle ascent instead of ending immediately.

## Abort and restart
- **E / B:** safe end. The submarine slowly returns to the light, a short closing is shown and the END marker is sent. Pressing again ends immediately.
- **R:** immediate abort. ABORT and RESET markers are sent, the submarine snaps back to the bright surface, any voice clip stops and the welcome screen appears. After a reset the state is identical to a fresh start.
- **ESC or removing the headset:** exit at any time.
- The instruction screen never goes fully dark, so the participant always sees how to exit. When they look at a window, the same instruction appears on a panel that follows their gaze (`FOLLOW_PANEL`, `FOLLOW_ANGLE`, `FOLLOW_DISTANCE`, `FOLLOW_DROP`).

## Markers (BIOPAC)
| Code | Name | When |
|---|---|---|
| 1 | START | Session start |
| 2 | END | Session end (after the ascent or a second E) |
| 3 | TEST | T key |
| 4 | ABORT | Abort (R, ESC) |
| 5 | RESET | Reset (R) |
| 10 | EXERCISE_START | End of the introduction, start of the exercise |
| 11–13 | DEPTH_30 / DEPTH_150 / DEPTH_500 | Descent to that level begins |
| 14 | BOTTOM_REFLECTION | Sea floor, reflection begins |
| 15 / 16 | BREATH_START / BREATH_END | Paced breathing |
| 17 | CLOSING_ASCENT | Closing (ascent) begins |
| 18 | EARLY_SURFACE | The participant left early with E / B |

By default `MARKER_MODE = 'OFF'`: markers are only printed to the console, no hardware needed. TTL and NDT modes are set up as described in the [BIOPAC protocol](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/en/biopac_protocol.md).

## Installation, Vizard version and dependencies
- WorldViz Vizard 8.3.1, Windows.
- To run: open `main.py`, press F5 and choose Desktop or VR (OpenXR).
- `lodz_geometria.py` must sit next to `main.py`.
- Sounds are in `assets/sounds/` (generated by `narzedzia/generuj_dzwieki.py`). If they are missing, the program keeps running and prints a console message.
- Optional voice recordings go in `assets/voice/` (file list and texts: `assets/voice/SKRYPT_NAGRAN.md`). Without them only text is shown.
- If the font does not show Polish characters, set `POLISH_CHARS = False`.

## EDA and HRV hypothesis
- **EDA (SCL):** lower from the introduction (markers 1–10) to stages 12–14, meaning less arousal. A brief rise is possible when entering darkness (marker 13 or 14).
- **HRV (RMSSD):** higher during paced breathing (markers 15–16) and at the bottom (14–17) than during the introduction.
- **Respiration (if recorded):** rate close to 6/min between markers 15 and 16.

Physiological changes do not prove improved wellbeing. This is a research prototype.

## Tests and hardware
| Test | Result |
|---|---|
| Automated test of the scenario logic outside Vizard: full run, fast run, early surfacing, reset and restart, marker order, duration 4:05–5:13 | PASSED |
| Desktop (full session in Vizard) | NOT TESTED – to be filled in |
| Abort (R) and restart in Vizard | NOT TESTED – to be filled in |
| VR (headset) | NOT TESTED |
| BIOPAC (TTL/NDT) | NOT TESTED |

## Safety and limitations
- The camera does not move. The descent is shown only through changes in light and colour and objects moving outside the windows, which limits simulator sickness.
- Darkness and an enclosed space may be unpleasant for people with claustrophobia or fear of the dark. Tell participants in advance. Exiting (E / B, R, ESC) is possible at any time, and the instruction screen stays visible.
- No sudden stimuli: sounds are quiet and soft, and the sonar is soft and distant.
- No personal disclosure is required. The questions at the bottom are an invitation to reflect, and answers are not recorded.
- Beta limitations:
  - interior lighting is computed in code, without dynamic shadows;
  - no voice recordings yet (text only);
  - headset performance not checked yet. If the image stutters, lower `CHUNK` in `main.py`.

## Plan before session 4
1. Full test on the monitor and in the headset, then fill in the test table.
2. Record the narrator's voice from `assets/voice/SKRYPT_NAGRAN.md`.
3. Fine-tune stage timings after trials with users.
4. Check the markers in a BIOPAC recording, if the hardware is available.

## Assets and authorship
See [ASSETS_LICENSE.md](ASSETS_LICENSE.md).

## Licence
GPL-3.0 for source code, subject to checking compatibility with the runtime licence.

Research prototype, not a validated clinical intervention.
