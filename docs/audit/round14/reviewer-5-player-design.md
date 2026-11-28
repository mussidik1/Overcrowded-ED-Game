# Round 14, Reviewer 5: player and game design (v0.34.0)

**Verdict: do not ship as is.** The drawn 12-leads look good. In the thumbnail the anterior STEMI is plain to see, the paper and scale are right, and the Words glossary entries are good. The signature mechanic around them has four problems:

- **It can be gamed with no reading at all.** The board already gives the answer, so every STEMI can be called right without looking at a tracing.
- **It hides real work.** A pending ECG covers up a code and other urgent states on the board.
- **Most ECGs are hard to find.** Next and the count leave out about five in six of them.
- **It is not taught.** Orientation and the Lessons never mention it, which breaks the owner's "teach in Orientation and Lessons" rule.

**Score: 4/10.**

## How I tested
- I worked on an archive of commit 2b4a2fc in scratchpad/round14/r5 and drove the committed `index.html`.
- **Node:** 52 simulated attending shifts.
  - The game's own bot, on all four levels with 3 seeds each.
  - Eight signing strategies, each on 3 or 4 seeds: perfect, never sign, always No STEMI, always STEMI, sign after 15 minutes, Repeat on every ambulance ECG, read the alert tag, read the complaint.
  - A count of where each ECG's patient was, and whose patient it was, when the ECG appeared (16 shifts).
- **Playwright (Chromium):**
  - Phone screens at 390x844 and 844x390.
  - Board, list board, patient cards, the full-screen ECG viewer, the arrest case and the end-of-shift summary.
- Scripts and screenshots are in `/tmp/claude-0/-home-user/286dd7cf-48a1-5847-834d-1aabfe7b01a4/scratchpad/round14/r5s/`.

**ECGs per shift (bot, seeds 1001 to 1003):**

| Level | ECGs per shift | ECGs that show a STEMI |
|---|---|---|
| Quiet Tuesday | 26 to 28 | 0 to 8 |
| Manic Monday | 35 to 50 | 6 to 8 |
| Full Moon Friday | 38 to 59 | 4 to 8 |
| Rush | 1 to 10 | 0 to 2 |

- Manic Monday is 1.2 to 1.7 ECGs per real minute at 1x.
- About 88% of ECGs are No STEMI.
- When each ECG appeared, only 68 of 418 (16%) were on the attending's own roomed patient. The rest:
  - 37% were in triage, on the wall or en route.
  - 47% were in a room with another doctor or no provider.

**Strategies on Manic Monday (3 seeds each):**

| Strategy | ECG result | Legal | Stars |
|---|---|---|---|
| Perfect | 100% right | 73 to 93 | 2 to 3 |
| Never sign | 0 signed | 29 to 41 | 2 |
| Always No STEMI | 6 to 8 STEMI ECGs missed | 12 to 23 | Fired once |
| Always STEMI | 26 to 32 false cath activations | 24 to 42 | Fired once |
| Read the alert tag | 100% right | Same as perfect | Same as perfect |
| Read the complaint | 100% right | Same as perfect | Same as perfect |

## Findings

**R5.14-01 · Critical · Every STEMI is given away, so the signature never tests ECG reading**
- **Where:** `ecgStemi` (engine.js, `p.ck === 'stemi'`). The `stemi` case (engine.js:709) has `alert: 'stemi'` and the only "Crushing chest pain" complaint. Also `ALERTS.stemi`, `alertTag()`, the Box notify strip, and the "Working: STEMI alert" line.
- **Claim:**
  - Only one case counts as a STEMI. It always arrives as a STEMI alert.
  - The patient card shows a red "STEMI" tag and "Working: STEMI alert" right next to the unsigned ECG. The Box strip and the "STEMI alert at the bay" toast say it again.
  - No other case uses "Crushing chest pain".
  - So the rule "STEMI tag or crushing chest pain means STEMI, everything else is No STEMI" is 100% right in 24 of 24 shifts (easy, med and hard, 4 seeds, both strategies). It needs zero tracing reading and scores the same as perfect play.
  - This also breaks the v0.33 "no answer giveaways on regular shifts" decision.
