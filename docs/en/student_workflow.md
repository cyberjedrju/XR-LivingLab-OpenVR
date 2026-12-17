[Polska wersja](../pl/plan_zajec.md)

# Four practical sessions

Individual project: an approximately five-minute Vizard experience using art to support psychological well-being. These are research prototypes, not validated treatments.

| Session | In class | Weekly submission |
|---|---|---|
| 1. Start | Fork, clone, create personal folder and draft PR; run starter/examples on desktop and headset; try BIOPAC if available; first edits | Running scene, short concept, first commit and push |
| 2. Environment | Develop the artistic scene, models, lighting, textures, sound and viewpoint; optimize and test on desktop | Working scene with artwork, clear psychological objective and documented assets |
| 3. Experience | Add instructions, sequence, timing, interaction if needed, stop/restart and markers; test full experience | Complete approximately five-minute beta, desktop test and headset/BIOPAC results if available |
| 4. Evaluation | Run completed applications on a common station, test headset/desktop, assess usability and optional psychophysiology | Final code, documentation and license registers in en and pl subfolders, test results; ready-for-review PR |

Every week: commit and push to the same project branch; comment in the same PR with changes, what works, problems and next steps. Do not wait until the last session. The instructor decides when to merge after the technical scope review and functional evaluation.

## Detailed requirements

- [Session 1 – setup and concept](session_01_requirements.md)
- [Session 2 – artistic environment](session_02_requirements.md)
- [Session 3 – complete experience beta](session_03_requirements.md)
- [Session 4 – final application and evaluation](session_04_requirements.md)

## Project inspiration

See the [24 environment ideas](environment_ideas.md).

Also choose a [CBT- or MBCT-inspired psychological exercise](psychological_exercises_catalogue.md) or propose your own mechanism.

## Technical review

Only paths under `experiences/students/<lowercase-github-login>/` may change. In Files changed, review all changes and both paths of renames. No student code is executed as part of the scope check. [Instructor PR review guide](pr_review.md). Do not merge if the scope check fails or is missing; a human must still review changed paths and code. Check the latest head commit before merging. Test untrusted student code only on an appropriate isolated station without secrets or participant data.

## Final acceptance

A reproducible entry script main.py, local legal assets and relative paths, independent desktop launch, headset operation where equipment is available, a clear psychological objective, art as part of the experience, safe interruption and restart, software event markers (BIOPAC hardware optional), and separate English/Polish documentation. Report untested hardware honestly.
