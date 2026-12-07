"""v0.49: the week. The menu's Run a week starts today's week on Monday; the shift runs a faster clock; its summary shows the week
with the next shift; Next shift starts Wednesday; a side under 40% ends the week; Give up needs two taps. Fits 390 px."""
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
    ctx.add_init_script("try { localStorage.setItem('oc-view', 'list'); localStorage.setItem('oc-seen-help2', '1'); localStorage.setItem('oc-seen-about', '1'); } catch (e) {}")
    page = ctx.new_page(); J = page.evaluate
    page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
    page.goto(URL); page.wait_for_timeout(600)
    ok(page.is_visible('#title [data-act="tmenu"][data-arg="week"]'), 'the menu has Run a week')
    page.click('#title [data-act="tmenu"][data-arg="week"]'); page.wait_for_timeout(300)
    t = page.inner_text('#title')
    ok('Monday' in t and 'Wednesday' in t and 'Friday' in t and 'under 40%' in t, 'the week screen names the three shifts and the collapse line')
    ok(J("document.documentElement.scrollWidth <= innerWidth"), 'no sideways scroll on the week screen')
    page.screenshot(path=f'{OUT}/week_menu.png')
    page.click('#title [data-act="weekGo"]'); page.wait_for_timeout(600)
    ok(J("OCUI.U.scene") == 'game' and J("OC.G.level") == 'w8' and J("OC.G.shift") == 480 and J("!!OC.G.week"), 'Start today\'s week: Monday, 8 hours, tagged as the week')
    J("OCUI.U.speed = 4"); t0 = J("OC.G.t")
    for _ in range(20): J("OC.G.card = null; OCUI.U.modal = null"); page.wait_for_timeout(100)
    t1 = J("OC.G.t"); J("OCUI.U.speed = 1")
    ok(t1 - t0 > 2 * 0.4 * 4 * 1.5, f'the week\'s clock runs faster: an 8-hour shift in about 9 minutes ({t1 - t0:.2f} game minutes in 2 s at 4x; a 12-hour shift\'s clock makes {2 * 0.4 * 4:.1f})')
    J(FF); ok(to_report(page), 'Monday ends on its summary')
    ok(page.is_visible('#report .weekbox') and 'shift 2 of 3' in page.inner_text('#report .weekbox'), 'the summary shows the week, shift 2 of 3 next')
    ok(J("JSON.parse(localStorage.getItem('oc-run')).res.length") == 1, 'the week remembers Monday')
    page.locator('#report .weekbox').screenshot(path=f'{OUT}/week_box.png')
    # v0.50: a card before Wednesday
    nc = page.locator('#report .wcard').count()
    ok(nc == 4 and not page.is_visible('#report [data-act="weekGo"]'), f'three cards and No card are offered before Wednesday, and Next shift waits for the pick ({nc})')
    ok('+ ' in page.inner_text('#report .week-cards') and '− ' in page.inner_text('#report .week-cards'), 'each card says what it gives and what it costs')
    page.locator('#report .week-cards').screenshot(path=f'{OUT}/week_cards.png')
    first = page.get_attribute('#report .wcard >> nth=0', 'data-arg')
    page.click('#report .wcard >> nth=1'); page.wait_for_timeout(300)
    page.click('#report .wcard >> nth=0'); page.wait_for_timeout(300)
    ok(J("JSON.parse(localStorage.getItem('oc-run')).pick") is None and page.get_attribute('#report .wcard >> nth=0', 'aria-pressed') == 'true' and page.get_attribute('#report .wcard >> nth=1', 'aria-pressed') == 'false', 'a tap only selects a card (another tap changes it); nothing is kept yet')
    ok(page.is_visible('#report [data-act="weekPick"]'), 'after the pick: Next shift confirms it')
    page.click('#report [data-act="weekPick"]'); page.wait_for_timeout(600)
    ok(J("OC.G.level") == 'w8b' and J("OC.G.week.i") == 1, 'Next shift: Wednesday')
    ok(J("OC.G.cards.join()") == first, f'Wednesday plays with the card ({first})')
    # a collapse: legal risk at its peak makes Legal 20%
    J("OC.G.litPeak = 80; OC.G.lit = 10")
    J(FF); ok(to_report(page), 'Wednesday ends on its summary')
    wb = page.inner_text('#report .weekbox')
    ok('collapsed' in wb and 'Legal' in wb, f'a side under 40% ends the week, by name ({wb.splitlines()[0]})')
    ok(page.is_visible('#report [data-act="weekNew"]') and not page.is_visible('#report [data-act="weekGo"]'), 'only New week is offered')
    ok(J("!!JSON.parse(localStorage.getItem('oc-run')).end"), 'the week is over in storage')
    page.click('#report [data-act="weekNew"]'); page.wait_for_timeout(500)
    ok(J("OCUI.U.scene") == 'title' and J("localStorage.getItem('oc-run')") is None, 'New week clears it and opens the week screen')
    # give up needs two taps
    page.click('#title [data-act="weekGo"]'); page.wait_for_timeout(500); J(FF); to_report(page)
    J("OCUI.showTitle()"); page.wait_for_timeout(400)
    page.click('#title [data-act="tmenu"][data-arg="week"]'); page.wait_for_timeout(300)
    page.click('#title [data-act="weekNew"]'); page.wait_for_timeout(300)
    ok(J("!!localStorage.getItem('oc-run')") and 'Tap again' in page.inner_text('#title'), 'Give up asks for a second tap')
    page.click('#title [data-act="weekNew"]'); page.wait_for_timeout(300)
    ok(J("localStorage.getItem('oc-run')") is None, 'and the second tap gives up the week')
    # R1.16-12, R3.16-07: a damaged stored week can't break the week screen or put markup on it
    J("""localStorage.setItem('oc-run', JSON.stringify({ v: 1, seed: 5, day: 5, i: 1, res: [{ lvl: 'w8', avg: '<img id=pwn src=x>', stars: 7, shape: {} }, { lvl: 'nope', stars: -1 }], end: null, dbl: false, cards: ['constructor', 'travel'], pool: ['toString'] }))""")
    J("OCUI.showTitle()"); page.wait_for_timeout(300)
    page.click('#title [data-act="tmenu"][data-arg="week"]'); page.wait_for_timeout(400)
    wt = page.inner_text('#title')
    ok('Monday' in wt and '★★★' in wt and not page.locator('#pwn').count(), 'a damaged stored week still opens: stars clamped to 3, no markup, a bad entry dropped')
    b.close()
finish()
