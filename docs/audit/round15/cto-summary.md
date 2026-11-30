# CTO summary: overnight run, Nov 30, 2026

**Bottom line:** v0.35.0 and v0.36.0 are live behind the gate. Round 15 reviewed everything since v0.33.0. All seven verified Highs are fixed in v0.36.1, now live behind the gate (`main` adbcab0, Deploy green). No Criticals. No database change. The gate stays on.

## What shipped

| Version | What | Status |
|---|---|---|
| v0.35.0 | STEMI mimics (pericarditis false alert), inferior and lateral STEMI, walk-in STEMIs, case mix by ESI per level | Live, Deploy run 7 green |
| v0.36.0 | Framework: 44 px taps and the "Which one?" sheet, 12 px floor labels, the meter with Next, every risk-score part listed, attending grading (average stars, Legal at its peak), career rank by level, review reasons for diagnoses and ECGs, five ECG drawing fixes, the gate's empty-password message | Live, `main` 15cd66a, Deploy green |
| v0.36.1 | Round 15 fixes (below), plus two CI flakes fixed (tap_test chairs under floor notices; events_test card) | Live, `main` adbcab0, Deploy green |

## Round 15: six hostile reviewers, then a second agent checked each Critical and High

| Reviewer | Score | High |
|---|---|---|
| R1 architecture | 6.5 | 0 |
| R2 tooling, docs, legal | 7 | 0 |
| R3 game tech, security | 7 | 1 |
| R4 UI/UX | 5 | 4 |
| R5 game design | 5 | 3 |
| R6 clinical | 6 | 1 |

**Fixed in v0.36.1, all 7 verified Highs:**

1. **The pericarditis "STEMI alert" gave itself away.** It now looks like a true STEMI until you sign it: ESI 1, cath team activated, a door-to-balloon row. No STEMI stands the team down. If nobody signs, cardiology stands down 20 minutes after reaching the bedside.
2. **Grading forgave missed STEMIs.** The attending is capped at 2 stars after a missed or unsigned STEMI, any other must-not-miss harm, or most ECGs left unsigned. The summary says which.
3. **ECG buttons were rebuilt every frame.** Mouse clicks on a laptop were lost. They now land 15 of 15 times.
4. **The ECG viewer cut off leads I to III on phones.** It now opens at lead I.
5. **The ECG lesson card ran off a sideways phone.** It now fits and scrolls.
6. **The lesson's practice ECGs were tiny and couldn't be opened.** Tapping one opens it full screen.

**Left open:** the verifier rated "Which one?" appearing on centre taps as Medium; it affects only the flat floor, and 3D is the default. A quick fix broke 44 px reach in packed spots, so I reverted it. It needs a design call.

## Tests

- `npm test`: 921 ok, 0 fail. New `rules18.js`. `rules16` now tests a real pericarditis alert, not a hand-made one.
- Stress: 188 shifts, vitals in range. Lint clean. The committed build matches the source.
- UI tests all pass locally: tap, report, ECG, attending UI, map, crash, ui, class, imaging, and the ECG lesson.
- Golden: only the version stamp moved.

## Risks and open items (Medium and below)

- **Clinical:**
  - The pericarditis ST elevation is drawn too shallow.
  - Nitroglycerin is not flagged in an RV infarct.
  - The pericarditis drug scoring is incomplete.
  - HEART and CSRS score parts show the written ECG reading.
- **Design:**
  - The STEMI mimic is rare: about 13% of STEMI alerts.
  - The Rush is the fastest way to earn rank for weaker players.
  - Legal risk grows with patient volume.
  - About 90% of ECG signatures are "No STEMI".
- **Tech:**
  - ECGs done before the shift starts have no signature buttons.
  - "Repeat ECG on Arrival" schedules nothing.
  - An ECG can still be signed after the patient leaves.
  - A rollback to v0.35 resets career rank.
- **Tooling:**
  - The WebKit job hides failures.
  - `ui_test` uses a random seed and flakes.
  - `map3d_test`'s 3D room tap flaked once on `main`.
  - Fixed this run: `tap_test` (floor notices blocked taps on chairs) and `events_test` (R2.13-03).
- **Process:**
  - The phone check (`docs/SMOKE.md`) has not been run on v0.34 to v0.36.
  - No licensed clinician sign-off yet. The owner reviews once the game is built.

## Recommendation

**GO for testers behind the gate. NO-GO for real students** until the clinical sign-off and the phone check. Next: the owner's orders. The trauma chunk is waiting and has not been started.

Full reports: `docs/audit/round15/` (six reports, `verification.md`, `STATUS.md`).
