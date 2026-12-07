// v0.53.0: EM Model batch 1 of the remaining systems. Ten must-not-miss cases with lessons; three procedures; two new body systems.
const { OC, assert } = require('./_rules');
const NEW = ['tension', 'edh', 'storm', 'adrenal', 'heat', 'hypotherm', 'angio', 'eclampsia', 'bbod', 'sickle'];
for (const k of NEW) { const c = OC.CASES.find(x => x.k === k); assert(c && OC.LESSON_CASE[k] && OC.EXAM[k] && OC.DDX[k].length === 3 && OC.MUST.has(k), `${k}: a must-not-miss case with an exam, three wrong choices and a lesson`); }
const proc = OC.ORDER_MENUS.find(m => m[0] === 'proc')[2];
assert(['needle', 'cool', 'warm'].every(k => proc.includes(k) && OC.PROC[k] && OC.TREAT[OC.PROC[k].tx]), 'needle decompression, rapid cooling and active rewarming are on the Procedures menu');
assert(OC.HARM.needle && !OC.HARM.cool && !OC.HARM.warm, 'an unneeded needle in the chest is a harm; cooling and warming are not');
// the exam decides two of them: no test is required
for (const k of ['tension', 'angio']) assert(OC.NEED[k].n.length === 0 && OC.CASES.find(c => c.k === k).wk.length === 0, `${k}: the exam decides; no test is required`);
// the vitals: hypothermia reads below 95 now; heat stroke near the top of the scale
const vit = k => { OC.newGame('easy', 5300, { mode: 'md' }); OC.G.train = null; OC.G.card = null; const r = OC.G.rooms.find(x => !x.pid && /^[0-9]+$/.test(x.id) && !x.iso); const p = OC.pt(OC.trainPatient(k, 'room', { room: r.id })); return OC.vitalsOf(p); };
{ const v = vit('hypotherm'); assert(v.temp < 90 && v.temp > 80 && v.hr < 50, `hypothermia arrives cold and slow (${v.temp}°F, HR ${v.hr})`); }
{ const v = vit('heat'); assert(v.temp > 104, `heat stroke arrives hot (${v.temp}°F)`); }
{ const v = vit('tension'); assert(v.sbp < 95 && v.spo2 < 90, `a tension pneumothorax arrives in shock and hypoxic (${v.sbp}, ${v.spo2}%)`); }
// the reasons a harm shows never name the diagnosis
for (const k of NEW) for (const d of OC.CONTRA[k] || []) { const why = OC.contraWhy({ ck: k }, d), dx = OC.CASES.find(c => c.k === k).dx.toLowerCase();
  assert(why && !why.toLowerCase().includes(dx) && !/thyroid storm|heat stroke|hypothermia|beta-blocker/i.test(why), `${k}: the reason for ${d} doesn't name the diagnosis ("${why}")`); }
// clinical points the owner will review
assert(OC.CONTRA.storm.includes('asa') && OC.RXREQ.storm.meds.length === 3, 'thyroid storm: a beta blocker, a thionamide and a steroid; aspirin is a harm');
assert(OC.RXREQ.eclampsia.meds[0].join() === 'mag' && OC.RXOK.eclampsia.bp.includes('hydral'), 'eclampsia: magnesium is required; hydralazine or labetalol for the pressure');
assert(OC.RXREQ.bbod.meds[0].join() === 'glucagon' && OC.RXREQ.bbod.meds[1].join() === 'd50' && OC.CONTRA.bbod.includes('metop'), 'beta-blocker overdose: glucagon and dextrose for the low sugar (R6.16-04); more beta blocker is a harm');
assert(OC.RXREQ.adrenal.meds[0].join() === 'hydrocort' && OC.RXREQ.adrenal.meds[1].join() === 'd50' && OC.ALSO.adrenal.includes('dexa'), 'adrenal crisis: hydrocortisone and dextrose for the low sugar (R6.16-04); dexamethasone is a fine add-on, not the first choice');
assert(OC.RXREQ.sickle.abx.length === 2 && OC.CASES.find(c => c.k === 'sickle').tr.includes('blood'), 'acute chest syndrome: ceftriaxone plus azithromycin, and a transfusion');
assert(OC.HCG_CASES.has('storm'), 'thyroid storm in a woman of childbearing age needs a pregnancy test');

