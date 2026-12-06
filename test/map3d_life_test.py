"""Phase 4 (R5-06, R1-16, R3-05): the 3D floor's loop stops when 3D is switched off and starts again when it's back on; a lost WebGL
context falls back (the list board for players, the flat map under the tests' switch) with a message instead of a blank floor. Served over http, like map3d_test.py, but short."""
import os, sys, threading, http.server, functools, socket
from playwright.sync_api import sync_playwright
from _browser import launch, ok, checks, errors, finish

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
def serve():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    h = type('Q', (http.server.SimpleHTTPRequestHandler,), {'log_message': lambda *a: None}); h = functools.partial(h, directory=ROOT)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), h); threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f'http://127.0.0.1:{port}/'

srv, url = serve()
with sync_playwright() as pw:
    b = launch(pw)
    page = b.new_page(viewport={'width': 844, 'height': 390}); J = page.evaluate
    page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
    page.goto(url); page.wait_for_timeout(800)
    J("window.OCUI.start('easy')"); page.wait_for_timeout(500)
    J("(() => { const U = window.OCUI.U; U.modal = null; U.paused = false; U.view = 'map'; U.three = true; })()")
    for _ in range(480):
        if J("!!(window.OC3D && window.OC3D.ready())"): break
        page.wait_for_timeout(500)
    ok(J("!!(window.OC3D && window.OC3D.ready())"), 'the 3D floor loads')
    ok(J("OC3D._running()"), 'the 3D loop runs while the floor shows')
    J("(() => { window.OCUI.U.three = false; })()"); page.wait_for_timeout(1500)
    ok(not J("OC3D._running()"), 'switching 3D off stops its loop')
    J("(() => { window.OCUI.U.three = true; })()"); page.wait_for_timeout(1500)
    ok(J("OC3D._running()"), 'switching it back on starts the loop again')
    lost = J("OC3D._loseContext()"); page.wait_for_timeout(1500)
    if lost:
        ok(not J("document.getElementById('map').classList.contains('three')"), 'a lost WebGL context falls back to the flat map')
        ok('3D floor stopped' in page.inner_text('body'), 'and says so')
        ok(not J("OC3D._running()"), 'and the 3D loop stops')
    else: checks.append('skip this browser has no WEBGL_lose_context')
    # v0.54: what a player gets (no test switch): a lost context falls back to the list board, not a flat map
    ctx = b.new_context(viewport={'width': 844, 'height': 390})
    ctx.add_init_script("try { localStorage.setItem('oc-flat', '0'); localStorage.setItem('oc-seen-first', '1'); } catch (e) {}")
    page = ctx.new_page(); J = page.evaluate
    page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
    page.goto(url); page.wait_for_timeout(800)
    J("window.OCUI.start('easy')"); page.wait_for_timeout(500)
    J("(() => { const U = window.OCUI.U; U.modal = null; U.paused = false; U.view = 'map'; })()")
    ok(J("window.OCUI.U.three") is True, 'served, the floor plan is 3D with no setting to turn it off')
    for _ in range(480):
        if J("!!(window.OC3D && window.OC3D.ready())"): break
        page.wait_for_timeout(500)
    lost = J("!!(window.OC3D && window.OC3D.ready()) && OC3D._loseContext()"); page.wait_for_timeout(1500)
    if lost:
        ok(J("window.OCUI.U.view") == 'list', 'a lost WebGL context falls back to the list board')
        ok('Showing the list board' in page.inner_text('body'), 'and says so')
    else: checks.append('skip no 3D floor or no WEBGL_lose_context here')
    ctx.close()
    b.close()
srv.shutdown()
finish()
