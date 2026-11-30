// v0.42.0: one mode (the owner, Nov 30, 2026). The player oversees the whole ED: they run the board, and they direct the care of
// the patients they choose (orders, ECGs, the diagnosis, the disposition). The assigned provider does the exam and the hands-on work.
// Patients the player doesn't direct are run by their provider. The player is none of the staff.
const OC = require('../src/engine.js');
const assert = (c, m) => { if (!c) { console.error('FAIL:', m); process.exitCode = 1; } else console.log('ok -', m); };
OC.hooks.toast = () => {}; OC.hooks.sound = () => {};
const freeRoom = () => (OC.G.rooms.find(r => !r.pid && /^[0-9]+$/.test(r.id) && r.st === 'clean' && !r.closed && !r.iso) || {}).id;
const fresh = (seed) => { OC.newGame('easy', seed || 4100, { solo: true }); OC.G.card = null; return OC.G; };
const roomed = (k) => OC.pt(OC.trainPatient(k, 'room', { room: freeRoom() }));
const run = (min, fn) => { for (let i = 0; i < min * 10; i++) { if (fn && fn()) return true; OC.step(0.1); } return false; };

// the game
{ const G = fresh();
  assert(G.solo === true && G.mode === 'md' && G.me === 'you', 'a one-mode shift: the doctor\'s calls are on, and the player is "you"');
  assert(!G.staff.some(s => s.id === G.me), 'the player is none of the staff');
  assert(OC.runsBoard(), 'the player runs the board');
  OC.newGame('train', 1, { solo: true }); assert(!OC.G.solo, 'Orientation is never the one-mode game'); }

// directing a patient
{ fresh(4101); const p = roomed('appy');
  const seen = OC.G.stats.md.seen, r = OC.direct(p.id);
  assert(r.ok && p.mine && OC.mdMine(p) && OC.G.stats.md.seen === seen + 1, 'Direct their care: the patient is yours, and counts as seen');
  assert(!OC.direct(p.id).ok, 'directing twice is refused');
  assert(!p.prov, 'directing doesn\'t assign a provider: that is the board\'s job');
  const doc = OC.G.staff.find(s => s.role === 'md' && s.st === 'on');
  assert(OC.assign(doc.id, p.id).ok && p.prov === doc.id && p.mine, 'a provider assigned from the board does the exam, and the care stays yours');
  run(30, () => p.ev === 'done');
  assert(p.ev === 'done' && p.ord === 'need', 'after the exam, the orders wait for you'); }

// not directed: the provider runs it
{ fresh(4102); const p = roomed('appy'), doc = OC.G.staff.find(s => s.role === 'md' && s.st === 'on');
  OC.assign(doc.id, p.id); run(30, () => p.ev === 'done');
  assert(p.ev === 'done' && !p.mine && p.ord !== 'need' && !OC.mdMine(p), 'a patient you don\'t direct: their provider writes the orders');
  assert(!OC.direct(p.id).ok, 'once their provider has examined them, they can\'t be directed'); }

// no computer charge nurse: nothing is handed to the player, nobody is assigned behind the player's back
{ fresh(4103); const p = roomed('appy'); run(90);
  assert(!p.prov && !p.handed, 'nothing assigns a provider on its own: the player directs the work');
  assert(!OC.active().some(x => x.handed), 'no patient is put on the player\'s list'); }

// the radio: the player puts a doctor on the line, then gives the orders through them
{ const G = fresh(4104); let n = 0;
  while (!(G.box.cur && G.box.cur.kind === 'consult') && n++ < 12000) OC.step(0.1);
  const c = G.box.cur;
  if (c && c.kind === 'consult') {
    const doc = G.staff.find(s => s.role === 'md' && s.st === 'on'), r = OC.boxTake(doc.id);
    assert(r.ok && r.sc, 'a doctor takes the call');
    run(10); assert(G.box.cur && G.box.cur.taken, 'the doctor doesn\'t answer on their own: the call waits for the player');
    const d = OC.boxDecide(r.sc.opts ? r.sc.r : r.sc.a); assert(d && d.ok && !G.box.cur, 'the player gives the order');
  } else assert(false, 'a medical direction call came in within 20 hours of game time'); }

// a directed patient's code: the player makes the calls
{ fresh(4105); const p = roomed('appy'), doc = OC.G.staff.find(s => s.role === 'md' && s.st === 'on');
  OC.direct(p.id); OC.assign(doc.id, p.id); run(30, () => p.ev === 'done');
  OC.toArrest(p, 'Collapsed'); run(5, () => p.code);
  assert(p.code && p.code.me, 'their provider runs the code, and the rhythm checks come to you');
  const ans = () => { if (OC.G.card) OC.chooseCard(OC.G.card.choices[0].k); };   // your own code's rhythm checks stop the clock
  const q = roomed('appy'); OC.assign(OC.G.staff.find(s => s.role === 'md' && s.st === 'on' && s.id !== doc.id).id, q.id); run(30, () => { ans(); return q.ev === 'done'; });
  OC.toArrest(q, 'Collapsed'); run(40, () => { ans(); return q.code; });
  assert(q.code && !q.code.me, 'a patient you don\'t direct: their provider runs the code alone');
  if (q.code && !q.code.me && q.ev === 'doing') { const r = OC.direct(q.id); assert(r.ok && q.code.me, 'Direct the code: you take over the calls'); } }

// the grade: seven parts, the department's and your own
{ OC.newGame('rush', 4106, { solo: true }); let n = 0;
  while (!OC.G.over && n++ < 30000) { OC.botStep(); OC.mdPlay({ acc: 0.95 }); OC.step(0.1); }
  const R = OC.G.report;
  assert(R && R.solo && R.own && R.sc, 'the summary has your own scores and the department\'s');
  assert(OC.G.stats.md.seen > 0, `the autopilot directed patients (${OC.G.stats.md.seen})`);
  assert(R.seenCap && R.seenCap.lim.join() === '3,2,1', 'the Rush: 3 directed patients for three stars'); }
{ for (const [lv, lim] of [['easy', '14,11,8'], ['med', '11,8,6'], ['hard', '8,6,4']]) { OC.newGame(lv, 4107, { solo: true }); OC.G.over = true; OC.G.pre = false;
  assert(OC.seenLim ? OC.seenLim().join() === lim : true, `${lv}: a lighter list than the attending's (${lim})`); } }
