# Round 14 verification: Critical and High findings

I checked everything on an archive of commit 2b4a2fc at `/tmp/claude-0/-home-user/286dd7cf-48a1-5847-834d-1aabfe7b01a4/scratchpad/verify14`. My scripts are in `/tmp/claude-0/-home-user/286dd7cf-48a1-5847-834d-1aabfe7b01a4/scratchpad/v14s/`: a1.js, a1b.js, a2.js, a3.js, a4.js, a5.js, ui1.py, ui2.py. Nothing in the repo was edited. There was no network contact.

## 1. R5.14-01 / R6.14-01: every STEMI comes with a STEMI tag, so reading the tag scores 100%
**CONFIRMED. Critical:** the graded skill can be passed perfectly without looking at a tracing.
- **Code:**
  - `src/engine.js:3654`: `ecgStemi = p => p.ck === 'stemi'`.
  - `src/engine.js:709`: the only `stemi` case is `src: 'a'` with `alert: 'stemi'`.
  - `src/engine.js:626`: `ALERTS.stemi` has `auto: true` and team "Cath lab activated", so the cath lab is already on before the attending signs.
  - `src/ui.js:86` (`alertTag`) and `:976` show the tag and the "Working: STEMI alert" line.
- **a1.js:** 100 attending shifts (easy, med, hard and rush, seeds 1 to 25). At the moment each ECG was queued:
  - 2,546 ECGs in total, 224 of them STEMI ECGs, on 114 STEMI patients.
  - All 224 STEMI ECGs had the STEMI alert tag showing. None did not.
  - No ECG without a STEMI ever had the tag.
  - The rule "tag means STEMI" was right on 2,546 of 2,546.
- **a2.js:** the tag strategy gave exactly the same results as perfect signing on med and hard, seeds 1001 to 1004. ECGs right, legal risk and stars were identical in all 8 shifts.
- **ui2.py, Playwright, hard seed 1:** the inbound patient sheet reads: "Thi H., 50F 1 **STEMI** / En route … WORKING / STEMI alert / 12-lead ECG · sent ahead by Medic 34 · Requires Physician Signature / [tracing] / STEMI / No STEMI / Repeat ECG on Arrival". The page elements containing "STEMI" are `I.atag a-stemi` and `DIV: STEMI alert`, right beside the sign buttons.

## 2. R6.14-02: one STEMI pattern, and walk-in ECGs are never STEMI
**CONFIRMED. High:** a content gap, but item 1 can't be fixed without it.
- Every ECG reading in engine.js was searched. The only reading with ST elevation is `'ST elevation V1–V4'` (`src/engine.js:709`), and `ecgSpec` has one pattern for it (`:4590`).
- No `stemi` case has a walk-in source (count of `src: 'w'` lines with stemi: 0).
- **a1.js:** every one of the 224 STEMI ECGs had the reading "ST elevation V1–V4". Of 885 ECGs on walk-in patients (no unit), 0 were STEMI.

## 3. R5.14-02: a pending ECG chip covers a CODE and other urgent states
**PARTIAL. The mechanism is confirmed, but it rarely happens in play. I rate it Medium, not High.**
- **Code:** `src/ui.js:560` (the ECG check) comes before `:571` (arrest), MTP, "No nurse!" and the sitter check. `toArrest` does not clear `p.ecgs`.
- **ui1.py (Playwright, med):** I gave my own roomed patient a pending ECG and called `OC.toArrest`.
  - The board reads "CODE | 3 | Tyler F. | 86M | YOU | Cough and fever | **ECG: needs your signature**".
  - The Patients waiting list put "Room 3: ECG" first and "Room 1: ECG: needs your signature" second.
  - After the ECG was signed (control), the list read "Room 1 **CODE: run it**" first. So the code drops behind other work.
- **Not reproduced: "another doctor's code vanishes from Next because of the ECG."** That doctor's queued code ("Code: OKA") is not in the attending's Next even with no ECG pending (the control run matched).
- **How often it happens (a3.js and a4.js, 45 shifts each):**
  - Signing within 5 or 20 minutes: 0 of 53 arrests in a room had a pending ECG.
  - Never signing: 1 of 49, and not on the attending's own patient.
- **a5.js (20 shifts, signing after 10 minutes):** 0 minutes of own patients with a missing treatment covered by an ECG chip, and 0 minutes of an MTP patient covered. Arrest and bleeding cases rarely get ECGs.

## 4. R5.14-03: Next and the waiting count leave out most ECGs
**CONFIRMED, with my own numbers. High:** the full-credit timer (10 minutes) runs while most ECGs are not in Next.
- **Code:** `needList` (`src/ui.js:2603`) walks only rooms. `:2611` zeroes the attending's items unless the patient is his or has no provider.
- The only ECG marker in the UI is `nextStep`, which is used for rooms. The wall, triage and en-route chips have none.
- An ambulance ECG is announced only with `note()` (`src/engine.js:3659`): no toast, no sound.
- **a1b.js, location when each of 2,546 ECGs appeared:**

