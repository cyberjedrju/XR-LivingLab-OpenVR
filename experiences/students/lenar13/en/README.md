[Polska wersja](../pl/INSTRUKCJA.md)

# Clouds of Thought (Chmury myśli)

You sit on a grassy island floating above a sea of clouds, looking into a painted pastel sky. When you notice a thought, you imagine it as a cloud and release it into the sky. The cloud slowly drifts away and shrinks, while the sky stays.

## Authorship and citation
- Author(s): lenar13
- Year: 2026
- Project title: Clouds of Thought (Chmury myśli)
- Original project URL: https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/lenar13
- Code license: GPL-3.0
- Preferred citation: lenar13 (2026). *Clouds of Thought* [VR experience, version 0.2]. XR Living Lab, IP PAS. https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/experiences/students/lenar13
- Original contributions and reused work: based on the example [Leaves on a Stream – alpha 0.1](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/examples/leaves_on_stream) (XR Living Lab IP PAS, GPL-3.0). Reused unchanged: Desktop/VR selection (`start_display`), controller handling (`ControllerButtons`), geometry helpers and the session pattern (start, pause, reset, captions). Original contribution (2026-12-13): painted sky with gradient and "brush strokes", sun with glow, floating island and distant islands, cumulus clouds with hand-computed shading, the thought-cloud mechanic, sky-facing viewpoint, framed caption board, original sounds (wind, chime) and new participant prompts. Participant prompts are in Polish.

Authors retain copyright in their own contributions. See the [contribution and authorship rules](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/en/CONTRIBUTING.md).

## Psychological objective and mechanism
**Exercise:** decentering and cognitive defusion, i.e. observing thoughts as passing mental events rather than facts or commands. Related to exercise no. 6 of the [CBT and MBCT catalogue](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/en/psychological_exercises_catalogue.md) ("The artwork stays, judgements change") and to the ACT "leaves on a stream" metaphor. Instead of a stream, it uses the classic mindfulness metaphor: **the mind is like the sky, thoughts are like clouds**.

**Objective:** gently gaining distance from intrusive or difficult thoughts without fighting, suppressing or analysing them.

**Mechanism:**
1. *Noticing:* the participant recognises that a thought has appeared.
2. *Placing it outside:* pressing SPACE or the trigger turns the thought into a visible object, a cloud. The thought becomes something looked at, not looked through.
3. *Watching it pass:* the cloud drifts and shrinks at its own pace; nothing has to be done with it.
4. *Stable background:* the sky is not changed by the clouds. It is a visual anchor for the "self as the space in which thoughts appear" perspective.

Thought content is never typed or stored. Prompts do not require calm or a particular number of clouds.

## Scientific references
- Segal, Z. V., Williams, J. M. G., Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press. Decentering: "thoughts are not facts".
- Hayes, S. C., Strosahl, K. D., Wilson, K. G. (2012). *Acceptance and Commitment Therapy: The Process and Practice of Mindful Change* (2nd ed.). Guilford Press. Cognitive defusion, "leaves on a stream".
- Bernstein, A., Hadash, Y., Lichtash, Y., Tanay, G., Shepherd, K., Fresco, D. M. (2015). Decentering and related constructs: A critical review and metacognitive processes model. *Perspectives on Psychological Science, 10*(5), 599–617.
- Beck, J. S. (2020). *Cognitive Behavior Therapy: Basics and Beyond* (3rd ed.). Guilford Press.

## Artistic component and function
- **Painted sky.** The sky dome is a procedural painting: a gradient from a peach horizon through pastel blue to a deep zenith, with soft undulating bands reminiscent of brush strokes. The palette is inspired by John Constable's cloud studies ("skying", 1821–1822) and colour-field painting; it is an original composition, not a reproduction. *Function:* a stable, calm "canvas" that stays unchanged, the visual counterpart of observing awareness.
- **Clouds as sculptures.** Clouds are modelled as soft sculptures from flat-bottomed spheres with hand-computed shading (bright top, cool underside, warm sun side). Thought clouds are slightly peach-tinted to stand out from background clouds. *Function:* giving a thought a form that can be watched from a distance; growing on appearance and fading in the distance show impermanence.
- **Floating island and distant islands.** A beyond-realism space inspired by "Gallery on floating islands" from the [environment ideas](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/en/environment_ideas.md). *Function:* a sense of space, lightness and perspective, with a safe, stationary observation spot (a blanket on the grass).
- **Light.** A low sun with a glow, warm evening tone. *Function:* a calming mood without harsh contrast.
- **Sound.** Original generated wind loop with gentle gusts and a soft chime when a cloud is released. *Function:* an auditory anchor and gentle feedback without sudden stimuli.

## Procedure and duration
About 5 minutes (`SESSION_SECONDS = 300`). In version 0.2 the prompts lead through orientation (colours and shapes), introduction of the mechanic, free cloud release, the "sky and clouds" metaphor and closing with grounding. The full, refined sequence with markers will be built in session 3.

## Desktop and VR controls
| Desktop | Quest controller | Action |
|---|---|---|
| ENTER | A | Start session |
| SPACE | Right trigger | Release a thought cloud |
| P | B | Pause and resume |
| R | — | Reset session |
| H | — | Show or hide captions |
| M | — | Sound on or off |
| Arrows, HOME | Head tracking | Look around, restore view |
| ESC | — | Exit |

The camera never moves on its own; the view changes only with the arrow keys or head movement.

## Installation, Vizard version and dependencies
- WorldViz Vizard 8.3.1 on Windows.
- Open `main.py` in the Vizard editor, press F5 and choose Desktop or VR (OpenXR).
- No external libraries. Sounds live in `assets/` and are loaded relative to the script; missing sound files do not stop the program.
- Sounds can be regenerated with `narzedzia/generuj_dzwieki.py` (plain Python 3).

## EDA/HRV hypothesis
Preliminary hypothesis for later sessions: compared with a pre-session rest period, tonic skin conductance (EDA) will decrease and heart rate variability (HRV, e.g. RMSSD) will increase while watching the clouds. Releasing a cloud may be associated with a brief phasic EDA response. START, END, ABORT and RELEASE markers will be added in session 3.

## Tests and hardware
- Desktop: PASSED (2026-12-13, Windows, Vizard 8 Free 64-bit). Scene, sound, start, cloud release, looking around, pause, reset and exit work. The Free licence stops the program after 5 minutes.
- VR: NOT TESTED (no headset)
- BIOPAC: NOT TESTED

## Safety and limitations
- No forced camera motion or abrupt changes; pause (P/B), reset (R) and exit (ESC) are available at any time.
- The program stores no thought content or participant data.
- The exercise is not therapy and does not replace professional help; not intended for people in acute crisis.
- Known limitations of version 0.2: procedural low-poly scene. In VR the participant sits and clouds appear slightly above eye level; caption size in the headset needs checking. Vertex colours need `viz.vertexColor`; without it objects fall back to a single colour. The Vizard Free licence stops after 5 minutes.

## Assets and credits
See [ASSETS_LICENSE.md](ASSETS_LICENSE.md).

## License
GPL-3.0 for source code, subject to runtime compatibility review. Original sounds in `assets/`: CC BY-SA 4.0. Documentation: CC BY 4.0.

Research prototype, not a clinically validated intervention.

## Next steps
- Session 3: full 5-minute sequence (instructions, orientation, exercise, reflection), START/END/ABORT/RELEASE markers, prompt timing, full-session test on a monitor and, if possible, in a headset.
- Session 4: usability and comfort testing, final documentation and test results.