- **Reproduce:** `S=alerttag,cc node sim.js`. Or play Manic Monday as the attending and open any inbound STEMI: the card text reads "Thi G., 73F 1 STEMI / En route … WORKING / STEMI alert / 12-lead ECG … Requires Physician Signature".
- **Fix:**
  - On the attending's regular shift, name the alert by complaint ("Chest pain alert") until the ECG is signed.
  - Add STEMIs that arrive without an alert (walk-ins).
  - Add STEMI mimics that arrive as alerts: pericarditis, early repolarization, LVH strain, old LBBB.
  - Add inferior and lateral STEMI shapes.
  - Vary the complaint text.
- **Effort:** M to L. This is new case data and patterns in `ecgSpec`; R6 should own the clinical side.

**R5.14-02 · High · A pending ECG covers up a cardiac arrest, MTP, "No nurse!" and every other room state**
- **Where:** `nextStep()` (ui.js:560). The ECG check is the first line, before `p.arrest`, MTP, the nurse check and `needsProv`.
- **Claim:**
  - Any patient with an unsigned ECG shows "ECG: needs your signature" with the `decide` icon, on the floor plan and the list board.
  - For the attending's own patient in arrest, the card says ECG instead of "CODE: run it". In `needList` the item drops from priority 1 to about 4, behind other work, while the 20-minute death clock runs.
  - For another doctor's patient, the code disappears from Next entirely (priority 4 is zeroed for patients that aren't yours).
- **Reproduce:**
  - Manic Monday, 90 minutes in. Give your own roomed patient a pending ECG, then call `OC.toArrest(p)`.
  - Room 2 then reads "CODE 3 Tyler A. … Arrested in the room ECG: needs your signature", and Next goes to Resus 1 (screenshot `arrest.png`).
  - With another doctor's patient, Next reads "✓ Clear".
- **Fix:** Move the ECG line below the arrest, MTP, shock and nurse checks. Better: keep the room status and add the ECG as a second badge.
- **Effort:** S.

**R5.14-03 · High · Next and the "waiting on a next step" count leave out most ECGs, and nothing marks them outside the rooms**
- **Where:** `needList()` (ui.js:2606 to 2611). It walks rooms only, and for the attending it zeroes anything that isn't `mine(p)`. `magHTML` has no ECG marker for the wall, triage, waiting room or en-route chips.
- **Claim:**
  - About 84% of ECGs appear on patients who aren't the attending's own roomed patient (numbers above).
  - Next reads "✓ Clear" and the count reads "0 waiting on a next step" while room cards on the same screen say "ECG: needs your signature".
  - In one run, two ECGs on Okafor's patients had waited 33 and 75 minutes.
  - An ambulance ECG sent ahead is announced only as a radio-log line: no toast, no sound, no Box entry.
- **Reproduce:** `play.py`, portrait, list board at 09:30 (`p_list.png`).
- **Fix:**
  - Add an "ECGs to sign (n)" entry to `needList`, or an ECG inbox modelled on the Box that steps through them.
  - Badge the lane chips.
  - Toast incoming ambulance ECGs.
- **Effort:** S to M.

**R5.14-04 · High · Orientation and Lessons don't teach it (owner's design rule)**
- **Where:** `ecgOn()` returns false when `G.train` is set. No coach step mentions signing, the three buttons, Repeat ECG on Arrival, or the cath-lab stand-down (checked with grep on ui.js).
- **Claim:**
  - The first time a student meets the mechanic is on a scored shift.
  - The Heart attack lesson says "The paramedics' ECG shows a STEMI". It never shows what ST elevation looks like on the tracing, or what a normal tracing looks like next to it.
  - A lay player cannot learn the one skill being graded.
- **Fix:**
  - Add an Orientation step for the attending: sign an ambulance ECG and a department ECG.
  - Add an "ECG: STEMI or not" lesson that shows a normal tracing and an anterior STEMI side by side, with "ST elevation in two neighbouring leads" pointed out.
  - Update the lesson count in `test/train_test.py`.
- **Effort:** M.

