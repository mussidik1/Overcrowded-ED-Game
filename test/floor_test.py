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
    ctx.close()

    # R1.16-02: served, the 3D module loads, but the device has no WebGL. The list board takes over with a message.
    import threading, http.server, functools
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    Q = type('Q', (http.server.SimpleHTTPRequestHandler,), {'log_message': lambda *a: None})
    H = functools.partial(Q, directory=root)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    ctx = b.new_context(viewport={'width': 844, 'height': 390}, is_mobile=True, has_touch=True, service_workers='block')
    ctx.add_init_script("try { localStorage.setItem('oc-flat', '0'); localStorage.setItem('oc-seen-first', '1'); localStorage.setItem('oc-view', 'map'); } catch (e) {}"
                        "const _gc = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k, o) { return /webgl/.test(k) ? null : _gc.call(this, k, o); };")
    page = ctx.new_page(); J = page.evaluate
    page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
    page.goto('http://127.0.0.1:%d/index.html' % srv.server_address[1]); page.wait_for_timeout(800)
    J("window.OCUI.start('easy')"); page.wait_for_timeout(600)
    J("(() => { const U = window.OCUI.U; U.modal = null; U.paused = false; U.view = 'map'; })()")
    for _ in range(75):
        if J("window.OCUI.U.view") == 'list': break
        page.wait_for_timeout(200)
    ok(J("window.OCUI.U.view") == 'list', 'without WebGL, the served game falls back to the list board')
    said = False
    for _ in range(30):
        if J("(window.OCUI.U.msgs || []).some(m => m.msg.includes('can’t run on this device')) || document.body.innerText.includes('can’t run on this device')"): said = True; break
        page.wait_for_timeout(200)
    ok(said, 'and says why')
    ctx.close(); srv.shutdown(); b.close()
finish()
