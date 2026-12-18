[Polish version](../pl/INSTRUKCJA.md)

# Flight of Attention

## Authorship and citation
- Authors: cc222
- Year: 2026
- Project title: Flight of Attention (Lot uwagi)
- Original project URL: https://github.com/cc222/XR-LivingLab-OpenVR/tree/feature/newExperimetS35865/experiences/students/cc222
- Code license: GPL-3.0
- Preferred citation: cc222 (2026). *Flight of Attention* [VR experience, working version 0.3]. XR Living Lab, IP PAN. URL.
- Own contribution and prior work: the code is based on the example ["Leaves on a Stream" – alpha 0.1](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/tree/main/examples/leaves_on_stream) (XR Living Lab IP PAN, GPL-3.0); the display-mode selection, controller handling and simple meshes come from it. Own contribution: land art written into the terrain (crop patterns, hay bales, rock carvings, Zen sand, snow patterns, stone circles and spirals, hedge mazes, tulip fields), times of day, wind sound generated in code, infinite, streamed Perlin-noise terrain, randomised on every launch, a climate and biome system, the low-poly style, vegetation, cities with skyscrapers, villages, bridges, a gaze-steered glider, gentle obstacle avoidance, a comfort vignette, a glass cockpit, prompts and concept.

Authors retain copyright to their own contribution. See the [collaboration and authorship rules](https://github.com/gpVRLABippas/XR-LivingLab-OpenVR/blob/main/en/CONTRIBUTING.md).

## Concept
The participant sits in the glass cockpit of a glider above a landscape that never ends and is different on every launch. The glider flies where the participant looks. SPACE or the trigger starts flight, and the next press gently stops the glider in mid-air. Landscapes pass below one after another: meadows with a patchwork of fields, an autumn forest, a blossoming orchard, taiga, snowy tundra, savanna with acacias, desert with dunes, mesas and palms by the water, snowy mountains, and sea with islands. Rivers wind across the land with arch and suspension bridges over them, and villages and skyscraper cities grow in the valleys.

> Version 0.3 deliberately departs from some of the course requirements. There is no anchor and there are no paintings: the landscape itself is the art. The project is an experiment.

## Psychological goal and mechanism
- **Goal:** calm, mindful viewing and flexible attention.
- **Mechanism:** inspired by "Near–far" (CBT and MBCT exercise catalogue, no. 3). Prompts guide attention in turn to what is just below the glider, to the middle distance, to the horizon, and finally to the whole landscape. Entering a new biome shows a short prompt: "notice its colours and shapes". There are no points, no goals and no way to fail.

## Scientific sources
- Segal, Z. V., Williams, J. M. G., Teasdale, J. D. (2013). *Mindfulness-Based Cognitive Therapy for Depression*, 2nd ed. Guilford Press.
- LaViola, J. J. (2000). A discussion of cybersickness in virtual environments. *ACM SIGCHI Bulletin*, 32(1), 47–56.
- Fernandes, A. S., Feiner, S. K. (2016). Combating VR sickness through subtle dynamic field-of-view modification. *IEEE Symposium on 3D User Interfaces*, 201–210.
- Perlin, K. (1985). An image synthesizer. *ACM SIGGRAPH Computer Graphics*, 19(3), 287–296.
- CBT and MBCT exercise catalogue, XR Living Lab IP PAN (exercise no. 3).

## Artistic element and its function
The art is the generated landscape itself, kept in a consistent **low-poly** aesthetic. Every terrain facet has its own flat colour with baked sunlight, so the land looks like an illustration made of coloured facets. The palette is pastel and painterly. Biome colours blend smoothly into one another, and the sky has a gradient from a pale horizon to a blue zenith.

How it works:
- **Terrain:** heights come from multi-octave Perlin noise (fBm). Mountains come from ridged noise and dunes from stretched noise. Rivers are valleys along the zero lines of a separate noise field. Sea and islands follow from a "continentalness" map.
- **Biomes:** they follow from slowly varying maps of temperature, moisture, mountainousness and a variant (orchard or autumn forest). The maps are computed sparsely (every 64 m) and interpolated.
- **Vegetation and buildings:** each biome has its own trees (spruces, snowy spruces, broadleaf, autumn, blossoming, acacias, cacti, palms) and its own house style (colourful with red roofs, wooden with snowy roofs, adobe with flat roofs).
- **Land art written into the landscape** (random, depending on the biome), in the spirit of earth art:
  - **crop patterns** in fields: rings with satellites, a spiral of circles, a triskelion, a "flower of life" made of laid-down, lighter stalks;
  - **hay bales** arranged in a spiral or circle on mown meadows;
  - **rock carvings** on steep mountain faces: spirals, suns, zigzags, concentric circles, an archer and an animal;
  - **raked sand** around desert mesas, as in a Zen garden;
  - **patterns trodden into tundra snow**: snowflakes and hexagons;
  - **hedge mazes** (a different layout every time) and **tulip fields** in colourful stripes;
  - **drawings in wet beach sand**;
  - **stone spirals** on beaches, **stone circles** on hills and **balanced stone cairns** on mountain ridges.

  The patterns are a thin layer laid exactly on the terrain triangles, coloured from the ground beneath (lighter or darker), so they read as part of the landscape. No trees grow inside them.
- **Infinity:** a ring of 256 × 256 m terrain chunks with a radius of about 1.6 km is kept around the glider. New chunks are built a little at a time each frame (4 ms budget) and distant ones are removed.
- **A new world on every launch:** the noise seed (`SEED`) is drawn at start-up, printed to the console and shown on the panel before the start ("Świat nr …"). The start is always above a meadow. To repeat the same world (e.g. in a BIOPAC study), put that seed into `FIXED_SEED` in `main.py`.

## "How much human touch" slider
Before the start the panel shows a slider (keys `[` `]` or `0`–`4`, button B in VR). The terrain always stays the same; only what people added changes:

| Level | What is in the landscape |
|---|---|
| 0 | Terrain only: mountains, rivers, sea, vegetation, clouds, mesas |
| 1 | + villages and bridges |
| 2 | + land art: crop patterns, hay bales, rock carvings, Zen sand, snow patterns, stone circles and spirals, cairns |
| 3 | + skyscraper cities (default) |
| 4 | + gardens: hedge mazes, tulip fields, sand drawings |

Next to the slider you choose the **time of day** (key `T`, grip button in VR): day, golden hour, sunset or misty morning. Each has its own sun disc, glow around it, light colour on the terrain, and fog, water and cloud colours. The time of day is random on every launch; `DEFAULT_TIME_OF_DAY` fixes it.

After a level or time-of-day change, at start the view fades out gently, the land is rebuilt behind the veil (about 5 s, "Buduję krainę…" text) and the view fades back in. The default level is `DEFAULT_ART_LEVEL` in `main.py`.

## Sound
A quiet, continuous wind that rises gently with speed and quietens when hovering or paused. The sound is generated in code at first launch (filtered noise with slow gusts, saved to the temporary folder), so the project contains no audio files. `M` mutes the wind and `WIND_VOLUME` in `main.py` sets the volume (0 disables sound).

## Procedure and duration
A draft 5-minute timer with prompts on a semi-transparent panel:
1. Start screen, ENTER or A.
2. SPACE or trigger: fly. Next press: hover. The panel shows "LOT" (flying) or "ZAWIS" (hovering), and the name of the current landscape appears in its top-left corner.
3. Successive cues: near, middle, far, the whole view, a gentle return of attention.
4. Closing: the glider stops, a prompt about contact with the surroundings.
5. Optional: SPACE or the trigger after the end starts free flight with no time limit.

## Desktop and VR controls
| Desktop | Quest controller | Action |
|---|---|---|
| ENTER | A | Start |
| `[` `]` or `0`–`4` (before start) | B (before start) | "How much human touch" slider |
| T (before start) | Grip (before start) | Time of day |
| SPACE | Right trigger | Start flying in the gaze direction; the next press stops gently (hover) |
| P | B | Pause and resume |
| R | — | Reset session and return to start (same world) |
| H | — | Toggle text |
| V | — | Comfort vignette (on by default in VR) |
| M | — | Mute and unmute the wind |
| Click the window, then move the mouse (right button or TAB releases the cursor); arrows; HOME | Head tracking | Look around, look straight ahead |
| ESC | — | Exit |

Climbing and descending: look clearly up or down. A quick glance at the panel does not change altitude.

## Installation, Vizard version and dependencies
Vizard 8.3.1, Windows. Open `main.py`, press F5 and choose Desktop or VR (OpenXR). No external models, textures or libraries. Building the start area takes about 5 s. View range and tree range are set by `VIEW_CHUNKS` and `DETAIL_CHUNKS`.

## EDA and HRV hypothesis
Draft: during viewing we expect stable or decreasing EDA and increased HRV compared with the start phase. Motion in VR may itself raise arousal, so flight and hover periods should be compared. A study should use a fixed seed (`FIXED_SEED`) so that all participants see the same world.

## Tests and hardware
- Desktop: run in Vizard 8.3.1 with automated scripts.
  - Tour of all nine biomes, a city and a bridge: no errors.
  - Terrain streaming during a 40-second fly-through at 40 m/s (four times the glider speed): 7 ms per frame on average, 99% of frames under 10 ms, after splitting chunk building into small portions the longest frame was 28 ms (previously up to 80 ms).
  - Land art tour: every kind was found and inspected (crop patterns, bales, carvings, Zen sand, snow, stone circles and spirals, maze, tulips, sand drawing). Performance unchanged. Sky islands, chalk figures, ribbons, lanterns and the tree spiral were removed as unnatural.
  - Slider: level 0 contains no buildings or patterns, level 4 contains every kind; rebuilding after a level change works.
  - Times of day: all four inspected on screenshots; the fade and "Buduję krainę…" text during rebuilding work; the wind sound starts.
  - Two consecutive launches produced different worlds (different seeds), each time starting above a meadow.
  - Manual mouse and keyboard test: to do.
- VR: NOT TESTED
- BIOPAC: NOT TESTED

## Safety and limitations
- **Motion only on the participant's command:** the glider starts and stops only after SPACE or the trigger, with gentle acceleration and braking. Pausing, the end of the session and returning to a safe spot always switch flight off. The view never rotates without head movement; only the glider model turns.
- **Reducing simulator sickness:** low speed (9 m/s), limited turn rate and climb angle, a static cockpit frame with wings, and a vignette that narrows the field of view during motion. Seated use is recommended in VR.
- **No crashes:** before terrain, a building or a bridge the glider slows down and gently climbs. If a collision still happened, the view fades gently and the participant returns to the last safe spot.
- Pause and exit available at any time. No sudden stimuli: the only sound is a quiet wind that changes smoothly (it can be muted). No participant data is stored.
- People with fear of heights or prone to motion sickness should opt out or use the desktop version.
- Departures from the course requirements: no separate artwork object (the landscape is the art) and camera motion on the participant's request.

## Assets and authorship
See [ASSETS_LICENSE.md](ASSETS_LICENSE.md).

## License
GPL-3.0 for the source code, subject to compatibility with the runtime license.

Research prototype, not a validated clinical intervention.
