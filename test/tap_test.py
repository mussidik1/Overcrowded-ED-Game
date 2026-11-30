"""v0.36 (F-137, F-141, R4.13-06, R4.13-07, R4.13-08): a sweep of what a finger can hit and what an eye can read.

Tap targets: on a sideways phone (844x390) and an upright one (390x844), every control that is showing must take a tap anywhere in a
44x44 CSS px box. The sweep asks the page what a tap at a point would act on: the topmost element, or on the flat floor plan what the
floor plan's own tap rule answers (OCUI.hitAt: a small target also answers taps in the free space around it, and where several small
targets sit under one fingertip the floor asks which one, in a list of full-size rows). A control passes when every point of the 44 px
box around it reaches it and nothing else answers there without asking.

Text: on the flat floor plan at the default zoom, every label renders at 12 px or more. On the list board the two floating counters
are one bar that sits under the board, not over it, with 4.5:1 text.

SCENE=<name> runs one scene; SHOW=1 prints every failing control."""
import os, sys, json
from playwright.sync_api import sync_playwright
from _browser import launch

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
URL = 'file://' + ROOT + '/index.html'
SHOTS = os.path.join(os.path.dirname(__file__), 'shots'); os.makedirs(SHOTS, exist_ok=True)
errors, checks = [], []
def ok(cond, msg):
    checks.append(('ok   ' if cond else 'FAIL ') + msg)
    if not cond: errors.append('CHECK FAILED: ' + msg)

# Every control showing on the page, with the box a tap reaches it in.
MEASURE = r"""(() => {
  const SEL = 'button, a[href], input, select, textarea, summary, [data-act], [role="button"]';
  const out = [], W = innerWidth, H = innerHeight, map = document.getElementById('map');
  const owner = n => (n && n.closest ? n.closest(SEL) : null);
  const flat = () => map && !map.classList.contains('three') && window.OCUI && OCUI.hitAt;
  // what a tap at (x, y) reaches: a list (the floor plan may ask which of several), or one element
  const at = (x, y) => {
    if (x < 0 || y < 0 || x >= W || y >= H) return [];
    const t = document.elementFromPoint(x, y); if (!t) return [];
    if (flat() && map.contains(t)) return OCUI.hitAt(x, y);
    return [t];
  };
  const clipped = el => {   // partly scrolled out of a scrolling parent, or off the screen: swept when it is scrolled in
    const r = el.getBoundingClientRect(); if (r.left < -0.5 || r.top < -0.5 || r.right > W + 0.5 || r.bottom > H + 0.5) return true;
    for (let p = el.parentElement; p; p = p.parentElement) { const cs = getComputedStyle(p); if (/(auto|scroll|hidden|clip)/.test(cs.overflowX + cs.overflowY)) { const q = p.getBoundingClientRect(); if (r.left < q.left - 0.5 || r.top < q.top - 0.5 || r.right > q.right + 0.5 || r.bottom > q.bottom + 0.5) return true; } }
    return false;
  };
  for (const el of document.querySelectorAll(SEL)) {
    const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
    if (!r.width || !r.height || cs.visibility === 'hidden' || cs.pointerEvents === 'none' || el.disabled || el.closest('[hidden], [inert]') || el.matches('input[type="hidden"]')) continue;
    if (clipped(el)) continue;
    const lab = el.matches('input, select, textarea') ? (el.closest('label') || (el.id && document.querySelector(`label[for="${el.id}"]`))) : null;
    const one = t => !!t && (t === el || el.contains(t) || owner(t) === el || (!!lab && (t === lab || lab.contains(t))));
    const mine = L => L.some(one);
    let ox = (r.left + r.right) / 2, oy = (r.top + r.bottom) / 2;
    // a wrapper around other controls, or something covered, is not itself a target
    if (!mine(at(ox, oy))) { let f = null; for (const [fx, fy] of [[0.25, 0.5], [0.75, 0.5], [0.5, 0.25], [0.5, 0.75], [0.1, 0.5], [0.9, 0.5], [0.5, 0.1], [0.5, 0.9]]) { const x = r.left + r.width * fx, y = r.top + r.height * fy; if (mine(at(x, y))) { f = [x, y]; break; } } if (!f) continue; [ox, oy] = f; }
    // the owner (Nov 30, 2026): a finger on another target's own drawing picks that target, so that space counts as covered, not lost
    const onOther = (x, y, L) => L.length === 1 && !mine(L) && (() => { const t = document.elementFromPoint(x, y), o = t && t.closest('[data-act]'); return !!o && o === L[0]; })();
    const ext = (dx, dy) => { let n = 0; while (n < 30) { const x = ox + dx * (n + 1), y = oy + dy * (n + 1), L = at(x, y); if (!(mine(L) || (flat() && map.contains(el) && onOther(x, y, L)))) break; n++; } return n; };
    const ew = ext(-1, 0) + ext(1, 0) + 1, eh = ext(0, -1) + ext(0, 1) + 1;
    const what = (el.id ? '#' + el.id.replace(/[-_]?[0-9].*$/, '*') : el.tagName.toLowerCase()) + (el.getAttribute('class') ? '.' + String(el.getAttribute('class')).trim().split(/\s+/).slice(0, 2).join('.') : '') + (el.dataset.act ? `[${el.dataset.act}${el.dataset.arg && !/[0-9]/.test(el.dataset.arg) ? '=' + el.dataset.arg : ''}]` : '');
    out.push({ sign: el.classList.contains('msign'), in: { coach: !!el.closest('#coach') }, what, w: Math.round(r.width), h: Math.round(r.height), ew, eh, ok: ew >= 44 && eh >= 44, x: Math.round(ox), y: Math.round(oy), text: (el.textContent || el.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 28) });
  }
  return out;
})()"""

