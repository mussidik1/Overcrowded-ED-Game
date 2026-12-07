# Round 16, Reviewer 1: architecture and code quality (v0.36.1 .. v0.54.0, `79b6da4..21e121a`)

## 1. Verdict

Fix R1.16-01 to R1.16-04 before this goes to `main`. All four are small. I found nothing Critical or High.

The engine side of the roguelite layer is mostly sound. `lv()` is read everywhere a level knob is read. Cards never touch `LEVELS`. The new random choices (the EMTALA time and its answer order, card draws, the Friday scenario) are pure hashes of the seed. My own runs show that stream sync and save round trips hold for the one-mode game and for week shifts.

The problems sit at the edges, in three places.

- **The UI's hold on the week is fragile.** The week's context travels in UI globals (`U.weekGo`, `U.scen`), not in the call that starts the shift. Three ordinary routes lose it or leak it.
- **The engine and the UI disagree.** They disagree on what ends a week, on who the uninsured patient is, and on what "one mode" means for labels and help.
- **The release's headline claim is false on one of the two paths it names.** "No WebGL falls back to the list board" doesn't happen; the player gets the flat floor that was supposedly removed.

The test suite didn't catch any of this, for two reasons. The change detector (`golden.js`) still plays only the two retired modes. Almost every UI test runs the flat floor, because `navigator.webdriver` turns it on, and players never get that floor.

What I checked:
- **Build.** A clean `git archive` copy with `node_modules` symlinked rebuilds `index.html`, `sw.js` and `3d/map3d.js` byte for byte. The working tree at HEAD `5c0e8c6` is the same tree as `21e121a`.
- **Unit tests and lint.** `npm test`: 1134 `ok` lines, no `FAIL`, exit 0. `npm run lint`: clean.
- **UI tests.** These pass: `shape_test`, `week_test`, `pay_test`, `depth_test`, `floor_test`, `keys_test`.
- **Engine hygiene.** The engine never calls `Math.random`, `Date` or `performance.now`.
- **Saves.** `G` stays plain JSON. A v0.46.1 (live) save loads into v0.54 and plays to the end at every level and mode (`fwd.js`).

My scripts are in `/tmp/claude-0/-home-user/286dd7cf-48a1-5847-834d-1aabfe7b01a4/scratchpad/r16/r1/`.

## 2. Score: 6 / 10

The data-driven parts are tidy. `CARDS` with `fx`, one `lv()` with an identity cache, `payerOf` hashed outside the dice, and `shapeScore` are all small and readable, and the rule tests pin them down.

Points come off for four things:
- The week is a UI-side state machine with no single owner.
- The engine and UI each keep their own copy of the collapse rule.
- `G.mode === 'md'` now means three different games, and the old labels still leak through.
- The release's own fallback claim doesn't hold where WebGL is missing.

Coverage is also weaker than the test counts suggest. Golden, the stream-sync check and the save round trip don't cover the mode that ships.

## 3. Findings, worst first

### R1.16-01 · Medium · The week's context lives in UI globals; three routes lose it or leak it into ordinary shifts
- **Where:**
  - `src/ui.js:3439-3449`: `weekStart` sets `U.weekGo` and `U.scen`, calls `start`, then restores `U.scen`.
  - `src/ui.js:3477`: `start` may return early to ask "replace your saved shift?".
  - `src/ui.js:3486-3487`: `start` reads `U.weekGo` and clears it.
  - `src/ui.js:3256-3257`: `replaceGo` and `replaceNo`.
  - `src/ui.js:3260`: `restart` calls `start(U.lvl)`.
