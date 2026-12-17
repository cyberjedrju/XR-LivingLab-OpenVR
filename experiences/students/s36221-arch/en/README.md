[Polish version](../pl/INSTRUKCJA.md)

# Vaporwave Drive (working title)

> **Status: draft 0.3 (sessions 1–2).** A retro drive in the style of 1980s arcade games. The player controls throttle, brake and the steering wheel on gentle curves. The psychological mechanism is still to be decided: it will be the author's own idea, added in later versions. The full five-minute sequence comes in session 3.

## Authorship and citation
- Author: s36221-arch (pseudonym)
- Year: 2026
- Project title: Vaporwave Drive (working title)
- Original project URL: https://github.com/s36221-arch/XR-LivingLab-OpenVR/tree/vaporwave-drive/experiences/students/s36221-arch
- Code licence: GPL-3.0
- Preferred citation: s36221-arch (2026). *Vaporwave Drive* [VR experience, draft 0.3]. XR Living Lab, IP PAN. https://github.com/s36221-arch/XR-LivingLab-OpenVR/tree/vaporwave-drive/experiences/students/s36221-arch
- Own contribution and prior work:
  - The concept of the experience is original.
  - The skeleton of `main.py` comes from the [XR Living Lab template](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/template): display selection, controller buttons and the BIOPAC footer. Changes to it are listed under "Controls".
  - Two pieces of technical code come from the course examples:
    - the `mesh()` function (building a triangle mesh) from the [Leaves on a Stream](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/examples/leaves_on_stream) example;
    - quaternion vector rotation and controller reading from the [Art Portal](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/examples/art_portal) example.
  - My own contribution: the vaporwave scene, the cockpit, the curved road, the driving model, the grabbable VR wheel, seat alignment and the texts.

Authors retain copyright in their own contribution. See the [collaboration and authorship rules](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/en/CONTRIBUTING.md).

## Aim and psychological mechanism
**To be decided.** The author is preparing their own mechanism. It will be described here together with its aim and psychological source once chosen (by session 3 at the latest).

For now the draft is free driving: no score, rivals, counter or goal to reach. The only texts are the controls explanation at the start and the message at the end.

## Scientific sources
- Keshavarz, B., Riecke, B. E., Hettinger, L. J., Campos, J. L. (2015). Vection and visually induced motion sickness: how are they related? *Frontiers in Psychology, 6*, 472. Vection and comfort.

The psychological source for the mechanism will be added once it is chosen.

## Art element and its function
The scene combines the vaporwave aesthetic with the form of a retro arcade game. Everything is generated in code:
- a neon ground grid and a four-lane road with curves;
- a huge horizontally striped sun (magenta to peach);
- wireframe mountains and a city skyline with lit windows;
- purple palms and a starry sky.

The sun, sky and city stay in place even when the road bends, so they are a stable point of reference. The role of the art in the exercise will be described together with the mechanism.

A vaporwave picture from the author served as a moodboard. The picture is **not part of the repository**. Only its colour palette was taken over, and the scene was rebuilt in code. The cockpit and hood are generic, with no features of a specific car brand. The project refers to a game genre but does not copy any specific game, its graphics, music or tracks.

## Procedure and duration
| Stage | Time | What happens |
|---|---|---|
| Welcome | outside session time | The car stands still. A board beyond the hood explains the controls. In VR the seat aligns with the head position. |
| Start | 0 s | ENTER or A, START marker. The explanation stays for 8 s, then the board slides smoothly behind the hood. |
| Driving | 0–300 s | Free driving with no HUD. The first 150 m are straight, then come gentle curves separated by straights. |
| End | 300 s or E/B | END marker. The car brakes smoothly by itself and the board returns: "End of the ride… R – restart, ESC – exit". |

The phases (e.g. orientation, exercise, closing) and any event marker codes will be refined for session 3, together with the mechanism.

## Desktop and VR controls
| Keyboard | Quest controller | Action |
|---|---|---|
| ENTER | A | Start session (START marker) |
| Up arrow | Right trigger or stick forward | Throttle (smooth, max ~72 km/h) |
| Down arrow | Left trigger or stick back | Brake |
| Left/right arrows | Grab the wheel with grip (one or two hands) or stick sideways | Steer |
| SPACE | — | TEST marker (operator) |
| E | B | End (END marker); the car brakes smoothly |
| R | — | Abort and reset to the initial state (ABORT + RESET) |
| H | — | Hide or show the board (operator) |
| HOME | — | Desktop: restore the view. VR: re-align the seat (only when parked). |
| ESC | — | Safe exit (ABORT) |

