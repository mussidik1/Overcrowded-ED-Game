// v0.36.0: the framework finished before more cases are added. Known issues F-138 and the open Mediums of rounds 13 and 14:
// every part of a risk score is listed; the attending's stars come from the averaged score; a wrong diagnosis is graded in Diagnoses,
// not in Clinical as well; Legal reads the shift's peak risk; each diagnosis and ECG to review carries one line of why; and the drawn
// ECGs measure the way their readings say (round 14, R6).
const OC = require('../src/engine.js');
const assert = (c, m) => { if (!c) { console.error('FAIL:', m); process.exitCode = 1; } else console.log('ok -', m); };
OC.hooks.toast = () => {}; OC.hooks.sound = () => {};
const freeRoom = () => (OC.G.rooms.find(r => !r.pid && /^[0-9]+$/.test(r.id) && r.st === 'clean' && !r.closed && !r.iso) || {}).id;
const CAP = (k, o) => OC.pt(OC.trainPatient(k, 'room', Object.assign({ room: freeRoom() }, o || {})));
let G;

// ---- F-138 (R6.13-10): the risk cards list every part, the ones that score 0 too
{ const PARTS = { 'HEART score': 5, 'Canadian Syncope Risk Score': 8, 'CURB-65': 5, 'ABCD2 score': 5 }, seen = {}; let bad = 0, zeros = 0, n = 0;
  for (let i = 0; i < 120; i++) {
    OC.newGame('easy', 7100 + i, { mode: 'md' }); OC.G.train = null; OC.G.card = null;
    const p = CAP(['pnalow', 'cwp', 'cpmod', 'tia', 'syncope', 'synchigh'][i % 6]), g = p.gray; if (!g) { bad++; continue; } n++;
    seen[g.tool] = true;
    const pts = g.parts.map(x => (/\((-?\d+)\)$/.exec(x) || [])[1]);
    if (g.parts.length !== PARTS[g.tool] || pts.some(x => x == null) || pts.reduce((a, x) => a + +x, 0) !== g.score) bad++;
    zeros += pts.filter(x => x === '0').length;
  }
  assert(!bad && Object.keys(seen).length === 4 && zeros > n, `every risk score lists all of its parts, zeros included, and they add up to the score (HEART 5, CSRS 8, CURB-65 5, ABCD2 5; ${n} patients, ${zeros} zero-point parts shown)`);
  OC.newGame('easy', 7300, { mode: 'md' }); OC.G.train = null; OC.G.card = null;
  const y = CAP('cwp', { age: 30 });
  assert(y.gray.parts.length === 5 && y.gray.parts.some(x => /^age under 45 \(0\)$/.test(x)) && y.gray.parts.some(x => /^ECG normal \(0\)$/.test(x)) && y.gray.parts.some(x => /^troponin normal \(0\)$/.test(x)), `a 30-year-old with low-risk chest pain sees all five HEART parts (${y.gray.parts.join('; ')})`); }

// ---- R5.13-06: the attending's stars are read off the averaged score
{ let bad = 0, n = 0; OC.newGame('med', 71, { mode: 'md' }); G = OC.G; G.train = null;
  for (let i = 0; i < 400; i++) {
    const r = k => ((i * 7919 + k * 104729) % 101);
    G.stats.md.seen = 40; G.stats.md.dxRight = r(1); G.stats.md.dxWrong = r(2); G.stats.boxC.right = r(3); G.stats.boxC.wrong = r(4); G.stats.boxC.miss = 0; G.lit = r(5) * 0.7; G.litPeak = 0;
    G.sc = { clinical: { g: r(6) * 3, b: r(7) * 2 }, admin: { g: 0, b: 0 } };
    const m = OC.mdScores(), avg = OC.avgScore(); n++;
    if (avg !== Math.round((m.clinical + m.dx + m.radio + m.legal) / 4) || OC.overallStars() !== OC.scoreStars(avg)) bad++;
  }
  assert(!bad, `with enough patients seen, the attending's stars are the stars of the averaged score: a higher score never shows fewer stars (${n} mixes of the four parts)`);
  G.stats.md.seen = 20; G.stats.md.dxRight = 30; G.stats.md.dxWrong = 0; G.stats.boxC.right = 9; G.stats.boxC.wrong = 0; G.lit = 0; G.litPeak = 0; G.sc = { clinical: { g: 300, b: 0 }, admin: { g: 0, b: 0 } };
  assert(OC.scoreStars(OC.avgScore()) === 3 && OC.overallStars() === 1, 'the owner\'s cap by patients seen still holds: a perfect score with 20 patients seen is one star');
  OC.newGame('med', 72, {}); const s = OC.scores();
  assert(OC.overallStars() === Math.round([s.patients, s.clinical, s.admin, s.staff].reduce((a, v) => a + OC.scoreStars(v == null ? 100 : v), 0) / 4), 'the charge nurse\'s stars are still the mean of the four department scores\' stars'); }