- **What is wrong:** `weekStart` passes the night (week seed, index, cards, depth, the Friday disaster) to `start()` through `U.weekGo` and a temporary `U.scen`.
  - **A saved shift is on the device and the player taps Start today's week, then Start the new one.** `start` has already returned once, so `U.scen` is back to the player's own setting. `replaceGo` re-runs `start` with that setting, and Friday, "the hell shift … and one disaster", plays with **no scenario**. It is still recorded as the week's Friday.
  - **The same prompt, but the player taps Keep my shift.** `U.weekGo` is never cleared. The next regular shift from the menu gets the week's cards, the week's depth and the `G.week` tag. That shift's best score and stars are then stored under `oc-best4-ed-<level>` (`showReport`, `:3752`), with cards that changed arrival rates and the boarders.
  - **The player picks Restart this shift on a week night.** `start(U.lvl)` begins an untagged `w8`/`w8b`/`hell` shift with a random seed, no cards and no scenario. Its summary has no week box, and the week doesn't move. The same happens with Again on that summary (`:3271`).
- **How verified:** `python3 weekleak.py` and `python3 restart.py`:
  - Start the new one gives `level hell, scen none, cards quiet, week {"seed":20261207,"i":2}`.
  - After Keep my shift, `U.weekGo` is still set, and a Full Moon Friday then starts with `cards quiet` and `week {"seed":20261207,"i":2}`.
  - Restart gives `w8`, a new seed, and `week None`. The summary has no `.weekbox`, and `oc-run` stays at `i: 0`.
- **Fix:**
  - Pass the night as an explicit argument, for example `start(lvl, null, 0, { seed, week: {seed, i}, cards, depth, scen })`, and store it in `U.replaceAsk` with the rest.
  - Drop `U.weekGo` and the temporary swap of `U.scen`.
  - Make Restart and Again on a week night call `weekStart()`, or hide them.
  - Add a UI test for the replace prompt and for Restart.
- **Effort:** S.

### R1.16-02 · Medium · Without WebGL, players get the "removed" flat floor for good, with no message (the v0.54 fallback covers only file:// and a lost context)
- **Where:**
  - `src/map.js:588`: `if (!el || !OC3D.ok) { ld(false); return false; }`. This branch never sets `D3.failed`.
  - `src/ui.js:400`: `noFloor = () => !FLAT() && (location.protocol === 'file:' || D3.failed)`.
  - `src3d/map3d.js:757`: `OC3D.ok` is the WebGL probe.
  - `test/floor_test.py`: its docstring says "where it can't run (file://, no WebGL)", but it tests only file://.
- **What is wrong:** When the 3D module loads but the device has no WebGL, `use3d` returns false every frame and never marks the floor as failed. `noFloor()` stays false, so `floorFallback()` never runs. The flat SVG floor is fully visible, with no toast. The v0.54 commit and the comment at `ui.js:395` both say this case shows the list board. The comment at `map.js:580` ("If WebGL or the files are missing, the flat map shows as before") describes what actually happens.
- **How verified:** `python3 nogl.py` serves the build, sets `oc-flat = '0'`, and stubs `getContext('webgl*')` to return null. After 6 s the result is `{view: 'map', OC3D: true, ok: false, three: false, svgOpacity: '1'}`, and the screenshot shows the flat floor.
- **Fix:** In `use3d`, set `D3.failed = true` when `!OC3D.ok`. Add a no-WebGL case to `floor_test.py`, served, with `getContext` stubbed.
- **Effort:** S.

### R1.16-03 · Medium · A Payer side under 40% doesn't end the week, though the game warns that it will (two copies of the collapse rule)
- **Where:**
  - `src/ui.js:3453` (`weekRecord`): `E.SHAPE.filter(k => S[k] != null && S[k] < lim)`. `SHAPE` is the five sides, without `payer`.
  - `src/ui.js:3471-3474` (`weekWatch`) uses `E.weakSides`.
  - `src/engine.js:1004` (`weakSides`) uses `shapeKeys`, which includes `payer`.
