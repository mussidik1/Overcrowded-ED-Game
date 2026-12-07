# Reviewer 3: game tech, performance, security and privacy (round 16, v0.36.1..v0.54.0, `79b6da4..21e121a`)

I built a frozen copy in scratch (`npm run build`), and its output is byte-identical to the committed `index.html`, `sw.js` and `3d/map3d.js`. Results on that copy:
- `npm test`: 1134 ok, exit 0.
- `npm run lint`: clean.
- `bash supabase/tests/run.sh`: 237 ok on PostgreSQL 16, all database checks passed.
- These UI tests pass: `gate_test`, `keys_test`, `week_test`, `depth_test`, `pay_test`, `shape_test`.

My probes are in `scratchpad/r16/r3/t/`: `gate_probe.py`, `corrupt.py`, `sw.py`, `p3d.py`, `p3d2.py`, `keys.py`, and `probe.sql` for the database. The database probe ran against a kept throwaway cluster from `run.sh`. Nothing touched supabase.co or edcodeblack.com.

## 1. Verdict

**Shippable behind the gate after one database fix.** There is no Critical or High finding.

The worst finding is in the new gate migration. `cb_tester_check` decides who is a tester from the session's `email` claim and the account's list of linked providers. It does not check the Google identity itself. That breaks the migration's own promise ("Only a session that signed in with Google counts"). Two holes follow:
- Any session of an account that has a Google identity gets in, including a password or magic-link session.
- If the shared project auto-confirms email changes, a stranger can sign in with their own Google account and take a tester's address, or the owner's. The owner's authenticator does not stop this, because it belongs to whichever account passes the check.

The migration is not applied yet, so the file can still be fixed in place.

Everything else is Low or Nitpick:
- Gate edge cases: no sign-out, a stale "signed in" flag, a clock-skew logout, and a sign-in screen after launch.
- The service worker keeps the sign-in code.
- A corrupt week record breaks Run a week.
- A 3D entity is reused across shifts.
- The audio context is never suspended.

CSP, escaping, PKCE, saves and the 3D loop's lifecycle are sound.

## 2. Score: 7/10

## 3. Findings, worst first

### R3.16-01 · Medium · `cb_tester_check` trusts the mutable email claim and the account's provider list, not the Google identity. A password or magic-link session passes, and so can a stranger's Google account if email changes are auto-confirmed. The owner's TOTP doesn't stop either.
- **Where:** `supabase/migrations/20261202120000_codeblack_google_gate.sql`, `cb_tester_check()`:
  ```sql
  v_google := coalesce(c->'app_metadata'->>'provider', '') = 'google'
              or coalesce((c->'app_metadata'->'providers') ? 'google', false);
  ...
  v_email := lower(c->>'email');
  select t.owner into v_owner from codeblack.testers t where t.email = v_email;
  ```
- **What is wrong:**
  - **The provider check.** `app_metadata.providers` lists every identity linked to the account. `app_metadata.provider` is the first one the account signed up with. Neither says how *this* session signed in. In a JWT, that is the `amr` claim. So any session of an account that has a Google identity gets in: a password login, an email OTP or magic link, or any other provider. The header comment says "Only a session that signed in with Google counts (not an email-and-password account with the same address)". The test with that name, `privacy_test.sql:445`, uses `providers: ["email"]` only, so it never covers a linked account.
  - **The email check.** The tester list is matched against the JWT `email` claim, which is the account's current email. The Google identity's email is a different field. A signed-in user can change their own email with `PUT /auth/v1/user`. With "Confirm email" or secure email change on, the claim only moves after a confirmation link. If the shared Case Room project auto-confirms (`mailer_autoconfirm`), the change is immediate. Then anyone can:
    1. Sign in with their own Google account. `provider` is `google`, so the provider check passes.
    2. Change their email to a tester's address. They pass as that tester.
    3. Or change it to the owner's address. They get `mfa`, enrol a TOTP factor on their own account (it has none verified, so `mfa()` in `ui.js` offers enrolment), reach `aal2`, and pass as the owner.

    The owner's authenticator protects the owner's account, not the owner's row on the list.
  - **The project's settings are not in the repo,** so I can't tell whether the email-change path is open live. The linked-identity path is open whatever the settings are.
