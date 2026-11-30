# Round 15, Reviewer 1: architecture and code quality (v0.33.0 .. v0.36.0, commit 79b6da4)

## 1. Verdict

Ship behind the gate only after R1.15-01 and R1.15-02 are fixed. Both are small. I found nothing Critical or High.

The new code works on the happy path the tests build by hand. It breaks wherever the real flow goes off that path:
- ECGs that finished before the player's shift began are never signable.
- The only "Repeat" path is dead code.
- The STEMI mimic never activates the cath lab, so the stand-down it advertises never happens.
- The ECG block rebuilds its whole SVG every frame.

Every ECG test injects `p.ecgs` by hand, so none of these show up in CI.

What I checked: the build in the frozen copy matches the committed `index.html` and `sw.js` byte for byte. `npm test` passes (907 ok, exit 0). `npm run lint` is clean. `tap_test.py`, `report_test.py` and `ecg_test.py` all pass. The engine never calls `Math.random`. `G` stays plain JSON (`p.ecgs`, `G.litPeak`). The save format is unchanged and needs no MIGRATE entry. The stream-sync golden checks pass. All my scripts are in `/tmp/claude-0/-home-user/286dd7cf-48a1-5847-834d-1aabfe7b01a4/scratchpad/r15/r1/`.

## 2. Score: 6.5 / 10

The model code is careful. `ecgTrace` is pure and seeded: `I + III = II` holds, the f-wave weights are consistent across the limb leads, and the `pre` term touches only the chest leads. The grading changes are small and correct. The career migration is safe on read. Points come off for state the UI can't act on, dead code shipped as a feature, a per-frame rebuild, and tests that fabricate state.

## 3. Findings, worst first

### R1.15-01 · Medium · ECGs done before the shift (or before an upgrade) say "Requires Physician Signature (the tracing is above)" with no tracing and no buttons
- **Location:** `src/ui.js:823` (`pathRows`, ECG row), `src/ui.js:1183-1196` (`ecgBlock`), `src/engine.js:3684` (`ecgOn` is false in `G.pre`), `src/engine.js:3676` (`ecgRead`).
- **What is wrong:**
  - The pre-roll (`G.pre`) runs ECGs through `ecgRead`. `ecgQueue` returns early because `ecgOn()` is false, so the patient has `work.ecg.st === 'done'` but no `p.ecgs`.
  - On the attending's shift, `pathRows` still prints "**Requires Physician Signature** (the tracing is above)" with status `need`.
  - `ecgBlock` draws nothing because `list.length` is 0. `ecgPending` is null, so no buttons appear.
  - `dxBlock` shows "ECG: your read: not signed yet" for the whole visit.
  - The same happens to every patient in a v0.33-or-older save resumed mid-shift.
- **How verified:**
  - `node r1/pre.js` over 8 Manic Monday attending seeds: at 07:00 there are 18 finished ECGs and 18 have no ED ECG record. They include `nstemi` (twice), `chb`, `cpmod` and `chf`.
  - `python3 r1/orphan.py` with patient p3: the sheet text has "Requires Physician Signature (the tracing is above)", `svg.ecg` is false, and there are 0 `ecgSign` buttons.
- **Fix:** Pick one.
  - In `ecgBlock` and `pathRows`, when there is no ECG record, fall back to the tracing with no signature needed: "Read before your shift" plus the tracing.
  - Or have `newGame` queue an already-signed record for each pre-roll ECG once `G.pre` ends.
  - Add a test that starts a real attending shift and opens every roomed patient's card.
- **Effort:** S.

### R1.15-02 · Medium · The ECG SVG is rebuilt and swapped into the DOM every frame (about every 110 ms)
- **Location:** `src/ui.js:1177`: `const pid = 'ecgg' + (ecgSVG.n = (ecgSVG.n || 0) + 1);`
- **What is wrong:**
  - Every call makes new `<pattern>` ids, so the sheet markup differs on every `render()`.
  - `morph` re-parses the whole template, about 10,000 polyline points, and replaces the `.ecgbox` section, signature buttons included, nine times a second.
  - `ECG_CACHE` caches the body, but the per-call id defeats it at the DOM level.
  - It also resets a screen reader's place, and it is the kind of churn the `morph` comment ("buttons in unchanged sections stay put mid-tap") exists to prevent.