// ---- R5.13-08: one mistake, one part. The call is graded in Diagnoses; Clinical keeps orders, ECGs and the disposition
OC.newGame('med', 73, { mode: 'md' }); G = OC.G; G.train = null; G.card = null;
{ const p = CAP('appy'); p.prov = G.me; p.mine = true; p.ev = 'done'; G.stats.md.seen = 1; OC.awaitOrders(p); p.dxq = ['Appendicitis', 'Gastroenteritis'];
  const c0 = OC.mdScores().clinical, care0 = G.care, lit0 = G.lit || 0;
  OC.dxPick(p.id, 'Gastroenteritis'); OC.settleDx(p);
  const m = OC.mdScores();
  assert(m.clinical === c0 && m.dx === 0 && G.care === care0 - 20 && G.ledger.dx === -20 && !G.ledger.md, `a missed must-not-miss diagnosis lands in Diagnoses (${m.dx}%) and the points ledger (-20 under Diagnoses), not in Clinical as well (${c0}% before, ${m.clinical}% after)`);
  assert((G.lit || 0) - lit0 === 5, 'and it still adds its legal risk (5): the firing rule is unchanged');
  const q = CAP('uti'); q.prov = G.me; q.mine = true; q.ev = 'done'; OC.awaitOrders(q); q.dxq = ['Urinary tract infection', 'Kidney stone'];
  const c1 = OC.mdScores().clinical; OC.dxPick(q.id, 'Urinary tract infection'); OC.settleDx(q);
  assert(OC.mdScores().clinical === c1 && OC.mdScores().dx === 50 && G.ledger.dx === -12, 'a right call counts in Diagnoses too, and does not pad Clinical'); }

// ---- R5.13-08: Legal is graded on the shift's peak risk; the live risk still falls with clean time and still fires at 75
OC.newGame('easy', 74, { mode: 'md' }); G = OC.G; G.train = null; G.card = null;
{ OC.litAdd(30, 'test');
  assert(G.lit === 30 && G.litPeak === 30 && OC.mdScores().legal === 70, 'legal risk of 30 reads Legal 70');
  let n = 0; while (G.lit > 22 && n++ < 6000) { OC.step(0.1); if (G.card && G.card.choices) OC.chooseCard(G.card.choices[0].k); if (G.over) break; }
  assert(G.lit <= 22 && G.litPeak >= 30 && OC.mdScores().legal <= 70, `clean time lowers the live risk (${Math.round(G.lit)}%) but not the grade: Legal still reads the peak (${OC.mdScores().legal}%)`);
  assert(OC.litPeak() === Math.max(G.lit, G.litPeak), 'the peak is the higher of the live risk and the highest it reached (an old save has only the live number)');
  const save = JSON.parse(JSON.stringify(G)); assert(save.litPeak === G.litPeak, 'the peak is saved with the shift (plain JSON)');
  G.lit = 74; OC.litAdd(2, 'test'); OC.step(0.1);
  assert(G.over && G.fail === 'fired' && G.report.litPeak >= 75 && G.report.own.legal <= 25, 'legal risk of 75 still ends the shift, and the report carries the peak'); }
{ const e = OC.G; delete e.litPeak; e.lit = 12; assert(OC.litPeak() === 12, 'a save from before v0.36 (no peak stored) grades on the live number'); }

