# v0.54.0 release review: verification of the Critical and High findings

I checked branch `3d` at 21e121a; the working tree adds only the reports. No Critical was reported. I checked the nine Highs and one Medium (R3.16-01, a security matter on the unapplied migration). The repro scripts are in `scratchpad/r16/verify/`. Engine runs used `src/engine.js`, or a copy (`eng.js`) with three changes: it counts the bot's actions, holds discharges to test policies, and switches the direction policy. Browser runs used Playwright Chromium with SwiftShader against the committed `index.html`, served over http, with `oc-flat = '0'` so I saw the 3D floor that players get. The database run used `supabase/tests/run.sh` (PostgreSQL 16, throwaway, `KEEP=1`) plus my own probe.

| # | Finding | Verdict | Severity |
|---|---|---|---|
| 1 | R6.16-01: intubation scored as an unneeded, harmful order in epidural hematoma and angioedema | CONFIRMED (and wider than reported) | High |
| 2 | R5.16-01: the week can't be played at human speed | CONFIRMED | High |
| 3 | R5.16-02: the Payer side is busywork that rewards holding patients; about 0 on the double | CONFIRMED (the "idle scores 100" detail is moot: the week ends) | High |
| 4 | R5.16-03: directing is a liability above the cap; directing easy cases farms stars | CONFIRMED (the easy-case farming and no credit above the cap); PARTLY ("nobody beats everyone" holds for the average, not the stars) | High |
| 5 | R5.16-04: Orientation teaches the old two-role game | CONFIRMED | High |
| 6 | R4.16-01: 3D room numbers and badge text are 3 to 8 px on a phone; empty rooms show no number | CONFIRMED (the numbers are about 6 px, not 4.4; the H spots and pod signs are as reported) | High |
| 7 | R4.16-02: hallway beds are tiny 3D targets; near misses go to the wrong room; no green tint | CONFIRMED (the chair cases don't test placement) | High |
| 8 | R4.16-03: keyboard focus walks through invisible rooms; the canvas has no name | CONFIRMED | Medium |
| 9 | R4.16-04: the week's HUD doesn't show the sides that end the week | PARTLY | Medium |
| 10 | R3.16-01: `cb_tester_check` trusts the email claim and linked providers | CONFIRMED (the function logic; live exposure depends on Auth settings) | Medium |

## 1. Intubation is scored as harm in epidural hematoma and angioedema: CONFIRMED, High

**What the code does**
- engine.js:2096: `HARM.intub = [0.3, 25, 'had a complication from an intubation they didn’t need']`.
- In `signOrders`, engine.js:2218 to 2227: a treatment outside `R.tr`, outside the `CONTRA_IF` allowance, and outside `R.ok` costs −3. It counts in `ordExtra`. If `HARM` has it, it also counts as `unneeded` and goes into the "Can hurt them" list.
- `harmCheck`, engine.js:2276 to 2283: 30% of the time, −25 care, +10 legal and an M&M line. Only `p.arrest` exempts it. A pre-arrest crash doesn't.
- `edh` (engine.js:5476) and `angio` (engine.js:5529) have `tr: ['meds']` and no `ok`. Only `burn` (engine.js:845) has `intub` in `tr`. No case has `intub` in `ok`.
- The airway threat is in the cases' own text. `edh` is "hard to wake", with RR 10 and a blown pupil. The `angio` pitfall says "planning an awake fiberoptic intubation early".

**How I checked it**
- `intub.js`: textbook orders plus `intub`, for each new case. The result is the same in all 8 I tried (`edh`, `angio`, `heat`, `bbod`, `eclampsia`, `tension`, `hypotherm`, `storm`): `ok true`, `extra 1`, `unneeded 1`, and `ordLog.unsafe = ["Intubation (no sign it's needed, and it carries real risk)"]`.
- `edh` plus intubation, 200 seeds, 60 game minutes each: the harm fired in 68 of 200 (34%; the table says 30%).
- The sweep over every playable case flags intubation as an unneeded harm in **82 cases**. Besides the new ten, these include `status`, `anaph`, `od`, `shock`, `mvc`, `lvo`, `sah` and `mening`. In several of those, a definitive airway is a fair call at the bedside.

**Severity:** High. It teaches the opposite of ATLS on a herniating head injury and a closing airway, to an EM and paramedic audience.

**Fix**
1. Add `ok: ['intub', 'vent']` to `edh` and `angio`. Make it `tr` for `edh`: a GCS of 8 or less with a blown pupil.
2. Add the same `ok` to the altered or airway-threatened cases: at least `heat`, `bbod`, `eclampsia`, `status`, `od`, `anaph`, `lvo`, `sah`, `mvc`. Better, add a state rule next to the oxygen rule at engine.js:2221: intubation is never extra or harmful when SpO2 is under 90, the patient is crashing (`p.crashV`), or the case is marked `airway: true`.
3. Add a rule test: in `edh` and `angio`, intubation never lands in `ordLog.unsafe`. The owner reviews the case list clinically.

## 2. The week can't be played at human speed: CONFIRMED, High

**What the code does**
- engine.js:88 to 91: `w8`, `w8b` and `hell` have `pace: 2.2`. `w16` has `pace: 2.8`.
- ui.js:3811: the frame advances `dt × speed × BASE × pace`. `SPEEDS = [1, 2, 3, 4]` (ui.js:6). No speed is under 1×. So a week shift at 1× is a regular shift at 2.2× (2.8× on the double).
- `isPaused` (ui.js:2767) counts the menu, modals, event cards and the rotate prompt. It doesn't count an open patient sheet.
- The pause menu makes `.app` inert (ui.js:2760). So nothing can be done while paused.

**How I checked it**
- `load.js` is my own harness, not the reviewer's. The doctor bot and the board bot share a budget of actions per real minute. Real time is game minutes ÷ (0.4 × 60 × pace). Two seeds; accuracy 0.9.

| Level | Unlimited (actions/min used) | 25/min: Flow | 15/min: Flow |
|---|---|---|---|
| Manic Monday (regular) | 31 to 34; 2 to 3★ | 83 to 98; 2★ | 27 to 49; 1★ |
| Monday (w8) | 65 to 71 | 53 to 56; 1★ | **19 to 26** (collapse) |
| Friday (hell) | 84 to 92 | **18 to 27** (collapse) | **13 to 16** |
| The double (w16) | not run | **9 to 10** (collapse); still 17 to 25 at 40/min | not run |

- With `pace` set to 1.0, Monday and Friday at 25 a minute keep Flow at 73 to 98. The double still falls (45 to 76 at 25 a minute, 15 to 17 at 15 a minute). At pace 1.3, Friday at 25 a minute gives Flow 48 to 62.
- The bot's "action" is one decision. A person also has to find the patient and read the card, so these numbers favour the bot.

**Fix**
- Smallest: set `pace` to 1.0 to 1.2 on `w8`, `w8b` and `hell` (8-hour shifts of about 17 to 20 minutes). Re-tune the double separately: pace about 1.3, or 12 hours.
- Or add 0.5× to `SPEEDS` on week shifts.
- Longer term: an "active pause" that stops the clock while a patient sheet is open.
- Re-run `load.js` until 20 to 25 a minute survives Monday. The shift length is the owner's design call. The fix doesn't make the regular levels easier.

## 3. The Payer side: CONFIRMED, High

**What the code does**
- `payScore` (engine.js:158) is 100 − 10 a harm − 40 an EMTALA violation − 10 a flagged audit, with no floor per harm. It is capped at `mdScores().clinical + 15`. That clinical score is null when nobody is directed, so the cap then doesn't apply.
- `leave` (engine.js:3723) counts the harm.
- `SW_HOURS = [120, 600]` (09:00 to 17:00), one patient at a time, 20 minutes each (engine.js:134). Monday has room for at most 18 social-work visits.
- `payAudit` (engine.js:168) counts only patients who have left.
- Payer is a sixth side in `shapeScore`, the square root of the mean of neighbour products. A 0 there zeroes two of the six products.
- Payer does not end the week. `weekRecord` checks `E.SHAPE` only (ui.js:3453). The warning toast says it does (`weakSides` includes it; ui.js:3474). That is R5.16-05.
- Next has no social-work item. Only the button on the card exists (ui.js:1144).

**How I checked it** (`pay.js`, 3 seeds, unlimited bot, accuracy 0.9)

| Policy | Monday | Friday | The double |
|---|---|---|---|
| Never send social work | avg 67 to 71, Payer 0 to 10 (9 to 11 harms) | 64 to 72, Payer 0 to 10 | 67 to 69, **Payer 0** (19 to 22 harms) |
| Social work for every known uninsured or Medicaid patient | 73 to 75, Payer 20 to 50 (14 to 15 visits, 5 to 8 harms left) | 64 to 79, Payer 0 to 40 | 67 to 68, Payer 0 |
| Hold their discharge until social work is done (until 16:40) | **87 to 90, Payer 100**, Flow 100 | 82 to 86, Payer 90 to 100 (the audit caught 2 of 3) | 71 to 85, Payer 0 to 70 |
| Hold them to the end of the shift | as above | as above | **86 to 91, Payer 100** |
| Do nothing at all | 0★, Payer 60, Flow 6 to 8: the week ends anyway | | |

- Even sending social work to everyone leaves harms on Monday, because the one social worker can't keep up. The only way to Payer 100 is to hold uninsured and Medicaid patients in their beds, and holding costs nothing. The equity audit, built to catch exactly that, misses patients still in a room at the end.
- On the double, every discharge after 17:00 is a harm. The only escape is to keep those patients until 23:00.

**Fix** (the smallest set; the scoring shape is the owner's call)
1. `payAudit`: count patients still in a room at the end, using exam to end of shift.
2. Score harm as a share: `100 × (1 − harm ÷ uninsured-or-Medicaid discharges)`.
3. Don't count a discharge while social work is closed as a harm. Or give the double evening social work, or a "next-day follow-up" choice.
4. Add "Social work before discharge" to Next, and confirm a discharge without it.
5. Also cap Payer when `mdScores().clinical` is null.

## 4. Directing patients and the head-count cap: CONFIRMED / PARTLY, High

**What the code does**
- `SEEN_SOLO` (engine.js:1017) counts heads, whatever their acuity.
- `overallStars` (engine.js:1027) takes the smallest of the averaged-score stars, the head-count cap and `mustCap`.
- `direct` (engine.js:1778) adds `care(+5)` per patient, plus 5 for a fast ESI 1 to 2. That is the only credit for more directing. The Clinical side is the mean over directed patients, so each extra patient is one more chance to lose points. Above the cap, more directing scores nothing.

**How I checked it**
- `dir.js` uses my own policy switch in the bot (sickest first, nobody, or ESI 4 to 5 only up to the cap). 3 seeds per level.

| Policy (accuracy 0.99) | Manic Monday | Full Moon Friday |
|---|---|---|
| Sickest first, 2 at a time (66 to 85 directed) | 3★, avg 86 to 88 | 2 to 3★, avg 83 to 86 |
| Nobody | 0★, avg 87 to 88 | 0★, avg 84 to 86 |
| ESI 4 to 5 only, exactly to the cap (11 or 8) | **3★, avg 87 to 88** | **2 to 3★, avg 83 to 85** |

- At accuracy 0.9 the pattern is the same. Friday: sickest first gives 2★ (avg 79 to 81), easy only gives 2★ (78 to 79), nobody gives 0★ (81 to 83).
- So directing seven to ten times as many patients, all of the sickest, earns nothing over eight ankle sprains.
- "Directing nobody beats directing everyone" is true of the average only. The cap still gives 0 stars. That part is PARTLY.

**Severity:** High. The scoring makes the game's central verb a quota best spent on the easiest patients.

**Fix**
- Weight the cap by acuity, so `seen` counts ESI 1 as 3, ESI 2 as 2, ESI 3 as 1, and ESI 4 to 5 as 0.5. Keep the owner's thresholds.
- Show the mix on the summary.
- Optional: a small Clinical credit per cleanly handled ESI 1 to 2.
- This changes golden. The owner set the cap numbers but not the weighting, so he should approve.

## 5. Orientation teaches the old two-role game: CONFIRMED, High

**What the code does**
- `STEPS` (ui.js:1911) opens: "Today you learn to be the **charge nurse**".
- `STEPS_MD` (ui.js:2060 to 2068) says "The **charge nurse** runs beds and nurses", "You’re **Dr. Patel**", and "Four scores grade **your own calls**: Clinical, Diagnoses, Radio, Legal".
- Neither list mentions Direct their care, the score shape or the Payer side. In lines 1911 to 2200 I found no match for "shape" or "pentagon". "Direct" appears only as "medical direction".
- The first-shift card (ui.js:2750) and How to play (ui.js:1781) are the only places that teach Direct their care.
- The recap after the first shift (ui.js:3549) sends the player to "Orientation teaches the board step by step".

**How I checked it:** I read the code and grepped both step lists.

**Fix:** Add a one-mode Orientation chapter (the third part, using the existing coach engine): room a patient, give them a provider, **Direct their care** before the exam, write orders, call the diagnosis and the disposition, sign an ECG, then read the shape (and Payer, on the week). Retitle part 2 "the doctor's calls" and drop "the charge nurse runs beds". M effort; no design decision needed.

## 6. 3D labels too small on a phone: CONFIRMED, High

**What the code does**
- `compactLabel` (src3d/map3d.js:542): the sprite is `max(16, min(30, roomPx × 0.55))` CSS px tall for a 72-unit canvas. The room number is drawn at font 20 (15 for three characters). The ESI digit is font 19.
- Hallway and chair spots pass `roomPx × 0.7`.
- Pod signs: 15 px for 42 units, font 22 (line 500). Staff tags: 14 px for 42 units, font 25 (line 514). Patient ESI dots: 13 px for 44 units, font 24 (line 523).
- `sizeSprites` (line 99): `big` is 1 at a canvas under 520 px tall.
- Line 482: zoomed out, a room with no icon and no name gets no badge at all.

**How I checked it**
- `lbl.py`, 844x390, device pixel ratio 2. The 3D canvas is 695x342. A room measures 40 px (`OCUI.mapRect`), which matches `roomPx = 3.8 × pxPerM` with pxPerM about 10.5 from `fitDist`.
- So a room badge is 22 px tall. The number is **6.1 px** (4.6 px for "FT1" or "Ch3"). The ESI digit is 5.8 px. An H spot's badge is 16 px, so its text is 4.4 px. A pod sign is 7.9 px and a staff tag 8.3 px, as reported.
- At 390x844 (`big` 1.31, room 24 px): the number is 5.8 px.
- At 1440x900 (room 89 px): legible.
- Screenshots `lbl-844x390.png` and `placing.png`: empty rooms and the green rooms offered for placement show no number. "Next · Room 5" points at a 6 px "5".

**Fix:** Compute each sprite's height from a text floor: `px = max(px, 12 × 72 ÷ font)` for the number. Draw the number on every room, including empty and green ones (drop the `!near` skip at line 482 for the number). Put a dark ring on ESI 2 and 4 dots. Add a 3D size check to `tap_test.py`.

## 7. Hallway beds are tiny 3D targets: CONFIRMED, High

**What the code does**
- `roomAtGround` (src3d/map3d.js:642): a hallway bed is ±1.3 m × ±0.6 m. At 10.5 px/m that is about 27 × 13 px on screen.
- `find` (line 648): the nearest marker wins, with no "Which one?". Room badges take taps within 34 px.
- The hallway beds aren't tinted while placing.

**How I checked it**
- `taps.py`, 844x390, real CDP touches, with a triaged walk-in selected for placement:

| Target | Centre | 8 px left or right | 8 px up | 8 px down | 12 px up | 12 px down |
|---|---|---|---|---|---|---|
| H1 | H1 | H1 | nothing | opens a staff card | **Room 3** | staff card |
| H2 | H2 | H2 | nothing | staff card | **Room 4** | staff card |
| H3 | H3 | H3 | nothing | staff card | **Room 11** | staff card |
| H4 | H4 | H4 | nothing | staff card | **Room 12** | staff card |

- The vertical tolerance is about ±6 px. A finger 12 px high puts the patient in the room above, silently.
- The chair taps were refused ("Chairs are for patients a provider has already seen"), so they don't test placement. I set the chair cases aside.
- `placing.png`: the green rooms are tinted. H1 to H4 stay grey, with labels about 4 px tall.

**Fix:** In `find`, while a patient is selected for placement, consider only valid placement targets, and give H spots a 44 px screen box. If two valid targets are within 22 px, open the existing Which one? sheet. Tint free hallway beds green. Extend `tap_test.py` to the 3D floor (±15 px around every room and H spot).

## 8. Invisible keyboard focus on the hidden flat layer: CONFIRMED, Medium

**What the code does**
- map.js:631: each `#mRooms > g` has `role="button" tabindex="0"`.
- style.css:517: `#map.three > svg.floor { opacity: 0; pointer-events: none; }`.
- No focus handler rings the 3D room (`mapFocus` serves the coach only).
- The canvas (src3d/map3d.js:766) has no role and no label, and `tabIndex` is −1.

**How I checked it**
- `tab.py` at 1440x900 on the 3D floor, 80 Tabs from the body. **38** stops land on `mroom-R1` … `mroom-C6`, and every one has an effective opacity of 0.
- The canvas reads `[role null, aria-label null, tabIndex -1]`.

**Severity:** Medium, not High. The stops work (screen readers announce "Resus 1. Clean", and Enter opens it), keyboard shortcuts exist, and the list board is the accessible fallback. But a sighted keyboard user gets no visible focus for 38 presses (WCAG 2.4.7). That is a real failure on the desktop layout the v0.46 pass added.

**Fix:** On `focusin` of an `mroom-*`, call `OC3D.spot('focus', [id])` (the preceptor's ring) and pan to it. Clear it on `focusout`. Or make the rooms one roving-tabindex group. Give the canvas `role="img"` and an `aria-label` that points to the list board. Add a `keys_test.py` case with `oc-flat = '0'`.

## 9. The week's HUD and the sides that end the week: PARTLY, Medium

**What the code does**
- ui.js:466 to 471: the one-mode HUD shows `mdScores().clinical` as "Clinical". The shape's Clinical side is the mean of clinical, diagnoses and radio (`shapeParts`, engine.js:992). There is no Payer pill.
- Legal has the live risk meter, while the side is 100 − peak.
- **Payer does not end the week.** `weekRecord` (ui.js:3453) checks `E.SHAPE`, which excludes payer. So the reviewer's "Payer reached 0%, enough to end the week" is wrong.
- The warning toast (ui.js:3474) does name Payer and say it ends the week. That is R5.16-05's contradiction, not a HUD gap.

**How I checked it**
- An engine run of Monday (bot at 0.8, two seeds), sampled hourly. The pill and the side differ by 50 points at 07:30 (radio 0, before `weekWatch` starts at the first hour), then by 2 to 8 points (pill 90 to 96 against side 84 to 92).
- Payer fell from 100 to 10 and to 20 with nothing on the HUD. It only affects the score, not the end of the week.

**Severity:** Medium. The real gaps are a missing Payer indicator (it weighs on the score through two of six products) and a Clinical pill that isn't the side. Neither ends a week unannounced, because the side ending the week tracks the pill within a few points after the first hour.

**Fix:** In one mode, show `shapeParts().clinical` in the Clinical pill. Add a Payer pill on week shifts. Tone any side under `WARN`. Log the week warning in Events. Fix the toast per R5.16-05 (don't say Payer ends the week, or make it end the week).

## 10. `cb_tester_check` trusts the claims: CONFIRMED, Medium

**What the code does**
- supabase/migrations/20261202120000_codeblack_google_gate.sql:46 to 50: Google is `app_metadata.provider = 'google'` or `'google' ∈ app_metadata.providers`. The tester row is matched on `lower(jwt.email)`. Neither is the Google identity of this session.
- The header comment (line 10) promises "not an email-and-password account with the same address".

**How I checked it**
- `run.sh` passed all of its checks (exit 0). With `KEEP=1` I restarted the kept cluster, turned the gate on, added a tester and an owner row, and called the function as `authenticated` with these claims:
  1. Password session (`amr` password), `providers ["email","google"]`, tester email: `{"ok": true}`.
  2. Password session, `providers ["email"]`: `not_tester`. This is the only case the repo test covers.
  3. Google account whose email claim is the owner's, `aal2` from its own TOTP: `{"ok": true}`.
  4. `anon`: `signed_out`.
- I deleted the throwaway cluster afterwards.

**Severity:** Medium, as reported. Case 1 needs the tester's own account. Case 3 needs Supabase to let a user change their email without confirmation (the project's settings aren't in the repo). Hardening was rejected and the gate goes at launch. But the function doesn't do what its own comment says. The migration isn't applied, so the fix costs nothing in migration history.

**Fix:** Match the tester on the caller's Google identity: `exists (select 1 from auth.identities i where i.user_id = auth.uid() and i.provider = 'google' and lower(i.identity_data->>'email') = t.email)`. Optionally also require `oauth` in `amr`. Add an `auth.identities` stand-in to `stubs.sql`, plus `privacy_test.sql` cases for a linked password session and a changed email claim. Edit the unapplied migration in place and regenerate `fingerprint.json`. The live database change needs the owner's approval, as always.
