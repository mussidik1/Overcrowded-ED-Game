# Round 16, Reviewer 5: player experience and game design (v0.36.1 .. v0.54.0, `79b6da4..21e121a`)

## 1. Verdict

**Do not ship the one-mode game and the week as they are.** The round 15 Highs I checked did land: the must-not-miss star cap exists, the chest-pain complaints come from one pool, and the false STEMI alert now brings cardiology in and stands down. The new game built on top has five structural problems:

- **The week can't be played at human speed.** Week shifts run 2.2 to 2.8 times faster than a regular shift, and 1× is the slowest speed. The autopilot makes 55 to 90 board decisions per real minute. A player making 15 to 25 decisions a minute lets Flow fall to 12 to 41, and the week ends on Monday. Pausing makes the board inert.
- **The Payer side is busywork that decides the week's grade, and it rewards the opposite of its lesson.** One tap of Social work per uninsured or Medicaid discharge moves the grade by 15 to 20 points. Holding those patients costs nothing. Holding them in their rooms until the shift ends scores Payer 100. A player who does nothing also scores Payer 100.
- **"Direct their care" is a liability above a tiny cap.** The shape scores higher when you direct the minimum: no directing at all averaged 84 to 88, directing everyone 81 to 85. The cap counts heads, not acuity, so 8 ankle sprains earn 3 stars on Full Moon Friday.
- **Orientation teaches the old two-role game.** It says "the charge nurse runs beds", "you're Dr. Patel", "See this patient" and "four scores". Nothing teaches Direct their care or the score shape. The first-shift recap sends new players there.
- **The roguelite layers barely matter.** Eight of nine cards move the grade by less than the seed-to-seed noise; Pizza wins. Depth changes only the grading, not the play. Credentials unlock more of those cards.

The ten new conditions are fine as lessons. In a shift they are rare (about 0.12 of each per shift), and 8 of the 10 complaints name the diagnosis.

## 2. Score: 4/10

It was 5/10 in round 15. The attending mechanics underneath are still the best thing here. The new layer on top of them is not yet a game a charge nurse or an attending would finish a week of.

## How I tested

- Source at `21e121a` (HEAD `5c0e8c6`, the same tree). Scratch: `/tmp/claude-0/-home-user/286dd7cf-48a1-5847-834d-1aabfe7b01a4/scratchpad/r16/r5/`. Screenshots are in `shots/` there.
- **Node, about 260 simulated one-mode shifts.** I used a scratch copy of `engine.js` whose `botStep` and `mdPlay` also count the actions they take. I also added one bot option for holding discharges. Neither change alters game rules.
  - `load.js`: the board bot plus `mdPlay`, unlimited and capped at 8, 15, 25 or 40 actions per real minute at 1×, on every level. Real minutes come from `BASE` 0.4 × `pace`.
  - `pay.js` and `pay2.js`: social-work policies (none, social work when known, hold until social work is done, hold all).
  - `exploit.js` and `late.js`: abandoning directed patients, cherry-picking ESI 4 to 5, directing only the sickest, directing nobody, and directing everything in the last 2 hours.
  - `cards.js`: each card alone on Wednesday and Friday (bus crash scenario), 4 seeds each.
  - `staff.js`: with and without breaks. `ecg.js`: ECG, Box and event load. `mix.js`: how often the new conditions arrive. Idle-player shifts.
- **Playwright (Chromium), served over http with `oc-flat` = '0' (the 3D floor players get):**
  - `play.py`, `play2.py`, `play4.py`: a fresh player at 844×390. Title, first-shift card, the Rush floor, the call-out card, a patient card and Direct.
  - `week.py`: Run a week at 390×844, Monday played by the bot, then the summary, the week box and the card pick.

### Measured load: actions the autopilot takes per real minute at 1× (the slowest speed)

