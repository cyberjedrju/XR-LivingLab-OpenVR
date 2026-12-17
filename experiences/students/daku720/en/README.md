[Polish version](../pl/INSTRUKCJA.md)

# Pavilion of Three Voices (Pawilon trzech głosów)

## Authorship and citation
- Author(s): Dawid K. s35108
- Year: 2026
- Project title: Pawilon trzech głosów (Pavilion of Three Voices)
- Original project URL: https://github.com/DaKU720/XR-LivingLab-OpenVR/tree/daku720-projekt/experiences/students/daku720
- Code license: GPL-3.0
- Preferred citation: Dawid K. s35108 (2026). *Pawilon trzech głosów* [VR experience, beta version, session 3]. XR Living Lab, IP PAS. https://github.com/DaKU720/XR-LivingLab-OpenVR/tree/daku720-projekt/experiences/students/daku720
- Original contributions and reused work: `main.py` is based on the [XR Living Lab template](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/template/main.py) (GPL-3.0). The Desktop / VR (OpenXR) selection, controls, controller button handling and BIOPAC marker footer are kept unchanged. Original contribution (2026-12-07): the whole scene section, i.e. the pavilion over water, placing and loading the bust, the fallback generative abstract artwork, the water reflection, the timed sequence of three opinions with smooth fade-in and fade-out, and event markers 11-14. Original contribution for session 3 (2026-12-07): a three-stage flow (in-app instruction, exercise, reflection question and closing message), markers 15-17, and an end state that allows repeating the session. The bust model "Marble Bust 01" is by Rico Cilliers (Poly Haven, CC0), see [ASSETS_LICENSE.md](ASSETS_LICENSE.md).

Authors retain copyright in their own contributions. See the [contribution and authorship rules](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/en/CONTRIBUTING.md).

## Psychological objective and mechanism
The project implements exercise no. 6 from the [course exercise catalogue](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/en/psychological_exercises_catalogue.md): "The artwork remains, judgements change".

- **Objective:** practising decentring, i.e. seeing judgements and thoughts as mental events that arise and pass, not as facts about the world.
- **Mechanism:** the participant looks at a single, unchanging artwork. Three plausible, mutually contradictory opinions about it appear one after another (on-screen in Polish): dismissive ("A cold, dead copy. Nothing new here."), emotional ("This face is so calm. It makes me want to slow down.") and formal ("The proportions and the marble work are simply masterful."). Each opinion fades in, stays and fades out while the artwork stays exactly the same. At the end the opinions are gone and the participant remains with the artwork alone. The contrast between changing judgements and a stable object is meant to make it easier to notice that a judgement is something that appears in the mind, not a property of the artwork.

The exercise is inspired by MBCT mechanisms (decentring). It is not a full therapy protocol.

## Scientific references
- Segal, Z. V., Williams, J. M. G., Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press.
- Beck, J. S. (2020). *Cognitive Behavior Therapy: Basics and Beyond* (3rd ed.). Guilford Press.

Both are the base references of the course exercise catalogue.

## Artistic component and function
A classical-style marble bust stands on a dark plinth in the centre of the pavilion: the 3D scan "Marble Bust 01" (Rico Cilliers, Poly Haven, CC0), scaled to about 85 cm and placed at eye level. A classical sculpture provokes sharply different judgements: a dead copy for some, a source of calm for others, a display of technical mastery for yet others. This makes the three contradictory opinions plausible.

If the model file is missing, the program shows a fallback generative artwork (an abstraction of rings, spheres and lines) with its own set of opinions.

The artwork is **the material of the exercise**, not a backdrop. It is the object of all three judgements, and its constancy is the axis of the mechanism: judgements change, the artwork does not. The artwork is static and always looks the same. The water around the pavilion and the pavilion's reflection support the theme "the same object, different images".

Environment: realistic no. 10 "Pavilion over water" from the [environment catalogue](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/en/environment_ideas.md).

## Scenario: what the participant sees and does
The participant sits in a pavilion over calm water, facing a marble bust on a plinth. No clicking or moving is needed: the task is to look at the artwork and observe what happens in the mind as successive judgements appear. Texts (in Polish) are shown above the artwork and fade in and out smoothly.

1. **Introduction:** two short instruction screens: sit comfortably, the artwork will not change, opinions will appear, do not judge them, just notice how they come and go.
2. **Exercise:** a moment with the artwork alone, then three contradictory opinions in turn (dismissive, emotional, formal), and finally silence: the artwork alone again.
3. **Closing:** a reflection question ("What was changing: the artwork or the opinions? Which opinion drew you in the most? Treat it as a thought that came and went."), then a thank-you and how to exit (ESC) or repeat (R). The closing message stays on screen until the participant chooses.

## Procedure and duration
The beta version (session 3) lasts 280 s, counted from pressing ENTER:

| Time (s) | Stage | What is shown | Marker |
|---|---|---|---|
| before start | | artwork and hint "ENTER: start, R: reset, ESC: exit" | |
| 0 | start | | 1 START |
| 2-30 | introduction | two instruction screens (about 14 s each, 3 s transitions) | |
| 30-55 | exercise: orientation | artwork only | 15 EXERCISE |
| 55-95 | exercise: opinion 1 | 5 s fade-in, 30 s visible, 5 s fade-out | 11 OPINION_1 |
| 100-140 | exercise: opinion 2 | as above | 12 OPINION_2 |
| 145-185 | exercise: opinion 3 | as above | 13 OPINION_3 |
| 185-225 | exercise: silence | artwork only, no opinions | 14 SILENCE |
| 225-255 | closing: reflection | reflection question | 16 REFLECTION |
| 255-280 | closing | thank-you, "ESC: exit, R: repeat" | 17 OUTRO |
| 280 | end of session | closing message stays until R or ESC | 2 END |

