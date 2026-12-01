/* v0.44 (UI pass step 4): the stylized people. node tools/sty_people.mjs IN_DIR OUT_DIR
   For every character file in IN_DIR (people/*.glb and people/raw/*.glb): each painted texture is redrawn as a few flat,
   saturated colour areas (tools/sty_tex.py, Python with Pillow), every material goes matte (no specular, no metal), and the
   scrub colours get stronger, so a role reads by colour from straight above. Mesh, rig and UVs don't change; the meshopt
   compression is kept. Needs @gltf-transform/core, extensions and meshoptimizer (npm i --no-save them in a scratch folder). */
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { execFileSync } from 'child_process';
import fs from 'fs';
import os from 'os';
import path from 'path';
import { fileURLToPath } from 'url';

const [IN, OUT] = process.argv.slice(2);
if (!IN || !OUT) { console.error('usage: node tools/sty_people.mjs IN_DIR OUT_DIR'); process.exit(1); }
const TEX = path.join(path.dirname(fileURLToPath(import.meta.url)), 'sty_tex.py');
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'sty-'));

function saturate([r, g, b], k) {   // push a colour away from its grey, keep its brightness
  const l = 0.3 * r + 0.59 * g + 0.11 * b;
  return [r, g, b].map(c => Math.max(0, Math.min(1, l + (c - l) * k)));
}
const files = [];
(function walk(d) { for (const f of fs.readdirSync(d)) { const p = path.join(d, f); if (fs.statSync(p).isDirectory()) walk(p); else if (f.endsWith('.glb')) files.push(path.relative(IN, p)); } })(IN);
for (const rel of files) {
  const doc = await io.read(path.join(IN, rel)), root = doc.getRoot();
  for (const t of root.listTextures()) {
    const src = path.join(tmp, 'in'), dst = path.join(tmp, 'out.png');
    fs.writeFileSync(src, t.getImage()); execFileSync('python3', [TEX, src, dst]);
    t.setImage(fs.readFileSync(dst)).setMimeType('image/png');
  }
  for (const m of root.listMaterials()) {
    m.setRoughnessFactor(0.85).setMetallicFactor(0);
    for (const e of ['KHR_materials_specular', 'KHR_materials_ior']) m.setExtension(e, null);
    if (!m.getBaseColorTexture()) { const c = m.getBaseColorFactor(); m.setBaseColorFactor([...saturate(c.slice(0, 3), 1.35), c[3]]); }
  }
  for (const e of root.listExtensionsUsed()) if (['KHR_materials_specular', 'KHR_materials_ior'].includes(e.extensionName)) e.dispose();
  const out = path.join(OUT, rel); fs.mkdirSync(path.dirname(out), { recursive: true });
  await io.write(out, doc);
  console.log(rel.padEnd(28), (fs.statSync(path.join(IN, rel)).size / 1024).toFixed(0) + 'K ->', (fs.statSync(out).size / 1024).toFixed(0) + 'K');
}
fs.rmSync(tmp, { recursive: true, force: true });
