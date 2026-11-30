# Reviewer 6 (clinical accuracy), round 15, v0.33.0 to v0.36.0

Frozen copy: `scratchpad/r15/src` (commit 79b6da4). Scratch work: `scratchpad/r15/r6/` (gen.js and shot.py draw every reading in the game with the same code as `ecgSVG`; the PNGs are in `r6/png/`; meas.js measures J point, J+60, PR and T against the TP baseline for every lead, with output in `r6/meas.txt`; ui.py drives the built page).

## 1. Verdict

**Do not ship to `main` until R6.15-01 is fixed.** The v0.35 goal was "the alert tag never gives the answer". In a real shift it still does: a true STEMI alert shows a cardiologist on the way and a door-to-balloon clock, and a pericarditis alert shows neither. The drawings are much better than in round 14. The three STEMI shapes, NSTEMI, LBBB, RBBB, LVH at half standard, hyperkalemia, TCA, CHB and A-fib all read correctly. The pericarditis tracing is too faint to teach from. Everything else is Medium or lower.

## 2. Score: 6/10

## 3. Findings, worst first

### R6.15-01 · High · The pericarditis "STEMI alert" gives itself away, and the cath lab is never activated
- **Where:** src/engine.js:5218 (`pericard` has no `con`), 1444 (`autoConsult` returns when `!p.con`), `noGoal: ['d2b90']`. src/ui.js:830 (Consult row) and :1003 (goal rows). engine.js:4144 (the charge nurse is told "Cath lab activated").
- **What is wrong:** A true STEMI alert gets cardiology auto-requested and a "Door to balloon under 90 min" row. A pericarditis alert gets no consult ("Unknown until the workup is back") and no door-to-balloon row. Before reading a single lead, the attending can tell the mimic from the real thing by the card. Because nothing was activated, the lesson's line "Sign No STEMI and the cath lab stands down" (ui.js:2031, eg6) and the stand-down in `ecgSign` (engine.js:3701) never happen in play. The charge nurse is told "Cath lab activated" for a team that never comes. rules16.js:108 hides this by setting `p.consult` by hand.
- **How verified:**
  - Engine: after an alert arrives, `pericard` has `con null`, `consult {"st":"none"}` and goals `['ecg10']`. `stemi` has `consult {"st":"req","spec":"cards",...}` and goals `['ecg10','d2b90']`.
  - Real shift (hard, seed 906): p66 pericard is an EMS STEMI alert with `con null` and `consult none`.
  - UI (ui.py): the pericard card shows only "Door to ECG under 10 min". The stemi card shows "Dr. Hartwell (Cardiology) coming in 6m" and "Door to balloon under 90 min".
- **Fix:**
  - Give `pericard` an activation on the alert: `con: 'cards'` only for the auto-consult, or a separate `alertCon`, so `autoConsult` fires.
  - Show the d2b90 row for every STEMI alert until the attending signs No STEMI or cardiology stands it down. Score the goal only for `STEMI_CASES`.
  - Remove the manual consult from rules16.js:108 and assert the activation happens from a real arrival.
  - Add a test that the Consult row and goal rows are the same for `stemi` and `pericard` before the signature.
- **Effort:** S to M (2 to 3 h).

### R6.15-02 · Medium · The pericarditis tracing barely shows ST elevation, and its ST/T ratio points to early repolarization
- **Where:** engine.js:4644 (`ST.a 0.13`, `PR 0.07`). rules16.js:99 (threshold 0.08 mV at J+60, measured from a baseline that sits inside the depressed PR segment).
- **What is wrong:** Measured against the TP segment at the J point:

  | Lead | J point (mm) | J+60 ms (mm) |
  |---|---|---|
  | I | 0.4 | 0.7 |
  | II | 0.8 | 1.4 |
  | aVF | 0.6 | 1.0 |
  | V3 | 0.8 | 1.7 |
  | V4 | 1.1 | 2.2 |
  | V5 | 0.9 | 1.7 |
  | V6 | 0.6 | 1.1 |

  Only V4 reaches 1 mm at the J point. The PR depression is 0.3 to 0.7 mm. In V6 the ST/T ratio is 0.6 / 3.5 = 0.17. Spodick's ratio of 0.25 or more favours pericarditis, so this tracing favours benign early repolarization. On the drawn page (r6/png/e17_pericard.png) it looks like a normal ECG with slightly tall T waves. The lesson and ECG_WHY tell the learner to see "ST elevation in nearly every lead". The test passes only because it measures at J+60, on the T upstroke, from the depressed PR baseline. That adds about 0.5 mm.
