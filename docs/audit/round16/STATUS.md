# Round 16: status

Scope: v0.47.0 to v0.54.0 (79b6da4..21e121a). Six reviewers (R1 to R6), then a verifier on every Critical and High (`verification.md`). Fixed in v0.55.0 on `claude/sleepy-rubin-jot35n`, merged into `3d`. `main` waits for the owner's Google setup (see CLAUDE.md, "Gate").

Counts: 0 Critical. 9 High reported; the verifier confirmed 7 and moved R4.16-03 and R4.16-04 to Medium.

## High (verified)

| Finding | What | Status |
|---|---|---|
| R6.16-01 | Intubation scored as unneeded in a head bleed and angioedema | **Fixed.** `AIRWAY_CASES`, `airwayOk`; edh lists `intub`. rules28. |
| R5.16-01 | The week too fast to play | **Fixed in part.** Week shifts start at ½× (½× to 4×). The verifier judged the double still hard at ½×; its pace is the owner's call. |
| R5.16-02 | Payer is busywork; holding patients is free | **Fixed.** Payer is a share of at-risk discharges, not a count; after-hours discharges don't count; the audit counts patients still held at the end. rules26. Open: a "Social work before discharge" Next hint. |
| R5.16-03 | Directing patients is a liability above the star cap | **Open: the owner's call.** The fix (acuity-weighted `SEEN_SOLO`) changes his star numbers. |
| R5.16-04 | Orientation teaches the old two-role game | **Fixed.** Part 2 says how the one-mode shift works; a fourth chapter, Your real shift. train_test (`CHAPTER=4`). |
| R4.16-01 | 3D labels 3 to 8 px | **Fixed.** Every badge's smallest text is 12 CSS px or more; every room is numbered zoomed out; dark ESI digits on 2 to 4. cam3d_test (`OC3D._minText`). |
| R4.16-02 | Hallway beds 17 px; a near miss misplaces the patient | **Fixed.** While placing, only places that take the patient answer, within 32 px of their badge; two about as close ask Which one?; ok hallway beds and chairs are green. cam3d_test taps H1 to H4 at the centre and 12 px off. |

## Medium