| Level | Real minutes | Actions per real minute (3 seeds) | ECGs to sign | Box calls | Event cards |
|---|---|---|---|---|---|
| Rush | 5.0 | 28 to 33 | 5 to 12 | 6 to 10 | 6 |
| Quiet Tuesday | 30 | 19 to 22 | 20 to 29 | 19 to 21 | 11 |
| Manic Monday | 30 | 26 to 32 | 32 to 35 | 22 to 26 | 14 |
| Full Moon Friday | 30 | 35 to 41 | 40 to 53 | 32 to 37 | 20 |
| Week: Monday | 9.1 | **55 to 66** | 21 to 25 | 15 to 18 | 11 |
| Week: Wednesday | 9.1 | **64 to 81** | | | |
| Week: Friday | 9.1 | **67 to 93** | 24 to 37 | 21 to 25 | 16 |
| Week: the double | 14.3 | **73 to 91** | 44 to 62 | 34 to 36 | 21 |

An "action" is one engine call: register, triage, place, assign, EVS, sign, decide. On the phone, each one takes 2 to 4 taps.

### Outcome when the player is capped at N actions per real minute (acc 0.9; stars, then the weakest sides)

| Level | 8 per minute | 15 per minute | 25 per minute | 40 per minute |
|---|---|---|---|---|
| Rush | 1 to 2★ | 2 to 3★ | 3★ | |
| Quiet Tuesday | 0★ (Flow 22 to 32) | 2★ | 2 to 3★ | |
| Manic Monday | 0 to 1★ (Flow 8 to 21) | 1★ (Flow 32 to 57) | 2★ | |
| Week: Monday | Flow 8 to 19: **collapse** | Flow 12 to 19: **collapse** | Flow 34 to 41: 2 of 3 **collapse** | Flow 78 to 91 |
| Week: Friday | Flow 9 to 10: **collapse** | Flow 11 to 16: **collapse** | Flow 20 to 28: **collapse** | Flow 40 to 58 |

## 3. Findings (worst first)

### R5.16-01 · High · The week can't be played at human speed: 55 to 90 decisions a minute at the slowest setting, and no way to act while paused
- **Where:**
  - `LEVELS.w8/w8b/hell/w16.pace` (engine.js:88 to 91).
  - `frame()` multiplies the clock by `pace` (ui.js:3811). `SPEEDS = [1, 2, 3, 4]` (ui.js:6).
  - `isPaused()` (ui.js:2767). The pause menu makes `.app` inert (ui.js:2760).
- **What is wrong:**
  - A week shift at 1× is a regular shift at 2.2× (2.8× for the double). There is no slower speed.
  - Pausing opens a menu, and the board behind it is inert.
  - An open patient card does not stop the clock. Event cards do, but most of the work isn't on cards.
  - The table above shows what that costs. To keep Flow over the collapse line on Friday, the bot needs about 40 actions a real minute, held for 27 minutes in a row.
  - At 25 a minute (one decision every 2.4 s, each 2 to 4 taps), 2 of 3 Mondays and every Friday collapse.
  - Story depth moves the line to 30 and doesn't change this: Flow at 15 a minute was 12 to 19.
  - The regular shifts are hard but playable. At 25 a minute, Manic Monday gives 2 stars.
- **How verified:** `load.js` (unlimited, 8, 15, 25 and 40 per minute), 3 seeds per level. Code reading for the pause and the speed list.
- **Fix:**
  - Drop `pace` to about 1.0 to 1.3 and accept 15 to 20-minute week shifts, or add 0.5× to the speeds on week shifts.
  - Or keep the clock running while the menu is closed and stop it while a patient card is open ("active pause").
  - Whichever you choose, re-run `load.js` until 20 to 25 decisions a minute survives Monday.
- **Effort:** S (pace) to M (active pause).

### R5.16-02 · High · The Payer side is click-busywork that decides the week's grade, holding patients is free, and holding them all shift scores 100
- **Where:**
  - `payScore` (engine.js:158). The harm in `leave` (engine.js:3723).
  - `SW_HOURS` (engine.js:134). `payAudit` counts only patients who left (engine.js:168).
  - `needList` has no social-work item (ui.js:2787). `payBlock` (ui.js:1139).
