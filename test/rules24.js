// v0.49.0: the week (roguelite step 1b). Three short shifts played back to back (Monday 8 h, Wednesday 8 h busy, Friday the hell
// shift), then the 16-hour double on offer. A side of the score shape under 40% at the end of a shift ends the week.
const { OC, assert } = require('./_rules');
const L = OC.LEVELS;
assert(OC.WEEK.join() === 'w8,w8b,hell' && OC.WEEK_X === 'w16', 'the week: Monday, Wednesday, Friday, then the double');
assert(L.w8.shift === 480 && L.w8b.shift === 480 && L.hell.shift === 480 && L.w16.shift === 960, '8, 8, 8 and 16 hours');
assert(OC.WEEK.concat('w16').every(k => L[k].week && L[k].pace > 0), 'each runs a faster clock');
assert(L.w8b.walk > L.w8.walk && L.hell.walk > L.w8b.walk && L.hell.ems > L.w8b.ems, 'harder each shift');
assert(OC.HELL_SCEN.every(k => OC.SCENS[k]), 'the hell shift\'s disasters are real scenarios');
assert(OC.COLLAPSE === 40 && OC.WARN === 50, 'collapse at 40, warning at 50');
for (const [lv, lim] of [['w8', '8,6,4'], ['w8b', '7,5,4'], ['hell', '6,4,3'], ['w16', '14,11,8']]) {
  OC.newGame(lv, 4400, { solo: true }); assert(OC.G.level === lv && OC.G.shift === L[lv].shift && OC.seenLim().join() === lim, `${lv}: its own directed-patient cap (${lim})`); }
{ OC.newGame('w8', 4401, { solo: true }); OC.G.card = null; OC.G.lit = 70; OC.G.litPeak = 70;
  const w = OC.weakSides(OC.WARN); assert(w.length && w[0].k === 'legal' && w[0].v === 30, `a weak side is named, weakest first (${JSON.stringify(w[0])})`); }
for (const lv of ['w8', 'hell']) { OC.newGame(lv, 4402, { solo: true, scen: lv === 'hell' ? 'mci' : 'none' }); let n = 0;
  while (!OC.G.over && n++ < 60000) { OC.botStep(); OC.mdPlay({ acc: 0.9 }); OC.step(0.1); }
  const R = OC.G.report; assert(OC.G.over && R && R.endMin === 480 && R.shape, `${lv}: the shift ends at 15:00 with a shape (${R && R.avg})`); }
