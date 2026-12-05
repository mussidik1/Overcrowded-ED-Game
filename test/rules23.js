// v0.48.0: the score shape (the owner, Dec 5, 2026). The one-mode game is graded on five sides drawn as a pentagon: Patients, Clinical
// (orders, diagnoses and radio calls together), Flow, Staff, Legal. A full pentagon is 100; the score is the filled share of it.
const { OC, assert } = require('./_rules');
const P = (a, b, c, d, e) => ({ patients: a, clinical: b, flow: c, staff: d, legal: e });
assert(OC.SHAPE.join() === 'patients,clinical,flow,staff,legal', 'five sides, in order');
assert(OC.shapeScore(P(100, 100, 100, 100, 100)) === 100, 'a full pentagon is 100');
assert(OC.shapeScore(P(70, 70, 70, 70, 70)) === 70, 'equal sides score their value');
assert(OC.shapeScore(P(0, 0, 0, 0, 0)) === 0, 'an empty shape is 0');
const lop = OC.shapeScore(P(100, 100, 100, 100, 0));
assert(lop < 80 && lop >= 70, `one empty side costs more than a plain average (${lop} < 80)`);
assert(OC.shapeScore(P(90, null, 90, 90, 90)) === 90, 'a side with nothing to grade is left out');
assert(OC.shapeScore(P(150, -20, 50, 50, 50)) <= 100, 'sides are held to 0..100');
{ OC.newGame('rush', 4301, { solo: true }); let n = 0;
  while (!OC.G.over && n++ < 30000) { OC.botStep(); OC.mdPlay({ acc: 0.95 }); OC.step(0.1); }
  const R = OC.G.report, S = R.shape;
  assert(S && OC.SHAPE.every(k => k in S), 'the summary carries the five sides');
  assert(R.avg === OC.shapeScore(S), `the shift's score is the shape's (${R.avg})`);
  const o = R.own, c = [o.clinical, o.dx, o.radio].filter(x => x != null);
  assert(S.clinical === (c.length ? Math.round(c.reduce((a, b) => a + b, 0) / c.length) : null), 'Clinical is the mean of your orders, diagnoses and radio calls');
  assert(S.flow === R.sc.admin && S.patients === R.sc.patients && S.staff === R.sc.staff && S.legal === o.legal, 'the other sides are the department\'s and Legal'); }
