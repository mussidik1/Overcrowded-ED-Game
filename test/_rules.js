// The shared header of the rule tests (rules*.js): the engine with its UI hooks silenced, the ok/FAIL line, and a clean room.
const OC = require('../src/engine.js');
OC.hooks.toast = () => {}; OC.hooks.sound = () => {};
const assert = (c, m) => { if (!c) { console.error('FAIL:', m); process.exitCode = 1; } else console.log('ok -', m); };
const freeRoom = () => (OC.G.rooms.find(r => !r.pid && /^[0-9]+$/.test(r.id) && r.st === 'clean' && !r.closed && !r.iso) || {}).id;   // a clean, open numbered room
module.exports = { OC, assert, freeRoom };
