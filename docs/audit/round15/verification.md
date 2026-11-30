# v0.36.0 release review: verification of the Critical and High findings

I checked the frozen build at commit 79b6da4 (`r15/src`). The repro scripts are in `r15/verify/`. All browser runs used Playwright Chromium against the built `index.html`.

| # | Finding | Verdict | Severity |
|---|---|---|---|
| 1 | R6.15-01 / R5.15-03 / R1.15-04: the pericarditis alert activates nothing and gives itself away | CONFIRMED | High |
| 2 | R5.15-02: the STEMI answer leaks through the ESI chip, the room and the complaint | CONFIRMED (chip and room); PARTLY (complaint) | High (chip and room), Medium (complaint) |
| 3 | R5.15-01: the averaged grade gives 3 stars to bad ECG strategies | CONFIRMED | High |
| 4 | R3.15-01 / R1.15-02: ECG pattern ids change every render, so buttons are replaced | CONFIRMED | High |
| 5 | R4.15-01: the ECG viewer cuts off leads I to III | CONFIRMED | High (Critical in function: see below) |
| 6 | R4.15-02: "Which one?" opens on dead-centre taps | CONFIRMED, but only on the 2D floor | Medium |
| 7 | R4.15-03: the ecgread lesson card overflows on a sideways phone | CONFIRMED (the details depend on the view) | High |
| 8 | R4.15-04: the lesson ECGs are about 1 px/mm and can't be opened | CONFIRMED | High |

## 1. The pericarditis "STEMI alert": CONFIRMED, High

**What the code does**
- engine.js:5218: `pericard` has no `con` and has `noGoal: ['d2b90']`.
- `autoConsult` returns at once when `!p.con` (engine.js:1445).
- So an arriving pericarditis alert keeps `consult.st === 'none'` and gets only the `ecg10` goal.
- The No STEMI stand-down in `ecgSign` (engine.js:3701) needs `p.consult.auto && spec === 'cards'`, so it can never fire.
- The Consult row (ui.js:830) has the `alertOn` branch. With no `con`, it falls through to "Unknown until the workup is back". A true STEMI alert shows "Dr. … (Cardiology) coming in Nm".
- The goal rows (ui.js:1003) show "Door to balloon" only for the true STEMI.
- rules16.js:108 sets `p.consult = { st: 'req', spec: 'cards', auto: true }` by hand. That hides the gap.

**How I checked it:** `node r5/peri.js` (hard, seeds 4005 to 4009). Every pericarditis arrival had `consult {"st":"none"}`, `con null` and `goals {"ecg10":null}`. When it was never signed it went home with the consult still `none`. The lesson line eg6, "Sign No STEMI and the cath lab stands down" (ui.js:2031), never happens in play.

**Fix**
1. In `autoConsult`, read `const spec = p.con || (p.alert === 'stemi' ? 'cards' : null)`. Or add `con: 'cards'` with a flag, so admit and consult scoring don't expect cardiology to admit a patient going home.
2. Keep `d2b90` on the card for every STEMI alert, but score it only for `STEMI_CASES`: drop `noGoal` and skip the goal in scoring when `!ecgStemi(p)`.
3. Replace the manual consult in rules16.js:108 with a real `onArrive` or `callWalkinAlert`. Assert that the Consult and goal rows match `stemi` before the signature.

## 2. The STEMI answer leaks: CONFIRMED (chip and room), PARTLY (complaint)

**The chip and the room (High)**
- `esiKnown` is true when `p.alertOn` (ui.js:76), so `esiChip` shows the case's ESI on the en-route alert.
- `stemi` and `stemiinf` are ESI 1. `pericard` is ESI 2, and it is the only ESI 2 STEMI alert.
- ui.js:1034 prints "getting a resus bay ready" or "a room ready" from `p.esi`.
- So "STEMI tag plus a 1 chip, or a resus bay" means a true STEMI, before any tracing.

**The complaint (Medium)**
- Each case has one fixed complaint. "Sharp chest pain, worse lying down" is the only pericarditis wording.
- Positional pleuritic pain is real, legitimate history; the lesson pearl teaches it. So it is a fair clinical clue, not a bug.
- The problem is that a single fixed string becomes a lookup key. This is R6's call on the wording.

**Fix**
- Give the pericarditis alert `esi: 1` at the alert, since EMS called a STEMI, so it gets a resus bay. Or show the chip only after triage, not from `alertOn`.
- Vary the complaint wording from a small pool per case.

## 3. Averaged grade: CONFIRMED, High

`baseStars` for the attending is `scoreStars(avgScore())` (engine.js:893). One part collapsing is absorbed by the other three. `verify/grade.js` runs mdPlay at accuracy 0.95, two seeds per level:

| Level and strategy | Stars (avg) | ECGs |
|---|---|---|
| Manic Monday, never sign | 3 (91), 3 (95) | 25 and 27 unsigned |
| Full Moon Friday, never sign | 3 (87), 3 (89) | 43 and 45 unsigned |
| Manic Monday, always No STEMI | 3 (92), 3 (95) | 2 and 4 STEMIs missed |
| Full Moon Friday, always No STEMI | 3 (93), 2 (84) | 3 and 4 STEMIs missed |
| Perfect (reference) | 3 (93 to 95) | |

**Fix:** in `overallStars`, for the attending, cap at 2 stars when `ecgMiss + unsigned STEMI > 0` or any must-not-miss `mm()` miss. Show the cap the same way the patients-seen cap is shown.

## 4. Counter-based pattern ids: CONFIRMED, High