- **What is wrong** (`pay.js`, `pay2.js`, 2 to 3 seeds per level, acc 0.9):

  | Policy | Monday | Friday | The double |
  |---|---|---|---|
  | Never social work | avg 71 to 72, **Payer 0 to 20** | 69 to 77, Payer 0 to 40 | 72, **Payer 0** (22 to 24 harms) |
  | Social work when known | 77 to 82, Payer 30 to 70 | 79 to 82, Payer 50 to 80 | |
  | Hold the discharge until social work is done | **86 to 90, Payer 100**, Flow 99 to 100 | **87 to 90, Payer 100** | 71 to 72, Payer 0 to 10 |
  | Hold uninsured and Medicaid patients until the shift ends | 86 to 90, Payer 100 | | **87, Payer 100**, Flow 87 to 99 |
  | Idle (do nothing) | Payer **100** | | |

  - Each harm costs 10 with no floor. A 0 side zeroes two of the six products in `shapeScore`. Five sides at 90 plus Payer 0 scores 73, so 2 stars at best.
  - One tap per uninsured or Medicaid patient is the biggest lever in the week. The tap involves no clinical judgment and no trade-off.
  - Holding the patient costs nothing. Flow and Patients don't move, and the equity audit was "within range" (38 vs 39 minutes).
  - The double structurally scores Payer about 0. Social work leaves at 17:00 and the shift runs to 23:00, and every discharge after that is a harm.
  - The only escape is to keep uninsured and Medicaid patients in their rooms for up to 6 hours, until the shift ends. They never "leave", so there is no harm and no audit. That scores 100.
    - The game rewards holding poor patients longer, which is the inequity its audit was built to catch.
  - Doing nothing scores Payer 100, because nobody goes home. Budget-limited players with Flow under 20 had Payer 80 to 97.
  - Next never lists "social work needed", and nothing warns before a discharge without it. A player who follows Next gets Payer near 0 and doesn't know why until the summary.
- **Fix:**
  - Count a held patient against the audit: compare time from exam to leaving or to the end of the shift, for everyone still in a room at the end.
  - Score harm as a share of uninsured and Medicaid discharges (harm ÷ n), not 10 points each with no floor.
  - Don't count discharges while social work is closed as harms, or give social work evening hours on the double. Or let the player "arrange next-day follow-up" outside hours.
  - Put "Social work before discharge" in Next, and confirm a discharge without it.
- **Effort:** M.

### R5.16-03 · High · Directing patients is a liability above a head-count cap: directing nobody beats directing everyone, and 8 sprains earn 3 stars on Full Moon
- **Where:**
  - `SEEN_SOLO` (engine.js:1017). `overallStars` (engine.js:1029).
  - The Clinical side is only directed patients (`care`, engine.js:1047; `mdScores`, engine.js:979). `direct` (engine.js:1778).
- **What is wrong** (`exploit.js`, `late.js`; board bot plus the stated doctor policy):

  | Policy | Manic Monday (cap 11) | Full Moon Friday (cap 8) |
  |---|---|---|
  | Direct the sickest, 2 at a time (acc 0.9; 59 to 84 directed) | 2 to 3★, avg 81 to 85 | 2★, avg 78 to 82, mustCap 2 of 3 |
  | Direct nobody; ECGs, the radio and cards only (acc 0.95) | 0★ by the cap, **avg 84 to 86** | 0★, **avg 83 to 84** |
  | Direct only to the cap, in the last 2 hours | 2 to 3★, avg 85 to 86 | 2 to 3★, avg 84 to 85 |
  | Direct only ESI 4 to 5, up to the cap, played perfectly | 3★, avg 88 to 89 | **3★, avg 85 to 86** |

  - Every directed patient is one more chance to miss. Nothing scores directing above the cap.
  - The cap counts heads, so 8 ankle sprains out of about 140 patients on Full Moon earn the same as 8 resuscitations.
  - The undirected patients are run by the game's providers and stay off the Clinical side.
  - So the rational player runs the board, directs the minimum, and picks the easy patients. The verb the game is named for becomes a quota.
