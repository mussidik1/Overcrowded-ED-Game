# Round 15, Reviewer 5: player experience and game design (v0.33.0 .. v0.36.0, commit 79b6da4)

## 1. Verdict

**Do not ship as is.** The fixes from round 14 that I checked did land. The ECG no longer hides a code, Next lists every ECG, the viewer starts at lead I, there is a lesson, a STEMI patient is scored once, and Repeat-then-STEMI counts as late. Three problems remain:

- **The averaged grade makes the new ECG mechanic optional.** Never signing an ECG keeps 3 stars. So does signing "No STEMI" on every ECG and missing 3 to 4 STEMIs a shift, and so does ordering every scan on every patient.
- **The STEMI answer still leaks.** You no longer need the alert tag: the complaint text and the ESI chip give it away.
- **The one STEMI mimic has no stakes.** The pericarditis "STEMI alert" never activates anything, so standing it down does nothing.

The fixes for the third problem, and for the ESI part of the second, are small.

## 2. Score: 5/10

## How I tested

- I worked on the frozen copy (`r15/src`, v0.36.0). The build is byte-identical to the committed `index.html`. Scripts are in `/tmp/claude-0/-home-user/286dd7cf-48a1-5847-834d-1aabfe7b01a4/scratchpad/r15/r5/`, screenshots in `r15/r5/shots/`.
- **Node, about 430 simulated shifts:**
  - `sim.js`: attending bot `mdPlay` at accuracy 1.0, 0.85, 0.7 and 0.5 on all four levels; ECG strategies (perfect, read the complaint, read the alert tag, always No STEMI, always STEMI, never sign).
  - `sim2.js` / `cap2.js`: stop seeing patients after 18, 24, 30 or 36 (with and without taking handed patients).
  - `rushvar.js`: Rush on 20 seeds against full shifts, for rank points per minute.
  - `rn.js`: charge nurse bot, half-speed bot, 20-minute-then-idle, and idle.
  - `shot.js`: shotgun orders and no treatment. `home.js`: send everyone home, and no diagnosis calls.
  - `mix.js` / `esi.js`: case mix and ESI by level. `peri.js`: what a pericarditis alert does. `lit.js`: where the legal risk comes from.
- **Playwright (Chromium, 390x844):**
  - `play.py`: a whole Manic Monday attending shift and its summary.
  - `play2.py`: patient cards for a pericarditis alert, a walk-in lateral STEMI and an anterior STEMI alert.

### Attending grading by bot accuracy (4 seeds each; stars per seed)

| Level | acc 1.0 | acc 0.85 | acc 0.7 | acc 0.5 |
|---|---|---|---|---|
| Quiet Tuesday | 3333 | 3232 (L 82) | 2122 (L 55) | 0200, 2 fired |
| Manic Monday | 3333 | 3333 (L 80) | 0122, 1 fired | 0000, 3 fired |
| Full Moon | 3333 | 2223 (L 64) | 1020, 2 fired | 0000, 4 fired |
| Rush | 3333 | 2133 | 3322 | 1122, 0 fired |

- Diagnoses tracks accuracy almost linearly (100, 85, 70, 45).
- Clinical barely moves (98 down to 76 to 87).
- Legal does most of the sorting.
- Stars-of-the-average is monotonic, as claimed.

## 3. Findings (worst first)

