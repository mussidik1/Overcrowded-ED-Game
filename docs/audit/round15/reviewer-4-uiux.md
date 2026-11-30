# Reviewer 4: UI/UX and accessibility, phone first (round 15, v0.33.0..v0.36.0, commit 79b6da4)

## 1. Verdict

**Do not ship to main yet.** The ECG work is the headline of this release, and it can't be read where it matters. On a phone in Chrome, the full-screen viewer cuts off leads I, II and III. The ECG lesson draws its tracings at about 1 px per mm and offers no way to zoom. On a sideways phone the lesson's quiz card runs off the bottom of the screen. The new 44 px tap rule also opens a "Which one?" sheet when you tap the exact middle of most staff and provider chips. All four are small fixes.

## 2. Score: 5/10

Some things are good. The repo's own tests pass in this build: `tap_test.py` (441 controls, none under 44 px), `report_test.py` and `ecg_test.py`. Every font is Cardo, including the SVG floor and ECG labels. The reason text in the summary reaches 7.9:1 contrast, and the meter reaches 6:1. The signature buttons are 44 px tall at every size.

## 3. Findings, worst first

How I tested: the frozen copy, `npm run build`, Playwright with Chromium 153 at 390x844, 844x390, 820x1180 (all `is_mobile` with touch) and 1440x900, using `oc-3d=0` (flat floor). The scripts are in `r15/r4/` (`drive.py`, `pick.py`, `pt.py`, `les.py`, `rep.py`, `probe.py`, `zt.py`, `v.py`), and the screenshots are in `r15/r4/shots/`.

### R4.15-01 · High · The ECG viewer hides the first column of leads (I, II, III)
- **Where:** `src/style.css:997` (`#viewer .vw-img { display: grid; place-items: center }`) and `:1209` (`.vw-ecg .vw-img { display: block; overflow: auto }`).
- **What's wrong:** The `.vw-ecg` rule turns the image box into a block box, but `place-items: center` still sets `justify-items: center`. Chromium now applies that to a block child. The 1100 px SVG is centred past the left edge, so it starts at x = -355 at 390x844 and at x = -278 at 844x390. The box's `scrollWidth` is 753, so scrolling can't reach the left part either. The viewer opens on aVR and V1–V3. Leads I, II and III, and aVR and aVL in part, are never visible. A lateral STEMI (I, aVL) can't be read full screen. The code comment ("R5.14-05: starts at lead I … never centred past the left edge") is false in this browser.
- **How verified:** `v.py` showed `{disp: block, ji: 'center', sl: 0, svgL: -355}`, and setting `scrollLeft = -9999` left `svgL` at -355. Screenshot: `shots/390x844-ecgviewer.png`, which shows no lead I/II/III labels. `ecg_test.py` passes because it never checks where the SVG sits.
- **Fix:** add `#viewer.vw-ecg .vw-img { place-items: normal; justify-items: normal; }` (or `margin: 0` plus `justify-self: start` on the SVG). Add a test that the SVG's left edge is at or right of the box's left edge, and that `scrollWidth` equals the SVG width plus padding.
- **Effort:** S.

### R4.15-02 · High · "Which one?" opens on dead-centre taps, very often
- **Where:** `src/map.js:487-505` (`hitAt`) and `src/ui.js:2567` (`mapAct`).
- **What's wrong:** Every small target answers taps anywhere in a 46 px box around it, and any overlap opens the sheet. That includes a finger squarely on one target's own drawing. The direct hit doesn't win; it only sorts first. On a sideways phone the staff and provider chips sit close together, so most taps on them open the sheet.
- **How verified:** In `pt.py` (844x390, Full Moon Friday, 8 snapshots), I tapped the exact centre of every target and counted how many opened the sheet:

| Target | Charge nurse | Attending |
|---|---|---|
| Provider chips | 28 of 31 | 20 of 24 |
| The Box | 7 of 8 | 8 of 8 |
| Staff chips | 59 of 136 | 60 of 128 |
| Unit secretary | 5 of 7 | 6 of 8 |
| Triage select | 3 of 3 | 2 of 2 |
| Door patients | 3 of 26 | 5 of 17 |

  - In `pick.py` at 667x375 (iPhone SE/8 sideways), 33% to 49% of all centre taps opened the sheet, including Chair↔Chair and "Pod A sign ↔ Room 2".
  - `drive.py`, sampling a 6 px grid over the floor, found that 22% of tappable floor area at 844x390 asks and 11.7% at 820x1180.
  - Example: tapping the middle of walk-in "Helen M." gave the list "Helen M. / Triage / The line at the door". The charge nurse does that tap all shift.
