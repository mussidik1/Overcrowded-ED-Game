# Reviewer 2 (DevOps, tooling, docs, legal): round 16, v0.36.1..v0.54.0 (`79b6da4..21e121a`)

## 1. Verdict

**Ship behind the gate only after the paperwork catches up. Nothing in the build is broken.** The build reproduces byte for byte. `npm test`, lint, stress and the database rules pass. All 25 UI test files run in the Chrome CI job, and CI is green at `21e121a`. The deploy publishes an allowlist and needs no new entry. The release check correctly refuses to publish v0.54.0 while migration `20261202120000_codeblack_google_gate` is unapplied.

The weak spots are around the build, not in it:
- **The Google gate's privacy notice** shows only after a person has already signed in with Google, and it leaves out data Supabase Auth keeps.
- **The gate's operations story** is missing. There is no runbook for the Google, redirect and TOTP setup or for the launch clean-up. `supabase/README.md` and CLAUDE.md's Backend section still describe the password gate. The release check doesn't look at the auth configuration the new gate depends on.
- **The docs that gate a merge are stale.** `docs/SMOKE.md` asks the phone tester to play roles that no longer exist. The README's player-facing sections describe the two-role game and a password gate.
- **Safari is still red and still hidden.** The WebKit suite failed on every one of the last eight `main` runs, and it runs none of this range's nine new UI tests.
- **The release record stops at v0.39,** while `main` is live at v0.46.1.

## 2. Score: 6/10

## 3. What I verified