- **What is wrong:** During a week shift, `weekWatch` toasts "Week warning: Payer is at 20%. Under 40% at the end of the shift ends the week." At the end of the shift, `weekRecord` checks only the five base sides, so the week carries on. The week box also says "A side under 40% … ends the week". CLAUDE.md says the collapse uses `weakSides`. It doesn't: the UI keeps its own copy of the rule, and that copy drifted when the sixth side was added.
- **How verified:** `python3 payer40.py` plays Monday with `G.stats.pay.harm = 8`:
  - During the shift, `weakSides(WARN)` is `[{"k":"payer","v":20}]`.
  - At the end, `report.shape.payer` is 20.
  - `oc-run` shows `"i":1,"end":null`, so the week goes on to Wednesday.
- **Fix:** Have the engine own the rule. Add `E.collapsed(shape, depth)` built on `shapeKeys`, and call it from `weekRecord` and `weekBoxHTML`. Or, if Payer is meant to be exempt, say so in the warning and the box. Add a test for each choice.
- **Effort:** S.

### R1.16-04 · Medium · The EMTALA card says "no insurance" about a patient who usually has insurance, and logs them as uninsured
- **Where:** `src/engine.js:166` (`emtalaPick`) and `src/engine.js:4476-4486` (`EV.emtala`).
- **What is wrong:**
  - `emtalaPick` takes the first unexamined ESI 3 to 5 patient, whatever their `p.pay`.
  - The card text says "Registration says **X** … has **no insurance**".
  - The payer log records `pay: 'self'`.
- After the exam the same patient's insurance shows as, for example, "Commercial insurance". The teaching content contradicts itself, and the M&M row names the wrong payer.
- **How verified:** `node emtala.js`, 40 week shifts, recording `p.pay` of the patient on the card. Their payers were `{ mcd: 12, com: 13, wc: 4, self: 6, mcr: 4, va: 1 }`, so 34 of 40 were not uninsured.
- **Fix:** Set `p.pay = 'self'` when the card fires. The payer is hidden until the exam, so this changes nothing the player could have seen. Or reword the card ("Finance wants to check insurance before the exam") and log `p.pay`. Add a rules26 assertion.
- **Effort:** S.

### R1.16-05 · Medium · The payer follows the arrival counter, not the patient: the same patient can have different insurance for two players, and a return visit can change it
- **Where:**
  - `src/engine.js:136-141` (`payerOf`) hashes `parseInt(p.id.slice(1))`.
  - `src/engine.js:1370` sets `id: 'p' + (G.nid++)`.
  - `src/engine.js:3768-3772` (`returnVisit`) makes a new patient with a new id and never copies `pay`.
- **What is wrong:**
  - `G.nid` counts every patient made, including return visits and arrivals held back by diversion or made by events. These depend on play, so the Nth arrival's id differs between players. The comment says "the payer comes from the patient's id … so no draw moves". No draw moves, but the payer is not stable for the patient.
  - The week is advertised as the same for everyone on the day. Yet two players on the same night see the same walk-in with different insurance, and so with different social-work and harm outcomes.
  - A return visit (the same name, "Back again") is given a fresh payer.
  - The stream-stable key `p.hk` already exists for this purpose (`golden.js` `facts()` uses it).
- **How verified:**
  - `node payer.js`: the same `w8` seed played two ways. Of 28 patients with the same stream key, 8 had different ids and 6 had different payers, for example `k1582113584.0: cpmod mcd -> self`.
  - `node ret.js`: over 40 week shifts, 33 of 53 return visits had a different payer from the first visit, for example `Helen C.: self -> mcd`.
- **Fix:**
  - Hash `p.hk`, falling back to the id when there is no `hk`.
  - Copy `pay` in `returnVisit`.
  - Add the payer to golden's `facts()` for a week stream check.
- **Effort:** S.

### R1.16-06 · Medium · The change detector and the stream and save checks don't cover the game that ships
- **Where:**
  - `test/golden.js:37-75`: `play()` calls `newGame(level, seed, { mode, scen })` with `mode` `'rn'` or `'md'`, and never `solo`.
  - The streams section uses `['rn','med'], ['rn','hard'], ['md','med']`.
  - The save round trip uses `mode: 'rn'` and `mode: 'md'`.