**R5.14-05 · High · The full-screen ECG viewer cuts off the limb leads, and they can't be scrolled to**
- **Where:** style.css: `#viewer.vw-ecg .vw-img { overflow: auto; place-items: start center }` with the SVG at `width: max(100%, 1100px)`.
- **Claim:**
  - The tracing is centred and overflows on both sides. The left overflow can't be reached by scrolling.
  - Measured: the SVG's left edge sits at −355 px in portrait and −278 px in landscape, and stays there at the smallest scroll position.
  - So leads I, II and III and the calibration pulse can never be seen full screen; aVR, aVL and aVF are partly cut. Landscape opens on aVR and V1 to V3 (`l_viewer2.png`).
  - The inferior leads, where reciprocal change shows, are unreachable. SMOKE.md says "it can be read sideways". The full-screen view also has no sign buttons.
- **Fix:** Use `place-items: start` (or `justify-content: safe center`), set `scrollLeft = 0` when the viewer opens, and add the three sign buttons to the viewer caption.
- **Effort:** S.

**R5.14-06 · High · The legal weight of an ECG signature is out of scale, and Repeat ECG on Arrival is a trap**
- **Where:** `ecgScore`.
- **Claim:**
  - A STEMI ECG signed wrong adds 10 legal risk, and the attending also loses 20 points and gets an M&M entry. This is per ECG, and a STEMI patient has two ECGs (ambulance and department), so up to 20 per patient.
  - Missing the STEMI diagnosis itself costs 5 (`MUST` → 5).
  - Signing "Repeat ECG on Arrival" on a field STEMI, then signing STEMI on arrival, still costs the full 10 plus a "must-not-miss" M&M. That is worse than never signing at all (8).
  - On a STEMI-heavy shift, signatures alone get the attending fired: always No STEMI was fired on med seed 1002 and hard seeds 1001 and 1002.
  - The ECG decision weighs more than the diagnosis it feeds.
- **Fix:**
  - Score one ECG decision per patient: the first chance to activate.
  - Give "Repeat on arrival, then STEMI" a timeliness penalty, not a miss.
  - Bring legal risk to the level of a missed must-not-miss diagnosis (5).
- **Effort:** S.

**R5.14-07 · Medium · Feedback teaches little, and How to play promises feedback that never comes**
- **Where:** `ecgLogHTML`, `ecgBlock`, `helpMD()`.
- **Claim:**
  - How to play says "Whether you were right shows when the patient leaves". `ecgScore` shows nothing at that point. The only feedback during a shift is the false-STEMI stand-down toast.
  - After signing, the card shows only "Signed: X", never the reading. That holds even for right calls, even after the patient leaves.
  - "ECGs you signed" sits inside the collapsed "All the numbers" section. It lists only wrong or unsigned ECGs, as one line of reading text, with no tracing and no reason why (for example "New bundle branch block: not a STEMI by itself").
  - The penalty for signing more than 10 minutes late (net 0) is never mentioned anywhere.
- **Fix:**
  - Reveal the reading on the card once the ECG is scored.
  - Put the miss list in the visible part of the summary, with a thumbnail and a one-line "why".
  - Fix the How to play sentence.
  - Mention the 10-minute target.
- **Effort:** S to M.

**R5.14-08 · Medium · The STEMI-or-not choice throws away the rest of the drawn patterns, and lay players lose ECG evidence**
- **Where:** `dxBlock` (ui.js:1217), `pathRows`.
- **Claim:**
  - On the attending's shift the ECG reading disappears everywhere. The diagnosis evidence now says "ECG: your read: No STEMI" for complete heart block, hyperkalemia, tricyclic overdose, PE and A-fib, and the Plain-words gloss for those readings is gone too.
  - The decision that is graded is only STEMI or not. A nursing student shown a frightening complete heart block or wide-QRS tracing tends to tap STEMI, gets a false activation plus 2 legal risk, and learns nothing about the rhythm.
  - In my summary run the misses included CHB and LBBB signed as STEMI, with no explanation.
- **Fix:** Keep the binary signature for scoring. Once the attending has signed, show the reading (and its Plain-words gloss) to inform the diagnosis.
- **Effort:** S.

