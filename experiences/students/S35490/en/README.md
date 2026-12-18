[Polish version](../pl/INSTRUKCJA.md)

# Cicha pracownia (The Quiet Studio)

A ~4.5-minute VR/desktop experience in Vizard. You sit in a small painter's studio at night and listen to the quiet sounds of artwork being made: a brush on canvas, a pencil on paper, a brush rinsed in a jar, a palette knife mixing paint. The sound is your **anchor of attention**: when your mind wanders, you notice it and gently come back. The artworks grow in step with what you hear.

**Status:** work in progress. The scene, timeline and markers all work; the sounds still need a listening test. Everything is subject to change.

## Authorship and citation
- **Author:** Laura · **Year:** 2026 · **Code licence:** GPL-3.0
- **Project URL:** https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/pull/6
- **Cite as:** Laura (2026). *Cicha pracownia* [VR experience, work in progress]. XR Living Lab, IP PAS. https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/pull/6
- **Reused work:** `start_display`, the controller handling (`VRInput`) and the BIOPAC section come from the XR Living Lab `template/main.py`. Everything else is my own work. External sounds and fonts: see [ASSETS_LICENSE.md](ASSETS_LICENSE.md).

## Psychological objective
Short **attention-regulation** practice inspired by MBCT: noticing distraction and returning, without judgement, to a chosen anchor. It is exercise 5 from the course catalogue ("Return to the anchor"), using a **sound** anchor, which corresponds to the MBCT practice of mindfulness of sounds.

1. **Anchor:** only one of four places in the studio plays at a time. The sound comes from where the tool works (3D audio), and that spot lights up, so sight and hearing point to the same place.
2. **Notice and return:** halfway through each anchor a prompt asks "Where is your attention now?". You can mark a return with the trigger/SPACE and the lamp softly brightens. Marking is optional and never judged: every return *is* the exercise.
3. **Your own anchor:** at the end you pick an anchor by looking at it, or stay with the silence.

ASMR-style sounds are the *material* here, not a therapy technique: the experience doesn't promise "tingles" and should work as mindful listening for anyone. Some people find these sounds unpleasant (misophonia), hence pause, exit and free choice.

## Scientific references
- Segal, Z. V., Williams, J. M. G., & Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression* (2nd ed.). Guilford Press.
- Poerio, G. L., Blakey, E., Hostler, T. J., & Veltri, T. (2018). More than a feeling: Autonomous sensory meridian response (ASMR) is characterized by reliable changes in affect and physiology. *PLoS ONE, 13*(6), e0196645. https://doi.org/10.1371/journal.pone.0196645
- Barratt, E. L., & Davis, N. J. (2015). Autonomous Sensory Meridian Response (ASMR): a flow-like mental state. *PeerJ, 3*, e851. https://doi.org/10.7717/peerj.851

## Art and its role
The art is the exercise itself: the anchor is **the sound of a work being made**, and the work only grows while that sound plays.
The anchors follow a painter's order of work: sketch, mix the paint, paint, rinse the brush.
- **Pencil sketch:** a still life of a jar with brushes, outlined twice, then shaded with zigzag hatching.
- **Palette:** the knife scoops ochre, red and white into one pile and mixes them into orange, then blue, red and white into violet. Each scrape in the recording is one knife stroke.
- **Painting:** "dawn over water". Sky, water and the dark shore are already underpainted; the brush adds the sun and its reflection in the mixed orange, then the hills and clouds in the mixed violet, one short stroke per brush sound. It dabs the paint from the palette piles when picked up and goes back for more every ten strokes or when the colour changes (the canvas sound fades out during that trip).
- **Water jar:** the brush circles near the bottom, taps the glass, wipes on the rim, and its violet bristles wash clean while the water turns a pale, muddy pink. At rest it leans on the rim.
- **Sound drives motion:** the program reads each recording's volume and finds its "gestures". A tool touches down when a sound starts, moves faster when it's louder and lifts off in silence. The motion stays in sync with playback, and swapping in a new recording just works.
- **No hands or characters:** the tools move by themselves, but like a hand would: lifting in an arc, leaning into the stroke, slowing at each end. Fresh paint glistens, then dries.
- **Light:** a warm lamp over the easel with soft shadows (including the moving tools), moonlight through the window with drifting dust, and a night view outside (moon, stars, clouds, hills, houses, streetlamp, tree) with parallax.
- The whole scene is generated in code: Python meshes and GLSL shaders, with no model or texture files.

## Procedure (4 min 30 s)
| Time | Stage | What happens |
|---|---|---|
| before start | Welcome | Dim studio, title; start with ENTER / A |
| 0:00–0:25 | Introduction | Just listen, nothing to feel; when your mind wanders, come back |
| 0:25–1:00 | Orientation | Each place plays for ~5 s so you learn where sounds come from |
| 1:00–3:20 | Four anchors | 35 s each: pencil → palette knife → brush on canvas → brush in water, with an attention prompt halfway |
| 3:20–4:00 | Your anchor | Look at a place for ~1.6 s to choose it, or stay with the silence |
| 4:00–4:30 | Closing | Sounds fade; attention to silence and body; restart or exit |

It lasts 4.5 rather than 5 minutes because the free Vizard licence stops scripts after 5 minutes. Stage lengths are set at the top of `main.py`. Nothing is saved: the number of returns only shows on the end screen.

