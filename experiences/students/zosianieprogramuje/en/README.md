[Polish version](../pl/INSTRUKCJA.md)

# DeadArt Simulator

## Authorship and citation
- Author: zosianieprogramuje
- Year: 2026
- Project title: DeadArt Simulator
- Original project URL: https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/zosianieprogramuje
- Code licence: GPL-3.0
- Preferred citation: zosianieprogramuje (2026). *DeadArt Simulator* [VR experience, version 0.1]. XR Living Lab, IP PAS. https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/zosianieprogramuje
- Own contribution and prior work: startup code (Desktop/VR choice), controller handling and the BIOPAC marker footer come from the [XR Living Lab template](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/template) (GPL-3.0). The scene, objects, interactions, drying paint and documentation are the author's own work (2026-12-18). Artistic inspiration: still lifes by Paul Cézanne (public domain); no reproductions are used in the scene.

Authors retain copyright in their contributions. See the [contribution and authorship rules](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/en/CONTRIBUTING.md).

## Concept
The participant stands in a black-and-white sketch of a room in front of its only coloured element: a freshly painted still life in a gold frame. The objects in the painting (apples, a peach, a lemon, a jug, a jar, a cup) can be moved, taken out of the frame (they then become a white sketch on a shelf) and duplicated. First the participant arranges the composition as they like, symmetrically too. But the paint is drying: minute by minute the objects move more slowly, until the painting sets as it is.

## Psychological aim and mechanism
**Aim:** increasing tolerance of the feeling that "something is not right" (asymmetry, imperfection) and experiencing that the urge to correct fades on its own, without acting on it.

**Target group:** adults without a clinical diagnosis who feel a strong need for order and symmetry. This is not therapy, clinical exposure or diagnosis, and it is not intended for treating obsessive-compulsive disorder.

**Mechanism (inspired by CBT and MBCT):** behavioural experiment (testing the prediction "if I leave it uneven, I won't stand it"); acceptance of limited time (drying paint – the painting ends when the paint is dry, not when it is perfect); mindful noticing of the urge / decentring (MBCT, catalogue exercises 5 and 6); reframing through art (an uneven composition as an artistic choice, as in Cézanne's asymmetric still lifes).

## Scientific sources
- Beck, J. S. (2020). *Cognitive Behavior Therapy: Basics and Beyond* (3rd ed.). Guilford Press.
- Bennett-Levy, J. et al. (2004). *Oxford Guide to Behavioural Experiments in Cognitive Therapy*. Oxford University Press.
- Segal, Z. V., Williams, J. M. G., Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press.
- Coles, M. E., Frost, R. O., Heimberg, R. G., Rhéaume, J. (2003). "Not just right experiences": perfectionism, obsessive–compulsive features and general psychopathology. *Behaviour Research and Therapy*, 41(6), 681–700.

## Artistic element and its function
The still life is the material of the exercise: the participant literally composes a painting. Objects are built from spheres, cylinders and surfaces of revolution in Cézanne's manner, on a crumpled white cloth with warm side light. Only the painting (and, in the next version, the critic Emil) is in colour; the room is a white sketch with graphite outlines, and an object taken out of the frame loses its colour. The gloss of wet paint on the objects, cloth and the paint blob in the frame corner gradually fades as the paint dries.

## Procedure and duration
Current version (sessions 1–2): a working art environment with interactions and paint drying over 5 minutes: wet (0:00–2:00, full freedom), tacky (2:00–3:30, slower), setting (3:30–4:15, one field at a time), dry (4:15, no movement), end at 5:00 (END marker). Planned for session 3: introduction → order → letting go → closing stages, pace-dependent rolling and falling of round objects, the mime art critic Emil asking about feelings, tacky-paint effects, craquelure and a closing gallery with Cézanne still lifes.

## Desktop and VR controls

| Keyboard / mouse | Quest controller | Action |
|---|---|---|
| ENTER | A | Start |
| Left mouse button | Right trigger + gaze (reticle) | Select an object, then a free field |
| Q | — (planned) | Duplicate the selected object (max. 3 copies) |
| X | — | Take the selected object out of the frame (to the shelf) |
| S | — | Show the symmetry axis (3 s) |
| Arrows / HOME | Head movement | Look around / reset view |
| SPACE | — | Test marker |
| E | B | End |
| R | — | Abort and start again |
| ESC | — | Abort and exit |

## Installation, Vizard version and dependencies
Windows, WorldViz Vizard 8.3.1. Open `main.py` in the Vizard editor, press F5 and choose Desktop or VR (OpenXR). No external files or extra libraries – the scene is fully procedural.

## Markers
1–5: START / END / TEST / ABORT / RESET; 20 / 21 / 22: move / out of frame / duplicate; 40–43: paint wet / tacky / setting / dry. `MARKER_MODE = 'OFF'` by default (console only, no hardware). See the [BIOPAC protocol](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/en/biopac_protocol.md).

## EDA and HRV hypothesis
Working hypothesis: paint-stage transitions (markers 41–43) and the shrinking freedom to correct cause a short SCL increase followed by a decrease in the dry stage; RMSSD in the last minute higher than during the setting stage. To be refined in session 3.

## Tests and hardware
- Desktop: NOT TESTED
- VR: NOT TESTED
- BIOPAC: NOT TESTED
- Abort and restart: NOT TESTED
- Syntax and session logic (without Vizard, simulated): PASSED

## Safety and limitations
Fixed viewpoint, no forced camera motion, no flicker or sudden sounds. An uneven arrangement has no consequences; no score, no losing. Drying paint is a gentle ending, not a penalty. Abort at any time with R or ESC. No personal disclosure required; no participant data stored. Version 0.1 limitations: duplicating and taking objects out of the frame only from the keyboard; gaze selection in VR; text rendering and sketch line width depend on the GPU and need checking.

## Assets and authorship
See [ASSETS_LICENSE.md](ASSETS_LICENSE.md).

## Licence
GPL-3.0 for the source code, subject to checking compatibility with the runtime licence.

Research prototype, not a validated clinical intervention.