- **Fix:**
  - Weight the cap by acuity (ESI 1 = 3, ESI 2 = 2, ESI 3 = 1, ESI 4 to 5 = 0.5), as the old attending game's `MD_LOAD` weighed sick patients.
  - Give the Clinical side a small credit per directed ESI 1 to 2 patient handled cleanly, so more good work raises the grade.
  - Show "directed: 3 critical, 4 emergent, 1 minor" on the summary.
- **Effort:** S to M, plus golden.

### R5.16-04 · High · Orientation teaches the old two-role game; nothing teaches Direct their care or the score shape
- **Where:**
  - `STEPS_MD` (ui.js:2060 onward): "The charge nurse runs beds and nurses", "You're Dr. Patel", "Tap his room, then See this patient", and the `top` step, "Four scores grade your own calls: Clinical, Diagnoses, Radio, Legal".
  - `STEPS` (ui.js:1911) teaches the charge nurse.
  - The recap sends new players there: "Orientation teaches the board step by step" (ui.js:3546).
- **What is wrong:**
  - The game players get has no charge nurse and no "you are Dr. Patel" (`G.me === 'you'`). Its verb is Direct their care, and it grades on a five- or six-sided shape.
  - Searching both Orientation step lists for "direct" finds only "medical direction".
  - A lay person can learn the board from Orientation part 1. They never learn the central verb, when it's available (only before the exam), that they must still assign a provider, or how the shape works.
  - Only the three-line first-shift card and How to play cover it.
  - This breaks the owner's rule that a lay person must be able to learn from the tutorial.
- **How verified:** code reading, plus the first-shift card in `shots/02_firstmodal.png`.
- **Fix:**
  - Add a one-mode Orientation chapter: room a patient, assign a provider, Direct their care, write orders, call the diagnosis and disposition, sign an ECG, read the shape.
  - Retitle the attending chapters as "Lessons: the doctor's calls", or drop "the charge nurse runs beds".
- **Effort:** M.

### R5.16-05 · Medium · The Payer side is exempt from the week's collapse, but the game warns that it isn't and says every side counts
- **Where:**
  - `weekRecord` uses `E.SHAPE` (five sides) (ui.js:3453).
  - `weekWatch` uses `E.weakSides`, which includes `payer` (ui.js:3471; engine.js:1004).
  - The week box: "A side under 40% at the end of a shift ends the week".
- **What is wrong:**
  - In `week.py`, Monday ended with Payer 30% and ☆☆☆, and the week went on to Wednesday.
  - Mid-shift the game toasts "Week warning: Payer is at 0%. Under 40% at the end of the shift ends the week." That isn't true.
  - The summary draws Payer as a full side of the hexagon.
- **Fix:** decide one rule. Either `weekRecord` uses `E.shapeKeys(S)`, or `weekWatch` skips `payer` and the text says "Payer doesn't end the week". After R5.16-02, counting it is fair.
- **Effort:** S.

### R5.16-06 · Medium · The Rush is the rank farm again (R5.15-05 regressed), and week shifts earn rank 2 to 4 times faster than Full Moon
- **Where:** `rankGain0` halves only `m === 'md'`, but the one-mode game is `m = 'ed'` (ui.js:3696, 3719). `RANK_PTS` (ui.js:3694).
- **What is wrong:** points per real minute at 1×, for 3 stars:

  | Level | Points per real minute |
  |---|---|
  | Rush | 0.6 |
  | Quiet Tuesday | 0.3 |
  | Manic Monday | 0.6 |
  | Full Moon Friday | 0.9 |
  | Monday (week) | 0.66 |
  | Wednesday (week) | 1.0 |
  | Friday (week) | 1.3 |
  | The double | 1.05 |

  - The bot got 3 stars on every Rush at 25 a minute, and 2 to 3 at 15 a minute. Nobody can be fired in two hours.
  - The round 15 fix halved the Rush for `md`; the one-mode career never reaches that branch.
  - Credentials unlock by rank, so the farm also unlocks cards.