- **How verified:** `node r6/meas.js`. Visual check of e17_pericard.png.
- **Fix:**
  - Raise `ST.a` to about 0.22 to 0.25 (J point 1.5 to 2 mm in II and V4 to V6) and `PR` to about 0.1 (PR depression of 0.8 mm or more in II).
  - Keep aVL near 0 and III below II.
  - Change the test to measure ST at the J point against the TP segment. Assert J ≥ 0.1 mV in 6 of 7 leads and an ST/T ratio in V6 ≥ 0.25.
- **Effort:** S (1 h, plus re-checking the lead-group mirror tests).

### R6.15-03 · Medium · Inferior STEMI with full neck veins: nitroglycerin is scored "fine"
- **Where:** engine.js:5206–5211 (`also: ['ntg', ...]`, exam "Neck veins a little full", `why` "check the pressure"). engine.js:442 (ntg is harm only if SBP < 90). ui.js:2027 (eg2: "check the pressure").
- **What is wrong:** An inferior STEMI with HR 58, BP 112/70, clear lungs and raised JVP is a right ventricular infarct until proven otherwise. ACC/AHA says to avoid nitrates in suspected RV infarction whatever the pressure, and the right step is right-sided leads (V4R). The case says the right ventricle may be in trouble, then scores nitroglycerin as a fine add-on at SBP 112. The lesson teaches "check the pressure" rather than "get V4R".
- **How verified:** Code read. `contraOf` for stemiinf at SBP 112 does not include ntg.
- **Fix:**
  - Either add `addContraIf('stemiinf', { ntg: () => true })` with the CONTRA_WHY line "the bottom wall can take the right ventricle with it: nitroglycerin can crash the pressure", or remove "neck veins a little full" from the exam.
  - Change the lesson and the `why` to "get right-sided leads (V4R) before nitroglycerin".
- **Effort:** S.

### R6.15-04 · Medium · Pericarditis: aspirin can't fill the anti-inflammatory order, and no echo is required
- **Where:** engine.js:5222 (`req: { meds: [['ibu','ketor'], ['colch']] }`, `also: [... 'asa']`, `need.n: ['trop','cbc']`).
- **What is wrong:**
  - High-dose aspirin is an ESC Class I first-line choice equal to ibuprofen. Here it never fills the slot.
  - The `why` and `pitfall` say to send the patient home only if there is no effusion and to check by bedside ultrasound. But `echo` is only `ok`, so a player who discharges without an echo still scores clean. ESC 2015 makes a transthoracic echo Class I in suspected pericarditis.
  - There is no colchicine dose anywhere: 0.5 mg twice a day, or once a day under 70 kg, for 3 months. The game shows no doses elsewhere either, so the missing dose alone is a Nitpick.
- **How verified:** Code read. rules10 plays the case without an echo and expects a clean score.
- **Fix:** `req.meds: [['ibu','ketor','asa'], ['colch']]`. Move `echo` into `need.n`, or make an echo a condition of home. Optionally add the colchicine dose to the lesson or pearl text.
- **Effort:** S. golden.js answer keys will move.

