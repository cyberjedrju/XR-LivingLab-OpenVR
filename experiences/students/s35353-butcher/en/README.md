[Polish version](../pl/INSTRUKCJA.md)

# Island Above Judgements (Wyspa nad ocenami)

**Status: working draft 0.1 (sessions 1–2).** Working art scene and draft sequence; the full five-minute exercise will be refined in session 3.

## Authorship and citation
- Authors: Maksymilian Wójcicki (GitHub: s35353-Butcher)
- Year: 2026
- Project title: Island Above Judgements (Wyspa nad ocenami)
- Original project address: https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/s35353-butcher
- Code licence: GPL-3.0
- Preferred citation: Wójcicki, M. (2026). *Island Above Judgements* [VR experience, version 0.1]. XR Living Lab, IP PAN. https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/s35353-butcher
- Own contribution and reused work: own scene (islands, clouds, sculptures, trees), own procedural painting "Horizon or Eye", opinion cards and exercise sequence. Reused from the XR Living Lab repository (GPL-3.0): Desktop/OpenXR selection, controller handling and BIOPAC marker footer from `template/main.py`, and `mesh`/`quad` helpers modelled on `examples/leaves_on_stream`. Changes are marked in the `main.py` header (2026-12-17).

Authors retain copyright in their own contributions. See the [collaboration and authorship rules](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/en/CONTRIBUTING.md).

## Aim and psychological mechanism
Exercise no. 6 from the catalogue: **"The artwork stays, the judgements change"**, i.e. MBCT-inspired decentring. The participant practises treating judgements (other people's and their own) as passing mental events rather than facts about the world.

The painting never changes. Next to it, three credible and different opinions appear one after another: a warm one, an uneasy one and a critical one. Each opinion drifts in, stays for a while and floats away like a cloud. Then the opinions disappear and the participant looks at the painting alone. Only the interpretation changes, while the stimulus stays the same. This lets the participant notice the difference between "what I see" and "what I think about it".

Environment: *Gallery on floating islands* (beyond-realism catalogue, no. 1). The viewer stands on a stationary island with a calm, fixed viewpoint.

## Scientific sources
- Segal, Z. V., Williams, J. M. G., & Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press.
- Teasdale, J. D., Moore, R. G., Hayhurst, H., Pope, M., Williams, S., & Segal, Z. V. (2002). Metacognitive awareness and prevention of relapse in depression: Empirical evidence. *Journal of Consulting and Clinical Psychology, 70*(2), 275–287.
- Fresco, D. M., Moore, M. T., van Dulmen, M. H. M., Segal, Z. V., Ma, S. H., Teasdale, J. D., & Williams, J. M. G. (2007). Initial psychometric properties of the Experiences Questionnaire: Validation of a self-report measure of decentering. *Behavior Therapy, 38*(3), 234–246.
- Leder, H., Belke, B., Oeberst, A., & Augustin, D. (2004). A model of aesthetic appreciation and aesthetic judgments. *British Journal of Psychology, 95*(4), 489–508.
- Psychological exercises catalogue (CBT and MBCT), XR Living Lab IP PAN (exercise 6).

## Art element and its function
- **The painting "Horizon or Eye"** is an original abstract work generated in code (fixed seed, so it always looks the same). It is deliberately ambiguous: the ellipse can be a sun or an eye, the arcs waves or eyelashes, and the dark vertical form a door, a figure or a shadow. This makes each of the three opinions credible, with none of them "correct". The painting acts as the **anchor of attention**: the thing that does not change.
- **Opinion cards** look like pale cloud panels. They appear beside the painting and never cover it, then drift upward and fade. They are a visual metaphor for thoughts as passing events.
- **The surroundings** are floating islands with trees and small sculpture installations, a sea of clouds and a warm sky. They give a calm sense of space without competing with the painting. Clouds drift very slowly (under 1°/s).

## Procedure and duration
Draft sequence (about 5 minutes, `SESSION_SECONDS = 300`). Timings can be edited at the top of `main.py`.

| Time | Stage |
|---|---|
| before start | Welcome board, ENTER/A starts |
| 0–20 s | Orientation: look around, note that you can stop at any time |
| 20–40 s | Mindful viewing of the painting, without judging |
| 40 / 95 / 150 s | Opinions 1, 2 and 3 appear. The previous one drifts away when the next appears |
| 205 s | All opinions drift away; viewing the painting alone |
| 265 s | Reflection: your own thoughts also come and go |
| 300 s | End |

An opinion can also be triggered early with O or the trigger, at the participant's own pace or for testing.

## Desktop and VR controls
| Keyboard | Quest controller | Action |
|---|---|---|
| Arrows | Head movement | Look around (no locomotion) |
| ENTER | A | Start session |
| O | Right trigger | Next opinion |
| SPACE | — | Test marker |
| E | B | End |
| R | — | Abort and reset |
| H | — | Hide/show text |
| HOME | — | Reset desktop view |
| ESC | — | Abort and quit |

## Installation, Vizard version and dependencies
WorldViz Vizard 8.3.1 on Windows. Open `main.py` in the Vizard editor, press F5 and choose Desktop or VR. No external files, models or textures are needed, because all geometry and the painting are generated in code. VR runs via OpenXR (Quest via Link or Air Link).

Note: on Windows 11, Smart App Control may block Vizard's `ToolkitPro…dll` (error 4551 on start-up). In that case, turn off Smart App Control in Windows Security.

## EDA and HRV hypothesis
Working hypothesis: the appearance of an opinion, especially the uneasy one (opinion 2), will elicit a brief phasic EDA (orienting) response. In the painting-only phase after the opinions drift away (marker 20 to 21), the number of EDA responses will decrease, and HRV (RMSSD) will be higher than in the opinion phase (markers 10–12). Markers: START 1, END 2, TEST 3, ABORT 4, RESET 5, OPINION_1–3 → 10–12, OPINIONS_CLEARED 20, REFLECTION 21.

## Tests and hardware
- Code: syntax and sequence logic checked outside Vizard (stub `viz` modules), with a preview render of the scene.
- Desktop: NOT TESTED (to be filled in after running F5)
- VR: NOT TESTED
- BIOPAC: NOT TESTED (default `MARKER_MODE = 'OFF'`)

## Safety and limitations
- No forced camera motion. In VR only head tracking is used, and clouds drift very slowly.
- The session can be stopped at any time (E/B, R, ESC). On-screen text says so.
- The exercise does not require disclosing personal experiences or typing thoughts. No participant data are stored.
- Limitations of version 0.1: no sound or recorded voice, draft opinion texts, stage timings to be refined in session 3, opinion cards readable from the front only.

## Assets and authorship
See [ASSETS_LICENSE.md](ASSETS_LICENSE.md).

## Licence
GPL-3.0 for the source code, subject to checking compatibility with the runtime environment licence.

Research prototype, not a validated clinical intervention.
