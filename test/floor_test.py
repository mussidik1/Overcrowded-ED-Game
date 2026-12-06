"""v0.54: the flat floor plan is gone for players. The 3D floor is the floor plan; where it can't run (file://, no WebGL),
the board falls back to the list with a message, Settings has no flat/3D switch, and the floor plan can't be picked.
The automated tests keep the flat layer (navigator.webdriver); this test turns that off with oc-flat = '0'."""
import os
from playwright.sync_api import sync_playwright
from _browser import launch, URL, ok, checks, errors, finish

with sync_playwright() as pw:
    b = launch(pw)
    ctx = b.new_context(viewport={'width': 844, 'height': 390}, is_mobile=True, has_touch=True)
    ctx.add_init_script("try { localStorage.setItem('oc-flat', '0'); localStorage.setItem('oc-seen-first', '1'); localStorage.setItem('oc-view', 'map'); } catch (e) {}")
    page = ctx.new_page(); J = page.evaluate
    page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
    page.goto(URL); page.wait_for_timeout(800)
    ok(J("window.OCUI.U.view") == 'list', 'under file:// the board opens as the list (no 3D there)')
    page.locator('[data-act="tmenu"][data-arg="set"]').first.click(); page.wait_for_timeout(300)
    ok(page.locator('[data-act="three"]').count() == 0, 'Settings has no flat or 3D floor switch')
    page.locator('.t-sets [data-act="view"]').first.click(); page.wait_for_timeout(300)
    ok(J("window.OCUI.U.view") == 'list', 'Board in Settings can’t switch to a floor plan that can’t run')
    ok('needs the web version' in page.inner_text('body'), 'and says why')
    page.locator('.t-back').first.click(); page.wait_for_timeout(300)
    J("window.OCUI.start('easy')"); page.wait_for_timeout(800)
    J("(() => { const U = window.OCUI.U; U.modal = null; U.paused = false; U.view = 'map'; })()"); page.wait_for_timeout(600)
    ok(J("window.OCUI.U.view") == 'list', 'in a shift, a floor plan that can’t run falls back to the list board')
    ok(J("!document.querySelector('#map svg.floor') || getComputedStyle(document.getElementById('map')).display === 'none' || document.getElementById('map').offsetParent === null"), 'the flat map is never shown')
    page.locator('#btnPause, [data-act="pause"]').first.click(); page.wait_for_timeout(400)
    ok(page.locator('[data-act="three"]').count() == 0, 'the pause menu has no flat or 3D switch either')
    ctx.close(); b.close()
finish()
