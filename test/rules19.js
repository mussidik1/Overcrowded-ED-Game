// v0.37.0: round 15's Mediums. Clinical: suspected right-ventricle infarct gets no nitroglycerin; pericarditis takes aspirin in the
// anti-inflammatory slot and needs an echo. Design: the STEMI shapes and their mimic share complaints and arrive the same ways;
// a legal mistake weighs its share of a long list. Tech: overnight ECGs are signed by the night doctor; Repeat ECG on Arrival
// really repeats; nothing can be signed once it is scored or the patient has left.
const OC = require('../src/engine.js');
const assert = (c, m) => { if (!c) { console.error('FAIL:', m); process.exitCode = 1; } else console.log('ok -', m); };
OC.hooks.toast = () => {}; OC.hooks.sound = () => {};
const freeRoom = () => (OC.G.rooms.find(r => !r.pid && /^[0-9]+$/.test(r.id) && r.st === 'clean' && !r.closed && !r.iso) || {}).id;
const CAP = (k, o) => OC.pt(OC.trainPatient(k, 'room', Object.assign({ room: freeRoom() }, o || {})));
const fresh = (lv) => { OC.newGame(lv || 'easy', 7777, { mode: 'md' }); OC.G.train = null; OC.G.card = null; return OC.G; };
const play = (lv, sd, fn) => { OC.newGame(lv, sd, { mode: 'md' }); while (!OC.G.over) { OC.step(0.5); if (OC.G.card && OC.G.card.choices) OC.chooseCard(OC.G.card.choices[0].k); if (fn) fn(); } };

// R6.15-03: an inferior STEMI with full neck veins: no nitroglycerin at any pressure
{ fresh(); const p = CAP('stemiinf');
  assert(OC.vitalsOf(p).sbp >= 100 && OC.contraOf(p).includes('ntg'), `inferior STEMI at SBP ${Math.round(OC.vitalsOf(p).sbp)}: nitroglycerin is contraindicated (suspect the right ventricle)`);
  assert(/V4R/.test(OC.LESSON_CASE.stemiinf.pitfall), 'its lesson says to get right-sided leads (V4R)'); }

// R6.15-04: pericarditis
{ const c = OC.LESSON_CASE.pericard;
  assert(OC.RXREQ.pericard && OC.RXREQ.pericard.meds.some(g => g.includes('asa') && g.includes('ibu')), 'pericarditis: high-dose aspirin fills the anti-inflammatory slot, like ibuprofen');
  fresh(); const p = CAP('pericard');
  assert(OC.needOf(p).n.includes('echo'), 'pericarditis: an echo for fluid around the heart is required before home');
  assert(/colchicine/i.test(c.pearl) && /0\.5 mg/.test(c.pearl), 'the lesson gives the colchicine dose'); }

// R5.15-02 and 04: complaints and arrival don't name the STEMI shape; inferior is as common as anterior; the mimic is a real share
{ const cc = {}, how = {}, seen = {}; let alerts = 0, mimic = 0, inf = 0, ant = 0;
  for (const sd of [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]) { play(sd % 2 ? 'hard' : 'med', 8100 + sd);
    for (const p of Object.values(OC.G.pts)) { if (!['stemi', 'stemiinf', 'stemilat', 'pericard'].includes(p.ck) || p.tArrive < 0) continue;
      (cc[p.ck] = cc[p.ck] || new Set()).add(p.cc); seen[p.ck] = (seen[p.ck] || 0) + 1; (how[p.ck] = how[p.ck] || new Set()).add(p.unit ? 'ems' : 'walk');
      if (p.alert === 'stemi') { alerts++; if (p.ck === 'pericard') mimic++; } if (p.ck === 'stemiinf') inf++; if (p.ck === 'stemi') ant++; } }
  const shared = [...(cc.stemi || [])].filter(x => [...(cc.pericard || [])].includes(x) || [...(cc.stemiinf || [])].includes(x)).length;
  assert(shared >= 1 && Object.keys(cc).every(k => seen[k] < 3 || cc[k].size >= 2), `the complaint doesn't name the case: shapes and mimic share words (${Object.entries(cc).map(([k, s]) => k + ' ' + s.size).join(', ')})`);
  assert((how.stemiinf || new Set()).size === 2 || (how.pericard || new Set()).size === 2, 'an inferior STEMI or the mimic can walk in, not only come by ambulance');
  assert(inf >= ant * 0.6 && alerts && mimic / alerts >= 0.1, `inferior about as common as anterior (${inf} to ${ant}); the mimic is ${mimic} of ${alerts} STEMI alerts`); }

