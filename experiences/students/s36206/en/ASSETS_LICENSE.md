[Polska wersja](../pl/konfiguracja_i_testowanie_vizarda.md)

# Vizard setup and testing

Install [Vizard 8](https://www.worldviz.com/vizard) on Windows; target version 8.3.1. Install the proprietary runtime separately. The Free license is limited to personal and evaluation use, not academic use; scripts exit after five minutes. On an appropriately licensed test workstation, temporarily shorten `SESSION_SECONDS` to 60–120 s for quick tests and restore 300 s before submission. Run full tests using a license appropriate for the use and runtime. Lite permits classroom script execution without this time limit; published EXEs in Free/Lite still have a five-minute limit. [Editions](https://docs.worldviz.com/vizard/latest/Installation.htm) · [License terms](https://docs.worldviz.com/vizard/latest/Legal_stuff.htm) · [Publishing EXEs](https://docs.worldviz.com/vizard/latest/Publishing_as_an_EXE.htm).

**Desktop:** open the script in the IDE, press F5 and select Desktop. No headset or OpenXR runtime is needed.

**PC VR:** connect Quest 3 using Link or Air Link and set Meta Quest Link as the active OpenXR runtime. For Vive, use an appropriate runtime (e.g. SteamVR). Start the PC VR session inside the headset before F5, select VR and check stereo and tracking. This is not a standalone Quest app.

If VR initialization fails, inspect the console. Error XR_ERROR_FORM_FACTOR_UNAVAILABLE (-35) means the runtime could not provide the requested headset; check whether the PC VR session is active. Close the app and retry in Desktop mode if needed. Fallback is not guaranteed after a runtime-level crash.

## Acceptance checks

| Check | Expected result |
|---|---|
| Desktop without headset | Scene renders and controls work |
| VR with headset | Stereo, correct scale and floor level, head tracking and controller actions |
| Missing runtime | Clear diagnostic; desktop fallback or manual restart |
| Stop and restart | ESC exits; F5 restarts; documented session controls work |
| Assets | Fresh clone runs without required absolute paths |
| BIOPAC off | Starter runs without equipment |
| BIOPAC TTL and NDT | Instructor confirms markers in the actual recording |

Record actual device, Vizard version and result: PASS, FAIL or NOT TESTED.

## Official documentation

- [OpenXR](https://docs.worldviz.com/vizard/latest/openxr.htm)
- [Vizconnect](https://docs.worldviz.com/vizard/latest/vizconnect_introduction.htm)
- [Dialogs](https://docs.worldviz.com/vizard/latest/vizinput_dialogs.htm)
- [Procedural shapes](https://docs.worldviz.com/vizard/latest/Vizshape.htm)
- [Camera controls](https://docs.worldviz.com/vizard/latest/vizcam.htm)
- [BIOPAC NDT](https://docs.worldviz.com/vizard/latest/Biopac_physiological_recording.htm)
- [Examples](https://docs.worldviz.com/vizard/latest/Example_scripts.htm)