- **Fix:** apply the Rush halving to `ed`, and scale `RANK_PTS` for the week by real minutes (w8 1, w8b 1.5, hell 2, w16 3).
- **Effort:** S.

### R5.16-07 · Medium · Depth changes only the grading, not the play: Story doesn't help a novice who is drowning, and Clinician isn't harder to play
- **Where:** `seenLim`, `collapseAt`, `overallStars` (engine.js:1024 to 1029). `PLAIN` (ui.js:106). `DEPTH_TIP` (ui.js:3727).
- **What is wrong:**
  - Story halves the directed-patient cap, moves the week's line to 30, and forces Plain words on.
  - None of that touches the 20 to 90 decisions a minute (R5.16-01). At 15 a minute, Story still collapses on Monday (Flow 12 to 19).
  - Story also earns no rank, so a Story player never unlocks a credential card.
  - Clinician turns Plain words off and caps a must-not-miss harm at one star. The shift plays exactly the same.
- **Fix:** let Story slow the clock (pace × 0.6, or 0.5× speed), hold arrivals while a card is open, and earn rank at half. Let Clinician hide vitals trends, or remove the "Not improving" chip. Keep both off class codes, as now.
- **Effort:** S to M.

### R5.16-08 · Medium · The cards barely matter: one dominant pick, one that does nothing unless you know a hidden step, one whose "up" adds patients
- **Where:** `CARDS` (engine.js:100). Their fx in `newGame` (engine.js:1122 to 1126).
- **What is wrong** (`cards.js`; mean of 4 seeds, the same seeds for each card, social work on):

  | Card | Wednesday avg | Wednesday Staff | Friday avg | Friday Staff |
  |---|---|---|---|---|
  | None | 87.0 | 62.8 | 87.0 | 62.8 |
  | **Pizza** | **89.0** | **74.0** | **88.8** | **72.0** |
  | Travel nurse | 86.8 | 61.5 | 85.3 | 56.5 |
  | Locum | 88.3 | 63.5 | 85.8 | 64.8 |
  | Quiet radio | 86.8 | | 86.8 (97.5 patients vs 88.8) | |
  | The others | 84.5 to 88.3 | | | |

  - Eight of nine cards land within ±2.5 of no card. That is inside the seed-to-seed spread, so the pick is cosmetic.
  - Pizza is the only reliable gain. Staff is the weakest side, and +12 morale lands right on it. Its cost (Dev, one tech, cut) didn't show in Flow on any seed.
  - **Travel nurse:** Quinn joins with `zones: []`. A zone-less nurse covers nothing until the player puts her in a zone, and the card and the toast never say so. Played straight it is a pure −6 morale.
  - **Quiet radio:** "a quarter fewer ambulances, a fifth more walk-ins" means more patients per hour (7.20 → 7.56 on Monday). Walk-ins also need registration and triage by the player, so the "up" adds taps.
- **Fix:**
  - Give Quinn a zone, or say "assign Quinn to a pod".
  - Raise every card's effect until it is clearly bigger than seed noise. Re-cost Pizza (−1 tech and slower EVS turnover).
  - Make Quiet radio net-neutral in arrivals.
- **Effort:** S.

### R5.16-09 · Medium · Staff, the weakest side, has a free, untaught 35-point lever (breaks); the recap tip points to the wrong one
- **Where:** `sendBreak` (engine.js:4233). The recap tip `staff` (ui.js:3542).
- **What is wrong:**
  - With the autopilot load-balancing providers, Staff ended at 50 to 61 on 12-hour shifts.
  - The same bot plus breaks (`staff.js`, 3 seeds): Manic Monday 58/61/59 → 94/94/96, Full Moon 53/51/50 → 92/89/88, Wednesday 68/71/66 → 86/86/82.
  - The grade rose 83 → 92. Nothing else fell.
  - The first-shift recap, for a weak Staff side, says "assign each new patient to the provider and nurse with the fewest", which the bot already does at 50%.
