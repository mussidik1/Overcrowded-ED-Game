"""v0.48: the score shape. The one-mode summary draws five sides as a pentagon, labelled, with each side's card below; a second
better shift draws the first one dashed. Fits a phone at 390 px with no sideways scroll."""
from playwright.sync_api import sync_playwright
from _browser import launch, URL, OUT, ok, errors, finish

RUN = "(() => { const G = OC.G; OCUI.U.modal = null; let n = 0; while (!G.over && n++ < 30000) { OC.botStep(); OC.mdPlay({ acc: %s }); OC.step(0.1); if (G.card && G.card.choices) OC.chooseCard(G.card.choices[0].k); } })()"

with sync_playwright() as pw:
    b = launch(pw)
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=1, is_mobile=True, has_touch=True)
    ctx.add_init_script("try { localStorage.setItem('oc-view', 'list'); } catch (e) {}")
    page = ctx.new_page(); J = page.evaluate
    page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
    page.goto(URL); page.wait_for_timeout(500)
    for i, acc in enumerate(('0.6', '0.98')):
        if i: J("OCUI.showTitle()"); page.wait_for_timeout(900)
        J("OCUI.start('rush')"); page.wait_for_timeout(600)
        J(RUN % acc)
        for _ in range(40):
            if J("OCUI.U.scene") == 'report': break
            page.wait_for_timeout(200)
        ok(J("OCUI.U.scene") == 'report' and J("!!OC.G.report.solo"), f'shift {i + 1}: a one-mode shift ends on its summary')
        if i == 0:
            ok(page.is_visible('#report figure.shape svg'), 'the summary draws the score shape')
            labs = J("[...document.querySelectorAll('#report .shape .sh-lab')].map(t => t.firstChild.textContent)")
            ok(labs == ['Patients', 'Clinical', 'Flow', 'Staff', 'Legal'], f'five labelled sides ({labs})')
            cards = J("[...document.querySelectorAll('#report .scard > span')].map(s => s.textContent)")
            ok(cards == ['Patients', 'Clinical', 'Flow', 'Staff', 'Legal'], f'one card per side ({cards})')
            ok(J("document.querySelector('#report .shape svg').getAttribute('aria-label').startsWith('Score shape:')"), 'a screen reader hears every side')
            ok('from the shape below' in page.inner_text('#report') or 'capped' in page.inner_text('#report'), 'the stars line names the shape')
            ok(not page.is_visible('#report .sh-best') or J("!!localStorage.getItem('oc-shape-rush')") , 'no dashed best on a first shift')
        else:
            ok(J("!!document.querySelector('#report .sh-best')"), 'a second shift draws the best shape so far, dashed')
        ok(J("document.documentElement.scrollWidth <= innerWidth"), 'no sideways scroll at 390 px')
        page.locator('#report figure.shape').screenshot(path=f'{OUT}/shape{i + 1}.png')
    b.close()
finish()