280 s fits within the 5-minute limit. The timeline (marker order and times, no overlapping texts) was checked by simulating the stage logic outside Vizard.

## Desktop and VR controls
| Keyboard | Quest controller | Action |
|---|---|---|
| Arrows | head movement | look around (the program never moves the camera) |
| ENTER | A | start the session (introduction, exercise, closing) |
| SPACE | right trigger | test marker |
| E | B | end the session early (END marker, closing message) |
| R | none | abort and reset to the initial state; after the end: repeat (then ENTER) |
| HOME | none | reset the desktop view |
| ESC | none | abort and quit |

At start-up the program asks for the mode: Desktop / Monitor or VR / Headset (OpenXR). If VR fails to start, it falls back to desktop mode.

## Installation, Vizard version and dependencies
- WorldViz Vizard 8.3.1 on Windows. Classes require a Lite licence or higher (Free stops the script after 5 minutes).
- Open `main.py` in the Vizard editor, press F5 and choose the mode.
- The pavilion, water and hills are generated in code (`vizshape`, `viz.addText3D`). The only external file is the bust model in `assets/marble_bust_01/` (glTF with textures, about 0.9 MB), loaded via a path relative to the script.
- BIOPAC is not required (`MARKER_MODE = 'OFF'`).

## EDA/HRV hypothesis
Plan only, no results. No measurements have been made.

- The onset of each opinion (markers 11, 12, 13) may elicit a brief orienting response, visible as a transient rise in skin conductance (SCR or SCL increase) within a few seconds of the marker.
- In the silence phase (from marker 14 SILENCE to marker 16 REFLECTION), SCL may be lower and RMSSD higher than during the opinion phases.
- Comparison with a five-minute baseline following the [BIOPAC protocol](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/docs/en/biopac_protocol.md). HRV or EDA changes do not prove improved wellbeing.

Event markers: 1 START, 2 END, 3 TEST, 4 ABORT, 5 RESET (from the template) and 11 OPINION_1, 12 OPINION_2, 13 OPINION_3, 14 SILENCE, 15 EXERCISE, 16 REFLECTION, 17 OUTRO (new). In OFF mode markers are only printed to the console, no hardware needed.

## Tests and hardware
Setup: Windows 11 Pro (build 26300), NVIDIA GeForce RTX 5050, Vizard 8.3.1 (tests run on the Free edition), 2026-12-07.

- Desktop: PASSED. The scene renders, arrows work, START starts the sequence, R aborts and resets (markers 4 and 5). Opinion 1 appeared 30 s after START (marker 11) in the abstract-artwork version; the sequence code is the same.
- Bust: PASSED. Model loaded via relative path ("Popiersie wczytane" in the console), visible on the plinth, facing the viewer, with the marble texture.
- Opinions in the bust version: PASSED for opinion 1 (marker 11 exactly 30.0 s after START). Opinions 2 and 3 and the full 300 s sequence: NOT TESTED
- Clean clone on another computer: NOT TESTED
- Full 300 s sequence: NOT TESTED (requires a Lite licence)
- ESC quits: PASSED
- F5 restart: PASSED (Relaunch in the editor, the scene starts again)
- VR: NOT TESTED (no headset)
- BIOPAC: NOT TESTED (OFF mode runs without hardware; no recording made)

Beta version (session 3):
- Timeline simulation outside Vizard (Vizard's Python 3.13, stage logic taken from `main.py`): PASSED. Markers 15, 11, 12, 13, 14, 16, 17 at the times in the table, no overlapping texts, closing message fully visible at END.
- Full 280 s sequence in Vizard on a monitor (2026-12-07, bust version): PASSED. Markers relative to START: 15 EXERCISE 30.0 s, 11 OPINION_1 55.0 s, 12 OPINION_2 100.0 s, 13 OPINION_3 145.0 s, 14 SILENCE 185.0 s, 16 REFLECTION 225.0 s, 17 OUTRO 255.0 s, 2 END 280.0 s (deviations up to 6 ms). The script was not stopped by the Free edition limit.
- Closing message after END: PASSED (the text with "ESC: exit, R: repeat" stayed on screen after the END marker)
- Repeat after the end (R, then ENTER): NOT TESTED
- Abort during the session (R: markers 4 and 5; ESC: marker 4 and quit): NOT TESTED in the beta version
- VR: NOT TESTED (no headset)

## Fixes planned before session 4
- Full monitor run and text readability tuning (size, height above the artwork).
- Headset run on the shared workstation, including readability of 3D text.
- Possibly a quiet water sound (only a CC0 asset with a verified source).
- Usability evaluation and optionally a BIOPAC recording following the course protocol.

## Safety and limitations
- The program never moves the camera. In VR, motion comes only from head tracking. A seated position is recommended.
- No flicker or sudden stimuli. Text fades in and out smoothly over 5 s.
- The opinions are neutral and concern the artwork, not the participant. The exercise does not require disclosing personal experiences.
- The participant can stop at any time (ESC, R). After a reset the scene returns to its initial state (no texts, start hint, forward view).
- The reflection question concerns opinions about the artwork and needs no spoken or written answer.
- The water reflection is simplified (mirrored copy of the geometry); there is no sound. The bust is rendered without scene lighting (scan texture only), because the glTF PBR material rendered almost black in Vizard. On-screen text is in Polish only.
- The prototype does not store any participant data.

## Assets and credits
See [ASSETS_LICENSE.md](ASSETS_LICENSE.md).

## License
GPL-3.0 for source code, subject to runtime compatibility review.

Research prototype, not a clinically validated intervention.