- **What is wrong:**
  - Since v0.42, every player shift, class codes included, is the one-mode game (`solo`). Week levels, cards, the payer, social work, EMTALA and depth exist only there.
  - golden fingerprints, stream sync ("what keeps a class in sync") and save round trips run only the Orientation and Lesson modes.
  - A change that desyncs class shifts in the one-mode game, or breaks a week save, passes `npm test`. `stress.js` added solo runs, but it checks only for stuck states and vitals, never determinism.
- **How verified:**
  - Code read.
  - Then my own checks with `node solo.js`. Stream sync holds today for `med`, `hard`, `w8b` with travel+quiet, and `hell` with pizza. Week saves round-trip identically on three seeds, with social work and EMTALA used.
  - So the code is right today, and nothing guards it.
- **Fix:**
  - Add `solo` runs (rush, med, a week level with two cards) to golden shifts and streams.
  - Add a week-shift save round trip with `G.cards`, `p.pay`, `G.sw` and an open EMTALA card.
  - Expect the one-time `golden:update`.
- **Effort:** S.

### R1.16-07 · Medium · `G.mode === 'md'` now means three games; old role labels and the old help leak into the one-mode game
- **Where:**
  - `src/ui.js:3327`: `resumeSave` sets `U.mode = d.G.mode`. That is `'md'` for every one-mode save, and `start()` then passes `mode: 'md'`.
  - `src/ui.js:3346`: the Learn screen's Orientation part toggle reads `U.mode`.
  - `src/ui.js:1778`: `helpHTML` outside a game reads `U.mode === 'md'` and shows `helpMD()`.
  - `src/ui.js:3418`: the replace prompt.
  - `src/ui.js:3142`: the Share text.
  - `src/ui.js:3514-3516`: `VERDICT_MD`.
- **What is wrong:** One-mode games keep `G.mode === 'md'`. `U.mode` was re-purposed to mean "which Orientation part", but a resume overwrites it.
  - After resuming any shift, the Learn screen has silently switched to "2. The patients".
  - How to play from the menu shows the retired attending help: "You're an attending … The charge nurse runs the board. You run the medicine."
  - The replace prompt calls a one-mode save "Attending, Manic Monday".
  - The Share line says "Attending".
  - The summary verdict is "Attending of the year. The residents want to copy your orders."
- The engine has 46 `G.mode` comparisons and the UI has `MD()`, `SOLO()` and `DOC()`. Every new label has to pick the right one, and these didn't.
- **How verified:** `python3 umode2.py`:
  - The replace prompt reads "(Attending, Manic Monday, paused at 07:00)".
  - After Resume, `U.mode` is `md`, and Learn shows `false:1. The board | true:2. The patients`.
  - Help reads "How to work a shift / You're an attending … The charge nurse runs the board."
- **Fix:**
  - Give the one-mode game its own mode value (`'ed'`), or keep `U.mode` and `G.mode` apart: `resumeSave` must not write the Orientation part.
  - Route every role label through one `roleName(G or R)` helper (Full ED, Attending, Charge nurse).
- **Effort:** S to M.

### R1.16-08 · Low · The flat floor still shows to players while the 3D floor loads
- **Where:**
  - `src/map.js:589`: `if (!window.OC3D) { load3d(); … return false; }` runs and `off3d()` follows.
  - `src/style.css:517`: only `#map.three > svg.floor` is hidden.
