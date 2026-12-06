// Builds the clinical review packets from the game's own data, so what the reviewer reads is exactly what the game does.
// node tools/review_packets.js  ->  docs/clinical-review/ (one file per body system, plus codes, radio calls, ECGs and the sign-off sheet)
const fs = require('fs'), path = require('path');
const OC = require('../src/engine.js');
OC.hooks.toast = () => {}; OC.hooks.sound = () => {};
const OUT = path.join(__dirname, '..', 'docs', 'clinical-review');
fs.mkdirSync(OUT, { recursive: true });

const strip = s => String(s == null ? '' : s).replace(/\*\*/g, '');
const drug = k => (OC.DRUGS[k] ? `${OC.DRUGS[k].n} (${k})` : k);
const room = () => (OC.G.rooms.find(r => !r.pid && /^[0-9]+$/.test(r.id) && r.st === 'clean' && !r.closed && !r.iso) || {}).id;
function patient(k) {
  OC.newGame('easy', 4000 + k.length, { mode: 'md' }); OC.G.train = null; OC.G.card = null;
  const p = OC.pt(OC.trainPatient(k, 'room', { room: room() })); if (!p) return null;
  p.prov = OC.G.me; p.mine = true; p.ev = 'done'; if (OC.awaitOrders) OC.awaitOrders(p); return p;
}
const SYS = { core: 'Core cases (v0.1 to v0.28)', cardio: 'Cardiovascular', endo: 'Endocrine and metabolic', neuro: 'Neurology', infect: 'Infections',
  obgyn: 'Obstetrics and gynecology', gu: 'Genitourinary', gi: 'Gastrointestinal', tox: 'Toxicology', resp: 'Respiratory', trauma: 'Trauma', env: 'Environmental', heme: 'Blood and sickle cell' };
const skip = c => /^(mci|ret)/.test(c.k) || c.src === 'm' || c.ift === 'only';
const by = {};
for (const c of OC.CASES) { if (skip(c)) continue; const s = c.sys || (OC.LESSON_CASE[c.k] || {}).sys || 'core'; (by[s] = by[s] || []).push(c); }