// R5.15-06: a legal mistake weighs its share of the list once it passes 30 patients
{ let G = fresh(); const before = G.lit || 0; OC.litAdd(10, 'test'); const small = (G.lit || 0) - before;
  G = fresh(); for (let i = 0; i < 60; i++) { const p = OC.trainPatient('uti', 'walk', {}); const q = typeof p === 'string' ? OC.pt(p) : p; q.mine = true; }
  const b2 = G.lit || 0; OC.litAdd(10, 'test'); const big = (G.lit || 0) - b2;
  assert(Math.abs(small - 10) < 0.01 && Math.abs(big - 5) < 0.6, `10 points of legal risk: ${small.toFixed(1)} on a short list, ${big.toFixed(1)} with about 60 patients on the list`); }

// R1.15-01: an ECG done before 07:00 is signed overnight, with a tracing; none is left with no record
{ let n = 0, orphan = 0;
  for (const sd of [1, 2, 3, 4, 5, 6]) { OC.newGame('med', 9100 + sd, { mode: 'md' });
    for (const p of OC.active()) { const w = p.work.ecg; if (w && w.st === 'done') { n++; if (!(p.ecgs || []).length || !p.ecgs[0].night || OC.ecgPending(p)) orphan++; } } }
  assert(n > 0 && orphan === 0, `every overnight ECG (${n}) carries the night doctor's signature, with nothing pending`); }

// R1.15-03: Repeat ECG on Arrival schedules its own ED ECG
{ fresh(); const id = OC.trainPatient('afib', 'ems', { unit: 'Medic 3' }); const p = typeof id === 'string' ? OC.pt(id) : id;
  p.ecgs = [{ src: 'ems', read: 'Irregularly irregular, no P waves, rate 152', hr: 152, t: OC.G.t, pick: null, tSign: null, done: false }];
  const r = OC.ecgSign(p.id, 'repeat');
  assert(r.ok && p.ecgRepeatDue > 0, 'Repeat on the ambulance ECG at the wall schedules a repeat');
  const room = OC.G.rooms.find(x => x.id === freeRoom()); OC.G.rooms.forEach(x => { if (x.pid === p.id) x.pid = null; }); p.loc = 'room'; p.room = room.id; room.pid = p.id; room.st = 'occ';
  for (let i = 0; i < 100; i++) OC.step(0.1);
  assert((p.ecgs || []).filter(e => e.src === 'ed').length === 1 && !!OC.ecgPending(p), 'eight minutes after rooming, the repeat ECG is there to sign'); }

// R3.15-02: nothing to sign once it is scored or the patient has left
{ fresh(); const p = CAP('cwp'); p.ecgs = [{ src: 'ed', read: 'Normal sinus rhythm', hr: 80, t: OC.G.t, pick: null, tSign: null, done: false }];
  OC.settleEcg(p); const signed = (OC.G.stats.md.ecgSigned || 0);
  assert(!OC.ecgPending(p) && !OC.ecgSign(p.id, 'no').ok && (OC.G.stats.md.ecgSigned || 0) === signed, 'a scored ECG can\'t be signed again');
  const q = CAP('cwp'); q.ecgs = [{ src: 'ed', read: 'Normal sinus rhythm', hr: 80, t: OC.G.t, pick: null, tSign: null, done: false }]; q.loc = 'gone';
  assert(!OC.ecgPending(q) && !OC.ecgSign(q.id, 'stemi').ok, 'nor one whose patient has left'); }

// R5.15-07: an unsigned ECG costs more than a late right one
{ const G = fresh(); const a = CAP('cwp'); a.ecgs = [{ src: 'ed', read: 'Normal sinus rhythm', hr: 80, t: G.t - 30, pick: 'no', tSign: G.t, done: false }];
  const c0 = G.care; OC.settleEcg(a); const late = G.care - c0;
  const b = CAP('cwp'); b.ecgs = [{ src: 'ed', read: 'Normal sinus rhythm', hr: 80, t: G.t - 30, pick: null, tSign: null, done: false }];
  const c1 = G.care; OC.settleEcg(b); const none = G.care - c1;
  assert(none < late && none <= -6, `unsigned (${none}) costs more than signed late (${late})`); }