- **What is wrong:** Until the 631 KB `3d/map3d.js` has loaded and `init` has added `.three`, the full flat floor is drawn, opaque and tappable, under a "Loading the 3D floor…" pill. On a first visit or a slow phone, that is every shift's opening seconds.
- **How verified:** `python3 load3d.py`, served, with the script delayed 4 s. `three: false`, `ld3d: true`, `svgOpacity: '1'`, and the screenshot `load3d.png` shows the flat floor.
- **Fix:** Hide `svg.floor` unless `FLAT()`, for example with a `body.flat` class, and show a neutral placeholder while `ld3d` is on. Or pause the shift until 3D is ready.
- **Effort:** S.

### R1.16-09 · Low · The invisible SVG floor is rebuilt in full every frame for players
- **Where:** `src/map.js:684-748` (the room loop: text wrapping, icons, name tags), `:681` (`mSigns`) and `:749` (`mNames`).
- **What is wrong:** Since v0.54, players never see this layer, which sits at opacity 0 under the canvas. Taps need only its geometry and `data-act`. It is still rebuilt at full detail about nine times a second: 1093 nodes, including 190 `<text>`, plus two-line wrapping by trial.
- **How verified:** `python3 cost.py` on a Full Moon board at 3D low detail. `render()` takes 6.9 ms in the floor view and 2.0 ms in the list view on desktop Chromium, with 3D drawn on its own frame. A phone is several times slower.
- **Fix:** When `on3d`, skip the room words, icons and names, and keep only the `<g>` targets and aria labels. Or build the static hit layer once and update classes.
- **Effort:** S to M.

### R1.16-10 · Low · `FLAT()` is keyed on `navigator.webdriver`, so most UI tests exercise a floor no player gets
- **Where:** `src/ui.js:399`. `map_test`, `tap_test`, `finger_test`, `train_test`, `md_ui_test` and others run on file:// with webdriver.
- **What is wrong:**
  - Under automation the flat floor and its 3D switch come back.
  - The tap-size sweep (`tap_test.py`), the "Which one?" rule and `fz()` label sizes are all checked on a drawing players never see.
  - What players get (the 3D floor, or the list board) is covered only by the served `cam3d_test`, `map3d_life_test`, `map3d_test`, and the file:// half of `floor_test`.
  - That is how R1.16-02 shipped.
  - It also changes behaviour for any real user whose browser reports webdriver.
- **How verified:** Code read. `floor_test.py` has to set `oc-flat = '0'` to see the player path.
- **Fix:** Have the tests opt in explicitly with `oc-flat = '1'` in `_browser.py`'s init script, and drop the `navigator.webdriver` default. Move tap and label sweeps to the list board and to the 3D hit targets (`tgt3d`).
- **Effort:** M.

### R1.16-11 · Low · A week night can be replayed without limit, with the same seed
- **Where:** `src/ui.js:3439-3449` (`weekStart`) and `:3451` (`weekRecord`).
- **What is wrong:** The run records a night only at its summary. Starting a night commits nothing. A player who is doing badly can go to the menu and start the week again, which replaces the save, and replay the same night. The seed is the same, so the arrivals are the same and already known. The result can be retried until a good one comes up. "Today's week is the same for everyone" then rewards retries.
- **How verified:** Code read. `weekStart` with `r.i` unchanged gives `mixSeed(r.seed, r.i)` again. In `weekleak.py` the replace prompt led to the same night's seed.
- **Fix:** Mark `r.started = r.i` when a night starts. If a night was started and not recorded, count it as abandoned, or end the week, or at least show it.
- **Effort:** S.

### R1.16-12 · Low · A corrupted `oc-run` throws on the week screen
- **Where:**
  - `src/ui.js:3426-3431` (`runGet`) validates the shape of the run but not each entry in `res`.
  - `src/ui.js:3462` (`weekBoxHTML`): `'☆'.repeat(3 - x.stars)` and the raw `${x.avg}`.
