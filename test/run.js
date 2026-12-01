// npm test: every rules*.js in number order, then golden.js. A new rulesNN.js joins on its own.
const { execFileSync } = require('child_process');
const fs = require('fs'), path = require('path');
const n = f => +(f.match(/^rules(\d*)\.js$/)[1] || 1);
const files = fs.readdirSync(__dirname).filter(f => /^rules\d*\.js$/.test(f)).sort((a, b) => n(a) - n(b)).concat('golden.js');
for (const f of files) {
  try { execFileSync(process.execPath, [path.join(__dirname, f)], { stdio: 'inherit' }); }
  catch (e) { console.error(`FAIL: ${f} exited with ${e.status}`); process.exit(1); }
}
