"""The doctor's side of the one-mode game (v0.42) at phone size: direct a patient's care, write orders, make the call, answer the radio."""
import os
from playwright.sync_api import sync_playwright
from _browser import launch

URL = 'file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots')
errors, checks = [], []

def ok(cond, msg):
    checks.append(('ok   ' if cond else 'FAIL ') + msg)
    if not cond: errors.append('CHECK FAILED: ' + msg)

def run():
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as pw:
        b = launch(pw)
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, reduced_motion='reduce')
        ctx.add_init_script("Math.random = (() => { let s = 20261130; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();")   # the same shift every run (the CI flake of Nov 30, 2026)
        page = ctx.new_page()
        page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
        page.on('console', lambda m: errors.append('console.' + m.type + ': ' + m.text) if m.type == 'error' else None)
        J = page.evaluate

        def tap(sel, timeout=1500):
            for _ in range(3):
                try:
                    loc = page.locator(sel).first
                    if loc.count() == 0: return False
                    loc.tap(timeout=timeout); page.wait_for_timeout(160); return True
                except Exception:
                    page.wait_for_timeout(150)
            return False

        def sim(minutes, until='false'):
            J('() => { let n = 0; const end = OC.G.t + %s; while (OC.G.t < end && !OC.G.over && n++ < 30000) { OC.botStep(); OC.step(0.1); if (%s) break; } }' % (minutes, until))   # v0.42: the autopilot runs the board; the calls on your patient stay yours
            page.wait_for_timeout(250)

        def open_pt(pid):
            if page.is_visible('#sheetWrap'): tap('.sheet-x')
            J('window.scrollTo(0, 0)')
            tap('#room-' + J(f"OC.pt('{pid}').room"))
            page.wait_for_timeout(150)

        # ---------- title: one game ----------
        page.goto(URL, wait_until='domcontentloaded'); page.evaluate("() => localStorage.setItem('oc-view', 'list')"); page.goto(URL, wait_until='domcontentloaded')
        page.wait_for_timeout(1200)
        ok(page.locator('#title [data-act="mode"]').count() == 0, 'one game: no role to pick on the menu')
        tap('[data-act="tmenu"][data-arg="play"]')
        tap('[data-act="pack"][data-arg="national"]')
        tap('button.lvl[data-arg="med"]')
        page.wait_for_timeout(400)
        ok(J('OC.G.solo') and J('OC.G.mode') == 'md' and J('OC.G.me') == 'you', 'Manic Monday: you run the whole ED')
        ok(page.is_visible('#modalWrap') and 'whole ed' in page.inner_text('#modal').lower() and 'Direct their care' in page.inner_text('#modal'), 'the first-shift card explains directing care')
        tap('#modal [data-act="firstHelp"]')
        ok(page.is_visible('#sheetWrap') and 'Direct their care' in page.inner_text('#sheet'), 'and so does How to play')
        page.screenshot(path=f'{OUT}/md_00_help.png')
        tap('.sheet-x')
        for _ in range(10):
            if page.is_visible('#modalWrap'): tap('#modal [data-act="resume"]') or tap('#modal [data-act="modalOk"]')
            elif J('OC.G.running'): break
            page.wait_for_timeout(200)
        page.wait_for_timeout(600)
        ok(J('OC.G.running'), 'the shift is running')
        ok(page.inner_text('.brand small').lower() == 'full ed', 'header says Full ED')

        # ---------- direct a patient's care ----------
        J('() => { let n = 0; while (n++ < 3000 && !OC.inRooms().some(p => OC.needsProv(p) && !p.prov && !p.arrest)) { OC.botStep({ prov: false }); OC.step(0.1); } }')   # you room them: the autopilot runs the board, minus providers
        pid = J("() => { const p = OC.inRooms().filter(p => OC.needsProv(p) && !p.prov && !p.arrest).sort((a, b) => OC.vEsi(a) - OC.vEsi(b))[0]; return p ? p.id : null; }")
        ok(pid is not None, 'a roomed patient is waiting for a provider')
        if pid is None: raise SystemExit('no patient to see; stopping')
        open_pt(pid)
        ok(page.locator('#sheet [data-act="direct"]').count() == 1 and page.locator('#sheet [data-act="assign"]').count() >= 2, 'their card offers Direct their care, and the providers')
        page.screenshot(path=f'{OUT}/md_01_see.png')
        tap('#sheet [data-act="direct"]')
        ok(J(f"OC.pt('{pid}').mine") and J('OC.G.stats.md.seen') == 1, 'you direct their care')
        if not page.is_visible('#sheetWrap'): open_pt(pid)
        tap('#sheet [data-act="assign"]')
        ok(J(f"!!OC.pt('{pid}').prov") and J(f"OC.pt('{pid}').mine"), 'a provider examines them; the care stays yours')
        sim(30, f"OC.pt('{pid}').ord === 'need'")
        ok(J(f"OC.pt('{pid}').ord") == 'need', 'exam done: orders needed')
        open_pt(pid)
        ok(page.locator('#sheet [data-act="ordT"]').count() >= 15, 'the order sheet lists tests and treatments')
        ex = J(f"OC.examOf(OC.pt('{pid}'))")
        ok(ex and ex in page.inner_text('#sheet .ph-cc'), f'the card shows what the exam found: {ex}')
        J("OCUI.U.modal = { type: 'scen', unit: 'Medic 1', doc: 'You', pack: 'national', sc: OC.SCEN.national[4] }; OCUI.render()"); page.wait_for_timeout(250)
        mt = page.inner_text('#modal')
        ok('He may refuse' in mt and 'No: transport' in mt and 'Approve' not in mt and 'They ask if he can refuse' in mt, 'a refusal call asks "Can he refuse?" and its buttons say the action')
        J("OCUI.U.modal = null; OCUI.render()"); page.wait_for_timeout(150)
        # since v0.19 tests are named (CBC, chest X-ray); only the ECG is still ordered by kind
        right = J(f"(() => {{ const p = OC.pt('{pid}'); return {{ wk: [...OC.needOf(p).n.filter(d => !(p.det || []).includes(d)), ...(p.right.wk.includes('ecg') && !p.wk.includes('ecg') ? ['ecg'] : [])], tr: p.right.tr.filter(k => !p.tr.includes(k)), dx: p.dx }}; }})()")
        # v0.28: orders live in menus, and treatments are picked as drugs
        right['tr'] = J(f"(() => {{ const p = OC.pt('{pid}'); return {right['tr']}.flatMap(k => OC.drugsFor(p, k).length ? OC.drugsFor(p, k) : [k === 'pace' ? 'tcp' : k]); }})()".replace("True", "true"))
        def otap(kind, k):
            sel = f'#sheet [data-act="ordT"][data-arg="{pid}|{kind}|{k}"]'
            for m in J(f"OCUI.omOf('{k}')"):   # open only menus that are closed: tapping an open one closes it
                if not page.is_visible(sel) and page.get_attribute(f'#sheet [data-act="ordMenu"][data-arg="{m}"]', 'aria-expanded') != 'true': tap(f'#sheet [data-act="ordMenu"][data-arg="{m}"]')
            tap(sel)
        ok(page.locator('#sheet [data-act="ordMenu"][data-arg="med"]').count() == 1 and page.locator('#sheet [data-act="ordMenu"][data-arg="resus"]').count() == 1, 'orders sit in menus, with a separate resuscitation set')
        for k in right['wk']: otap('t', k)
        for k in right['tr']: otap('r', k)
        n = len(right['wk']) + len(right['tr'])
        ok(page.locator('#sheet .och.on').count() == n, f"picked {n} orders for {right['dx']}")
        page.screenshot(path=f'{OUT}/md_02_orders.png')
        c0 = J('OC.G.care')
        tap('#sheet [data-act="sign"]')
        ok(J(f"OC.pt('{pid}').ord") == 'signed' and J('OC.G.stats.md.clean') >= 1 and J('OC.G.care') > c0, 'signed a clean order set')

        # ---------- name the diagnosis (v0.28) ----------
        sim(240, f"(() => {{ const p = OC.pt('{pid}'); return !!p.dxq || p.dsp === 'mddecide' || p.dsp === 'decide' || !!p.mdPick || p.loc === 'gone'; }})()")
        # a field-activated alert (stroke, STEMI, trauma) arrives with its diagnosis known: no question to ask
        ok(J(f"(() => {{ const p = OC.pt('{pid}'); return !!p.dxq || p.loc === 'gone' || !!p.arrest || (!!p.alertOn && !!p.dxK) || (!!p.gray && p.dsp === 'decide') || (OC.NODX.has(p.ck) && p.dsp === 'mddecide'); }})()"), 'results back: the diagnosis question is open (or an alert arrived diagnosed; a gray-zone patient goes to the observe-or-admit call; a refill, laceration or psych visit has no diagnosis to name)')
        if J(f"!!OC.pt('{pid}').dxq"):
            open_pt(pid)
            ok('what’s the diagnosis?' in page.inner_text('#sheet').lower() and page.locator('#sheet [data-act="dxPick"]').count() == 4, 'results back: you pick the diagnosis from four')
            dx = J(f"OC.dxName(OC.pt('{pid}').ck)")
            tap(f'#sheet [data-act="dxPick"][data-arg="{pid}|{dx}"]')
            ok(J(f"OC.pt('{pid}').dxK") and J('OC.G.stats.md.dxCalled') == 1 and J(f"!!(OC.pt('{pid}').dxPend && OC.pt('{pid}').dxPend.right)"), 'the diagnosis is recorded, and scores when the patient leaves (QA2-1)')
            ok('Legal risk' in page.inner_text('body') and 'Accuracy' not in page.inner_text('#top'), 'legal risk shows on the floor; accuracy waits for the report (QA2-1)')
            if page.is_visible('#sheetWrap'): tap('.sheet-x')
        # ---------- make the call ----------
        sim(240, f"(() => {{ const p = OC.pt('{pid}'); return p.dsp === 'mddecide' || p.dsp === 'decide' || !!p.mdPick || p.loc === 'gone'; }})()")
        st = J(f"(() => {{ const p = OC.pt('{pid}'); return {{ dsp: p.dsp, pick: p.mdPick || null, want: p.dispo, con: p.con || null, gray: p.gray ? p.gray.right : null, loc: p.loc }}; }})()")
        if st['dsp'] == 'mddecide' and not st['gray']:
            open_pt(pid)
            why = J(f"OC.whyOf(OC.pt('{pid}'))")
            ok(not (why and why in page.inner_text('#sheet')), 'on a shift the card doesn\'t explain the workup at the call (it would give the diagnosis away; the report does, QA2-1)')
            pl = J(f"(() => {{ const p = OC.pt('{pid}'); const named = (p.det || []).map(d => OC.FIND_PLAIN[((p.dres && p.dres[d]) || OC.detResult(p, d))[0]]); const kinds = Object.keys(p.find).filter(k => k !== 'ecg' && p.wk.includes(k) && !(p.det || []).some(d => OC.DET_KIND(d) === k)).map(k => OC.FIND_PLAIN[p.find[k]]); return [...named, ...kinds].filter(Boolean); }})()")   # v0.19: named tests show their own results   # only the tests that were ordered: a reasonable extra (an ECG in DKA) has a result line only if someone ordered it   # the attending signs ECGs from the tracing, never the written reading (v0.34), so an ECG reading has no plain-words line here
            ok(all(x in page.inner_text('#sheet') for x in pl), f'results carry plain words: {pl}')
        if st['dsp'] in ('mddecide', 'decide'):
            open_pt(pid)
            page.screenshot(path=f'{OUT}/md_03_decide.png')
            if st['dsp'] == 'decide':
                tap(f'#sheet [data-act="gray"][data-arg$="|{st["gray"]}"]')
            elif st['want'] == 'home':
                tap(f'#sheet [data-act="mdd"][data-arg="{pid}|home"]')
            elif st['want'] == 'transfer':
                tap(f'#sheet [data-act="mdd"][data-arg="{pid}|transfer"]')
            else:
                tap(f'#sheet [data-act="mdd"][data-arg="{pid}|consult"]')
                ok(page.locator('#sheet [data-act="consultSpec"]').count() >= 3, 'Admit opens the consult list')
                page.screenshot(path=f'{OUT}/md_03b_consult.png')
                tap(f'#sheet [data-act="consultSpec"][data-arg="{st["con"]}"]')
            ok(J('OC.G.stats.md.dispoRight') >= 1, f"made the right call ({st['want']})")
        else:
            ok(st['pick'] is not None or st['loc'] == 'gone', f'decision handled on the way ({st})')
        if page.is_visible('#sheetWrap'): tap('.sheet-x')

        # ---------- the radio ----------
        J('() => { if (OC.G.box.cur) OC.G.box.cur = null; OC.trainConsult(); }')
        page.wait_for_timeout(300)
        ok('Find a doctor' in page.inner_text('#boxbar'), 'medical direction: find a doctor for the line')
        tap('#boxbar .bx-btn')
        tap('#sheet [data-act="boxDoc"]')
        ok(page.locator('#modal p.scen').count() == 1, 'the doctor is on the line, and you read the medic\'s call')
        page.screenshot(path=f'{OUT}/md_04_radio.png')
        a = J('(() => { const m = OCUI.U.modal; return m && m.sc ? !!m.sc.a : null; })()')
        ok(a is not None, 'the call has a right answer')
        tap(f'#modal [data-act="scen"][data-arg="{1 if a else 0}"]')
        ok(J('OC.G.stats.boxC.right') >= 1, 'right order on the radio')
        page.screenshot(path=f'{OUT}/md_04b_radio_result.png')
        tap('#modal [data-act="modalOk"]')
        J("() => { window._al = OC.trainPatient('stemi', 'alert', { eta: 9 }); }")
        page.wait_for_timeout(250)
        ok(page.locator('#boxbar .bx-btn').count() == 1, 'alert reports are yours to take')
        J("() => { OCUI.U.modal = null; OCUI.render(); }"); page.wait_for_timeout(150)
        tap('#boxbar .bx-btn')
        J("() => { OCUI.U.paused = false; OCUI.U.modal = null; }")
        ok(J('!!OC.pt(window._al).pren'), 'you took the report')

        # ---------- team and board ----------
        tap('[data-act="team"]')
        if page.is_visible('#sheetWrap'):
            ok(page.locator('#sheet [data-act="pizza"]').count() == 1, 'you run the team too')
            page.screenshot(path=f'{OUT}/md_05_team.png')
            tap('.sheet-x')
        sim(90)
        J('window.scrollTo(0, 0)')
        page.screenshot(path=f'{OUT}/md_06_board.png')

        # ---------- finish the shift ----------
        J('() => { OCUI.U.modal = null; let n = 0; while (!OC.G.over && n++ < 20000) { OC.botStep(); OC.step(0.1); if (n % 20 === 0) OC.mdPlay({ budget: 2, acc: 0.95, line: 1 }); } }')   # 0.8 sometimes got the bot fired on a slow runner, and a firing has no shift summary
        page.wait_for_timeout(900)
        txt = page.inner_text('#modal') if page.is_visible('#modalWrap') else page.inner_text('body')
        ok('shift summary' in txt.lower() and 'whose care you directed' in txt.lower() and 'the department' in txt.lower() and 'flow' in txt.lower(), 'one shift report: your calls and the department')
        page.set_viewport_size({'width': 390, 'height': 3200}); page.wait_for_timeout(300)
        page.screenshot(path=f'{OUT}/md_07_report.png', full_page=False)
        page.set_viewport_size({'width': 390, 'height': 844})
        R = J('OC.G.report')
        print('report', {k: R[k] for k in ['care', 'stars', 'wait', 'left']}, R['md'])
        ok(J("localStorage.getItem('oc-best4-ed-med')") is not None, f"best score kept for the one-mode game (average of the seven: {R.get('avg')})")
        b.close()

run()
for c in checks: print(c)
print('ERRORS:\n  ' + '\n  '.join(errors) if errors else 'No errors.')