# Every piece of text on the flat floor plan, with the size it renders at.
MAPTEXT = r"""(() => {
  const out = [], svg = document.querySelector('#map svg.floor'); if (!svg) return out;
  const m = svg.getScreenCTM(), k = Math.hypot(m.a, m.b);
  for (const t of svg.querySelectorAll('text')) {
    const cs = getComputedStyle(t), r = t.getBoundingClientRect();
    if (!t.textContent.trim() || !r.width || !r.height || cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0 || t.closest('.mico')) continue;   // (the ? and ! inside a status icon are pictures, sized with the icon)
    let hid = false; for (let p = t.parentElement; p && p !== svg; p = p.parentElement) { const c = getComputedStyle(p); if (c.display === 'none' || c.visibility === 'hidden') hid = true; }
    if (hid || r.right < 0 || r.bottom < 0 || r.left > innerWidth || r.top > innerHeight) continue;
    let s = 1; for (let p = t; p && p !== svg; p = p.parentElement) { const tr = p.transform && p.transform.baseVal && p.transform.baseVal.consolidate(); if (tr) s *= Math.hypot(tr.matrix.a, tr.matrix.b); }
    out.push({ t: t.textContent.trim().slice(0, 20), px: +(parseFloat(cs.fontSize) * k * s).toFixed(2), cls: t.getAttribute('class') || (t.parentElement.getAttribute('class') || '') });
  }
  return out;
})()"""

FREE = "(OC.G.rooms.find(r => !r.pid && /^[0-9]+$/.test(r.id) && r.st === 'clean' && !r.closed && !r.iso) || {}).id"
# a busy department, held still: an hour and a half played by the autopilot, then a few patients placed by hand
BUSY = """(() => { const U = OCUI.U; U.modal = null; OC.G.card = null;
  for (let i = 0; i < 900; i++) { OC.step(0.1); if (OC.G.card) { if (OC.G.card.choices) OC.chooseCard(OC.G.card.choices[0].k); } if (i % 15 === 0) { if (OC.G.mode === 'md') OC.mdPlay({ budget: 1, acc: 0.6, line: 1 }); else OC.botStep({ budget: 1, acc: 0.6 }); } }
  OC.G.card = null; OC.trainPatient('uti', 'walk', { name: 'Door P.' }); OC.trainPatient('ankle', 'ems', { unit: 'Medic 3' }); OC.trainPatient('ankle', 'waiting', { name: 'Wait R.' });
  for (const k of ['H1', 'H2', 'Ch1', 'Ch3']) { const r = OC.G.rooms.find(x => x.id === k); if (r && !r.pid && r.st === 'clean' && !r.closed) OC.trainPatient('ankle', 'room', { room: k }); }
  U.freeze = true; U.paused = false; U.sheet = null; U.sel = null; OCUI.render(); })()"""

