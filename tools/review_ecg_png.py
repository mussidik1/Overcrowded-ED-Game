# Draws every ECG reading the game uses to docs/clinical-review/ecg/*.png for the clinical review (needs a built index.html).
# python3 tools/review_ecg_png.py, then node tools/review_packets.js
import os, re, sys, json
from playwright.sync_api import sync_playwright
root = '/home/user/Overcrowded-ED-Game'; out = os.path.join(root, 'docs', 'clinical-review', 'ecg'); os.makedirs(out, exist_ok=True)
with sync_playwright() as pw:
    import sys; sys.path.insert(0, root + '/test'); from _browser import launch; b = launch(pw); pg = b.new_page(viewport={'width': 1400, 'height': 760}, device_scale_factor=1)
    pg.goto('file://' + root + '/index.html'); pg.wait_for_timeout(800)
    reads = pg.evaluate("[...new Set(OC.CASES.map(c => c.find && c.find.ecg).filter(Boolean))]")
    names = []
    hrs = pg.evaluate("""(reads) => { const out = {}; for (const r of reads) { const c = OC.CASES.find(x => x.find && x.find.ecg === r); OC.newGame('easy', 5, { mode: 'md' }); OC.G.train = null; OC.G.card = null;
        const room = OC.G.rooms.find(x => !x.pid && /^[0-9]+$/.test(x.id) && x.st === 'clean'); const p = OC.pt(OC.trainPatient(c.k, 'room', { room: room.id })); out[r] = p ? Math.round(OC.vitalsOf(p).hr) : null; } OCUI.U.paused = true; return out; }""", reads)
    for r in reads:
        slug = re.sub(r'[^a-z0-9]+', '-', r.lower()).strip('-')[:60]
        # an overlay above the game, so nothing the game's frame loop needs is removed (the first run caught the crash card)
        pg.evaluate("""([r, hr]) => { let x = document.getElementById('revx'); if (!x) { x = document.createElement('div'); x.id = 'revx'; x.style.cssText = 'position:fixed;left:0;top:0;z-index:99999;background:#fff;padding:10px;width:1360px'; document.body.appendChild(x); }
          x.innerHTML = '<div style="font:16px serif;margin-bottom:6px"></div>' + OCUI.ecgSVG(r, 'review', hr || undefined); x.firstChild.textContent = r + (hr ? ' (drawn at the case heart rate, ' + hr + ')' : ''); const s = x.querySelector('svg'); s.style.width = '1340px'; s.style.height = 'auto'; }""", [r, hrs.get(r)])
        pg.wait_for_timeout(100); pg.locator('#revx').screenshot(path=os.path.join(out, slug + '.png')); names.append([r, slug + '.png'])
    json.dump(names, open(os.path.join(out, 'index.json'), 'w'), indent=1)
    b.close()
print(len(names), 'pictures')
