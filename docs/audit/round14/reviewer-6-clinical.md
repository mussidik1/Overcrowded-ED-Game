# Round 14, Reviewer 6: clinical accuracy (v0.34.0)

Reviewer: board-certified emergency physician and ECG educator, hostile brief.
Scope: `git diff 1ae8ab0 2b4a2fc` (the ECG tracings, the attending's signature flow, rules16.js, ecg_test.py). I worked on an untouched copy of 2b4a2fc at `/tmp/claude-0/-home-user/286dd7cf-48a1-5847-834d-1aabfe7b01a4/scratchpad/round14/r6/`. Nothing in the repo was edited.
Method:
- I rendered every reading in the game to PNG through `OCUI.ecgSVG` in Chromium (`png/*.png`, plus zoomed crops `png/z_*`) and read each one as I would a real 12-lead.
- I measured every tracing with `ecgTrace(read, seed, 10, 0.001–0.002)`: `m.js`, `q2.js` (QRS width from the QRS parts alone), `j.js` (ST level at J, J+40 and J+80).
- I played 120 attending shifts in Node (`s1.js` to `s4.js`) and drove the built game on a 390 px phone (`p1.py`, `p2.py`).

## 1. Verdict

The drawing engine is good. Most tracings would pass an ECG educator's glance:
- the anterior STEMI, with inferior reciprocal changes;
- a left bundle branch block (LBBB) that doesn't meet Sgarbossa;
- right bundle branch block (RBBB) with rSR′;
- left ventricular hypertrophy (LVH) with strain;
- tented T waves of hyperkalemia;
- complete heart block with real AV dissociation;
- A-fib with a fibrillating baseline;
- a terminal R in aVR for the tricyclic.

The feature this is all built for, "read the tracing and sign it", does not test reading.

**The game gives away the answer.** Every STEMI in the game arrives as an EMS "STEMI alert". The patient card shows a **STEMI** tag, "Working: STEMI alert" and a Door-to-balloon goal, right above the tracing that "Requires Physician Signature". No patient without an alert is ever a STEMI:
- In 120 shifts there were 2,235 ECGs: 178 were STEMI, all on alert patients, and 0 STEMIs came without an alert.
- A student who never looks at a tracing scores 100% by signing STEMI when the tag says STEMI.

On top of that:
- There is one STEMI picture: always anterior, always the same shape, always drawn at 75/min whatever the monitor says.
- The full-screen viewer cannot show leads I, II and III.
- The NSTEMI tracing shows more than its reading says: diffuse ST depression, deepest in V4, with ST elevation in aVR. An expert would be marked down for a cath lab call.
- "Repeat ECG on Arrival" never repeats anything.
- None of it is taught in Orientation or the Lessons.

Fix findings 01 to 04 before `main`.

## 2. Score

**4 / 10.** The tracings themselves deserve a 7. The signature mechanic, as built, teaches pattern-matching on a label, not ECG reading.

## 3. Per-reading clinical read (from the tracing alone)

Measurements are at seed "seedA"; ST is measured at the J point against the PR segment. "Rate drawn" is the rate on the tracing.

| Case | Reading text | What I read from the tracing | Agree? | No STEMI defensible? |
|---|---|---|---|---|
| normal (`cwp`, `syncope`, `tia`, `apapod`) | Normal sinus rhythm | Sinus 75; PR about 150; QRS about 85 to 90; axis about +43°; normal R progression (transition V3 to V4); upright T waves. QTc about 456 to 465 ms by Bazett (borderline long for a man; see 10). | Yes | Yes |
| `stemi` | ST elevation V1–V4 | ST elevation at J: V1 2.0, V2 4.2, V3 4.5, V4 4.0, V5 1.9 mm. Hyperacute T waves. Reciprocal ST depression in II, III and aVF of 0.8 to 1.0 mm. Proximal LAD pattern. **Rate drawn 75; monitor 98 to 101.** | Yes | It is the STEMI |
| `nstemi` | ST depression V4–V6 | Horizontal ST depression at J: V3 −1.9, **V4 −2.7**, V5 −2.2, V6 −1.6, I −1.2, II −1.1, aVL −0.7; **ST elevation in aVR +1.1 mm**, V1 +0.3. That is depression in 7 leads with elevation in aVR, deepest at V4. | **No**: the tracing shows more than the text | Arguable (see 04) |
| `cpmod` | Nonspecific ST changes | Flat T waves; ST depression of 0.4 to 0.9 mm in I, II and V3 to V6; aVR +0.4. | Yes (V4 −0.9 mm is close to the 0.5 to 1 mm ischemia threshold) | Yes |
| `synchigh` | New bundle branch block | LBBB: QRS about 137 to 145 ms, notched R in I, aVL, V5 and V6, QS in V1 to V3, ST and T opposite to the QRS everywhere. Sgarbossa negative: V2 ST elevation at J 0.9 mm against an S wave of 22.6 mm (ratio 0.04); no ST change in the same direction as the QRS. V4 is an odd tiny complex (R 1.5, S 2.4 mm). **Rate drawn 75; monitor up to 129.** | Yes | Yes (2013 ACCF/AHA: a new LBBB alone is not a STEMI equivalent) |
| `dissect` | Sinus rhythm, left ventricular hypertrophy | LVH: Sokolow-Lyon 49 mm (S in V1 32 + R in V5 17), Cornell 37 mm. Strain: lateral ST depression of 1 mm with inverted T waves. Expected ST elevation in V1 and V2 opposite the QRS (0.4 to 1.3 mm). aVR +0.8 mm. **Rate drawn 75; monitor up to 126.** The deep S waves overlap the rows below and hide V3 and the rhythm strip. | Yes | Yes (and the cath lab must not be activated) |
| `hyperk` | Peaked T waves, QRS 130 ms, rate 52 | Narrow-based peaked T waves (V4 T 17.7 mm against R 14 mm), small P waves, QRS about 140 ms, rate 52. A long flat ST segment before the T looks more like hypocalcemia. | Yes | Yes |
| `tcaod` | Sinus tachycardia 128, QRS 140 ms, tall R wave in aVR | Terminal R in aVR 9.4 mm, deep S in I and II, rSr′ in V1, QTc about 510 ms. **The QRS from its parts measures about 120 to 130 ms; in the limb leads it looks about 100 to 110 ms**, not 140. | Mostly | Yes |
| `chb` | P waves march through…; rate 38 | Atria at 82, ventricles at 38, AV dissociation clear on the rhythm strip, escape QRS about 125 ms with a normal shape. | Yes | Yes |
| `afib`, `mesisch` | Irregularly irregular, no P waves | Irregular RR (260 to 550 ms), f waves up to about 2 mm in V1, no P waves. | Yes | Yes |
| `pe` | Sinus tachycardia 118, S wave in I, T inversion in III | S in I −4.4 mm, small q in III, T in III −1.1 mm, tachycardia. No T inversion in V1 to V3. | Yes (subtle) | Yes |
| `mpe` | Sinus tachycardia 132, new RBBB | rSR′ in V1 and V2 (QRS about 135 ms), wide S in I and V6, small inverted T waves in V1 and V2. | Yes | Yes |
| `chf` | Sinus tach, old Q waves | QS with an inverted T in III, qr in aVF, QS-like V1 and V2 (R 0.8 and 2.4 mm), no ST elevation. **Rate drawn 112, fixed** (monitor up to 125). | Yes | Yes |
| `dka` | Sinus tachycardia, T waves normal | Sinus about 112, normal. **Rate fixed.** | Yes | Yes |

The answer key (only case `stemi` is a STEMI) holds case by case under current STEMI criteria, with the NSTEMI caveat in 04. The problem is not the key. It is that the key matches a visible label exactly (01, 02).

## 4. Findings (worst first)

### R6.14-01 Critical: the STEMI answer is on the card above the tracing, and only alert patients are ever STEMIs
- **Location:**
  - `src/engine.js:709`: `stemi` has `src: 'a'` (alert only).
  - `src/engine.js:626`: `ALERTS.stemi` has goals `['ecg10', 'd2b90']`, `auto: true`, team "Cath lab activated".
  - `src/ui.js:86` (`alertTag`), `:641` (the room tag), `:976` (`['Working', 'STEMI alert']`), and the goals row (Door to balloon).
  - `src/engine.js:3654`: `ecgStemi = p.ck === 'stemi'`.
- **Claim:**
  - The signature is meant to test reading the tracing with no written reading.
  - On the attending's regular shift the inbound patient's sheet reads "Thi H., 50F 1 **STEMI** … WORKING **STEMI alert**", then the ECG with "Requires Physician Signature", then STEMI / No STEMI / Repeat (`p1.py` output).
  - Across 120 attending shifts (easy, med and hard, seeds 1 to 40) there were 2,235 ECGs. All 178 STEMI ECGs were on alert patients. No patient without an alert was ever a STEMI (`s4.js`: `stemiNoAlert: 0`).
  - The read is therefore a lookup: STEMI if and only if the tag says STEMI.
  - The cath lab is also already "activated" by the alert (`auto: true`), so the attending's STEMI signature changes nothing for a true STEMI.
  - This breaks the Phase 6 rule (no answer giveaways on regular shifts) and the v0.34 claim in CLAUDE.md ("Never show the written reading").
- **Reproduce:** `node s4.js`, and `python3 p1.py` (prints the sheet text) in the scratch folder.
- **Fix:**
  - On the attending's regular shift, rename the prehospital alert to a neutral "Chest pain, 12-lead sent" until the attending signs.
  - Make the cath lab activation and the d2b goal follow the attending's STEMI signature, not the alert.
  - Make some EMS "STEMI alerts" mimics (LBBB, LVH, early repolarization, pericarditis, hyperkalemia): EMS false-positive activations run roughly 15 to 35% in the literature.
  - Let a share of STEMIs walk in and be caught on the triage ECG (see 02).
  - Add a test that on an attending shift with an unsigned ECG, the card shows no "STEMI" text outside the signature buttons.
- **Effort:** M.

### R6.14-02 High: one STEMI picture, and the triage ECG is never positive
- **Location:**
  - `ecgSpec` has a single `ST elevation V1–V4` pattern.
  - `CASES` has only one STEMI case, alert-only.
  - The `ecg10` walk-in chest pain cases (`cwp`, `cpmod`, `nstemi`) are always No STEMI.
- **Claim:**
  - Every STEMI is the same proximal-LAD tracing; the seed changes only beat jitter.
  - No inferior STEMI (the one most often missed, with the RV and nitroglycerin teaching point), no lateral, no posterior (ST depression V1 to V3 with tall R), no de Winter, no Wellens.
  - The workflow that matters most clinically is the triage ECG on a walk-in shown to the doctor within 10 minutes. It has a true-positive rate of zero in this game: 1,368 ED ECGs and every one on a walk-in was No STEMI.
  - A learner learns "STEMI = this one picture, and it comes by ambulance with a label".
- **Fix:**
  - Add reading variants (inferior with reciprocal changes in aVL; lateral; posterior as a STEMI equivalent per the 4th Universal Definition of MI and the 2022 ACC pathway) to the `stemi` case, or as separate cases with lessons.
  - Give `stemi` a walk-in source.
  - Per `docs/em-model/PLAN.md`, each with a lesson.
- **Effort:** M to L.

### R6.14-03 High: the full-screen ECG cannot show leads I, II and III
- **Location:** `src/style.css`: `#viewer.vw-ecg .vw-img { overflow: auto; place-items: start center; }` with `svg.ecg.big { width: max(100%, 1100px) }`.
- **Claim:**
  - On a 390 px phone the SVG sits at `left: −355 px` with `scrollLeft = 0`, and `scrollWidth` is 745 against an SVG 1,100 px wide (`p2.py`).
  - Centering a grid item that overflows pushes it into the area you can't scroll to.
  - The first column (I, II, III: the inferior reciprocal changes, S1Q3T3, the lateral strain in I, the S in I for RBBB and the tricyclic) and the first third of the rhythm strip are unreachable in the only view where 1 mm is visible.
  - The thumbnail (about 1.4 px per mm) is too small to measure ST.
  - The test `ecg_test.py` only checks that the viewer opens.
- **Fix:** `place-items: start start` (or `justify-content: safe center`). Add a Playwright check that `scrollLeft = 0` shows the "I" label inside the viewport.
- **Effort:** S.

### R6.14-04 Medium (High for EM-trained players): the NSTEMI tracing shows more than its reading, and an expert's cath call is marked wrong
- **Location:** `ecgSpec`, `/ST depression V4–V6/` → `ST = { a: 0.17, d: [-0.8, -0.3, -0.35] }`.
- **Claim:**
  - The drawn tracing has 1 mm or more of horizontal ST depression in I, II, V3, V4, V5 and V6 (V4 −2.7 mm, the deepest), aVL −0.7, and **ST elevation in aVR of +1.1 mm** (`j.js`).
  - ST depression in many leads with ST elevation in aVR is the left main or three-vessel pattern.
  - ST depression deepest in V1 to V4 is the posterior OMI STEMI equivalent.
  - The reading says only "V4–V6". A trained reader who activates the cath lab gets "Cardiology read: no STEMI. The cath lab stands down", −8 Clinical and +2 Legal.
  - No STEMI is still defensible by STEMI criteria, but the picture invites the "wrong" answer and the debrief never says why.
- **Fix:**
  - Draw what the text says: lateral depression deepest in V5 and V6, little in V3, none in II, aVR under 0.5 mm.
  - Or keep the aVR pattern, word the reading to match, and accept STEMI as "not wrong".
  - Add a rules16 check: no lead outside V4 to V6 (plus I and aVL) shows 1 mm or more of depression, and aVR stays under 1 mm.
- **Effort:** S.

### R6.14-05 Medium: the drawn rate ignores the monitor for most abnormal readings
- **Location:** `ecgText` (`src/engine.js:3640`) updates only `Normal sinus…`, `rate N` and `Sinus tachycardia N`; `ecgSpec` defaults to 75.
- **Claim:**
  - Measured over 24 hard shifts (`s3.js`):

    | Case | Monitor HR | Drawn rate |
    |---|---|---|
    | `stemi` | 101 | 75 |
    | `synchigh` (LBBB) | 129 | 75 |
    | `dissect` | 126 | 75, drawn as "Sinus rhythm" |
    | `chf` | 125 | 112 (fixed) |

  - `nstemi`, `cpmod` and `dka` are fixed too.
  - Rate is the first thing a reader counts. HR 99 printed directly above a tracing at 75 destroys credibility for the physicians and nurses the game wants to convince.
- **Fix:** Always put the current heart rate in the drawn pattern: pass `hr` into `ecgSpec` separately from the reading text, and have `ecgText` write a rhythm prefix (sinus, sinus tachycardia or sinus bradycardia) for every sinus reading.
- **Effort:** S.

### R6.14-06 Medium: "Repeat ECG on Arrival" repeats nothing, and is scored like a missed STEMI
- **Location:** `ecgSign`: `if (pick === 'repeat' && !p.wk.includes('ecg')) …`, and `ecgQueue` for EMS, which runs only when `c.wk` includes `'ecg'`.
- **Claim:**
  - An ambulance ECG is only queued when the case's workup has an ECG. At signing time `awaitOrders` hasn't run, so `p.wk` still contains `'ecg'`.
  - The repeat branch is dead code: in `s2.js`, every one of 160 Repeat signatures had `wk` containing `ecg`.
  - Whether a repeat happens depends on `ecg10` or another doctor ordering one; for the attending's own patient, on the attending ordering it.
  - Scoring: Repeat on a true STEMI earns −20, Legal +10 and a must-not-miss M&M entry, the same as never recognizing it, even though the ED ECG is done minutes later and can be signed STEMI.
  - Clinically this is a delay to activation (Mission: Lifeline prefers field activation), not a miss.
- **Fix:**
  - Schedule the repeat on arrival unconditionally, as its own ECG entry.
  - Score Repeat on a STEMI as a delay: Clinical points by the minutes lost to the ED read, no M&M unless the ED ECG is also missed.
- **Effort:** S.

### R6.14-07 Medium: a graded new skill that Orientation and the Lessons never teach, and no debrief of why
- **Location:**
  - The diff adds only glossary entries and a How-to-play line.
  - The Heart attack lesson (`src/ui.js:2017`) says "The paramedics' ECG shows a STEMI": it tells, never shows.
  - `ecgOn()` is false in `train`, so the signature is never practised.
  - `ecgLogHTML` lists only the reading text for wrong calls.
- **Claim:**
  - CLAUDE.md: "Teach in Orientation and the Lessons. Don't make the regular levels easier."
  - A regular shift now grades 12-lead interpretation (−20, Legal +10 per miss) that nothing in the game teaches: where the J point is, the thresholds, contiguous leads, reciprocal changes, mimics (LBBB and Sgarbossa, LVH, hyperkalemia, RBBB).
  - The debrief for a false activation on an LBBB says only "The reading: New bundle branch block", with nothing on why it isn't a STEMI.
- **Fix:** Add an "ECG: is it a STEMI?" lesson that walks through the drawn STEMI, NSTEMI, LBBB and LVH tracings with arrows or callouts, ending with three practice signatures. Add one sentence of "why" per wrong read in `ecgLogHTML`.
- **Effort:** M.

### R6.14-08 Medium: the glossary's STEMI definition is incomplete and will mislead a lay learner
- **Location:** `src/ui.js:1510`: "On the ECG: ST elevation in two leads next to each other."
- **Claim:**
  - "Contiguous" is anatomical (II, III and aVF; V1 to V4; I, aVL, V5 and V6), not the position on the printout.
  - On the standard layout, I sits beside aVR, and III beside aVF and V3. A literal reader would group I with aVR.
  - The definition is missing the threshold (1 mm or more at the J point in 2 contiguous leads; in V2 and V3, 2 mm or more for men 40 and over, 2.5 mm for men under 40, 1.5 mm for women), that the elevation is *new*, and the exceptions (LBBB, LVH, paced rhythm).
  - A sibling entry, "12-lead ECG", is correct (0.04 s and 0.1 mV per small box).
- **Fix:** "New ST elevation, measured where the QRS ends (the J point), of at least 1 small box (1 mm) in two leads that look at the same wall of the heart (for example II, III and aVF), and 2 boxes in V2 and V3. A bundle branch block or a thick heart muscle can raise the ST without a heart attack."
- **Effort:** S.

### R6.14-09 Low: stated QRS widths and the drawn widths disagree
- **Location:** `ecgSpec` uses `wide` scaling, so Gaussian tails are invisible on paper.
- **Claim:**
  - "QRS 140 ms" (`tcaod`) measures about 120 to 130 ms from the QRS parts (`q2.js`) and looks about 100 to 110 ms in the limb leads (`z_tcaod_0.png`).
  - "QRS 130 ms" (`hyperk`) draws about 140 ms.
  - Sodium-channel blockade is taught on a QRS over 100 ms, so it still reads wide, but a learner who measures will disagree with the reading shown at the end.
  - The heart-block escape QRS (about 125 ms) has a normal shape: a junctional look at a ventricular rate, though the comment calls it "a ventricular escape".
- **Fix:** Widen the terminal component and give the QRS slurring for the tricyclic; give the heart-block escape a bundle-branch shape.
- **Effort:** S.

### R6.14-10 Low: the "normal" tracing's QT is borderline long, and hyperkalemia has a hypocalcemia-like ST
- **Location:** `ecgTrace`: `qt = min(0.46, 0.40·√RR)`, then the T wave ends about 50 ms later.
- **Claim:**
  - Every normal ECG measures QT about 410 to 416 ms at 75/min, a Bazett QTc of about 456 to 465 ms: borderline prolonged for a man, on the tracing used to teach "normal".
  - In hyperkalemia the narrow T wave sits about 250 ms after a flat ST segment. Peaked T waves usually rise straight from the J point. A long flat ST is the hypocalcemia sign (true to life in renal failure, but confusing as the hyperkalemia example).
- **Fix:** QT about 0.38·√RR; for "Peaked T waves", move the T wave earlier (`tc` about qEnd + 0.12) and widen its base.
- **Effort:** S.

### R6.14-11 Low: a "Sinus tachycardia N" reading keeps the word tachycardia below 100
- **Location:** `ecgText`: `/^Sinus tachycardia \d+/` is replaced with the current heart rate whatever its value (behaviour carried over from older code, now also drawn).
- **Claim:** After a pulmonary embolism or tricyclic patient settles, the charge nurse's view and the attending's end-of-shift log can read "Sinus tachycardia 88". The tracing is drawn at 88.
- **Fix:** Use the same sinus / tachycardia / bradycardia choice as the first branch.
- **Effort:** S.

### R6.14-12 Low: the LVH tracing is unreadable where it matters, and its strain looks like diffuse ischemia
- **Location:** The LVH pattern in `ecgSpec` (S in V2 about 44 mm).
- **Claim:**
  - The S waves in V1 to V3 run over V2, V3 and the lead II rhythm strip (`png/dissect.png`).
  - Real machines offer half standard (5 mm/mV) with a marked calibration pulse.
  - Strain plus aVR +0.8 mm plus ST depression in I and II looks like subendocardial ischemia in a patient with tearing pain.
- **Fix:** Draw high-voltage tracings at half standard with a 5 mm calibration pulse. Keep aVR under 0.5 mm.
- **Effort:** S.

### R6.14-13 Low: cath lab logic around the signature is thin
- **Location:** `ecgSign`, `ecgTick`, `ALERTS.stemi.auto`.
- **Claim:**
  - A STEMI signature on a true STEMI only adds a second "Cath lab activated" note; the alert already activated it.
  - A "No STEMI" signature on a STEMI alert doesn't stand the team down.
  - STEMI while the cath lab is down still says "activated".
  - A false activation on an aortic dissection costs the same −8 / +2 as on a normal ECG, though in real life anticoagulation and the cath lab are dangerous for a dissection.
- **Fix:** Tie activation and stand-down to the signature (with 01). Make a STEMI call on a dissection a harm event with its own reason.
- **Effort:** S to M.

### R6.14-14 Low: one attending must sign every ECG in the department
- **Location:** The `ecg` tag is in `MD_TAGS` and not in `PT_TAGS`, so it counts for all patients.
- **Claim:**
  - With other ED physicians on, any of them would over-read a triage ECG in real life.
  - Here each unsigned No-STEMI ECG costs −4, and an unsigned STEMI −20 with Legal, even while the player is running a code.
  - Defensible as a training device, but say so in Help.
- **Fix:** One line in the How to play text.
- **Effort:** S.

### R6.14-15 Nitpick
- The calibration pulse is 4 mm wide (`h4`), 0.16 s; the standard pulse is 5 mm (0.2 s).
- The A-fib f waves are added with the same sign to II and aVR. Atrial activity should flip polarity in aVR.
- In the LBBB tracing, V4 is a tiny, almost flat complex between a deep QS in V3 and an R in V5.
- Every patient draws the same shape whatever their age or sex: an 85-year-old woman and a 25-year-old man have identical voltages and axis.
- "Sent ahead" with "Repeat ECG on Arrival" is offered for an EMS patient who is already at the bay (`spawnEms` queues it with `loc: 'wall'`).
- Signed "No STEMI" on the EMS ECG and then STEMI on the ED ECG minutes later still logs the full must-not-miss (see 06).

## 5. Workflow realism (summary)

- **Who signs, and the 10-minute target:** physician review within 10 minutes of the ECG is consistent with AHA/ACC practice. The −2 for a sign after 10 minutes, which cancels the +2, is sensible.
- **Prehospital transmission with STEMI / No STEMI / Repeat:** a realistic menu. Repeat does nothing (06), and the alert makes the decision before the doctor does (01).
- **False activation:** a stand-down by cardiology after 20 minutes is realistic. Scoring a false activation more lightly than a miss (−8 against −20) is the right incentive. The dissection case needs harm-level treatment (13).
- **Written reading hidden on regular shifts:** verified hidden in the path row, the diagnosis evidence list, the alert result note and the viewer caption. The remaining giveaways are the alert tag, "Working: STEMI alert" and the Door-to-balloon goal (01). No licensed clinician has reviewed any of the new content (CLAUDE.md still says so).

## 6. Scratch files

All are in `/tmp/claude-0/-home-user/286dd7cf-48a1-5847-834d-1aabfe7b01a4/scratchpad/round14/r6/`:
- `render.py` and `png/*.png`: every reading rendered, plus zoomed crops `png/z_*`.
- `m.js`, `q2.js`, `j.js`: measurements.
- `s1.js` to `s4.js`: shift simulations.
- `p1.py`, `p2.py`: the phone checks, with `png/md_viewer.png`.
