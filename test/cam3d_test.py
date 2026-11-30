"""v0.40 (the owner's Path A): the 3D floor is seen from straight above by default (an orthographic camera), the angled view stays as
a setting, the choice is remembered, and a tap still reaches a room in both. It serves the folder itself (3D is off under file://)."""
import os, sys, threading, http.server, functools, socket
from playwright.sync_api import sync_playwright
from _browser import launch

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
def serve():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    h = type('Q', (http.server.SimpleHTTPRequestHandler,), {'log_message': lambda *a: None}); h = functools.partial(h, directory=ROOT)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), h); threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f'http://127.0.0.1:{port}/index.html'
srv, URL = serve()
errors, checks = [], []
def ok(c, m):
    checks.append(('ok   ' if c else 'FAIL ') + m)
    if not c: errors.append('CHECK FAILED: ' + m)

with sync_playwright() as pw:
    b = launch(pw)
    ctx = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=1, is_mobile=True, has_touch=True)
    ctx.add_init_script("try { localStorage.setItem('oc-seen-first','1'); localStorage.setItem('oc-seen-help2','1'); localStorage.setItem('oc-view','map'); } catch (e) {}")
    page = ctx.new_page(); page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
    J = page.evaluate
    page.goto(URL); page.wait_for_timeout(1200)
    J("OCUI.start('med')"); page.wait_for_timeout(800)
    J("(() => { const b = document.querySelector('#modal [data-act=\"modalOk\"], #modal [data-act=\"card\"]'); if (b) b.click(); })()")
    for _ in range(80):
        if J("!!(window.OC3D && OC3D.ready && OC3D.ready())"): break
        page.wait_for_timeout(500)
    ok(J("OC3D.ready()"), 'the 3D floor loads')
    ok(J("OC3D.camera()") == 'top', 'the 3D floor starts top-down (an orthographic camera)')
    def clear():   # a card that opens at the shift's start (the call-out) sits over the floor: answer it first
        for _ in range(10):
            if not J("!!OC.G.card || !document.querySelector('#modalWrap').hidden"): return
            J("(() => { const G = OC.G; if (G.card && G.card.choices) OC.chooseCard(G.card.choices[0].k); const b = document.querySelector('#modal [data-act=\"modalOk\"], #modal [data-act=\"card\"]:not([disabled])'); if (b) b.click(); OCUI.render(); })()"); page.wait_for_timeout(250)
    def tap_room(rid):
        for _ in range(3):   # the camera can still be settling (a move to an arrival): read the room's place again and retry
            clear(); J("OCUI.U.sheet = null; OCUI.render()"); page.wait_for_timeout(300)
            pt = J(f"OC3D.screenOf('room', '{rid}')")
            if not pt: return None
            page.touchscreen.tap(pt['x'], pt['y']); page.wait_for_timeout(450)
            got = J("OCUI.U.sheet && (OCUI.U.sheet.pid || OCUI.U.sheet.rid || OCUI.U.sheet.type)")
            if got: return got
        return None
    rid = J("(OC.G.rooms.find(r => r.pid && /^[0-9]+$/.test(r.id)) || {}).id")
    ok(bool(rid) and tap_room(rid) is not None, f'top-down: a tap on room {rid} opens it')
    J("OCUI.U.sheet = null; OCUI.render()")
    # the setting: Menu > Settings is on the title; the action toggles it in a shift too
    J("OCUI.U.cam3d = 'top'"); J("(() => { const a = document.createElement('button'); a.dataset.act = 'cam3d'; document.body.appendChild(a); a.click(); a.remove(); })()"); page.wait_for_timeout(600)
    ok(J("OC3D.camera()") == 'angled' and J("localStorage.getItem('oc-cam3d')") == 'angled', 'the setting switches to the angled view and remembers it')
    ok(bool(rid) and tap_room(rid) is not None, 'angled: a tap on the same room still opens it')
    J("OCUI.U.sheet = null; OCUI.render()")
    J("(() => { const a = document.createElement('button'); a.dataset.act = 'cam3d'; document.body.appendChild(a); a.click(); a.remove(); })()"); page.wait_for_timeout(600)
    ok(J("OC3D.camera()") == 'top' and J("localStorage.getItem('oc-cam3d')") == 'top', 'and back to top-down')
    page.screenshot(path=os.path.join(os.path.dirname(__file__), 'shots', 'cam3d-top.png'))
    b.close()

print('\n'.join(checks))
if errors: print('\n'.join(errors[:20])); sys.exit(1)
print('No errors.')
