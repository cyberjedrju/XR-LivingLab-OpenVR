[Polska wersja](../pl/INSTRUKCJA.md)

# Minimal Vizard starter

Open [main.py](../main.py) in Vizard 8.3.1, press F5 and choose Desktop or VR.

The scene contains a floor, grid and three colored landmarks. No external files are required.

| Keyboard | Quest controller | Action |
|---|---|---|
| Arrows | Head movement | Look |
| ENTER | A | Start five-minute timer |
| SPACE | Right trigger | TEST marker |
| E | B | End |
| R | — | Abort/reset |
| HOME | — | Reset desktop view |
| ESC | — | Abort and exit |

Copy this folder's contents (without an extra enclosing directory) into your individual directory `experiences/students/<github-login>`. Add your code in the scene section before the BIOPAC footer.

Select `MARKER_MODE = 'OFF'`, `'TTL'` or `'NDT'` in main.py (OFF by default). For TTL, set the verified `TTL_PORT`. See the [BIOPAC protocol](../../docs/en/biopac_protocol.md). Controller bindings target Quest; the operator can use the keyboard as a fallback.

Status: VR operation via Quest Link confirmed. Remaining desktop, headset/controller and BIOPAC tests are pending.

Complete both PL and EN documentation and asset registers using the [experience and source header template](../../docs/en/experience_readme_template.md) and [asset register template](../../docs/en/assets_license_template.md). Preserve earlier authors' notices and identify your own contribution.