### R6.15-05 · Low · Risk-score parts show the written ECG reading to the attending on a regular shift
- **Where:** engine.js:1295 (HEART: "ECG normal (0)" or "ECG nonspecific changes (1)"), :1306 (CSRS: "QRS 140 ms, a new bundle branch block (1)", "ED diagnosis: cardiac syncope, no warning with that ECG (2)"). ui.js:998–1001.
- **What is wrong:** CLAUDE.md says never show the written reading to the attending on a regular shift. Once the diagnosis is picked, the Risk line spells out the reading. This can happen while the ECG is still unsigned. No STEMI is involved, so no answer is given away, but the rule is broken. The CSRS "ED diagnosis" part also states the cardiac-versus-vasovagal judgement for the player.
- **Fix:** On a regular attending shift, label the ECG part from the attending's own signature, or hide it until the ECG is signed, as is done for the troponin. Word the CSRS diagnosis part as the case's history ("no warning, sitting down").
- **Effort:** S.

### R6.15-06 · Low · The written rhythm can disagree with the drawn rate
- **Where:** engine.js:3668 `ecgText`. The DKA reading "Sinus tachycardia, T waves normal" and the old-infarct reading "Sinus tach, old Q waves" match none of the rate-rewrite patterns when HR is 100 or more. The DKA reading is never rewritten.
- **What is wrong:** A DKA patient whose rate falls to 88 after fluids gets a tracing drawn at 88 (`ecgHr`) whose reading says "Sinus tachycardia". This breaks the comment's own rule: "a rate of 127 is not normal sinus rhythm".
- **Fix:** Add `^Sinus tachycardia, ` (no number) to the rewrite branch.
- **Effort:** XS.

### R6.15-07 · Low · The lesson measures ST against the PR segment, then teaches PR depression
- **Where:** ui.js:2027 (eg1: "compare it with the flat line before the QRS"). eg3 then says that same line is "pushed down" in pericarditis.
- **What is wrong:** The learner is told to use the PR segment as the baseline, then shown a case where the PR segment is the abnormal part. It also understates the V2–V3 thresholds. The 4th Universal Definition gives 2 mm for men 40 and over, 2.5 mm for men under 40 and 1.5 mm for women. The lesson says "2 mm" for everyone. The quiz patient in eg6 is 34, so 2.5 mm would apply to him.
- **Fix:** Use "the flat line between the T wave and the next P wave (TP)". Add one short line on the age and sex thresholds, or say "about 2 mm".
- **Effort:** XS.

### R6.15-08 · Low · "Repeat ECG on Arrival" on a clear prehospital STEMI counts as right
- **Where:** engine.js `ecgStemiScore` (the first STEMI or No STEMI pick decides; Repeat followed by STEMI is "right but late", care −4, no legal risk).
- **What is wrong:** Deferring a clear transmitted anterior STEMI is a real delay. The team stays activated in the game, so there is no clinical cost. But it is graded as a right read, so the learner is told it was fine.
- **Fix:** On a STEMI patient, count Repeat-then-STEMI as a late read: no `ecgRight`, plus a line in the ECG review.
- **Effort:** XS.

### R6.15-09 · Low · The NSAID rule in chest pain is inconsistent
- **Where:** engine.js:445 (`cwp`: NSAIDs are harm until the troponin is back). The pericard case has no such rule.
- **What is wrong:** An EMS "STEMI alert" patient can get ketorolac before any troponin or signature and score clean. Chest-wall pain gets the same drug flagged as harm.
- **Fix:** `addContraIf('pericard', { ibu: p => !tropBack(p), ketor: p => !tropBack(p) })`, with the cwp reason line.
- **Effort:** XS.

### R6.15-10 · Nitpick · The lateral STEMI drawing is really posterolateral
- **What is wrong:** J+60 in V1 is −2.4 mm and in V2 −2.3 mm, with inverted T waves. V4 is +2.2 mm. The reading and ECG_WHY say only "I, aVL, V5–V6". A sharp reader will call it posterolateral.
- **Fix:** Lower the z component of the ST vector, or add "(V4 to V6)" and "ST depression V1–V2" to the reading.
- **Effort:** XS.