- **How verified:** I ran `probe.sql` against the migrated throwaway database built by `run.sh` (PG16, the repo's `auth.jwt()` stub, tester and owner rows inserted):
  - `{"email":"tester@example.com","amr":[{"method":"password"}],"app_metadata":{"provider":"email","providers":["email","google"]}}` gives `{"ok": true}`.
  - The same claims with `amr` `otp` (magic link) give `{"ok": true}`.
  - `{"email":"owner@example.com","aal":"aal2","app_metadata":{"provider":"google"}}` (an attacker's Google account after the email change, with their own TOTP) gives `{"ok": true}`.
  - As `anon`, the function gives `signed_out`, and `select` on `codeblack.testers` is refused. That part is right.
- **Fix:** tie the check to the Google identity of the calling user, not to claims the user can change. The function is `security definer` as postgres, so it can read `auth.identities`:
  ```sql
  select t.owner into v_owner from codeblack.testers t
   where exists (select 1 from auth.identities i where i.user_id = auth.uid() and i.provider = 'google'
                   and lower(i.identity_data->>'email') = t.email);
  ```
  Optionally, also require that the session's `amr` contains `oauth`. Add `privacy_test.sql` cases for a linked `["email","google"]` account with a password session, and for a changed email claim. Add an `auth.identities` stand-in to `stubs.sql`. The migration isn't in `applied.sha256`, so edit it in place and regenerate `fingerprint.json`.
- **Effort:** 45 minutes, including the stub and tests.

### R3.16-02 · Low · Once in, a tester can't sign out. The session (both tokens) and the Google email stay in `localStorage` with no end date, so on a shared or classroom computer the next person is let in.
- **Where:** `src/ui.js` `authSave` (stores `{at, rt, exp, email}` in `oc-auth`). `signOut` exists only inside `gate()` and is reachable only from the not-on-list and authenticator screens. Settings, About and the pause menu have no Sign out.
- **What is wrong:** every later visit on that browser calls `check(authLoad())`. That refreshes the stored refresh token and goes straight in. On a shared lab machine, any later user is in as that tester, holding a live Supabase session for their account. The privacy notice (About, `GATED` paragraph) lists what Supabase keeps. It doesn't say the device keeps the email and tokens.
- **How verified:** in `gate_probe.py` case E, a tester's `oc-auth` is still in storage after the game opens. `document.body.innerText` contains no "sign out" anywhere.
- **Fix:** add a "Sign out (testing)" row to Settings when `GATED`. It should call `/auth/v1/logout`, then clear `oc-auth` and `oc-gate-ok`. Add one sentence to the About notice saying the device keeps the sign-in until you sign out.
- **Effort:** 20 minutes.

### R3.16-03 · Low · The service worker caches the sign-in return `/?code=…` as its own entry: the one-time auth code goes into Cache Storage, with a fresh 1.35 MB copy of the page per sign-in
- **Where:** `sw.js`, generated by `build.js`. The fetch handler puts every successful same-origin GET under its full URL: `caches.open(CACHE).then(c => c.put(r, copy))`.
- **What is wrong:** Supabase sends the browser back to `https://edcodeblack.com/?code=<auth code>`. The page drops the query with `history.replaceState`, but the service worker has already stored that navigation, with its query, as a separate cache entry. Each sign-in adds another full copy of `index.html` (1.35 MB) until the next version clears the cache. The code is single-use, short-lived and bound to the PKCE verifier, so the security risk is small. But it is an authentication artefact kept on disk, plus wasted quota on phones.
- **How verified:** in `sw.py`, served on localhost, I loaded `/` and then `/?code=SECRET-AUTH-CODE&state=x`. `caches.keys()` lists `http://localhost:8817/?code=SECRET-AUTH-CODE&state=x` next to `./` and `index.html`.
- **Fix:** for `r.mode === 'navigate'`, store the response under `'./'` (or skip the put when `new URL(r.url).search` is non-empty). The offline branch already uses `ignoreSearch`.
- **Effort:** 10 minutes, plus a rebuild and an `offline_test` check.

### R3.16-04 · Low · After launch (gate off), a former tester with an expired stored session is shown "Sign in with Google / Sign in again". Clicking it creates a new Supabase account after the promised deletion.
- **Where:** `src/ui.js` `gate()` `start()`. A stored session goes to `check(s)` before anyone asks `cb_gate_on`. `fresh()` refreshes, and the refresh fails because the account was deleted at launch. The `catch` then shows `signIn('Sign in again.', true)`.
- **How verified:** in `gate_probe.py` case A, with the gate off, a stale `oc-auth` and a refresh that answers 400, the gate shows "In private testing … Sign in with Google … Sign in again." A reload then goes straight in, because the session was cleared. The launch note in the About says testers' accounts are deleted at launch. A tester who clicks the button signs up again.
- **Fix:** in the refresh or check failure path (not network), clear `oc-auth` and fall through to the `cb_gate_on` question instead of `signIn()`. Or ask `cb_gate_on` first, whenever there is a stored session.
- **Effort:** 10 minutes, plus a `gate_test` case.

### R3.16-05 · Low · `oc-gate-ok` survives a "not on the list" answer: a removed tester (or anyone who sets the flag and blocks supabase.co) gets in whenever the backend is unreachable
- **Where:** `src/ui.js` `gate()`. `open()` sets `oc-gate-ok`. Only `signOut` clears it. The `not_tester` branch and the `signed_out`/else branch leave it. `offline()` opens on the flag alone. The flag carries no account and no expiry, and a v0.46 password pass counts too.
- **How verified:** in `gate_probe.py`:
  - Case B: the device has the flag and a `tok-stranger` session. The server says `not_tester` and the gate shows it, but `oc-gate-ok` is still `1`. With the backend aborted, a reload goes straight into the game.
  - Case D: in a clean profile, `localStorage.setItem('oc-gate-ok','1')` plus a blocked backend is enough to get in.
- **Note:** offline play for a device that got in is the owner's design, and anyone can read the code anyway. Still, a server "no" should withdraw the offline pass.
- **Fix:** run `store('oc-gate-ok', null)` in the `not_tester` and `signed_out` branches.
- **Effort:** 5 minutes.

### R3.16-06 · Low · A 401 from `cb_tester_check` (device clock behind, token revoked) throws the session away instead of refreshing it
- **Where:** `src/ui.js` `gate()`. `fresh(s)` trusts the device clock (`s.exp - 60 > Date.now()/1000`). Any HTTP error in `check` goes to `store(AUTH, null); signIn('Sign in again.')`.
- **How verified:** in `gate_probe.py` case C, the session's `exp` is in the future by the local clock and the rpc answers 401 "JWT expired". The result: the gate is shown, `oc-auth` is deleted, and no refresh was tried. A phone whose clock runs a few minutes slow signs in again on every load once its token has expired by the server's clock.
- **Fix:** on a 401 from the rpc, try one refresh with `s.rt` before giving up.
- **Effort:** 10 minutes.

### R3.16-07 · Low · Stored run and summary data isn't shape-checked: a corrupt `oc-run` breaks Run a week outside the crash guard, a stored field injects markup, and prototype keys pass as cards (R3.15-05 also carries over)
- **Where:**
  - `src/ui.js` `runGet()` checks `v`, `seed`, `i` and the length of `res`, but not the entries.
  - `weekBoxHTML` prints `${x.avg}` raw and builds `'☆'.repeat(3 - x.stars)`.
  - `runCards`, `cardsOf` (engine) and `cardDraw` filter with `CARDS[k]`, which is true for `constructor`, `toString` and other prototype keys. `lv()` then reads `CARDS[k].fx[m]`.
  - Carried over from round 15: `scoreCardsHTML` still prints `R.litPeak` unescaped, and `ecgLogHTML` still has no `Array.isArray` check.
- **How verified (`corrupt.py`):**
  - `res: [{stars: 7}]` or `[{stars: -1}]`: tapping Run a week throws `RangeError: Invalid count value`. The screen doesn't change, no crash card appears, and "Give up this week" is on the screen that fails, so the week can't be reset from the UI. The only way out is clearing site data.
  - `avg: "<img id=pwn src=x>"`: a live `<img>` lands in `#title`. The CSP blocks script, so this is self-XSS only.
  - A `pool` or `cards` entry of `"constructor"` reaches `lv()`, where `CARDS.constructor.fx` is undefined, so every `E.step` would throw. I found this from the code path; I didn't play it through.

  Only a storage edit or a damaged store produces these values. The game itself writes `stars` from 0 to 3.
- **Fix:** in `runGet`, keep only `res` entries with an integer `stars` from 0 to 3 and a numeric `avg`, and print `avg | 0`. Filter cards with `Object.prototype.hasOwnProperty.call(CARDS, k)` in both files. Finish R3.15-05: use `R.litPeak | 0`, and an `Array.isArray` check on `ecgLog`.
- **Effort:** 20 minutes.

### R3.16-08 · Low · The 3D floor reuses an entity that is still walking out: a new shift's patient walks out of the department for up to 9 seconds and then respawns
- **Where:** `src3d/map3d.js` `apply()`. Leaving patients and visitors get `e.leaving = true` and `setTimeout(() => { S.remove(e.root); ENT.delete(key); }, 9000)`. `entity(key)` returns the existing object without resetting `leaving`. `OC3D.reset()` exists but nothing calls it. `grep` finds no caller in `ui.js` or `map.js`.
- **What is wrong:** patient ids restart at `p1` every shift (`G.nid`), so keys collide across shifts. Start a new shift ("Run it back", a week's next shift) while someone from the last shift is still walking out. The new shift's patient with the same id takes over that entity, keeps walking to the exit, is removed by the old timer, and reappears in its room.
- **How verified:** in `p3d2.py` (served, swiftshader, Full Moon), the entity `pp3` was leaving when I started a new shift. 1 s and 4 s later, `pp3` was still `leaving`, and `p3` was in the new shift's `G.order`. 10 s later it had been replaced. Within a single shift, `p3d.py` found no orphans: 66 skinned roots, every one tracked in `ENT`/`AMB` after about 5 game hours.
- **Fix:** call `OC3D.reset()` from `start()` when a new shift begins. In the timers, delete only if `ENT.get(key) === e`. Clear `e.leaving` when a key is seen again.
- **Effort:** 15 minutes.

### R3.16-09 · Low · The AudioContext is never suspended: the looping room-tone source keeps the audio thread running at gain 0 when paused, on menus, in the background and with sound off
- **Where:** `src/ui.js` `roomTone()`: one `AudioBufferSourceNode` with `loop = true`, started once and never stopped. `ambient()` only ramps its gain. There is no `audio.suspend()` anywhere. The `visibilitychange` handler calls `hush()`, which stops speech only.
- **What is wrong:** a live context with a running source renders audio continuously. On phones that costs battery the whole time the game is open, including the menu and the summary. On iOS it can also keep the audio session in use. Switching sound off only sets the gain to 0.
- **How verified:** code read. `grep -n "suspend" src/ui.js` finds nothing.
- **Fix:** `audio.suspend()` when paused, hidden, off the game scene, or with sound off. `ensureAudio()` already resumes on the next tap.
- **Effort:** 15 minutes.

### R3.16-10 · Low · "Use another account" probably can't switch Google accounts: the authorize URL has no `prompt=select_account`
- **Where:** `src/ui.js` `signIn()`. The URL is `/auth/v1/authorize?provider=google&redirect_to=…&code_challenge=…`.
- **What is wrong:** after `signOut`, Google usually signs a browser with one consented Google session straight back in to the same account. A non-tester who taps "Use another account" lands back on "isn't on the tester list".
- **How verified:** code read only. Google is stubbed here, so I couldn't play this through.
- **Fix:** append `&prompt=select_account` (GoTrue passes extra query parameters through to the provider).
- **Effort:** 2 minutes.

### R3.16-11 · Nitpick · Sign-in error and failure paths
- `signIn()`: `crypto.subtle.digest(...).then(...)` has no `catch`. If it fails, the button silently does nothing.
- `start()` looks only at `error_description`. A return with `?error=…` and no description leaves the parameters in the address bar and falls through to the stored-session path.
- **Effort:** 5 minutes.

### R3.16-12 · Nitpick · The radio squelch bypasses the limiter bus
- **Where:** `radioBurst()` connects to `audio.destination`, not to `bus()`. The v0.45 note says every sound goes through `bus()`. The squelch is the one that fires with the three-tone ring, which is when clipping is likeliest.
- **Effort:** 1 minute.

### R3.16-13 · Nitpick · A lost WebGL context isn't cleaned up
- **Where:** `src3d/map3d.js`, the `webglcontextlost` handler. It sets `failed` and stops the loop, but never calls `R.dispose()`. The scene, the GLB vertex buffers in JS memory, the label canvases and the canvas element stay alive for the rest of the session. A context lost under memory pressure is exactly when that memory matters.
- **Fix:** after fallback, call `R.dispose()`, remove the canvas, and drop `S`/`ENT`.
- **Effort:** 10 minutes.

### R3.16-14 · Nitpick · Floor badges can be drawn before Rubik loads
- **Where:** `FONT()` in `map3d.js`. Labels are rasterised once per key into a `CanvasTexture`, with no `document.fonts.load('700 24px Rubik')` first. A badge drawn before the face is ready keeps the fallback font until its key changes. Room badges are static, so that could be the whole shift.
- **How verified:** not reproduced. By the time the GLBs finish loading, the title's Rubik is normally in. It's a race, not a bug I saw.
- **Effort:** 5 minutes.

### R3.16-15 · Nitpick · Keyboard shortcuts run outside the crash guard
- **Where:** the `keydown` listener calls `shortcut(e)`, which reaches `ACT.*`, `mapPan` and `OC3D.pan`, and then `render()`, with no `try`/`crash()`. It's the same pattern as R3.15-07 and R3.15-08. An engine error from a key press would be silent.
- **Effort:** 5 minutes.

### R3.16-16 · Nitpick · Ambulance light-bar materials are never disposed
- **Where:** `map3d.js:456` clones each ambulance's `amb_bar` material and never disposes it when the ambulance leaves. It's small, but it grows by a few objects per ambulance across a long double.
- **Effort:** 2 minutes.

### Checked and clean
- **CSP:**
  - The two inline script hashes in the meta tag match the built scripts (recomputed).
  - The page has no `on*=` attributes.
  - `connect-src` is `'self'` plus the one supabase.co host. `img-src data:` covers the TOTP QR. `form-action 'none'` holds, because the code form is handled in JS.
  - Rubik is inlined as a data: font with `size-adjust`. No new external origin.
- **PKCE:**
  - The verifier is 32 bytes from `crypto.getRandomValues` (43 characters, base64url). The challenge is S256.
  - The verifier lives in `sessionStorage` and is removed before the exchange.
  - The code leaves the address bar before the token call (`replaceState`), so it is not in the Referer.
  - Login CSRF with a planted `?code=` fails: the attacker's code needs the attacker's verifier.
  - No token or email is written to the console.
- **The migration's other parts:**
  - `security definer` with `search_path pg_catalog, pg_temp`, and every reference qualified.
  - The table has RLS on, no policies, and all access revoked from public, anon and authenticated.
  - Execute is granted only to anon and authenticated.
  - Answers depend only on the caller's own JWT, so nobody can enumerate tester emails. Anon gets `signed_out`.
  - It refuses to run without round11 or over a newer migration, and it is safe to run twice (`run.sh`).
- **Escaping in the new HTML:**
  - Week box (level names, `end.why`, card name/up/cost), the credentials list, the recap, the payer box and the shape SVG all escape or print only constants and numbers. The exceptions are the stored `avg`/`stars` in R3.16-07.
  - Gate: email, QR data URI and secret all go through `esc`. Toasts use `textContent`.
- **Class results payload:** unchanged in this range (`client_call.json` and `cbArgs` have no diff). The week, cards, payer and depth are not sent.
- **Saves:** `G.cards` is filtered, `lv()` is cached per G and card set, and `G.week`, `G.depth` and the payer fields are plain JSON. Golden save round trips pass.
- **3D loop:**
  - It stops while 3D is off or the list board shows, and draws 2 fps behind menus or the pause card.
  - It skips drawing while the page is hidden, and skips one frame between a context loss and its event (v0.54).
  - Label textures are disposed when their key changes or the label goes.
  - Battery-saver Full Moon: about 282 draw calls and 203k triangles a frame.
- **Keyboard:** holding Space doesn't flicker pause, because the pause menu's focused button takes the repeats. Nothing fires while typing in a box (`keys_test`).

## Summary of counts

| Severity | Count |
|---|---|
| Critical | 0 |
| High | 0 |
| Medium | 1 (R3.16-01) |
| Low | 9 (R3.16-02 to -10) |
| Nitpick | 6 (R3.16-11 to -16) |
