"""v0.36: the shift summary and three small fixes.
F-139: no "Best" on a score that earned nothing. F-140: the attending sees no workup tags on a patient no doctor has written orders
for. F-142: the keyboard's place goes to a control, not the page, when a card with no opener closes. R5.13-09/10 and R5.14-07: the
attending's summary gives the reason for each diagnosis and ECG to review, in the part that shows without opening anything, and
names its numbers so two "clinical" figures don't sit side by side. R6.13-10: the risk row lists every part of the score."""
import os, sys
from playwright.sync_api import sync_playwright
from _browser import launch, TAB_OK

URL = 'file://' + os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'index.html'))
errors, checks = [], []
def ok(cond, msg):
    checks.append(('ok   ' if cond else 'FAIL ') + msg)
    if not cond: errors.append('CHECK FAILED: ' + msg)

ROOM = "G.rooms.find(r => !r.pid && /^[0-9]+$/.test(r.id) && r.st === 'clean' && !r.closed && !r.iso).id"
# is this element showing without opening anything (not inside a closed <details>)?
SHOWN = """(sel) => { const e = document.querySelector(sel); if (!e) return false; for (let d = e.closest('details'); d; d = d.parentElement && d.parentElement.closest('details')) if (!d.open) return false; const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; }"""

with sync_playwright() as pw:
    b = launch(pw)
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=1, is_mobile=True, has_touch=True)
    ctx.add_init_script("try { localStorage.setItem('oc-view', 'list'); } catch (e) {}")
    page = ctx.new_page(); J = page.evaluate
    page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))
    page.goto(URL); page.wait_for_timeout(500)

    # ---- F-142: the first-shift card closes, and the focus lands on a control
    J("OCUI.U.mode = 'rn'; OCUI.start('easy')"); page.wait_for_timeout(600)
    ok(page.is_visible('#modalWrap') and 'Three things to know' in page.inner_text('#modal'), 'a first shift opens on the first-shift card')
    page.keyboard.press('Enter'); page.wait_for_timeout(500)
    foc = J("(() => { const a = document.activeElement; return a ? (a.id || a.tagName) : ''; })()")
    ok(not page.is_visible('#modalWrap') and foc in ('needBtn', 'btnPause'), f'after Start the shift the keyboard\'s place is on a control, not the page (on #{foc})')
    page.keyboard.press('Tab'); page.wait_for_timeout(150)
    ok(not TAB_OK or J("!!document.activeElement && document.activeElement !== document.body && !!document.activeElement.closest('.app')"), 'and Tab moves on from there through the board')

    # ---- F-139: an idle charge-nurse shift lists no "Best"
    J("(() => { const G = OC.G; OCUI.U.modal = null; let n = 0; while (!G.over && n++ < 9000) { OC.step(0.1); if (G.card && G.card.choices) OC.chooseCard(G.card.choices[0].k); } })()")
    for _ in range(30):
        if J("OCUI.U.scene") == 'report': break
        page.wait_for_timeout(200)
    rep = page.inner_text('#report')
    ok(J("OCUI.U.scene") == 'report' and J("OC.G.report.stars") == 0, 'an idle charge-nurse shift ends on its summary with no stars')
    nobest = J("[...document.querySelectorAll('#report .scard')].every(c => !/Best:/.test(c.textContent) || /★/.test((c.querySelector('i') || {}).textContent || ''))")
    ok(nobest and 'Hurt most:' in rep, 'it lists what hurt most and no "Best": a score with no star earned has no best work to name')
    ok('No rank points' in rep or '+0 rank points' in rep, 'and it earns no rank points')

    # ---- the attending's summary
    J("OCUI.showTitle()"); page.wait_for_timeout(1100)
    J("OCUI.U.mode = 'md'; OCUI.start('med')"); page.wait_for_timeout(600)
    J("OCUI.U.modal = null; OC.G.card = null; OCUI.U.paused = true")
    # F-140: another doctor's alert patient, before any order: no workup tags
    pid = J("(() => { const G = OC.G; const p = OC.pt(OC.trainPatient('stemi', 'room', { room: %s, name: 'Tag T.' })); const d = G.staff.find(s => s.role === 'md' && s.id !== G.me && s.st === 'on'); p.prov = d ? d.id : null; p.mine = false; p.ev = 'none'; p.work = {}; p.treat = {}; p.ord = null; p.alertOn = true; OCUI.render(); return p.id; })()" % ROOM)
    page.wait_for_timeout(300)
    tags = J("(pid) => { const p = OC.pt(pid), r = document.getElementById('room-' + p.room) || [...document.querySelectorAll('#board .room')].find(e => e.textContent.includes('Tag T.')); return r ? [...r.querySelectorAll('.tags .tg')].map(e => e.textContent) : null; }", pid)
    ok(tags is not None and not any(t in ('ECG', 'LAB', 'Lab', 'Labs', 'RX', 'RT') for t in tags), f'F-140: another doctor\'s alert patient shows no needed-work tags before any order ({tags})')
    J("(pid) => { const p = OC.pt(pid); p.work.ecg = { st: 'run', tOrd: OC.G.t, due: OC.G.t + 5 }; OCUI.render(); }", pid); page.wait_for_timeout(250)
    tags2 = J("() => { const r = [...document.querySelectorAll('#board .room')].find(e => e.textContent.includes('Tag T.')); return r ? [...r.querySelectorAll('.tags .tg')].map(e => e.textContent) : null; }")
    ok(tags2 is not None and len(tags2) == 1, f'work that has been ordered does show ({tags2})')
    J("OCUI.U.mode = 'rn'"); J("OCUI.render()")   # (the charge nurse's own board is covered by ui_test)
    J("OCUI.U.mode = 'md'")
    # two wrong diagnoses, one wrong ECG, then the end of the shift
    J("""(() => { const G = OC.G; G.train = null;
      const mk = (k, name, pick) => { const p = OC.pt(OC.trainPatient(k, 'room', { room: %s, name })); p.prov = G.me; p.mine = true; p.ev = 'done'; OC.awaitOrders(p); p.dxq = [OC.dxName(k), pick]; OC.dxPick(p.id, pick); return p; };
      mk('chole', 'Carmen A.', 'Inferior STEMI'); mk('stroke', 'Otis B.', 'Migraine'); G.stats.md.seen = (G.stats.md.seen || 0) + 2;
      const e = OC.pt(OC.trainPatient('pericard', 'room', { room: %s, name: 'Peri C.' })); e.ecgs = [{ src: 'ed', read: e.find.ecg, hr: 96, t: G.t, pick: null, tSign: null, done: false }]; OC.ecgSign(e.id, 'stemi');
      const l = OC.pt(OC.trainPatient('dissect', 'room', { room: %s, name: 'Lev D.' })); l.ecgs = [{ src: 'ed', read: l.find.ecg, hr: 80, t: G.t, pick: null, tSign: null, done: false }]; OC.ecgSign(l.id, 'stemi');
      OCUI.U.paused = false; G.t = G.shift - 0.2; })()""" % (ROOM, ROOM, ROOM))
    for _ in range(40):
        if J("OCUI.U.scene") == 'report': break
        J("(() => { OC.G.card = null; OCUI.U.modal = null; })()"); page.wait_for_timeout(250)
    ok(J("OCUI.U.scene") == 'report', 'the attending shift ends on its summary')
    rep = page.inner_text('#report')
    ok('diagnoses to review' in rep.lower() and J(SHOWN, '#report .dxmiss'), 'Diagnoses to review shows without opening anything')
    li = page.locator('#report .dxmiss li')
    t0 = ' '.join(li.all_inner_texts())
    ok('Carmen A.' in t0 and 'Ultrasound:' in t0 and 'Gallstones' in t0 and 'gallbladder' in t0, 'a missed cholecystitis says why: the ultrasound finding, and the diagnosis in plain words')
    ok('Otis B.' in t0 and 'Exam:' in t0 and 'droop' in t0 and 'clot' in t0, 'a missed stroke says why: the exam, and the diagnosis in plain words')
    ok(page.locator('#report .dxmiss li .ol-w').count() == li.count() and li.count() >= 2, f'every diagnosis to review has its reason ({li.count()} lines)')
    ok('ecgs you signed' in rep.lower() and J(SHOWN, '#report .ecglog'), 'ECGs you signed shows without opening anything')
    et = ' '.join(page.locator('#report .ecglog li').all_inner_texts())
    ok('Peri C.' in et and 'you signed STEMI' in et and 'Diffuse ST elevation with PR depression' in et and 'pericarditis' in et, 'an ECG signed wrong shows the reading and one line of why')
    ok(page.locator('#report .ecglog li svg.ecg').count() >= 2, 'with its tracing')
    ok('5 mm/mV' in ' '.join(J("[...document.querySelectorAll('#report .ecglog svg.ecg text')].map(t => t.textContent)")) and 'half size' in et, 'a high-voltage tracing is marked half standard, and its reason says so')
    ok('10 minutes' in rep, 'the summary names the 10-minute signature target')
    ok('Clinical accuracy' not in rep and 'Orders and diagnoses right' in rep, 'the second "clinical" number is named for what it counts (R5.13-09)')
    ok('Legal risk peaked at' in rep and 'Legal risk at its peak' in rep, 'Legal is labelled as the shift\'s peak risk')
    ok('from the average of your own scores' in rep or 'capped by the patients you saw' in rep, 'the stars say where they come from')
    cards = J("[...document.querySelectorAll('#report .scards')[0].querySelectorAll('.scard')].map(c => c.innerText.replace(/\\n/g, ' | '))")
    ok(len(cards) == 4 and not any('The Box' in c for c in cards[:1]), f'the Clinical card never blames the Box ({cards[0]})')
    J("OCUI.showTitle()"); page.wait_for_timeout(300)
    J("OCUI.U.sheet = { type: 'help' }; OCUI.render()"); page.wait_for_timeout(300)
    help_md = page.inner_text('#sheet')
    ok('shows when the patient leaves' not in help_md and 'shift summary' in help_md and '10 minutes' in help_md, 'How to play says where an ECG signature gets its answer: the shift summary, not "when the patient leaves"')
    ok('highest' in help_md and 'average' in help_md, 'and that Legal reads the highest risk and the stars the average')

    # ---- R6.13-10: the risk row on the card lists every part
    J("OCUI.U.sheet = null; OCUI.U.mode = 'rn'; OCUI.start('easy')"); page.wait_for_timeout(600)
    J("(() => { const G = OC.G; OCUI.U.modal = null; G.card = null; OCUI.U.paused = true; const p = OC.pt(OC.trainPatient('cwp', 'room', { room: %s, age: 30, name: 'Low R.' })); p.ev = 'done'; p.dxK = true; p.det = ['trop']; p.work.lab = { st: 'done', tDone: G.t }; OCUI.U.sheet = { type: 'pt', pid: p.id }; OCUI.render(); })()" % ROOM)
    page.wait_for_timeout(300)
    risk = J("(() => { const r = [...document.querySelectorAll('#sheet .ph-cc > div')].find(d => d.firstElementChild && d.firstElementChild.textContent === 'Risk'); return r ? r.innerText : ''; })()")
    ok(all(x in risk for x in ['history', 'ECG normal (0)', 'age under 45 (0)', 'troponin']) and risk.count('(') >= 5, f'the HEART row lists all five parts, zeros included ("{risk[:160]}")')
    b.close()

print('\n'.join(checks))
if errors: print('\n'.join(errors[:20])); sys.exit(1)
print('No errors.')