- **How verified:**
  - `python3 r1/churn.py`: after 1.5 s the `.ecgbox` and `svg.ecg` are different nodes (`sameBox: False`, `sameSvg: False`), with 10,000 points.
  - A render takes 5.2 ms with the ECG sheet open and 1.0 ms without, on desktop Chromium. A phone will be several times slower.
  - Playwright's own `scroll_into_view_if_needed` on a signature button failed with "Element is not attached to the DOM".
  - Real CDP touch taps of 30 to 250 ms still registered (16 of 16), so I did not prove a lost tap.
- **Fix:** Derive the pattern id from the cache key, for example `'ecgg' + hash(key)`. Better: put one `<pattern>` pair in a hidden global `<svg><defs>` once and reference it.
- **Effort:** S.

### R1.15-03 · Medium · "Repeat ECG on Arrival" still schedules nothing; its code path is dead (R6.14-06 half-fixed)
- **Location:** `src/engine.js:3696` (`if (pick === 'repeat' && !p.wk.includes('ecg'))`), `:1324` (`onArrive` `ecgRepeat`), `:3717` and `:3719` (`ecgTick` `ecgRepeatDue`).
- **What is wrong:**
  - EMS ECGs are queued only when the case's `wk` includes `'ecg'` (`:1416`, `:1425`). So the `!p.wk.includes('ecg')` test is always false.
  - `p.ecgRepeat` and `p.ecgRepeatDue` are never set, and three blocks of code never run.
  - Whether a "repeat" happens depends on `ecg10` or on someone ordering an ECG.
  - v0.35 fixed the scoring part of R6.14-06 but left the mechanism dead.
- **How verified:** `node r1/rep.js`, 6 Full Moon attending shifts, signing Repeat on every EMS ECG before rooming:
  - 37 EMS ECGs; 0 with no `ecg` in `wk`.
  - 37 Repeat signatures; 0 repeats scheduled.
  - 26 of the 37 patients ever got an ED ECG.
- **Fix:** Drop the `wk` condition: Repeat always schedules its own ED ECG (`ecgRepeatDue`) unless one is already queued or running. Or delete the dead branches and say in the help that Repeat only defers the decision. Add a test that plays the real arrival.
- **Effort:** S.

### R1.15-04 · Medium · The STEMI mimic never activates a cath team, so "No STEMI stands the cath lab down" can't happen for it; the test fakes the state
- **Location:** The `pericard` case in `src/engine.js` (about `:5217`) has no `con`. `autoConsult` is at `:1444` (`if (!p.con ...) return`). The stand-down is in `ecgSign` at `:3701`. The test is `test/rules16.js` (pericarditis block): `p.consult = { st: 'req', spec: 'cards', ..., auto: true }`.
- **What is wrong:**
  - On a real pericarditis "STEMI alert", `autoConsult` returns at once, so no team is requested.
  - The stand-down branch in `ecgSign` needs `p.consult.auto && spec === 'cards'`, so for the mimic it never runs. It only fires on true STEMIs, where it is the wrong call.
  - The README v0.35.0 paragraph advertises "Signing **No STEMI** on an EMS activation stands the cath lab down". The rules16 assertion "No STEMI on an EMS activation stands the cath lab down" passes only on hand-built state the game can't produce.
  - Signing STEMI on the mimic logs "Cath lab activated", but nothing is activated. Only the 20-minute `cathOff` timer runs.
- **How verified:**
  - Code read, then `node r1/peri2.js` and `node r1/peri3.js`, hard seed 906: the pericarditis alert patient had `consult` `{"st":"none","spec":null,"due":0}` the whole time it was en route and in its room.
  - Field activations: 3 `stemiinf`, 2 `stemi` and 1 `pericard` over 6 hard seeds.
- **Fix:** Give an EMS STEMI alert a cath activation whatever the case: in `spawnAlert`, use `p.con || (ALERTS[p.alert].con)` for `stemi`, and send the stood-down team back for the mimic's real disposition. Then delete the fabricated consult from rules16 and assert the real one.
- **Effort:** S to M.

### R1.15-05 · Medium · No ECG test plays the real flow; the new tests partly test themselves
- **Location:**
  - `test/rules16.js` and `test/rules17.js`: every signature block sets `p.ecgs = [...]` by hand.
  - `test/ecg_test.py` `SETUP` sets `p.ecgs` or `p.work.ecg` by hand.
  - `test/report_test.py` does the same.
  - `test/tap_test.py` `MEASURE` uses `OCUI.hitAt` as its oracle.
  - `test/rules17.js` last line.
