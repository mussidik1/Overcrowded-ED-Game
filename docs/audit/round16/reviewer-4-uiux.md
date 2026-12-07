# Reviewer 4: UI/UX and accessibility, phone first (round 16, v0.36.1..v0.54.0, commit 21e121a)

## 1. Verdict

**Do not ship to main yet.** The headline of this range is "the 3D floor is the floor plan". On a sideways phone it isn't readable or tappable enough to be the only floor:
- At the default zoom, room numbers on the 3D badges are about 4 px tall. Pod signs and staff tags are about 8 px.
- Hallway beds and chairs are 17 x 17 px targets. Miss a hallway bed by 12 px and the patient goes into the exam room above it.
- A keyboard user tabs through 38 invisible rooms on the hidden flat layer. Focus never shows.

The week has its own problem. The HUD doesn't show the score that ends the week. The pill labelled Clinical isn't the summary's Clinical side, and Payer isn't on screen at all.

All four are fixable in the 3D label code, the hit test and the HUD. None needs a redesign.

## 2. Score: 4/10

What's good:
- The summary's pentagon is clear and has a full `aria-label`.
- The week box, the card pick and Credentials fit 390 px with no sideways scroll.
- Reduced motion turns off every CSS animation (the global rule at `style.css:435`).
- The gate's code field is right: `inputmode=numeric`, `autocomplete=one-time-code`, an aria-label, 48 px tall, focused on load.
- Round 15's ECG fixes hold: the viewer clipping, the lesson card max-height, and tap-to-enlarge in the lesson and the summary.
- Rubik and Cardo are split cleanly: controls and numbers in Rubik, reading text in Cardo.
- No page errors in any run.

## 3. Findings, worst first

How I tested:
- **Build and server:** the committed build at `21e121a` (HEAD has the same tree), copied to `scratchpad/r16/r4/site/` and served with `python3 -m http.server`.
- **Browser:** Playwright with Chromium 1243 at 390x844, 844x390 and 820x1180 (`is_mobile`, touch, real CDP touch events), and at 1440x900 with a mouse. Software GL.
- **Player mode:** `oc-flat = '0'` throughout, so this is what players get. The 3D floor was ready within 2 s.
- **Gate:** network stubbed as in `test/gate_test.py`, with every other request aborted. Nothing reached supabase.co or edcodeblack.com.
- **Files:** scripts `t1.py` to `t15.py` and screenshots in `scratchpad/r16/r4/shots/`. Every path below is relative to `scratchpad/r16/r4/`.

### R4.16-01 · High · Room numbers and badge text on the 3D floor are 3 to 8 px at the default zoom on a phone
- **Where:** `src3d/map3d.js:543-551` (`compactLabel`), `:502` (pod signs), `:516` (staff tags), `:524` (patient ESI dots), `:101` (`big` is 1 at a 390 px-tall screen), `:482` (an empty clean room gets no badge at all when zoomed out).
- **What's wrong:**
  - The floor opens zoomed out ("far"). Each label is a sprite of fixed CSS height, with text drawn into it at a fraction of that height:
    - room badge: sprite `max(16, …)` px for a 72-unit canvas, number in font 20, or 15 for three characters. That's **4.4 px**; "Ch3" and "FT1" are **3.3 px**.
    - ESI digit on a room badge: 19/72 × 16 = **4.2 px**.
    - pod sign ("A 1–4 · 4/4"): 22/42 × 15 = **7.9 px**.
    - staff tag ("RN", "MD"): 25/42 × 14 = **8.3 px**.
    - patient ESI dot: 24/44 × 13 = **7.1 px**, and ESI 2 and 4 are white on orange or green at 3.3:1 and 3.2:1.
  - An empty clean room has no badge, so no number at all. Neither does a green room offered while placing a patient. The floor's room numbers baked into the model are a few pixels of grey.
  - The game tells the player where to go by room number: "Next · Room 5", "Room 3 is occupied", "Bedding Tap T.: tap a green room". On a sideways phone at the default zoom, the player can't find Room 5.
  - The 12 px rule the project holds the flat floor to (`fz()`, `FS12`, `tap_test.py`) was never applied to the 3D labels. This floor is now the only one.
