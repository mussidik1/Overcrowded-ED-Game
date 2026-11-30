# Reviewer 2 (DevOps, tooling, docs, legal): round 15, v0.33.0..v0.36.0 (79b6da4)

## 1. Verdict

**Ship behind the gate. It has already shipped.** `main` merged v0.36.0 at `15cd66a` (08:19 UTC), and Deploy run 46380667463 is green. This review is a post-mortem, not a gate.
The build mechanics are sound. The build reproduces byte for byte. `npm test`, lint and stress pass. The new tests run in CI and passed every time I ran them.
The weak spots are the paperwork and the CI signal. The release record stops at v0.35. Three docs are stale. The WebKit suite (Safari, the phone target) has failed on every one of the last six `main` runs, and nobody sees it because the job is `continue-on-error`. The Chrome UI suite has a seed-driven flake that has already turned a `main` run red.

## 2. Score: 7/10

## 3. What I verified (frozen copy, unless noted)

| Check | Result |
|---|---|
| Frozen copy vs commit `79b6da4` (engine, ui, map, css, index.html, sw.js, both workflows, package.json) | identical (`git show 79b6da4:<f> \| cmp`) |
| `npm run build`, then compare index.html, sw.js, 3d/map3d.js | all three byte-identical; cache `overcrowded-0.36.0-7e2c030b0f` |
| `npm test` | rc 0, 907 "ok" lines, no FAIL (CLAUDE.md says "~900": right) |
| `npm run lint` | clean |
| `npm run stress` | rc 0, 71 s, vitals in range |
| ecg_test / report_test / tap_test | pass (6 s / 10 s / 115 s); tap_test 3 of 3 runs pass |
| `LESSON=ecgread train_test`, `MODE=md finger_test`, map_test, events_test x3, imaging_test x2 | all pass |
| ui_test x3 | **1 of 3 FAIL** ("provider in triage saw 0 waiting patients") |
| CI on `3d` at `79b6da4` (run 46379185321) | green: rules, DB, Chrome UI. WebKit skipped (main only) |
| PAST_V | `['0.35.0']`, correct for v0.36.0. package.json and package-lock at 0.36.0 |
| New runtime files needing a pages.yml entry | none (ECGs are drawn in code; no new images) |
| ECG licensing | `ecgTrace`/`ecgSpec` (src/engine.js:4601-4700) are original: a Gaussian-sum heart-vector model with Einthoven/Goldberger projections. No copied code or data found. `ecgRng` is mulberry32 and `ecgHash` is FNV-1a, both public domain. No ECG images in `img/`. The claim holds |
| THIRD_PARTY_NOTICES.txt | unchanged and still fine. Nothing new in this range needs a notice |
| `node tools/credits.js` regenerates `img/CREDITS.md` | output identical to the committed file |

## 4. Findings, worst first

### R2.15-01 Medium: the WebKit (Safari) suite has failed on all six recent `main` runs, and the job hides it
- **Location:** `.github/workflows/tests.yml:118` (`continue-on-error: true # report only until map3d_test passes in WebKit`)
- **What is wrong:** the reason given for `continue-on-error` is out of date: map3d_test now passes in WebKit (`ci-results` webkit.txt for `6589ee5`). Even so, the job reports "success" while webkit.txt ends "SOME FAILED". It has failed on every `main` push in `ci-results` history: `aa308d1`, `0c999de`, `78916ef`, `1ae8ab0`, `2b4a2fc` and `6589ee5`. v0.35 added a **new** failure: `crash_test` "Tab stays on the crash card (OUT:BODY,in)" and "Tab stays inside an open patient sheet". These are on top of the long-standing `class_test` "Tab ... stays inside the open sheet (13 of 41 left it)". Safari on the iPhone is the main platform.
- **Verified:** `git fetch origin ci-results`, then `git show <c>:webkit.txt` for the last six commits. `gh run view 46365940570`: WebKit job conclusion "success" while the file says FAIL.
- **Fix:** drop `continue-on-error`, or make the save job fail the run when webkit.txt says SOME FAILED. Fix the focus trap or the test: WebKit doesn't Tab to buttons unless "Press Tab to highlight each item" is on, so the test may need `page.keyboard` with that preference, or a WebKit-specific expectation. Correct the comment either way.
- **Effort:** 1 to 2 h.