- **What is wrong:**
  - Nothing goes arrival → ECG done → `ecgRead` → `ecgQueue` → board shows → sign. That test would have caught R1.15-01, -03 and -04.
  - `rules17.js` ends with `assert(true, 'every reading still has its drawn pattern (lintEcg)')`, which always passes.
  - `qrsParts()` in rules17 measures the spec's Gaussian parameters, not the drawn samples, yet the label says "the drawn QRS matches".
  - The tap sweep scores the floor plan with the same `hitAt` it is meant to check. A control "passes" whenever `hitAt` lists it, even when the tap opens "Which one?".
  - `ecg_test.py` has `page.locator(...).tap() if False else ...click()`, which is dead code.
  - `golden.js` has no ECG fingerprint at all: no `ecgTrace` samples, no `ECG_WHY` text, no signature scoring. That contradicts the CLAUDE.md promise that golden catches any change to an answer key.
- **How verified:** Read the tests, and checked with grep that no test calls `ecgQueue` or `ecgRead` indirectly through a played arrival. rules16's "perfect attending" test does play a shift, but `mdPlay` signs each ECG as soon as it exists, so it never meets an ECG without a record.
- **Fix:**
  - One engine test: play a md shift; for every patient whose `work.ecg` is done, assert an ECG record exists or the UI shows the reading.
  - One Playwright test that waits for a real ECG to come up on the board.
  - Golden lines: a hash of `ecgTrace` for each reading, plus the `ECG_WHY` table.
  - Delete the `assert(true)`.
- **Effort:** M.

### R1.15-06 · Low · An ECG can be signed after it has been scored; the counts double, and a gone STEMI patient can get a cath consult
- **Location:** `src/engine.js:3690` (`ecgPending` ignores `e.done`), `:3691-3703` (`ecgSign` has no `p.loc === 'gone'` or `G.over` guard).
- **What is wrong:**
  - `settleEcg` marks an unsigned ECG `done` and counts it in `ecgUnsigned`, but leaves `pick` null. `ecgPending` still returns it, and `ecgSign` accepts it.
  - `ecgSigned` goes up, so the summary's "right of signed + unsigned" counts one ECG twice.
  - For a STEMI patient who has left (died or transferred), signing STEMI calls `autoConsult` on a gone patient.
  - It is reachable through the full-screen viewer (`openEcg`). It is a separate DOM overlay that `render()` never refreshes, so its buttons stay live after the patient leaves.
- **How verified:** `node r1/gone.js`: after `settleEcg`, `ecgUnsigned: 1`. Then `ecgSign(p.id,'stemi')` returned `{"ok":true}` and `ecgSigned: 1`.
- **Fix:** `ecgPending = p => p && p.loc !== 'gone' && (p.ecgs || []).find(e => !e.pick && !e.done)`, and `ecgSign` refuses when `G.over`. Also close the viewer when its patient leaves.
- **Effort:** S.

### R1.15-07 · Low · The STEMI branches in `ecgScore` are dead and carry stale weights
- **Location:** `src/engine.js:3705-3714`.
- **What is wrong:**
  - `settleEcg` sends STEMI patients to `ecgStemiScore`. `ecgTick` calls `ecgScore` only for `cathOff`, which is set only when `!ecgStemi(p)`. So in `ecgScore`, `must` is always false.
  - The dead branches still hold the v0.34 weights (legal 8 and 10, separate M&M text), while the live rule is 5.
  - A future edit to the wrong copy will silently do nothing.
- **How verified:** Code read, plus every caller found by grep (`:3718`, `:3733`).
- **Fix:** Remove `must` and its branches from `ecgScore`, and keep one STEMI scorer.
- **Effort:** S.

### R1.15-08 · Low · The Legal tip on the attending's HUD still says "100 minus your legal risk"
- **Location:** `src/ui.js:3120` (`PILL_HELP_MD.staff`). The stale engine comment is at `src/engine.js:866`.
- **What is wrong:** Since v0.36 the pill shows 100 minus the shift's peak risk (`mdScores().legal` uses `litPeak()`). So a player whose live risk has fallen to 10% sees Legal 70 and a tip that explains it wrongly. How to Play (`:1661`) was updated; the tip was not.
- **How verified:** Grep for "100 minus".
- **Fix:** "Legal: 100 minus the highest your legal risk reached this shift."
- **Effort:** S.

