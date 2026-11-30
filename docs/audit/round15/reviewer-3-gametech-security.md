# Reviewer 3: game tech, performance, security and privacy (round 15, v0.33.0..v0.36.0)

Frozen copy built (`npm run build`, output identical to the committed `index.html`). `npm test` (907 ok, exit 0), `npm run lint` (clean), `gate_test.py`, `ecg_test.py`, `report_test.py`, `crash_test.py`, `tap_test.py` all pass. My probe scripts are in `scratchpad/r15/r3/t/`.

## 1. Verdict

**Do not ship as is.** One High: every ECG SVG gets a fresh pattern id on every render. Because of that, the attending's ECG block and the ECG lesson card are torn down and rebuilt about 9 times a second. That drops mouse clicks on STEMI / No STEMI and loses keyboard focus in the ECG lesson. The fix is about one line. Everything else is Medium or below. CSP, escaping, the gate and privacy are all sound.

## 2. Score: 7/10

## 3. Findings, worst first

### R3.15-01 High: the ECG markup changes every frame, so its buttons are rebuilt about 9 times a second (mouse clicks dropped, keyboard focus lost, CPU wasted)
- **Where:** `src/ui.js` `ecgSVG()`, line ~1176: `const pid = 'ecgg' + (ecgSVG.n = (ecgSVG.n || 0) + 1);`. Used by `ecgBlock` (patient sheet), `coachHTML` (the `ecgread` lesson) and `ecgLogHTML`.
- **What:** the pattern id is a counter, so each call returns a different string. `render()` runs about every 110 ms. On the sheet, `morph()` sees the top-level `.ecgbox` as changed and replaces it: the tracing, the thumbnail button and the STEMI / No STEMI / Repeat buttons. The coach card goes through `setH()` (plain `innerHTML`), so the whole lesson card is replaced, Got it and the quiz buttons included.
- **Verified:**
  - A MutationObserver on `#sheet` saw `.ecgbox` replaced 26 times in 3 s. The original button node was disconnected.
  - Mouse sign rate on No STEMI, 12 tries at each hold time (`clickrate.py`): hold 0 ms: 12/12; 50 ms: 5/12; 100 ms: 2/12; 150 ms: 0/12. A normal mouse click lasts 80 to 150 ms, so a classroom laptop or Chromebook misses most signatures, with no feedback. The thumbnail (open full screen) has the same problem.
  - ECG lesson: focus Exit, wait 400 ms, and `document.activeElement` is BODY, so Enter does nothing (`kbd.py`). The same test on the `stroke` lesson keeps focus. A slow mouse click on Got it does not advance either (`lesson.py`). In the test, Playwright's `bounding_box()` on the coach button returned None because the node was replaced between query and measure.
  - Cost: the sheet holds about 124 KB of markup and 10,000 polyline points. It is re-parsed by `morph()` every frame and re-laid-out on replacement. At 4x CPU throttle on the list board, main-thread task time over 5 s was 2.72 s with the ECG sheet open vs 1.68 s without (+62%). Script time doubled (`perf2.py`).
- **Touch:** real taps on phones are fine (mousedown/up/click fire together at touchend; checked with `touchscreen.tap`).
- **Fix:** derive the id from the cache key, e.g. `const pid = 'ecgg' + ecgHash(key)` (or store a per-key id in `ECG_CACHE`), so the same ECG gives the same string every frame. Two copies of the same ECG on one page (sheet plus viewer) can share defs harmlessly. Add a test: render twice, and the `.ecgbox` node is the same node and `#coach` keeps focus.
- **Effort:** 15 minutes plus a test.

