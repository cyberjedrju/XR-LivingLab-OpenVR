[Polish version](../pl/INSTRUKCJA.md)

# Streams in the Temple

## Authorship and citation
- Authors: s35222
- Year: 2026
- Project title: Streams in the Temple (Strumienie w świątyni)
- Original project URL: https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/s35222
- Code license: GPL-3.0
- Preferred citation: s35222 (2026). *Streams in the Temple* [VR experience, working version 0.1]. XR Living Lab, IP PAS. https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/s35222
- Own contribution and prior work: the technical code base is the `examples/leaves_on_stream` example from the XR-LivingLab-OpenVR repository; its original authorship and license notices are preserved. Own contribution (in progress): experience concept and exercise procedure, 3D scene modelled in Blender, flowing-water animation in Vizard, original music and sound design.

Authors retain copyright to their own contribution. See the [collaboration and authorship rules](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/pl/ZASADY_WSPOLPRACY.md).

## Goal and psychological mechanism
The goal is relaxation and mindfulness training. The exercise combines two MBCT practices:
- **mindful seeing** – the participant calmly observes the flowing water, the play of light and the surroundings;
- **mindful listening** – the participant directs attention to sounds: the water, the music and individual sounds appearing in the space, noticing how they arise, last and fade.

The mechanism is attention regulation and decentering: the participant practises directing attention to present sensory experience, noticing when attention drifts into thoughts, and gently, non-judgementally returning to what they see and hear. This reduces automatic worry and rumination.

## Scientific sources
- Segal, Z. V., Williams, J. M. G., & Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press.
- Kabat-Zinn, J. (1990). *Full Catastrophe Living: Using the Wisdom of Your Body and Mind to Face Stress, Pain, and Illness*. Delacorte.

(Working list – to be extended.)

## Artistic element and its function
The participant sits on a bench on a small island in the middle of a round, Pantheon-like hall. The island is surrounded by a pool from which three streams flow out – each through an arched gate in the wall into a corridor of columns and arches fading into fog. A beam of light falls through a round opening in the dome. The scene is the object of mindful seeing: flowing water, light and architecture provide a natural, calm visual focus. The original music and spatial sounds are the object of mindful listening – the composition is designed so that layers of sound appear and fade, supporting the practice of noticing and letting go. A small panel (e.g. a stone lectern) next to the bench lets the participant choose the sound background: one of two original tracks, or music switched off entirely, leaving only the nature ambience (flowing water, surroundings). Having a choice increases the sense of control and comfort, and the mindful listening exercise works with every option.

## Procedure and duration
Planned duration: about 5 minutes. Stages:
1. Introduction – short instructions and a moment to look around.
2. Exercise, part 1 – mindful observation of the flowing water and surroundings.
3. Exercise, part 2 – mindful listening to the water and music.
4. Closing – short summary and option to exit.

The participant stays in one place (on the bench) and can freely look around in full 360°, without locomotion. The sound background can be changed at any time on the panel next to the bench.

## Project status

Working:
- `main.py` runs from the project folder in Vizard (desktop mode); for now it is the base example code.
- Own scene: an initial blockout made in Blender – island with a bench, bank walls, three stream channels, greenery, hall wall with gates and a dome with an opening. Exported as .glb, it loads in Vizard and can be viewed from the bench position (separate test script, outside the repository).

Planned:
- Integrating the own scene into `main.py` in place of the base example scene.
- Columns and arches, materials and textures, vegetation, baked lighting, fog, light beam through the dome opening.
- Flowing water (animated material in Vizard) and water sound.
- Two original music tracks and nature ambience.
- Sound selection panel next to the bench: track 1, track 2, nature ambience only (music off).
- Exercise procedure: introduction, mindful seeing, mindful listening, closing; pause, restart and start/end/abort markers.

## Desktop and VR controls
Planned controls (the base example's controls currently apply and will be adapted):

| Desktop | Quest controller | Action |
|---|---|---|
| ENTER | A | Start |
| P | B | Pause / resume |
| R | – | Restart |
| 1 / 2 / 3 | Point and trigger on the panel | Track 1 / track 2 / nature ambience only |
| Arrows, HOME | Head tracking | Look around, reset view |
| ESC | – | Exit |

## Installation, Vizard version and dependencies
- Vizard 8 (Windows); tested with Vizard 8 Free.
- Run: open `main.py` in Vizard, press F5 and choose Desktop or VR (OpenXR).
- VR: Meta Quest 3 via Meta Horizon Link (cable or Air Link).
- All resources are loaded with paths relative to the project folder.

## EDA and HRV hypothesis
Compared with a resting baseline before the exercise, electrodermal activity is expected to decrease (fewer skin conductance responses, lower conductance level) and heart rate variability (HRV) to increase during and after the exercise, as indicators of lower arousal and greater parasympathetic activity.

## Tests and hardware
- Desktop: TESTED, 7 Dec 2026, Vizard 8 Free, Windows, monitor.
  - `main.py` (base example) – runs from the project folder without errors, keyboard controls work.
  - Own scene (blockout, .glb) – loads in Vizard, scale matches Blender (1 unit = 1 m), looking around from the bench position works. Issues found and fixed: flipped wall normals (black surfaces), missing floor under the channels.
- VR: NOT TESTED (Meta Quest 3 – test planned via Meta Horizon Link)
- BIOPAC: NOT TESTED

## Safety and limitations
- No camera motion or locomotion, to reduce the risk of simulator sickness.
- The experience can be paused (P / B) or ended (ESC) at any time.
- No flashing lights or abrupt changes in brightness or volume.
- The exercise may bring up difficult thoughts or emotions; the participant can stop without giving a reason.

## Assets and authorship
The project currently contains no external models, textures or sounds. The base code comes from an example in the XR-LivingLab-OpenVR repository (GPL-3.0). The 3D scene is modelled by the author in Blender and the music will be original. Any external asset added later will be recorded in ASSETS_LICENSE.md before publication. Details: ASSETS_LICENSE.md.

## License
GPL-3.0 for the source code, subject to checking compatibility with the runtime license.

Research prototype, not a validated clinical intervention.