- **Fix:** make breaks a real trade-off: an uncovered pod, slower work, a nurse who refuses at a bad moment. Change the tip to name breaks.
- **Effort:** S.

### R5.16-10 · Medium · The new conditions are named by their complaint and rarely met in a shift
- **Where:** the v0.53 block (engine.js:5469 to 5560). `cc` fields.
- **What is wrong:**
  - These complaints name the diagnosis:
    - "Stabbed in the chest, can't breathe" (tension pneumothorax)
    - "Hit in the head, was talking, now hard to wake" (epidural hematoma)
    - "Pregnant, had a seizure" (eclampsia)
    - "Collapsed running a race" (heat stroke)
    - "Found outside overnight, cold" (hypothermia)
    - "takes steroids" (adrenal crisis)
    - "Overdose on heart pills, slow" (beta-blocker overdose)
    - "Sickle cell, chest pain and fever" (acute chest syndrome)
  - The differential choices then exclude themselves. The round 14 and 15 lesson ("read the findings, not the label") is lost for these ten.
  - Frequency (`mix.js`, 18 shifts, 1,785 patients): 22 arrivals of the ten in total, about 1.2 per shift. That is about 0.12 per shift for any one of them. Thyroid storm never arrived.
  - In regular play they are trivia the player meets once every 8 shifts, if the player directs them. The lessons carry the teaching. That's acceptable, but the shift adds little.
- **Fix:** give each a generic complaint pool, as `CP_CC` does: "Short of breath after a fight", "Confused and hot", "Weak and vomiting", "Seizure", "Dizzy and slow heart". R6 should rule on the wording. Raise their weight on Full Moon and Friday.
- **Effort:** M.

### R5.16-11 · Medium · The first shift drops a new player into the hardest pace, and the first decision is a nurse-staffing dilemma in jargon
- **Where:** the `first` row starts the Rush (ui.js:3375). `LEVELS.rush` (engine.js:83: walk 8.5, ems 4.4, 5 boarders, 1 call-out). The `cover` card.
- **What is wrong:**
  - Right after "Three things to know", at 07:00:00 (`shots/04_floor20s.png`), the player gets this: "Okoro called out sick. Pod C has no nurse … Split it: run heavy (up to 1:6) / Call an agency nurse / Mandate a night-shift RN".
  - None of these words is explained, and the card stops the clock.
  - The Rush is also the busiest level per minute: 28 to 33 actions a minute for the bot, 31 to 44 patients in 5 real minutes.
  - At 8 a minute the bot scored 1 to 2 stars. A first-timer learns that the game is impossible, not what an ED is.
- **Fix:** set `callouts: 0` on the first shift (its own level, or a flag), or start it from a calmer clock (07:00 with 3 boarders). Gloss "mandate", "agency" and "1:6" in the card when `PLAIN()`.
- **Effort:** S.

### R5.16-12 · Medium · Neglect barely touches Legal: an idle player loses 13 patients and keeps Legal at 90
- **Where:** `litAdd` callers. Deaths of unroomed or undirected patients (engine.js:2644: only `p.prov === G.me || p.mine || !p.prov` in arrest).
- **What is wrong:** an idle player, one-mode (cards answered, nothing else):

  | Level | Deaths | Left without being seen | Legal | Payer |
  |---|---|---|---|---|
  | Manic Monday | 13 | 29 | 90 | |
  | Monday (week) | 6 | 11 | 87 | 100 |

  - Nobody is fired, and nobody walks out.
  - In the one-mode game the player runs the board, so a death in the waiting room is the player's. Thirteen of them would end a career.
- **Fix:** in `G.solo`, add legal risk for any death in the department that the board could have prevented: waiting or wall deaths, and arrests with no code. Fire at the same 75 line.
- **Effort:** S.

### R5.16-13 · Medium · A directed patient whose orders you never write waits all shift; the provider never steps in
- **Where:** `direct` (engine.js:1778). The provider's exam then waits for `p.ord` with `mdMine`.
- **What is wrong:**
  - In `exploit.js` "abandon", 14 directed Quiet Tuesday patients were still in their rooms at 19:00, waiting 11 hours for orders.
  - It is punished (Clinical 5), but no provider would let it happen. The board fills, and the player is never told who is stuck, apart from the generic meter.