- **How verified:**
  - Measured from the code above. At 844x390, the DOM text audit of the 3D view finds nothing because the labels are canvas sprites.
  - Screenshots: `shots/l-3d-busy.png`, the 3x crop `shots/l-3d-busy-crop.png`, and `shots/l-placing.png` at device pixel ratio 3. In the last one, no green room shows a number, and H1 to H4 are faint grey letters about 4 px tall.
  - At 1440x900, `big` = 1.73 and the badges become legible (`shots/d-tab30.png`), so this is a phone problem.
- **Fix:**
  - Give every label a floor of 12 CSS px for its text: compute the sprite height from the text, not the text from the sprite.
  - Always draw the room number, even on an empty room when zoomed out. While placing, show it on every green room.
  - Use ESI dots with a dark ring, or dark text on ESI 2 and 4.
  - Add a 3D check to `tap_test.py`: sprite px × font fraction ≥ 12 at 844x390.
- **Effort:** M.

### R4.16-02 · High · Hallway beds and chairs are 17 x 17 px targets on a sideways phone, and a near miss puts the patient in the wrong room
- **Where:** `src3d/map3d.js:641-645` (`roomAtGround`: a hallway bed is ±1.3 m × ±0.6 m, a chair ±0.7 m × ±0.8 m) and `:648-662` (`find`: nearest staff or patient within 26 px wins; no ambiguity check, no "Which one?").
- **What's wrong:**
  - With a waiting patient selected for placement, I sent real touch taps at the centre of each hallway bed and chair, and 12 to 14 px off it.
  - Results at 844x390, targets 17 x 17 px (`OCUI.mapRect`):

| Target | Centre | 12 px up | 12 px right | 12 px down |
|---|---|---|---|---|
| H1 | placed in H1 | **placed in Room 3** | H1 | opens a nurse's card |
| H2 | H2 | **placed in Room 4** | H2 | opens a nurse's card |
| H3 | H3 | **placed in Room 11** | H3 | opens a nurse's card |
| Chair 2 / Chair 5 | refusal toast | nothing happens | nothing | nothing |

  - At 820x1180 (22 px targets), 14 px right of H3 put the patient in **Room 11**, and 14 px up gave "Room 3 is occupied".
  - At 1440x900 the targets are 37 px.
  - The flat floor had the 44 px rule and the "Which one?" sheet (R4.15-02). The 3D floor, now the only one, has neither: nearest wins silently. A misplaced patient costs a Move bed, a cleaning and minutes.
  - Hallway beds that accept the patient aren't tinted green while placing (`shots/l-placing.png`). Only the rooms are, so the prompt "tap a green room" hides them.
- **How verified:** `t12.py` output, quoted above. Screenshots `shots/l-taps.png`, `shots/l-taps-crop.png`, `shots/l-placing.png`.
- **Fix:**
  - In `find`, give small spots (H, C) a 44 px screen box.
  - While `U.sel` is set, consider only valid placement targets.
  - When two candidates are within 22 px, open the existing "Which one?" sheet.
  - Tint valid hallway beds and chairs green.
  - Extend `tap_test.py` to the 3D floor: real taps at centre ±15 px on every room, H and C.
- **Effort:** M.

### R4.16-03 · High · Keyboard focus walks through 38 invisible rooms, and the 3D floor has no accessible name
- **Where:** `src/map.js:615` (`#mRooms > g`, each `role="button" tabindex="0"`), `src/style.css:517` (`#map.three > svg.floor { opacity: 0; pointer-events: none; }`). The canvas `canvas.floor3d` has no role or label and `tabIndex -1`.
- **What's wrong:**
  - At 1440x900, after Beds, the next 38 Tab stops are `mroom-R1` … `mroom-C4` in the hidden flat SVG. Every one has computed opacity 0, so the focus ring can't show.
  - They sit at the flat floor's coordinates, not where the 3D rooms are drawn.
  - A keyboard player loses their place for 38 presses on every pass through the page. The arrow-key and WASD pan doesn't help them reach a room.
  - A screen reader announces "Room 17. Clean" for an element that isn't on screen, which is useful. A sighted keyboard user, though, gets no visible focus (WCAG 2.4.7).