### R3.15-02 Medium: an ECG already scored (the patient left) can still be signed, which double counts it and announces a cath lab for a gone patient
- **Where:** `src/engine.js:3690` `ecgPending = p => (p && p.ecgs || []).find(e => !e.pick)`, and `ecgSign` at 3691. Neither checks `e.done` or `p.loc === 'gone'`.
- **What:** `settleEcg` marks an unsigned ECG `done` and counts it in `ecgUnsigned`, but `ecgPending` still returns it. The full-screen viewer (`openEcg`) does not pause the game and keeps its STEMI / No STEMI buttons. An attending reading a triage ECG full screen while that patient walks out (LWBS) or is discharged can still sign it afterwards. Signing then sets `ecgSigned++` and posts "Cath lab activated for …" for someone who has left. The summary reads "0 of 2 right" for one ECG.
- **Verified:** `node r3/t/late.js src/engine.js` gives, after `settleEcg`: `unsigned:1, pending:true`. `ecgSign(p.id,'stemi')` then returns `{ok:true}`, with stats `signed:1, unsigned:1`.
- **Fix:** `ecgPending` should skip `e.done`. `ecgSign` should refuse `p.loc === 'gone'`. `openEcg` should re-check `ecgPending` before acting, or close when the patient leaves.
- **Effort:** 20 minutes plus a rule test.

### R3.15-03 Low: rolling back to v0.35 or earlier wipes every player's career rank
- **Where:** `src/ui.js` `career()`, which now writes `v: 2`. The v0.35 code accepts only `c.v === 1`.
- **What:** the v1 to v2 upgrade itself is correct. It converts on read, persists only in `careerAdd`, and cannot be applied twice. But the procedure in CLAUDE.md, "Rolling back: git revert -m 1", puts back code that sees a v2 record as broken, returns a fresh record, and overwrites it at the end of the next shift. Rank is lost for good on every device that played v0.36.
- **Fix:** keep `v: 1` and add a `scale: 3` field (old code ignores unknown fields), or write the v2 record under a new key and leave `oc-career` v1 in place. Otherwise, note in the release notes that a rollback resets rank.
- **Effort:** 15 minutes.

### R3.15-04 Low: the new slur list is client-only, and the server accepts any initials
- **Where:** `src/ui.js` `CB_RUDE_I` (F-136). `supabase/`: no name filter (grep for profanity in the SQL finds nothing).
- **What:** F-136 says slurs are blocked as initials. They are blocked only in the game. The repo is public and the RPC is open, so a direct `cb_submit` call can put "NIGR" or "KKK" on an instructor's results list. Class results are instructor-only, so the harm is limited, but the claim is too strong.
- **Fix:** mirror the list in `cb_submit` (a new migration, with owner approval) and add the refused names to `client_call.json`. Or reword F-136 as "the game refuses".
- **Effort:** 1 hour (migration plus contract).

### R3.15-05 Low: the summary prints the stored `R.litPeak` without escaping, and corrupt new fields in a stored summary throw outside the crash guard
- **Where:** `src/ui.js` `scoreCardsHTML`: `Legal risk peaked at ${R.litPeak != null ? R.litPeak : R.lit}%`. `litHTML` uses `${L}%` with `L = Math.max(R.litPeak, …)` (that one is a number, so it is safe). `ecgLogHTML`: `(R.ecgLog || []).slice(0, 8).map`.
- **Verified (`corrupt.py`):**
  - With `oc-last-report` edited to `litPeak: "<img src=x onerror=…>"`, Last summary inserts a live `<img>` into `#report`. The CSP blocks the handler, so this is defence in depth and self-XSS only.
  - With `ecgLog: "x"`: page error `L.map is not a function`. With `ecgLog: [null]`: `Cannot read properties of null`. Both leave the report scene half drawn. Neither error is guarded (`U.scene !== 'game'`).
- **Fix:** `(R.litPeak | 0)` (or `esc`). Give `ecgLog` an `Array.isArray` check and skip non-object items. Better still, add a small shape check in `lastReport()` like `saveShape`.
- **Effort:** 20 minutes.

### R3.15-06 Low: the cold ECG build is slow on a phone, and the cache can hold about 5 MB of strings
- **Where:** `src/engine.js` `ecgTrace` (every sample loops over every beat, O(N x beats)). `src/ui.js` `ECG_CACHE` (cap 40 entries).
- **What:** on desktop Node, one 10 s, 12-lead trace takes 4 to 6 ms, and A-fib takes 11 ms. On a mid phone that is about 25 to 55 ms, plus building a 120 KB string. A summary with 4 review tracings stalls about 0.2 s when it opens. Each cached entry is about 120 KB, so 40 entries are about 5 MB on a low-memory phone.
- **Fix:** in the sample loop, only visit the beats near `tt` (a moving index). Cut the cache to about 12 entries, or store the points at 1 decimal (`toFixed(1)` on y as well).
- **Effort:** 30 minutes.