- **Fix:** after 30 game minutes with no orders, the provider writes them (the patient leaves your list, with a ledger line "you didn't get to …"). Or put "N patients wait for your orders" in Next.
- **Effort:** S.

### R5.16-14 · Medium · The EMTALA content contradicts itself, and the rule it teaches is overstated (R6 to rule)
- **Where:**
  - The EMTALA card (engine.js:4479): "Registration says X has **no insurance**".
  - `payBlock`: "Insurance: shown after the screening exam (EMTALA: the exam comes first)" (ui.js:1141). `emtalaPick` ignores `p.pay`.
- **What is wrong:**
  - The game hides insurance until the exam, then has registration announce "no insurance" before the exam.
  - The card picks any waiting ESI 3 or above, so after the exam the same patient can show "Commercial insurance".
  - The rule "nothing before the exam may know the payer" overstates EMTALA. Registration may collect insurance details. What it forbids is delaying the screening exam or stabilizing care to ask about payment.
  - The card is a three-choice question whose right answer reads as obvious ("Screen and stabilize here first"), so the bot keeps it every time.
- **Fix:** have the card pick an uninsured patient. Reword the line to "Insurance doesn't change the exam (EMTALA)", and let the payer show at registration. Make the card harder: a stable patient who asks to leave for County, or a transfer before stabilization.
- **Effort:** S.

### R5.16-15 · Low · The grade depends on which sides are weak, not only how weak
- **Where:** `shapeScore` (engine.js:1000).
- **What is wrong:**
  - `{100, 100, 0, 100, 0}` (Flow and Legal weak) scores 45. `{100, 100, 100, 0, 0}` (Staff and Legal weak) scores 63.
  - Two adjacent weak sides cost less than two apart. The player can't see that from the drawing or the help ("a weak side shrinks it").
- **Fix:** use the mean of all pairs, or a geometric mean, so the order doesn't matter. Or say so in How to play.
- **Effort:** S, plus golden.

### R5.16-16 · Low · The summary misstates the cap in Clinician
- **Where:** ui.js:3624.
- **What is wrong:**
  - With `mustCap` and an average of 85 or more, Clinician shows 1 star and the text "capped at two: …".
  - With `mustCap` and an average of 70 to 84, it shows 1 star and "from the shape below (78)" (78 is a 2-star score), with no cap named.
- **Fix:** take the number from `depthOf()`, and name the cap whenever `stars < scoreStars(avg)`.
- **Effort:** S.

### R5.16-17 · Low · Direct closes the card, then tells you to give the patient a provider
- **Where:** `ACT.direct` → `res(..., true)` (ui.js:2959, 360).
- **What is wrong:** the toast reads "You're directing X's care. Give them a provider". The provider list was on the card just closed, so the player taps the room again. That is two wasted taps per patient, in a game already over its tap budget (R5.16-01).
- **Fix:** keep the card open after Direct when `!p.prov`.
- **Effort:** S.

### R5.16-18 · Low · A lost week can be retried the same day on the identical seed
- **Where:** `weekStart` makes a new run with `seed: dayNum()` (ui.js:3440). `weekNew` (ui.js:3267).
- **What is wrong:** give up or collapse, then start again, and you get the same patients, the same Friday disaster and the same card offers. That suits a shared daily challenge, but it defeats a run's stakes. A student can memorize Monday.
- **Fix:** count attempts per day (`seed: mix(dayNum(), attempt)`), or label it a "daily" with its first result kept.
- **Effort:** S.

### R5.16-19 · Low · The card pick sits above the shift's results
- **Where:** `reportHTML` puts `weekBoxHTML` first (ui.js:3551). Screenshot `shots/w1_report.png`.
- **What is wrong:** the player picks Wednesday's card before scrolling to see that Staff or Payer was the weak side. "No card" gets the focus ring, so it looks pre-selected.
- **Fix:** put the pick after the shape, or name the weakest side in the pick header.
- **Effort:** S.