- **How verified:** `t15.py` tab trace (opacity 0 on every `g`). Screenshot `shots/d-tab30.png`: focus is on Room 17 and nothing on screen shows it.
- **Fix:**
  - On `focus` of an `mroom-*`, ring its 3D stand-in with `OC3D.spot` (the preceptor's ring code already does this) and pan to it.
  - Or move the 38 stops behind one roving-tabindex group: arrows move between rooms, Tab leaves.
  - Give the canvas `role="img"` and `aria-label="Floor plan (3D). Use the list board for a screen reader."`.
  - Add a keyboard check to `keys_test.py` with `oc-flat = '0'`.
- **Effort:** M.

### R4.16-04 · High · In a week, the HUD doesn't show the score that ends the week
- **Where:**
  - `src/ui.js:468-471`: the solo HUD shows `mdScores().clinical` as "Clinical", and four pills with no Payer.
  - `src/engine.js` `shapeParts`: the shape's Clinical is the mean of clinical, dx and radio, plus `payer`.
  - `weakSides` and `src/ui.js:3471-3475` (`weekWatch`: one toast per side, shown for 4.2 s).
- **What's wrong:** The week collapses when a shape side ends under 40%. During the shift:
  - **The Clinical pill isn't the Clinical side.** Monday, autoplay at 80% accuracy (`t8.py`):

| Clock | Pill "Clinical" | Shape Clinical (ends the week) | Payer |
|---|---|---|---|
| 07:50 | 100% | **50%** (radio 0) | 100% |
| 09:32 | 88% | 79% | 100% |
| 11:14 | 93% | 76% | **30%** |
| 13:48 | 88% | 81% | **0%** |

  - **Payer has no indicator in the shift at all.** It reached 0%, enough to end the week, while the four pills read 86%, 88%, 99% and 74%.
  - **The one warning contradicts the screen.** It's a toast that disappears after a few seconds. With no patient directed yet, it said "Week warning: Clinical is at 0%" while the Clinical pill showed "—" (`shots/l-weekwarn.png`; the radio's 0% made the side 0). It's shown once per side, and often under a card that opens at the same moment, as in that screenshot.
  - The player learns the truth on the summary, when the week is already over.
