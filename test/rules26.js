// v0.51.0: insurance in the week (roguelite step 3). A payer for every patient, hidden until the screening exam (EMTALA); social work
// for a safe discharge; a sixth side, Payer, scoring the patients' financial harm avoided (never revenue), capped at Clinical + 15;
// an equity audit; and the EMTALA card.
const { OC, assert, freeRoom } = require('./_rules');
const run = (min, fn) => { for (let i = 0; i < min * 10; i++) { if (fn && fn()) return true; if (OC.G.card && OC.G.card.eid !== 'emtala') OC.chooseCard(OC.G.card.choices[0].k); OC.step(0.1); } return false; };
{ OC.newGame('med', 4600, { solo: true }); assert(!OC.payOn() && !OC.active().some(p => p.pay) && !('payer' in OC.shapeParts()), 'a regular shift has no insurance and five sides'); }
{ OC.newGame('w8', 4601, { solo: true }); OC.G.card = null;
  const A = OC.active(); assert(OC.payOn() && A.length && A.every(p => OC.PAYERS[p.pay]), `a week shift: every patient has a payer (${A.length})`);
  assert(OC.shapeKeys(OC.shapeParts()).length === 6 && OC.shapeParts().payer === 100, 'six sides; Payer starts at 100');
  const p = A[0]; const k = p.pay; OC.newGame('w8', 4601, { solo: true }); assert(OC.pt(p.id) && OC.pt(p.id).pay === k, 'the payer comes from the patient, the same on a replay');
  const old = OC.active().filter(x => x.age >= 65), mcr = old.filter(x => x.pay === 'mcr').length; assert(!old.length || mcr / old.length > 0.5, `most patients 65 or older have Medicare (${mcr}/${old.length})`); }
{ OC.newGame('w8', 4602, { solo: true }); OC.G.card = null; run(130);
  const p = OC.pt(OC.trainPatient('appy', 'room', { room: freeRoom() })); p.pay = 'self'; p.ev = 'need'; p.overnight = false;
  assert(!OC.payKnown(p) && !OC.socialWork(p.id).ok && /screening exam/.test(OC.socialWork(p.id).why), 'before the screening exam: insurance hidden, no social work');
  p.ev = 'done'; assert(OC.payKnown(p), 'after the exam: insurance shows');
  const r = OC.socialWork(p.id); assert(r.ok && p.sw === 'run', 'social work takes them');
  const q = OC.pt(OC.trainPatient('cell', 'room', { room: freeRoom() })); q.pay = 'mcd'; q.ev = 'done';
  assert(!OC.socialWork(q.id).ok, 'one patient at a time'); run(25); assert(p.sw === 'done' && !OC.G.sw.busy, 'done after 20 minutes');
  OC.leave(p, 'dc'); assert(OC.G.stats.pay.harm === 0 && OC.G.stats.pay.safe === 1, 'sent home with social work: safe');
  OC.leave(q, 'dc'); assert(OC.G.stats.pay.harm === 1 && q.payGap, 'Medicaid sent home without social work: a harm');
  const c = OC.pt(OC.trainPatient('cell', 'room', { room: freeRoom() })); c.pay = 'com'; c.ev = 'done'; OC.leave(c, 'dc'); assert(OC.G.stats.pay.harm === 1, 'commercial insurance needs no social work');
  assert(OC.payScore() <= 90, `the Payer side drops (${OC.payScore()})`); }
{ OC.newGame('w8', 4604, { solo: true }); OC.G.card = null; let n = 0;
  while (!(OC.G.card && OC.G.card.eid === 'emtala') && n++ < 6000) { OC.step(0.1); if (OC.G.card && OC.G.card.eid !== 'emtala') OC.chooseCard(OC.G.card.choices[0].k); }
  const C = OC.G.card; assert(C && C.eid === 'emtala', 'the EMTALA card comes once in a week shift');
  if (C) { const pid = C.ctx.pid; assert(OC.pt(pid).ev !== 'done' && C.choices.length === 3, 'it asks about a patient not yet examined, with three answers');
    assert(OC.pt(pid).pay === 'self', 'the patient the card calls uninsured is uninsured (R1.16-04)');
    const lit = OC.G.lit || 0; OC.chooseCard('send'); assert(OC.G.stats.pay.emtala === 1 && (OC.G.lit || 0) > lit && OC.pt(pid).loc === 'gone', 'Send them away: an EMTALA violation, legal risk, and the patient is gone');
    assert(OC.payScore() <= 60, `and the Payer side falls hard (${OC.payScore()})`); } }
{ OC.newGame('w8', 4605, { solo: true }); let n = 0;
  while (!OC.G.over && n++ < 60000) { OC.botStep(); OC.mdPlay({ acc: 0.9 }); OC.step(0.1); }
  const R = OC.G.report; assert(R.pay && R.shape && 'payer' in R.shape && R.shape.payer === R.pay.score, `the summary has the Payer side and its reasons (${R.pay.score})`);
  assert(R.avg === OC.shapeScore(R.shape), 'the score is the six-sided shape');
  assert(R.shape.clinical == null || R.pay.score <= R.shape.clinical + 15, `Payer can't sit more than 15 above Clinical (${R.pay.score} vs ${R.shape.clinical})`); }
// v0.55 (R5.16-02): the Payer side is a share of the at-risk discharges, not a count; social work out of hours isn't counted;
// a patient still held at the end counts in the equity audit
{ OC.newGame('w8', 4610, { solo: true }); OC.G.card = null; run(130);
  const P = OC.G.stats.pay, mk = pay => { const p = OC.pt(OC.trainPatient('cell', 'room', { room: freeRoom() })); p.pay = pay; p.ev = 'done'; return p; };
  OC.leave(mk('self'), 'dc'); const one = OC.payScore();
  for (let i = 0; i < 3; i++) { const p = mk('mcd'); p.sw = 'done'; OC.leave(p, 'dc'); }
  assert(P.harm === 1 && P.safe === 3 && OC.payScore() > one, `one unsafe discharge out of four costs less than one out of one (${one} then ${OC.payScore()})`);
  OC.G.t = 1000; OC.leave(mk('self'), 'dc'); assert(P.harm === 1 && P.closed === 1, 'after 17:00, with social work gone home, a discharge is counted neither way'); }
{ OC.newGame('w8', 4611, { solo: true }); OC.G.card = null; run(130);
  const mk = (pay, ex) => { const p = OC.pt(OC.trainPatient('cell', 'room', { room: freeRoom() })); p.pay = pay; p.ev = 'done'; p.tExam = OC.G.t - ex; return p; };
  for (let i = 0; i < 3; i++) OC.leave(mk('com', 20), 'dc');
  mk('self', 300); mk('mcd', 300); mk('self', 300); OC.G.over = true;
  const a = OC.payAudit(); assert(a && a.n[0] === 3 && a.risk - a.rest > 45, `patients held to the end still count in the audit (${JSON.stringify(a)})`); }