### R5.16-20 · Low · The false STEMI alert is still told apart by age (what remains of R5.15-02)
- **Where:** `pericard` age [18, 50]; STEMI cases [40 or 45, 80 or 85] (engine.js cases).
- **What is wrong:** about two thirds of pericarditis alerts are under 40, where no STEMI case spawns. Over 50, no pericarditis case does. The complaint and ESI leaks are fixed.
- **Fix:** let pericarditis run to 65, and let a few STEMIs (a smoker on cocaine) be 35 to 44. R6 to confirm.
- **Effort:** S.

### R5.16-21 · Low · On a phone, the 3D floor shows status; the play goes through the rails and Next
- **Where:** `shots/n03.png`, `q_card.png` (844×390).
- **What is wrong:**
  - Rooms read well: pod signs, ESI badges and icons.
  - People at the door, on the wall and in the waiting chairs are figures about 10 to 15 CSS px across. The waiting room is a grid of chair squares.
  - A new patient is found through "DOOR · 1", the left rail or Next, not by looking at the floor.
  - With a patient card open, the right half of the floor is covered.
- **Not verified:** a real-glass tap sweep (R4's area).
- **Fix:** put waiting patients in the door and wall chips as tappable rows, with ESI.
- **Effort:** M.

### R5.16-22 · Nitpick · The one-mode wording still says "saw"
- **Where:** "capped by the patients you saw (below)" (ui.js:3624). `verdictOf`, "You saw no patients this shift" (ui.js:3502). The player directs; the provider sees.
- **Fix:** say "directed".
- **Effort:** S.

### R5.16-23 · Nitpick · The Patients side hardly moves in competent play
- **Where:** `patientScore`.
- **What is wrong:** it read 83 to 88 in every unlimited-bot shift on every level. As a near-constant, it pads the shape for any player who keeps the doors moving.
- **Fix:** tie it to waiting time and updates more steeply.
- **Effort:** S.

### R5.16-24 · Nitpick · The week is sold as "Monday, Wednesday, Friday"; the double is "Saturday", 07:00 to 23:00
- **Where:** `LEVELS.w16` (engine.js:91).
- **What is wrong:** the double is a separate day, not a double of Friday. That is fine as a bonus round, but "Pick up the double" suggests staying on Friday night.
- **Fix:** name it "Friday night: the double", or "Saturday: a 16-hour shift".
- **Effort:** S.

## What was fixed since round 15 (checked)

- **R5.15-01:** `mustCap` caps at 2 stars for a missed or unsigned STEMI, a must-not-miss harm, or most ECGs unsigned. The cap is shown, but see R5.16-16 for Clinician.
- **R5.15-02:** the chest-pain complaints come from `CP_CC`, spread evenly over the patient counter; the false alert is ESI 1 like a STEMI. The age leak remains (R5.16-20).
- **R5.15-03:** pericarditis activates cardiology and stands down on "No STEMI".
- **R5.15-05:** fixed for the attending game, regressed for the one-mode game (R5.16-06).
- **R5.15-06:** the legal scaling by list size is in `litAdd`.

## Fix before main

1. **R5.16-01**: playable week speed. S to M.
2. **R5.16-02 and 05**: Payer scoring, holding, the collapse rule and Next. M.
3. **R5.16-03**: an acuity-weighted cap and credit for directing well. S to M.
4. **R5.16-04**: a one-mode Orientation chapter. M.
5. **R5.16-06, 11, 12**: rank farm, first shift and neglect. S each.
6. Then the cards (08), breaks (09), depth (07) and the rest. These can follow behind the gate.

## Summary of counts

| Severity | Count |
|---|---|
| Critical | 0 |
| High | 4 (01, 02, 03, 04) |
| Medium | 10 (05 to 14) |
| Low | 7 (15 to 21) |
| Nitpick | 3 (22 to 24) |
| **Total** | **24** |