- **Fix:**
  - When the element under the finger is itself a target and the finger is inside its drawn shape, act on it. Ask only when the touch lands on none of them but inside two or more 44 px boxes.
  - While a patient is being placed (`U.sel`), leave staff out of the candidates.
  - Make `tap_test.py` assert that a centre tap never asks.
- **Effort:** M.

### R4.15-03 · High · On a sideways phone, the ECG lesson's quiz card runs off the screen
- **Where:** `src/ui.js:2516-2520` (coach card with `.ecg-thumb` plus the two big quiz buttons) and the coach card CSS (no `max-height` or `overflow` for this content).
- **What's wrong:** At 844x390, on steps eg4 to eg6 the card is 377 to 393 px tall in a 390 px viewport. Its top heading ("ECG: IS IT A STEMI? · 5 OF 8") is clipped, and **Exit** and **Words** have their bottoms at y = 409 to 412, off the screen. The card doesn't scroll (`scrollHeight == clientHeight`). Before answering, a player can't leave the lesson or open Words.
- **How verified:** `les.py` output for `844 390 4 eg4` was `card [405,42,280,377]`, buttons `Exit` and `Words` with bottom 409. Screenshot: `shots/les-844-4.png`.
- **Fix:** give `.coach-c` a `max-height: calc(100dvh - top - 8px)` with `overflow: auto`, or put the quiz buttons in the `.cb` row and the ECG in a tap-to-enlarge strip. Add this lesson at 844x390 to `tap_test.py`.
- **Effort:** S.

### R4.15-04 · High · The lesson's ECGs are too small to read, and they can't be zoomed
- **Where:** `src/ui.js:2519` (`<div class="ecg-thumb">`, not a button, with no `data-act`). The CSS rule `.coach-c .ecg-thumb { cursor: default }` turns the zoom cursor off on purpose.
- **What's wrong:** The lesson teaches "ST elevation of **1 mm or more**", but it draws the tracing at:
  - 0.98 px per mm with 3.5 px lead labels at 844x390;
  - 1.31 px per mm with 4.7 px labels at 390x844;
  - 1.5 px per mm at 1440x900.

  A millimetre of ST elevation is one screen pixel. On every regular shift the same tracing opens full screen at 4.3 px per mm, but in the lesson it can't. This is the only place the game teaches ECG reading.
- **How verified:** `les.py` reported `pxmm 0.98, label 3.5, thumbTag DIV, thumbAct null`. Screenshots: `shots/les-844-4.png` and `les-390-0.png`.
- **Fix:** make the lesson ECG a button that opens the viewer. `openEcg` needs a variant that takes a reading and a seed with no patient. Or show a zoomed strip of the leads the step names (for example V1–V4 for eg1).
- **Effort:** S–M.

### R4.15-05 · Medium · Upright, the ECG lesson starts behind "Turn your phone sideways"
- **Where:** `src/ui.js`, where the lesson start uses the floor-plan view and the rotate overlay.
- **What's wrong:** The `ecgread` lesson never uses the floor, but on an upright phone the rotate overlay covers it.
- **How verified:** `les.py` printed "ROTATE overlay shown on lesson start". Screenshot: `shots/les-390-0.png`.
- **Fix:** don't show the rotate prompt for `Practice` and `Read-through` lessons, or switch them to the list view.
- **Effort:** S.

### R4.15-06 · Medium · The quiz answers stay after the lesson ends
- **Where:** `src/ui.js:2839` (`coachQuiz`) and `:2516`.
- **What's wrong:** `U.quiz` is never reset. Replay the lesson and steps eg4 to eg6 show "Right." or "Not this time." with no STEMI / No STEMI buttons, so there's no practice the second time. A student who exits and comes back has lost the exercise.
- **How verified:** `les.py` printed `quiz state after finish {"eg4":"no",...}`. After restarting the lesson it printed `replay at eg4 quiz buttons shown: 0`.
- **Fix:** set `U.quiz = {}` in `start('train', k)` or whenever a lesson starts.
- **Effort:** S.