**R5.15-01 · High · The averaged grade gives 3 stars to an attending who ignores ECGs, misses STEMIs or orders every scan**
- **Where:** `baseStars` and `avgScore` (engine.js:876, 896), `scoreStars` (897).
- **What:** One part can collapse while the other three carry the mean over 85. Measured at acc 0.95, 3 seeds per level:

  | Strategy | Quiet Tue | Manic Mon | Full Moon | Cost |
  |---|---|---|---|---|
  | Perfect signing | 333 (avg 96) | 333 (95) | 333 (95) | |
  | **Never sign an ECG** | **333** (94) | **333** (92) | **333** (90) | 19, 30, 35 unsigned ECGs |
  | **Always "No STEMI"** | **333** | 233 | **333** | 2.7 (MM) and 3.7 (FMF) STEMIs missed per shift |
  | Always "STEMI" | **333** | 322 | 222 | 18 to 35 false cath activations |
  | **Shotgun:** every test, CT, US and MRI on every patient (`shot.js`, MM, acc 1) | | 333 | | Clinical 54 to 58, the others 100 |

  - A working attending would not accept 3 stars for missing four STEMIs in a shift, or for an MRI on every sprained ankle.
  - It also tells the player that the v0.34 to v0.36 headline mechanic is optional: never signing costs 2 to 5 points of average.
- **Fix:** keep stars-of-the-average, then add caps:
  - A shift with a missed or unsigned STEMI, or any must-not-miss miss, tops out at 2 stars.
  - The stars can't exceed the worst part's stars plus 1.
  - Show the cap the same way the patients-seen cap is shown.
- **Effort:** S. Golden and rules17 updates follow.

**R5.15-02 · High · The STEMI read still leaks: through the complaint, and through the ESI chip on the alert card**
- **Where:** case data, engine.js:728, 5206, 5212, 5218. `esiChip` (ui.js:78). The en-route card text.
- **What:**
  - Every STEMI case has its own complaint: "Crushing chest pain", "Chest pressure and nausea", "Chest pain since this morning". The mimic has "Sharp chest pain, worse lying down".
  - Signing by complaint alone (`S=cc`) matched the perfect strategy exactly in 9 of 9 shifts: same ECG count right, same stars, zero misses.
  - The alert card shows the answer outright. A true STEMI alert is ESI 1 ("…49M **1** STEMI… getting a **resus bay** ready"). Pericarditis is ESI 2 ("Linda B., **24F 2** STEMI… getting **a room** ready"), with Temp 100.2.
  - So "STEMI tag with a 1 chip" separates them with no tracing (`play2.py` card dumps; `shots/card_pericard.png`, `card_stemi.png`).
  - The round 14 fix was "read the tracing, not the label". The label moved from the alert tag to the complaint and the chip.
- **Fix:**
  - Draw chest-pain complaints from a shared pool across stemi, stemiinf, stemilat, pericard, nstemi, cwp and cpmod (for example "Chest pain", "Chest pressure", "Chest pain and sweating").
  - Give the pericarditis alert ESI 1 and a resus bay at the door. EMS called it a STEMI, so that is what triage does.
  - Widen the pericarditis ages (18 to 50 never overlaps a 49-year-old STEMI well).
  - R6 should rule on the history wording.
- **Effort:** S (ESI and room). M (complaint pool: golden and lesson text).

**R5.15-03 · High · The false STEMI alert doesn't activate anything, so the mimic has no stakes**
- **Where:** the `pericard` case has no `con` (engine.js:5218). `autoConsult` returns when `!p.con`. `boxNotify` (4140) prints `ALERTS.stemi.team`. The stand-down is in `ecgSign` (3701).
- **What:**
  - When the pericarditis alert arrives, its consult is `{"st":"none"}` and its goals are only `ecg10` (`peri.js`, seeds 4005, 4006, 4009).
  - The Box still reads "Report taken: STEMI … **Cath lab activated.**" Nothing is activated.
  - Signing No STEMI never triggers "You stood the cath lab down".
  - Never signing costs 4 Clinical points per ECG, and the patient goes home on time.
  - rules16.js:108 hides this. It injects `consult = { st:'req', spec:'cards', auto:true }` by hand, which the game never does.
- **Fix:** give pericard `con: 'cards'` (a cath-team consult that resolves to "no STEMI, home"), so an EMS activation really brings cardiology in. Then:
  - No STEMI stands the team down and confirms it.
  - An unsigned false alert lets the team arrive and counts as a false activation.
  - Add a rule test that plays a pericarditis alert through `spawnAlert`.
