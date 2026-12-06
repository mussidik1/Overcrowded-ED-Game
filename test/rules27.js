// v0.52.0 (roguelite step 4): depth (Story, Standard, Clinician) and the credentialing board (cards unlocked by rank).
const { OC, assert } = require('./_rules');
const game = (lvl, opts) => { OC.newGame(lvl, 5200, Object.assign({ solo: true }, opts)); OC.G.card = null; return OC.G; };
// depth
{ const a = game('med'); assert(a.depth === undefined && OC.depthOf() === 'standard', 'no depth: Standard, and the save has no depth key');
  const lim = OC.seenLim().slice();
  game('med', { depth: 'story' }); assert(OC.depthOf() === 'story' && OC.seenLim().join() === lim.map(n => Math.ceil(n / 2)).join(), `Story halves the directed-patient star cap (${lim} -> ${OC.seenLim()})`);
  game('med', { depth: 'clinician' }); assert(OC.depthOf() === 'clinician' && OC.seenLim().join() === lim.join(), 'Clinician keeps the cap');
  game('med', { depth: 'bogus' }); assert(OC.G.depth === undefined, 'an unknown depth is Standard');
  game('med', { depth: 'story', code: 'ABCDEF' }); assert(OC.G.depth === undefined, 'a class code shift is always Standard');
  OC.newGame('med', 5200, { depth: 'story' }); assert(OC.G.depth === undefined, 'only the one-mode game has depth');
  game('train', { depth: 'story' }); assert(OC.G.depth === undefined, 'Orientation has no depth');
  assert(OC.collapseAt('story') === 30 && OC.collapseAt('standard') === OC.COLLAPSE && OC.collapseAt() === OC.COLLAPSE, 'the week collapses under 30 in Story, 40 otherwise'); }
{ const cap = depth => { game('med', { depth }); OC.G.stats.mm = (OC.G.stats.mm || []).concat([{ sev: 80, msg: 'test' }]); OC.G.stats.md = Object.assign(OC.G.stats.md || {}, { seen: 40 }); return [OC.mustCap(), OC.overallStars()]; };
  const s = cap(undefined), c = cap('clinician'); assert(s[0] && c[0] && s[1] <= 2 && c[1] <= 1, `a must-not-miss harm caps Standard at 2 stars and Clinician at 1 (${s[1]}, ${c[1]})`); }
{ game('med', { depth: 'clinician' }); OC.G.pre = false; OC.G.t = OC.G.shift - 0.05; let n = 0; while (!OC.G.over && n++ < 200) { OC.G.card = null; OC.step(0.1); }
  const R = OC.G.report; assert(R && R.depth === 'clinician', 'the summary names the depth'); }
// the credentialing board
{ const all = Object.keys(OC.CARDS);
  assert(OC.cardPool(0).join() === OC.CARD_BASE.join() && OC.CARD_BASE.length === 4, `a new player draws from four cards (${OC.cardPool(0)})`);
  for (let r = 1; r <= 6; r++) assert(OC.cardPool(r).length === OC.cardPool(r - 1).length + (OC.CRED[r] ? 1 : 0), `rank ${r} unlocks ${OC.CRED[r] || 'nothing more'}`);
  assert(OC.cardPool(6).slice().sort().join() === all.slice().sort().join(), 'the top rank has every card');
  assert(OC.CRED.filter(Boolean).every(k => OC.CARDS[k]) && new Set(OC.CRED.filter(Boolean)).size === OC.CRED.filter(Boolean).length, 'each unlock is a real card, once');
  const p = OC.cardPool(0), d = OC.cardDraw(20261206, 1, [], p);
  assert(d.length === 3 && d.every(k => p.includes(k)) && d.join() === OC.cardDraw(20261206, 1, [], p).join(), `a draw comes from the pool, the same for the same pool (${d})`);
  assert(OC.cardDraw(20261206, 2, d.slice(0, 1), p).every(k => k !== d[0]), 'a held card is not offered again');
  assert(OC.cardDraw(20261206, 1, []).join() === OC.cardDraw(20261206, 1, [], null).join(), 'no pool: every card, as before');
  for (const k of all) { const K = OC.CARDS[k]; assert(K.up && K.cost && Object.keys(K.fx).length >= 2, `${K.name}: a sidegrade, with an upside and a cost`); } }
{ game('w8', { cards: ['scribe'] }); assert(OC.lv().consult[0] === Math.round(OC.LEVELS.w8.consult[0] * 1.25) && Math.abs(OC.lv().walk - OC.LEVELS.w8.walk * 1.1) < 1e-9, 'Scribe: radio calls less often, more walk-ins');
  game('w8', { cards: ['urgent'] }); assert(Math.abs(OC.lv().walk - OC.LEVELS.w8.walk * 0.8) < 1e-9 && OC.lv().callouts === OC.LEVELS.w8.callouts + 1, 'Urgent care next door: fewer walk-ins, one more call-out'); }