### R4.15-07 · Medium · The ECG viewer ignores Escape and Back, and leaves focus behind it
- **Where:** `src/ui.js:1198-1206` (`openEcg`), and the Escape and `popstate` handlers at `:3586` and `:3597`.
- **What's wrong:**
  - Escape closes the patient sheet *under* the viewer and leaves the viewer open. Android Back does the same (`popstate` doesn't know about `U.viewer`).
  - Focus stays on the thumbnail behind the viewer, and Tab moves through the board behind it ("behind: 1 waiting on a next step").
  - The viewer has `role="dialog"` but no `aria-modal`.
  - The shift clock keeps running while the full-screen viewer hides the whole department: 1.2 game minutes passed in 3 real seconds at 1×, against a 10-minute signing target.
- **How verified:** `probe.py` printed `after Escape: viewer open True sheet None`, `focus in viewer? False` and `Tab goes to behind`.
- **Fix:**
  - Escape and `popstate` close the viewer first.
  - Focus the first signature button (or Close) when the viewer opens, and return focus to the thumbnail when it closes.
  - Trap Tab inside the viewer and add `aria-modal="true"`.
  - Decide whether the viewer pauses the clock (as cards do), or say in the viewer that time is running.
- **Effort:** S.

### R4.15-08 · Medium · New-arrival pop-ups cover Next and the meter
- **Where:** `src/ui.js:263-281` (`arrPop`, which anchors at the bottom left of the floor or board) and the v0.36 meter/Next placement at `:2690-2705`.
- **What's wrong:** v0.36 moved Next and the meter into the bottom-left corner, which is exactly where arrivals have popped up since v0.23. Each arrival hides both for 2.6 to 3.8 s, and on a busy shift there's often one showing.
- **How verified:** Screenshots:
  - `shots/844x390-md-map.png`: the "New: Kevin M." card covers Next and the meter on the attending's sideways floor.
  - `shots/1440x900-md-map.png`: two arrival cards cover Next.
  - `shots/390x844-md-list.png`: three arrival cards cover the meter.
- **Fix:** set the arrival box's bottom above the Next row (`innerHeight - nextRect.top + 8`), or move arrivals to the bottom right on the list board.
- **Effort:** S.

### R4.15-09 · Medium · The summary's ECG review tracings are too small and can't be tapped
- **Where:** `src/ui.js` `ecgLogHTML` (`<span class="ecg-rev">`) and `style.css` `.ecg-rev`.
- **What's wrong:** At 390 px wide the tracings are 312 px across, about 1.2 px per mm. The "5 mm/mV (half standard)" note renders at about 4 px. The player is told to review the ECG they got wrong but can't open it.
- **How verified:** `rep.py` reported `svgs: [312, ...]`. Screenshot: `shots/repecg-390x844.png`.
- **Fix:** make each tracing a button that opens the viewer (with the reading shown, since the shift is over).
- **Effort:** S.

### R4.15-10 · Medium · Score-card captions fail contrast (3.78:1 at 12.5 px)
- **Where:** `.scard small`, colour `#7A8493` on white.
- **What's wrong:** This includes the new v0.36 captions "Your orders, ECGs and dispositions" and "Legal risk peaked at 33%", as well as "0 of 2 right". WCAG AA needs 4.5:1 for small text.
- **How verified:** The contrast function in `rep.py` reported 3.78 for all four viewports.
- **Fix:** use `var(--ink-2)` (`#485263`, 7.9:1), which `.ol-w` already uses.
- **Effort:** S.

### R4.15-11 · Medium · ECG terms are missing from the Words glossary and go unexplained in the lesson
- **Where:** the glossary in `src/ui.js` (around lines 1380-1500) and the `ecgread` steps at `:2026-2034`.
- **What's wrong:** None of these terms has a Words entry: QRS, ST elevation, ST depression, J point, PR depression, pericarditis, bundle branch block, LVH, Sgarbossa, aVR, NSTEMI, half standard / mm/mV. The lesson says "Find where the QRS ends" but never says what a QRS is. eg5 cites "(Sgarbossa)" with no explanation. The summary's readings say "ST depression V4–V6". The project rule is that a lay person must be able to learn every term.
- **How verified:** `grep -c "\['[^']*TERM" src/ui.js` returned 0 for each of those terms.
- **Fix:** add the entries, and gloss QRS (the big spike: the ventricles firing) the first time it appears in eg0 or eg1.
- **Effort:** S.

### R4.15-12 · Low · Two-line floor words still render under 12 px
- **Where:** `src/map.js:735` (`wfs = two ? 11 : fs`).
- **What's wrong:** Status words that wrap to two lines keep a fixed font size of 11 floor units, so they ignore `FS12`. They render at:
  - 11.2 px on the 1440x900 floor at its default zoom ("Patel in the room", "Waiting: Psych bed", "ECG: needs your signature");
  - 11.7 px at 844x390 after two zoom-ins.

  The v0.36 claim "no label on the floor renders under 12 px" holds only at the zoom levels `tap_test.py` checks.
- **How verified:** `zt.py` and `drive.py` reported `[11.2, 'Patel in']` and `[11.7, 'Needs a']`.
- **Fix:** use `wfs = two ? fz(11) : fs` and scale the line height `lh` with it. Have `tap_test.py` sweep zoom steps and a desktop viewport too.
- **Effort:** S.

### R4.15-13 · Low · The "Which one?" sheet is rough
- **Where:** `src/ui.js:2573-2577` (`pickHTML`).
- **What's wrong:**
  - Rows are built from aria-labels, so bed rows read "Hall 4. Clean": the split regex doesn't catch the period, and the row is 44 px while staff rows are 58 px.
  - Role abbreviations (PCT, UC) aren't glossed even with Plain words on.
  - The dialog keeps the generic name "Details".
  - The floor doesn't mark which targets are in the list, and the sheet covers the right half of the floor.
- **How verified:** Screenshot `shots/844x390-pick.png`. `drive.py` reported `rows [44, 58, 58]`.
- **Fix:** split on ". " too, use one row height, gloss the roles, set aria-label "Which one?", and ring the candidates on the floor while the sheet is open.
- **Effort:** S.

### R4.15-14 · Low · The ECG on the patient card is only a thumbnail, and the card doesn't say it opens
- **Where:** `ecgBlock` in `src/ui.js`.
- **What's wrong:** Lead labels render at 4.6 px (390) and 5.8 px (844). Only the zoom-in cursor (desktop) tells the player that a tap enlarges it.
- **How verified:** `drive.py` reported `ecg_card.labelPx`.
- **Fix:** add "Tap to enlarge" to the `.ecg-h` line.
- **Effort:** S.

### R4.15-15 · Low · On the sideways list board, the meter and Next row covers much of the visible board
- **Where:** `style.css` at the end (`body.ingame:not(.mapmode) .app` padding) and the meter placement.
- **What's wrong:** At 844x390 the floating row sits over the "Ambulance bay" heading, in the small band between the zone tabs and the dock.
- **How verified:** Screenshot `shots/ov-844x390.png`.
- **Fix:** in landscape at heights up to 500 px, put the meter and Next inside the dock row.
- **Effort:** S–M.

### R4.15-16 · Low · The end-of-shift summary doesn't take focus
- **Where:** `#report` (a `div.screen` with no role).
- **What's wrong:** After the report opens, `document.activeElement` is still inside the board behind it. A keyboard or screen-reader user starts on the hidden board.
- **How verified:** `rep2.py` found focus on "rm 6 → 4W ✓ call ortho!!…".
- **Fix:** focus the report's `h2` (with `tabindex=-1`) when it opens.
- **Effort:** S.

### R4.15-17 · Nitpick · Pause-menu labels sit at the top of their buttons
- **Where:** the v0.36 `min-height: 44px` on `.sh-acts button` combined with `align-items: flex-start`.
- **What's wrong:** At 844x390 the labels have 6 px above and about 19 px below.
- **How verified:** `pm.py` and screenshot `shots/pause-844.png`.
- **Fix:** add `align-items: center`.
- **Effort:** XS.

### R4.15-18 · Nitpick · The flat and 3D floors use two different tap models
- **Where:** `map.js:490` returns the direct hit only on the 3D floor; `src3d/map3d.js:620` picks the nearest target within 26 to 34 px.
- **What's wrong:** The 3D floor is the default. There, the 44 px rule and the sheet never apply, and the nearest target wins silently. The flat map asks. The same tap does different things depending on the board setting.
- **How verified:** Code reading only. I didn't drive the 3D floor.
- **Fix:** pick one rule. "Nearest wins, ask only for a true tie" would also fix R4.15-02.
- **Effort:** M.

## Summary of counts

| Severity | Count | Findings |
|---|---|---|
| Critical | 0 | |
| High | 4 | 01 viewer clips leads I–III; 02 "Which one?" on centre taps; 03 lesson quiz off-screen sideways; 04 lesson ECG unreadable and not zoomable |
| Medium | 7 | 05, 06, 07, 08, 09, 10, 11 |
| Low | 5 | 12, 13, 14, 15, 16 |
| Nitpick | 2 | 17, 18 |