One controller is enough to drive: the right hand holds the wheel with grip, the trigger gives throttle, and the stick pulled back brakes. In VR small spheres show the hands: cyan for a free hand, pink for a hand holding the wheel.

**Changes from the template:**
- On desktop the arrows drive the car instead of rotating the view. The monitor view is fixed forward.
- The right trigger is the throttle, so the TEST marker is on SPACE only.
- HOME re-aligns the seat in VR.

## Installation, Vizard version and dependencies
1. WorldViz Vizard 8.3.1 on Windows. No pip packages, models, textures or sounds are needed.
2. Open `main.py` in Vizard and press F5. Choose "Desktop / Monitor" or "VR / Gogle (OpenXR)".
3. VR: Meta Quest 2 or 3 via Quest Link or Air Link, with Meta Horizon Link as the active OpenXR runtime. If OpenXR is unavailable, the script prints a message and falls back to desktop.
4. Play seated, looking ahead. The seat and the wheel align with the head when the script starts, when the session starts and after HOME while parked.
5. The Free licence stops the script 5 minutes after launch (F5), so the full 300 s session must be tested on a full or Lite licence. For short tests, lower `SESSION_SECONDS` locally, but keep 300 in the repository.

Driving parameters are at the top of `main.py`: `MAX_SPEED`, `ACCEL`, `BRAKE`, `CURVE_MAX`, `STEER_LATERAL`, `TEXT_SECONDS`. They can be tuned after comfort tests.

## EDA and HRV hypothesis
To be decided together with the mechanism. Preliminary:
- EDA: a rise in conductance when pulling away and in curves, because steering is engaging and the motion creates an illusion of self-motion.
- HRV (e.g. RMSSD): no clear directional hypothesis. Driving is engaging, so relaxation is not assumed.
- Limitation: vection and possible discomfort can raise arousal by themselves.

## Tests and hardware
- Version 0.1 (constant speed, no controls): run by the author on 2026-12-09. Feedback: the car pulled away too slowly and the texts should disappear. Player-controlled driving was built on this feedback.
- Version 0.3:
  - Desktop: NOT TESTED
  - VR: NOT TESTED (planned: Meta Quest 2 via Link)
  - BIOPAC: NOT TESTED (`MARKER_MODE = 'OFF'`)
- Automated check without Vizard (2026-12-10), PASSED:
  - compiles with the Python bundled with Vizard 8 (3.13);
  - syntax is compatible with Python 3.8;
  - simulation with stub `viz` and `openxr` modules, covering:
    - start, throttle, brake, coasting and curves with the car kept on the road;
    - the board hiding and returning;
    - end after 300 s, reset, ESC;
    - in VR: seat alignment with an offset, rotated head;
    - in VR: one-hand wheel grab, trigger as throttle, stick as brake, A and B.

  This check does not replace a test in Vizard or in the headset.

To check in Vizard:
- Polish characters on the board;
- VR frame rate;
- reach and comfort of grabbing the wheel;
- direction of wheel rotation relative to the hand;
- comfort in curves and at top speed.

## Safety and limitations
- **Vection is stronger here than in calm scenes**, because the car accelerates, brakes and takes curves. The risk is reduced by:
  - **no programmatic rotation or translation of the view**: in curves the road bends ahead of the car and flows towards the player, and in VR only the head decides where the player looks;
  - a static sky, sun, mountains and city as a stable reference;
  - gentle curves with a radius of at least ~360 m, separated by straights;
  - speed and acceleration controlled only by the player (predictable motion), limited to ~72 km/h;
  - no shaking, vibration or tilt; leaving the road only slows the car down gently;
  - a fixed cockpit as a frame of reference;
  - the board hides smoothly, without flashes;
  - seat re-alignment only when parked, never while driving.

  The player can brake, close their eyes, take off the headset or press ESC at any time. The experience is done seated.
- On a first try it is better to drive slowly. People prone to motion sickness should start in desktop mode.
- Teaching prototype, not a validated clinical intervention. No participant data are stored.

## Assets and authorship
See [ASSETS_LICENSE.md](ASSETS_LICENSE.md).

## Licence
GPL-3.0 for the source code, subject to compatibility with the runtime licence.

Research prototype, not a validated clinical intervention.
