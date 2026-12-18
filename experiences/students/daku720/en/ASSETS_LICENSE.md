[Polish version](../pl/LICENCJE_ZASOBOW.md)

# Asset register

All files are in `assets/wyspa/` unless stated otherwise. Details for each group (full names, download dates, processing) are in the `LICENCJA.txt` and `*_LICENCJA.txt` files next to the assets (in Polish).

## Models, textures and images

| File | Creator | Source URL | Exact license | Attribution | Redistribution permitted? | Changes |
|---|---|---|---|---|---|---|
| `fancy_picture_frame_02/` (glTF 1k with textures) | Poly Haven (authors on the model page) | https://polyhaven.com/a/fancy_picture_frame_02 | CC0 1.0 (https://polyhaven.com/license) | not required; given as "Fancy Picture Frame 02", Poly Haven | Yes | Files unchanged. In code: scaling, the canvas replaced with "The Ninth Wave" |
| `treasure_chest/` (glTF 1k with textures) | Poly Haven (authors on the model page) | https://polyhaven.com/a/treasure_chest | CC0 1.0 | not required; given as "Treasure Chest", Poly Haven | Yes | Unchanged. Title screen and menu in the browser only |
| `coast_sand_01/` (1k texture) | Poly Haven (authors on the texture page) | https://polyhaven.com/a/coast_sand_01 | CC0 1.0 | not required | Yes | Unchanged. Sand on the terrain and mounds |
| `secluded_beach_1k.hdr` | Poly Haven (authors on the HDRI page) | https://polyhaven.com/a/secluded_beach | CC0 1.0 | not required | Yes | Unchanged. Lighting in the browser only |
| `otoczenie/*.glb` (16 models: ships `ship_pinnace` and `dutch_ship_medium`, pier, cannon, barrels, crate, lantern, bucket, tree trunk, branches, rocks, stones, plants) | Poly Haven; authors of each model in `otoczenie/LICENCJA.txt` | https://polyhaven.com/a/<model_name>, full list in `otoczenie/LICENCJA.txt` | CC0 1.0 | not required; model names and Poly Haven given | Yes | glTF 1k downloaded 15-16 Dec 2026; in Blender 5.3 meshes simplified (Decimate), textures down to 512 px, saved as GLB |
| `palmy/*.glb` (7 models) | Nobiax (yughues); `07_lowpoly`: Julius, based on Nobiax | https://opengameart.org/content/free-palm-treez-v3, https://opengameart.org/content/palm-tree-v2, https://opengameart.org/content/palm-tree-v2-low-poly-edition | CC0 1.0 | not required; the author asks (optionally) for a link, given in the in-game credits | Yes | Blender 5.3: scaled to 6 m, trunk base at (0,0,0), textures down to 512 px, GLB |
| `waza.glb` | Scan: Virtual Museums of Małopolska (RPD MIK); object: Museum of Pharmacy, Jagiellonian University Medical College, inv. no. KGZ 5919 | https://sketchfab.com/3d-models/hydria-apothecary-vase-7d6938c0c0b54b06a0210a982a73023e | CC0 1.0 (also stored in the GLB metadata) | not required; the museum and Virtual Museums of Małopolska are credited | Yes | Decimate 60k → 40k triangles, textures down to 1024 px, GLB. The museum's description is "© all rights reserved", so the game only states facts in our own words |
| `godlo.glb` | Scan: Virtual Museums of Małopolska; object: Museum of Pharmacy, Jagiellonian University Medical College, inv. no. KGZ 5200 | https://sketchfab.com/3d-models/none-dedaa883bddd4915a5a301d30e1ead4a | CC0 1.0 | not required; the museum and Virtual Museums of Małopolska are credited | Yes | Decimate 711k → 40k triangles, textures down to 1024 px, GLB |
| Coat of arms description in the Journal of Discoveries (text, not a file) | Katarzyna Jaworska (Museum of Pharmacy, Jagiellonian University Medical College) | https://muzea.malopolska.pl/en/objects-list/889 | CC BY 4.0 | required: given in the journal entry's source line and in `znaleziska/03_godlo.md` | Yes | Facts translated and shortened in our own words |
| `stanczyk.glb` | Pedro Belthori (frame and painting model) | https://sketchfab.com/3d-models/wooden-art-frame-stanczyk-1862-690aa11fdd2348e48f915b01ad2258dc | CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/) | required: "Wooden art frame - Stańczyk (1862)", Pedro Belthori, Sketchfab, CC BY 4.0; given in the in-game credits and in the journal entry's source line | Yes | Mesh unchanged, textures down to 1024 px (JPEG), GLB (74.5 MB → 0.9 MB) |
| `obrazy/stanczyk.jpg` | Jan Matejko, "Stańczyk" (1862), National Museum in Warsaw | texture extracted from `stanczyk.glb` | public domain | not required; author and year given | Yes | Flipped vertically, resized to 1200 × 880 px (print in the journal) |
| `obrazy/dziewiata_fala.jpg` | Ivan Aivazovsky, "The Ninth Wave" (1850) | https://commons.wikimedia.org/wiki/File:Hovhannes_Aivazovsky_-_The_Ninth_Wave_-_Google_Art_Project.jpg | public domain | not required; author, year and Wikimedia Commons given | Yes | No changes to the file recorded. In the game it is cropped to the centre of the frame's canvas |
| `woda_normalne.jpg` | three.js authors | https://github.com/mrdoob/three.js/blob/r128/examples/textures/waternormals.jpg | MIT (https://github.com/mrdoob/three.js/blob/r128/LICENSE) | MIT notice in `woda_normalne_LICENCJA.txt` | Yes | Unchanged. Sea waves in the browser |

