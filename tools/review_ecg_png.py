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
    for r in reads:
        slug = re.sub(r'[^a-z0-9]+', '-', r.lower()).strip('-')[:60]
        pg.evaluate("(r) => { document.body.innerHTML = '<div id=x style=\"background:#fff;padding:10px;width:1360px\"><div style=\"font:16px serif;margin-bottom:6px\">' + r.replace(/</g,'&lt;') + '</div>' + OCUI.ecgSVG(r, 'review') + '</div>'; const s = document.querySelector('#x svg'); s.style.width = '1340px'; s.style.height = 'auto'; }", r)
        pg.wait_for_timeout(100); pg.locator('#x').screenshot(path=os.path.join(out, slug + '.png')); names.append([r, slug + '.png'])
    json.dump(names, open(os.path.join(out, 'index.json'), 'w'), indent=1)
    b.close()
print(len(names), 'pictures')
