// v0.39.0: the owner's clinical decisions (Nov 30, 2026). No atropine in complete heart block (pacing only); a drowsy COPD patient on
// BiPAP goes to the ICU; the fingerstick glucose is required in an overdose and every stroke; an EMS stroke alert needs the CT angiogram;
// appendicitis needs antibiotics covering gut bacteria (pip-tazo, or ceftriaxone plus metronidazole); oseltamivir for flu at 65 or older.
const OC = require('../src/engine.js');
const assert = (c, m) => { if (!c) { console.error('FAIL:', m); process.exitCode = 1; } else console.log('ok -', m); };
OC.hooks.toast = () => {}; OC.hooks.sound = () => {};
const freeRoom = () => (OC.G.rooms.find(r => !r.pid && /^[0-9]+$/.test(r.id) && r.st === 'clean' && !r.closed && !r.iso) || {}).id;
function mine(k, o) {
  OC.newGame('easy', 2000 + k.length, { mode: 'md' }); OC.G.train = null; OC.G.card = null;
  const p = OC.pt(OC.trainPatient(k, 'room', Object.assign({ room: freeRoom() }, o || {}))); p.prov = OC.G.me; p.mine = true; p.ev = 'done'; OC.awaitOrders(p); return p;
}
const sign = (p, tests, treats) => { const h = OC.G.stats.md.harm || 0, w = OC.G.stats.md.wrongDrug || 0; OC.signOrders(p.id, tests, treats); return { miss: OC.missNow(p), harm: (OC.G.stats.md.harm || 0) - h, wrong: (OC.G.stats.md.wrongDrug || 0) - w }; };

// complete heart block
{ const p = mine('chb');
  assert(OC.contraOf(p).includes('atropine') && /below the AV node/.test(OC.contraWhy(p, 'atropine')), 'complete heart block: atropine is a harm, with the reason (a wide escape: the block is below the AV node)');
  const s = sign(p, ['ecg', 'bmp', 'trop'], ['atropine']);
  assert(s.harm === 1 && s.miss.some(x => /pac/i.test(x)), `atropine is counted as a harm and pacing is still missing (${s.miss})`);
  const q = mine('chb'); const t = sign(q, ['ecg', 'bmp', 'trop'], ['tcp']);
  assert(t.harm === 0 && !t.miss.some(x => /pac/i.test(x)), 'transcutaneous pacing fills it'); }

// COPD on BiPAP and drowsy: the ICU
{ const c = OC.CASES.find(x => x.k === 'copd'); assert(c.dispo === 'icu' && c.con === 'icu', 'a drowsy COPD patient on BiPAP is admitted to the ICU'); }

// the fingerstick glucose
for (const k of ['od', 'strokew', 'stroke', 'lvo']) { const p = mine(k); assert(OC.needOf(p).n.includes('gluc') && !OC.needOf(p).n.includes('bmp') && !OC.needOf(p).n.includes('tox'), `${k}: the fingerstick glucose is required (not a BMP or tox screen)`); }
{ const p = mine('stroke'); assert(OC.needOf(p).n.includes('cta'), 'an EMS stroke alert needs the CT angiogram'); }

// appendicitis antibiotics
{ let p = mine('appy'); let s = sign(p, ['cbc', 'bmp', 'ctap'], ['morph', 'piptazo']);
  assert(!s.miss.some(x => /antibiot/i.test(x)) && s.wrong === 0, 'appendicitis: pip-tazo alone covers it');
  p = mine('appy'); s = sign(p, ['cbc', 'bmp', 'ctap'], ['morph', 'ctx', 'metro']);
  assert(!s.miss.some(x => /antibiot/i.test(x)) && s.wrong === 0, 'ceftriaxone plus metronidazole covers it');
  p = mine('appy'); s = sign(p, ['cbc', 'bmp', 'ctap'], ['morph', 'ctx']);
  assert(s.miss.some(x => /antibiot/i.test(x)), `ceftriaxone alone misses the anaerobes (${s.miss})`);
  p = mine('appy'); s = sign(p, ['cbc', 'bmp', 'ctap'], ['morph']);
  assert(s.miss.some(x => /antibiot/i.test(x)), 'no antibiotic is a miss'); }

// oseltamivir at 65 or older
const FLU_T = p => OC.needOf(p).n.slice();
{ let p = mine('flu', { age: 70 }); let s = sign(p, FLU_T(p), ['apap']);
  assert(s.miss.length > 0, `flu at 70: acetaminophen alone leaves oseltamivir missing (${s.miss})`);
  p = mine('flu', { age: 70 }); s = sign(p, FLU_T(p), ['osel']);
  assert(s.miss.length === 0, 'flu at 70: oseltamivir covers it');
  p = mine('flu', { age: 30 }); s = sign(p, FLU_T(p), ['apap']);
  assert(s.miss.length === 0, 'flu at 30: acetaminophen is enough'); }
