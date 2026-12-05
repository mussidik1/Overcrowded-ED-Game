"""v0.51: insurance in the week. A patient's card hides insurance before the screening exam and shows it (with Social work) after;
the EMTALA card; the summary draws six sides with Payer and its reasons. Fits 390 px."""
from playwright.sync_api import sync_playwright
from _browser import launch, URL, OUT, ok, errors, finish

with sync_playwright() as pw:
    b = launch(pw)
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=1, is_mobile=True, has_touch=True)
    ctx.add_init_script("try { localStorage.setItem('oc-view', 'list'); localStorage.setItem('oc-seen-help2', '1'); localStorage.setItem('oc-seen-about', '1'); } catch (e) {}")
    page = ctx.new_page(); J = page.evaluate
    page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
    page.goto(URL); page.wait_for_timeout(600)
    page.click('#title [data-act="tmenu"][data-arg="week"]'); page.wait_for_timeout(300); page.click('#title [data-act="weekGo"]'); page.wait_for_timeout(600)
    ok(J("OC.payOn()"), 'a week shift has insurance')
    J("(() => { const G = OC.G; G.card = null; OCUI.U.modal = null; OCUI.U.paused = true; let n = 0; while (G.t < 130 && n++ < 3000) { OC.step(0.1); if (G.card) OC.chooseCard(G.card.choices.find(c => c.k === 'screen') ? 'screen' : G.card.choices[0].k); } })()")
    pid = J("(() => { const r = OC.G.rooms.find(r => !r.pid && /^[0-9]+$/.test(r.id) && r.st === 'clean' && !r.closed && !r.iso); const p = OC.pt(OC.trainPatient('cell', 'room', { room: r.id, name: 'Pay T.' })); p.pay = 'self'; p.ev = 'need'; p.overnight = false; return p.id; })()")
    J(f"OCUI.U.sheet = {{ type: 'pt', pid: '{pid}' }}; OCUI.render()"); page.wait_for_timeout(300)
    t = page.inner_text('#sheet') if page.is_visible('#sheet') else page.inner_text('body')
    ok('shown after the screening exam' in t, 'before the exam: insurance is hidden (EMTALA)')
    J(f"OC.pt('{pid}').ev = 'done'; OCUI.render()"); page.wait_for_timeout(300)
    ok(page.is_visible('.pay-chip') and 'Uninsured' in page.inner_text('.pay-chip'), 'after the exam: the payer shows')
    ok(page.is_visible(f'[data-act="social"][data-arg="{pid}"]'), 'with a Social work button')
    if page.locator('.pay-row:visible').count(): page.locator('.pay-row:visible').first.screenshot(path=f'{OUT}/pay_row.png')
    page.click(f'[data-act="social"][data-arg="{pid}"]'); page.wait_for_timeout(300)
    ok(J(f"OC.pt('{pid}').sw") == 'run', 'Social work takes them')
    J("OCUI.U.sheet = null; OCUI.U.paused = false; OCUI.render()")
    J("(() => { const G = OC.G; let n = 0; while (!G.over && n++ < 60000) { OC.botStep(); OC.mdPlay({ acc: 0.95 }); OC.step(0.1); if (G.card && G.card.choices) OC.chooseCard(G.card.eid === 'emtala' ? 'send' : G.card.choices[0].k); } })()")
    for _ in range(50):
        if J("OCUI.U.scene") == 'report': break
        page.wait_for_timeout(200)
    labs = J("[...document.querySelectorAll('#report .shape .sh-lab')].map(t => t.firstChild.textContent)")
    ok(labs == ['Patients', 'Clinical', 'Flow', 'Staff', 'Legal', 'Payer'], f'six sides with Payer ({labs})')
    rep = page.inner_text('#report')
    ok('full hexagon' in rep and 'Equity audit' in rep, 'the summary explains the hexagon and the equity audit')
    used = J("!!OC.G.ev.used.emtala")
    ok(not used or 'EMTALA' in rep, 'a broken EMTALA rule is named on the summary')
    ok(J("document.documentElement.scrollWidth <= innerWidth"), 'no sideways scroll at 390 px')
    page.locator('#report figure.shape').screenshot(path=f'{OUT}/shape6.png')
    b.close()
finish()
