// v0.55 round 16, design Mediums: the first shift (R5.16-11), a death the board could have prevented weighs on Legal (R5.16-12)
const { OC, assert } = require('./_rules');
// R5.16-11: the first shift is the Rush with nobody calling out and at most 3 patients held from the night
{ OC.newGame('rush', 1601, { solo: true, first: true });
  assert(OC.G.first === true && !OC.G.sched.some(e => e.k === 'callout'), 'the first shift: nobody calls out');
  OC.newGame('rush', 1601, { solo: true });
  assert(!OC.G.first && OC.G.sched.some(e => e.k === 'callout'), 'the regular Rush still has its call-out');
  OC.newGame('rush', 1601, { solo: true, first: true, code: 'ABC123' });
  assert(!OC.G.first, 'a class code never plays as a first shift'); }
// R5.16-12: in the one-mode game an arrest nobody runs is the player's: legal risk, roomed or not
for (const where of ['waiting', 'room']) {
  OC.newGame('easy', 1602, { solo: true }); OC.G.card = null;
  const r = OC.G.rooms.find(x => !x.pid && /^[0-9]+$/.test(x.id) && !x.iso);
  const p = OC.pt(OC.trainPatient('pe', where, where === 'room' ? { room: r.id } : {}));
  OC.toArrest(p, 'test arrest');
  for (let i = 0; i < 230 && p.arrest; i++) { OC.G.card = null; OC.step(0.1); }
  const log = (OC.G.stats.litLog || []).map(x => x.why).join(' | ');
  assert(!p.arrest && OC.G.litPeak >= (where === 'room' ? 15 : 10) && /died in cardiac arrest/.test(log), `an arrest nobody ran (${where}, no provider) adds legal risk in the one-mode game (${log})`);
}
// the attending-only game is unchanged: an unroomed death isn't the attending's
{ OC.newGame('easy', 1602, { mode: 'md' }); OC.G.card = null; const p = OC.pt(OC.trainPatient('pe', 'waiting', {})); OC.toArrest(p, 't');
  for (let i = 0; i < 230 && p.arrest; i++) { OC.G.card = null; OC.step(0.1); }
  assert(!(OC.G.litPeak > 0), 'in the attending-only game an unroomed death adds no legal risk'); }
// R6.16-06: a low temperature is flagged and shows in the vitals text
{ OC.newGame('easy', 5300, { mode: 'md' }); OC.G.train = null; OC.G.card = null; const r = OC.G.rooms.find(x => !x.pid && /^[0-9]+$/.test(x.id) && !x.iso);
  const p = OC.pt(OC.trainPatient('hypotherm', 'room', { room: r.id })), v = OC.vitalsOf(p);
  assert(v.flags.temp && /Temp \d/.test(v.text), `hypothermia: the temperature is flagged and in the vitals text (${v.text})`); }
// R3.16-07: prototype keys are never cards
{ OC.newGame('w8', 1603, { solo: true, cards: ['constructor', 'toString', 'pizza'] });
  assert(OC.G.cards.join() === 'pizza' && OC.cardDraw(1, 1, [], ['constructor', 'hasOwnProperty']).every(k => Object.prototype.hasOwnProperty.call(OC.CARDS, k)), 'prototype keys are never cards'); }
