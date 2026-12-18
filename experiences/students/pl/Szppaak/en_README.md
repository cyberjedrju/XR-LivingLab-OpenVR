Night Beach – "Near–Far"





Authorship and citation

Authors: Alicja Szpak (GitHub: Szppaak)

Year: 2026

Project title: Night Beach – "Near–Far"

Original project address: https://github.com/Szppaak/OpenVR\_Molo\_s36464/tree/projekt\_s36464\_Szppaak/experiences/students/pl/Szppaak Code license: GPL-3.0

Preferred citation: Szpak, A. (2026). Night Beach – "Near–Far" \[VR experience, version 0.3]. XR Living Lab, IP PAN.   https://github.com/Szppaak/OpenVR\_Molo\_s36464/tree/projekt\_s36464\_Szppaak/experiences/students/pl/Szppaak Own contribution and earlier work: the concept, scene, script and texts are the author's (with help from the AI assistant Claude). The code is based on the XR Living Lab template (GPL-3.0): Desktop/VR selection, controller handling and the BIOPAC footer come from the template; changes are marked \[MOJE] in the code.



Authors retain copyright to their own contribution. See the collaboration and authorship rules.



Psychological goal and mechanism



Training flexibility of attention and distance from thoughts (MBCT-inspired, catalogue exercise no. 3 "Near–Far"). Attention is guided through the near, middle and far planes, then to the whole scene. At each plane the participant notices a thought and gently returns attention. At the end they may voluntarily turn toward the lights and people behind them, strengthening the sense of choosing where to direct attention.



Scientific sources

Segal, Z. V., Williams, J. M. G., Teasdale, J. D. (2013). Mindfulness-Based Cognitive Therapy for Depression, 2nd ed. Guilford Press.

Beck, J. S. (2020). Cognitive Behavior Therapy: Basics and Beyond, 3rd ed. Guilford Press.

Catalogue of VR psychological exercises – CBT and MBCT (XR Living Lab, IP PAN), exercise no. 3.

Kaplan, S. (1995). The restorative benefits of nature. Journal of Environmental Psychology, 15(3), 169–182.

Artistic element and its function



A night seascape in three planes: wet sand and foam (near), dark waves (middle), horizon, moon and distant lights (far). Behind the participant: lamps, a terrace with people and a path to the city. The planes are the material of the exercise: the current plane is gently brightened, guiding the gaze without moving the camera.



Procedure and duration



300 s (5 min): introduction 30 s, near 50 s, middle 50 s, far 50 s, whole scene 40 s, turning around (optional) 45 s, ending 35 s. Markers: 1 START, 2 END, 3 TEST, 4 ABORT, 5 RESET, 10–16 stages, 20 turn toward lights, 21 turn back to sea. Default MARKER\_MODE = 'OFF' (markers printed to the console).



Controls in desktop and VR mode



Desktop: ENTER start, E end, R abort and reset, SPACE test marker, arrow keys look around, HOME view, ESC exit. VR (OpenXR): A start, B end, trigger test marker, turn your head and body; R and ESC on the keyboard.



Installation, Vizard version and dependencies



Vizard 8.3.1, Windows. Run main.py (F5) and choose Desktop or VR. Dependencies: Vizard modules only; no external files.



EDA and HRV hypothesis



Exploratory hypothesis: during attention guidance (markers 11–14) EDA will be lower or more stable and HRV (e.g. RMSSD) higher than during the introduction (marker 10). Turning toward the lights (marker 20) may briefly raise EDA.



Tests and hardware

\* Desktop: TESTED (2026-12-16) – the scene starts, full \~5-minute run, abort and reset (R) work, markers appear in the console. Notes: \[e.g. anything slow or not working]

\* VR: NOT TESTED

\* BIOPAC: NOT TESTEDSafety and limitations



No sudden stimuli or forced camera movement; can be interrupted at any time (R, ESC); no participant data collected. Limitations: instruction text is not visible in VR headsets, no sound yet, scene built from simple shapes, VR and BIOPAC not tested.



Assets and authorship



No external assets (only vizshape shapes). See RESOURCE\_LICENSES.md.



License



GPL-3.0 for the source code, subject to verifying compatibility with the license of the runtime environment.



Research prototype, not a validated clinical intervention.