### R2.15-02 Medium: ui_test plays a random-seed shift, so it is flaky, and it already turned `main` red
- **Location:** `test/ui_test.py:113` and `:217`. The seed comes from `src/ui.js:3258` (`Math.random()` in `start()`).
- **What is wrong:** ui_test starts through the UI, so every run plays a different shift. Checks that depend on the board ("placed N triaged patients", "provider in triage saw N") pass or fail by luck. The v0.35 `main` Tests run 46365940570 failed on "placed 1 triaged patients by tapping", although the same code was green on `3d`. Locally it failed 1 run in 3 on another check. CLAUDE.md says "Tests green at the exact commit" is the merge gate, and a coin-flip test erodes that gate: people learn to re-run red. imaging_test also went red once on `c3afdb5` (run 46361604767, `Locator.tap` timeout); `7e95f40` patched it. The new ecg/report/tap tests also start with `OCUI.start(level)` and no seed (tap_test.py:129, report_test.py:29/49/97, ecg_test.py:27/51). They inject their own patients, so they are steadier, but they carry the same risk.
- **Verified:** ui_test x3 locally (pass, pass, FAIL). `gh run view 46365940570 --log-failed`.
- **Fix:** add a test hook (for example `OCUI.start(level, null, null, null, seed)`, or `window.__seed` read by `start()`) and give every UI test a fixed seed. Or use the botStep loop pattern ui_test already uses at :300, which tries seeds until a precondition holds.
- **Effort:** 1 h.

### R2.15-03 Medium: no release record for v0.36.0, and spec STATUS stops at v0.34
- **Location:** `spec/RELEASE.md` (the top entry is v0.35.0), `spec/STATUS.md:6`
- **What is wrong:** v0.34 and v0.35 each got a RELEASE.md entry; v0.36.0, now live, got none. It should say what it replaces (`6589ee5`), that the database didn't change, how it was reviewed (or that it wasn't), and whether the phone check ran. STATUS "Current stage" still reads "v0.34.0 ... merged it behind the gate (Nov 28)". It doesn't record v0.35 (released 06:23 Nov 30) or v0.36 (08:19 Nov 30). CLAUDE.md says the history of record is the owner's Project doc, but these repo files claim to be current and are wrong.
- **Verified:** `git show 79b6da4:spec/RELEASE.md | head`, `spec/STATUS.md`, `git log origin/main`.
- **Fix:** add the v0.36.0 entry and update the STATUS current stage, on `3d`.
- **Effort:** 15 min.

### R2.15-04 Medium (process): v0.36.0 was merged and deployed before its own release review
- **Location:** `origin/main` `15cd66a`. CLAUDE.md "Working with the owner" and "Before a merge into `main`".
- **What is wrong:** the owner's Nov 30 rule pauses the six-reviewer round, which permits this. But the merge came 16 seconds after the `3d` Tests run went green (08:18:55, then 08:19:11). There is no evidence that `docs/SMOKE.md` was run on a phone, which CLAUDE.md still requires before a merge. STATUS shows the owner already merged v0.33 before the phone check. Any finding here ships unfixed until v0.36.1.
- **Verified:** `gh run view 46379185321` job times; `git log --format='%h %p %ad'` on main.
- **Fix:** either record in CLAUDE.md that the phone check is paused with the reviews, or record each phone check (date, device) in the RELEASE.md entry. Don't run release reviews after the merge; they can't gate anything.
- **Effort:** 10 min (docs).

### R2.15-05 Low: docs/SMOKE.md still lists a known exception that v0.36 fixed
- **Location:** `docs/SMOKE.md:34`: "Known exception (R4.13-06/07): floor-plan labels and the list board's pod chips are still small."
- **What is wrong:** v0.36 closed R4.13-06/07 (round13/STATUS.md:46-47; `fz()`/FS12; tap_test reports 0 controls under 44 px). The tester is told to accept small labels that are now a regression check. Two lines above it, the new v0.36 lines say "every label on the floor is readable", which contradicts it.
- **Verified:** `grep -n "Known exception" docs/SMOKE.md`; tap_test output.
- **Fix:** replace it with: "Floor-plan labels are 12 px or more; pod chips take a 44 px tap. Exception: pod signs on the sideways flat floor keep their 97x27 shape. The 3D floor's labels are not measured."
- **Effort:** 5 min.