ui.js:1177 has `const pid = 'ecgg' + (ecgSVG.n = …+1)`. The markup therefore differs on every render (about every 110 ms):
- `morph` replaces the whole `.ecgbox`, with the sign buttons inside it.
- The coach card uses `setH`, which rewrites the whole card's `innerHTML`.

`verify/ecgclick.py` and `verify/lesson.py` show it:
- The sign button node is gone after 500 ms. The pattern id goes from `ecgg9m` to `ecgg12m` in 400 ms.
- Mouse press then release on No STEMI, 3 tries each: 0, 40 and 80 ms held all signed. 150 and 300 ms held all failed (0 of 6).
- In the ecgread lesson, a STEMI quiz button with focus lost focus to BODY within 400 ms. A 150 ms mouse click on it did nothing.
- In the patient sheet, `morph` gives focus back, so keyboard focus survived there.
- Chrome touch taps still registered at 60, 150 and 250 ms.

So mouse users (class computer labs) and keyboard users in lessons are hit. Phones are mostly fine.

**Fix:** stop the markup changing. Either:
- Make the id deterministic (for example a hash of `key` plus `cls`), or
- Better: put the two grid `<pattern>`s once in a hidden `<svg>` in the page shell with fixed ids, and drop the per-call `<defs>`.

## 5. The ECG viewer clips leads I to III: CONFIRMED, High (it blocks the signing task on phones)

style.css:997 sets `#viewer .vw-img { display: grid; place-items: center }`. The override at :1209 sets `display: block`, but `justify-items: center` still applies to block layout in current Chromium. The 1100 px SVG is centred and overflows to the left, where scrolling can't reach it (`verify/viewer.py`):

| Viewport | SVG left | scrollLeft |
|---|---|---|
| 390x844 | -355 px | 0 |
| 844x390 | -278 px | 0 |
| 375x667 | -362 px | 0 |

Leads I, II, III, aVR, aVL and aVF are unreachable; the screenshot `verify/viewer_390x844.png` starts at V1. In the shift, the phone-sized patient sheet thumbnail is too small to read, so the full-screen viewer is the way to read the ECG.

Not checked: Safari/WebKit, which may not apply `justify-items` in block layout. Check it in the WebKit run.

**Fix:** add `place-items: normal` (or `justify-items: start`) to `#viewer.vw-ecg .vw-img` at style.css:1209. Add a test that `svg.getBoundingClientRect().left >= 0` when the viewer opens.

## 6. "Which one?" on centre taps: CONFIRMED, Medium

- In `hitAt` (map.js:494-501), the direct hit only sorts first. Any other small target whose 46 px box holds the point makes `out.length >= 2`, and `mapAct` opens the pick sheet (ui.js:2567).
- `r4/pt.py`, rerun (844x390, Full Moon Friday, 2D floor), centre taps that asked:

| Target | Charge nurse | Attending |
|---|---|---|
| Provider chips | 36 of 38 | 18 of 26 |
| The Box | 7 of 8 | 3 of 8 |
| Staff chips | 73 of 149 | 41 of 114 |
| Unit secretary | 7 of 7 | 7 of 8 |
| Triage select | 4 of 4 | 4 of 4 |

- The direct hit returns alone on the 3D floor (`el.classList.contains('three')`), which is the default over http(s), and for a mouse. So this hits the 2D floor (file://, 3D off, WebGL lost). That is why I rate it Medium, not High.

**Fix:** if `direct` is a floor target and the point is inside its own bounding box, return `[direct]`. Ask only when there is no direct hit and two or more boxes hold the point. While a patient is selected, leave staff out of the candidates.

## 7. The ecgread lesson on a sideways phone: CONFIRMED, High

`verify/lesson2.py`, 844x390, steps eg0 to eg7. The card has `overflow: visible` and doesn't scroll.

**Map view (the default)**
- The card runs from y 54 down to 431 to 447.
- On eg4 to eg6, Exit and Words are at y 377 to 437, below the 390 px screen.
- On eg6, No STEMI ends at 387.
- On eg2, Got it is at 357 to 401, partly off-screen.

**List view**
- The card top is at y -149 to -180.
- The title, the question and the first lead row (I, aVR, V1, V4) are above the screen. Exit and Words are visible. See `verify/lesson_844.png`.

The reviewer's description fits the map view. Either way, the lesson can't be done properly sideways, and the game asks the player to hold the phone sideways.

**Fix:** give the floating coach card `max-height: calc(100dvh - 16px); overflow-y: auto` and keep its buttons in a sticky footer. In the drawer layout, cap the lesson ECG's height (for example `max-height: 40dvh`).

## 8. Lesson ECGs are tiny and can't be opened: CONFIRMED, High

`verify/lesson3.py` measured the lesson ECG (the SVG is 258 mm wide):

| Viewport | View | px per mm | Lead label |
|---|---|---|---|
| 844x390 | map (default) | 0.98 | 5 px tall |
| 844x390 | list | 1.97 | 10 px |
| 390x844 | map | 1.29 | 7 px |
| 375x667 | map | 1.24 | 6 px |

- The lesson's wrapper is a `<div class="ecg-thumb">` with no `data-act` (ui.js:2519). Tapping it opens nothing (`#viewer` stays absent).
- The lesson teaches 1 mm ST elevation, which is drawn here as about 1 CSS px.

**Fix**
- Make the lesson thumbnail a button. Add a `ecgViewRead` action that opens the existing viewer with a read and a seed, with no patient and no sign buttons.
- Let the card's ECG take the full card width in the sideways drawer.
- Fix #5 first, or the viewer will clip it too.