- **Effort:** S.

**R5.15-04 · Medium · The mimic is too rare, and the STEMI shape is tied to how the patient arrives**
- **Where:** `addCase` scales weight ×0.4 (engine.js:5014): stemi 3, stemiinf 1.0, pericard 0.6.
- **What:**
  - Pericarditis is 13% of EMS STEMI alerts: 0.0, 0.2 and 0.3 per shift on Quiet Tuesday, Manic Monday and Full Moon. There were none in 6 Quiet Tuesdays (`mix.js`).
  - "STEMI tag means STEMI" scores the same stars as perfect on every level (`S=tag`). Its only misses are the walk-in lateral STEMIs (0.3 a shift).
  - Inferior STEMI comes up a quarter as often as anterior. In real life they are about equally common.
  - Anterior and inferior always come by alert; lateral always walks in. The way the patient arrives tells you the shape.
- **Fix:**
  - Raise the inferior and pericarditis weights.
  - Add one or two more false-alert mimics from readings that already exist (LVH strain, old LBBB).
  - Let some anterior or inferior STEMIs walk in.
- **Effort:** S (weights). M (cases).

**R5.15-05 · Medium · The Rush is the rank farm for weaker attendings**
- **Where:** `RANK_PTS` (ui.js:3415). The README claim: "a minute of play earns the same in the Rush as on Manic Monday".
- **What:** That holds only for strong players. Rank points per 100 game minutes (`rushvar.js`: Rush 20 seeds, full shifts 6 seeds):

  | Accuracy | Rush | Quiet Tue | Manic Mon | Full Moon |
  |---|---|---|---|---|
  | 0.85 | 2.12 | 1.11 | 2.08 | 2.71 |
  | 0.70 | **1.79** | 0.69 | 0.56 | 0.83 |
  | 0.60 | **1.50** | 0.42 | 0.42 | 0.00 |

  - The Rush fired nobody in 60 shifts. Full shifts fired 3 of 6 attendings at 0.7 accuracy on Manic Monday and Full Moon, and 6 of 6 at 0.6 on Full Moon.
  - Two hours is too short for legal risk to build, and the patients-seen cap is 5.
  - The charge nurse side is balanced (bot: about 0.45 points a minute on the Rush, Manic Monday and Full Moon), because of the pace cap.
- **Fix:**
  - Give the attending's Rush its own cap, like the charge nurse's pace cap: for example, Legal and Diagnoses graded with a prior, or the Rush's rank points halved for the attending.
  - Or drop the "same per minute" claim.
- **Effort:** S.

