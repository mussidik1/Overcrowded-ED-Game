// v0.50.0: the week's cards (roguelite step 2). Between shifts the player picks one of three; it holds for the rest of the week.
// Each card changes a rule and costs something; none gives a clinical answer.
const { OC, assert } = require('./_rules');
const C = OC.CARDS, keys = Object.keys(C);
assert(keys.length >= 6 && keys.every(k => C[k].name && C[k].up && C[k].cost && C[k].fx), `every card has a name, an upside, a cost and its rules (${keys.length})`);
const d1 = OC.cardDraw(20261205, 1, []), d2 = OC.cardDraw(20261205, 1, []);
assert(d1.length === 3 && new Set(d1).size === 3 && d1.join() === d2.join(), `three different cards, the same for everyone on the week (${d1})`);
assert(OC.cardDraw(20261205, 2, []).join() !== d1.join() || OC.cardDraw(20261206, 1, []).join() !== d1.join(), 'another night or another week draws differently');
assert(!OC.cardDraw(20261205, 2, d1).some(k => d1.includes(k)), 'a card you hold is not offered again');
const game = (cards, lv) => { OC.newGame(lv || 'w8b', 4500, { solo: true, cards }); OC.G.card = null; return OC.G; };
{ const a = game([]), base = a.staff.length, L0 = OC.lv();
  assert(L0 === OC.LEVELS.w8b, 'no cards: the plain level');
  const b = game(['travel']); assert(b.staff.some(s => s.id === 'rnQ' && s.role === 'rn' && s.tag === 'agency') && b.staff.length === base + 1, 'Travel nurse: Quinn joins');
  const c = game(['pizza']); assert(!c.staff.some(s => s.id === 'pct4') && c.staff.length === base - 1, 'Pizza: one tech is cut');
  const d = game(['locum']); assert(d.staff.some(s => s.id === 'md4' && s.role === 'md') && OC.lv().callouts === OC.LEVELS.w8b.callouts + 1, 'Locum: one more doctor, one more call-out');
  game(['hosp']); assert(Math.abs(OC.lv().board - OC.LEVELS.w8b.board * 0.75) < 1e-9 && OC.lv().boarders === OC.LEVELS.w8b.boarders + 2, 'Hospitalist push: beds free faster, two more boarders');
  game(['quiet']); assert(Math.abs(OC.lv().ems - OC.LEVELS.w8b.ems * 0.75) < 1e-9 && Math.abs(OC.lv().walk - OC.LEVELS.w8b.walk * 1.2) < 1e-9, 'Quiet radio: fewer ambulances, more walk-ins');
  game(['quiet', 'hosp']); assert(Math.abs(OC.lv().ems - OC.LEVELS.w8b.ems * 0.75) < 1e-9 && OC.lv().boarders === OC.LEVELS.w8b.boarders + 2, 'cards stack');
  assert(OC.LEVELS.w8b.ems === 2.9 && OC.LEVELS.w8b.boarders === 4, 'and never change the level itself'); }
{ const m = (cards) => { OC.newGame('w8', 4501, { solo: true, cards }); return OC.G.staff.reduce((n, s) => n + s.morale, 0) / OC.G.staff.length; };
  const m0 = m([]), m1 = m(['pizza']), m2 = m(['huddle']); assert(m1 > m0 + 8 && m2 < m0 - 5, `morale cards move the start (${m0.toFixed(1)} -> ${m1.toFixed(1)}, ${m2.toFixed(1)})`); }
{ const hit = cards => { OC.newGame('w8', 4502, { solo: true, cards }); OC.G.card = null; OC.step(1); const b = OC.G.lit || 0; OC.litAdd(20, 'test'); return (OC.G.lit || 0) - b; };
  const a = hit([]), b = hit(['risk']); assert(Math.abs(b - a * 0.75) < 0.01 && a > 0, `Risk manager: a legal hit counts a quarter less (${a} -> ${b})`); }
{ OC.newGame('w8', 4503, { solo: true, cards: ['travel', 'bogus'] }); assert(OC.G.cards.join() === 'travel', 'an unknown card is dropped');
  const s = JSON.parse(JSON.stringify(OC.G)); assert(Array.isArray(s.cards) && s.cards[0] === 'travel', 'the cards are kept in the save'); }
{ OC.newGame('med', 4504, { solo: true }); assert(OC.G.cards.length === 0 && OC.lv() === OC.LEVELS.med, 'a regular shift has no cards'); }