// v0.54 (R6.3-11): every harm in every case has its own reason, never the generic one
{ const gen = OC.contraWhy({ ck: 'none' }, 'asa'), miss = [];
  for (const k in OC.CONTRA) for (const d of OC.CONTRA[k]) for (const x of d === '@bleed' ? ['heparin', 'asa'] : [d]) if (OC.contraWhy({ ck: k }, x) === gen) miss.push(k + ':' + x);
  assert(miss.length === 0, `every harm has its own reason (generic: ${miss.join(' ') || 'none'})`); }
assert(!/pericard/i.test(OC.contraWhy({ ck: 'pericard' }, 'heparin')) && !/epidural|hematoma/i.test(OC.contraWhy({ ck: 'edh' }, 'tnk')), 'the new reasons don\'t name the diagnosis');

// v0.55 (R6.16-01): intubation in a threatened airway is never an unneeded harm; the epidural hematoma needs it
assert(OC.CASES.find(c => c.k === 'edh').tr.includes('intub'), 'epidural hematoma, too drowsy to protect the airway: intubation is required');
for (const k of ['angio', 'status', 'anaph', 'heat', 'eclampsia']) assert(OC.AIRWAY_CASES.has(k) && OC.airwayOk({ ck: k, id: 1 }, 'intub'), `${k}: intubation is a fair call, never "no sign it's needed"`);
for (const k of ['angio', 'edh']) { OC.newGame('easy', 5501, { mode: 'md' }); OC.G.train = null; OC.G.card = null; const r = OC.G.rooms.find(x => !x.pid && /^[0-9]+$/.test(x.id) && !x.iso);
  const p = OC.pt(OC.trainPatient(k, 'room', { room: r.id })); p.mine = true; p.ev = 'done'; p.tr = p.tr || [];
  assert(!OC.airwayOk({ ck: 'uti', id: 1, crash: false }, 'intub') && OC.airwayOk(p, 'intub'), `${k}: the airway rule sees the case (and not a UTI)`); }

// v0.55: R6.16-02 angioedema requires no drug (the airway is the treatment); R6.16-03 steroid withdrawal spares the potassium; R6.16-05 cooling and warming by direction
assert(OC.CASES.find(c => c.k === 'angio').tr.length === 0 && !OC.RXOK.angio && OC.ALSO.angio.includes('icatibant'), 'angioedema: no drug is required; icatibant is a fair add-on');
assert(/K 4\.4/.test(OC.RES.adrenal.bmp), 'adrenal crisis after stopping prednisone: a normal potassium');
assert(OC.TR_BAD.hypotherm.cool && OC.TR_BAD.heat.warm && OC.TR_OK.storm.includes('cool'), 'cooling a cold patient and warming a hot one are harms; cooling a thyroid storm is fine');
for (const [k, why] of [['hypotherm', OC.TR_BAD.hypotherm.cool], ['heat', OC.TR_BAD.heat.warm]]) assert(!/hypotherm|heat stroke/i.test(why), `${k}: the reason doesn't name the diagnosis`);
{ const { freeRoom } = require('./_rules');
  const mine = k => { OC.newGame('easy', 5600 + k.length, { mode: 'md' }); OC.G.train = null; OC.G.card = null;
    const p = OC.pt(OC.trainPatient(k, 'room', { room: freeRoom() })); p.prov = OC.G.me; p.mine = true; p.ev = 'done'; OC.awaitOrders(p); return p; };
  const sign = (p, tr) => { const h = OC.G.stats.md.harm || 0, u = OC.G.stats.md.unneeded || 0; OC.signOrders(p.id, [], tr); return { harm: (OC.G.stats.md.harm || 0) - h, unneeded: (OC.G.stats.md.unneeded || 0) - u, unsafe: (p.ordLog || {}).unsafe || [] }; };
  for (const k of ['edh', 'angio', 'status']) { const r = sign(mine(k), ['intub']); assert(r.harm === 0 && r.unneeded === 0, `${k}: intubation at signing is neither a harm nor "no sign it's needed" (${JSON.stringify(r)})`); }
  { const r = sign(mine('uti'), ['intub']); assert(r.unneeded === 1, 'a stable UTI: intubation is still an unneeded harm'); }
  { const r = sign(mine('hypotherm'), ['cool']); assert(r.harm === 1, 'cooling a cold patient is a harm at signing'); }
  { const r = sign(mine('heat'), ['warm']); assert(r.harm === 1, 'warming a hot patient is a harm at signing'); }
  { const r = sign(mine('storm'), ['cool']); assert(r.harm === 0 && r.unneeded === 0, 'cooling a thyroid storm is a fair add-on'); } }
