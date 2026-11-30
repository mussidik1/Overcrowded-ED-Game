# Round 15 (v0.33.0 to v0.36.0): status

Six reviewers on `git diff 1ae8ab0..79b6da4` (v0.36.0), Nov 30, 2026. A second agent checked every Critical and High at 79b6da4
(`verification.md`). v0.36.0 shipped behind the gate before the reviews finished (the owner's overnight order: step 2, then step 3).

| Reviewer | Score | Critical | High | Medium | Low | Nitpick |
|---|---|---|---|---|---|---|
| R1 architecture | 6.5/10 | 0 | 0 | 5 | 7 | 2 |
| R2 tooling, docs, legal | 7/10 | 0 | 0 | 4 | 4 | 5 |
| R3 game tech, security, privacy | 7/10 | 0 | 1 | 1 | 4 | 4 |
| R4 UI/UX | 5/10 | 0 | 4 | 7 | 5 | 2 |
| R5 player and game design | 5/10 | 0 | 3 | 4 | 7 | 5 |
| R6 clinical | 6/10 | 0 | 1 | 3 | 5 | 6 |

## Critical and High: verified, fixed in v0.36.1

| Finding | Verified | Fix |
|---|---|---|
| R6.15-01 / R5.15-03 / R1.15-04 Pericarditis STEMI alert activates nothing, card differs | High | A STEMI alert always activates cardiology (`autoConsult`); the mimic keeps the door-to-balloon row; No STEMI stands down (`cathDown`), or cardiology stands down 20 min after reaching the bedside; no d2b90 miss for a mimic. rules16 uses a real shift; rules18 |
| R5.15-02 ESI 1 and resus bay vs ESI 2 and a room | High (chip, room) | Pericarditis alert is ESI 1. The per-case complaint wording (Medium) stays open |
| R5.15-01 Averaged grade forgives STEMI misses and unsigned ECGs | High | `mustCap()`: two stars at most after a missed or unsigned STEMI, any other must-not-miss harm, or most ECGs unsigned; the summary names the reason. rules18 |
| R3.15-01 / R1.15-02 ECG buttons rebuilt every frame; mouse clicks lost | High | Pattern id from a hash of the tracing key. ecg_test checks the ids; the verifier's click script: 15 of 15 clicks (0 to 300 ms) land |
| R4.15-01 Viewer cuts off leads I to III | High | `place-items: normal` on the ECG viewer; ecg_test checks the left edge |
| R4.15-03 ECG lesson card off screen sideways | High | The coach card is capped to the space it has and scrolls, buttons sticky |
| R4.15-04 Lesson ECGs tiny, can't open | High | The practice tracing is a button that opens the full-screen viewer (no reading, no sign buttons) |

## Rated Medium by the verifier, left open

- R4.15-02 "Which one?" on centre taps (2D floor only; the 3D floor is the default). Tried: a direct hit on a small target wins.
  It shrank neighbours' 44 px reach in packed spots and failed the tap sweep, so it was reverted. Needs a design call.

## Open (Medium and below), for the owner

- Clinical: R6.15-02 pericarditis ST too shallow; R6.15-03 RV infarct and nitrates; R6.15-04 pericarditis scoring; R6.15-05 written
  ECG reading in HEART/CSRS parts; others Low.
- Design: R5.15-04 mimic rate; R5.15-05 Rush rank farming; R5.15-06 Legal scales with volume; R5.15-07 signature busywork.
- Tech: R1.15-01 pre-shift ECGs with no signature record; R1.15-03 Repeat ECG schedules nothing; R1.15-05 ECG flow tests; R3.15-02
  signing after the patient left; R3.15-03 / R1.15-10 career v2 breaks rollback to v0.35.
- UI: R4.15-05 to R4.15-11 (lesson behind "turn sideways", quiz never resets, viewer and Escape/Back, pop-ups over Next, summary
  ECGs small, caption contrast, ECG terms missing from Words).
- Tooling: R2.15-01 WebKit job hides failures; R2.15-02 ui_test random seed (and map3d_test's 3D room tap flaked once on main).
- All Lows and Nitpicks in the six reports.

## Mediums: fixed in v0.37.0

R6.15-02 (pericarditis J-point elevation, PR depression, Spodick ratio; the test measures against TP), R6.15-03 (no nitroglycerin in a
suspected right-ventricle infarct; V4R), R6.15-04 (aspirin fills the slot, echo required, colchicine dose), R5.15-02 complaint pool,
R5.15-04 (inferior as common as anterior, the mimic about 1 in 5 alerts, walk-ins), R5.15-05 (the attending's Rush earns half), R5.15-06
(legal events scaled past 30 patients), R5.15-07 (unsigned ECG costs more), R1.15-01 (overnight ECGs signed by the night doctor),
R1.15-02 and R1.15-04 (v0.36.1), R1.15-03 (Repeat ECG on Arrival repeats), R1.15-05 (rules19 plays real shifts and arrivals),
R3.15-02 (no signing after scoring or departure), R3.15-03 / R1.15-10 (a v1 rank copy for rollbacks), R4.15-05 to R4.15-11, R2.15-01
(WebKit failures surface as run warnings; Tab checks skipped in WebKit), R2.15-02 (ui_test seeded), R2.15-03 (release records).
Also found and fixed: a walk-in lateral STEMI had no door-to-balloon goal.

Still open: R4.15-02 ("Which one?" on centre taps; the owner's call), the WebKit menu width (395 px on a 390 px phone), R2.15-04
(process: the phone check before main), and the Lows and Nitpicks.