- **How verified:** `t8.py` (table above), `t7.py` and `shots/l-weekwarn.png`. Week menu copy: `shots/p-title-week.png`.
- **Fix:**
  - In a solo shift, make the Clinical pill show `shapeParts().clinical` (the summary's number), or rename it.
  - In week shifts, add a fifth pill, Payer.
  - Colour any pill under `WARN` and mark it under `COLLAPSE`.
  - Keep the warning in the Events list and on the pill, not only in a toast.
  - Have `week_test.py` assert that the pill and shape values match.
- **Effort:** S to M.

### R4.16-05 · Medium · The 3D "something to do" badges swell and shake even with reduced motion
- **Where:** `src3d/map3d.js:535-540` (`nudge`). `CALM` (`:93`) gates only the pop-in (`:88`).
- **What's wrong:** Every badge that needs the player pulses by ±6% continuously and gives a 16% swell with a rotation shake every 2.2 s. With `prefers-reduced-motion: reduce` it keeps doing it. CLAUDE.md says motion is "all off with reduced motion (`CALM`)". The flat floor's shake was disabled under reduced motion (`style.css:768-771`), so this is a regression.
- **How verified:** Code read. `t15.py` ran at 1440x900 with `reduced_motion='reduce'`. CSS animations stopped, the 3D floor loop didn't, and the badges kept changing size between frames.
- **Fix:** `if (CALM) { l.s.material.rotation = 0; return; }` at the top of `nudge`, after a static emphasis such as a thicker edge.
- **Effort:** S.

### R4.16-06 · Medium · The week's card pick is one tap, can't be undone, and comes before the shift's result
- **Where:** `src/ui.js:3263-3265` (`ACT.weekCard`) and `:3460-3468` (`weekBoxHTML`; the week box is the first thing on the summary, `:3556`).
- **What's wrong:**
  - The card holds for the rest of the week, and a tap on any of the four tiles commits it at once. There's no selected state, no confirm and no undo.
  - On a phone the tiles sit inside the summary's scroller. A tap to stop a fling lands on a tile, and the choice is made.
  - The box asks for the pick above the pentagon and the reasons, before the player has read what went wrong.
- **How verified:** `t6.py`, `shots/l-wkrep-0.png` and `shots/l-wkcards.png`. After one click the tiles are gone and "Your cards: Travel nurse" shows.
- **Fix:** A tap selects (`aria-pressed`); Next shift confirms. Or put the pick after the shape. Keep the focus move to Next shift.
- **Effort:** S.

### R4.16-07 · Medium · The ten new lessons don't explain their own words
- **Where:** `src/ui.js:2279-2285` (the case lesson template: step 2 is the case's `pearl` only), the `GLOSS` list (`src/ui.js` around 1500 to 1720), and the v0.53 cases in `src/engine.js:5476-5560`.
- **What's wrong:**
  - The design rule is that a lay person must be able to learn every term.
  - **c_tension** (`shots/l-tension-0.png` to `-4.png`) never says what a tension pneumothorax is. It uses "trachea pushed to the right", "decompress", "chest tube" and "the 4th or 5th space in the side of the chest" with no gloss.
  - Step 2 says "Low pressure, low oxygen", but step 1 shows no vitals.
  - Of the ten new conditions, only Tension pneumothorax is in Words. Epidural hematoma, thyroid storm, adrenal crisis, heat stroke, hypothermia, angioedema, eclampsia, beta-blocker overdose and acute chest syndrome are missing, along with goiter, trachea and chest tube.
  - Step 3 reads "Order **nothing first**: the **exam** decides", which is clumsy.
- **How verified:** `t14.py` (the text of all 5 steps quoted in the run log), and grep over `GLOSS`.
- **Fix:**
  - Add a `plain` line per case ("Air trapped around a lung, squeezing it and the heart") and show it on step 1.
  - Add the ten conditions and their key words to Words.
  - Have `lintCases` require a `plain`.
- **Effort:** S to M.

### R4.16-08 · Medium · A patient waiting on a full unit shows "bed in 16666664h58"
- **Where:** `src/ui.js:866` (`board: … · bed in <span data-cd="${p.due}">`) with `p.due` at the engine's "never" value (1e9 minutes).
- **What's wrong:** On a week shift, Thi G. was admitted to psych with Psych 6/6 full. The card read "Waiting for a Psych bed. Psych is 6/6 full" and, a few lines down, "Plan: Admitted to the psych unit · bed in **16666664h58**".
- **How verified:** `t6.py` run log, from the patient sheet text at 844x390.
- **Fix:** When `p.due` is past the shift end, say "no bed yet". Check `data-cd` for non-finite or absurd values.
- **Effort:** S.

### R4.16-09 · Medium · The sign-in gate: no privacy notice before Google, a dead end, and buttons that don't look like buttons
- **Where:** `src/ui.js:3951-3958` (`card`, `offline`), `:3959` (`signIn`), `:3998` (`not_tester`), `src/style.css:703-713`.
- **What's wrong:**
  - The front page is the name, "In private testing." and Sign in with Google. There's no link to the privacy notice or any word on what the game keeps (the email, by Google). That notice is the one CLAUDE.md says promises deletion at launch, and it's behind the gate.
  - A Google account not on the list gets "…isn't on the tester list." and nothing else: no contact and no next step.
  - "Try again" (offline) and "Use another account" are `.big` buttons with no fill or border on the dark page. They read as plain bold text (`shots/p-gate-stranger.png`, `shots/l-gate-down.png`). "Try again" also sits above the message it answers.
  - The red "EMERGENCY DEPARTMENT" kicker is #C8243A on #1B2230: 2.86:1 at about 12 px (AA needs 4.5).
- **How verified:** `t10.py` at 390x844 and 844x390. Screenshots `shots/p-gate.png`, `shots/l-gate.png`, `shots/p-gate-qr.png`, `shots/p-gate-stranger.png`, `shots/l-gate-down.png`.
- **Fix:**
  - Add a "Privacy" link under the button that opens the notice (it's static text).
  - On "not on the list", add "Ask the person who invited you."
  - Style the gate's secondary buttons with a white 2 px border.
  - Put the message above the action.
  - Use #FF7A8A for the kicker on dark.
- **Effort:** S.

### R4.16-10 · Low · Players still see the flat floor: behind the menu and while 3D loads
- **Where:** `src/map.js:585-586` (`use3d`: no 3D on the title until `OC3D` exists) and `:617-618`. The comment at `:582` ("If WebGL or the files are missing, the flat map shows as before") is stale.
- **What's wrong:**
  - A fresh player's first screen has the flat SVG floor blurred behind the menu, at every size (`shots/d-title.png`, `shots/p-title.png`).
  - In a shift, the flat floor is drawn and playable under "Loading the 3D floor…" until 3D is ready. Then it vanishes and the layout changes under the finger.
  - v0.54 says "the flat floor is gone for players".
- **How verified:** Screenshots above, and `use3d` read.
- **Fix:** Behind the title, show the list board or a still image. During load, hide the flat layer (opacity 0 with the loading chip) or show the list.
- **Effort:** S.

### R4.16-11 · Low · "Where your points came from" lists a raw key, "boxn"
- **Where:** `src/ui.js:3553` (`LED` has `box` but not `boxn`). `src/engine.js:4327,4333` books The Box to `boxn` when `G.mode === 'md'`, which since v0.42 is every shift.
- **What's wrong:** The summary lists "The Box +180" and, below it, "boxn +15".
- **How verified:** `shots/p-rep-4.png`.
- **Fix:** `boxn: 'The Box (medical direction)'`, or fold it into `box` for solo shifts.
- **Effort:** S.

### R4.16-12 · Low · The score labels vanish whenever a message is up
- **Where:** `src/style.css:530-531` and `:578-585`.
- **What's wrong:** On the floor plan, any toast hides Patients, Clinical, Flow and Staff. The top bar becomes four bare numbers ("87%", "–", "100%", "79%"), as in `shots/l-3d-busy.png` and `shots/l-weekwarn.png`. Messages are up most of a busy shift, and a new player can't tell which number is which. In a week it matters more (R4.16-04).
- **Fix:** Keep the 12 px short labels (`data-s`) under the numbers and narrow the message instead. Or put the message below the bar.
- **Effort:** S.

### R4.16-13 · Low · The insurance words aren't in Words, and they're US-only
- **Where:** `src/engine.js:132` (`PAYERS`) and the `GLOSS` list. EMTALA and Social work are glossed; Medicare, Medicaid, VA, Workers' comp, Commercial and "equity audit" aren't.
- **What's wrong:** A nursing student outside the US, or a lay person, sees "Medicaid" on a chip and a harm for sending them home without social work, with no explanation. The project's "not Maryland-centric" spirit argues for at least a gloss.
- **Fix:** Add a one-line gloss each to Words. Show "(low-income public insurance)" under the chip when Plain words is on.
- **Effort:** S.

### R4.16-14 · Low · On the week screen, the three day rows look like buttons and do nothing
- **Where:** `src/ui.js:3366` (`<div class="lvl week-day">`) and `src/style.css` (`.lvl.week-day { cursor: default; }` only).
- **What's wrong:** Monday, Wednesday and Friday have the same rounded frame, coloured dot and dark "press" bottom border as the tappable level rows. Tapping them does nothing (`shots/p-title-week.png`).
- **Fix:** Drop the border and shadow (a plain list with dots), or make them open the day's details.
- **Effort:** S.

### R4.16-15 · Low · The Depth setting cycles in an odd order and moves the rows under the finger
- **Where:** `src/ui.js:3369` (`set('depth', …)`, `Plain words` only on Standard).
- **What's wrong:**
  - From Standard, one tap gives Clinician, the next Story. Getting from Story to Clinician takes two taps through Standard.
  - Each change adds or removes the Plain words row, so Full screen jumps up or down under the thumb.
  - The tip "a must-not-miss harm caps the shift at one star" uses a term defined nowhere a new player looks.
- **How verified:** `t9.py`, `shots/p-depth0.png` to `-2.png`.
- **Fix:** Use a three-way segmented control (Story · Standard · Clinician). Keep the Plain words row and disable it with "(set by depth)". Gloss "must-not-miss".
- **Effort:** S.

### R4.16-16 · Low · The summary still doesn't take focus (R4.15-16, open)
- **Where:** the report scene (`showReport`).
- **What's wrong:** At the end of a shift, `document.activeElement` is `<body>` at both phone sizes. A screen reader isn't moved to "Shift summary", and the first Tab lands on the recap's Orientation button.
- **How verified:** `t4.py` ("active mapmode msgover", which is body's class).
- **Fix:** Focus the `h2` (`tabindex="-1"`) on render.
- **Effort:** S.

### R4.16-17 · Low · The summary's words contradict its numbers
- **Where:** `src/ui.js:3673` (M&M empty text) and the verdict line.
- **What's wrong:**
  - One Rush showed "2 cath lab activations for no STEMI" and, two sections later, "Nothing went badly wrong this shift. Take the win."
  - Another gave three stars with "M&M · your worst moments: Jim H. went home with large vessel occlusion stroke" (`shots/p-rep-1.png`). The star logic is R5's and R6's call.
  - For the reader, these two lines on one page undercut each other.
- **Fix:** Have the M&M empty text check the ECG and cath errors. Name the worst moment in the verdict when stars are 3.
- **Effort:** S.

### R4.16-18 · Nitpick · "Beds upstairs" in the patient card is a 73 x 18 px button
- **Where:** the board line in the patient sheet (`data-act="bedsOpen"`).
- **What's wrong:** It's inline in a sentence, so it's arguably exempt from the 44 px rule, but it's the only way into the bed list from the card.
- **Fix:** Pad it to 44 px tall.

### R4.16-19 · Nitpick · The radio squelch skips the limiter
- **Where:** `src/ui.js:226` (`radioBurst` connects to `audio.destination`, not `bus()`).
- **What's wrong:** CLAUDE.md says every sound goes through `bus()`.

### R4.16-20 · Nitpick · Paused on the floor plan, the menu button goes blank
- **Where:** `src/style.css:52` (`.hb.on { color: var(--ink) }`) against `:537` (`body.mapmode #btnPause { background: var(--frame) }`).
- **What's wrong:** Dark ink on a dark frame: the hamburger icon disappears (`shots/l-wk-sheet.png`, top right).

### R4.16-21 · Nitpick · Small credibility slips
- A Vietnamese name with a Russian interpreter ("Thi G.").
- "Beds: ICU 8/10" is in Cardo while the chips beside it are in Rubik.
- The title row says the week is "three short shifts". The double, a fourth shift, appears only after Friday.

## Summary of counts

| Severity | Count | Findings |
|---|---|---|
| Critical | 0 | |
| High | 4 | 01 3D labels 3–8 px on a phone; 02 hallway beds and chairs 17 px, misses misplace patients; 03 keyboard focus in the invisible layer; 04 the week's HUD hides the deciding scores |
| Medium | 5 | 05, 06, 07, 08, 09 |
| Low | 8 | 10, 11, 12, 13, 14, 15, 16, 17 |
| Nitpick | 4 | 18, 19, 20, 21 |