def run(pw, W, H):
    b = launch(pw)
    ctx = b.new_context(viewport={'width': W, 'height': H}, device_scale_factor=2, is_mobile=True, has_touch=True, reduced_motion='reduce')
    ctx.add_init_script("try { localStorage.setItem('oc-3d', '0'); localStorage.setItem('oc-seen-help2', '1'); localStorage.setItem('oc-seen-help2-md', '1'); localStorage.setItem('oc-seen-about', '1'); } catch (e) {}")
    page = ctx.new_page(); J = page.evaluate
    page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
    only = os.environ.get('SCENE')
    total = {'n': 0, 'bad': 0}; wide = []; signs = {}

    def sweep(name, scroll=None, within=None):
        """measure the scene as it stands; with `scroll` (a selector), also at each page of that scrolling box; `within` keeps to one part of the screen"""
        if only and only != name: return
        J("(() => { const t = document.getElementById('toasts'); if (t) t.innerHTML = ''; })()")   # a passing message is not part of the screen
        page.wait_for_timeout(250)
        seen, bad, good = {}, {}, set()
        def take():
            for r in J(MEASURE):
                if within and not r['in'].get(within): continue
                if r['sign']:   # the one exception, checked on its own terms (see the floor checks below)
                    signs[r['what']] = r; continue
                key = (r['what'], r['text']); seen[key] = r
                if r['ok']: good.add(key); bad.pop(key, None)   # a control under the header on one page of a scroll passes where it shows clear
                elif key not in good: bad[key] = r
        take()
        if scroll and page.locator(scroll).count():
            for _ in range(40):
                moved = J("(s) => { const e = document.querySelector(s); if (!e) return false; const y = e.scrollTop; e.scrollTop = y + Math.max(90, e.clientHeight * 0.25); return e.scrollTop > y + 1; }", scroll)
                if not moved: break
                page.wait_for_timeout(120); take()
            J("(s) => { const e = document.querySelector(s); if (e) e.scrollTop = 0; }", scroll)
        total['n'] += len(seen); total['bad'] += len(bad)
        sw = J("[document.documentElement.scrollWidth, innerWidth, visualViewport.scale]")
        if sw[0] > sw[1] + 1 or abs(sw[2] - 1) > 0.01: wide.append(f'{name} ({sw[0]} px wide, scale {sw[2]:.2f})')
        kinds = {}
        for r in bad.values(): kinds.setdefault(r['what'], []).append(r)
        detail = '; '.join(f"{len(v)}x {k} {v[0]['w']}x{v[0]['h']} reach {v[0]['ew']}x{v[0]['eh']} \"{v[0]['text']}\"" for k, v in sorted(kinds.items(), key=lambda kv: -len(kv[1]))[:(40 if os.environ.get('SHOW') else 6)])
        ok(len(seen) > 0 and not bad, f'{W}x{H} {name}: every control takes a tap in a 44x44 box ({len(seen)} controls{", " + str(len(bad)) + " too small: " + detail if bad else ""})')
        if bad or os.environ.get('SHOTS'): page.screenshot(path=os.path.join(SHOTS, f'tap_{W}x{H}_{name}.png'))

    def menu(tm, mode='rn'):
        J(f"(() => {{ const U = OCUI.U; U.sheet = null; U.modal = null; U.mode = '{mode}'; try {{ localStorage.removeItem('oc-save'); }} catch (e) {{}} U.replaceAsk = null; OCUI.showTitle(); }})()")
        page.wait_for_timeout(200)
        if tm != 'main': page.locator(f'#title [data-act="tmenu"][data-arg="{tm}"]').first.tap(); page.wait_for_timeout(250)

    def shift(mode, view, level='med'):
        J(f"(() => {{ const U = OCUI.U; U.sheet = null; U.modal = null; if (U.scene !== 'title') OCUI.showTitle(); U.mode = '{mode}'; U.view = '{view}'; try {{ localStorage.setItem('oc-view', '{view}'); localStorage.removeItem('oc-save'); }} catch (e) {{}} U.replaceAsk = null; OCUI.start('{level}'); }})()")
        page.wait_for_timeout(500); J(BUSY); page.wait_for_timeout(400)

    page.goto(URL); page.wait_for_timeout(700)
    side = W > H

    # ---- the menus
    menu('main'); sweep('menu', '#title')
    menu('play'); sweep('menu-play', '#title')
    menu('play', 'md'); sweep('menu-play-md', '#title')
    menu('learn'); sweep('menu-learn', '#title')
    menu('set'); sweep('menu-settings', '#title')
    menu('about'); sweep('menu-about', '#title')
    menu('play'); page.locator('#title [data-act="classCode"]').first.tap(); page.wait_for_timeout(300); sweep('class-code', '#sheet')
    J("OCUI.U.sheet = null; OCUI.render()"); menu('learn'); page.locator('#title [data-act="lessons"]').first.tap(); page.wait_for_selector('#sheet [data-act="lesson"]', timeout=5000); page.wait_for_timeout(600); sweep('lessons', '#sheet')
    J("OCUI.U.sheet = null; OCUI.render()")

    # ---- the list board, charge nurse
    shift('rn', 'list')
    sweep('list-rn', 'html')
    pid = J("(OC.active().find(p => p.loc === 'room' && !p.arrest) || {}).id")
    J("(pid) => { OCUI.U.sheet = { type: 'pt', pid }; OCUI.render(); }", pid); sweep('list-rn-card', '#sheet')
    J("OCUI.U.sheet = { type: 'zone', z: 'a' }; OCUI.render()"); sweep('list-rn-pod', '#sheet')
    J("OCUI.U.sheet = { type: 'team' }; OCUI.render()"); sweep('list-rn-team', '#sheet')
    J("OCUI.U.sheet = { type: 'divert' }; OCUI.render()"); sweep('list-rn-divert', '#sheet')
    J("OCUI.U.sheet = { type: 'beds' }; OCUI.render()"); sweep('list-rn-beds', '#sheet')
    J("OCUI.U.sheet = { type: 'help' }; OCUI.render()"); sweep('how-to-play', '#sheet')
    J("OCUI.U.sheet = { type: 'words' }; OCUI.render()"); sweep('words', '#sheet')
    J("OCUI.U.sheet = null; OCUI.U.paused = true; OCUI.render()"); sweep('pause-menu', '#modal')
    J("OCUI.U.paused = false; OCUI.render()")
    J("(() => { OC.trainConsult('train'); OCUI.render(); })()"); sweep('list-rn-box-ringing', 'html')

    # ---- the list board, attending
    shift('md', 'list')
    sweep('list-md', 'html')
    J("(() => { const G = OC.G, p = OC.pt(OC.trainPatient('cwp', 'room', { room: %s, name: 'Ord O.' })); p.prov = G.me; p.mine = true; p.ev = 'done'; OC.awaitOrders(p); OCUI.U.sheet = { type: 'pt', pid: p.id }; OCUI.render(); })()" % FREE)
    sweep('list-md-card', '#sheet')
    b0 = page.locator('#sheet [data-act="ordOpen"]').first
    if b0.count(): b0.tap(); page.wait_for_timeout(300); sweep('list-md-orders', '#sheet')
    J("(() => { const G = OC.G, p = OC.pt(OC.trainPatient('stemi', 'room', { room: %s, name: 'Ecg E.' })); p.prov = G.me; p.mine = true; p.ecgs = [{ src: 'ed', read: p.find.ecg, hr: 90, t: G.t, pick: null, tSign: null, done: false }]; OCUI.U.sheet = { type: 'pt', pid: p.id }; OCUI.render(); })()" % FREE)
    sweep('list-md-ecg', '#sheet')
    J("OCUI.U.sheet = null; OCUI.render()")

    # ---- the flat floor plan (a sideways phone; upright it asks to turn the phone)
    if side:
        shift('rn', 'map'); sweep('floor-rn')
        # Pod signs are the exception on the floor: each is as wide as its pod and as tall as the strip above its rooms allows. A 44 px
        # box would take the top half of the rooms under it, so a sign answers on its own shape, and where it laps over a room's top
        # edge the floor asks which. Its nurses are also reached from Team and from the list board's 44 px pod rows.
        if not only or signs: ok(len(signs) == 9 and all(v['w'] >= 90 and v['eh'] >= 20 and v['ew'] >= 44 for v in signs.values()), f"{W}x{H} floor: the nine pod signs keep their shape, pod-wide (smallest {min(v['w'] for v in signs.values())}x{min(v['h'] for v in signs.values())}, reach {min(v['eh'] for v in signs.values())} px tall): the one control here under 44 px, by design")
        r = J("(() => { const e = document.getElementById('mroom-1').getBoundingClientRect(); return [e.width, e.height]; })()")
        ok(r[0] >= 44 and r[1] >= 44, f'{W}x{H} floor: a room is 44 px each way ({r[0]:.1f}x{r[1]:.1f})')
        if not only:
            # what a fingertip reaches: a room directly; the Box from the free floor beside it; two people under one fingertip ask which
            pr = J("(() => { const p = OC.active().find(q => q.loc === 'room' && /^[0-9]+$/.test(String(q.room)) && !q.arrest); const r = document.getElementById('mroom-' + p.room).getBoundingClientRect(); return { pid: p.id, x: r.left + r.width / 2, y: r.top + r.height / 2 + 4 }; })()")
            page.touchscreen.tap(pr['x'], pr['y']); page.wait_for_timeout(400)
            ok(J("OCUI.U.sheet && OCUI.U.sheet.type") == 'pt' and J("OCUI.U.sheet.pid") == pr['pid'], 'a tap on a room opens the room, with no question asked')
            J("OCUI.U.sheet = null; OCUI.U.sel = null; OCUI.render()"); page.wait_for_timeout(300)
            bx = J("(() => { const r = document.getElementById('mBox').getBoundingClientRect(); const cx = (r.left + r.right) / 2, cy = (r.top + r.bottom) / 2; const lab = L => L.map(e => e.getAttribute('aria-label')); return { w: r.width, h: r.height, on: lab(OCUI.hitAt(cx, cy)), beside: lab(OCUI.hitAt(cx, cy - 18)), mouse: lab(OCUI.hitAt(cx, cy - 18, true)) }; })()")
            ok(bx['w'] < 44 and bx['on'][:1] == ['The Box'] and 'The Box' in bx['beside'] and 'The Box' not in bx['mouse'], f"the Box is drawn small ({bx['w']:.0f}x{bx['h']:.0f}) and a fingertip 18 px off it still reaches it (with whoever sits beside it, the floor asks which); a mouse is exact ({bx})")
            two = J("""(() => { const c = [...document.querySelectorAll('#mPeople .mp[data-act]')].filter(n => n.style.pointerEvents !== 'none').map(n => { const r = n.getBoundingClientRect(); return { x: (r.left + r.right) / 2, y: (r.top + r.bottom) / 2, name: n.getAttribute('aria-label') }; });
              for (const a of c) for (const b of c) if (a !== b && Math.abs(a.y - b.y) < 2 && Math.abs(a.x - b.x) > 14 && Math.abs(a.x - b.x) < 30) {
                for (const dy of [0, -14, 14, -18, 18]) { const x = (a.x + b.x) / 2, y = a.y + dy, L = OCUI.hitAt(x, y).map(e => e.getAttribute('aria-label')); if (L.length >= 2 && L.includes(a.name) && L.includes(b.name)) return { x, y, a: a.name, b: b.name, centre: OCUI.hitAt(a.x, a.y).map(e => e.getAttribute('aria-label')) }; } }
              return null; })()""")
            if two:
                ok(two['centre'] == [two['a']], f"a tap on the middle of one person picks that person alone, with no question (the owner, Nov 30, 2026: {two['centre']})")
                page.touchscreen.tap(two['x'], two['y']); page.wait_for_timeout(450)
                rows = J("[...document.querySelectorAll('#sheet [data-act=\"pickGo\"]')].map(b => ({ t: b.innerText.replace(/\\s+/g, ' '), h: b.getBoundingClientRect().height }))")
                ok(J("OCUI.U.sheet && OCUI.U.sheet.type") == 'pick' and len(rows) >= 2 and all(r['h'] >= 44 for r in rows) and any(r['t'].startswith(two['a'].split(',')[0]) for r in rows) and any(r['t'].startswith(two['b'].split(',')[0]) for r in rows) and 'Which one?' in page.inner_text('#sheet'), f"a tap between two people at the station asks which one, in rows of 44 px or more ({[r['t'] for r in rows][:4]})")
                sweep('floor-which-one', '#sheet')
                first = rows[0]['t'] if rows else ''
                page.locator('#sheet [data-act="pickGo"]').first.tap(); page.wait_for_timeout(400)
                st = J("JSON.stringify([OCUI.U.sheet && OCUI.U.sheet.type, OCUI.U.sel && OCUI.U.sel.type])")
                ok('pick' not in st and st != '[null,null]', f'picking a row does what a direct tap on them does ({first} -> {st})')
                J("OCUI.U.sheet = null; OCUI.U.sel = null; OCUI.render()"); page.wait_for_timeout(300)
            else: ok(False, 'two people stand side by side at the station (the sweep needs them)')
        J("(pid) => { OCUI.U.sheet = { type: 'pt', pid }; OCUI.render(); }", J("(OC.active().find(p => p.loc === 'room' && !p.arrest) || {}).id")); sweep('floor-rn-card', '#sheet')
        J("OCUI.U.sheet = null; OCUI.U.paused = true; OCUI.render()"); sweep('floor-pause-menu', '#modal')
        J("OCUI.U.paused = false; OCUI.U.sel = { type: 'prov', sid: OC.G.staff.find(s => s.role === 'md' && s.st === 'on').id }; OCUI.render()"); sweep('floor-rn-provider-picked')
        J("OCUI.U.sel = null; OCUI.render()")
        shift('md', 'map'); sweep('floor-md')
        # the floor's labels: 12 px or more at the default zoom
        if not only or only == 'floor-text':
            for mode in ['rn', 'md']:
                shift(mode, 'map'); page.wait_for_timeout(200)
                T = J(MAPTEXT); small = [t for t in T if t['px'] < 11.95]
                kinds = {}
                for t in small: kinds.setdefault(t['cls'], []).append(t)
                ok(len(T) >= 30 and not small, f"{W}x{H} floor ({mode}): every label on the floor plan renders at 12 px or more ({len(T)} labels, smallest {min(t['px'] for t in T):.1f} px" + (': ' + '; '.join(f"{len(v)}x .{k} {v[0]['px']} px \"{v[0]['t']}\"" for k, v in list(kinds.items())[:10]) if small else '') + ')')
                page.screenshot(path=os.path.join(SHOTS, f'tap_{W}x{H}_floor_{mode}.png'))
    else:
        shift('rn', 'map'); page.wait_for_timeout(200); sweep('turn-your-phone')
        J("OCUI.showToast ? 0 : 0"); J("(() => { OC.hooks.toast('A message is up', 'info', false); OCUI.render(); })()"); page.wait_for_timeout(300); sweep('turn-your-phone-message')

    # ---- Orientation and the summary
    J("(() => { const U = OCUI.U; U.sheet = null; U.modal = null; OCUI.showTitle(); try { localStorage.removeItem('oc-save'); } catch (e) {} U.replaceAsk = null; U.mode = 'rn'; U.view = 'list'; OCUI.start('train'); })()"); page.wait_for_timeout(700)
    sweep('orientation', within='coach')   # the preceptor's card and its buttons (it covers the board until Got it; the board itself is swept above)
    J("(() => { const U = OCUI.U; U.sheet = null; U.modal = null; OCUI.showTitle(); try { localStorage.removeItem('oc-save'); } catch (e) {} U.replaceAsk = null; U.mode = 'md'; U.view = 'list'; OCUI.start('rush'); })()"); page.wait_for_timeout(500)
    J(BUSY); J("(() => { OCUI.U.freeze = false; OC.G.t = OC.G.shift - 0.2; })()")
    for _ in range(40):
        if J("OCUI.U.scene") == 'report': break
        J("(() => { OC.G.card = null; OCUI.U.modal = null; })()"); page.wait_for_timeout(250)
    sweep('summary', '#report')

    # ---- the list board's counters (R4.13-08) and its small text (R4.13-07)
    if not only or only == 'list-counters':
        shift('rn', 'list'); page.wait_for_timeout(300)
        c = J("""(() => { const nb = document.getElementById('needBtn'), wm = document.getElementById('waitMeter'), vis = e => !!e && !e.hidden && e.getClientRects().length > 0 && getComputedStyle(e).display !== 'none';
          const lum = c => { const v = c.match(/[0-9.]+/g).slice(0, 3).map(x => { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); }); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]; };
          const ratio = e => { const cs = getComputedStyle(e); let bg = cs.backgroundColor, p = e; while (/rgba\\(0, 0, 0, 0\\)|transparent/.test(bg) && p.parentElement) { p = p.parentElement; bg = getComputedStyle(p).backgroundColor; } const a = lum(cs.color), b = lum(bg); return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05); };
          const sc = document.scrollingElement, main = document.querySelector('main');
          const scroller = [document.querySelector('.cols'), main, sc].find(e => e && e.scrollHeight > e.clientHeight + 4) || sc;
          scroller.scrollTop = scroller.scrollHeight; const last = [...document.querySelectorAll('#board .room, #log li')].filter(e => e.getClientRects().length).pop();
          const lr = last ? last.getBoundingClientRect() : null, nr = vis(nb) ? nb.getBoundingClientRect() : null;
          const wr = vis(wm) ? wm.getBoundingClientRect() : null, hit = (a, b) => !!(a && b && a.bottom > b.top + 1 && a.top < b.bottom && a.right > b.left && a.left < b.right);
          const res = { nb: vis(nb), wm: vis(wm), text: vis(nb) ? nb.innerText.replace(/\\s+/g, ' ') : '', wmText: vis(wm) ? wm.innerText.replace(/\\s+/g, ' ') : '',
            ratio: Math.min(...[nb, wm].filter(vis).map(ratio)), ratios: [nb, wm].filter(vis).flatMap(b => [...b.querySelectorAll('*')].filter(e => e.childElementCount === 0 && e.textContent.trim()).map(ratio)),
            sameRow: !!(nr && wr && Math.abs(nr.bottom - wr.bottom) < 2), touch: hit(nr, wr), wmBox: wr ? [Math.round(wr.left), Math.round(wr.top), Math.round(wr.right), Math.round(wr.bottom)] : null, nbBox: nr ? [Math.round(nr.left), Math.round(nr.top), Math.round(nr.right), Math.round(nr.bottom)] : null,
            covers: hit(lr, nr) || hit(lr, wr), lastBottom: lr ? lr.bottom : null, nbTop: nr ? nr.top : null };
          scroller.scrollTop = 0; return res; })()""")
        ok(c['nb'] and c['wm'] and c['sameRow'] and not c['touch'], f"{W}x{H} list board: the meter and Next share one row at the bottom and don't touch (meter {c['wmBox']}, Next {c['nbBox']})")
        ok('waiting' in c['wmText'].lower() and 'Next' in c['text'] and not any(ch.isdigit() for ch in c['text'].split('Next')[0]), f"one number, not two: the meter counts (\"{c['wmText']}\"), Next says where it goes (\"{c['text']}\")")
        ok(min([c['ratio']] + c['ratios']) >= 4.5, f"its text has 4.5:1 contrast or better ({min([c['ratio']] + c['ratios']):.1f}:1)")
        ok(not c['covers'], f"scrolled to the end, it covers no room and no log line (last line ends at {c['lastBottom']}, the counter starts at {c['nbTop']})")
        pn = J("[...document.querySelectorAll('#board .pn')].map(e => parseFloat(getComputedStyle(e).fontSize))")
        ok(pn and min(pn) >= 12, f'{W}x{H} list board: patient names are 12 px or more ({min(pn) if pn else None})')
        J("OCUI.U.sheet = { type: 'help' }; OCUI.render()"); page.wait_for_timeout(250)
        hp = page.inner_text('#sheet')
        ok('zoom buttons' not in hp and 'meter at the bottom left' in hp, 'How to play points at the meter where it is (the bottom left), not "by the zoom buttons"')
        J("OCUI.U.sheet = null; OCUI.render()")
        if side:   # on the floor plan the meter rides the left rail, over Next, and covers no room
            shift('rn', 'map'); page.wait_for_timeout(300)
            m = J("""(() => { const wm = document.getElementById('waitMeter'), nb = document.getElementById('needBtn'), a = wm.getBoundingClientRect(), b = nb.getBoundingClientRect(), mp = document.getElementById('map').getBoundingClientRect();
              const over = [...document.querySelectorAll('#mRooms [data-act=\"room\"]')].filter(e => { const r = e.getBoundingClientRect(); return r.right > a.left && r.left < a.right && r.bottom > a.top && r.top < a.bottom; }).length;
              return { rail: !!wm.closest('#railL'), above: a.bottom <= b.top + 1, offMap: a.right <= mp.left + 1, over, h: a.height, w: a.width }; })()""")
            ok(m['rail'] and m['above'] and m['offMap'] and m['over'] == 0 and m['h'] >= 44 and m['w'] >= 44, f'{W}x{H} floor: the meter rides the left rail over Next, off the floor, covering no room ({m})')
            J("OCUI.U.sheet = { type: 'help' }; OCUI.render()"); page.wait_for_timeout(250)
            ok('zoom buttons' not in page.inner_text('#sheet') and 'meter at the bottom left' in page.inner_text('#sheet'), 'and How to play says so there too')
            J("OCUI.U.sheet = null; OCUI.render()")
    # the Class code notice (F-141)
    if not only or only == 'class-code':
        menu('play')
        fs = J("[...document.querySelectorAll('#title .t-warn')].map(e => parseFloat(getComputedStyle(e).fontSize))")
        ok(fs and min(fs) >= 12, f'{W}x{H}: the teaching-game notice on the menus is 12 px or more ({fs})')
    ok(not wide, f'{W}x{H}: no screen is wider than the phone (a wide one makes the browser zoom the whole page out)' + (': ' + '; '.join(wide) if wide else ''))
    b.close()
    return total

with sync_playwright() as pw:
    for W, H in [(844, 390), (390, 844)]:
        if os.environ.get('SIZE') and os.environ['SIZE'] != f'{W}x{H}': continue
        t = run(pw, W, H)
        checks.append(f'     {W}x{H}: {t["n"]} controls swept, {t["bad"]} under 44 px')
print('\n'.join(checks))
if errors: print('\n'.join(errors[:40])); sys.exit(1)
print('No errors.')
