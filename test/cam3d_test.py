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
    # R4.16-03: a room reached with Tab gets a ring on the 3D floor; the canvas has a name
    clear(); J("OCUI.U.sheet = null; OCUI.U.sel = null; OCUI.render()")
    J("document.getElementById('mroom-5').focus()"); page.wait_for_timeout(500)
    ring = J("(() => { const d = [...document.querySelectorAll('.ring3d')].find(x => !x.hidden); if (!d) return null; const r = d.getBoundingClientRect(); return [r.width, r.height]; })()")
    ok(bool(ring) and ring[0] > 20, f'keyboard: a focused room is ringed on the 3D floor {ring}')
    ok(J("(document.querySelector('canvas.floor3d') || {}).getAttribute && document.querySelector('canvas.floor3d').getAttribute('role') === 'img' && !!document.querySelector('canvas.floor3d').getAttribute('aria-label')"), 'the 3D floor has a role and a name')
    J("document.getElementById('mroom-5').blur()"); page.wait_for_timeout(300)
    # R4.16-01: every badge's smallest text is 12 CSS px or more at 844x390, zoomed all the way out
    J("OC3D.zoom(0)"); page.wait_for_timeout(800)
    mt = J("OC3D._minText()")
    ok(mt['n'] > 30 and mt['min'] >= 12, f"3D badges: smallest text {mt['min']:.1f} px over {mt['n']} badges (12 or more), every room numbered")
    # R4.16-02: placing a patient, a tap at a hallway bed or 12 px off it puts them there (not in the room next to it, not a nurse's card)
    placed = 0; tried = 0
    for hid, dx, dy in [('H1', 0, 0), ('H2', 0, -12), ('H3', 12, 0), ('H4', 0, 12)]:
        clear()
        pid = J(f"(() => {{ const r = OC.G.rooms.find(x => x.id === '{hid}'); if (!r || r.pid) return null; const p = Object.values(OC.G.pts).find(q => ['wall', 'waiting', 'triage'].includes(q.loc) && OC.canPlace(q, r).ok); return p ? p.id : null; }})()")
        for _ in range(12):   # wait for someone who can go there: arrivals come in as the shift runs
            if pid: break
            J("for (let i = 0; i < 100; i++) OC.step(0.1); for (const q of Object.values(OC.G.pts)) if (['wall', 'triage'].includes(q.loc) && q.esi > 2 && !q.arrest) { q.reg = 'done'; q.tri = 'done'; }"); clear()   # registered and triaged, as the player would
            pid = J(f"(() => {{ const r = OC.G.rooms.find(x => x.id === '{hid}'); if (!r || r.pid) return null; const p = Object.values(OC.G.pts).find(q => ['wall', 'waiting', 'triage'].includes(q.loc) && OC.canPlace(q, r).ok); return p ? p.id : null; }})()")
        if not pid: continue
        tried += 1
        J(f"OCUI.U.sheet = null; OCUI.U.sel = {{ type: 'pt', pid: {repr(pid)} }}; OCUI.render()"); page.wait_for_timeout(500)
        pt = J(f"OC3D.screenOf('room', '{hid}')")
        page.touchscreen.tap(pt['x'] + dx, pt['y'] + dy); page.wait_for_timeout(500)
        where = J(f"(OC.G.pts[{repr(pid)}] || {{}}).room || (OCUI.U.sheet && OCUI.U.sheet.type) || null")
        if where == hid or where == 'pick': placed += 1
        else: errors.append(f'  {hid} tapped at ({dx},{dy}): got {where}')
    ok(tried >= 3 and placed == tried, f'3D: hallway beds take the patient at their centre and 12 px off it ({placed}/{tried})')
    b.close()

print('\n'.join(checks))
if errors: print('\n'.join(errors[:20])); sys.exit(1)
print('No errors.')