// ---- R5.13-10: each diagnosis to review carries the finding that makes it, and the diagnosis in plain words
{ const quiz = OC.CASES.filter(c => !c.gray && !OC.NODX.has(c.k)), missing = quiz.filter(c => { const w = OC.dxWhy(c.k); return !w.key || !w.find; });
  assert(quiz.length >= 60 && !missing.length, `every case with a diagnosis to call has a key finding for the review (${quiz.length} cases${missing.length ? '; missing: ' + missing.map(c => c.k).join(', ') : ''})`);
  const noPlain = quiz.filter(c => !OC.dxWhy(c.k).plain).map(c => c.k);
  assert(noPlain.length <= 3, `and nearly all have the diagnosis in plain words (without: ${noPlain.join(', ') || 'none'})`);
  const w = OC.dxWhy('chole'), s = OC.dxWhy('stroke'), n = OC.dxWhy('nstemi'), t = OC.dxWhy('stemiinf');
  assert(w.key === 'Ultrasound' && /Gallstones/.test(w.find) && /gallbladder/.test(w.plain), `cholecystitis: the ultrasound makes it (${w.key}: ${w.find}. ${w.plain})`);
  assert(s.key === 'Exam' && /droop/.test(s.find), 'a stroke is called on the exam (its CT shows only that there is no bleed)');
  assert(n.key === 'Labs' && /Troponin/.test(n.find) && t.key === 'ECG' && /ST elevation II, III, aVF/.test(t.find), 'an NSTEMI is made by the troponin, an inferior STEMI by its ECG');
  OC.newGame('med', 75, { mode: 'md' }); G = OC.G; G.train = null; G.card = null;
  const p = CAP('chole'); p.prov = G.me; p.mine = true; p.ev = 'done'; OC.awaitOrders(p); p.dxq = ['Cholecystitis', 'Inferior STEMI'];
  OC.dxPick(p.id, 'Inferior STEMI'); OC.settleDx(p);
  const d = G.stats.md.dxLog[0];
  assert(d && d.said === 'Inferior STEMI' && d.dx === 'Cholecystitis' && d.key === 'Ultrasound' && /Gallstones/.test(d.find) && /gallbladder/.test(d.plain), 'a missed diagnosis is logged with its key finding and plain words, for the summary'); }

// ---- R5.14-07: each ECG to review carries one line of why
{ const reads = new Set(['Normal sinus rhythm, rate 80']); for (const c of OC.CASES) if (c.find && c.find.ecg) reads.add(c.find.ecg);
  assert([...reads].every(r => OC.ecgWhy(r).length > 20), `every ECG reading in the game has a reason line (${reads.size} readings)`);
  const st = OC.CASES.filter(c => c.find && c.find.ecg && /STEMI\. Cath lab\.$/.test(OC.ecgWhy(c.find.ecg))).map(c => c.k).sort();
  assert(st.join() === ['stemi', 'stemiinf', 'stemilat'].join() && OC.CASES.filter(c => c.find && c.find.ecg && !OC.ecgStemi({ ck: c.k })).every(c => /No ST elevation|[Nn]ot a STEMI/.test(OC.ecgWhy(c.find.ecg))), 'the three STEMI readings say STEMI and cath lab; every other reading says why it is not one');
  OC.newGame('med', 76, { mode: 'md' }); G = OC.G; G.train = null; G.card = null;
  const p = CAP('pericard'); p.ecgs = [{ src: 'ed', read: p.find.ecg, hr: 96, t: G.t, pick: null, tSign: null, done: false }]; OC.ecgSign(p.id, 'stemi'); OC.settleEcg(p);
  const e = (G.stats.md.ecgLog || [])[0];
  assert(e && e.pick === 'stemi' && e.hr === 96 && /pericarditis/.test(OC.ecgWhy(e.read)), 'an ECG signed wrong is logged with its reading and rate, so the summary can draw it and say why'); }