**R5.15-06 · Medium · Legal = 100 − peak builds with patient volume, so the same skill fires you on a normal day**
- **Where:** `mdScores` and `litPeak` (engine.js:870 to 874), `litAdd`.
- **What:**
  - Each mistake adds a fixed amount, and a full shift has 45 to 50 patients on the attending's list. A 70%-accurate attending is fired on half of Manic Mondays ("a normal busy day") and keeps 2 stars on the Rush.
  - Legal is the lowest part in almost every imperfect run (acc 0.85: L 82 Quiet Tuesday, 80 Manic Monday, 64 Full Moon).
  - Where the risk comes from on Manic Monday, when the attending stops seeing new patients after 18 (`lit.js`):
    - 38 points from handed patients never seen.
    - 17 from "got worse waiting for you".
    - 9 from radio calls.
  - The level, not the player's skill, decides what a star means.
  - This is not a call to make the levels easier (the owner's rule).
- **Fix:** scale each legal event by 30 ÷ max(30, patients on your list), or grade Legal on risk per patient seen. Keep the 75% firing line on the live number.
- **Effort:** S, plus tuning.

**R5.15-07 · Medium · The signature is still busywork (R5.14-09 still open)**
- **What:**
  - 23, 35 and 49 ECGs a shift (Quiet Tuesday, Manic Monday, Full Moon). That is 1.2 to 1.6 a real minute at 1×.
  - About 90% are No STEMI, and most are on other doctors' patients.
  - Together with R5.15-01, the cheapest strategy is to ignore them.
  - The owner wants every ECG signed, so the lever is weight, not volume:
    - An unsigned ECG should cost more than a late one.
    - An unsigned STEMI should hit the stars (see 01).
- **Effort:** S.

**R5.15-08 · Low · Clinical says "your own patients" but counts ECGs on every patient (R5.14-10 still open)**
- **Where:** `PT_TAGS` (engine.js:850) has no `ecg`. `PILL_HELP_MD.pat` (ui.js:3117) and the How to play line (ui.js:1661) still say "your own patients".
- **Fix:** say "your patients and every ECG you sign", or give ECGs their own line.
- **Effort:** S.

**R5.15-09 · Low · The Legal pill's help is stale**
- **Where:** ui.js:3120, `staff: 'Legal: 100 minus your legal risk…'`.
- **What:** The grade is now 100 minus the peak. Orientation (1919) and How to play (1661) say so; the pill doesn't.
- **Fix:** one string.
- **Effort:** S.

**R5.15-10 · Low · "Each mistake counts once" isn't true**
- **Where:** README v0.36 paragraph, and How to play.
- **What:**
  - A wrong diagnosis counts in Diagnoses and in Legal (`scoreDx`: `litAdd` 2 or 5, engine.js:619).
  - A missed STEMI ECG counts in Clinical (−20), Legal (+5) and an M&M entry. The STEMI diagnosis miss then adds Diagnoses, another 5 Legal and another M&M entry.
- **Fix:** reword to "once in its own score, and in Legal".
- **Effort:** S.

**R5.15-11 · Low · An unsigned ECG on a patient who leaves quickly is still charged (R5.14-12 open)**
- **Where:** `ecgScore` (engine.js:3705). The 10-minute grace applies only at the end of the shift.
- **What:** A patient who walks out within minutes of a triage ECG costs 4 points.
- **Fix:** use the same 10-minute grace on `leave()`.
- **Effort:** S.

**R5.15-12 · Low · The attending's Rush stars are noisy**
- **What:**
  - The same 0.85 bot over 20 Rush seeds: 1 star once, 2 stars 7 times, 3 stars 12 times.
  - On 4 seeds, a 0.7 bot beat a 0.85 bot (3322 against 2133).
  - Diagnoses and Radio rest on 3 to 7 calls each, so one call moves a part by 15 to 30 points.
- **Fix:** grade those parts with a small prior (the way `SC_PRIOR` works for Clinical).
- **Effort:** S.

**R5.15-13 · Low · The patients-seen caps only matter on Quiet Tuesday**
- **What:**
  - On Manic Monday and Full Moon, the game's charge nurse hands the attending 32 to 38 and 43 to 47 patients (`cap2.js`, "take only handed patients"). That already clears the 30 cap.
  - Taking only the handed patients scores the same stars as picking up more.
  - On Quiet Tuesday (`MD_LOAD` 0) the attending must pick up 30 on their own initiative.
  - So the easiest level is the only one that tests initiative.
- **Fix:** design note for the owner; no code needed unless he wants the cap to bite.
- **Effort:** none, or S.

**R5.15-14 · Low · Orientation still never shows the signature (R5.14-04, partly fixed)**
- **What:**
  - `ecgOn()` is false in training, so the attending's Orientation never shows the three buttons.
  - Only the optional "ECG: is it a STEMI?" lesson teaches it.
  - A first attending shift opens with up to 35 unexplained "Requires Physician Signature" tracings.
- **Fix:** one Orientation step that signs one ECG.
- **Effort:** S.

**R5.15-15 · Nitpick · The viewer caption names left ventricular hypertrophy**
- **What:** Only the LVH reading is drawn at half standard, and the caption says "5 mm/mV (half standard)" (ui.js:1202). That caption means "No STEMI". It is realistic, but it is another tell.

**R5.15-16 · Nitpick · The lesson's practice ECGs give the answer in the text**
- **What:**
  - eg6 reads "34-year-old, sharp pain after a cold"; eg5 reads "Fainted while sitting".
  - There are only 3 practice signatures, and their order (STEMI, No, No) never changes.

**R5.15-17 · Nitpick · The v1-to-v2 rank migration triples old Rush points**
- **What:** Old Rush stars were 1 point; they become 3 (ui.js, `career()`), while a new Rush star is 1. It only affects testers' devices.

**R5.15-18 · Nitpick · Cath lab messages don't match what happened**
- **What:**
  - Signing STEMI on an EMS STEMI that the alert already activated writes "Cath lab activated" again (R5.14-09 part).
  - Signing No STEMI on the pericarditis alert gives no confirmation at all (see 03).

**R5.15-19 · Nitpick · An unsigned EMS STEMI is logged as "A must-not-miss ECG"**
- **What:** The M&M line appears even when the alert's own activation got the patient to the cath lab on time. Consider "unsigned (documentation)" wording when the door-to-balloon goal was met.

## Checked and fine

- **Stars-of-the-average is monotonic.** The summary says "from the average of your own scores below (88)" and "Legal risk peaked at 16%". The live HUD shows "(peak N%)".
- **Idle play earns no stars and no rank points:**
  - An idle attending gets 0 stars (seen cap) and no rank points (`careerWorked`). On Manic Monday and Full Moon they are fired.
  - An idle charge nurse, or one who plays 20 minutes and stops, gets 0 stars on every level.
- **The obvious bad strategies are punished:**
  - No treatment: fired 3 of 3.
  - Everyone home: fired 2 of 3, 5 to 10 returns.
  - No diagnosis calls: 0 stars.
- **The charge nurse's rank per minute is balanced across levels.**
- **ESI mix (charge nurse, 12 shifts per level), ESI 1 / ESI 2:**

  | Level | ESI 1 | ESI 2 |
  |---|---|---|
  | Quiet Tuesday | 6.2% | 24.5% |
  | Manic Monday | 8.1% | 27.5% |
  | Full Moon | 9.9% | 30.8% |
  | Rush | 8.4% | 26.1% |

  This is close to the F-143 claim (5, 7, 12, 6%).
- **Round 14 fixes:**
  - The ECG line sits below code, bleed and nurse (ui.js:580).
  - The Next list includes other doctors' ECGs (2653).
  - The viewer resets `scrollLeft` and has sign buttons.
  - "Repeat ECG on Arrival" is hidden once the patient is roomed.
  - One decision per STEMI patient; Repeat-then-STEMI counts as late.
  - The ledger has an "ECGs you signed" label.
- **No answer leaks in the shift text.**
  - The written reading is not shown on a regular attending shift: the ECG block, the viewer caption, the result row, the diagnosis evidence and the ambulance log line all hold it back.
  - The summary's diagnosis and ECG reasons appear only after the shift.
- **No new automatic player decisions.** A walk-in STEMI's cath lab starts only on the attending's signature. Repeat ECG runs only when asked for. A false activation stands down after 20 minutes as a consequence, not a choice. In charge nurse mode nothing new runs on its own.

## Fix before main

1. **03** (pericarditis consult): S.
2. **02**, the ESI and room part: S.
3. **01** (a star cap for missed STEMIs and a collapsed part): S.
4. **05 and 06**: tuning.
5. **02**, the complaint pool, and **04**: content work, which can follow behind the gate.

## Summary of counts

| Severity | Count |
|---|---|
| Critical | 0 |
| High | 3 (01, 02, 03) |
| Medium | 4 (04, 05, 06, 07) |
| Low | 7 (08 to 14) |
| Nitpick | 5 (15 to 19) |
| **Total** | **19** |