- **What is wrong:** `stars: 5` throws `RangeError: Invalid count value: -2`, and the Run a week screen doesn't open. R3.13-06 set the rule that a bad stored value can't blank the menu (`bestStars` clamps). `avg` is also put into the HTML unescaped. That is self-XSS only, since it comes from the player's own storage.
- **How verified:** `python3 badrun.py`: pageerror `Invalid count value: -2`, and the menu stays on Main.
- **Fix:** In `runGet`, clamp every `res` entry: `stars` to an integer from 0 to 3, `avg` to a number from 0 to 100, `lvl` to a key in `LEVELS`.
- **Effort:** S.

### R1.16-13 · Low · Rule tests with vacuous or skippable assertions
- **Where:**
  - `test/rules21.js:68`: `assert(OC.seenLim ? … : true, …)`.
  - `test/rules21.js:42`: `if (c && c.kind === 'consult') { … } else assert(false …)`. This one is fine.
  - `test/rules21.js` code block: `if (q.code && !q.code.me && q.ev === 'doing')`, which silently skips "Direct the code".
  - `test/rules26.js:26`: `if (C) { … }` after an assertion, so the EMTALA consequences go unchecked if the card never comes.
- **What is wrong:** A refactor that renames `seenLim`, or a seed that never reaches the branch, turns these into passes that check nothing.
- **How verified:** Code read.
- **Fix:** Assert the precondition, then run the body without a guard.
- **Effort:** S.

### R1.16-14 · Low · Carried over: the score-tag tables are still duplicated (R1.15-11)
- **Where:** `src/ui.js:3576` (`SC_TAGS`) and `src/engine.js:962-963` (`SC_OF`).
- **What is wrong:** The two lists are identical today. They are still kept in sync by hand.
- **How verified:** Diff read.
- **Fix:** As in round 15: export `SC_OF` and derive `SC_TAGS` from it.
- **Effort:** S.

### R1.16-15 · Nitpick · Hygiene and drift
- **`start(lvl, lesson, chapter, code)` is overloaded.** The `code` argument now carries a week seed (`{ seed, code: null }`). As a side effect, week shifts are always clear weather (`wx: lesson || code ? 'clear'`), which nothing documents.
- **The UI writes engine state.** `g().week = {…}` at `ui.js:3487` and `g().tr.lesson` add `G` fields that `newGame` doesn't know about. The shape of the save is defined in two files.
- **The roguelite logic sits in "static data".** `socialWork`, `swTick`, `payScore` (which calls `mdScores`, 800 lines later) and the generic `rot` helper live in that section of `engine.js`.
- **Hash-key overlap.** `seedOf(G.seed, 7000 + n)` (`payerOf`) overlaps `seedOf(G.seed, 7777)` and `7778` (the EMTALA time and answer order) for patients p777 and p778. `cardDraw` uses `% (j + 1)` with a small modulo bias.
- **`lv()` caches in module globals.** `LVC`, `LVG` and `LVK` are mutable engine state outside `G`. They are safe today only because of the identity check.
- **The week hint overclaims.** "Today's week is the same for everyone at your rank" holds only until the first card pick, because cards change arrival rates.
- **Labels drift.** `PILL_HELP.adm` says "Admin: flow and cost" while the chip is labelled Flow. The class-results CSV labels every one-mode result "Attending" (`ui.js:2545`).
- **Docs drift.** CLAUDE.md says engine ~5,100 lines (it is 5,658), ui ~3,500 (4,053) and ~980 test lines (1,134). CLAUDE.md says the week collapse uses `weakSides` (see R1.16-03). `ui.js:395` dates the floor removal to "v0.53" (it was v0.54). `map.js:580` still promises the flat map as the fallback.
- **Line length.** `ui.js` lines over 300 characters went from 270 to 290, the longest is 1,869, and 42 are over 600.

## Counts by severity

| Severity | Count | IDs |
|---|---|---|
| Critical | 0 | |
| High | 0 | |
| Medium | 7 | R1.16-01 to R1.16-07 |
| Low | 7 | R1.16-08 to R1.16-14 |
| Nitpick | 1 | R1.16-15 |