function casePacket(c) {
  const p = patient(c.k); const L = [];
  L.push(`### ${c.dx} \`${c.k}\``, '');
  L.push(`- **Presents as:** ${c.cc}. Age ${c.age[0]} to ${c.age[1]}${c.sex ? `, ${c.sex === 'F' ? 'female' : 'male'} only` : ''}. ESI ${c.esi}. Arrives ${{ a: 'by EMS alert', w: 'walking in', b: 'walking in or by ambulance', e: 'by ambulance', m: 'in a mass-casualty event' }[c.src] || c.src}${c.alert ? ` (${c.alert} alert)` : ''}.`);
  if (!p) { L.push('- (could not build a patient for this case)', ''); return L.join('\n'); }
  const v = OC.vitalsOf(p); L.push(`- **Vitals at the door:** ${v.text || JSON.stringify(v)}`);
  L.push(`- **Exam:** ${strip(OC.examOf(p)) || '(none written)'}`);
  const need = OC.needOf(p), tests = need.n.slice(); if (p.right && p.right.wk.includes('ecg')) tests.push('ecg');
  L.push(`- **Workup the key requires:** ${tests.length ? tests.join(', ') : 'none'}${need.ok && need.ok.length ? `. **Allowed, not required:** ${need.ok.join(', ')}` : ''}`);
  const rows = [];
  for (const d of need.n.concat(need.ok || [])) { let r = null; try { r = OC.detResult(p, d); } catch (e) { /* no named result */ } if (r && r[0]) rows.push(`  - ${d}: ${strip(r[0])}`); }
  if (p.find.ecg) rows.push(`  - ECG (written reading; the attending sees only the tracing): ${p.find.ecg}`);
  for (const [k, val] of Object.entries(p.find || {})) if (k !== 'ecg' && !rows.some(r => r.includes(val))) rows.push(`  - ${k}: ${val}`);
  if (rows.length) L.push('- **Results:**', ...rows);
  const rq = OC.RXREQ[c.k]; const tr = (p.right && p.right.tr) || [];
  L.push(`- **Treatments the key requires:** ${tr.length ? tr.join(', ') : 'none'}`);
  if (rq) for (const [t, groups] of Object.entries(rq)) L.push(`  - ${t}: ${groups.map(g => g.map(drug).join(' or ')).join(' **and** ')}`);
  for (const [t, list] of Object.entries(OC.RXOK[c.k] || {})) { const ok = list.filter(x => !(rq && rq[t] && rq[t].some(g => g.includes(x)))); if (ok.length) L.push(`- **Right drugs for ${t} (any fills the slot):** ${ok.map(drug).join(', ')}`); }
  if ((OC.ALSO[c.k] || []).length) L.push(`- **Fine add-ons:** ${OC.ALSO[c.k].map(drug).join(', ')}`);
  const contra = (OC.CONTRA[c.k] || []).filter(x => x[0] !== '@');
  if (contra.length) { L.push('- **Harm (scored as a harm, with the reason the player sees):**'); for (const d of contra) L.push(`  - ${drug(d)}${OC.CONTRA_IF[c.k] && OC.CONTRA_IF[c.k][d] ? ' (only when the moment calls for it: see the rule in engine.js CONTRA_IF)' : ''}: ${strip(OC.contraWhy(p, d))}`); }
  if ((OC.CONTRA[c.k] || []).includes('@bleed')) { if (!contra.length) L.push('- **Harm:**'); L.push('  - Every bleeding-risk drug (blood thinners, antiplatelets, NSAIDs, thrombolytics).'); }
  for (const [t, rule] of Object.entries(OC.REQ_AGE[c.k] || {})) L.push(`- **Required by age:** for ${t}, ${rule.over != null ? `over ${rule.over}` : `under ${rule.under}`}, also ${rule.add.map(drug).join(' and ')}`);
  L.push(`- **Disposition:** ${OC.DISPO_NAME ? OC.DISPO_NAME[c.dispo] || c.dispo : c.dispo}${c.con ? `. **Consult:** ${(OC.SPECS && OC.SPECS[c.con] ? OC.SPECS[c.con].name : c.con)}` : ''}${c.con2 ? ` (sometimes also ${c.con2})` : ''}`);
  if (OC.DDX[c.k]) L.push(`- **Diagnosis choices shown:** ${c.dx} (right) · ${OC.DDX[c.k].join(' · ')}`);
  L.push(`- **Must not miss:** ${OC.MUST && (OC.MUST.has ? OC.MUST.has(c.k) : OC.MUST[c.k]) ? 'yes' : 'no'}`);
  if (OC.ORD_WHY[c.k]) L.push(`- **Why (shown after the call):** ${strip(OC.ORD_WHY[c.k])}`);
  const les = OC.LESSON_CASE[c.k]; if (les) L.push(`- **Lesson pearl:** ${strip(les.pearl)}`, `- **Lesson pitfall:** ${strip(les.pitfall)}`);
  L.push('', '| Review | |', '|---|---|', '| Correct as written | ☐ |', '| Errors (write them here) | |', '| Signed off (initials, date) | |', '');
  return L.join('\n');
}

const index = ['# Clinical review packets', '', `Built by \`node tools/review_packets.js\` from the game's own data (v${require('../package.json').version}). Re-run it after any clinical change.`,
  '', 'Each condition lists what the player sees (presentation, vitals, exam, results), the answer key (workup, drugs, harms and the reason shown, disposition, consult, diagnosis choices) and the lesson text. Mark errors in the box under each one. A condition is signed off when its box has your initials and the date.', '', '| File | Conditions |', '|---|---|'];
for (const [s, list] of Object.entries(by)) {
  const name = SYS[s] || s, f = `${s}.md`;
  fs.writeFileSync(path.join(OUT, f), `# ${name}\n\n${list.map(casePacket).join('\n')}\n`);
  index.push(`| [${name}](${f}) | ${list.length} |`);
}