### R1.15-09 · Low · The ECG lesson's practice answers are never cleared
- **Location:** `src/ui.js:2839` (`coachQuiz`) and `:2516`.
- **What is wrong:** `U.quiz` is keyed by step id (`eg4` to `eg6`) and nothing resets it. Replaying "ECG: is it a STEMI?" in the same session opens each practice step already answered ("Right." or "Not this time.") with no buttons. The practice is skipped.
- **How verified:** Grep for `U.quiz`: it is set in one place and never cleared.
- **Fix:** Clear `U.quiz` in the lesson-start path (and in `start()`).
- **Effort:** S.

### R1.15-10 · Low · The career record's version bump breaks the documented rollback
- **Location:** `src/ui.js` `career()` (writes `v: 2` on the next `careerAdd`).
- **What is wrong:**
  - CLAUDE.md's rollback is `git revert -m 1` back to v0.35.
  - v0.35's `career()` accepts only `c.v === 1`. A v2 record reads as broken, the rank resets to zero, and the next finished shift overwrites it with a fresh v1 record.
  - Every player who finished one v0.36 shift loses their rank on a rollback.
- **How verified:** Code read of both versions (`git diff 1ae8ab0 79b6da4 -- src/ui.js`, around `career()`).
- **Fix:** Keep `v: 1` and add a `scale: 3` field (old code ignores unknown fields). Or write the record under a new key and leave `oc-career` alone.
- **Effort:** S.

### R1.15-11 · Low · Score-tag tables are duplicated across engine and UI and were edited twice this release
- **Location:** `src/engine.js:871-873` (`SC_OF`), `src/ui.js:3333` (`SC_TAGS`). `MD_TAGS` gained `dx` and `ecg`; the `LED` labels sit in the UI.
- **What is wrong:** `'ecg'` had to be added in both places by hand. The next tag added to one side only will make "Best / Hurt most" disagree with the score.
- **How verified:** Diff read.
- **Fix:** Export `SC_OF` on `OC` and build `SC_TAGS` from it.
- **Effort:** S.

### R1.15-12 · Low · A STEMI patient signed "Repeat" and never re-ECG'd is logged as "never signed"
- **Location:** `src/engine.js:3725-3731` (`ecgStemiScore`).
- **What is wrong:** `first` only looks for `stemi` or `no`. A Repeat signature with no later ED ECG takes the `unsigned` path: it counts in `ecgUnsigned` and the M&M says "was never signed". The player did sign it.
- **How verified:** Code read, combined with R1.15-03: Repeat doesn't guarantee a later ECG.
- **Fix:** Log `pick: 'repeat'` and say "you asked for a repeat that never came".
- **Effort:** S.

### R1.15-13 · Nitpick · `hitAt` reads only inline `pointer-events`
- **Location:** `src/map.js:473`.
- **What is wrong:** `n.style.pointerEvents === 'none'` ignores CSS rules such as `.map .mmove { pointer-events: none }`. A target that CSS makes untappable can still be listed in "Which one?". Today the inline style is set wherever it matters, so this is latent.
- **How verified:** Grep of `style.css` and `map.js`.
- **Fix:** Use `getComputedStyle(n).pointerEvents`. The list is already cached for 60 ms.
- **Effort:** S.

### R1.15-14 · Nitpick · Small code hygiene
- `ecgSVG.n` is a counter stored as a property on the function. It goes away with the R1.15-02 fix.
- `mapAct`'s "Which one?" sheet can open with a single row if `ACT` filters out the rest. It should fall through to a direct tap when `items.length < 2` (`src/ui.js` `mapAct`).
- `pathRows` names the latest ED ECG, while `ecgBlock` and its buttons act on the oldest unpicked ECG. With an unsigned EMS ECG and a signed ED ECG, the row says "Your read: No STEMI" while the block above asks for a signature.
- `grayScore`'s `g()` still runs `.filter(Boolean)` on parts that are now all strings. The comment admits it only guards old data, which can't reach it (`gray` is recomputed per patient).

## Counts by severity

- Critical: 0
- High: 0
- Medium: 5 (R1.15-01, -02, -03, -04, -05)
- Low: 7 (R1.15-06 to -12)
- Nitpick: 2 (R1.15-13, -14)
