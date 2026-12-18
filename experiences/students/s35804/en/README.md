[Polish version](../pl/INSTRUKCJA.md)

# Forest Gallery (Leśna galeria)

## Authorship and citation
- Author(s): Jakub Bar (s35804)
- Year: 2026
- Project title: Forest Gallery (Leśna galeria)
- Original project URL: https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/s35804
- Code license: GPL-3.0
- Preferred citation: Jakub Bar (2026). *Forest Gallery (Leśna galeria)* [VR experience, alpha 0.1]. XR Living Lab, IP PAS. https://github.com/gpVRLABippas/XR-LivingLab-OpenVR
- Original contributions and reused work: the project is based on the [Leaves on a Stream – alpha 0.1](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/examples/leaves_on_stream) example (XR Living Lab, IP PAS): the procedural scene, stream, leaves, Desktop/VR startup, message board and controller handling come from that example. Own contribution (alpha 0.1): W/A/S/D walking, a clearing on the left bank of the stream (denser forest with an open space and lighter grass), walking boundaries and a new start position on the bank; the experience concept.

Authors retain copyright in their own contributions. See the [contribution and authorship rules](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/en/CONTRIBUTING.md).

## Concept
The participant is in a calm forest on the bank of a stream. A small exhibition of nature paintings stands in a forest clearing. At their own pace, the participant walks from painting to painting and spends about a minute mindfully viewing each one, guided by short prompts. The stream, the rustle of the forest and birdsong form a relaxing background. The far bank is scenery only – walking is limited to the clearing to keep the space small, clear and safe.

- Environment: own design, related to idea no. 4 "Woodland exhibition" from the [environment ideas catalogue](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/en/environment_ideas.md).
- Exercise: no. 1 **"One minute with an artwork"** from the [CBT and MBCT catalogue](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/en/psychological_exercises_catalogue.md).

## Psychological objective and mechanism
**Objective:** reducing tension and stress and practising mindful, non-judgemental attention.

**Mechanism (MBCT-inspired):**
1. *Mindful observation.* The participant views the artwork and notices details: colour, line, shape.
2. *Noticing judgements without following them.* Prompts remind the participant that there is no need to judge or name what they see; automatic judgements can be noticed and let go (decentring).
3. *Gently returning attention.* When attention wanders, the participant returns to the painting without self-criticism.
4. *Restorative environment.* The natural setting (forest, water, nature sounds) supports attentional rest and stress reduction.

## Scientific references
- Segal, Z. V., Williams, J. M. G., Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press.
- Kaplan, S. (1995). The restorative benefits of nature: Toward an integrative framework. *Journal of Environmental Psychology, 15*(3), 169–182.
- Ulrich, R. S., Simons, R. F., Losito, B. D., Fiorito, E., Miles, M. A., Zelson, M. (1991). Stress recovery during exposure to natural and urban environments. *Journal of Environmental Psychology, 11*(3), 201–230.
- Mastandrea, S., Maricchiolo, F., Carrus, G., Giovannelli, I., Giuliani, V., Berardi, D. (2019). Visits to figurative art museums may lower blood pressure and stress. *Arts & Health, 11*(2), 123–132.

## Artistic component and function
The paintings are **the material of the exercise, not a backdrop**:
- **Object of mindful attention.** Each painting is an "anchor" the participant focuses on and returns to when attention wanders.
- **Practising non-judgement.** Prompts encourage noticing details without evaluating the artwork.
- **Coherence with the setting.** The paintings depict nature and extend the calm mood of the forest.
- **Closing.** At the end the participant asks themselves which detail they remember.

Paintings will be added in session 2. Only lawful material will be used: public-domain works or the author's own works under CC BY-SA 4.0, listed in the asset register.

## Procedure and duration
Target duration about 5 minutes. Planned flow (to be implemented in session 3):

| Time | Stage |
|---|---|
| 0–30 s | Orientation: clearing, stream, forest sounds, natural breathing |
| 30–60 s | Calmly walking up to the first painting |
| 60–240 s | Three paintings, about 1 minute of mindful viewing each, with prompts |
| 240–300 s | Reflection: which detail will you remember; returning to the room |

**Current state (alpha 0.1):** the forest scene with the stream, the clearing, walking and boundaries work. The board still shows the "Leaves on a Stream" prompts from the base example.

## Desktop and VR controls
| Desktop | Quest controller | Action |
|---|---|---|
| ENTER | A | Start session |
| W / S | — | Walk forward / backward |
| A / D | — | Step left / right |
| Arrow keys | Head tracking | Look around |
| HOME | — | Return to start |
| SPACE | Right trigger | Release a leaf (from the base example) |
| P | B | Pause and resume |
| R | — | Reset session |
| H | — | Toggle text |
| ESC | — | Exit |

## Installation, Vizard version and dependencies
WorldViz Vizard 8 on Windows. Open `main.py` in Vizard, press F5 and choose Desktop or VR (OpenXR). No external models, textures, sounds or libraries.

## EDA/HRV hypothesis
During mindful viewing of the paintings we expect lower electrodermal activity (EDA) and higher heart-rate variability (HRV) compared with a resting baseline before the session. Working hypothesis, not verified.

## Tests and hardware
- Desktop: TESTED (2026-12-11, Windows, Vizard 8) – startup, walking, boundaries, start position, HOME.
- VR: NOT TESTED
- BIOPAC: NOT TESTED (not integrated)

## Safety and limitations
- No forced camera motion: the participant moves on their own, at a calm pace (1.2 m/s), within a limited area.
- The session can be interrupted at any time (P – pause, ESC – exit).
- The application stores no participant data.
- Known limitations of alpha 0.1: no paintings or sound yet; the message board stands above the stream and shows the base example's prompts; in the headset the start position has not yet been moved to the bank (keyboard walking works in desktop mode only).

## Assets and credits
See [ASSETS_LICENSE.md](ASSETS_LICENSE.md).

## License
GPL-3.0 for source code, subject to runtime compatibility review.

Research prototype, not a clinically validated intervention.