// cardiac arrest cards
{ const L = ['# Cardiac arrest cards (ACLS and PALS)', '', 'Each rhythm check the attending answers. ✔ marks the answer the game scores as right; the line under each choice is the reason shown.', ''];
  for (const [rh, steps] of Object.entries(OC.CODE_Q)) { L.push(`## ${rh}`, '');
    for (const st of steps) { L.push(`**${strip(st.t)}**`, ''); for (const ch of st.c) L.push(`- ${ch[2] ? '✔' : '✘'} ${strip(ch[0])}${OC.CODE_WHY[ch[1]] ? `\n  - ${strip(OC.CODE_WHY[ch[1]])}` : ''}`); L.push(''); } }
  if (OC.CODE_CAUSE) { L.push('## Reversible-cause cards (end of every PEA or asystole code)', '');
    for (const [k, st] of Object.entries(OC.CODE_CAUSE)) { const steps = Array.isArray(st) ? st : [st]; L.push(`### ${k}`, '');
      for (const q of steps) { if (!q || !q.t) { L.push('`' + JSON.stringify(q).slice(0, 400) + '`', ''); continue; } L.push(`**${strip(q.t)}**`, ''); for (const ch of q.c || []) L.push(`- ${ch[2] ? '✔' : '✘'} ${strip(ch[0])}${OC.CODE_WHY[ch[1]] ? `\n  - ${strip(OC.CODE_WHY[ch[1]])}` : ''}`); L.push(''); } } }
  L.push('| Review | |', '|---|---|', '| Correct as written | ☐ |', '| Errors | |', '| Signed off (initials, date) | |', '');
  fs.writeFileSync(path.join(OUT, 'codes.md'), L.join('\n')); index.push('| [Cardiac arrest cards](codes.md) | ' + Object.keys(OC.CODE_Q).length + ' rhythms |'); }

// EMS medical direction calls
{ const L = ['# EMS medical-direction radio calls', '', '"Approve" or "Deny" is the answer the game scores as right; the reason is shown after.', ''];
  for (const [pk, calls] of Object.entries(OC.SCEN)) { L.push(`## ${(OC.PACKS[pk] || {}).name || pk} pack`, '');
    calls.forEach((x, i) => L.push(`${i + 1}. ${strip(x.q)}\n   - **Answer:** ${x.opts ? `${strip(x.opts[x.r])} (choices: ${x.opts.map((o, j) => (j === x.r ? '✔ ' : '') + strip(o)).join(' · ')})` : x.a ? 'Approve' : 'Deny'}. ${strip(x.why)}`)); L.push(''); }
  L.push('| Review | |', '|---|---|', '| Correct as written | ☐ |', '| Errors | |', '| Signed off (initials, date) | |', '');
  fs.writeFileSync(path.join(OUT, 'radio.md'), L.join('\n')); index.push('| [Radio calls](radio.md) | ' + Object.values(OC.SCEN).reduce((n, a) => n + a.length, 0) + ' calls |'); }

// ECG readings and the one line of why
{ const reads = [...new Set(OC.CASES.map(c => c.find && c.find.ecg).filter(Boolean))];
  const L = ['# ECG readings', '', 'Every written reading the game draws, the case it belongs to, whether it is a STEMI for the signature, and the line of why shown after a wrong signature. The drawings themselves are in `ecg/` (one picture per reading).', ''];
  for (const r of reads) { const cs = OC.CASES.filter(c => c.find && c.find.ecg === r).map(c => c.k);
    const png = r.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60) + '.png';
    L.push(`- **${r}** (${cs.join(', ')}): ${cs.some(k => OC.ecgStemi({ ck: k })) ? 'STEMI' : 'not a STEMI'}.${OC.ecgWhy(r) ? ' ' + strip(OC.ecgWhy(r)) : ''}${fs.existsSync(path.join(OUT, 'ecg', png)) ? `\n\n  ![${r}](ecg/${png})\n` : ''}`); }
  L.push('', '| Review | |', '|---|---|', '| Correct as written | ☐ |', '| Errors | |', '| Signed off (initials, date) | |', '');
  fs.writeFileSync(path.join(OUT, 'ecg.md'), L.join('\n')); index.push(`| [ECG readings](ecg.md) | ${reads.length} readings |`); }

index.push('', '## Sign-off', '', 'When every file is signed off, the in-game notice changes to **"Reviewed by a licensed clinician"**.', '');
fs.writeFileSync(path.join(OUT, 'README.md'), index.join('\n'));
console.log('wrote', fs.readdirSync(OUT).length, 'files to', OUT);
