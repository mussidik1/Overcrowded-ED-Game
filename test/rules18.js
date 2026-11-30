// v0.36.1: round 15's confirmed Highs. The attending's stars are capped at two by a missed or unsigned STEMI, another
// must-not-miss harm, or most ECGs left unsigned (R5.15-01); a mimic's cath team reads the ECG and stands down on its own (R6.15-01).
const OC = require('../src/engine.js');
const assert = (c, m) => { if (!c) { console.error('FAIL:', m); process.exitCode = 1; } else console.log('ok -', m); };
OC.hooks.toast = () => {}; OC.hooks.sound = () => {};
const freeRoom = () => (OC.G.rooms.find(r => !r.pid && /^[0-9]+$/.test(r.id) && r.st === 'clean' && !r.closed && !r.iso) || {}).id;
const CAP = (k, o) => OC.pt(OC.trainPatient(k, 'room', Object.assign({ room: freeRoom() }, o || {})));
let G;
const fresh = () => { OC.newGame('easy', 4242, { mode: 'md' }); G = OC.G; G.train = null; G.card = null; G.stats.md = G.stats.md || {}; };

fresh(); assert(OC.mustCap() === '', 'a clean shift has no cap');
fresh(); G.stats.md.ecgMiss = 1; assert(/STEMI/.test(OC.mustCap()), 'a STEMI signed No STEMI caps the stars');
fresh(); G.stats.md.ecgStemiUnsigned = 1; assert(/STEMI/.test(OC.mustCap()), 'an unsigned STEMI caps the stars');
fresh(); G.stats.mm.push({ sev: 70, t: 0, what: 'x', why: 'y' }); assert(!!OC.mustCap(), 'a must-not-miss harm caps the stars');
fresh(); G.stats.md.ecgUnsigned = 5; G.stats.md.ecgSigned = 2; assert(/unsigned/.test(OC.mustCap()), 'most ECGs unsigned caps the stars');
fresh(); G.stats.md.ecgUnsigned = 2; G.stats.md.ecgSigned = 0; assert(OC.mustCap() === '', 'two unsigned ECGs alone do not');
fresh(); G.stats.md.ecgMiss = 1; G.stats.md.seen = 99; assert(OC.overallStars() <= 2, 'the cap holds the shift at two stars or fewer');

// an unsigned STEMI is counted on its own
{ fresh(); const p = CAP('stemi'); p.ecgs = [{ src: 'ed', read: p.find.ecg, t: G.t, pick: null, tSign: null, done: false }]; OC.settleEcg(p);
  assert((G.stats.md.ecgStemiUnsigned || 0) === 1 && /STEMI/.test(OC.mustCap()), 'a STEMI that leaves unsigned is a STEMI miss for the cap'); }

// a mimic's cath team reads the ECG 20 minutes after they reach the bedside, and the door-to-balloon clock goes with them
{ fresh(); const p = CAP('pericard'); p.alertOn = true; p.goals.d2b90 = null; p.consult = { st: 'here', spec: 'cards', due: G.t, tArr: G.t, tVisit: G.t, auto: true };
  for (let i = 0; i < 190; i++) OC.step(0.1);
  assert(p.consult.st === 'here', 'the team is still there at 19 minutes');
  for (let i = 0; i < 30; i++) OC.step(0.1);
  assert(p.consult.st === 'none' && !('d2b90' in p.goals), 'after 20 minutes cardiology stands down on its own for a mimic'); }

// the same on a true STEMI: the team stays
{ fresh(); const p = CAP('stemi'); p.alertOn = true; p.consult = { st: 'here', spec: 'cards', due: G.t, tArr: G.t, tVisit: G.t, auto: true };
  for (let i = 0; i < 300; i++) OC.step(0.1);
  assert(p.consult.spec === 'cards', 'a true STEMI keeps its cath team'); }