| Where the patient was | ECGs | Share |
|---|---|---|
| The attending's own room | 516 | 20% |
| Another provider's room | 512 | 20% |
| On the wall | 995 | 39% |
| Triage | 400 | 16% |
| En route | 114 | 4% |
| Waiting room | 9 | under 1% |

- So about 80% are not on the attending's own roomed patient. The reviewer said 84%.
- **ui1.py:** 3 ECGs were pending (two on md2's patients, one with no provider). The Patients waiting list showed 1, and the meter read "1 waiting on a next step".
- **Caveat:** an ECG on the wall or in triage may show in Next later, once the attending has the patient in a room.

## 5. R5.14-04 / R6.14-07: Orientation and the Lessons never teach the signature
**CONFIRMED. High:** this breaks the owner's "teach in Orientation and the Lessons" rule.
- **Code:** `ecgOn = () => G.mode === 'md' && !G.train && !G.pre` (`src/engine.js:3655`). Lessons run as level `train` (`test/train_test.py:35`), so signing never comes up there.
- A grep of ui.js for signature, `ecgSign`, "No STEMI" and "Repeat ECG" found only the regular-shift UI (`:560`, `:1176-1189`), the glossary (`:1511`) and How to play (`:1646`). No coach or lesson step mentions it.
- The heart lesson (`:2019`) says "The paramedics' ECG shows a STEMI".
- **Minor correction:** in a lesson, a finished ECG does show the drawn tracing with its written reading (`src/ui.js:1182`). The player can see what ST elevation looks like, but never practises signing.

## 6. R5.14-05 / R6.14-03: the full-screen viewer can't show leads I, II and III
**CONFIRMED. High:** the only view large enough to read millimetres loses a quarter of the leads.
- **Code:** `src/style.css:1205-1206`: `place-items: start center` with `svg.ecg.big { width: max(100%, 1100px) }`.
- **ui2.py measurements:**
  - **Portrait (390 px wide):** the SVG's left edge is at −355 px, the scroll width is 745, and `scrollLeft` is 0. The "I", "II" and "III" labels sit at x −314 to −296, off screen. aVR is at −54.
  - **Landscape (844 px wide):** the SVG's left edge is at −278 px. "I" is at −237.
  - Setting `scrollLeft = -9999` leaves the scroll at 0 and the SVG left edge at −355. The viewer has no pinch or pan code.
- The viewer's only button is "Close", so there are no sign buttons in the full-screen view (also confirmed).

## 7. R5.14-06: the legal weight of an ECG signature is out of scale
**PARTIAL. Medium:** the Repeat trap and the double count are real, but "out of scale" is overstated.
- **Code:** `ecgScore` (`src/engine.js:3672-3684`).
  - A STEMI ECG signed wrong costs `litAdd(10)`, −20 Clinical and an M&M entry. Never signed costs 8.
  - On an ambulance ECG, "Repeat" is not a STEMI pick, so it is scored as a full miss even when the next ECG is signed STEMI.
  - Each STEMI patient gets two scored ECGs: `spawnAlert` queues the ambulance one (`:1396`), and `ecgRead` queues the department one (`:3648`). a1.js found 224 STEMI ECGs on 114 patients.
- **a2.js, Repeat on the ambulance ECG then the right call:** 1 to 4 full misses per shift, each costing 10 legal risk (ECG legal risk 10 to 40).
- **a2.js, always No STEMI:** fired on med 1002, hard 1001 and hard 1002 (3 of 8 shifts), with ECG legal risk of 60 to 80.
- **Where the claim is overstated:** a missed must-not-miss diagnosis is 5 (`:615`), but sending a must-not-miss patient home and leaving one untreated are both already 10 (`:2086`, `:3812`). Being fired for 6 to 8 missed STEMIs is defensible. The real faults are scoring two ECGs per patient and scoring Repeat-then-STEMI as a must-not-miss miss.

## Summary

| # | Finding | Verdict | My severity |
|---|---|---|---|
| 1 | R5.14-01 / R6.14-01: STEMI given away by the alert tag | CONFIRMED (2,546 of 2,546 by tag; tag strategy matches perfect) | Critical |
| 2 | R6.14-02: one STEMI pattern, no walk-in STEMI | CONFIRMED (224 of 224 are V1–V4; 0 of 885 walk-in ECGs) | High |
| 3 | R5.14-02: ECG chip covers CODE and urgent states | PARTIAL (real code-order bug, reproduced; 0 to 1 of about 50 arrests in play; another doctor's code part not reproduced) | Medium |
| 4 | R5.14-03: Next and the count omit most ECGs | CONFIRMED (80% not on own room; 3 pending, 1 listed) | High |
| 5 | R5.14-04 / R6.14-07: not taught in Orientation or Lessons | CONFIRMED (lessons show the tracing and reading, never signing) | High |
| 6 | R5.14-05 / R6.14-03: viewer can't show I, II, III | CONFIRMED (SVG left edge at −355 px portrait, −278 px landscape; not scrollable) | High |
| 7 | R5.14-06: ECG legal weight out of scale | PARTIAL (Repeat trap and double count confirmed; 10 matches other must-not-miss penalties) | Medium |
