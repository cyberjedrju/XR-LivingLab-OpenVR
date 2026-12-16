[Polish version](../pl/INSTRUKCJA.md)

# Streams in the Temple

## Authorship and citation
- Authors: s35222
- Year: 2026
- Project title: Streams in the Temple (Strumienie w świątyni)
- Original project URL: https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/s35222
- Code license: GPL-3.0
- Preferred citation: s35222 (2026). *Streams in the Temple* [VR experience, working version 0.2]. XR Living Lab, IP PAS. https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/s35222
- Own contribution and prior work: the technical code base is the `template/main.py` template from the XR-LivingLab-OpenVR repository (Desktop/VR selection, controller handling, BIOPAC marker footer – logic unchanged, original authorship and license notices preserved). Own contribution: experience concept and exercise procedure, 3D scene modelled in Blender, flowing-water animation in Vizard, water texture, sound selection panel, exit door, original music.

Authors retain copyright to their own contribution. See the [collaboration and authorship rules](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/pl/ZASADY_WSPOLPRACY.md).

## Goal and psychological mechanism
The goal is relaxation and mindfulness training. The exercise combines two MBCT practices:
- **mindful seeing** – the participant calmly observes the flowing water, the play of light and the surroundings;
- **mindful listening** – the participant directs attention to sounds: music or nature sounds, noticing how sounds arise, last and fade.

The mechanism is attention regulation and decentering: the participant practises directing attention to present sensory experience, noticing when attention drifts into thoughts, and gently, non-judgementally returning to what they see and hear. This reduces automatic worry and rumination.

## Scientific sources
- Segal, Z. V., Williams, J. M. G., & Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press.
- Kabat-Zinn, J. (1990). *Full Catastrophe Living: Using the Wisdom of Your Body and Mind to Face Stress, Pain, and Illness*. Delacorte.

(Working list – to be extended.)

## Artistic element and its function
The participant sits on a bench on a small island in the middle of a round, Pantheon-like hall – a lost Roman temple. The island is surrounded by a pool from which three streams flow out, each through a gate in the wall into a corridor of serlianas (arches resting on columns). Light falls through an opening in the dome. The scene is the object of mindful seeing: flowing water, light and architecture give a calm visual focus. Sound is the object of mindful listening. On a panel next to the bench the participant chooses the sound background: original calming music or nature sounds. Having a choice increases the sense of control and comfort, and mindful listening works with both options. Behind the participant there is an exit door – they know they can leave at any time.

## Procedure and duration
Exercise time: 5 minutes (`SESSION_SECONDS = 300`). Stages:
1. **Introduction** – black screen with text: the participant learns they are in a lost Roman temple, should relax, turn around and watch the streams, can choose music or nature sounds on the panel, and can click the door to leave. Start: ENTER / A button.
2. **Exercise** – the screen fades in (3 s), nature sounds start by default. The participant watches the water and listens; the sound can be changed at any time (2 s crossfade).
3. **Ending** – after 5 minutes, or after clicking the door / E / B, the screen fades out, sound fades and a thank-you message appears.

The participant stays in one place (on the bench) and looks around freely in full 360°, with no locomotion and no forced camera motion. The exercise can be paused (P / B), ended early and restarted (R).

## Project status

Working:
- `main.py` runs from the project folder in Vizard, Desktop / VR (OpenXR) selection, no BIOPAC (`MARKER_MODE = 'OFF'`).
- Own Blender scene (`assets/scena.glb`): island with bench, pool, three streams, domed hall, corridors with serlianas.
- Flowing water: two scrolling texture layers.
- Full sequence: introduction → exercise (5 min) → ending; pause, early end, restart.
- Sound panel (Music / Nature) – mouse click, keys 1 / 2, in VR laser pointer + trigger; looping sound with smooth crossfades.
- Exit door – clicking it ends the experience (highlighted when pointed at).
- Event markers printed to the console (table below).

Planned (assignment 4):
- Final models of the panel, door and bridge (currently temporary shapes in code), final text font.
- Baked lighting from Blender (the scene is currently flat-lit), fog in the corridors.
- Separate water surfaces for the pool and each stream with flow direction.
- Test in Meta Quest 3.

## Desktop and VR controls

| Desktop | Quest controller | Action |
|---|---|---|
| ENTER | A | Start exercise |
| left mouse click | laser pointer + trigger | Panel button / exit door |
| 1 / 2 | – | Music / Nature |
| P | B (while paused) | Pause / resume |
| E | B | End exercise |
| R | – | Restart (back to introduction) |
| SPACE | – | Test marker |
| arrows, HOME | head movement | Look around, reset view |
| ESC | – | Quit program |

## Event markers

| Code | Name | When |
|---|---|---|
| 1 | START | exercise start |
| 2 | END | end (time, door, E / B) |
| 3 | TEST | test marker (SPACE) |
| 4 | ABORT | interruption (reset or quit during exercise) |
| 5 | RESET | restart |
| 6 / 7 | PAUSE / RESUME | pause / resume |
| 11 / 13 | SOUND_MUZYKA / SOUND_NATURA | sound changed by participant |
| 21 | DOOR_EXIT | door clicked |

## Installation, Vizard version and dependencies
- Vizard 8 (Windows); tested on Vizard 8 Free. No extra libraries.
- Run: open `main.py` in Vizard, press F5 and choose Desktop or VR (OpenXR).
- VR: Meta Quest 3 via Meta Horizon Link (cable or Air Link).
- Assets are loaded with relative paths:
  ```
  main.py
  assets/scena.glb
  assets/woda.png
  assets/audio/muzyka.wav
  assets/audio/natura.wav
  ```
- Audio: Vizard on Windows does not play .ogg files – .wav is used (the code also accepts .mp3).

## EDA and HRV hypothesis
Compared with a resting baseline before the exercise, electrodermal activity is expected to decrease (fewer skin conductance responses, lower conductance level) and heart rate variability (HRV) to increase during and after the exercise, as indicators of reduced arousal and greater parasympathetic activity.

## Tests and hardware
- Desktop: TESTED, 16 Dec 2026, Vizard 8 Free, Windows, monitor.
  - Full sequence: introduction → start (ENTER) → Music / Nature chosen by clicking → door clicked → ending → R → start again → quit (ESC). All stages work; markers 1, 11, 13, 21, 2, 5, 1, 4 appeared in the console in the correct order.
  - Scene, water and panel load from the `assets` folder; music and nature sounds loop.
  - Problems found and fixed: .ogg files did not play (switched to .wav); the door was hidden inside the wall (moved).
- VR: NOT TESTED (Meta Quest 3 – test planned via Meta Horizon Link)
- BIOPAC: NOT TESTED (`MARKER_MODE = 'OFF'`)

## Safety and limitations
- No camera motion or locomotion, to reduce the risk of simulator sickness.
- Smooth fades and volume changes; no flashing lights.
- The experience can be paused (P / B) or ended at any time (door, E / B, ESC).
- The exercise may bring up difficult thoughts or emotions; the participant can stop without giving a reason.
- Current limitations: flat lighting, temporary panel and door shapes, no bridge yet, a single shared water surface.

## Assets and authorship
The base code comes from the XR-LivingLab-OpenVR repository template (GPL-3.0). The 3D scene, water texture and music are the author's own work. Nature sounds come from an external source listed in ASSETS_LICENSE.md. Details: [ASSETS_LICENSE.md](ASSETS_LICENSE.md).

## License
GPL-3.0 for the source code, subject to checking compatibility with the runtime environment's license.

Research prototype, not a validated clinical intervention.
