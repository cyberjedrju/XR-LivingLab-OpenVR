[Polish version](../pl/INSTRUKCJA.md)

# Starry Night Behind the Mist of Thoughts

## Authorship and citation
- Authors: lukaszpochwatkoPJATK
- Year: 2026
- Project title: Starry Night Behind the Mist of Thoughts (Gwiaździsta noc za mgłą myśli)
- Original project URL: https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/lukaszpochwatkopjatk
- Code licence: GPL-3.0
- Preferred citation: lukaszpochwatkoPJATK (2026). *Starry Night Behind the Mist of Thoughts* [VR experience, alpha 0.2]. XR Living Lab, IP PAN. https://github.com/gpVRLABippas/XR-LivingLab-OpenVR
- Own contribution and prior work: the scene, thought-orb interaction, mist-revealing mechanic and session texts are original. *The Starry Night* (V. van Gogh, 1889) is in the public domain. The startup pattern (Desktop/VR choice), controller button handling and BIOPAC footer come from the [XR Living Lab template](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/template); procedural geometry and message structure are inspired by [Leaves on a Stream](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/examples/leaves_on_stream).

Authors retain copyright in their own contributions. See the [contribution and authorship rules](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/en/CONTRIBUTING.md).

## Concept
The participant stands at night in a meadow surrounded by forest. The sky in front of them is **Vincent van Gogh's *The Starry Night* (1889)**, hidden at first behind mist. When they notice a persistent thought, they "pull it out of their head" as a small orb of light and throw it into the sky. The orb flies into the mist, dissolves and disappears; the mist clears there in a soft round opening and reveals part of the painting. Thoughts leave, the artwork appears. In the last part of the session the remaining mist clears by itself and the participant mindfully views the whole painting.

Exercise: cognitive defusion (as in Leaves on a Stream, more interactive) combined with exercises 1 "One minute with an artwork" and 5 "Return to the anchor" from the [CBT/MBCT catalogue](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/en/psychological_exercises_catalogue.md).

## Psychological goal and mechanism
**Goal:** reduce fusion with persistent thoughts (rumination, worry), let them go and shift attention to the present moment – the artwork.

**Mechanism:** (1) noticing a thought without disclosing its content; (2) defusion through externalisation and an embodied throw – the orb dissolves and disappears, the thought is let go rather than fought; (3) attention redirection – every released thought reveals part of the painting, mist being a metaphor of thoughts veiling reality; (4) MBCT-style mindful viewing – a chosen detail serves as an anchor for attention, then the whole work.

## Artistic element and its function
The participant **experiences an existing artwork** rather than creating one. *The Starry Night* is the material of the exercise: it is revealed fragment by fragment as thoughts are released, its swirling night sky, moon and cypress extend the meadow-and-forest scene, a chosen detail becomes the attention anchor, and the full painting is always revealed regardless of the number of thoughts (no judgement, no "failure").

Planned (sessions 2–3): gentle night ambience and a dissolve sound from legally licensed sources, layered mist, short information about the work at the end.

## Scientific sources
- Segal, Williams, Teasdale (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.).
- Hayes, Strosahl, Wilson (2012). *Acceptance and Commitment Therapy* (2nd ed.).
- Bernstein et al. (2015). Decentering and related constructs. *Perspectives on Psychological Science, 10*(5), 599–617.
- Mastandrea, Fagioli, Biasi (2019). Art and psychological well-being: Linking the brain to the aesthetic emotion. *Frontiers in Psychology, 10*, 739.

## Procedure and duration
Target ≈ 5 min (`SESSION_SECONDS = 300`): orientation (0–30 s), instruction (30–75 s), releasing thoughts and revealing the painting (75–225 s), mist clears by itself and "one minute with the artwork" (225–280 s), whole painting and return (280–300 s), then free viewing. The polished sequence is planned for session 3.

## Desktop and VR controls

| Keyboard | Quest controller (right) | Action |
|---|---|---|
| ENTER | A | Start |
| SPACE hold and release | Trigger: hold near head, throw, release | Pull out a thought and throw it |
| P | B | Pause / resume |
| E | — | End session (reveals the whole painting) |
| R | — | Abort and restart |
| H | — | Toggle text |
| T | — | BIOPAC test marker |
| Arrows, HOME | Head tracking | Look around, reset view |
| ESC | — | Abort and exit |

## Installation, Vizard version and dependencies
WorldViz Vizard 8.3.1 on Windows. Open `main.py`, press F5, choose Desktop or VR (OpenXR). The only external file is `assets/gwiazdzista_noc.jpg`, loaded by relative path (see [ASSETS_LICENSE.md](ASSETS_LICENSE.md)); without it the scene runs with a plain sky.

## EDA and HRV hypothesis
Working hypothesis: lower EDA and higher HRV (RMSSD) in the final painting-viewing phase compared to the first minute. Throws are marked with `10 THOUGHT_RELEASED`. Markers: 1 START, 2 END, 3 TEST, 4 ABORT, 5 RESET, 10 THOUGHT_RELEASED.

## Tests and hardware
- Desktop: NOT TESTED in Vizard (session logic checked outside Vizard with a mocked API: throws, revealing 32 spots, full 300 s, reset; mist shader compiles in WebGL). The same scene design was tested in a browser WebXR preview.
- VR: NOT TESTED
- BIOPAC: NOT TESTED (`MARKER_MODE = 'OFF'` by default)

## Safety and limitations
No forced camera motion, no flicker, low-contrast night scene. The painting is always fully revealed. The mist is a GLSL shader on the painting surface; if it fails on a GPU, set `USE_SHADER_MIST = False` for simpler geometry mist. No thought content is entered or stored. Pause, abort and exit at any time. VR throwing needs free space around the participant. Not intended for traumatic content or self-guided exposure.

## Assets and authorship
See [ASSETS_LICENSE.md](ASSETS_LICENSE.md).

## Licence
GPL-3.0 for source code, subject to checking compatibility with the runtime licence. Documentation: CC BY 4.0.

Research prototype, not a validated clinical intervention.