## Sounds and music

| File | Creator | Source URL | Exact license | Attribution | Redistribution permitted? | Changes |
|---|---|---|---|---|---|---|
| `dzwieki/tlo_fale.ogg` | RandomMind ("Sea and river wave sounds", waves on the Vistula) | https://opengameart.org/content/sea-and-river-wave-sounds | CC0 1.0 | not required | Yes | 0-92 s excerpt, looped with a 2 s crossfade, mono. Background in Vizard and fallback background in the browser |
| `dzwieki/fala_1.ogg`, `fala_2.ogg` | jasinski ("Beach Ocean Waves") | https://opengameart.org/content/beach-ocean-waves | CC0 1.0 | not required | Yes | FLAC → OGG |
| `dzwieki/fala_3.ogg` - `fala_6.ogg` | transitking, shared by qubodup ("Water Waves") | https://opengameart.org/content/water-waves | CC0 1.0 | not required | Yes | FLAC → OGG |
| `dzwieki/mewa_1.ogg` - `mewa_5.ogg` | Rango Mango ("Solo Seagull Sound Effects") | https://opengameart.org/content/solo-seagull-sound-effects | CC0 1.0 | not required | Yes | WAV → OGG |
| `muzyka/menu_skrzynia.ogg`, `muzyka/menu_piraci.ogg` | Eldritch Grim ("Chest of Adventure", "Pirate Adventure") | https://opengameart.org/content/chest-of-adventure, https://opengameart.org/content/pirate-adventure | CC0 1.0 | not required | Yes | Converted to OGG. Selectable menu music (`#m1`-`#m4`) |
| `muzyka/menu_wioska.ogg` | KarateStudios ("Sea side Village") | https://opengameart.org/content/seaside-village | CC0 1.0 | not required | Yes | Converted to OGG |
| `muzyka/podwodny_motyw.ogg` | Cleyton Kauffman ("Underwater Theme II") | https://opengameart.org/content/underwater-theme-ii | CC0 (readme from the pack: `muzyka/podwodny_motyw_LICENCJA.txt`) | not required; the author asks for "Music by Cleyton Kauffman" | Yes | Converted to OGG |
| `dzwieki/tlo_wyspa.ogg` | Ollie Ambience channel ("Tropical Island Ambience") | https://www.youtube.com/watch?v=kkOuS-4GBlE | **UNKNOWN** (not CC0) | given in the in-game credits | **Not established** | Excerpt 2:02:00-2:05:03, looped, +12 dB. Default background in the browser |
| `muzyka/menu_jaskinia.ogg` | Realms of Ambience channel ("Pirate Cave Ambience") | https://www.youtube.com/watch?v=D6ard0kwYnE | **UNKNOWN** (not CC0) | given in the in-game credits | **Not established** | Excerpt 0:00-3:03, looped. Default menu music in the browser (`#m0`) |
| `dzwieki/hover_menu.mp3`, `dzwieki/click_menu.mp3` | provided by the project author | source not established | **UNKNOWN** | to be completed | **Not established** | Unchanged. Menu sounds in the browser |

**Note:** the last four audio files do not meet the course requirement (CC0, CC BY or public domain). They were added on the project author's decision on 16 Dec 2026. Before inclusion in the course repository their license must be established, or they must be replaced with the CC0 recordings already in the repository (`tlo_fale.ogg`, `menu_skrzynia.ogg`, `menu_piraci.ogg`, `menu_wioska.ogg`, `podwodny_motyw.ogg`). The Vizard version (`main.py`) uses only `tlo_fale.ogg` (CC0).

## Assets loaded from the internet (not in the repository)

| Asset | Creator | Source URL | Exact license | Notes |
|---|---|---|---|---|
| three.js r128 and `GLTFLoader.js`, `RGBELoader.js`, `Sky.js` | three.js authors | https://github.com/mrdoob/three.js (CDN: cdnjs, jsDelivr) | MIT | Engine of the browser version |
| Fonts: Roboto Condensed, Pirata One, Fraunces, Caveat, Great Vibes, Cormorant Garamond | authors listed on each font's Google Fonts page | https://fonts.google.com | SIL Open Font License 1.1 | Interface, logo and Journal of Discoveries in the browser |

## Unused files

`assets/marble_bust_01/` (Rico Cilliers, Poly Haven, https://polyhaven.com/a/marble_bust_01, CC0 1.0) is left over from the previous concept ("Pavilion of Three Voices"). The game does not load it; to be removed before submission.

## Original work

The island terrain, the sea with shader waves, the sky, the mounds, the glints, the journal sketches drawn from the 3D models, the magnifier icon (SVG), the digging, footstep, discovery and interface sounds generated with Web Audio, the Vizard terrain, journal page and on-screen text (`vizshape`, `viz.addText3D`), and all in-game texts were created by Dawid K. s35108 (2026) and are part of the code licensed under GPL-3.0.

No models or files from the WorldViz asset library are included.