### R2.15-06 Low: README Development section is stale
- **Location:** `README.md:246`, `:252`, `:263-266`
- **What is wrong:**
  - "rules.js to rules15.js, about 800 checks": it runs through rules17.js and prints 907.
  - "map_test.py ... (93 checks)": it prints 104.
  - `ecg_test.py` is missing from the list (tap_test and report_test were added).
  - The `LESSON=` line lists "stroke, heart, sepsis, bleed, breath, od, belly, or falls". It doesn't mention `ecgread` (the v0.35 lesson, which has its own "Practice" kind) or the `c_<case>` lessons.
- **Verified:** `npm test | grep -c ok`; `map_test` output (104 ok); `grep ecg_test README.md` finds nothing.
- **Fix:** update the four lines.
- **Effort:** 10 min.

### R2.15-07 Low: round 13 R2 carry-overs are still open, two releases on
- **Location:** `docs/audit/round13/STATUS.md:51` lists R2.13-03 and R2.13-04 as open.
- **What is wrong:**
  - **R2.13-04 (lint):** `eslint.config.js:15` still gives `src/engine.js` the browser and node globals, and `Math.random` isn't banned. The engine has 0 uses today (grep), but nothing stops one.
  - **R2.13-03:** events_test passed 3 of 3 for me. It may be fixed by accident; if so, close it in STATUS.
  - **R2.13-08:** `3d/map3d.js` still drops the meshoptimizer `//` notice (0 matches). THIRD_PARTY_NOTICES covers it on the site, but not inside the bundle.
- **Verified:** `cat eslint.config.js`; `grep -c meshoptimizer 3d/map3d.js`; events_test x3.
- **Fix:** `no-restricted-properties` on `Math.random` for engine.js, plus a short explicit globals list. Close or re-confirm R2.13-03.
- **Effort:** 30 min.

### R2.15-08 Low: there is no CI coverage for the ecgread lesson or the attending finger test in Chrome
- **Location:** `.github/workflows/tests.yml:89-94`
- **What is wrong:** the Chrome job runs `train_test` only with MODE=rn and MODE=md, and the WebKit job runs only `LESSON=heart`. The new ecgread lesson (v0.35) is never played in CI, although CLAUDE.md says a lesson sweep should run per key. `finger_test` runs only in WebKit, which is report-only (R2.15-01). In practice it gets no enforced CI.
- **Verified:** grep of tests.yml; `LESSON=ecgread` passes locally in 9 s, so adding it costs little.
- **Fix:** add `LESSON=ecgread` (and ideally a loop over the 12 non-case lessons; each takes seconds) to the Chrome job.
- **Effort:** 15 min.

### R2.15-09 Nitpick: README release paragraphs are out of order
- **Location:** `README.md:55`. The v0.32.0 paragraph sits above v0.36/v0.35/v0.34/v0.33. This predates the range, but it got worse: the new paragraphs went in under the misplaced v0.32 one.
- **Fix:** move the v0.32.0 paragraph below v0.33.0. **Effort:** 2 min.

### R2.15-10 Nitpick: spec/02-SPEC.md puts AC7 before AC6
- **Location:** `spec/02-SPEC.md:52`. **Fix:** move AC7 after AC6. **Effort:** 1 min.

### R2.15-11 Nitpick: CLAUDE.md line counts are stale
- **Location:** CLAUDE.md Layout says engine.js is "~5,100 lines" (it is 5,305) and ui.js "~3,500" (3,672). map.js (1,017) has no count. **Fix:** update the counts or drop them. **Effort:** 1 min.

### R2.15-12 Nitpick: the ECG model credits no prior art
- **Location:** `src/engine.js:4601`. The Gaussian-sum vector ECG is a known published modelling approach (McSharry et al. 2003; Sameni et al. 2007). The code is original, so no licence obligation applies. For a teaching tool, one citation line in the comment or the About credits would help credibility, and it heads off a "where did this come from" question at a Steam review. **Effort:** 5 min.

### R2.15-13 Nitpick: a v1 career record converts Rush points at 3x
- **Location:** `src/ui.js:3421`. The carry-over multiplies all v1 points by 3. v1 gave 1 point per star on every level, but v2 gives a Rush star only 1, so a v1 player who played only Rushes is credited 3x. This is the documented choice (CLAUDE.md) and harmless, but the comment's claim of "the same rank on the new one" isn't exact. R5's call. **Effort:** none, or a comment.

## Summary

Critical 0, High 0, Medium 4 (R2.15-01 WebKit hidden failures, -02 seed flake, -03 missing release record, -04 merged before review/phone check), Low 4, Nitpick 5. Build reproducible; npm test (907 ok), lint and stress clean; new tests wired into CI and passing; ECG drawings original; no new third-party material.
