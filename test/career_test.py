"""Phase 6: the career rank. The menu shows the rank for the chosen role; a finished shift adds its stars once; Orientation doesn't
count; the attending has its own rank. v0.36 (R5.13-07): a star is worth 1 point in the Rush, 3 on Quiet Tuesday, 6 on Manic Monday and
9 on Full Moon Friday; a shift with no work done earns nothing; a v0.33 record carries over at three times its points."""
import os, sys, json
from playwright.sync_api import sync_playwright
from _browser import launch

URL = 'file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))
errors, checks = [], []
def ok(cond, msg):
    checks.append(('ok   ' if cond else 'FAIL ') + msg)
    if not cond: errors.append('CHECK FAILED: ' + msg)

with sync_playwright() as pw:
    b = launch(pw)
    page = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True).new_page(); J = page.evaluate
    page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
    page.goto(URL); page.wait_for_timeout(600)
    ok('Rank: Orientee' in page.inner_text('#title') and '18 points to Team lead' in page.inner_text('#title'), 'a new player is an Orientee, 18 points from Team lead')
    J("localStorage.setItem('oc-career', JSON.stringify({ v: 1, rn: { pts: 31, n: 9 }, md: { pts: 0, n: 0 }, last: 0 }))"); page.reload(); page.wait_for_timeout(500)
    ok('Rank: Flow coordinator' in page.inner_text('#title'), 'one rank: it follows the points, and a v0.33 record carries over on the new scale (31 points then, 93 now)')
    def finish(level, worked):   # start a shift and jump to its end; `worked`: a patient went home through the player's work
        J(f"window.OCUI.start('{level}')"); page.wait_for_timeout(500)
        J("(w) => { const U = window.OCUI.U; U.modal = null; U.paused = false; U.view = 'list'; window.OC.G.card = null; const S = window.OC.G.stats; if (w) { S.dc += 1; S.md.seen = 20; } else for (const k of ['dc', 'admit', 'icu', 'bh', 'or', 'cath', 'tx', 'pitDc']) S[k] = 0; window.OC.G.t = window.OC.G.shift - 0.2; }", worked)
        for _ in range(40):
            if J("window.OCUI.U.scene") == 'report': break
            J("(() => { window.OC.G.card = null; window.OCUI.U.modal = null; })()"); page.wait_for_timeout(250)
        return J("window.OC.G.report.stars"), json.loads(J("localStorage.getItem('oc-career2')"))
    # an idle Rush: nothing done, nothing earned
    stars0, c0 = finish('rush', False)
    ok(J("window.OCUI.U.scene") == 'report' and c0['v'] == 2 and c0['ed']['pts'] == 93 and c0['ed']['n'] == 10 and 'No rank points' in page.inner_text('#report'), f'a shift with no work done earns no rank points, whatever its stars ({stars0} stars, still {c0["ed"]["pts"]})')
    J("(() => { window.OCUI.showTitle(); })()"); page.wait_for_timeout(1100)
    # finish a Rush shift
    stars, c = finish('rush', True)
    ok(J("window.OCUI.U.scene") == 'report', 'the Rush ends on its report')
    ok(stars >= 1 and c['ed']['pts'] == 93 + stars and c['ed']['n'] == 11, f'the Rush adds one point a star, once ({stars} stars, now {c["ed"]["pts"]})')
    ok('rank point' in page.inner_text('#report') and 'Rank:' in page.inner_text('#report'), 'the report says what the shift added to the rank')
    J("(() => { window.OCUI.showTitle(); })()"); page.wait_for_timeout(300)
    c2 = json.loads(J("localStorage.getItem('oc-career2')"))
    v1 = json.loads(J("localStorage.getItem('oc-career')"))
    ok(v1['v'] == 1 and v1['rn']['pts'] == c2['rn']['pts'] // 3 == 31, f'a v1 copy stays in oc-career, so a rollback to v0.35 keeps the rank (R3.15-03: {v1})')
    ok(c2['ed']['pts'] == c['ed']['pts'], 'going back to the menu doesn\'t count the shift again')
    page.wait_for_timeout(1100)
    starsM, c3 = finish('med', True)
    ok(starsM >= 1 and c3['ed']['pts'] == c['ed']['pts'] + 6 * starsM, f'a Manic Monday star is worth 6 points: a minute of play earns the same as in the Rush ({starsM} stars, +{c3["ed"]["pts"] - c["ed"]["pts"]})')
    J("(() => { window.OCUI.showTitle(); })()"); page.wait_for_timeout(1100)
    starsH, c4 = finish('hard', True)
    ok(starsH >= 1 and c4['ed']['pts'] == c3['ed']['pts'] + 9 * starsH, f'a Full Moon Friday star is worth 9 ({starsH} stars, +{c4["ed"]["pts"] - c3["ed"]["pts"]})')
    b.close()
print('\n'.join(checks))
if errors: print('\n'.join(errors[:20])); sys.exit(1)
print('No errors.')