### R6.15-11 · Nitpick · LVH has poor R-wave progression
- **What is wrong:** V4 has R 0.38 mV and S 1.39 mV, nearly QS (e11_dissect.png). It can be read as an old anterior infarct. Sokolow-Lyon is still met: V1 S + V5 R = 4.0 mV.
- **Fix:** Rotate `main.d` slightly toward z+ so V4 shows an RS.

### R6.15-12 · Nitpick · Pulmonary embolism: the J point falls inside the S wave
- **What is wrong:** With qEnd 0.09 and the terminal S burst centred at 85 ms, the measured "J" is −3.9 mm in I and +4.3 mm in V1. The real QRS runs to about 110 ms. It looks fine on paper, but any J-point measurement of this tracing is wrong.
- **Fix:** Set `s.qEnd = 0.11` for this pattern.

### R6.15-13 · Nitpick · The CURB-65 guide says "under 90/60"
- **Where:** ui.js:83.
- **What is wrong:** The criterion is SBP under 90 **or** DBP 60 or less.
- **Fix:** "systolic under 90 or diastolic 60 or less".

### R6.15-14 · Nitpick · Acuity of the STEMI cases
- **What is wrong:** Anterior and inferior STEMI are ESI 1 with stable vitals. By ESI v4, ESI 1 needs an immediate life-saving intervention, so most STEMIs are ESI 2 (as `stemilat` is). This is defensible as house policy. Say so in the lesson, or make them 2.

### R6.15-15 · Nitpick · Pericarditis at 100.2 °F goes home
- **What is wrong:** 100.2 °F is 37.9 °C, just under the ESC high-risk threshold of 38 °C. It is correct, but a learner will not know the cut-off. Add it to the pearl ("fever over 38 °C, an effusion, or no response to an NSAID: admit").

## Checked and correct
- **Anterior STEMI:** V1–V4 elevated, J point 2.0 to 4.4 mm. Reciprocal depression of about 1 mm in II, III and aVF. Hyperacute T waves.
- **Inferior STEMI:** III (2.6 mm) is above II (2.0 mm). aVL is −1.6 mm and I is −0.6 mm. No anterior elevation.
- **Lateral STEMI:** I, aVL, V5 and V6 are each 1.6 mm or more at the J point. III is −2.1 mm.
- **NSTEMI:** V4–V6 down 1.2 to 1.6 mm, aVR +0.2 mm, no criteria-level elevation.
- **LBBB:** QS in V1–V3. Notched R in I, aVL and V6. Discordant ST with ST/S under 0.25, so Smith-Sgarbossa is negative.
- **RBBB:** R′ in V1 with a discordant T. Wide S in I and V6.
- **LVH:** marked half standard, Sokolow-Lyon 4.0 mV, lateral strain.
- **Hyperkalemia:** T in V4 is 17.7 mm with R 14 mm, flat P waves, QRS 130 ms.
- **TCA:** terminal R in aVR of 9.9 mm with R/S about 0.94, QRS 140 ms, S in I.
- **CHB:** atrial rate 82, wide escape at 38.
- **A-fib:** irregular, with f waves inverted in aVR.
- **QTc** 0.38 to 0.43 throughout.
- **Text:** ECG_WHY lines match the tracings.
- **Scores:** HEART, ABCD2 and CSRS points and bands are right.
- **Tests:** rules16 (63 ok) and rules17 (39 ok) pass.
- **Leaks:** dxWhy and ECG_WHY appear only in the end-of-shift review. No other diagnosis leak found besides R6.15-01 and R6.15-05.

## Summary of counts
| Severity | Count |
|---|---|
| Critical | 0 |
| High | 1 (R6.15-01) |
| Medium | 3 (R6.15-02, 03, 04) |
| Low | 5 (R6.15-05 to 09) |
| Nitpick | 6 (R6.15-10 to 15) |
