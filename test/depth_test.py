"""v0.52: depth, the credentialing board and the first five-minute shift. Settings cycles Story, Standard, Clinician (Plain words only
on Standard); a Story shift has depth and earns no rank; the Credentials screen lists the ranks and their cards; a fresh player sees
Try a five-minute shift, and its summary opens with a recap once. Fits 390 px."""
from playwright.sync_api import sync_playwright
from _browser import launch, URL, OUT, ok, errors, finish

FF = "(() => { const G = OC.G; OCUI.U.modal = null; let n = 0; while (!G.over && n++ < 60000) { OC.botStep(); OC.mdPlay({ acc: 0.95 }); OC.step(0.1); if (G.card && G.card.choices) OC.chooseCard(G.card.choices[0].k); } })()"

def to_report(page):
    for _ in range(50):
        if page.evaluate("OCUI.U.scene") == 'report': return True
        page.wait_for_timeout(200)
    return False

with sync_playwright() as pw:
    b = launch(pw)
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=1, is_mobile=True, has_touch=True)
    ctx.add_init_script("try { if (!sessionStorage.getItem('set')) { sessionStorage.setItem('set', '1'); localStorage.setItem('oc-view', 'list'); localStorage.setItem('oc-seen-help2', '1'); localStorage.setItem('oc-seen-about', '1'); } } catch (e) {}")
    page = ctx.new_page(); J = page.evaluate
    page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
    page.goto(URL); page.wait_for_timeout(600)
    # the first five-minute shift
    ok(page.is_visible('#title .first-go'), 'a fresh player sees Try a five-minute shift')
    page.click('#title .first-go'); page.wait_for_timeout(600)
    ok(J("OCUI.U.scene") == 'game' and J("OC.G.level") == 'rush' and J("OC.G.depth") is None, 'it starts the Rush at Standard depth')
    ok(J("OC.G.first") is True and not J("OC.G.sched.some(e => e.k === 'callout')") and J("!(OC.G.card && OC.G.card.eid === 'callout')"), 'the first shift: nobody calls out (R5.16-11)')
    J(FF); ok(to_report(page), 'the Rush ends on its summary')
    ok(page.is_visible('#report .recap'), 'the summary opens with the recap')
    rc = page.inner_text('#report .recap')
    ok('Best side' in rc and 'Weakest' in rc, f'the recap names the best and weakest sides ({rc.splitlines()[1] if len(rc.splitlines()) > 1 else rc})')
    ok(J("document.documentElement.scrollWidth <= innerWidth"), 'no sideways scroll on the summary')
    page.locator('#report .recap').screenshot(path=f'{OUT}/recap.png')
    ok(J("localStorage.getItem('oc-first-done')") == '1', 'the recap is marked seen')
    page.click('#report [data-act="recapLearn"]'); page.wait_for_timeout(400)
    ok(J("OCUI.U.scene") == 'title' and J("OCUI.U.tm") == 'learn', 'Orientation on the recap opens Learn')
    page.click('#title .t-back'); page.wait_for_timeout(300)
    ok(not page.is_visible('#title .first-go'), 'the five-minute row is gone once it has been played')
    # depth in Settings
    page.click('#title [data-act="tmenu"][data-arg="set"]'); page.wait_for_timeout(300)
    ok('Standard' in page.inner_text('#title [data-act="depth"]') and page.is_visible('#title [data-act="plain"]'), 'Settings: Depth Standard, with Plain words')
    page.click('#title [data-act="depth"]'); page.wait_for_timeout(200)
    ok(J("localStorage.getItem('oc-depth')") == 'clinician' and not page.is_visible('#title [data-act="plain"]') and 'Clinician' in page.inner_text('#title .depth-tip'), 'one tap: Clinician, Plain words set by the depth, and a tip says what changes')
    page.click('#title [data-act="depth"]'); page.wait_for_timeout(200)
    ok(J("localStorage.getItem('oc-depth')") == 'story' and 'Story' in page.inner_text('#title .depth-tip'), 'two taps: Story')
    page.screenshot(path=f'{OUT}/depth_set.png')
    page.click('#title .t-back'); page.wait_for_timeout(200)
    pts = J("JSON.parse(localStorage.getItem('oc-career2') || '{\"ed\":{\"pts\":0}}').ed.pts")
    J("OCUI.U.tm = 'play'"); J("OCUI.showTitle()"); page.wait_for_timeout(300)
    page.click('#title [data-act="tmenu"][data-arg="play"]'); page.wait_for_timeout(300)
    page.click('#title [data-act="start"][data-arg="rush"]'); page.wait_for_timeout(600)
    ok(J("OC.G.depth") == 'story' and J("OCUI.PLAIN ? OCUI.PLAIN() : true"), 'a Story shift has its depth, with plain words')
    J(FF); ok(to_report(page), 'the Story shift ends on its summary')
    rep = page.inner_text('#report')
    ok('Story shifts earn no rank points' in rep and 'Story' in page.inner_text('#report .rep-meta'), 'the summary says Story, and that it earns no rank')
    ok(not page.is_visible('#report .recap'), 'no recap the second time')
    pts2 = J("JSON.parse(localStorage.getItem('oc-career2') || '{\"ed\":{\"pts\":0}}').ed.pts")
    ok(pts2 == pts, f'no rank points were added ({pts} -> {pts2})')
    J("localStorage.removeItem('oc-depth')")
    # the credentialing board
    J("OCUI.showTitle()"); page.wait_for_timeout(300)
    page.click('#title [data-act="tmenu"][data-arg="cred"]'); page.wait_for_timeout(300)
    n = page.locator('#title .cred-row').count(); on = page.locator('#title .cred-row.on').count()
    ok(n == 7 and on >= 1, f'Credentials lists the seven ranks, the reached ones marked ({n}, {on})')
    ct = page.inner_text('#title .cred')
    ok('Four cards to start' in ct and 'Locked' in ct, 'it names the starting cards and the locked ones')
    ok(J("document.documentElement.scrollWidth <= innerWidth"), 'no sideways scroll on Credentials')
    page.screenshot(path=f'{OUT}/credentials.png', full_page=True)
    # a high rank unlocks more cards in a new week
    J("localStorage.setItem('oc-career2', JSON.stringify({ v: 2, rn: { pts: 0, n: 0 }, md: { pts: 0, n: 0 }, ed: { pts: 400, n: 20 }, last: 0 }))")
    J("OCUI.showTitle()"); page.wait_for_timeout(300)
    page.click('#title [data-act="tmenu"][data-arg="week"]'); page.wait_for_timeout(300)
    ok('9 of 9 cards' in page.inner_text('#title'), 'at the top rank the week screen counts every card')
    page.click('#title [data-act="weekGo"]'); page.wait_for_timeout(500)
    ok(J("JSON.parse(localStorage.getItem('oc-run')).pool.length") == 9, 'a new week keeps the pool the rank unlocked')
    b.close()
finish()
