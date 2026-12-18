# Threshold and Point of Light (Próg i punkt światła)

## Project Information and Authorship
- **Author:** technopol99
- **Year:** 2026
- **Title:** Threshold and Point of Light (*Próg i punkt światła*)
- **License:** MIT (code and documentation; see `en/ASSETS_LICENSE.md` and `pl/LICENCJE_ZASOBOW.md`)
- **Original URL:** `https://github.com/technopol99/XR-LivingLab-OpenVR/tree/projekt-vr-s35368/experiences/students/pl/technopol99`
- **Base Repository:** `https://github.com/gpVRLABippas/XR-LivingLab-OpenVR`
- **Preferred Citation:** technopol99 (2026). *Threshold and Point of Light* [VR Experience, WorldViz Vizard 8.3.1]. XR Living Lab OpenVR. `https://github.com/technopol99/XR-LivingLab-OpenVR/tree/projekt-vr-s35368/experiences/students/pl/technopol99`

## 1. Psychological Goal
The experience allows users to contrast two modes of attentional processing: **distraction under stimulus overload** (cognitive overload / multitasking) and **calm, sequential focus on a single element** (*single-tasking*, MBCT-inspired mindfulness, and CBT grounding principles). Participants practice noticing when attention is pulled in multiple directions and redirecting focus to a single point in the present moment.

## 2. Role of Art
The *liminal space* aesthetic (an endless foggy field with a single freestanding doorway) and stark high-contrast night lighting inspired by flash photography and *dithering*/halftone aesthetics serve a conceptual purpose rather than decoration. They visually embody **attentional narrowing and perceptual noise**:
- **Day mode** exposes an open landscape populated by multiple competing objects.
- **Night mode** darkens the surroundings and isolates one object under a spotlight — illustrating selective focus as well as tunnel vision under stress or fatigue.

## 3. Experience Flow (~5 minutes / 300 s)
| Time | Phase (Marker) | Visual Mode | Description |
| --- | --- | --- | --- |
| 00:00–00:20 | `PHASE_0_INTRO` | Day | Welcome, calm orientation toward the field and distant doorway. |
| 00:20–01:20 | `PHASE_1_DAY_OVERLOAD` | Day | All 18 objects are visible at once. Users may collect the nearest object (`E`) or simply observe the feeling of overload. |
| 01:20–03:40 | `PHASE_2_NIGHT_FOCUS` | Night | Dark fog and a spotlight isolate exactly one object. Collecting (`E`) shifts attention to the next object. |
| 03:40–04:30 | `PHASE_3_DAY_PERSPECTIVE` | Day | Full horizon returns; brief reflection on narrowed vs. broadened attention. |
| 04:30–05:00 | `PHASE_4_REFLECTION` | Day | Quiet closing phase facing the doorway threshold. |

### Desktop Controls
- `S` — start the 5-minute session
- `Space` — manual Day / Night toggle (logged as a marker)
- `E` — collect object (Night: spotlighted object; Day: nearest object)
- `R` — full session restart from 00:00
- `X` — safe session abort (displays status screen)
- `Esc` — exit Vizard

## 4. Hypothesis
> Shifting from a multi-stimulus environment (Day) to a single-spotlight focus task (Night) and back to an open horizon (Day) will be associated with higher perceived attentional clarity and lower subjective cognitive overload during sequential focus, alongside observable shifts in autonomic indicators when measured.

**Disclaimer:** Physiological changes (SCL, RMSSD, respiration) **do not prove clinical efficacy**. This is an educational/artistic research prototype.

## 5. Running from a Clean Clone (Vizard 8.3.1, Windows)
1. Clone the repository and navigate to `experiences/students/pl/technopol99/`.
2. Open and run `main.py` in **WorldViz Vizard 8.3.1** (Windows).
3. No absolute paths or external asset files are required; all geometry is procedurally generated using built-in Vizard modules.
4. Optional event markers are written locally to `local_logs/session_markers_<timestamp>.csv` (excluded from Git via `.gitignore`).

## 6. Acceptance Test Results
Status as of submission (no access to a Windows machine with Vizard 8.3.1; not available on university Horizon desktop):

| Criterion | Status | Notes |
| --- | --- | --- |
| No local absolute paths in `main.py` | **Pass** | Code review; uses `os.path.dirname(os.path.abspath(__file__))`. |
| Legal and documented assets | **Pass** | Built-in Vizard primitives only; no third-party asset files included. |
| Required folder layout & PL/EN documentation | **Pass** | Includes `main.py`, `pl/INSTRUKCJA.md`, `en/README.md`, `pl/LICENCJE_ZASOBOW.md`, `en/ASSETS_LICENSE.md`. |
| Launch from clean clone in Vizard 8.3.1 (Windows) | **Not tested** | Pending Windows / Vizard 8.3.1 access. |
| Desktop & controls test (`S`, `Space`, `E`, `R`, `X`) | **Not tested** | Pending Vizard 8.3.1 runtime test. |
| VR headset test | **Not tested** | No headset access at submission. |
| Full 5-minute session (05:00) | **Not tested** | Pending Vizard 8.3.1 runtime test. |
| Abort (`X`) and restart (`R`) test | **Not tested** | Pending Vizard 8.3.1 runtime test. |
| Local CSV marker logging verification | **Not tested** | Pending Vizard 8.3.1 runtime test. |

## 7. Instruction Readability, Usability, Comfort, Coherence & User Observations
Template to be populated after Windows runtime and pilot testing:
- **Instruction readability (1–5):** *not tested*
- **Usability & control intuitiveness (1–5):** *not tested*
- **Visual comfort / absence of cybersickness (1–5):** *not tested*
- **Artistic–psychological coherence (1–5):** *not tested*
- **User observations:** *pending first test run*

## 8. VR Wellbeing Challenge (Optional, When Equipment Is Available)
- Participation is **voluntary**.
- Protocol: **5-minute baseline measurement** followed by the **5-minute experience** (05:00).
- Logged markers (local CSV only): `SESSION_START`, `PHASE_0_INTRO`, `PHASE_1_DAY_OVERLOAD`, `PHASE_2_NIGHT_FOCUS`, `PHASE_3_DAY_PERSPECTIVE`, `PHASE_4_REFLECTION`, `MODE_TOGGLE_DAY`, `MODE_TOGGLE_NIGHT`, `ITEM_COLLECTED`, `SESSION_ABORT`, `SESSION_RESTART`, `SESSION_END`.
- Planned signals (if hardware is available): **SCL**, **RMSSD**, and **respiration** (if available).
- **No participant data is stored in this repository.**
- Physiological changes do not prove clinical efficacy.
- Status: **Not tested** (no access to Windows / sensors on submission day).

## 9. Known Limitations
- The script has not yet been executed or visually inspected in Vizard 8.3.1 on Windows.
- Dedicated `vizconnect` headset binding is not yet configured (kept desktop-safe by default).
- Halftone/*dithering* visual overlay shaders and ambient audio are deferred to future iterations to avoid unverified third-party assets.
- HUD font sizes and contrast require visual calibration after the first monitor/headset run.
