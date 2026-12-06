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
assert(OC.RXOK.bbod.meds.includes('glucagon') && OC.CONTRA.bbod.includes('metop'), 'beta-blocker overdose: glucagon; more beta blocker is a harm');
assert(OC.RXOK.adrenal.meds.join() === 'hydrocort' && OC.ALSO.adrenal.includes('dexa'), 'adrenal crisis: hydrocortisone; dexamethasone is a fine add-on, not the first choice');
assert(OC.RXREQ.sickle.abx.length === 2 && OC.CASES.find(c => c.k === 'sickle').tr.includes('blood'), 'acute chest syndrome: ceftriaxone plus azithromycin, and a transfusion');
assert(OC.HCG_CASES.has('storm'), 'thyroid storm in a woman of childbearing age needs a pregnancy test');

// v0.54 (R6.3-11): every harm in every case has its own reason, never the generic one
{ const gen = OC.contraWhy({ ck: 'none' }, 'asa'), miss = [];
  for (const k in OC.CONTRA) for (const d of OC.CONTRA[k]) for (const x of d === '@bleed' ? ['heparin', 'asa'] : [d]) if (OC.contraWhy({ ck: k }, x) === gen) miss.push(k + ':' + x);
  assert(miss.length === 0, `every harm has its own reason (generic: ${miss.join(' ') || 'none'})`); }
assert(!/pericard/i.test(OC.contraWhy({ ck: 'pericard' }, 'heparin')) && !/epidural|hematoma/i.test(OC.contraWhy({ ck: 'edh' }, 'tnk')), 'the new reasons don\'t name the diagnosis');