| Finding | Status |
|---|---|
| R1.16-01 week context in UI globals | Open (architecture; no player-visible bug found beyond R1.16-03). |
| R1.16-02 no WebGL leaves the flat floor | **Fixed.** `D3.failed` set; floor_test serves the build with WebGL stubbed out. |
| R1.16-03 Payer can't end the week | **Fixed.** `weekRecord` uses `E.shapeKeys(S)`. |
| R1.16-04 EMTALA card's patient insured | **Fixed.** Their payer becomes self-pay when the card fires. rules26. |
| R1.16-05 payer follows the arrival counter | **Fixed.** Keyed on the patient's stream key; a return visit keeps its payer. |
| R1.16-06 golden doesn't cover one mode | **Fixed.** Golden plays three one-mode shifts (one a week shift with cards), two stream checks with the payer, and a week save with the EMTALA card open. |
| R1.16-07 old labels in the one-mode game | **Fixed.** Resume keeps the Orientation part; How to play outside a shift is the one-mode help; Share, replace prompt, verdict. |
| R2.16-01 gate privacy before sign-in | **Fixed.** `gatePriv()` on the gate card and in About; stale password line gone. gate_test. |
| R2.16-02 no gate runbook | **Fixed.** supabase/README.md, "The gate: Google sign-in"; CLAUDE.md Backend. |
| R2.16-03 release check blind to the gate | **Fixed.** db_live.js: `cb_tester_check` signed out, Google on while the gate is on, `testers` private. Runs in CI only (this container can't reach supabase.co). |
| R2.16-04 WebKit red on main | **Fixed.** Squeezed HUD pills widened the page to 393 px at 390; tap_test now checks against the phone's width, so Chromium catches it. |
| R2.16-05 SMOKE.md out of date | **Fixed.** One-mode sections, SEEN_SOLO numbers, the shape. |
| R2.16-06 README two-role text | **Fixed.** One "How a shift works" with the board, the doctor's calls, the grade, the week. |
| R2.16-07 release record stops at v0.39 | **Fixed** by labelling spec/RELEASE.md and spec/STATUS.md historical. |
| R3.16-01 `cb_tester_check` trusts the email claim | **Fixed** in the unapplied migration: Google identity in `auth.identities` by `sub`, `amr` must include oauth. db:test. |
| R4.16-03 keyboard focus on hidden rooms (from High) | **Fixed.** A focused room is ringed and brought into view; the canvas has a role and name. cam3d_test. |
| R4.16-04 HUD doesn't show the week's sides (from High) | **Fixed.** The Clinical pill is the shape's side; a Payer pill on week shifts. |
| R4.16-05 badges shake with reduced motion | **Fixed.** |
| R4.16-06 card pick one tap, before the result | **Fixed.** A tap selects (`aria-pressed`, can be changed); Next shift confirms. week_test. |
| R4.16-07 new lessons' words | **Fixed.** Every case lesson says the condition in plain words and shows its vitals; "no test first: the exam decides"; Words adds the nine missing conditions, sickle cell, goiter, trachea, decompress, chest tube. |
| R4.16-08 "bed in 16666664h58" | **Fixed.** "no bed yet". |
| R4.16-09 gate card | **Fixed.** Privacy (R2.16-01); "not on the list" says ask the person who invited you; the message sits above its button; secondary buttons have a white border; the kicker is #FF7A8A. gate_test. |
| R5.16-05 Payer exempt from collapse | **Fixed** with R1.16-03. |
| R5.16-06 Rush rank farm | **By design** for the Rush: in the one-mode game it earns the same per minute as Manic Monday (career_test); the halving was the attending-only game's. The week levels' points per minute are the owner's call; open. |
| R5.16-07 depth changes only the grading | Open (design). |
| R5.16-08 cards barely matter | Open (balance). |
| R5.16-09 breaks lever untaught | **Partly fixed:** the recap tip names breaks. Making breaks a trade-off is open. |
| R5.16-10 new conditions named by their complaint | Open (content; the owner's clinical review). |
| R5.16-11 first shift too hard | **Fixed.** The first shift (Try a five-minute shift) has no call-out and at most 3 held patients; the coverage card explains 1:6, agency and mandate. rules29, depth_test. |
| R5.16-12 neglect barely touches Legal | **Fixed.** In the one-mode game an arrest nobody runs adds legal risk (15 roomed, 10 unroomed). rules29. |
| R5.16-13 directed patient waits all shift | **Fixed** (the reminder): a directed patient waiting 30 game minutes for orders gets one alert. The provider doesn't take over. |
| R5.16-14 EMTALA content | **Partly fixed:** the patient volunteers that they have no insurance (registration doesn't announce it before the exam). Whether the rule is overstated is for the owner's clinical review. |
| R6.16-02 to R6.16-05 | **Fixed** (angioedema key, adrenal potassium, dextrose required, cooling and warming). rules28. |

Lows and Nitpicks: open unless named here. Fixed with the release: package-lock version (R2.16-17), PAST_V comment (R2.16-18), README credits name Rubik (R2.16-20). Fixed in the cleanup:
- R1.16-12, R3.16-07: a damaged stored week is clamped (stars 0 to 3, avg a number, unknown levels dropped); prototype keys are never cards; the summary's legal peak and ECG log are checked. week_test, rules29.
- R2.16-08: the contract file lists `cb_tester_check`; gate_test checks its stub against it; db:test reaches all six functions' errors.
- R2.16-11: lint bans `Math.random` in the engine and covers the `.mjs` tools.
- R3.16-03: the service worker keeps a navigation under `./`, never `/?code=…`.
- R3.16-05: a server "not on the list" or "signed out" withdraws the offline pass.
- R3.16-09: the audio context is suspended after 3 seconds with nothing to play.
- R3.16-10: sign-in asks Google to pick an account (`prompt=select_account`).
- R3.16-15: keyboard shortcuts run inside the crash guard.
- R4.16-11: the summary names "The Box (medical direction)", not "boxn".
- R4.16-14: the week screen's day rows no longer look like buttons.
- R6.16-06: a temperature under 96.8 °F is flagged and shown in the vitals text. rules29.
- R6.16-12: the acute chest syndrome count says "(usual 8.5)".
- R6.16-13: the thyroid storm harm reason doesn't name the organ; rules28 forbids it.

## For the owner

- The gate migration `20261202120000_codeblack_google_gate` is live (applied Dec 7, 2026, the owner's go-ahead, the round-16 text) and its SHA-256 is in `applied.sha256`. The owner's row is in `codeblack.testers`. Left: the Google and Supabase Auth settings (supabase/README.md, "The gate: Google sign-in", steps 1 to 4).
- R5.16-03 needs a decision: weight `SEEN_SOLO` by acuity, or keep the head count.