| Check | Result |
|---|---|
| Frozen copy (`git archive 21e121a`), `npm run build`, compare | `index.html`, `sw.js` and `3d/map3d.js` byte-identical to the commit; cache `overcrowded-0.54.0-c6daf0613a` |
| `npm test` | rc 0, **1134** "ok" lines, 0 FAIL, 95 s |
| `npm run lint` | clean |
| `npm run stress` | rc 0, 90 s, vitals in range; 22 run groups = **344** shifts |
| `npm run db:test` (local PostgreSQL 16) | rc 0, 237 ok, "ALL DATABASE CHECKS PASSED"; fingerprint `4f78bbc5…` matches `supabase/tests/fingerprint.json` (it covers `t testers` and `f public.cb_tester_check()`) |
| UI tests run locally | floor, shape, week, pay, depth, keys and gate tests all pass (5 to 18 s each). `LESSON=c_tension`, `c_sickle`, `c_eclampsia` and `ecgread` pass (6 to 8 s each) |
| week_test against 8 faked dates (Dec 2026 to Mar 2027; the week's seed is the date) | 8 of 8 pass. I confirmed the override took (`oc-run` seed `20270214`) |
| CI at `21e121a` (run 47694390285) | Rules, Database and Chrome UI success; WebKit skipped (main only) |
| Every `test/*_test.py` in tests.yml's Chrome job | yes, all 25 (finger_test is new in Chrome, rn and md) |
| pages.yml vs runtime files | unchanged and sufficient: Rubik is inlined; `3d/` (people/raw included, which map3d.js loads) is copied whole; no new runtime file |
| Unapplied migration and the release check | `db_live.js:52` fails while live `db` < `20261202120000` and nothing is published. After the owner applies it, main's own db-watch still passes (live ahead of main). The order of steps holds |
| `tools/review_packets.js` in the copy vs committed `docs/clinical-review/` | identical |
| Tester or owner emails in the tree or in the range's history | none (only `example.com`, `a@b.com`, `sam@school.edu` test strings) |
| Rubik licence | `@fontsource/rubik` 5.3.0, OFL-1.1 in the lockfile; the notice and copyright are copied verbatim into THIRD_PARTY_NOTICES.txt; credited in About (ui.js:3400) |
| mesh2motion CC0 claim | not verifiable from here (the GitHub REST proxy refuses that repository). Unchanged since round 13 |

## 4. Findings, worst first

### R2.16-01 · Medium · The Google gate collects personal data before any privacy notice, and the notice is incomplete
- **Where:** `src/ui.js:3960` (the gate card), `src/ui.js:4027` (`boot` runs `gate()` before `boot2`, which shows the welcome/About page), `src/ui.js:3388-3399` (the notice), `src/backend.json` (`"contact": ""`)
- **What is wrong:**
  - **No notice before sign-in.** The gate card says only "In private testing." and offers Sign in with Google. It has no link to the privacy text. The privacy text lives on the About page, which can be reached only after the gate opens. So a visitor's Google account (email, name, picture) reaches Supabase before they can read anything about it. That includes anyone who isn't a tester, since any Google account that tries gets an `auth.users` row.
  - **What the notice leaves out:**
    - Supabase Auth also keeps the Google account id (`auth.identities`).
    - It keeps the IP address and user agent of each session and refresh (`auth.sessions`, `auth.audit_log_entries`). Those are database rows kept until deleted, not the "a day, free plan" log retention the notice describes for addresses.
    - Non-testers' accounts are kept too. The notice speaks only of "testers".
    - The session tokens are kept on the device (`oc-auth`), which sits awkwardly with "Your progress stays on this device".
    - There is no deletion contact before launch (`contact` is empty), although names and emails are now held.
  - **A stale line.** ui.js:3399 still says "On this test site, the same database checks the test password." The password was removed in v0.47.
  - **A misleading heading.** The gate paragraph sits under the heading "Privacy details: class results".
- **How verified:** I read `gate()` and `boot()`, and the gate card markup has no link. gate_test's screenshots (`test/shots/gate_*.png`) show the card alone. The Supabase Auth tables are standard GoTrue; I couldn't inspect the live project (out of bounds).
- **Fix:**
  - Put one line and a link on the gate card: "Signing in sends your Google email, name and picture to our database (Supabase). Details." The link opens a small privacy sheet, available before sign-in.
  - Add to the notice: the account id, the IP address and browser kept per sign-in until launch, and that an account not on the list is also deleted at launch. Set a contact, or say how to ask for deletion.
  - Delete the "test password" sentence and rename the heading to "Privacy details".
- **Effort:** 1 h.

### R2.16-02 · Medium · No runbook for the Google gate; the database docs still describe the password gate
- **Where:** `supabase/README.md:3` and `:68-78` ("The gate"); `CLAUDE.md:155` (Backend: "`rpc/cb_gate_on`, `rpc/cb_gate_check`: the password gate"; `cb_tester_check` isn't listed); no other doc
- **What is wrong:** v0.47 can't work until someone outside the repo configures the following, and nothing in the repo says what or how:
  - the Supabase Google provider (client id and secret from a Google Cloud OAuth app, with its consent screen and publishing status);
  - the redirect allowlist. The game sends `redirect_to = location.origin + location.pathname` from edcodeblack.com, .net and the `*.github.io` path. One that isn't on the list falls back to the Site URL, and PKCE then fails, because the verifier is in the other origin's sessionStorage;
  - TOTP MFA turned on;
  - whether sign-ups stay open (if they do, any Google user gets an account).

  The launch steps the privacy notice promises (delete the testers' Auth users and the `codeblack.testers` rows) are written only in CLAUDE.md, not in `supabase/README.md`'s launch line. supabase/README's "The gate" section is the place an operator looks. It still explains only the password and says nothing about `codeblack.testers`, how to add a tester, or that the owner's row needs TOTP. The owner is "finishing the Google setup" right now, with no checklist.
- **How verified:** `git grep -i "redirect url\|Site URL\|OAuth consent\|TOTP\|MFA" -- '*.md'` finds only CLAUDE.md:41. I read supabase/README.md and CLAUDE.md lines 149-160.
- **Fix:** add a "Google sign-in (v0.47)" section to `supabase/README.md`: provider setup, the three redirect URLs, MFA on, the sign-up setting, adding and removing testers (SQL), and launch (gate off, delete the Auth users, delete the testers rows). Update the first line and CLAUDE.md:149-156 to list `cb_tester_check`.
- **Effort:** 45 min.

### R2.16-03 · Medium · The release check passes even when the new gate can't work
- **Where:** `test/db_live.js:52-58` and `:90` (the private-table loop lists `results, classes, salt, rate, migrations` and not `testers`)
- **What is wrong:** `db_live.js` was not touched in this range. For v0.54 it checks the migration name and the fingerprint, and that's all.
  - It never asks Supabase Auth whether Google sign-in is turned on. `GET /auth/v1/settings` is public and reports `external.google`.
  - It never calls `cb_tester_check` anonymously and expects `{"error":"signed_out"}`.
  - It never confirms `codeblack.testers`, the one table holding personal emails, is unreachable through the API.

  So a deploy after the migration but before the Google setup goes green and publishes a site where every tester, the owner included, sees an error at Sign in with Google. The way out is a rollback, or switching the gate off (which opens the site).
- **How verified:** I read db_live.js. The deploy's live-site checks (pages.yml:181) look only at static files.
- **Fix:** in db_live.js, once `hj.db >= '20261202120000'`:
  - `GET /auth/v1/settings` must show `external.google === true`;
  - `rpc/cb_tester_check` with no session must answer `signed_out` (or `ok` with the gate off);
  - add `testers` to the private-table loop.

  Three calls, no data read.
- **Effort:** 30 min.

### R2.16-04 · Medium · Safari (WebKit) is red on all eight recent `main` runs, still hidden, and blind to this range's tests
- **Where:** `.github/workflows/tests.yml:119` (`continue-on-error: true`), `:136-156` (the WebKit list)
- **What is wrong:**
  - **Red, and still reported as green.** `ci-results` webkit.txt ends "SOME FAILED" for every `main` push from `4714f8f` to `043b73c` (v0.39 to v0.46.1). Each time it is tap_test: "390x844: no screen is wider than the phone … menu (393 px wide) … turn-your-phone (396 px wide)", every screen 3 to 6 px too wide, which the test says makes the browser zoom the page out. `d0c202d` also failed ui_test. Round 15's fix (R2.15-01) added `::warning` lines but kept `continue-on-error`, so the job is still green.
  - **Blind to this range.** The WebKit list wasn't extended: shape, week, pay, depth, keys, cam3d, floor and map3d_life tests have never run in Safari's engine.
  - **Never run on `3d`.** v0.47 to v0.54 will first meet WebKit after they are live.
  - **One warning type can't fire.** The grep for `^FAIL ` misses the bare `FAIL` line `run()` writes, so a test that crashes without a CHECK FAILED line gives no warning.
- **How verified:** `git fetch origin ci-results`, then `git show <c>:webkit.txt` for the last 8 commits. I read tests.yml.
- **Fix:**
  - Decide whether the 393 px overflow is real on an iPhone. That is a SMOKE item: does any screen scroll sideways on an iPhone at 390 wide? Then fix it, or make tap_test's WebKit expectation explicit.
  - Then drop `continue-on-error`, add the eight new tests to the WebKit list, and run WebKit on `workflow_dispatch` from `3d` before each merge.
  - Grep `^FAIL$` too.
- **Effort:** 2 to 3 h.

### R2.16-05 · Medium · docs/SMOKE.md, the phone checklist that gates a merge, asks for things the game no longer has
- **Where:**
  - `docs/SMOKE.md:10` ("## Charge nurse (Manic Monday)")
  - `:19` ("## Attending (Manic Monday)")
  - `:29-31`
  - `:36` ("a message says the charge nurse put a patient on your list")
  - `:38` ("what each star needs (30, 24, 18; Rush 5, 4, 3)")
  - `:69` ("The summary shows seven scores")
- **What is wrong:** since v0.42 a regular shift has no role picker and no charge-nurse or attending game (CLAUDE.md, README v0.42). Whole sections can't be carried out. The star numbers are the old `SEEN_FOR`, not `SEEN_SOLO` (Rush 3/2/1, Manic Monday 11/8/6). Line 69's "seven scores" contradicts line 82's five-sided shape (v0.48) and the six-sided week shape (v0.51). A tester either skips these lines, which teaches people to skip the checklist, or reports false failures.
- **How verified:** I read SMOKE.md against `SEEN_SOLO` (engine.js:1017) and the v0.42/v0.48 README paragraphs.
- **Fix:** rewrite the two role sections as one "A shift (one mode)" section. Replace line 38 with the `SEEN_SOLO` numbers and line 69 with the shape. Move the attending-only lines under Learn (Lessons and Orientation part 2).
- **Effort:** 30 min.

### R2.16-06 · Medium · The README's player-facing description is the pre-v0.42 game behind a password
- **Where:**
  - `README.md:11` ("password-protected during private testing")
  - `:228` (class codes "for a role")
  - `:233-247` ("How a shift works: charge nurse", "Charge nurse scores")
  - `:250-262` ("How a shift works: attending", "graded on four own scores")
  - `:267` ("Medical direction packs (attending)")
- **What is wrong:** CLAUDE.md says "The README has the full player-facing description". The public front page of the repo, which instructors will read, describes two roles, four department scores and a password gate. Only the release paragraphs at the top say otherwise.
- **How verified:** I read the README against v0.42/v0.47/v0.48.
- **Fix:** replace the two "How a shift works" sections with one for the one-mode game: the board, Direct their care, medical direction through a doctor, the shape grade and the week. Fix line 11 to "Google sign-in for testers".
- **Effort:** 1 h.

### R2.16-07 · Medium (carry-over R2.15-03) · The release record stops at v0.39; seven live releases are unrecorded
- **Where:** `spec/RELEASE.md:1` (top entry v0.39.0); `spec/STATUS.md:6` ("Current stage: v0.36.0 released")
- **What is wrong:** `main` deployed v0.40.0 to v0.46.1 (eight Deploy runs, Dec 1 to 2). None has a RELEASE.md entry, and STATUS still names v0.36. Round 15 flagged the same gap one release in; it is now seven. Nothing records whether each live release ran SMOKE on a phone. v0.46.1's `main` push came 23 s after the `3d` Tests run went green (16:27:15, then 16:27:38). The repo files present themselves as current. CLAUDE.md says the owner's Project doc is the record, so either update these or label them historical.
- **How verified:** `gh api …/actions/runs?branch=main`, `spec/RELEASE.md`, `spec/STATUS.md`.
- **Fix:** add entries for v0.40 to v0.46.1 and for the coming v0.54.0 (replaces 0.46.1; database: migration 20261202120000, applied first; review: round 16). Or put "historical, see the owner's status doc" at the top of both files.
- **Effort:** 30 min.

### R2.16-08 · Low · The client contract doesn't know `cb_tester_check`
- **Where:** `supabase/tests/client_call.json` (no entry); CLAUDE.md ("Change it, ui.js and the SQL together"); supabase/README.md:51 step 2
- **What is wrong:** v0.47 added a call the game makes (ui.js:3996) and its answers (`ok`, `signed_out`, `not_tester`, `mfa`), but not to the contract. gate_test stubs the answers on its own (gate_test.py:28), so the SQL and the game can drift with every test green.
- **How verified:** `grep -o "cb_\w*" client_call.json`.
- **Fix:** add `calls.cb_tester_check: {}`, `answers.cb_tester_check: ["signed_out","not_tester","mfa"]` and `responses.cb_tester_check: ["ok"]`. Have privacy_test.sql check every listed answer is reachable (it already reaches all four), and gate_test take its stub answers from the file.
- **Effort:** 30 min.

### R2.16-09 · Low (carry-over R2.15-08) · None of the 46 lessons is played in enforced CI
- **Where:** `.github/workflows/tests.yml:89-93`
- **What is wrong:** the Chrome job plays both Orientations only. v0.53 added ten case lessons (`c_tension` … `c_sickle`) and `ecgread` is still unplayed. Only WebKit, which is report-only, plays `LESSON=heart`. rules10.js plays each case in the engine, but not the preceptor script, its highlights or its coach steps (`__coachErrs`).
- **How verified:** I grepped tests.yml. Four lessons passed locally in 6 to 8 s each, so the full 46 is about 5 minutes.
- **Fix:** `for L in $(node -e "…list lesson keys…"); do LESSON=$L timeout 120 python test/train_test.py || fail=1; done`.
- **Effort:** 20 min.

### R2.16-10 · Low (R2.15-02 half fixed) · Most UI tests still play an unseeded shift
- **Where:** `test/_browser.py:66` (`SEEDED_RANDOM`) is used by only events, map, md_ui and ui tests. floor_test.py:11, shape_test.py, cam3d_test.py and map3d_life_test.py call `OCUI.start(level)` with no seed or seeded random.
- **What is wrong:** the round-15 fix seeded the test that flaked and left the pattern in the new tests. They inject what they check, so they passed every time I ran them, but each run plays a different shift.
- **Fix:** add `ctx.add_init_script(SEEDED_RANDOM)` in `launch()`'s default context, or in each test.
- **Effort:** 20 min.

### R2.16-11 · Low · Lint skips the new `.mjs` tools; the engine's `Math.random` ban is still missing (R2.13-04, four rounds)
- **Where:** `eslint.config.js:20` (`'tools/**/*.js'`), `:17` (engine globals browser plus node, no `no-restricted-properties`)
- **What is wrong:** `tools/lint.js` passes `tools`, and ESLint picks up `tools/sty_people.mjs` and `tools/opt3d.mjs`, but no config block matches `.mjs`, so they get **no rules**. `npx eslint --print-config tools/sty_people.mjs` has no `no-undef`, while `tools/credits.js` has it. The CLAUDE.md rule "Never call Math.random() inside the engine" is still enforced only by luck (0 uses today).
- **Fix:** `files: ['tools/**/*.{js,mjs}']` with `sourceType` by extension; `'no-restricted-properties': ['error', { object: 'Math', property: 'random' }]` for `src/engine.js`.
- **Effort:** 15 min.

### R2.16-12 · Low · Test and tool docs are stale in README and CLAUDE.md (carry-over R2.15-06, worse)
- **Where:** `README.md:287` ("rules.js to rules15.js, about 800 checks": it is rules28.js and 1134); `README.md:292`, `CLAUDE.md:99` and `:179` ("188 shifts": it is 344); `README.md:296-305` (missing gate, about, class, events, ecg, map3d_life, cam3d, keys, shape, week, pay, depth and floor tests; map3d_test "switching back to flat", which v0.54 removed; the `LESSON=` list names 8 of 46 lessons and not `c_<case>`); `CLAUDE.md:174` ("~980 ok lines").
- **Fix:** update the numbers, or drop them and say "about a thousand".
- **Effort:** 15 min.

### R2.16-13 · Low · The private Claude copy ships the fonts and three.js without their notices; the bundle still drops meshoptimizer's (R2.13-08)
- **Where:** `tools/pack3d.js:11-14`; `build3d.js:2`
- **What is wrong:** pack3d writes index.html and 3d/ but not THIRD_PARTY_NOTICES.txt. That copy's About link ("Their notices are in THIRD_PARTY_NOTICES.txt") is a dead link, and OFL 1.1 condition 2 (each copy contains the notice) isn't met for Cardo and now Rubik. `grep -c "meshoptimizer\|Kapoulkine" 3d/map3d.js` = 0.
- **Fix:** copy THIRD_PARTY_NOTICES.txt in pack3d. Put a one-line `/* Cardo, Rubik: SIL OFL 1.1, see THIRD_PARTY_NOTICES.txt */` in the inlined `@font-face` CSS.
- **Effort:** 10 min.

### R2.16-14 · Low · The gate's own table and functions are outside the fingerprint
- **Where:** `supabase/migrations/20261125120000_codeblack_round6.sql:371` ("every cb_ API function but the gate's"); `supabase/tests/fingerprint.json`
- **What is wrong:** this was deliberate when the gate was a password nobody would edit. `cb_tester_check` now reads `public.cb_gate.gate_on`, and `cb_gate_on` decides whether the Google screen shows. A hand edit to either (or to the `cb_gate` row's policy) passes every deploy and the daily watch.
- **Fix:** in the next migration, add `cb_gate` (table definition, not the row) and the two `cb_gate_` functions to `fingerprint_parts`.
- **Effort:** 20 min.

### R2.16-15 · Low · The 3D asset pipeline can't be reproduced
- **Where:** `tools/sty_people.mjs:5` ("npm i --no-save them in a scratch folder"), `tools/opt3d.mjs:8-11`, `art/blender/README.md:7` (clones to `/tmp/x-mesh2motion-app`, unpinned)
- **What is wrong:** `@gltf-transform/*` and `meshoptimizer` are unpinned and not in devDependencies. The mesh2motion source has no pinned commit. sty_people restyles whatever it is given, so running it again on `3d/people` would quantize already-quantized textures. The pre-stylized originals aren't kept. The committed .glb files are the only copy.
- **Fix:** pin the tool packages (a `tools/package.json`, or devDependencies), record the mesh2motion commit in art/blender/README.md, and note that sty_people must run on the Blender output, not on `3d/`.
- **Effort:** 20 min.

### R2.16-16 · Nitpick · The migration's comment claims more than the check does
- **Where:** `supabase/migrations/20261202120000_codeblack_google_gate.sql:10` and `:46-47`; `supabase/tests/privacy_test.sql:446`
- **What is wrong:** "Only a session that signed in with Google counts". The code accepts any account whose `app_metadata.providers` includes `google`, which lists every linked identity, not how this session signed in (`amr`). The test covers only a pure email account. The owner rejected hardening, so fix only the words: "an account with a Google identity".
- **Effort:** 2 min.

### R2.16-17 · Nitpick · package-lock.json says 0.41.0
- **Where:** `package-lock.json:3,9`. package.json is 0.54.0. **Fix:** `npm install --package-lock-only`. **Effort:** 1 min.

### R2.16-18 · Nitpick · PAST_V's comment is from v0.36
- **Where:** `src/ui.js:2309`: `['0.46.1']` is right for v0.54 replacing the live v0.46.1, but the comment says "v0.36.0 replaces v0.35.0". **Effort:** 1 min.

### R2.16-19 · Nitpick · README release paragraphs are out of order (R2.15-09, worse)
- **Where:** `README.md:56-72`: v0.32.0, then 0.51, 0.52, 0.54, 0.53, 0.50, 0.49 … **Fix:** newest first, v0.32 below v0.33. **Effort:** 5 min.

### R2.16-20 · Nitpick · README Credits omits Rubik
- **Where:** `README.md:319` ("Set in Cardo …"). About (ui.js:3400) credits both. **Effort:** 1 min.

### R2.16-21 · Nitpick · CLAUDE.md line counts (R2.15-11)
- **Where:** Layout: engine.js "~5,100" (5,658), ui.js "~3,500" (4,053). **Effort:** 1 min.

### R2.16-22 · Nitpick · Once live is ahead of `main`, the daily watch stops comparing fingerprints
- **Where:** `test/db_live.js:57` compares the fingerprint only when `hj.db === LATEST`. Between the owner applying 20261202120000 and the merge, `main`'s watch runs with the live database ahead, so a bad paste goes unnoticed until the deploy. **Fix:** none needed if the merge follows quickly; otherwise compare against the newest fingerprint in the repo's history. **Effort:** none, or 30 min.

### R2.16-23 · Nitpick · A red intermediate merge on `3d`
- **Where:** run 47459112046 (`5600070`, "Merge v0.50.0"): map_test failed ("the menu has three parts") because v0.49 added Run a week. The earlier run on `30f3745` was cancelled by the next push, which hid it. It was fixed at `d9b17e1`. Pushing several merges at once means only the tip is tested. **Fix:** run the Chrome UI job locally, or wait for green, before stacking merges. **Effort:** process.

## Summary

| Severity | Count | Ids |
|---|---|---|
| Critical | 0 | |
| High | 0 | |
| Medium | 7 | R2.16-01 gate privacy notice, -02 no gate runbook, -03 release check blind to the gate, -04 WebKit red and hidden, -05 SMOKE stale, -06 README describes the old game, -07 release record |
| Low | 8 | R2.16-08 to -15 |
| Nitpick | 8 | R2.16-16 to -23 |

The build is reproducible. `npm test` (1134 ok), lint, stress (344 shifts) and the database rules (237 ok) are clean. Every UI test runs in Chrome CI and CI is green at `21e121a`. The deploy allowlist is correct. The unapplied migration correctly blocks the release. No emails are in the repo. The Rubik licence is handled.