## Controls
| Keyboard | Controller (right) | Action |
|---|---|---|
| ENTER | A | start / restart |
| SPACE | trigger | mark a return of attention |
| gaze | gaze | choose your anchor (final stage) |
| P | B | pause / resume |
| R | – | abort and reset |
| E | – | end early |
| T | – | test marker |
| H | – | hide / show text |
| arrows, HOME | – | look around / reset view (desktop only) |
| ESC | – | quit |

VR uses head tracking only (no artificial camera movement) and is meant to be used **seated**, facing the headset's "forward". The easel is ~1.75 m ahead, the sketch to the left, the palette low-left and the jar to the right.

## Installation
- Windows, WorldViz **Vizard 8.3.1**, a GPU with GLSL shaders; no extra libraries.
- Open `main.py`, press F5, choose Desktop or VR (OpenXR). **Use headphones**: sound direction is part of the exercise.
- All paths are relative: `sounds/` and `fonts/` must sit next to `main.py`.
- **Settings** at the top of `main.py`:
  - Timeline: stage lengths.
  - Sound: `MIX` (layer volumes) and `SOUND_3D`.
  - Gaze: `GAZE_SECONDS` / `GAZE_ANGLE`.
  - Image: `EXPOSURE`, `SHADOWS` (2/1/0; lower it on weak GPUs), `DUST`, `MOON_DIR`, `OUTSIDE_GAIN`.
  - Sync: `SYNC_SHIFT` (about `-0.15` for Bluetooth headphones), `GLIDE`, `AUDIO_CLOCK`.
  - `TIME_SCALE`: speeds up runs for testing; **set it back to `1.0` before submitting**.
- **Swapping an anchor sound:** replace `sounds/pedzel|olowek|woda|paleta.wav` with any mono PCM WAV and add it to [ASSETS_LICENSE.md](ASSETS_LICENSE.md). `tools/prepare_recordings.py` prepares raw recordings for this, and `tools/generate_sounds.py` rebuilds the synthetic singing bowl. Neither is needed to run the project.

## BIOPAC markers
Set `MARKER_MODE` to `OFF` / `TTL` / `NDT`, as in the course template.

| Code | Name | When |
|---|---|---|
| 1 / 2 | START / END | start / end (4:30 or E) |
| 3 | TEST | T key |
| 4 / 5 | ABORT / RESET | R or ESC during a run / back to start |
| 6 / 7 | PAUSE / RESUME | P / B |
| 10 / 11 / 13 / 12 | ORIENTATION / EXERCISE / CHOICE / CLOSING | 0:25 / 1:00 / 3:20 / 4:00 |
| 21–24 | ANCHOR_1…4 | start of the anchor, by tool: 21 brush, 22 pencil, 23 water, 24 palette (they fire in the order 22, 24, 21, 23) |
| 31–34 | CHOSEN_1…4 | anchor chosen by gaze |
| 40 | RETURN | participant marked a return of attention |

Pauses stop the timeline: exclude the time between codes 6 and 7 from analysis.

## EDA/HRV hypothesis
Compared with baseline:
- **Heart rate** drops and **RMSSD (HRV)** rises during the exercise (calm, predictable stimuli; Poerio et al., 2018).
- **EDA** is two-sided: Poerio et al. (2018) found lower heart rate together with *higher* skin conductance in ASMR responders. Expect short orienting responses at the start of each anchor (markers 21–24).
- Marker 40 shows whether the number of returns changes across anchors.

Physiological changes do not prove improved well-being.

## Tests
- **Desktop, script-driven (Vizard 8, RTX 2050, 10 Dec 2026): PASS.**
  - Shaders compile.
  - Full runs at 6× speed and in real time pass with pause, return, gaze choice, reset and early end.
  - Markers fire in the order 22, 24, 21, 23; all four artworks finish on time; ~60 fps.
  - Tool motion starts 0.02–0.06 s after each sound; speed follows volume (r = 0.76–0.85, pencil 0.41).
- **Sound files** (mono 16-bit PCM, load and drive motion): PASS.
- **Reset, early end, restart:** PASS.
- **Full run by a person with the keyboard:** NOT TESTED.
- **Listening test** (sound fits the action, volume, direction): NOT TESTED.
- **VR** (headset, controller, stereo performance, text size): NOT TESTED. Check performance first and lower `SHADOWS` if needed.
- **BIOPAC:** NOT TESTED.

## To do
- Listen with headphones. The brush, water and palette sounds are approximations (brush on wood, hand stirring water, spoon in a plastic cup); replace them if they sound wrong.
- In VR, check where the places sit, text size and the gaze threshold.
- Judge whether Vizard's 3D audio gives enough ASMR-like closeness.

## Safety and limitations
- You can pause or quit at any time; nothing is typed or disclosed.
- No sudden events, flashes or camera motion, and sounds fade in and out. Still, remove the headset if you feel uncomfortable.
- ASMR sounds can be unpleasant for some people: say beforehand which sounds will play, and keep the volume moderate.
- The free Vizard licence quits after 5 minutes, so don't wait more than ~30 s on the welcome screen (or use a Lite or higher licence).

## Licence
GPL-3.0 for the source code, subject to a compatibility check with the runtime's licence. Asset licences: see [ASSETS_LICENSE.md](ASSETS_LICENSE.md).