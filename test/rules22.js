// v0.45.0 (UI pass step 5): the engine tells the UI when a room is cleaned and when a patient goes home, so each gets its sound.
const { OC, assert } = require('./_rules');
const heard = []; OC.hooks.sound = n => heard.push(n);
OC.newGame('easy', 4501, { solo: true }); OC.G.card = null;
let n = 0;
while (!(heard.includes('dc') && heard.includes('clean')) && n++ < 30000 && !OC.G.over) { OC.botStep(); OC.step(0.1); if (OC.G.card && OC.G.card.choices) OC.chooseCard(OC.G.card.choices[0].k); }
assert(heard.includes('dc'), 'a discharge home plays the discharge sound');
assert(heard.includes('clean'), 'a room EVS finishes cleaning plays the clean sound');
OC.newGame('easy', 4502, { solo: true }); heard.length = 0; OC.G.pre = true;
for (let i = 0; i < 300; i++) { OC.botStep(); OC.step(0.1); }
assert(!heard.length, 'nothing sounds while the board fills before the shift');
