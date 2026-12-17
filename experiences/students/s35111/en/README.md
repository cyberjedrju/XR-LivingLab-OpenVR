[Polish version](../pl/INSTRUKCJA.md)

# One Minute with an Artwork

## Authorship and citation
- Authors: Antoni Kucharczyk
- Year: 2026
- Project title: One Minute with an Artwork (Jedna minuta z dziełem)
- Original project URL: [link to your fork / branch]
- Code licence: GPL-3.0
- Preferred citation: [Author] (2026). *One Minute with an Artwork* [VR experience, version 0.1]. XR Living Lab, IP PAN. [URL].
- Own contribution and prior work: based on the XR Living Lab minimal template (GPL-3.0). Own contribution: gallery scene, painting loaded from `assets/`, draft timed prompts.

Authors retain copyright in their contributions. See the [collaboration and authorship rules](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/en/CONTRIBUTING.md).

## Concept
The participant sits in a bright, quiet art gallery (realistic environment no. 2, "Bright art gallery"). A single painting hangs on the wall in front of them. Short prompts below the painting invite calm looking, noticing details and gently returning attention to the artwork, without needing to judge it.

## Psychological goal and mechanism
- **Exercise:** no. 1 from the catalogue – "One minute with an artwork" (MBCT-inspired).
- **Goal:** practising mindful, non-judgemental observation and noticing distraction and returning attention to the present.
- **Mechanism:** directed attention and decentring – evaluations ("nice", "boring") are noticed as passing mental events rather than facts, and attention returns to the direct experience of looking.

## Scientific sources
- Segal, Z. V., Williams, J. M. G., Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press.
- XR Living Lab IP PAN psychological exercise catalogue, exercise 1.

## Art element and its function
The painting is **the object of the exercise, not a backdrop** – it is the anchor for attention. The chosen work is J. Vermeer's *The Milkmaid* (c. 1660, public domain). Painting was chosen because its detail, light and texture offer many things to notice, and the depicted scene invites interpretations and judgements the participant can observe. The neutral, bright room limits distracting stimuli.

## Procedure and duration
Current (draft): after ENTER, 5 prompts appear every 15 s (about 1 minute); the participant may keep looking. The session ends after 300 s.
Planned (session 3): a full ~5-minute sequence – instructions, orientation, the exercise, reflection and closing.

## Desktop and VR controls
| Keyboard | Quest controller | Action |
|---|---|---|
| Arrows | Head movement | Look around |
| ENTER | A | Start exercise |
| E | B | End |
| R | — | Abort and reset |
| HOME | — | Reset view |
| ESC | — | Exit |

## Installation, Vizard version and dependencies
WorldViz Vizard 8.3.1, Windows. Open `main.py`, press F5, choose Desktop or VR (OpenXR). Place the painting at `assets/obraz.jpg`; if missing, a placeholder panel is shown.


## Tests and hardware
- Desktop: PASSED
- VR: NOT TESTED
- BIOPAC: NOT TESTED

## Safety and limitations
Static scene, no forced camera motion or sudden stimuli. The participant can stop at any time (ESC or removing the headset). Draft version – prompts are temporary and shown without Polish diacritics.

## Assets and authorship
See [ASSETS_LICENSE.md](ASSETS_LICENSE.md).

## Licence
GPL-3.0 for source code, subject to checking compatibility with the runtime licence.

Research prototype, not a validated clinical intervention.