// ---- Round 14 (R6): the drawn tracings measure the way their readings say
const DT = 0.002, T = (read, hr) => OC.ecgTrace(read, 'test', 10, DT, hr || 80);
function beat(tr, L, k) {
  const b = tr.beats.filter(x => x > 0.5 && x < 9)[k || 0], o = tr.out[L], at = x => o[Math.round(x / DT)] || 0, base = at(b - 0.025);
  let R = -9, S = 9; for (let x = b - 0.01; x < b + tr.qEnd + 0.01; x += DT) { R = Math.max(R, at(x) - base); S = Math.min(S, at(x) - base); }
  let Tw = 0; for (let x = b + tr.qEnd + 0.05; x < b + tr.qt; x += DT) { const v = at(x) - base; if (Math.abs(v) > Math.abs(Tw)) Tw = v; }
  return { R, S, ST: at(b + tr.qEnd + 0.06) - base, T: Tw };
}
// the QRS from its parts: where each burst of the heart vector is over half a millimetre (0.05 mV), first onset to last offset
function qrsParts(tr) {
  const W = tr.s.wide; let a = 9, b = -9;
  for (const q of tr.s.Q) { if (q.a <= 0.05) continue; const k = Math.sqrt(2 * Math.log(q.a / 0.05)); a = Math.min(a, (q.c - k * q.w) * W); b = Math.max(b, (q.c + k * q.w) * W); }
  return Math.round((b - a) * 1000);
}
// the QT: from the QRS onset to where the T wave is back within 0.2 mm of the baseline
function qtMs(tr) {
  const b = tr.beats.filter(x => x > 0.5 && x < 8)[0], mag = x => { const i = Math.round(x / DT); return Math.hypot(tr.out.I[i], tr.out.aVF[i] / 0.866, tr.out.V2[i] / 2.4); };
  let pk = 0, tp = null; for (let x = b + tr.qEnd + 0.05; x < b + tr.qt + 0.02; x += DT) if (mag(x) > pk) { pk = mag(x); tp = x; }
  for (let x = tp; x < tp + 0.3; x += DT) if (mag(x) < 0.02) return Math.round((x - b) * 1000);
  return null;
}
{ const qtc = [50, 60, 75, 90, 100].map(r => { const tr = T(`Normal sinus rhythm, rate ${r}`), rr = tr.beats[4] - tr.beats[3]; return Math.round(qtMs(tr) / Math.sqrt(rr)); });
  assert(qtc.every(v => v >= 350 && v <= 430), `R6.14-10: a normal tracing has a normal QTc at every rate (Bazett ${qtc.join(', ')} ms at 50, 60, 75, 90 and 100 a minute)`);
  const n = T('Normal sinus rhythm, rate 75');
  assert(Math.abs(n.qt - 0.38 * Math.sqrt(0.8)) < 0.005, `the QT is about 0.38 x the square root of the RR interval (${Math.round(n.qt * 1000)} ms at 75)`); }
{ const ns = T('ST depression V4–V6'), d = k => beat(ns, k).ST, mm = k => (d(k) * 10).toFixed(1);
  assert(d('V5') <= -0.14 && d('V6') <= -0.14 && d('V4') <= -0.1 && d('V5') < d('V4') && d('V6') < d('V4'), `R6.14-04: the NSTEMI's depression is lateral and deepest in V5 and V6 (V4 ${mm('V4')}, V5 ${mm('V5')}, V6 ${mm('V6')} mm)`);
  assert(Math.abs(d('V3')) < 0.05 && Math.abs(d('II')) < 0.03 && Math.abs(d('aVR')) < 0.05, `little in V3 (${mm('V3')} mm), none in II (${mm('II')}), aVR under half a millimetre (${mm('aVR')})`);
  assert(OC.ECG_LEADS.every(L => ['V4', 'V5', 'V6'].includes(L) || d(L) > -0.1) && OC.ECG_LEADS.every(L => d(L) < 0.1), 'no lead outside V4 to V6 shows a millimetre of depression, and no lead a millimetre of elevation: it no longer reads as left main or posterior');
  const worst = Math.max(...ns.out.I.map((v, i) => Math.abs(v + ns.out.III[i] - ns.out.II[i])));
  assert(worst < 1e-9, 'the limb leads still come from one vector: I + III = II at every sample'); }
{ const tc = T('Sinus tachycardia 128, QRS 140 ms, tall R wave in aVR'), hk = T('Peaked T waves, QRS 130 ms, rate 52'), hb = T('P waves march through, unrelated to the QRS; rate 38'), nm = T('Normal sinus rhythm, rate 75');
  assert(Math.abs(qrsParts(tc) - 140) <= 8 && Math.abs(qrsParts(hk) - 130) <= 8 && qrsParts(nm) <= 100, `R6.14-09: the drawn QRS matches the stated width (tricyclic ${qrsParts(tc)} ms for 140, hyperkalemia ${qrsParts(hk)} for 130, normal ${qrsParts(nm)})`);
  assert(tc.s.Q.some(q => q.n === 'slur') && beat(tc, 'aVR').R >= 0.3 && beat(tc, 'I').S < -0.2, 'the tricyclic QRS ends in a slurred part: a wide S in I and a tall R at the end of aVR');
  const h = k => beat(hb, k);
  assert(qrsParts(hb) >= 125 && h('V1').R > 0.5 && h('I').S < -0.25 && h('V6').S < -0.2, `the heart-block escape beat is wide with a bundle-branch shape (${qrsParts(hb)} ms, R′ in V1, wide S in I and V6)`);
  const b = hk.beats.filter(x => x > 0.5 && x < 9)[0], v3 = x => hk.out.V3[Math.round((b + x) / DT)] - hk.out.V3[Math.round((b - 0.025) / DT)];
  let pk = 0, tp = 0; for (let x = hk.qEnd; x < 0.6; x += DT) if (v3(x) > pk) { pk = v3(x); tp = x; }
  assert(pk > 1 && tp - hk.qEnd < 0.16 && v3(hk.qEnd + 0.05) > 0.25 * pk, `R6.14-10: in hyperkalemia the tall T rises straight from the J point (peak ${(pk * 10).toFixed(0)} mm, ${Math.round((tp - hk.qEnd) * 1000)} ms after the QRS; no long flat ST)`); }
{ const lv = T('Sinus rhythm, left ventricular hypertrophy'), v = k => beat(lv, k);
  assert(lv.s.half === true && -v('V1').S + v('V5').R > 3.5 && Math.abs(v('aVR').ST) < 0.05, `R6.14-12: the LVH tracing is marked half standard, still meets Sokolow-Lyon (${(-v('V1').S + v('V5').R).toFixed(1)} mV), and aVR's ST is under half a millimetre`);
  assert(Math.max(...OC.ECG_LEADS.map(L => Math.max(-v(L).S, v(L).R))) * 5 < 20, 'at 5 mm/mV no complex is taller than 20 mm, so no lead runs into the row below');
  const others = OC.CASES.filter(c => c.find && c.find.ecg && !/left ventricular hypertrophy/.test(c.find.ecg));
  assert(others.every(c => !OC.ecgSpec(c.find.ecg).half), 'every other tracing is drawn at the standard 10 mm/mV'); }
{ const af = T('Irregularly irregular, no P waves, rate 110'), gaps = af.beats.map((b, i) => [b, af.beats[i + 1]]).filter(([a, b]) => a > 0.5 && b && b < 9.5).sort((x, y) => (y[1] - y[0]) - (x[1] - x[0]))[0];
  let sxy = 0, sxx = 0, syy = 0, n = 0; const i0 = Math.round((gaps[0] + af.qt + 0.03) / DT), i1 = Math.round((gaps[1] - 0.04) / DT);
  let mx = 0, my = 0; for (let i = i0; i < i1; i++) { mx += af.out.II[i]; my += af.out.aVR[i]; n++; } mx /= n; my /= n;
  for (let i = i0; i < i1; i++) { const a = af.out.II[i] - mx, b = af.out.aVR[i] - my; sxy += a * b; sxx += a * a; syy += b * b; }
  const r = sxy / Math.sqrt(sxx * syy);
  assert(n > 20 && r < -0.9, `R6.14-15: the f waves of A-fib are upside down in aVR (correlation with lead II ${r.toFixed(2)} over ${n * 2} ms between beats)`);
  const lb = T('New bundle branch block'), l = k => beat(lb, k);
  assert(l('V4').S < -0.3 && l('V4').R < 0.15 && l('V5').R > 0.2 && l('V6').R > 0.6, `in left bundle branch block V4 is a clear QS (${(l('V4').S * 10).toFixed(0)} mm), not a flat complex, and the R wave comes in by V5`); }
for (const c of OC.CASES) if (c.find && c.find.ecg && !OC.ecgSpec(c.find.ecg).known) assert(false, `${c.k}: the reading "${c.find.ecg}" lost its pattern`);
assert(true, 'every reading still has its drawn pattern (lintEcg)');