### R3.15-07 Nitpick: the full-screen ECG viewer signs outside the crash guard
- **Where:** `openEcg` click listener: `ACT.ecgSign(...); closeViewer(); render();` is called directly, with `stopPropagation`, so `mapAct`'s try/catch never runs. There is no `window.onerror` either. An engine error here would be silent and leave the viewer state inconsistent.
- **Fix:** route through `mapAct(b, …)`, or wrap the call in `try { … } catch (e) { crash(e, 'ecgSign') }`.
- **Effort:** 5 minutes.

### R3.15-08 Nitpick: the "Which one?" path calls `render()` outside the crash guard
- **Where:** `mapAct`, the `many` branch: `U.sheet = {type:'pick', …}; render(); return;` sits before the `try`.
- **Fix:** move it inside the same try/catch.
- **Effort:** 5 minutes.

### R3.15-09 Nitpick: `hitCache` (60 ms) almost never helps and can hand back detached nodes
- **Where:** `src/map.js` `floorTargets`.
- **What:** it is only called on a tap, so the cache only serves a second tap within 60 ms. Between frames, `setH` may already have replaced the cached nodes. That is harmless, because `mapAct` reads only `dataset`, but the cache adds state for no gain. Cold `hitAt` cost is 9.4 ms on the first call and 3.5 ms on average at 4x throttle on a busy Full Moon board (88 targets). That is fine without a cache.
- **Fix:** drop the cache, or key it on frame count.
- **Effort:** 5 minutes.

### R3.15-10 Nitpick: lesson quiz answers (`U.quiz`) are never cleared
- **Where:** `ACT.coachQuiz`.
- **What:** re-run `ecgread` and the practice cards show the old answer and "Right." / "Not this time." with no buttons, so the practice can't be retaken in the same session.
- **Fix:** clear `U.quiz` in `start('train', k)`.
- **Effort:** 2 minutes.

### Checked and clean
- **Escaping:** `pickHTML` (labels taken from already-escaped `aria-label` and run through `esc` again), `ecgBlock`, `openEcg` (name, cap, reading), `ecgLogHTML` (name, reading, why), `dxWhy` (key, find, plain, dx), `dxBlock` "your read", `pathRows` ECG row. `ecgSVG` emits only constants and numbers. The label regex in `pickHTML` is anchored and linear.
- **CSP:** unchanged. The two inline script hashes in the meta tag match the actual inline scripts (recomputed). No `on*=` attributes anywhere in the built page.
- **Gate:** an empty or all-spaces password makes no network call (code at `gate()` plus `gate_test.py` line 45 counts calls). The old error is cleared and focus stays in the box.
- **Privacy:** `cbArgs` and the `p_stats` keys are unchanged in this range. Initials are still never stored. ECG results are not sent. `p_score` is now the averaged own score (legal from peak). Its meaning changed, but no new data is sent.
- **Saves:** `p.ecgs`, `G.litPeak`, `p.ecgRepeat` and `p.ecgRepeatDue` are plain JSON. Older saves without them are handled (`|| []`, `litPeak()` falls back to `G.lit`). Golden save round trips pass.
- **Map:** the 12 px label work (`fz`/FS12) showed no measurable per-frame regression against v0.33 at 4x throttle (noisy, within run-to-run spread). `mStatic` rebuilds only when FS12 changes by half a unit (3 rebuilds in a 20-step wheel zoom).

## Summary of counts

| Severity | Count |
|---|---|
| Critical | 0 |
| High | 1 (R3.15-01) |
| Medium | 1 (R3.15-02) |
| Low | 4 (R3.15-03, -04, -05, -06) |
| Nitpick | 4 (R3.15-07, -08, -09, -10) |