**R5.14-09 · Medium · Busywork volume, and signing changes nothing in the department**
- **Claim:**
  - 30 to 60 signatures per regular shift, mostly No STEMI on other doctors' patients. Each one means finding the card, opening it and tapping.
  - Signing STEMI only writes "Cath lab activated for X". Nothing moves: no cath team, no door-to-balloon change, no resource held.
  - It writes that even during "Cath lab down", and on STEMI-alert patients whose cath lab the alert already activated.
  - The stress comes from clicking, not from decisions.
- **Fix:**
  - Route only ECGs that need a physician over-read: chest pain, syncope, palpitations, and ambulance ECGs.
  - Or batch them in an ECG inbox.
  - Make a STEMI signature start or hold the cath lab, and make a false activation cost the cath lab for 20 minutes.
- **Effort:** M.

**R5.14-10 · Medium · Clinical says "Your own patients" but takes ECG points from every patient**
- **Where:** `MD_TAGS` gets `ecg`, `PT_TAGS` doesn't, so `care(…,'ecg',p)` counts for every patient.
- **Claim:** +2 per right signature lifts Clinical: perfect 90 vs never 81 on Manic Monday seed 1001. The legal risk and M&M entries for other doctors' patients land on the attending too.
- **Fix:** Rename the card text, or score ECGs as their own part.
- **Effort:** S.

**R5.14-11 · Low · Summary labels**
- The ledger prints a raw `ecg −4` row: `LED` has no `ecg` key.
- `SC_TAGS.clinical` lacks `ecg`, so "Best" and "Hurt most" never name ECGs.
- **Effort:** S.

**R5.14-12 · Low · Unfair unsigned penalties**
- An ECG done at triage or on the wall, on a patient who leaves without being seen or whom another doctor moves quickly, counts −4 (or −20 plus 8 legal risk for a STEMI). There is no grace period and no marker showing it was waiting.
- **Fix:** Grace for patients who leave within about 10 minutes, or only score ECGs that were reachable.
- **Effort:** S.

**R5.14-13 · Low · Stale button label**
- "Repeat ECG on Arrival" is still offered after the patient has arrived and is in a room (`e.src === 'ems'` is the only test).
- **Effort:** S.

**R5.14-14 · Low · Shared icon**
- The ECG uses the `decide` icon, the same one as "Name the diagnosis" and "Your call". It can't be told apart on the floor plan or in 3D.
- **Effort:** S.

**R5.14-15 · Nitpick · Own patients' next steps hidden**
- The ECG line also hides "Write orders" and "On your list: see them" for the attending's own patients until the ECG is signed.

**R5.14-16 · Nitpick · One STEMI shape**
- There is one STEMI shape (`ST elevation V1–V4`), identical apart from rate. It is learned in one shift.
- Working attendings will notice there are no inferior, lateral or posterior STEMIs and no STEMI equivalents. This overlaps 01; R6 should rule on it.

**R5.14-17 · Nitpick · Charge nurse gets no ambulance ECG**
- The charge nurse never sees an ambulance's 12-lead before arrival (`ecgOn` is attending-only), even though the charge nurse is the one taking the Box notify.
- This is fine as the design stands, but the charge nurse role gained nothing in this release.

## Checked and fine
- **Class-code sync:** signing, re-reads and the tracings use no game randomness (the tracings use their own hash-seeded generator).
- **Saves:** `p.ecgs` is JSON-safe.
- **Charge nurse:** sees the tracing with its reading and has no signature to make. Confirmed in the game, and by `rules16`.
- **Rush:** 0 to 10 ECGs, so it stays light. Signing doesn't count toward the patients-seen cap, which is the intended tension.
- **The last 10 minutes:** an unsigned ECG there is a sign-out, not a penalty. This works.
- **Buttons:** the signature buttons are at least 44 px. The thumbnail is readable for the STEMI pattern in portrait.

## Fix before main
1. **01**, the giveaway.
2. **02**, the hidden arrest.
3. **05**, the viewer cut-off.
4. **03**, ECGs missing from Next.
5. **06**, the legal weighting.
6. **04**, an Orientation or Lesson step.

02, 05 and 03 are small; 01 and 04 are content work.
